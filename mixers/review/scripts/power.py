"""Power distribution: track widths, path lengths and DC resistance from the source of each rail to its loads."""
import math
import sys
from collections import Counter, defaultdict

from decouple import graph, pad_nodes
from lib import BOARDS, Board, dist

RHO = 1.72e-8
T_OUT, T_IN = 35e-6, 17.5e-6


def ipc2221(w_mm, t_um, dT=10.0, internal=False):
    a = (w_mm / 0.0254) * (t_um / 25.4)          # mil^2
    k = 0.024 if internal else 0.048
    return k * dT ** 0.44 * a ** 0.725


def all_paths(g, src):
    import heapq
    pq = [(0.0, 0.0, n) for n in src]
    seen = {}
    while pq:
        r, d, n = heapq.heappop(pq)
        if n in seen:
            continue
        seen[n] = (r, d)
        for m, L, w, isvia in g[n]:
            if m in seen:
                continue
            if isvia:
                heapq.heappush(pq, (r + 0.0005, d, m))
            else:
                t = T_IN if m[0].startswith('In') else T_OUT
                heapq.heappush(pq, (r + RHO * (L * 1e-3) / (w * 1e-3 * t), d + L, m))
    return seen


def main():
    print('IPC-2221, 10 C rise: 0.15 mm 1 oz outer %.2f A; 0.20 mm %.2f A; 0.22 mm %.2f A; 0.30 mm %.2f A; 0.50 mm %.2f A; inner 0.5 oz: 0.15 mm %.2f A; 0.50 mm %.2f A' % (
        ipc2221(0.15, 35), ipc2221(0.2, 35), ipc2221(0.22, 35), ipc2221(0.3, 35), ipc2221(0.5, 35), ipc2221(0.15, 17.5, internal=True), ipc2221(0.5, 17.5, internal=True)))
    for lay, boards in BOARDS.items():
        print('=' * 16, lay)
        for bn, key in boards.items():
            b = Board(key)
            for net in ['RAW_P', 'RAW_N', 'Net-(Q703-S)', 'Net-(Q704-S)', '+12A', '-12A', '+5C', 'GND']:
                ts = b.by_net.get(net, [])
                if not ts and net not in b.pads_by_net:
                    continue
                wl = defaultdict(float)
                for t in ts:
                    wl[(t['layer'], round(t['w'], 2))] += t['len']
                zones = [(z['layers'], round(sum(f.get('area_mm2', 0) for f in z['filled'].values()))) for z in b.zones if z['net'] == net]
                print(' %s %-14s tracks %7.1f mm %s; vias %d; pads %d; zones %s' % (bn, net, sum(t['len'] for t in ts), {('%s %.2f' % k): round(v, 1) for k, v in sorted(wl.items())},
                                                                                   len(b.vias_by_net.get(net, [])), len(b.pads_by_net.get(net, [])), zones))
            # source-to-load analysis for the rails
            for net, src in (('+12A', ('FB701', '2')), ('-12A', ('FB702', '2')), ('+5C', ('U712', '3')), ('RAW_P', ('J708', '10')), ('RAW_N', ('J708', '1')),
                             ('Net-(Q703-S)', ('Q703', '2')), ('Net-(Q704-S)', ('Q704', '2'))):
                if src[0] not in b.fps:
                    # rail enters through the stack on this board
                    srcpads = [p for p in b.pads_by_net.get(net, []) if p['ref'] in ('J709', 'J710', 'J711', 'J712')]
                else:
                    srcpads = [b.pad(*src)]
                if not srcpads or net not in b.pads_by_net:
                    continue
                g = graph(b, net)
                srcn = [n for p in srcpads for n in pad_nodes(g, p)]
                seen = all_paths(g, srcn)
                rows = []
                unreached = []
                for p in b.pads_by_net[net]:
                    if p['ref'][0] not in 'UQCRFJ':
                        continue
                    ns = [n for n in pad_nodes(g, p) if n in seen]
                    if not ns:
                        unreached.append(p['ref'] + '.' + p['num'])
                        continue
                    r, d = min(seen[n] for n in ns)
                    rows.append((d, r, p['ref'] + '.' + p['num']))
                rows.sort(reverse=True)
                ic = [x for x in rows if x[2][0] == 'U']
                print('   %s from %s by tracks: reached %d pads, %d only through a plane/pour %s' % (net, src[0] if src[0] in b.fps else 'stack', len(rows), len(unreached), unreached[:6]))
                for d, r, name in (ic[:3] if ic else rows[:3]):
                    print('       longest: %-10s %6.1f mm  %.0f mohm' % (name, d, r * 1e3))


if __name__ == '__main__':
    main()
