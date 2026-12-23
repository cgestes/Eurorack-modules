"""Test pads: side, size, mask opening, nearest other copper, nearest part, label, and the cable strips of the rear headers."""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Board, dist, seg_point_dist
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')


def rect_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def circ_rect(c, r, b):
    return math.hypot(max(b[0] - c[0], c[0] - b[2], 0), max(b[1] - c[1], c[1] - b[3], 0)) - r


for lay, key, panel, kx in (('P5', 'p5-engine', 'p5', 18.53), ('CL', 'cl-main', 'cl', 17.68)):
    b = Board(key)
    d = b.d
    x0, y0, x1, y1 = d['edge_bbox']
    tps = sorted((f for f in d['footprints'] if re.match(r'TP\d+$', f['ref'])), key=lambda f: int(f['ref'][2:]))
    print('=' * 12, lay, key, 'test pads', len(tps), 'on', sorted({f['layer'] for f in tps}), 'attrs', sorted({(f['smd'], f['tht'], f['excl_bom'], f['excl_pos'], f['board_only'], f['dnp']) for f in tps}))
    others = [x for bk in (('p5-face',) if lay == 'P5' else ('cl-control',)) for x in Board(bk).d['footprints'] if re.match(r'TP\d+$', x['ref'])]
    print('   test pads on the other board:', [(f['ref'], f['layer']) for f in others])
    # mask openings from the order ZIP (panel coordinates: x + kx - 60, y: 150 - (y - 9.25))
    mask = []
    ap, cur = {}, None
    zf = [f for f in os.listdir(os.path.join(OUT, 'zip', panel)) if f.endswith('B_Mask.gbs')][0]
    for l in open(os.path.join(OUT, 'zip', panel, zf)):
        l = l.strip()
        m = re.match(r'%ADD(\d+)(.*)\*%$', l)
        if m:
            ap[m.group(1)] = m.group(2); continue
        m = re.match(r'D(\d+)\*$', l)
        if m and int(m.group(1)) >= 10:
            cur = ap.get(m.group(1)); continue
        m = re.match(r'X(-?\d+)Y(-?\d+)D03\*$', l)
        if m:
            mask.append((int(m.group(1)) / 1e6, int(m.group(2)) / 1e6, cur))
    paste_b = [f for f in os.listdir(os.path.join(OUT, 'zip', panel)) if 'B_Paste' in f]
    rear_fps = [f for f in d['footprints'] if f['layer'] == 'B.Cu' and not re.match(r'TP\d+$', f['ref']) and f['pads']]
    tht_front = [f for f in d['footprints'] if f['layer'] == 'F.Cu' and f['tht']]
    silk = []
    for f in d['footprints']:
        for t in f['texts']:
            if t['layer'] in ('B.SilkS', 'B.Silkscreen') and t.get('visible', True):
                silk.append((f['ref'], t['kind'], t.get('shown', t['text']), t['pos'], t['h'], t['thick'], t.get('draw_angle', t['angle']), t['mirrored']))
    for dr in d['drawings']:
        if dr['cls'] == 'PCB_TEXT' and dr['layer'] in ('B.SilkS', 'B.Silkscreen'):
            silk.append(('', 'board', dr['text'], dr['pos'], dr['h'], dr['thick'], dr['angle'], dr['mirrored']))
    rows = []
    for f in tps:
        p = f['pads'][0]
        c, r = p['pos'], p['size'][0] / 2
        # nearest other-net copper on the rear layer
        best = (9e9, '')
        for t in b.tracks:
            if t['layer'] != 'B.Cu' or t['net'] == p['net']:
                continue
            g = seg_point_dist(c, t['a'], t['b']) - t['w'] / 2 - r
            if g < best[0]:
                best = (g, 'track ' + t['net'])
        for v in b.vias:
            if v['net'] == p['net']:
                continue
            g = dist(c, v['pos']) - v['dia'] / 2 - r
            if g < best[0]:
                best = (g, 'via ' + v['net'])
        bestpad = (9e9, '')
        for f2 in d['footprints']:
            if f2 is f:
                continue
            for p2 in f2['pads']:
                if 'B.Cu' not in p2['layers']:
                    continue
                g = circ_rect(c, r, p2['bbox'])
                if p2['net'] != p['net'] and g < best[0]:
                    best = (g, 'pad %s.%s %s' % (f2['ref'], p2['num'], p2['net']))
                if g < bestpad[0]:
                    bestpad = (g, '%s.%s %s' % (f2['ref'], p2['num'], p2['net'] or 'no net'))
        # pour of another net around the pad
        zgap = None
        for z in b.zones:
            if 'B.Cu' in z['filled'] and z['net'] != p['net']:
                for ang in range(0, 360, 10):
                    for k in range(1, 40):
                        q = (c[0] + (r + 0.025 * k) * math.cos(math.radians(ang)), c[1] + (r + 0.025 * k) * math.sin(math.radians(ang)))
                        if b.in_fill(q, 'B.Cu', z['net']):
                            if zgap is None or 0.025 * k < zgap[0]:
                                zgap = (0.025 * k, z['net'])
                            break
        # nearest rear part (courtyard) and nearest through-hole joint of a front part
        np_ = min(((circ_rect(c, r, f2['courtyard']) if f2.get('courtyard') else min(circ_rect(c, r, q['bbox']) for q in f2['pads']), f2['ref']) for f2 in rear_fps), default=(99, ''))
        # mask opening at the pad
        px, py = c[0] + kx - 60, 150 - (c[1] - 9.25)
        mo = [m for m in mask if abs(m[0] - px) < 0.01 and abs(m[1] - py) < 0.01]
        # label: nearest rear silk text
        lab = sorted(silk, key=lambda s: dist(s[3], c))[:2]
        rows.append((f['ref'], p['net'], f['value'], c, 2 * r, best, bestpad, zgap, np_, mo, lab, p))
        print('  %-5s %-6s value %-6s panel (%.2f, %.2f) dia %.2f shape %s  other-net copper %.2f mm (%s); pour %s; nearest exposed pad %.2f mm (%s); nearest rear part %.2f mm (%s); mask opening %s' % (
            f['ref'], p['net'], f['value'], c[0] - 100, c[1] - 40, 2 * r, p['shape'], best[0], best[1], ('%.2f mm %s' % zgap) if zgap else 'none within 1 mm', bestpad[0], bestpad[1], np_[0], np_[1], [m[2] for m in mo] or 'NONE'))
        for s in lab:
            print('          silk %-9s "%s" at %.2f mm from the pad centre, height %.2f, line %.2f, angle %s, mirrored %s (owner %s)' % (s[1], s[2], dist(s[3], c), s[4], s[5], s[6], s[7], s[0]))
    print('   smallest gap to other-net copper: %.2f mm; smallest gap to another exposed pad: %.2f mm; bottom paste file in ZIP: %s' % (min(x[5][0] for x in rows), min(x[6][0] for x in rows), paste_b or 'none'))
    # rear headers and their cable strips
    print('   rear-side parts:', sorted((f['ref'], f['value'], f['fpid'].split(':')[-1]) for f in rear_fps if not f['ref'].startswith('C7') ))
    for f in rear_fps:
        if not re.match(r'J70[4-8]$', f['ref']):
            continue
        xs = [p['pos'][0] for p in f['pads']]; ys = [p['pos'][1] for p in f['pads']]
        horiz = (max(xs) - min(xs)) > (max(ys) - min(ys))            # long axis along x?
        n = len(f['pads'])
        long_c = ((min(xs) + max(xs)) / 2) if horiz else ((min(ys) + max(ys)) / 2)
        wcable = n * 1.27                                               # ribbon width
        body = (n / 2 - 1) * 2.54 + 7.6                                 # IDC socket body length, approx
        half = max(wcable, body) / 2 + 0.5
        cy = f.get('courtyard')
        print('   %s %-10s %d pins at panel x %.2f..%.2f, y %.2f..%.2f (long axis %s); ribbon %.1f mm wide leaves along %s; courtyard %s' % (
            f['ref'], f['value'], n, min(xs) - 100, max(xs) - 100, min(ys) - 40, max(ys) - 40, 'x' if horiz else 'y', wcable, 'y' if horiz else 'x', [round(v - o, 2) for v, o in zip(cy, (100, 40, 100, 40))] if cy else None))
        for r_ in rows:
            c = r_[3]
            along = c[0] if horiz else c[1]
            if abs(along - long_c) < half + r_[4] / 2:
                side = (c[1] - (min(ys) + max(ys)) / 2) if horiz else (c[0] - (min(xs) + max(xs)) / 2)
                ext = 'board-edge side' if (not horiz and ((side > 0 and x1 - max(xs) < 12) or (side < 0 and min(xs) - x0 < 12))) else 'board side'
                print('        %s %s lies in the strip of this cable, %.1f mm %s of the header centre line (%s)' % (r_[0], r_[1], abs(side), ('right (panel +x)' if side > 0 else 'left (panel -x)') if not horiz else ('below' if side > 0 else 'above'), ext))
    print('   board edge x %.2f..%.2f' % (x0 - 100, x1 - 100))
