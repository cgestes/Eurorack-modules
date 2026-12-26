#!/usr/bin/env python3
"""LINK on one cable: a clock edge plus a fast data burst, through cables and mults.
Needs ngspice. Standard library only. Writes results.json and Link-simulation.html (about 15 s on 8 cores)."""
import base64, json, math, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import protocol
HERE = Path(__file__).resolve().parent
CABLE = 150e-12          # F per metre. Assumed typical patch cable.
START = 100e-6           # clock edge
EDGE = 1e-6              # driver rise and fall time, softened on purpose
RATES = [62500, 125000, 250000, 500000]
CASES = {                # stages between the clock module and Rastouille
 'direct':   ('Direct cable, 1 m', [('cable', 1)]),
 'long':     ('Direct cable, 3 m', [('cable', 3)]),
 'passive':  ('Passive mult, 4 cables and loads', [('split', 4)]),
 'tl072':    ('Buffered mult, TL072', [('cable', 1), ('op', 8, 3e6), ('cable', 1)]),
 'tl072x4':  ('Buffered mult, then passive split to 4', [('cable', 1), ('op', 8, 3e6), ('split', 4)]),
 'two':      ('Two buffered mults in a row', [('cable', 1), ('op', 8, 3e6), ('cable', 1), ('op', 8, 3e6), ('cable', 1)]),
 'slow':     ('Buffered mult, slow op-amp (0.3 V/µs)', [('cable', 1), ('op', .3, .7e6), ('cable', 1)]),
 'logic':    ('Logic buffer that rebuilds a 5 V gate', [('cable', 1), ('gate',), ('cable', 1)]),
}
SHAPES = {'above': dict(base=5, data=8, trip=6.5, high=2.5e-3, first=200e-6, room=2.2e-3),   # data on the high part
          'below': dict(base=0, data=-3, trip=-1.5, high=1e-3, first=1.2e-3, room=2.2e-3)}   # data after the pulse

def payload(n, seed=1):
    """Real LINK frames that exactly fill a pulse."""
    R = random.Random(seed); out = b''
    while n:
        size = n if n <= protocol.ROOM else min(protocol.ROOM, n-5)
        out += protocol.frame(R.randrange(16), protocol.PATTERN, R.randbytes(size-5)); n -= size
    return out

def drive(shape, rate, data=True, seed=1):
    """PWL points and the bytes sent. UART 8N1: idle and 1 = base level, 0 = data level."""
    s = SHAPES[shape]; ev = [(START, 5)]
    n = int(s['room']*rate/10) if data else 0
    msg = payload(n, seed) if n else b''
    t = START+s['first']
    if s['base'] == 0: ev.append((START+s['high'], 0))
    for b in msg:
        for bit in [0]+[b >> i & 1 for i in range(8)]+[1]:
            ev.append((t, s['base'] if bit else s['data'])); t += 1/rate
    if s['base']: ev.append((START+s['high'], 0))
    pts = [(0, 0)]; v = 0
    for t, new in ev:
        if new != v: pts += [(t, v), (t+EDGE, new)]; v = new
    return pts, msg

