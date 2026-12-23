#!/usr/bin/env python3
"""Transient check of Doseur CV hard-left BAL. Pass TI's SBOMAG1E ZIP as the argument.

Uses the TLV9062 PSpice macro provided on TI's TLV9064 page, once per amplifier.
It cannot model interaction between amplifiers in a single package. See ../README.md.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

sys.dont_write_bytecode = True
CHECKS = Path(__file__).resolve().parent
sys.path[:0] = [str(CHECKS), str(CHECKS.parents[1] / 'tools')]
import verify
import values as v


def simulate(net, model):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / 'tlv.lib').write_bytes(model)
        (tmp / '.spiceinit').write_text('set ngbehavior=ps\n')
        (tmp / 'test.cir').write_text('\n'.join(net + ['quit', '.endc', '.end', '']))
        result = subprocess.run(['ngspice', '-b', 'test.cir'], cwd=tmp, text=True, timeout=100,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if result.returncode or re.search(r'failed|aborted|fatal|error:', result.stdout, re.I):
            raise RuntimeError(result.stdout[-2000:])
        return {key:float(x) for key,x in re.findall(r'(?m)^([a-z][a-z_0-9]*)\s+=\s+([-+.\deE]+)', result.stdout)}


def balance(t, model, normal):
    # Reconstruct the first Doseur CV channel and shared references from KiCad pin nets.
    nodes = sorted(set(n for pins in t.pin.values() for n in pins.values()))
    names = {net:f'n{i}' for i,net in enumerate(nodes)}
    names.update({'GND':'0', '+5C':'v5', 'CV1L':'left', 'CV1R':'right'})
    name = names.__getitem__
    net = ['* Doseur CV, one channel, fixed 5 V rail', '.include tlv.lib', v.spice(), 'V5 v5 0 {vcc}']
    for ref, pins in t.pin.items():
        if re.fullmatch(r'[RC]1\d\d|R70[1-5]|C70[12]',ref):
            net.append(f'{ref} {name(pins["1"])} {name(pins["2"])} {v.num(t.val[ref])}')
        if re.fullmatch(r'D1\d\d',ref):
            for a,k in verify.PAIR[t.val[ref]]:
                net.append(f'{ref}_{a}{k} {name(pins[a])} {name(pins[k])} Dsch')
    amp = lambda pin:name(t.pin['U101'][str(pin)])
    for p,n,o in verify.QUAD:
        plus = 'pin5' if p==5 else amp(p)
        net.append(f'X{o} {plus} {amp(n)} v5 0 {amp(o)} TLV9062')
    bal = name(t.jack('bcv1','T'))
    vca = name(t.jack('vca1','T'))
    wiper = name(t.jack('bal1',2))
    net += [f'Vsense {amp(5)} pin5 0', f'Rcw v5 {wiper} {{pot_bal}}', f'Rccw {wiper} 0 .01',
            f'Vbal {bal} 0 PWL(0 0 100u 0 600u -5 850u -5 1350u 0 1500u 0 1600u 5 2m 5)',
            f"Rnorm {vca} {name(t.jack('vca1','TN'))} .01" if normal else f'Vvca {vca} 0 2.5']
    # Level full and mute open. Include the mixer input filter and two grounded sum legs.
    for s in ('left','right'):
        net += [f'R{s} {s} 0 {{r_cvpd}}', f'Rf{s} {s} f{s} {{r_cvf}}',
                f'Cf{s} f{s} 0 {{c_cvf}}', f'Rleg{s} f{s} 0 {{1.5*r_leg}}']
    # Start with charged reference capacitors to isolate BAL motion from power-up.
    mid = v.VCC / (1 + v.num(v.R_MIDT) / v.num(v.R_MIDB))
    knee = v.VCC / (1 + v.num(v.R_KNT) / v.num(v.R_KNB) + v.num(v.R_KNT) / v.num(v.R_KNTRIM))
    net += [f'.ic v({amp(3)})={mid} v({amp(10)})={knee}',
            '.options method=gear reltol=0.001 abstol=1e-10 vntol=1e-5 itl4=100',
            '.control', 'tran 0.5u 2m uic',
            f'meas tran knee find v({amp(10)}) at=800u',
            f'meas tran mid find v({amp(3)}) at=800u',
            'meas tran initial find v(left) at=90u',
            'meas tran lower min v(left) from=100u to=1490u',
            'meas tran upper max v(left) from=100u to=1490u',
            'meas tran grpin find v(pin5) at=800u',
            'meas tran grlo min v(pin5) from=90u to=2m',
            'meas tran grhi max v(pin5) from=90u to=2m',
            'meas tran current find i(Vsense) at=800u',
            'meas tran off find v(right) at=800u',
            'meas tran reopened find v(right) at=1990u']
    r = simulate(net, model)
    if abs(r['mid'] - mid) > .001 or abs(r['knee'] - knee) > .001:
        raise RuntimeError(f"Check reference initialization: {r}")
    return r


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path, help='TI SBOMAG1E ZIP containing tlv9062.lib')
    args = parser.parse_args()
    with ZipFile(args.zip) as package:
        model = package.read('tlv9062.lib')
    with tempfile.TemporaryDirectory() as td:
        project, xml = verify.export('B-CV', Path(td))
        t = verify.Module('B-CV',project,xml,json.loads((CHECKS/'baseline.json').read_text()))
    for normal in (True, False):
        r = balance(t, model, normal)
        movement = max(abs(r[edge] - r['initial']) for edge in ('upper', 'lower'))
        print(f"VCA {'normalled' if normal else '2.5 V'}, BAL 0 to -5 V and back at hard left. "
              f"CV L baseline {1000*r['initial']:.2f} mV, max deviation {1e3*movement:.4f} mV. "
              f"GR input {r['grpin']:.3f} V, clamp current magnitude {1e6*abs(r['current']):.1f} uA. "
              f"CV R {r['off']:.3f} V, then {r['reopened']:.3f} V with BAL +5 V.")
        if r['grlo'] < -.1 or r['grhi'] > v.VCC + .1 or abs(r['current']) > 1e-6:
            raise RuntimeError(f"GR input outside limits: {r}")
        if abs(r['grpin']) > .01 or movement > .005 or r['off'] < 4.5 or abs(r['initial'] - r['reopened']) > .005:
            raise RuntimeError("Unexpected command movement or missing recovery")
    print("Model passes the 5 mV movement test. GR input stays within range at hard left. Verify the physical quad.")
