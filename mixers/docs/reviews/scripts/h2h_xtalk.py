"""Crosstalk figures of both layouts from the field results (20 kHz), one method for both.
figure = 20 log10(2 pi f Cm R). R per node is given in the table below. Output: out/xtalk.txt and out/xtalk.json."""
import glob, json, math, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import canon
from xtalk import classify, VCA
import near as nearmod

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
F = 20e3
RAILS = ('+12A', '-12A', '+5C')


def db(cm_pf, r):
    x = 2 * math.pi * F * cm_pf * 1e-12 * r
    return 20 * math.log10(x) if x > 0 else float('-inf')


def load(keys):
    res, where = {}, defaultdict(dict)
    for f in glob.glob(os.path.join(OUT, 'field', '*__m2_d0.05.json')):      # the 2 mm, 0.05 mm set only; other meshes are sensitivity runs
        o = json.load(open(f))
        if o['board'] not in keys:
            continue
        v = canon(o['victim'])
        r = res.setdefault(v, {'__self': 0.0})
        r['__self'] += o['self_pF']
        for k, c in o['mutual_pF'].items():
            k = canon(k)
            r[k] = r.get(k, 0) + c
            if c > where[v].get(k, ('', 0))[1]:
                where[v][k] = (o['board'], c)
    return res, where


SIDE_NODES = {}
for (u, cell), (ch, side) in VCA.items():
    SIDE_NODES.setdefault(('vca', side), []).append('Net-(%s%s-IN)' % (u, cell))
for ch in range(1, 7):
    SIDE_NODES.setdefault(('iv', 'L'), []).append('Net-(U%d01B-−)' % ch)
    SIDE_NODES.setdefault(('iv', 'R'), []).append('Net-(U%d01D-−)' % ch)
    SIDE_NODES.setdefault(('in', 'L'), []).append('Net-(U%d01A-−)' % ch)
    SIDE_NODES.setdefault(('in', 'R'), []).append('Net-(U%d01C-−)' % ch)

# victim groups: title, pattern, R (ohm), note
GROUPS = [
    ('vca', 'VCA input', r'^Net-\(U70[146][A-D]-IN\)$', 20e3),
    ('iv', 'Current-to-voltage node', r'^Net-\(U[1-6]01[BD]-−\)$', 20e3),
    ('in', 'Input-stage node', r'^Net-\(U[1-6]01[AC]-−\)$', 68e3),
    ('busA', 'Bus sum node U708A/C −', r'^Net-\(U708[AC]-−\)$', 10e3),
    ('busBm', 'Bus output stage U708B/D −', r'^Net-\(U708[BD]-−\)$', 10e3),
    ('busBp', 'Bus output stage U708B/D +', r'^Net-\(U708[BD]-\+\)$', 20e3),
    ('hpt', 'Headphone feed HPT', r'^HPT_[LR]$', 8.5e3),
    ('wiper', 'Headphone pot wiper', r'^Net-\(RV701[AB]-W\)$', 2.5e3),
    ('ctlp', 'Gain-control amplifier + input (Ux02C/D)', r'^Net-\(U[1-6]02[CD]-\+\)$', 66.7e3),
    ('ctlm', 'Gain-control amplifier − input (Ux02C/D)', r'^Net-\(U[1-6]02[CD]-−\)$', 10e3),
]


def category(gkey, v, a):
    """What the aggressor is to this victim."""
    kind, ac, aside = classify(a)
    _, vc, vside = classify(v)
    if a == 'GND' or a.startswith(('nc-', 'unconnected')) or a == '':
        return None
    if kind == 'supply':
        return 'rail ' + a if a in RAILS else 'raw supply'
    if kind == 'vg':
        return 'another quiet node'
    audio = kind in ('audio_pre', 'audio_post', 'bus', 'phones')
    if gkey in ('vca', 'iv', 'in'):
        if audio or kind == 'rect':
            if ac != vc:
                return 'another channel or the bus'
            if aside and vside and aside != vside:
                return 'other side of the same channel'
            return 'own signal, same side'
    elif gkey in ('busA', 'busBm', 'busBp'):
        if kind == 'audio_pre' or (kind == 'rect' and ac != 7):
            return 'pre-fader audio (leaks past a mute)'
        if kind == 'rect':
            return 'rectified meter net'
        if audio:
            if aside and vside and aside != vside:
                return 'other side (left/right)'
            return 'own side signal'
    elif gkey in ('hpt', 'wiper'):
        if audio or kind == 'rect':
            if kind == 'phones' and aside == vside:
                return 'own side signal'
            if aside and aside != vside:
                return 'other side (left/right)'
            return 'other audio'
    elif gkey in ('ctlp', 'ctlm'):
        if audio or kind == 'rect':
            return 'audio'
        if kind == 'ctl' and ac == vc:
            return 'own control nets'
    if kind == 'switch':
        return 'switching line (mute, LED logic, comparator)'
    if kind in ('env', 'led'):
        return 'meter envelope or LED net'
    if kind == 'ctl':
        return 'control voltage of another channel' if ac != vc else 'own control nets'
    return 'other'


