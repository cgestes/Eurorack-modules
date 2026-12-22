"""Order files against the panels and against each other: placement positions, sides, BOM part numbers per reference."""
import csv, json, os, re, sys
from collections import Counter, defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'out')
JOBS = [('P5', 'p5-panel', 'src/p5/mixers/boards/B-MIX-P5/Order/CPL.csv', 'src/p5/mixers/boards/B-MIX-P5/Order/BOM.csv', 'src/p5/mixers/boards/B-MIX-P5/Hand-fit.csv'),
        ('CL', 'cl-panel', 'src/cl/mixers/kicad/B-MIX/pcba/B-MIX-cpl.csv', 'src/cl/mixers/kicad/B-MIX/pcba/B-MIX-bom.csv', 'src/cl/mixers/kicad/B-MIX/pcba/B-MIX-hand.csv')]
boms = {}
for lay, key, cpl, bom, hand in JOBS:
    d = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    fps = {f['ref']: f for f in d['footprints']}
    rows = list(csv.DictReader(open(os.path.join(ROOT, cpl))))
    worst = 0
    for r in rows:
        f = fps[r['Designator']]
        x = float(r['Mid X'].replace('mm', '')); y = float(r['Mid Y'].replace('mm', ''))
        xs = [p['pos'][0] for p in f['pads']]; ys = [p['pos'][1] for p in f['pads']]
        cx = (min(xs) + max(xs)) / 2 - 60; cy = 150 - (min(ys) + max(ys)) / 2
        # some packages are placed by body centre: accept the footprint origin as well
        e = min(max(abs(x - cx), abs(y - cy)), max(abs(x - (f['pos'][0] - 60)), abs(y - (150 - f['pos'][1]))))
        worst = max(worst, e)
    part = {}
    lines = list(csv.DictReader(open(os.path.join(ROOT, bom))))
    col = [c for c in lines[0] if 'Part #' in c][0]
    for r in lines:
        for ref in r['Designator'].split(','):
            part[ref.strip()] = (r[col], r['Comment'], r['Footprint'])
    boms[lay] = part
    machine_on_board = {f['ref'] for f in d['footprints'] if f['smd'] and not f['excl_pos'] and not f['dnp']}
    cplrefs = {r['Designator'] for r in rows}
    hand_rows = list(csv.DictReader(open(os.path.join(ROOT, hand)))) if os.path.exists(os.path.join(ROOT, hand)) else []
    print('== %s: placement rows %d, all on %s; largest position error against the panel %.3f mm; BOM lines %d, parts %d, distinct part numbers %d' % (
        lay, len(rows), sorted({r['Layer'] for r in rows}), worst, len(lines), len(part), len({v[0] for v in part.values()})))
    smd_not_placed = sorted(f['ref'] for f in d['footprints'] if f['smd'] and f['ref'] not in cplrefs)
    print('   surface-mount footprints on the panel that are not in the placement file (hand-fitted): %d %s' % (len(smd_not_placed), Counter(re.match(r'[A-Z]+', r).group() for r in smd_not_placed)))
    tht = [f for f in d['footprints'] if f['tht']]
    print('   through-hole parts on the panel: %d %s' % (len(tht), dict(Counter(f['fpid'].split(':')[-1] for f in tht))))
    joints = sum(len([p for p in f['pads'] if p['num']]) for f in tht) + sum(len(fps[r]['pads']) for r in smd_not_placed)
    smt_joints = sum(len([p for p in fps[r['Designator']]['pads'] if p['num']]) for r in rows)
    print('   hand list file: %d rows; hand joints %d; machine-soldered pads %d' % (len(hand_rows), joints, smt_joints))
a, b = boms['P5'], boms['CL']
print('== BOM against BOM: refs only in P5 %s, only in CL %s' % (sorted(set(a) - set(b)), sorted(set(b) - set(a))))
diff = defaultdict(list)
for r in sorted(set(a) & set(b)):
    if a[r][0] != b[r][0]:
        diff[(a[r][0], b[r][0], a[r][1], b[r][1])].append(r)
print('   references with a different part number: %d' % sum(len(v) for v in diff.values()))
for k, v in diff.items():
    print('      P5 %s (%s) | CL %s (%s): %d refs e.g. %s' % (k[0], k[2], k[1], k[3], len(v), v[:4]))
print('   part numbers:', sorted({v[0] for v in a.values()}) == sorted({v[0] for v in b.values()}), len({v[0] for v in a.values()}), len({v[0] for v in b.values()}))
json.dump({lay: sorted({(v[0], v[1], v[2], sum(1 for x in p.values() if x[0] == v[0])) for v in p.values()}) for lay, p in boms.items()}, open(os.path.join(OUT, 'bom-parts.json'), 'w'), indent=1)
