#!/usr/bin/env python3
"""The bench circuit: one parts list, checked in ngspice, written out as Schematic.svg and Wiring.md.
python3 circuit.py          draw, compare the drawing with the parts list, simulate (about 30 s)
python3 circuit.py draw     drawing and wiring list only"""
import math, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE.parent))
import protocol
G = 'GND'
PARTS = {   # reference: (kind, value, {pin: net})
 'J1': ('power', '±12 V', {'+12': '+12IN', 'GND': G, '-12': '-12IN'}),
 'D1': ('schottky', '1N5819', {'A': '+12IN', 'K': '+12V'}), 'D2': ('schottky', '1N5819', {'A': '-12V', 'K': '-12IN'}),
 'C1': ('elco', '10u', {'+': '+12V', '-': G}), 'C2': ('elco', '10u', {'+': G, '-': '-12V'}),
 'C3': ('C', '100n', {'1': '+12V', '2': G}), 'C4': ('C', '100n', {'1': G, '2': '-12V'}), 'C5': ('C', '100n', {'1': 'VBUS', '2': G}),
 'A': ('pico', 'Pico 2, sender', {'GP0 (1)': 'DATA', 'GP2 (4)': 'CLK', 'GP3 (5)': 'REF_TX', 'GND (3)': G}),
 'B': ('pico', 'Pico 2, receiver', {'GP1 (2)': 'DATA_N', 'GP6 (9)': 'CLK_N', 'GP7 (10)': 'REF_RX', 'GP8 (11)': 'TRIG_N', 'GP22 (29)': G, 'GND (28)': G, '3V3 (36)': '+3V3', 'VBUS (40)': 'VBUS'}),
 'U1': ('TL072', 'TL072', {'3': 'MIX', '2': 'FB', '1': 'DRIVE', '5': 'MULT_IN', '6': 'FOLLOW', '7': 'FOLLOW', '8': '+12V', '4': '-12V'}),
 'R1': ('R', '33k', {'1': 'CLK', '2': 'MIX'}), 'R2': ('R', '56k', {'1': 'DATA', '2': 'MIX'}),
 'R3': ('R', '4.7k', {'1': 'FB', '2': 'DRIVE'}), 'R4': ('R', '3.3k', {'1': 'FB', '2': G}), 'R5': ('R', '1k', {'1': 'DRIVE', '2': 'LINK_OUT'}),
 'J2': ('jack', 'LINK OUT', {'T': 'LINK_OUT', 'S': G}),
 'J3': ('jack', 'MULT IN', {'T': 'MULT_IN', 'S': G}), 'R6': ('R', '100k', {'1': 'MULT_IN', '2': G}), 'R7': ('R', '1k', {'1': 'FOLLOW', '2': 'MULT_OUT'}),
 'J4': ('jack', 'MULT OUT', {'T': 'MULT_OUT', 'S': G}),
 'J5': ('jack', 'LINK IN', {'T': 'LINK_IN', 'S': G}), 'R8': ('R', '68k', {'1': 'LINK_IN', '2': 'SENSE'}), 'R9': ('R', '33k', {'1': 'SENSE', '2': G}),
 'U2': ('LM393', 'LM393', {'3': 'TH_CLK', '2': 'SENSE', '1': 'CLK_N', '5': 'TH_DATA', '6': 'SENSE', '7': 'DATA_N', '8': 'VBUS', '4': G}),
 'R10': ('R', '27k', {'1': '+3V3', '2': 'TH_CLK'}), 'R11': ('R', '5.6k', {'1': 'TH_CLK', '2': G}), 'R12': ('R', '120k', {'1': 'TH_CLK', '2': 'CLK_N'}), 'R13': ('R', '2.2k', {'1': '+3V3', '2': 'CLK_N'}),
 'R14': ('R', '10k', {'1': '+3V3', '2': 'TH_DATA'}), 'R15': ('R', '18k', {'1': 'TH_DATA', '2': G}), 'R16': ('R', '120k', {'1': 'TH_DATA', '2': 'DATA_N'}), 'R17': ('R', '2.2k', {'1': '+3V3', '2': 'DATA_N'}),
 'R18': ('R', '100k', {'1': 'LINK_IN', '2': 'BASE'}), 'R19': ('R', '100k', {'1': 'BASE', '2': G}), 'D3': ('diode', '1N4148', {'A': G, 'K': 'BASE'}),
 'Q1': ('npn', '2N3904', {'B': 'BASE', 'C': 'TRIG_N', 'E': G}), 'R20': ('R', '10k', {'1': '+3V3', '2': 'TRIG_N'}),
 'R21': ('R', '1k', {'1': 'REF_TX', '2': 'REF_RX'}),
}
nets = {}
for ref, (_, _, pins) in PARTS.items():
    for p, n in pins.items(): nets.setdefault(n, []).append((ref, p))