def deck(case, shape, rate, data, out, seed=1, cable=1.):
    CABLE = globals()['CABLE']*cable
    pts, msg = drive(shape, rate, data, seed)
    L = ['* LINK', 'Vin src 0 PWL('+'\n+ '.join(f'{t:.9g} {v}' for t, v in pts)+')', 'Rdrv src a0 1k']
    node, k = 'a0', 0
    for st in CASES[case][1]:
        k += 1
        if st[0] == 'cable': L.append(f'Cc{k} {node} 0 {st[1]*CABLE:.4g}')
        elif st[0] == 'split': # passive: other cables and 100k modules hang on the node
            L += [f'Cc{k} {node} 0 {st[1]*CABLE:.4g}', f'Rl{k} {node} 0 {100e3/(st[1]-1):.6g}']
        elif st[0] == 'op':    # follower: one pole, slew limit, 1k output resistor
            gm = 2*math.pi*st[2]*1e-9; imax = st[1]*1e6*1e-9
            L += [f'Rin{k} {node} 0 100k', f'Bop{k} 0 o{k} I={imax:.6g}*tanh({gm/imax:.6g}*(V({node})-V(o{k})))',
                  f'Co{k} o{k} 0 1n', f'Rol{k} o{k} 0 1e9', f'Ro{k} o{k} a{k} 1k']; node = f'a{k}'
        elif st[0] == 'gate':
            L += [f'Rin{k} {node} 0 100k', f'Bg{k} o{k} 0 V=2.5+2.5*tanh(20*(V({node})-1.8))', f'Ro{k} o{k} a{k} 1k']; node = f'a{k}'
    L += [f'Rload {node} 0 100k', f'Rrx {node} rx 22k', 'Crx rx 0 10p', 'Vp12 p12 0 11.6', 'Vn12 n12 0 -11.6', 'V3 p3 0 3.3',
          '.model Q3904 NPN(Is=6.734f Bf=300 Br=0.737 Vaf=74 Cje=4.5p Cjc=3.6p Tf=301p Tr=239n Rb=10 Rc=1 Ikf=66m)',
          '.model D4148 D(Is=2.5n N=1.75 Rs=.6 Cjo=4p Tt=6n)']
    tap = lambda n: L.append(f'E{n} e{n} 0 {node} 0 1\nRe{n} e{n} j{n} 1k')
    tap('s7')                  # Rastouille S7 TRIG: 100k/100k, 1N4148, MMBT3904, 10k to 3V3
    L += ['Rs1 js7 bs7 100k', 'Rs2 bs7 0 100k', 'Ds7 0 bs7 D4148', 'Qs7 cs7 bs7 0 Q3904', 'Rs3 p3 cs7 10k', 'Cs7 cs7 0 10p']
    tap('nlc')                 # NLC clock input: 10k/100k into an open-loop TL072, about 1.05 V reference
    gm = 2*math.pi*3e6*1e-9
    L += ['Rn1 jnlc inlc 10k', 'Rn2 inlc 0 100k', 'Cn1 inlc 0 10p',
          'Bnlc 0 onlc I=8e-3*tanh(%.6g*(V(inlc)-1.05)/8e-3)+(V(onlc)>10 ? -(V(onlc)-10)*0.1 : 0)+(V(onlc)<-10 ? -(V(onlc)+10)*0.1 : 0)' % gm, 'Cnlc onlc 0 1n']
    tap('bon')                 # Bongo Fury TRIG: 10k + 100n, 10n edge coupling, diode clamp and steering
    L += ['Rb1 jbon lp 10k', 'Cb1 lp 0 100n', 'Rb2 lp 0 100k', 'Cb2 lp ed 10n', 'Db1 0 ed D4148', 'Db2 ed rect D4148', 'Rb3 rect 0 43k']
    tap('ac')                  # Generic worst case: unfiltered 1n edge coupling into a transistor
    L += ['Ca1 jac ea 1n', 'Ra1 ea 0 100k', 'Da1 0 ea D4148', 'Ra2 ea ba 47k', 'Qa ca ba 0 Q3904', 'Ra3 p3 ca 10k', 'Ca2 ca 0 10p']
    L += [f'Cx {node} vic 30p', 'Rv vic 0 1k', 'Cv vic 0 150p', # audio cable alongside: 30 pF coupling, 1k source
          'Ev1 f0 0 vic 0 1', 'Rf1 f0 f1 1k', 'Cf1 f1 0 7.96n', 'Ef2 f2 0 f1 0 1', 'Rf2 f2 f3 1k', 'Cf2 f3 0 7.96n']
    stop = 3.8e-3
    L += ['.options reltol=1e-3 abstol=1n vntol=10u method=gear', f'.tran 0.5u {stop} 0 0.5u', '.control', 'set wr_singlescale', 'set wr_vecnames', 'run',
          'linearize v(rx) v(cs7) v(onlc) v(rect) v(ca) v(f3) v(%s)' % node, f'wrdata {out} v(rx) v(cs7) v(onlc) v(rect) v(ca) v(f3) v({node})', 'quit', '.endc', '.end']
    return '\n'.join(L), msg

def schmitt(v, lo, hi, state=False):
    out = []
    for x in v:
        state = x > lo if state else x > hi
        out.append(state)
    return out
rises = lambda d: sum(b and not a for a, b in zip(d, d[1:]))