def place(board_keys, v, a, where):
    b = where.get(v, {}).get(a, (None,))[0]
    if b is None:
        return ''
    # near.py works on the dump names; map canonical names back for P5
    inv = {canon(n): n for n in NAMES[b]}
    try:
        (g, *rest), run = nearmod.near(b, inv.get(v, v), inv.get(a, a))
    except Exception as e:  # noqa
        return ''
    if g > 1e8:
        return '%s, no copper on a shared layer' % b
    return '%s, %s on %s, gap %.2f mm at panel (%.1f, %.1f)' % (b, rest[0], rest[1], g, rest[2][0], rest[2][1])


NAMES = {}
for k in ('p5-face', 'p5-engine', 'cl-control', 'cl-main'):
    d = json.load(open(os.path.join(OUT, 'dump', k + '.json')))
    NAMES[k] = set(t['net'] for t in d['tracks']) | set(p['net'] for f in d['footprints'] for p in f['pads'])


def main():
    out = {}
    lines = []
    P = lines.append
    for lay, keys in (('P5', ('p5-face', 'p5-engine')), ('CL', ('cl-control', 'cl-main'))):
        res, where = load(keys)
        o = out.setdefault(lay, {})
        P('=' * 24 + ' %s (%d nets solved)' % (lay, len(res)))
        for gkey, title, pat, R in GROUPS:
            vs = sorted(v for v in res if re.match(pat, v))
            cats = defaultdict(list)
            for v in vs:
                for a, cm in res[v].items():
                    if a.startswith('__'):
                        continue
                    c = category(gkey, v, a)
                    if c:
                        cats[c].append((cm, v, a))
            selfc = [res[v]['__self'] for v in vs]
            P('-- %s: %d nets, R = %.1f k. Stray capacitance of the node: max %.2f pF, mean %.2f pF' % (title, len(vs), R / 1e3, max(selfc), sum(selfc) / len(selfc)))
            og = o.setdefault(gkey, {'title': title, 'R': R, 'nets': len(vs), 'cats': {}})
            for c in sorted(cats, key=lambda c: -max(cats[c])[0]):
                rows = sorted(cats[c], reverse=True)
                cm, v, a = rows[0]
                per = {}
                for c_, v_, a_ in rows:
                    per[v_] = max(per.get(v_, 0), c_)
                pv = sorted(per.values())
                med = pv[len(pv) // 2]
                pl = place(keys, v, a, where)
                P('     %-44s worst %8.5f pF = %7.1f dB  %-18s <- %-22s median of per-net worst %7.1f dB   [%s]' % (c, cm, db(cm, R), v, a, db(med, R), pl))
                og['cats'][c] = {'cm_pF': cm, 'dB': db(cm, R), 'victim': v, 'aggressor': a, 'median_dB': db(med, R), 'where': pl,
                                 'next': [(round(c_, 5), v_, a_, round(db(c_, R), 1)) for c_, v_, a_ in rows[1:4]]}
        # ---- supply rails into the bus
        P('-- Supply rail into the bus (coherent sums, 20 kHz)')
        sup = o.setdefault('supply', {})
        for side, A, Bm, Bp in (('L', 'Net-(U708A-−)', 'Net-(U708B-−)', 'Net-(U708B-+)'), ('R', 'Net-(U708C-−)', 'Net-(U708D-−)', 'Net-(U708D-+)')):
            for rail in RAILS:
                s_iv = sum(res[n].get(rail, 0) for n in SIDE_NODES[('iv', side)])
                s_in = sum(res[n].get(rail, 0) for n in SIDE_NODES[('in', side)])
                s_vca = sum(res[n].get(rail, 0) for n in SIDE_NODES[('vca', side)])
                cA, cBm, cBp = res[A].get(rail, 0), res[Bm].get(rail, 0), res[Bp].get(rail, 0)
                muted = -20e3 * s_iv + 10e3 * cA - 10e3 * cBm + 20e3 * cBp            # pF * ohm, signed
                opened = muted + 68e3 * s_in - 20e3 * s_vca
                def d2(x):
                    x = abs(x) * 1e-12 * 2 * math.pi * F
                    return 20 * math.log10(x) if x > 0 else float('-inf')
                P('     side %s %-5s six I-V nodes %.5f pF = %7.1f dB | VCA inputs %.5f pF | input stages %.5f pF | U708 A/C- %.5f, B/D- %.5f, B/D+ %.5f pF | all paths, channels muted %7.1f dB | all paths, six channels open %7.1f dB' % (
                    side, rail, s_iv, db(s_iv, 20e3), s_vca, s_in, cA, cBm, cBp, d2(muted), d2(opened)))
                sup['%s %s' % (side, rail)] = {'iv_sum_pF': s_iv, 'iv_sum_dB': db(s_iv, 20e3), 'vca_sum_pF': s_vca, 'in_sum_pF': s_in, 'A_pF': cA, 'Bm_pF': cBm, 'Bp_pF': cBp,
                                               'muted_dB': d2(muted), 'open_dB': d2(opened)}
    open(os.path.join(OUT, 'xtalk.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(out, open(os.path.join(OUT, 'xtalk.json'), 'w'), indent=1, ensure_ascii=False)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