# ---------- simulation ----------
CABLE = 150e-12; HIGH = 2500e-6; START = 100e-6
CHAINS = {'direct': 'Straight cable, 1 m', 'mult': 'Through the TL072 mult', 'two': 'TL072 mult, then another', 'slow': 'A slow op-amp mult (0.3 V/µs)', 'logic': 'A logic buffer (5 V gate)'}
num = lambda v: float(v[:-1])*{'k': 1e3, 'n': 1e-9, 'u': 1e-6}[v[-1]]
def burst(rate, seed):
    R = random.Random(seed); n = int(2.2e-3*rate/10); out = protocol.tempo(90, 96, 140)
    while n-len(out) >= 5: out += protocol.frame(1, protocol.PATTERN, R.randbytes(min(22, n-len(out)-5)))
    return out
def simulate(job):
    chain, rate, seed, tol, cap = job; R = random.Random(seed*977+1); w = lambda x: x*(1+R.uniform(-tol, tol))
    msg = burst(rate, seed); vio = 3.3*(1+R.uniform(-1, 1)*(.03 if tol else 0)); rail = 12*(1+R.uniform(-1, 1)*(.04 if tol else 0))
    def pwl(ev):
        pts, v = [(0, 0)], 0
        for t, x in ev:
            if x != v: pts += [(t, v*vio), (t+20e-9, x*vio)]; v = x
        return 'PWL('+' '.join(f'{t:.9g} {v:.5g}' for t, v in pts)+')'
    ev, t = [], START+200e-6
    for b in msg:
        for bit in [0]+[b >> i & 1 for i in range(8)]+[1]: ev.append((t, 1-bit)); t += 1/rate
    L = ['* bench', f'Vp n_+12IN 0 {rail}', f'Vn n_-12IN 0 {-rail}', f'V3 n_+3V3 0 {vio}', f'V5 n_VBUS 0 {5+(R.uniform(-.5, .25) if tol else 0)}',
         f'Vc gc 0 {pwl([(START, 1), (START+HIGH, 0)])}', 'Rgc gc n_CLK 40', f'Vd gd 0 {pwl(ev)}', 'Rgd gd n_DATA 40',
         '.model QN NPN(Is=6.734f Bf=300 Br=0.737 Vaf=74 Cje=4.5p Cjc=3.6p Tf=301p Tr=239n Rb=10 Rc=1 Ikf=66m)', '.model diode D(Is=2.5n N=1.75 Rs=.6 Cjo=4p Tt=6n)',
         '.model schottky D(Is=1u N=1.05 Rs=.05 Cjo=110p)', '.model SW SW(Ron=60 Roff=100meg Vt=0 Vh=.1)']
    nn = lambda n: '0' if n == G else 'n_'+n
    def opamp(k, p, m, o, hi, lo, slew=8., gbw=3e6, off=0.):
        gm = 2*math.pi*gbw*1e-9; i = slew*1e-3
        return [f'Bo{k} 0 x{k} I={i:.6g}*tanh({gm/i:.6g}*(V({p})-V({m})+{off:.4g}))-(V(x{k})>V({hi})-1.5 ? (V(x{k})-V({hi})+1.5)*.1 : 0)-(V(x{k})<V({lo})+1.5 ? (V(x{k})-V({lo})-1.5)*.1 : 0)',
                f'Cx{k} x{k} 0 1n', f'Rx{k} x{k} 0 1e8', f'Eo{k} y{k} 0 x{k} 0 1', f'Ro{k} y{k} {o} 100', f'Ci{k} {p} 0 5p', f'Cj{k} {m} 0 5p']
    def comp(k, p, m, o, off):   # about 0.6 us with a large input step, slower with a small one
        return [f'Bk{k} 0 z{k} I=1e-3*tanh((V({m})-V({p})+{off:.4g})/5e-3)-(V(z{k})>1 ? (V(z{k})-1)*.01 : 0)-(V(z{k})<-1 ? (V(z{k})+1)*.01 : 0)', f'Cz{k} z{k} 0 .6n', f'Rz{k} z{k} 0 1e7',
                f'Sk{k} {o} 0 z{k} 0 SW', f'Ck{k} {p} 0 5p', f'Cm{k} {m} 0 3p']
    for ref, (kind, val, p) in PARTS.items():
        q = {a: nn(b) for a, b in p.items()}
        if kind == 'R': L.append(f'{ref} {q["1"]} {q["2"]} {w(num(val)):.6g}')
        elif kind == 'C': L.append(f'{ref} {q["1"]} {q["2"]} {num(val):.4g}')
        elif kind == 'elco': L.append(f'{ref} {q["+"]} {q["-"]} {num(val):.4g} IC=0')
        elif kind in ('diode', 'schottky'): L.append(f'{ref} {q["A"]} {q["K"]} {kind}')
        elif kind == 'npn': L.append(f'{ref} {q["C"]} {q["B"]} {q["E"]} QN')
        elif kind == 'TL072':
            o = lambda: R.uniform(-.01, .01) if tol else 0
            slow = dict(slew=.3, gbw=.7e6) if chain == 'slow' else {}
            L += opamp('a', q['3'], q['2'], q['1'], q['8'], q['4'], off=o())
            L += opamp('b', q['5'], q['6'], q['7'], q['8'], q['4'], off=o(), **slow)
        elif kind == 'LM393':
            o = lambda: R.uniform(-.007, .007) if tol else 0
            L += comp('a', q['3'], q['2'], q['1'], o())+comp('b', q['5'], q['6'], q['7'], o())
    for n in nets:               # breadboard strays
        if n not in (G, '+12IN', '-12IN', '+12V', '-12V', '+3V3', 'VBUS'): L.append(f'Cs_{n} n_{n} 0 5p')
    wire = lambda k, a, b: [f'Cw{k} {a} 0 {cap*CABLE:.4g}', f'Rw{k} {a} {b} .1']
    if chain == 'direct': L += wire(1, 'n_LINK_OUT', 'n_LINK_IN')+['Rnc n_MULT_IN 0 1k']
    elif chain in ('mult', 'slow'): L += wire(1, 'n_LINK_OUT', 'n_MULT_IN')+wire(2, 'n_MULT_OUT', 'n_LINK_IN')
    elif chain == 'two': L += wire(1, 'n_LINK_OUT', 'n_MULT_IN')+wire(2, 'n_MULT_OUT', 'm2')+['Rm2 m2 0 100k']+opamp('c', 'm2', 'o2', 'o2', 'n_+12V', 'n_-12V')+['Rm3 o2 q2 1k']+wire(3, 'q2', 'n_LINK_IN')
    else: L += wire(1, 'n_LINK_OUT', 'lg')+['Rlg lg 0 100k', 'Blg lo 0 V=2.5+2.5*tanh(20*(V(lg)-1.8))', 'Rlo lo q2 1k', 'Rnc n_MULT_IN 0 1k']+wire(2, 'q2', 'n_LINK_IN')
    see = ['n_LINK_IN', 'n_CLK_N', 'n_DATA_N', 'n_TRIG_N', 'n_SENSE', 'n_LINK_OUT']
    with tempfile.TemporaryDirectory() as d:
        v = ' '.join(f'v({n})' for n in see)
        L += ['.options reltol=2e-3 abstol=1n vntol=20u method=gear', '.tran 0.2u 2.9m 0 0.4u', '.control', 'set wr_singlescale', 'set wr_vecnames', 'run', f'linearize {v}', f'wrdata o {v}', 'quit', '.endc', '.end']
        (Path(d)/'d.cir').write_text('\n'.join(L)); p = subprocess.run(['ngspice', '-b', 'd.cir'], cwd=d, capture_output=True, text=True, timeout=110)
        if not (Path(d)/'o').exists(): raise RuntimeError(p.stdout[-1500:]+p.stderr[-1500:])
        T, link, clk, data, trig, sense, out = zip(*[map(float, r.split()) for r in (Path(d)/'o').read_text().splitlines()[1:]])
    def edges(v, lo=.8, hi=2.0):    # RP2350 input: low below 0.8 V, high above 2.0 V
        s, e = v[0] > hi, []
        for t, x in zip(T, v):
            if (x < lo) if s else (x > hi): s = not s; e.append((t, s))
        return e
    c, g, dd = edges(clk), edges(trig), edges(data); r = dict(chain=chain, rate=rate, clocks=sum(not s for _, s in c), triggers=sum(not s for _, s in g))
    at = lambda e, k: (e[k][0] if len(e) > k else float('nan'))
    r['clk_us'] = ((at(c, 0)-START)*1e6, (at(c, 1)-START-HIGH)*1e6); r['trig_us'] = ((at(g, 0)-START)*1e6, (at(g, 1)-START-HIGH)*1e6)
    mid = [x for t, x in zip(T, link) if START+20e-6 < t < START+190e-6]; r['five'] = sum(mid)/len(mid); r['eight'] = max(link)
    # Decode like the PIO receiver, and measure how far any edge strays from its ideal place in the byte.
    got, i, stray = [], 0, 0.
    level = lambda t: next((s for tt, s in reversed(dd) if tt <= t), True)
    while i < len(dd):
        t0, s = dd[i]
        if s: i += 1; continue
        got.append(sum(level(t0+(b+1.5)/rate) << b for b in range(8)))
        while i < len(dd) and dd[i][0] < t0+9.5/rate: x = (dd[i][0]-t0)*rate; stray = max(stray, abs(x-round(x))); i += 1
    r['ok'] = bytes(got) == msg; r['stray'] = stray if r['ok'] else None
    fall = [(t-START-200e-6)*1e6 for t, s in dd if not s][:1]; r['data_us'] = fall[0] if fall else None
    if r['ok']:     # delay of each data edge against the pin that caused it
        want = [e for k, e in enumerate(ev) if e[1] != (ev[k-1][1] if k else 0)]
        r['data_dn'] = max(a[0]-b[0] for a, b in zip(dd, want) if b[1])*1e6; r['data_up'] = max(a[0]-b[0] for a, b in zip(dd, want) if not b[1])*1e6
    return r

