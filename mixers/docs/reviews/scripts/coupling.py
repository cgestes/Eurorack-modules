"""Estimate stray coupling capacitance between nets from the routed copper.

Method (stated in the review): every track, pad and via is a conductor element. The victim net is sampled every
0.1 mm. For each sample and each other net, the nearest element on the same layer (and on a facing layer when no
plane lies between) gives a per-length mutual capacitance from the two-wire-over-ground-plane potential
coefficients:
    p11 = ln(2 h1 / r1) / (2 pi eps),  p12 = ln(D' / D) / (2 pi eps),  Cm' = p12 / (p11 p22 - p12^2)
with r = (w + t) / 4 the equivalent radius of a strip, D the distance between the two conductors, D' the distance
to the image in the plane. A grounded pour between the two on the same layer is counted as a x0.2 shield.
It is an estimate for ranking and for order of magnitude, not a field solution.
"""
import json
import math
import os
import re
import sys
from collections import defaultdict

from lib import BOARDS, OUT, Board, dist, seg_point_dist

EPS0 = 8.854e-12
T_CU = 0.035
PREPREG = 0.21      # JLC04161H-7628 outer prepreg, mm
CORE4 = 1.065
CORE2 = 1.5
FAR = 8.0           # "no plane nearby", mm
SHIELD = 0.2
REACH = 2.5         # mm


def elements(b, four):
    """(net, layer, a, b, width)"""
    els = []
    cu = [l for l in b.d['layers'] if l.endswith('.Cu')]
    for t in b.tracks:
        els.append((t['net'], t['layer'], tuple(t['a']), tuple(t['b']), t['w']))
    for v in b.vias:
        for l in cu:
            els.append((v['net'], l, tuple(v['pos']), tuple(v['pos']), v['dia']))
    for f in b.d['footprints']:
        for p in f['pads']:
            layers = [l for l in p['layers'] if l.endswith('.Cu')]
            if not layers:
                continue
            sx, sy = p['size']
            x, y = p['pos']
            rot = math.radians(p['rot'])
            if sx >= sy:
                half, w, ang = (sx - sy) / 2, sy, rot
            else:
                half, w, ang = (sy - sx) / 2, sx, rot + math.pi / 2
            dx, dy = half * math.cos(ang), -half * math.sin(ang)
            for l in layers:
                els.append((p['net'], l, (x - dx, y - dy), (x + dx, y + dy), w))
    return els


class Grid:
    def __init__(self, els, cell=1.0):
        self.cell = cell
        self.g = defaultdict(list)
        for i, (net, layer, a, b, w) in enumerate(els):
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            for cx in range(int(math.floor((x0 - w) / cell)), int(math.floor((x1 + w) / cell)) + 1):
                for cy in range(int(math.floor((y0 - w) / cell)), int(math.floor((y1 + w) / cell)) + 1):
                    self.g[(layer, cx, cy)].append(i)

    def near(self, layer, p, r):
        c = self.cell
        out = set()
        for cx in range(int(math.floor((p[0] - r) / c)), int(math.floor((p[0] + r) / c)) + 1):
            for cy in range(int(math.floor((p[1] - r) / c)), int(math.floor((p[1] + r) / c)) + 1):
                out.update(self.g.get((layer, cx, cy), ()))
        return out


def cm_per_mm(x, h1, h2, w1, w2, eps_r):
    """Mutual capacitance per mm (pF/mm). x: horizontal centre distance, h1/h2 heights above the plane."""
    r1, r2 = (w1 + T_CU) / 4, (w2 + T_CU) / 4
    D = math.hypot(x, h1 - h2)
    D = max(D, r1 + r2)
    Dp = math.hypot(x, h1 + h2)
    p11 = math.log(max(2 * h1 / r1, 1.5))
    p22 = math.log(max(2 * h2 / r2, 1.5))
    p12 = math.log(Dp / D)
    det = p11 * p22 - p12 * p12
    if det <= 0:
        det = 0.05 * p11 * p22
    return 2 * math.pi * EPS0 * eps_r * p12 / det * 1e12 / 1e3


def config(bname):
    """Returns plane lookup for same-layer coupling and the facing-layer pairs."""
    if bname == 'p4-face':
        return {'same': {'F.Cu': [('B.Cu', CORE2)], 'B.Cu': [('F.Cu', CORE2)]},
                'cross': [('F.Cu', 'B.Cu', CORE2)], 'cross_plane': None}
    if bname == 'p4-engine':
        return {'same': {'F.Cu': [('In1.Cu', PREPREG)], 'In2.Cu': [('In1.Cu', CORE4)],
                         'B.Cu': [('In2.Cu', PREPREG), ('In1.Cu', CORE4 + PREPREG)]},
                'cross': [('In2.Cu', 'B.Cu', PREPREG)], 'cross_plane': ('In1.Cu', CORE4)}
    return {'same': {'F.Cu': [('In1.Cu', PREPREG), ('In2.Cu', PREPREG + CORE4)],
                     'B.Cu': [('In2.Cu', PREPREG), ('In1.Cu', PREPREG + CORE4)]},
            'cross': [], 'cross_plane': None}


