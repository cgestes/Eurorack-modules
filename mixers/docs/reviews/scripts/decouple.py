"""Bypass capacitor placement at every IC supply pin, and the copper path between pin and capacitor."""
import heapq
import math
import re
import sys
from collections import defaultdict

from lib import BOARDS, Board, dist

SUPPLY = {'+12A', '-12A', '+5C'}


def graph(b, net):
    """Nodes: (layer, x, y) rounded. Edges: tracks on the layer, vias between layers (cost 1.6 flagged)."""
    g = defaultdict(list)

    def key(layer, p):
        return (layer, round(p[0], 3), round(p[1], 3))
    for t in b.by_net.get(net, []):
        a, c = key(t['layer'], t['a']), key(t['layer'], t['b'])
        g[a].append((c, t['len'], t['w'], 0))
        g[c].append((a, t['len'], t['w'], 0))
    # T junctions: a track end (or via) that lands in the middle of another track
    from lib import seg_point_dist
    ends = set(g)
    layers = [l for l in b.d['layers'] if l.endswith('.Cu')]
    for v in b.vias_by_net.get(net, []):
        for l in layers:
            ends.add(key(l, v['pos']))
    for t in b.by_net.get(net, []):
        a, c = key(t['layer'], t['a']), key(t['layer'], t['b'])
        for e in list(ends):
            if e[0] != t['layer'] or e == a or e == c:
                continue
            if seg_point_dist((e[1], e[2]), t['a'], t['b']) < 0.02:
                la, lc = dist((e[1], e[2]), t['a']), dist((e[1], e[2]), t['b'])
                g[e].append((a, la, t['w'], 0))
                g[a].append((e, la, t['w'], 0))
                g[e].append((c, lc, t['w'], 0))
                g[c].append((e, lc, t['w'], 0))
    for v in b.vias_by_net.get(net, []):
        ks = [key(l, v['pos']) for l in layers]
        for i in range(len(ks)):
            for j in range(len(ks)):
                if i != j:
                    g[ks[i]].append((ks[j], 0.0, 9, 1))
    return g


def pad_nodes(g, pad):
    """Track end nodes that land inside the pad."""
    x0, y0, x1, y1 = pad['bbox']
    lay = [l for l in pad['layers'] if l.endswith('.Cu')]
    return [n for n in g if n[0] in lay and x0 - 0.02 <= n[1] <= x1 + 0.02 and y0 - 0.02 <= n[2] <= y1 + 0.02]


def shortest(g, src, dst):
    dst = set(dst)
    pq = [(0.0, 0, 9.0, n) for n in src]
    seen = {}
    while pq:
        d, nv, wmin, n = heapq.heappop(pq)
        if n in seen:
            continue
        seen[n] = d
        if n in dst:
            return d, nv, wmin
        for m, L, w, isvia in g[n]:
            if m not in seen:
                heapq.heappush(pq, (d + L, nv + isvia, min(wmin, w) if not isvia else wmin, m))
    return None


def main():
    for lay, boards in BOARDS.items():
        print('=' * 16, lay)
        rows = []
        for bn, key in boards.items():
            b = Board(key)
            caps = [f for f in b.d['footprints'] if f['ref'].startswith('C') and f['value'] == '100n']
            gnd_vias = [v['pos'] for v in b.vias_by_net.get('GND', [])]
            graphs = {}
            for f in b.d['footprints']:
                if not f['ref'].startswith('U'):
                    continue
                for p in f['pads']:
                    if p['net'] not in SUPPLY:
                        continue
                    if f['ref'] == 'U712':
                        continue
                    # nearest 100n on this net
                    best = None
                    for c in caps:
                        for cp in c['pads']:
                            if cp['net'] == p['net']:
                                d = dist(cp['pos'], p['pos'])
                                if best is None or d < best[0]:
                                    best = (d, c, cp)
                    d, c, cp = best
                    g = graphs.setdefault(p['net'], graph(b, p['net']))
                    path = shortest(g, pad_nodes(g, p), pad_nodes(g, cp))
                    gp = [q for q in c['pads'] if q['net'] == 'GND'][0]
                    gv = min((dist(gp['pos'], v) for v in gnd_vias), default=99)
                    rows.append((lay, bn, f['ref'], f['value'], p['num'], p['net'], c['ref'], c['layer'] == f['layer'], d, path, gv))
        import statistics
        ds = [r[8] for r in rows]
        print('IC supply pins: %d; nearest 100n pad, straight line: max %.2f mean %.2f mm' % (len(rows), max(ds), statistics.mean(ds)))
        nop = [r for r in rows if r[9] is None]
        print('pins whose capacitor is reached only through a plane or pour (no track path on the net): %d' % len(nop))
        pl = [r[9][0] for r in rows if r[9]]
        if pl:
            print('track path pin to capacitor: max %.2f mean %.2f mm; paths that use a via: %d of %d' % (max(pl), statistics.mean(pl), sum(1 for r in rows if r[9] and r[9][1]), len(pl)))
        print('capacitor ground pad to nearest ground via: max %.2f mean %.2f mm' % (max(r[10] for r in rows), statistics.mean(r[10] for r in rows)))
        print('capacitors on the opposite side of the board from the chip:', sorted({(r[2], r[6]) for r in rows if not r[7]}))
        for r in sorted(rows, key=lambda r: -(r[9][0] if r[9] else r[8]))[:8]:
            print('   %s %s %s pin %s %s -> %s  straight %.2f  path %s  gnd via %.2f' % (r[1], r[2], r[3], r[4], r[5], r[6], r[8], ('%.2f mm, %d via, min w %.2f' % r[9]) if r[9] else 'plane', r[10]))
        if '-v' in sys.argv:
            for r in rows:
                print('   ', r[1], r[2], r[4], r[5], r[6], round(r[8], 2), r[9], round(r[10], 2))


if __name__ == '__main__':
    main()
