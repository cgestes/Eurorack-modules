"""Clearance around the board-to-board spacer holes: nearest track, via, pad and part courtyard, per layer."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import seg_point_dist
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')


def rect_dist(p, b):
    dx = max(b[0] - p[0], p[0] - b[2], 0); dy = max(b[1] - p[1], p[1] - b[3], 0)
    return math.hypot(dx, dy)


for key in ('p5-face', 'p5-engine', 'cl-control', 'cl-main'):
    d = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    holes = []
    for g in d['drawings']:
        if g.get("layer") == "Edge.Cuts" and g.get("shape") == 3:
            rr = math.hypot(g["a"][0] - g["b"][0], g["a"][1] - g["b"][1])
            if 0.9 < rr < 1.6:
                holes.append((g["a"], rr, "cut-out"))
    for f in d['footprints']:
        if f['ref'].startswith('HOLE'):
            p = f['pads'][0]
            holes.append((p['pos'], p['drill'][0] / 2, f['ref']))
    print('==', key, 'spacer holes', [(h[2], [round(v - o, 2) for v, o in zip(h[0], (100, 40))], 'dia %.2f' % (2 * h[1])) for h in holes])
    for c, r, name in holes:
        near = {}
        for t in d['tracks']:
            dd = seg_point_dist(c, t['a'], t['b']) - t['w'] / 2
            k = ('track', t['layer'])
            if k not in near or dd < near[k][0]:
                near[k] = (dd, t['net'])
        for v in d['vias']:
            dd = math.hypot(v['pos'][0] - c[0], v['pos'][1] - c[1]) - v['dia'] / 2
            k = ('via', 'all')
            if k not in near or dd < near[k][0]:
                near[k] = (dd, v['net'])
        for f in d['footprints']:
            if f['ref'].startswith('HOLE'):
                continue
            if f.get('courtyard'):
                dd = rect_dist(c, f['courtyard'])
                k = ('courtyard', f['layer'])
                if k not in near or dd < near[k][0]:
                    near[k] = (dd, f['ref'])
            for p in f['pads']:
                dd = rect_dist(c, p['bbox'])
                k = ('pad', f['layer'] if not p['drill'][0] else 'all')
                if k not in near or dd < near[k][0]:
                    near[k] = (dd, f['ref'] + '.' + p['num'])
        print('   hole at panel (%.2f, %.2f) radius %.2f' % (c[0] - 100, c[1] - 40, r))
        for k in sorted(near):
            print('      nearest %-9s %-6s %.2f mm from the centre (%.2f from the hole edge)  %s' % (k[0], k[1], near[k][0], near[k][0] - r, near[k][1]))