def analyse(bname, victims_pat, step=0.1):
    b = Board(bname)
    cfg = config(bname)
    els = elements(b, True)
    grid = Grid(els)
    by_net = defaultdict(list)
    for i, e in enumerate(els):
        by_net[e[0]].append(i)
    res = {}
    planes_cache = {}

    def plane_h(layer, p):
        key = (layer, round(p[0], 1), round(p[1], 1))
        if key not in planes_cache:
            h = FAR
            for pl, hh in cfg['same'].get(layer, []):
                if b.plane_at(p, pl) is not None:
                    h = hh
                    break
            planes_cache[key] = h
        return planes_cache[key]

    for vnet in sorted(n for n in by_net if re.search(victims_pat, n)):
        acc = defaultdict(float)
        where = {}
        for i in by_net[vnet]:
            _, layer, a, bb, w = els[i]
            L = dist(a, bb)
            n = max(1, int(math.ceil(L / step)))
            dl = L / n if L > 0 else w      # a pad or via end counts for its own width
            for k in range(n):
                p = (a[0] + (bb[0] - a[0]) * (k + 0.5) / n, a[1] + (bb[1] - a[1]) * (k + 0.5) / n)
                # same layer
                best = {}
                for j in grid.near(layer, p, REACH):
                    anet, _, c, d_, w2 = els[j]
                    if anet == vnet or anet == '':
                        continue
                    dd = seg_point_dist(p, c, d_)
                    if dd > REACH:
                        continue
                    if anet not in best or dd < best[anet][0]:
                        best[anet] = (dd, w2, c, d_)
                h = plane_h(layer, p) if best else None
                for anet, (dd, w2, c, d_) in best.items():
                    if anet in ('GND',):
                        continue
                    # A wide pad over a close plane couples through its edge only: cap the width at 2 h.
                    cap = max(0.3, 2 * h)
                    w1e, w2e = min(w, cap), min(w2, cap)
                    x = max(dd - (w + w2) / 2, 0.05) + (w1e + w2e) / 2
                    cm = cm_per_mm(x, h, h, w1e, w2e, 3.0) * dl
                    # shield: grounded pour at the midpoint on this layer
                    # nearest point on aggressor
                    ax, ay = c
                    bx, by = d_
                    vx, vy = bx - ax, by - ay
                    L2 = vx * vx + vy * vy
                    tt = 0 if L2 == 0 else max(0, min(1, ((p[0] - ax) * vx + (p[1] - ay) * vy) / L2))
                    q = (ax + tt * vx, ay + tt * vy)
                    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                    gap = dd - (w + w2) / 2
                    if gap > 0.45 and b.in_fill(mid, layer, 'GND'):
                        cm *= SHIELD
                    acc[anet] += cm
                    if anet not in where or gap < where[anet][0]:
                        where[anet] = (round(gap, 3), layer, (round(p[0], 2), round(p[1], 2)))
                # facing layer without plane between
                for la, lb, sep in cfg['cross']:
                    other = lb if layer == la else la if layer == lb else None
                    if other is None:
                        continue
                    best = {}
                    for j in grid.near(other, p, REACH):
                        anet, _, c, d_, w2 = els[j]
                        if anet == vnet or anet in ('', 'GND'):
                            continue
                        dd = seg_point_dist(p, c, d_)
                        if dd > REACH:
                            continue
                        if anet not in best or dd < best[anet][0]:
                            best[anet] = (dd, w2)
                    if not best:
                        continue
                    if cfg['cross_plane']:
                        pl, hh = cfg['cross_plane']
                        h1 = hh if layer == la else hh + sep
                        h2 = hh + sep if layer == la else hh
                        if b.plane_at(p, pl) is None:
                            h1, h2 = FAR, FAR + sep
                    else:
                        h1, h2 = FAR, FAR + sep
                    for anet, (dd, w2) in best.items():
                        w1e, w2e = min(w, 0.5), min(w2, 0.5)
                        xx = max(dd - (w + w2) / 2, 0.0) + ((w1e + w2e) / 2 if dd > (w + w2) / 2 else 0.0)
                        cm = cm_per_mm(xx, h1, h2, w1e, w2e, 4.4) * dl
                        acc[anet] += cm
                        key = anet
                        gap = dd - (w + w2) / 2
                        if key not in where or gap < where[key][0]:
                            where[key] = (round(gap, 3), layer + '/' + other, (round(p[0], 2), round(p[1], 2)))
        res[vnet] = {a: (c, where[a]) for a, c in acc.items()}
    return res


if __name__ == '__main__':
    pat = sys.argv[1]
    for lay, boards in BOARDS.items():
        for bn, f in boards.items():
            r = analyse(f, pat)
            for v, d in r.items():
                top = sorted(d.items(), key=lambda kv: -kv[1][0])[:8]
                print(lay, bn, v, ' | '.join('%s %.4f pF gap %.2f %s %s' % (a, c, w[0], w[1], w[2]) for a, (c, w) in top))
