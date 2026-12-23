"""Summary of the control-node and headphone field results (not covered by xtalk.py)."""
import glob, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xtalk import classify, OUT
F = 20e3
def db(cm, r):
    x = 2 * math.pi * F * cm * 1e-12 * r
    return 20 * math.log10(x) if x > 0 else -999
for lay, keys in (('P4', ('p4-face', 'p4-engine')), ('CL', ('cl-control', 'cl-main'))):
    res = {}
    for f in glob.glob(os.path.join(OUT, 'field', '*.json')):
        o = json.load(open(f))
        if o['board'] in keys:
            r = res.setdefault(o['victim'], {})
            for k, v in o['mutual_pF'].items():
                r[k] = r.get(k, 0) + v
            r['__self'] = r.get('__self', 0) + o['self_pF']
    print('=====', lay)
    for title, pat, R in (('control node Ux02C/D + (33k summing; 16.5 mV per dB after gain 2)', r'^Net-\(U[1-6]02[CD]-\+\)$', 8.25e3),
                          ('HPT (pot top, source 56k // pot 10k = 8.5k)', r'^HPT_[LR]$', 8.5e3),
                          ('pot wiper (up to 2.5k)', r'^Net-\(RV701[AB]-W\)$', 2.5e3)):
        vs = sorted(v for v in res if re.match(pat, v))
        print('--', title, len(vs), 'nets; self C max %.2f pF' % max(res[v]['__self'] for v in vs) if vs else '-- %s none' % title)
        rows = []
        for v in vs:
            for a, cm in res[v].items():
                if a.startswith('__') or a == 'GND' or a.startswith('unconnected'):
                    continue
                rows.append((cm, v, a, classify(a)[0]))
        rows.sort(reverse=True)
        seen = set()
        n = 0
        for cm, v, a, k in rows:
            key = (k, a if k == 'supply' else '')
            if key in seen:
                continue
            seen.add(key)
            print('    %-8s %.4f pF  %6.1f dB   %s <- %s' % (k, cm, db(cm, R), v, a))
            n += 1
            if n > 9:
                break
