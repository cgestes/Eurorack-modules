"""Check the placement files against the boards: every machine part present once, position, side, and the rotation
correction applied per footprint (it must be the same for the same footprint on the same side)."""
import csv, json, os, re, sys
from collections import defaultdict, Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'out')
JOBS = [
    ('P5 panel', 'p5-panel', 'src/p5/mixers/boards/B-MIX-P5/Order/CPL.csv', 'src/p5/mixers/boards/B-MIX-P5/Order/BOM.csv'),
    ('CL panel', 'cl-panel', 'src/cl/mixers/kicad/B-MIX/pcba/B-MIX-cpl.csv', 'src/cl/mixers/kicad/B-MIX/pcba/B-MIX-bom.csv'),
]
alld = {}
for title, key, cpl, bom in JOBS:
    d = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    fps = defaultdict(list)
    for f in d['footprints']:
        fps[f['ref']].append(f)
    rows = list(csv.DictReader(open(os.path.join(ROOT, cpl))))
    brefs = []
    for r in csv.DictReader(open(os.path.join(ROOT, bom))):
        brefs += [x.strip() for x in r['Designator'].split(',')]
    crefs = [r['Designator'] for r in rows]
    print('==', title, 'CPL rows', len(rows), 'BOM refs', len(brefs), 'dupes', [k for k, v in Counter(crefs).items() if v > 1][:5],
          'in BOM not CPL', sorted(set(brefs) - set(crefs))[:5], 'in CPL not BOM', sorted(set(crefs) - set(brefs))[:5])
    # origin: find offset from a few parts
    offs = Counter()
    deltas = defaultdict(Counter)
    sides = Counter()
    bad = []
    for r in rows:
        ref = r['Designator']
        if ref not in fps or len(fps[ref]) != 1:
            bad.append((ref, 'footprints on board: %d' % len(fps.get(ref, []))))
            continue
        f = fps[ref][0]
        x = float(r['Mid X'].replace('mm', '')); y = float(r['Mid Y'].replace('mm', ''))
        rot = float(r['Rotation'])
        # centre of the pads' bounding box
        xs = [p['pos'][0] for p in f['pads']]; ys = [p['pos'][1] for p in f['pads']]
        cx = (min(xs) + max(xs)) / 2; cy = (min(ys) + max(ys)) / 2
        offs[(round(x - cx, 2), round(y + cy, 2), round(y - cy, 2))] += 1
        side = 'Top' if f['layer'] == 'F.Cu' else 'Bottom'
        sides[(side, r['Layer'])] += 1
        dl = (rot - f['rot']) % 360
        deltas[(f['fpid'].split(':')[1], side)][round(dl)] += 1
    print('   offset (dx, y+cy, y-cy) most common', offs.most_common(3))
    print('   board side vs CPL layer', dict(sides), 'problems', bad[:6])
    alld[title] = deltas
    for k in sorted(deltas):
        print('      %-32s %-6s rotation CPL-board: %s' % (k[0], k[1], dict(deltas[k])))
