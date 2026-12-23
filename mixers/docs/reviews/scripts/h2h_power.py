"""Power checks on both layouts: decoupling capacitors and their ground vias, supply pin to plane, rail widths."""
import heapq, math, re, sys
from collections import defaultdict, Counter
from decouple import graph, pad_nodes
from lib import BOARDS, Board, dist
from power import ipc2221

RAILS = ('+12A', '-12A', '+5C')


def graph2(b, net):
    """decouple.graph plus the copper of each pad: track ends that land in the same pad are joined (zero length).
    Without this a supply that passes through a capacitor pad on its way to the chip looks broken."""
    g = graph(b, net)
    for p in b.pads_by_net.get(net, []):
        ns = pad_nodes(g, p)
        for i in range(len(ns)):
            for j in range(len(ns)):
                if i != j:
                    g[ns[i]].append((ns[j], dist(ns[i][1:], ns[j][1:]), 9, 0))
    return g


def reach(g, src):
    """Shortest track distance (mm) and via count from the source nodes to every node of the net graph."""
    pq = [(0.0, 0, n) for n in src]
    seen = {}
    while pq:
        d, nv, n = heapq.heappop(pq)
        if n in seen:
            continue
        seen[n] = (d, nv)
        for m, L, w, isvia in g[n]:
            if m not in seen:
                heapq.heappush(pq, (d + L, nv + isvia, m))
    return seen


def main():
    for lay, boards in BOARDS.items():
        print('=' * 16, lay)
        allcaps = []
        stubs = []
        for bn, key in boards.items():
            b = Board(key)
            cu = [l for l in b.d['layers'] if l.endswith('.Cu')]
            gnd_vias = [v['pos'] for v in b.vias_by_net.get('GND', [])]
            ggnd = graph2(b, 'GND')
            # --- every capacitor between a rail and ground
            for f in b.d['footprints']:
                if not f['ref'].startswith('C'):
                    continue
                nets = [p['net'] for p in f['pads']]
                rail = [n for n in nets if n in RAILS]
                if 'GND' not in nets or not rail:
                    continue
                gp = [p for p in f['pads'] if p['net'] == 'GND'][0]
                bb = gp['bbox']
                # nearest ground via: centre to centre, and via centre to pad edge
                best = min(gnd_vias, key=lambda v: dist(v, gp['pos']))
                dc = dist(best, gp['pos'])
                de = math.hypot(max(bb[0] - best[0], best[0] - bb[2], 0), max(bb[1] - best[1], best[1] - bb[3], 0))
                # is that via (or any ground via) joined to the pad by a track, and how long is the track?
                src = pad_nodes(ggnd, gp)
                seen = reach(ggnd, src) if src else {}
                tv = [(seen[n][0], n) for n in seen if any(abs(n[1] - v[0]) < 0.002 and abs(n[2] - v[1]) < 0.002 for v in gnd_vias) and seen[n][1] == 0]
                track_to_via = min(tv)[0] if tv else None
                # pour on the pad's own layer around the pad (thermal or solid connection)
                lay_ = f['layer']
                pts = [((bb[0] + bb[2]) / 2, bb[1] - 0.12), ((bb[0] + bb[2]) / 2, bb[3] + 0.12), (bb[0] - 0.12, (bb[1] + bb[3]) / 2), (bb[2] + 0.12, (bb[1] + bb[3]) / 2)]
                in_pour = b.in_fill(gp['pos'], lay_, 'GND') or sum(b.in_fill(q, lay_, 'GND') for q in pts) >= 1
                allcaps.append((bn, f['ref'], f['value'], rail[0], f['layer'], dc, de, track_to_via, in_pour))
            # --- supply pin of every chip to the plane (first via of the net that lands in the In2 pour of that net)
            for net in RAILS:
                g = graph2(b, net)
                plane_vias = [v['pos'] for v in b.vias_by_net.get(net, []) if any(b.in_fill(v['pos'], l, net) for l in cu)]
                for f in b.d['footprints']:
                    if not re.match(r'U\d+$', f['ref']):
                        continue
                    for p in f['pads']:
                        if p['net'] != net:
                            continue
                        src = pad_nodes(g, p)
                        seen = reach(g, src) if src else {}
                        hits = [(seen[n][0], seen[n][1]) for n in seen if any(abs(n[1] - v[0]) < 0.002 and abs(n[2] - v[1]) < 0.002 for v in plane_vias)]
                        # narrowest track on the pin's own stub
                        ws = [t['w'] for t in b.by_net[net] if any(abs(t[e][0] - n[1]) < 0.002 and abs(t[e][1] - n[2]) < 0.002 for n in src for e in ('a', 'b'))]
                        stubs.append((bn, f['ref'], p['num'], net, min(hits)[0] if hits else None, min(ws) if ws else None, len(plane_vias)))
        print('capacitors between a rail and ground: %d' % len(allcaps), dict(Counter(c[2] for c in allcaps)))
        dcs = [c[5] for c in allcaps]
        print('  ground pad centre to nearest ground via centre: max %.2f mm, mean %.2f mm; over 1.0 mm: %s' % (max(dcs), sum(dcs) / len(dcs), [(c[1], round(c[5], 2)) for c in allcaps if c[5] > 1.0]))
        bytrack = [c for c in allcaps if c[7] is not None]
        print('  ground pad joined to a ground via by its own track: %d of %d (track max %.2f mm); the others sit in the ground pour: %d; neither: %s' % (
            len(bytrack), len(allcaps), max(c[7] for c in bytrack) if bytrack else 0, sum(1 for c in allcaps if c[7] is None and c[8]), [c[1] for c in allcaps if c[7] is None and not c[8]]))
        print('  track from pad to its via over 2 mm:', [(c[1], round(c[7], 2), 'nearest via %.2f' % c[5]) for c in allcaps if c[7] is not None and c[7] > 2])
        worst = sorted(allcaps, key=lambda c: -c[5])[:6]
        for c in worst:
            print('     %-8s %-6s %-14s %-5s %s  via centre %.2f mm from pad centre, %.2f from pad edge, track to via %s, pour at pad %s' % (c[0], c[1], c[2], c[3], c[4], c[5], c[6], ('%.2f mm' % c[7]) if c[7] is not None else 'none', c[8]))
        print('supply pins of chips: %d' % len(stubs))
        for net in RAILS:
            rows = [s for s in stubs if s[3] == net]
            withp = [s for s in rows if s[4] is not None]
            if withp:
                w = max(withp, key=lambda s: s[4])
                print('  %-5s %2d pins; track from pin to the first via into a %s pour: max %.1f mm (%s %s pin %s), mean %.1f mm; pins with no such via by track: %s; narrowest stub %.2f mm' % (
                    net, len(rows), net, w[4], w[0], w[1], w[2], sum(s[4] for s in withp) / len(withp), [s[1] for s in rows if s[4] is None], min(s[5] for s in rows if s[5])))
            else:
                print('  %-5s %2d pins; no pour of this net is reached by track' % (net, len(rows)))


if __name__ == '__main__':
    main()