if __name__ == '__main__':
    if (HERE/'draw.py').exists(): import draw; draw.main(PARTS, nets, HERE)
    if sys.argv[1:] == ['draw']: sys.exit()
    rates = [62500, 125000, 250000, 500000]
    jobs = [(c, r, 1, 0, 1) for c in CHAINS for r in rates]+[('mult', 125000, s, .05, 3) for s in range(2, 26)]+[('direct', 125000, s, .05, 3) for s in range(26, 38)]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as ex: res = list(ex.map(simulate, jobs))
    print('Nominal parts, 1 m cables')
    for c in CHAINS:
        q = [r for r in res[:len(CHAINS)*4] if r['chain'] == c]; r = q[1]
        print(f"  {CHAINS[c]:32}", 'data', ' '.join('yes' if x['ok'] else 'no ' for x in q), f"| levels {r['five']:.2f} {r['eight']:.2f} V | clock edge {r['clk_us'][0]:.2f} us, end {r['clk_us'][1]:+.2f} | clocks {r['clocks']} triggers {r['triggers']} | trig {r['trig_us'][0]:.2f} {r['trig_us'][1]:.2f}",
              f"| data fall {r['data_dn']:.2f} rise {r['data_up']:.2f} us, strays {r['stray']*100:.0f}% of a bit" if r['ok'] else '')
    mc = res[len(CHAINS)*4:]; good = [r for r in mc if r['ok']]
    print(f"125 kbit/s with 5% resistors, 3x cable, 3.3 V +/-3%, 12 V +/-4%, worst op-amp and comparator offsets: data {len(good)}/{len(mc)}, one clock {sum(r['clocks'] == 1 for r in mc)}/{len(mc)}, one trigger {sum(r['triggers'] == 1 for r in mc)}/{len(mc)}, worst stray {max(r['stray'] for r in good)*100:.0f}% of a bit, levels {min(r['five'] for r in mc):.2f}-{max(r['five'] for r in mc):.2f} and {min(r['eight'] for r in mc):.2f}-{max(r['eight'] for r in mc):.2f} V")
