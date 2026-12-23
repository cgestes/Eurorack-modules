"""Stack mating: every pin of the stack connectors on the front board against the pin at the same position on the rear board."""
import json, math, os, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
for lay, front, rear in (('P5', 'p5-face', 'p5-engine'), ('CL', 'cl-control', 'cl-main')):
    F = json.load(open(os.path.join(OUT, 'dump', front + '.json')))
    R = json.load(open(os.path.join(OUT, 'dump', rear + '.json')))
    print('=' * 10, lay, 'edge bbox front', [round(x, 2) for x in F['edge_bbox']], 'rear', [round(x, 2) for x in R['edge_bbox']])
    fp = {f['ref']: f for f in F['footprints'] if f['ref'] in ('J709', 'J710', 'J711', 'J712')}
    rp = {f['ref']: f for f in R['footprints'] if f['ref'] in ('J709', 'J710', 'J711', 'J712')}
    for name, d in (('front', fp), ('rear', rp)):
        for r, f in sorted(d.items()):
            xs = [p['pos'][0] for p in f['pads']]; ys = [p['pos'][1] for p in f['pads']]
            p0 = f['pads'][0]
            print('  %-5s %s %-12s %-28s side %s pads %d x %.2f..%.2f y %.2f..%.2f pad %s drill %s shape %s' % (name, r, f['value'], f['fpid'], f['layer'], len(f['pads']), min(xs), max(xs), min(ys), max(ys), [round(v, 2) for v in p0['size']], [round(v, 2) for v in p0['drill']], p0['shape']))
    rpads = [(f['ref'], p) for f in rp.values() for p in f['pads']]
    ok = bad = 0
    rows = []
    used = set()
    for r, f in sorted(fp.items()):
        for p in f['pads']:
            best = min(rpads, key=lambda q: math.hypot(q[1]['pos'][0] - p['pos'][0], q[1]['pos'][1] - p['pos'][1]))
            dist = math.hypot(best[1]['pos'][0] - p['pos'][0], best[1]['pos'][1] - p['pos'][1])
            same = best[1]['net'] == p['net'] and dist < 0.01
            used.add((best[0], best[1]['num']))
            ok += same; bad += not same
            rows.append((r, int(p['num']), p['net'], best[0], int(best[1]['num']), best[1]['net'], dist, same, p['pos']))
    print('  mated pins %d, same net and same position %d, mismatches %d, rear pins never matched %d' % (len(rows), ok, bad, len(rpads) - len(used)))
    for row in rows:
        if not row[7]:
            print('   MISMATCH', row)
    if '-v' in sys.argv:
        for row in rows:
            print('   %s.%-2d %-18s | %s.%-2d %-18s  d %.3f  panel (%.2f, %.2f)' % (row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[8][0] - 100, row[8][1] - 40))
