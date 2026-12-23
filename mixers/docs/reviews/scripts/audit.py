"""Measured minimum features of each board, to compare with JLCPCB's published limits."""
import math
import sys
from collections import Counter, defaultdict

from lib import Board, dist, seg_point_dist, seg_seg_dist

KEYS = ['p5-face', 'p5-engine', 'p5-panel', 'cl-control', 'cl-main', 'cl-panel']


def holes(b):
    """(kind, net, a, b, radius, ref) for every drilled hole; a slot is a segment a-b."""
    out = []
    for v in b.vias:
        out.append(('via', v['net'], tuple(v['pos']), tuple(v['pos']), v['drill'] / 2, 'via'))
    for f in b.d['footprints']:
        for p in f['pads']:
            dx, dy = p['drill']
            if dx <= 0:
                continue
            kind = 'npth' if p['attr'] == 3 else 'pth'
            x, y = p['pos']
            if abs(dx - dy) < 1e-6:
                out.append((kind, p['net'], (x, y), (x, y), dx / 2, f['ref'] + '.' + p['num']))
            else:
                th = math.radians(p['rot'])
                if dx > dy:
                    h, r, ux, uy = (dx - dy) / 2, dy / 2, math.cos(th), -math.sin(th)
                else:
                    h, r, ux, uy = (dy - dx) / 2, dx / 2, math.sin(th), math.cos(th)
                out.append((kind + '-slot', p['net'], (x - h * ux, y - h * uy), (x + h * ux, y + h * uy), r, f['ref'] + '.' + p['num']))
    return out


