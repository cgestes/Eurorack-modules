"""Shared helpers for the independent B:MIX review (pure Python, reads the JSON dumps)."""
import json
import math
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'out')

BOARDS = {
    'P5': {'Face': 'p5-face', 'Engine': 'p5-engine'},
    'CL': {'control': 'cl-control', 'main': 'cl-main'},
}

# The two A2.10 schematics name 32 nets differently (same pins). P5 names are mapped to Claude's for reporting.
try:
    P5_TO_CL = json.load(open(os.path.join(OUT, 'net', 'p5-to-cl-names.json'), encoding='utf-8'))
except OSError:
    P5_TO_CL = {}


def canon(net):
    return P5_TO_CL.get(net, net)


def load(name):
    with open(os.path.join(OUT, 'dump', name + '.json')) as f:
        return json.load(f)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def seg_point_dist(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def seg_seg_dist(a, b, c, d):
    """Minimum distance between segments ab and cd."""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0) and o1 * o2 != 0 and o3 * o4 != 0:
        return 0.0
    return min(seg_point_dist(a, c, d), seg_point_dist(b, c, d), seg_point_dist(c, a, b), seg_point_dist(d, a, b))


def point_in_poly(p, poly):
    x, y = p
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


class Board:
    def __init__(self, name):
        self.name = name
        self.d = load(name)
        if name.startswith('p5-'):                      # one vocabulary for both layouts
            for t in self.d['tracks']:
                t['net'] = canon(t['net'])
            for v in self.d['vias']:
                v['net'] = canon(v['net'])
            for z in self.d['zones']:
                z['net'] = canon(z['net'])
            for f in self.d['footprints']:
                for p in f['pads']:
                    p['net'] = canon(p['net'])
        self.fps = {f['ref']: f for f in self.d['footprints']}
        self.tracks = self.d['tracks']
        self.vias = self.d['vias']
        self.zones = self.d['zones']
        self.by_net = defaultdict(list)
        for t in self.tracks:
            self.by_net[t['net']].append(t)
        self.vias_by_net = defaultdict(list)
        for v in self.vias:
            self.vias_by_net[v['net']].append(v)
        self.pads_by_net = defaultdict(list)
        for f in self.d['footprints']:
            for p in f['pads']:
                p['ref'] = f['ref']
                p['fp_layer'] = f['layer']
                self.pads_by_net[p['net']].append(p)
        self._fill_cache = {}

    def pad(self, ref, num):
        for p in self.fps[ref]['pads']:
            if p['num'] == str(num):
                return p
        raise KeyError((ref, num))

    def net_len(self, net):
        by = defaultdict(float)
        for t in self.by_net.get(net, []):
            by[t['layer']] += t['len']
        return dict(by)

    def fills(self, layer, net='GND'):
        key = (layer, net)
        if key not in self._fill_cache:
            polys = []
            for z in self.zones:
                if z['net'] != net or layer not in z['filled']:
                    continue
                for p in z['filled'][layer].get('polys', []):
                    xs = [q[0] for q in p['outer']]
                    ys = [q[1] for q in p['outer']]
                    polys.append((min(xs), min(ys), max(xs), max(ys), p['outer'], p['holes']))
            self._fill_cache[key] = polys
        return self._fill_cache[key]

    def in_fill(self, pt, layer, net='GND'):
        for (x0, y0, x1, y1, outer, holes) in self.fills(layer, net):
            if not (x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1):
                continue
            if point_in_poly(pt, outer) and not any(point_in_poly(pt, h) for h in holes):
                return True
        return False

    def fill_nets(self, layer):
        return sorted({z['net'] for z in self.zones if layer in z['filled']})

    def plane_at(self, pt, layer):
        """Net of the filled zone copper at pt on layer, or None."""
        for net in self.fill_nets(layer):
            if self.in_fill(pt, layer, net):
                return net
        return None


def sample(t, step=0.1):
    """Points along a track segment (arcs are treated as their chord)."""
    a, b = t['a'], t['b']
    L = dist(a, b)
    n = max(1, int(math.ceil(L / step)))
    return [(a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n) for i in range(n)], L / n
