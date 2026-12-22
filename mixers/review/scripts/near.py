"""Closest approach of two nets on a board (tracks, same layer first), with the place and the parallel run length."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import seg_seg_dist, seg_point_dist
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')


def near(key, a, b):
    d = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    ta = [t for t in d['tracks'] if t['net'] == a]
    tb = [t for t in d['tracks'] if t['net'] == b]
    pa = [(f, p) for f in d['footprints'] for p in f['pads'] if p['net'] == a]
    pb = [(f, p) for f in d['footprints'] for p in f['pads'] if p['net'] == b]
    best = (9e9,)
    run = 0.0
    for x in ta:
        for y in tb:
            if x['layer'] != y['layer']:
                continue
            g = seg_seg_dist(x['a'], x['b'], y['a'], y['b']) - x['w'] / 2 - y['w'] / 2
            if g < best[0]:
                best = (g, 'track-track', x['layer'], [(x['a'][0] + x['b'][0]) / 2 - 100, (x['a'][1] + x['b'][1]) / 2 - 40])
            if g < 0.5:
                run += min(math.hypot(x['b'][0] - x['a'][0], x['b'][1] - x['a'][1]), math.hypot(y['b'][0] - y['a'][0], y['b'][1] - y['a'][1]))
    def padgap(p, t):
        bb = p['bbox']
        cx = min(max((t['a'][0] + t['b'][0]) / 2, bb[0]), bb[2]); cy = min(max((t['a'][1] + t['b'][1]) / 2, bb[1]), bb[3])
        # sample along the track
        m = 9e9
        for i in range(21):
            px = t['a'][0] + (t['b'][0] - t['a'][0]) * i / 20; py = t['a'][1] + (t['b'][1] - t['a'][1]) * i / 20
            dx = max(bb[0] - px, px - bb[2], 0); dy = max(bb[1] - py, py - bb[3], 0)
            m = min(m, math.hypot(dx, dy) - t['w'] / 2)
        return m
    for (pads, trs, tag) in ((pa, tb, 'pad(%s)-track(%s)' % (a, b)), (pb, ta, 'pad(%s)-track(%s)' % (b, a))):
        for f, p in pads:
            for t in trs:
                if t['layer'] not in p['layers']:
                    continue
                g = padgap(p, t)
                if g < best[0]:
                    best = (g, tag + ' ' + f['ref'] + '.' + p['num'], t['layer'], [p['pos'][0] - 100, p['pos'][1] - 40])
    for f, p in pa:
        for f2, p2 in pb:
            if not set(p['layers']) & set(p2['layers']) & {'F.Cu', 'B.Cu', 'In1.Cu', 'In2.Cu'}:
                continue
            A, B = p['bbox'], p2['bbox']
            g = math.hypot(max(A[0] - B[2], B[0] - A[2], 0), max(A[1] - B[3], B[1] - A[3], 0))
            if g < best[0]:
                best = (g, 'pad-pad %s.%s / %s.%s' % (f['ref'], p['num'], f2['ref'], p2['num']), f['layer'], [p['pos'][0] - 100, p['pos'][1] - 40])
    return best, run


if __name__ == '__main__':
    import ast
    for key, a, b in ast.literal_eval(sys.argv[1]):
        (g, *rest), run = near(key, a, b)
        print('%-10s %-16s <- %-18s gap %.2f mm  %s  at panel (%.1f, %.1f); run closer than 0.5 mm: %.1f mm' % (key, a, b, g, ' '.join(str(r) for r in rest[:2]), rest[2][0], rest[2][1], run))