def main():
    for key in KEYS:
        b = Board(key)
        print('=' * 12, key)
        print('track widths:', sorted(Counter(round(t['w'], 3) for t in b.tracks).items()))
        print('vias (dia, drill):', sorted(Counter((round(v['dia'], 3), round(v['drill'], 3)) for v in b.vias).items()))
        # annular rings of plated holes
        ann = defaultdict(list)
        for f in b.d['footprints']:
            for p in f['pads']:
                if p['drill'][0] > 0 and p['attr'] != 3:
                    a = min((p['size'][0] - p['drill'][0]) / 2, (p['size'][1] - p['drill'][1]) / 2)
                    ann[(f['fpid'].split(':')[-1], tuple(round(x, 2) for x in p['size']), tuple(round(x, 2) for x in p['drill']), round(a, 3))].append(f['ref'] + '.' + p['num'])
        print('plated holes, by footprint (pad size, drill, smallest ring, count):')
        for k, v in sorted(ann.items(), key=lambda kv: kv[0][3]):
            print('   ring %.3f  pad %s drill %s  %s x%d  e.g. %s' % (k[3], k[1], k[2], k[0], len(v), v[0]))
        np_ = [(f['ref'], p['drill']) for f in b.d['footprints'] for p in f['pads'] if p['drill'][0] > 0 and p['attr'] == 3]
        print('non-plated holes:', sorted(Counter((round(d[0], 2), round(d[1], 2)) for _, d in np_).items()))
        hs = holes(b)
        # hole to hole
        cell = defaultdict(list)
        for i, h in enumerate(hs):
            cx, cy = (h[2][0] + h[3][0]) / 2, (h[2][1] + h[3][1]) / 2
            cell[(int(cx // 3), int(cy // 3))].append(i)
        best = {}
        for (cx, cy), idxs in cell.items():
            for i in idxs:
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        for j in cell.get((cx + ox, cy + oy), ()):
                            if j <= i:
                                continue
                            a, c = hs[i], hs[j]
                            d = seg_seg_dist(a[2], a[3], c[2], c[3]) - a[4] - c[4]
                            kind = '-'.join(sorted((a[0].split('-')[0], c[0].split('-')[0])))
                            if kind not in best or d < best[kind][0]:
                                best[kind] = (d, a[5], c[5], a[2])
        print('closest drilled holes, edge to edge:', {k: (round(v[0], 3), v[1], v[2], [round(x, 2) for x in v[3]]) for k, v in sorted(best.items())})
        # hole to other-net copper (tracks and pads; zones are covered by the layout's own hole clearance rule)
        grid = defaultdict(list)
        for t in b.tracks:
            x0, x1 = sorted((t['a'][0], t['b'][0]))
            y0, y1 = sorted((t['a'][1], t['b'][1]))
            for gx in range(int(x0 // 2), int(x1 // 2) + 1):
                for gy in range(int(y0 // 2), int(y1 // 2) + 1):
                    grid[(gx, gy)].append(t)
        worst = {}
        for h in hs:
            cx, cy = (h[2][0] + h[3][0]) / 2, (h[2][1] + h[3][1]) / 2
            for gx in range(int((cx - 2.5) // 2), int((cx + 2.5) // 2) + 1):
                for gy in range(int((cy - 2.5) // 2), int((cy + 2.5) // 2) + 1):
                    for t in grid.get((gx, gy), ()):
                        if t['net'] == h[1] and h[0].startswith(('via', 'pth')):
                            continue
                        d = seg_seg_dist(h[2], h[3], tuple(t['a']), tuple(t['b'])) - h[4] - t['w'] / 2
                        k = h[0].split('-')[0] + ' hole to track'
                        if k not in worst or d < worst[k][0]:
                            worst[k] = (d, h[5], t['net'], t['layer'], h[2])
        print('closest other-net track to a hole edge:', {k: (round(v[0], 3), v[1], v[2], v[3], [round(x, 2) for x in v[4]]) for k, v in sorted(worst.items())})
        # copper to edge
        edges = []
        for dr in b.d['drawings']:
            if dr['layer'] != 'Edge.Cuts' or dr['cls'] != 'PCB_SHAPE':
                continue
            if 'r' in dr and dr.get('shape') == 3:
                edges.append(('c', dr['c'], dr['r']))
            elif 'poly' in dr:
                for ring in dr['poly']:
                    for i in range(len(ring)):
                        edges.append(('s', ring[i], ring[(i + 1) % len(ring)]))
            elif dr.get('shape') == 1:      # rectangle
                (x0, y0), (x1, y1) = dr['a'], dr['b']
                for a, c in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                    edges.append(('s', a, c))
            else:
                edges.append(('s', dr['a'], dr['b']))      # arcs as chords (short arcs only)
        for f in b.d['footprints']:
            pass
        best_e = (9, None)
        for t in b.tracks:
            for e in edges:
                if e[0] == 's':
                    d = seg_seg_dist(tuple(t['a']), tuple(t['b']), tuple(e[1]), tuple(e[2])) - t['w'] / 2
                else:
                    d = abs(seg_point_dist(e[1], t['a'], t['b']) - e[2]) - t['w'] / 2 if seg_point_dist(e[1], t['a'], t['b']) > e[2] else -1
                if d < best_e[0]:
                    best_e = (d, (t['net'], t['layer'], t['a']))
        print('closest track to Edge.Cuts (board file outline only):', round(best_e[0], 3), best_e[1], ' edge items', len(edges))
        # silkscreen text
        silk = []
        for f in b.d['footprints']:
            for t in f['texts']:
                if t['layer'] in ('F.SilkS', 'B.SilkS', 'F.Silkscreen', 'B.Silkscreen') and t.get('visible', True):
                    silk.append((t['h'], t['thick'], t['kind'], f['ref'], t['layer'], t['draw_angle'] if 'draw_angle' in t else t['angle'], t.get('shown', t['text'])))
        for dr in b.d['drawings']:
            if dr['cls'] == 'PCB_TEXT' and 'Silk' in dr['layer']:
                silk.append((dr['h'], dr['thick'], 'board', '', dr['layer'], dr['angle'], dr['text']))
        refs = [s for s in silk if s[2] == 'Reference']
        print('silk texts: %d total, %d references; sizes (h, thickness): %s' % (len(silk), len(refs), sorted(Counter((round(s[0], 2), round(s[1], 3)) for s in silk).items())))
        print('   reference angles by layer:', dict(Counter((s[4], round(s[5]) % 360) for s in refs)))
        print('   footprints %d, with visible silk reference %d' % (len(b.d['footprints']), len({s[3] for s in refs})))
        other = [s for s in silk if s[2] != 'Reference']
        print('   other silk text:', Counter((s[4], s[6]) for s in other).most_common(12))


if __name__ == '__main__':
    main()
