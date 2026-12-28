#!/usr/bin/env python3
"""Two rows of one Doseur and four Doseur Send modules: 24 inputs, 26 buses per row, simulated in ngspice.

Checks routing gain, crosstalk and rejection of a 50 mV ground difference between the rows. Includes the 100 ohm
link resistors, loaded send knobs and the shared UP_REF wires. Amplifiers are ideal.

Usage: linked.py [folder]. Give a folder to keep the netlists and gain tables. Without one they are discarded.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, math, subprocess, sys, tempfile
assert __debug__, "Do not disable assertions."
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools'))
import values as v
from values import num

POT, LINK, PD = num(v.POT_AUDIO), num(v.R_LINK), num(v.R_ROWPD)
UP = num(v.R_UP)+num(v.R_UPG)
HOP_ROW, HOP_UP = PD/(PD+LINK+num(v.R_ROW_IN)), UP/(UP+LINK)
SRC = [str(i)+s for i in range(1, 13) for s in 'LR']
DST = ['main', *'abcdefghijkl']
OUT = [(r, b, s) for r in (1, 2) for b in DST for s in 'LR']
WIRE = 0.05     # ohm, one ribbon conductor
OFFSET = 0.05   # V between the grounds of the two rows

def send_gain(case, i, j):
    return {'unity': 1, 'silent': 0, 'identity': int(i == j+1)}.get(case, ((71*(12*(i-1)+j)) % 144+1)/160)

def deck(case, routes):
    net = ['* 12 x 12 stereo grid, '+case, v.spice(),
           '.subckt bus up ref a b c d e f out params: rs=10k',
           *(f'Rin{n} {n} neg_in {{rs}}' for n in 'abcdef'), 'Rsum neg neg_in {rs}', 'E1 neg 0 0 neg_in 1e7',
           'Ru up plus {r_up}', 'Rg plus 0 {r_upg}', 'Rn neg minus {r_bus}', 'Rr ref minus {r_bus}', 'Rb out minus {r_bus}',
           'E2 out 0 plus minus 1e7', '.ends bus']
    net += [f'V{k} in{k} 0 0' for k in SRC]+['Vgnd gnd1 0 0']
    # One UP_REF wire per vertical cable. The upper row has no cable, so its UP pins are open.
    net += [f'Rw{col} gnd1 ref2_{col} {WIRE}' for col in range(5)]
    net += [f'Rt{row}_{col} ref{row}_{col} 0 {{r_refpd}}' for row in (1, 2) for col in range(5)]
    for row in (1, 2):
        for s in 'LR':
            for col in range(4):
                for j in range(1, 7):
                    n = (row-1)*6+j
                    h = f'{n}{s}_{col}'
                    feed = f'row{n}{s}_{col-1}' if col else f'in{n}{s}'
                    net += [f'Rl{h} {feed} cable{h} {{r_link}}', f'Rrx{h} cable{h} port{h} {{r_row_in}}', f'Rp{h} port{h} 0 {{r_rowpd}}', f'E{h} row{h} 0 port{h} 0 1']
                    for b in DST[1+col*3:4+col*3]:
                        g = routes[n, b]
                        net += [f'Rcw{n}{b}{s} row{h} tap{n}{b}{s} {max(1e-3, POT*(1-g))}', f'Rccw{n}{b}{s} tap{n}{b}{s} 0 {max(1e-3, POT*g)}']
            for k, b in enumerate(DST):
                if row == 2:
                    net += [f'Ed{b}{s} dn{b}{s} gnd1 out1{b}{s} 0 1', f'Rd{b}{s} dn{b}{s} up2{b}{s} {{r_link}}']
                local = ' '.join(f'in{n}{s}' if b == 'main' else f'tap{n}{b}{s}' for n in range(row*6-5, row*6+1))
                net.append(f'X{row}{b}{s} up{row}{b}{s} ref{row}_{(k+2)//3} {local} out{row}{b}{s} bus rs={v.R_MAIN if b == "main" else v.R_SEND}')
    probe = ' '.join(f'$&v(out{r}{b}{s})' for r, b, s in OUT)
    read = lambda tag: ['op', f'echo {tag} {probe} >> grid-{case}.txt', 'destroy all']
    net += ['.control', 'set numdgt=9', f'echo source > grid-{case}.txt']
    for k in SRC:
        net += [f'alter V{k}=1', *read(k), f'alter V{k}=0']
    net += [f'alter V{k}=0.5' for k in SRC]+read('all')+[f'alter V{k}=0' for k in SRC]
    return net+[f'alter Vgnd={OFFSET}', *read('ground'), 'quit', '.endc', '.end']

def study(case, folder):
    routes = {(i, DST[j+1]): send_gain(case, i, j) for i in range(1, 13) for j in range(12)}
    (folder/f'grid-{case}.cir').write_text('\n'.join(deck(case, routes))+'\n')
    subprocess.run(['ngspice', '-b', f'grid-{case}.cir'], cwd=folder, check=True, capture_output=True)
    rows = {l.split()[0]: [float(x) for x in l.split()[1:]] for l in (folder/f'grid-{case}.txt').read_text().splitlines()[1:]}
    assert len(rows) == 26 and all(len(r) == len(OUT) for r in rows.values())
    error = leak = 0
    for key in [*SRC, 'all']:
        for (r, b, s), got in zip(OUT, rows[key]):
            want = 0
            for i in range(1, 6*r+1):
                if key in (str(i)+s, 'all'):
                    g = 1 if b == 'main' else routes[i, b]
                    loaded = g/(1+POT*g*(1-g)/num(v.R_SEND))
                    hops = 0 if b == 'main' else 1+(DST.index(b)-1)//3
                    want += (.5 if key == 'all' else 1)*loaded*HOP_ROW**hops*HOP_UP**(r-1-(i-1)//6)
            error = max(error, abs(want-got))
            if not want:
                leak = max(leak, abs(got))
    crosstalk = 20*math.log10(max(leak, 1e-12))
    reject = 20*math.log10(OFFSET/max(map(abs, rows['ground'])))
    assert error < 1e-4 and crosstalk < -100 and reject > 45, (case, error, crosstalk, reject)
    if case == 'pattern':
        assert len(set(routes.values())) == 144
        with open(folder/'stereo-gains.csv', 'w') as f:
            csv.writer(f).writerows([['input', *map(str.upper, DST[1:])]]+[[i, *(routes[i, b] for b in DST[1:])] for i in range(1, 13)])
    with open(folder/f'grid-{case}.csv', 'w') as f:
        csv.writer(f).writerows([['source', *(f'out{r}{b}{s}' for r, b, s in OUT)]]+[[k, *r] for k, r in rows.items()])
    return f'{case:9}{25*len(OUT)} gains within {1e6*error:.0f} uV. Crosstalk {crosstalk:.0f} dB. Ground difference between rows rejected by {reject:.1f} dB.'

if __name__ == '__main__':
    fault=(12-.5)/(.99*(LINK+num(v.R_ROW_IN)))
    assert fault < .010 and 20*math.log10(HOP_ROW)*4 > -.1
    print(f'Row input, 12 V source, rail held at 0 V, 0.5 V clamp, -1% resistors: {fault*1e3:.2f} mA per line before pulldown.')
    cases = ('pattern', 'identity', 'silent', 'unity')
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(4) as pool:
        folder = Path(sys.argv[1] if len(sys.argv) > 1 else scratch)
        print('\n'.join(pool.map(study, cases, [folder]*4)))
    print(f'One row down costs {20*math.log10(HOP_UP):.3f} dB. One bank to the right costs {20*math.log10(HOP_ROW):.4f} dB.')
    print('PASS')