def decode(t, v, shape, rate, count, offset=0.):
    s = SHAPES[shape]; sg = 1 if s['data'] > s['base'] else -1
    act = schmitt([sg*(x+offset-s['trip']) for x in v], -.25, .25)  # True = data level = 0 bit
    dt = t[1]-t[0]; i = 1; got = []
    t0 = next((k for k, x in enumerate(v) if x > 2), None)
    if t0 is None: return b''
    i = t0+int((s['first']-60e-6)/dt)
    while len(got) < count and i < len(v)-1:
        if act[i] and not act[i-1]:
            at = [i+int((j+.5)/rate/dt) for j in range(10)]
            if at[-1] >= len(v): break
            b = [not act[k] for k in at]
            if b[0] or not b[9]: i += 1; continue
            got.append(sum(x << j for j, x in enumerate(b[1:9]))); i = at[-1]
        i += 1
    return bytes(got)

def run(job):
    case, shape, rate, data, *extra = job; seed, cable = extra or (1, 1.)
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)/'o'; text, msg = deck(case, shape, rate, data, out, seed, cable); (Path(d)/'d.cir').write_text(text)
        p = subprocess.run(['ngspice', '-b', 'd.cir'], cwd=d, capture_output=True, text=True, timeout=120)
        if not out.exists(): raise RuntimeError(f'{job}\n{p.stdout[-1500:]}{p.stderr[-1500:]}')
        rows = [list(map(float, r.split())) for r in out.read_text().splitlines()[1:]]
    t, rx, s7, nlc, rect, ac, aud, node = zip(*rows)
    s = SHAPES[shape]; cross = lambda seq, lv, up, k=0: next((t[i] for i in range(max(1, k), len(seq)) if (seq[i-1] < lv <= seq[i] if up else seq[i-1] > lv >= seq[i])), None)
    high = max(rx); r = dict(case=case, shape=shape, rate=rate, data=data, bytes=len(msg), high=round(high, 2))
    if high < 2: return r, None
    up = cross(rx, 2, True); r['edge_us'] = round((up-START)*1e6, 2)
    late = int((s['high']-50e-6+START)/(t[1]-t[0])); dn = cross(rx, 2, False, late); r['width_err_us'] = round((dn-up-s['high'])*1e6, 2)
    r['ok'] = data and all(decode(t, rx, shape, rate, len(msg), o) == msg for o in (-.4, 0, .4))
    # Damaged data must never come out as a frame that was not sent.
    sent = protocol.frames(msg)
    r['wrong_frames'] = sum(f not in sent for o in (-.4, 0, .4) for f in protocol.frames(decode(t, rx, shape, rate, len(msg), o))) if data else 0
    r['ok_nominal'] = data and decode(t, rx, shape, rate, len(msg)) == msg
    # one accepted trigger expected from each of these inputs
    r['triggers'] = {'Rastouille S7 TRIG': rises([not x for x in schmitt(s7, 1.0, 2.0, True)]), 'NLC clock input': rises(schmitt(nlc, 3.5, 7)),
                     'Bongo Fury TRIG': rises(schmitt(rect, .3, .6)), 'Edge-coupled, unfiltered': rises([not x for x in schmitt(ac, 1.0, 2.0, True)]),
                     '4000 logic on 12 V, direct': rises(schmitt(node, 4.7, 7.1))}
    r['bongo_peak'] = round(max(rect), 2)
    r['audio_uV'] = round(max(map(abs, aud))*1e6, 1)
    return r, (rx, aud)

def tempo(a, b, mode, delay=0., edge=0., late=True):
    """Largest beat error, in ms at the true tempo, around a jump from a to b BPM on a beat."""
    P0, P1 = 60/a, 60/b; J = 4*P0; ppq = 1 if mode == 'beat' else 24
    truth = lambda t: t/P0 if t < J else 4+(t-J)/P1
    pulses = [k*P0/ppq for k in range(4*ppq)]+[J+k*P1/ppq for k in range(6*ppq)]
    worst, trace, k = 0., [], -1
    for i in range(int((J+3*P1)*32000)):
        t = i/32000
        while k+1 < len(pulses) and pulses[k+1]+edge <= t: k += 1
        if k < 1: continue
        age = t-(pulses[k]+edge); est = pulses[k]-pulses[k-1]
        if mode == 'link':  # told the period: before the jump, or `delay` after it
            jumped = k >= 4*ppq and (not late or k > 4*ppq or age >= delay)
            est = (P1 if jumped else P0)/ppq
        ph = (k+min(age/est, .999999))/ppq
        # The output holds this value for one 32 kHz frame: take the worse end.
        es = [(ph-truth(x))*(P0 if x < J else P1)*1e3 for x in (t, t+1/32000)]; e = max(es, key=abs)
        if t > J-P0: worst = max(worst, abs(e)); 
        if t > J-P0 and i % 32 == 0 or (abs(t-J) < .003 and i % 4 == 0): trace.append((round((t-J)*1e3, 3), round(e, 3), round(ph-4, 4)))
    return round(worst, 3), trace

if __name__ == '__main__':
    jobs = [(c, s, r, True) for c in CASES for s in SHAPES for r in RATES]+[('direct', s, 250000, False) for s in SHAPES]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as ex: done = list(ex.map(run, jobs))
    res = [r for r, _ in done]; keep = {(c, sh, r, d): w for (c, sh, r, d), (_, w) in zip(jobs, done)}; waves = {}
    for c in CASES:
        for r in (125000, 500000): waves[f'{c}/{r}'] = [round(x, 2) for x in keep[c, 'above', r, True][0]]
    # Audio pickup of the burst alone: the run with data minus the same clock without it.
    noise = {f'{sh}/{r}': round(max(abs(a-b) for a, b in zip(keep['direct', sh, r, True][1], keep['direct', sh, 250000, False][1]))*1e6)
             for sh in SHAPES for r in RATES}
    # Stress: 8 other messages, cables with 3x the capacitance.
    sj = [(c, 'above', r, True, k, 3.) for c in CASES if c != 'logic' for r in RATES for k in range(2, 10)]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as ex: sr = [x for x, _ in ex.map(run, sj)]
    stress = {c: [sum(x['ok'] for x in sr if x['case'] == c and x['rate'] == r) for r in RATES] for c in CASES if c != 'logic'}
    # A tempo frame after the 0.2 ms guard, plus 20 us to act on it.
    delays = {r: .2e-3+10*len(protocol.tempo(0, 0, 140))/r+20e-6 for r in RATES}
    jumps = {}
    for a, b in ((70, 140), (140, 70)):
        for m, z in dict(beat=('beat',), plain24=('plain',), announced=('link', 0, 9e-6, False), late_62500=('link', delays[62500], 9e-6), late_125000=('link', delays[125000], 9e-6), late_250000=('link', delays[250000], 9e-6)).items():
            e, tr = tempo(a, b, *z); jumps[f'{a}-{b}/{m}'] = dict(worst_ms=e, trace=[x for x in tr if x[0] <= 1300])
    wrong = sum(x.get('wrong_frames', 0) for x in res+sr); lost = sum(x['data'] and not x.get('ok') for x in res+sr)
    json.dump(dict(wrong_frames=wrong, runs_with_damage=lost, cases={k: v[0] for k, v in CASES.items()}, rates=RATES, results=res, burst_pickup_uV=noise, stress_of_8=stress, jump_worst_ms={k: v['worst_ms'] for k, v in jumps.items()}), open(HERE/'results.json', 'w'), indent=1)
    pack = lambda w: base64.b64encode(bytes(min(255, max(0, round((x+1)*25))) for x in w)).decode()  # 0.04 V steps from -1 V
    plot = {k: v['trace'] for k, v in jumps.items() if k.split('/')[1] in ('beat', 'plain24', 'late_125000')}
    data = json.dumps(dict(waves={k: pack(w) for k, w in waves.items()}, jumps=plot, summary=json.load(open(HERE/'results.json'))), separators=(',', ':'))
    (HERE/'Link-simulation.html').write_text((HERE/'page.in.html').read_text().replace('/*DATA*/', data))
    for s in SHAPES:
        print(f'\n{s}: decoded with +/-0.4 V offset, by rate'); 
        for c in CASES:
            q = [x for x in res if x['case'] == c and x['shape'] == s and x['data']]; m = next(x for x in q if x['rate'] == 250000)
            print(f"  {CASES[c][0]:42}", *['yes ' if x.get('ok') else 'nom ' if x.get('ok_nominal') else '-   ' for x in q], 'edge', m.get('edge_us'), 'width', m.get('width_err_us'), 'max', m['high'], list(m.get('triggers', {}).values()), 'bongo', m.get('bongo_peak'), 'audio', m.get('audio_uV'))
    for x in res:
        if not x['data']: print('clock only', x['shape'], x['triggers'], x['bongo_peak'], x['audio_uV'])
    print('runs with damaged data', lost, 'wrong frames accepted', wrong)
    print('burst pickup uV', noise); print('stress, passes of 8 by rate', stress); print({k: v['worst_ms'] for k, v in jumps.items()})
