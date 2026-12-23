"""Part heights in the gap between the two boards.
For every pair of parts that face each other across the gap (rear of the front board, front of the rear board)
and overlap in plan, add the two heights and compare with the gap. Heights are a table by footprint, taken as the
datasheet maximum of the ordered part or a stated typical; through-hole tails are counted on the solder side."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
GAP = 11.0   # 2.54 mm socket 8.5 mm + header plastic 2.5 mm
BOARD = 1.6

BODY = {  # height above its own side
    'R_0402_1005Metric': 0.40, 'C_0402_1005Metric': 0.55, 'LED_0402_1005Metric': 0.45,
    'R_0603_1608Metric': 0.55, 'C_0603_1608Metric': 0.90, 'L_0805_2012Metric': 1.05,
    'R_1206_3216Metric': 0.65, 'C_1206_3216Metric': 1.80, 'C_1210_3225Metric': 2.70,
    'SOIC-14_3.9x8.7mm_P1.27mm': 1.75, 'SOIC-16_3.9x9.9mm_P1.27mm': 1.75, 'SOIC-8_3.9x4.9mm_P1.27mm': 1.75,
    'TSSOP-14_4.4x5mm_P0.65mm': 1.20, 'VSSOP-8_3x3mm_P0.65mm': 1.10, 'SOT-23': 1.12, 'TO-252-2': 2.40,
    'CP_Elec_6.3x5.4': 5.80,   # 5.4 mm can, 5.8 mm with its tolerance and base
    'TestPad_1.5mm': 0.0, 'MountingHole_2.7mm_M2.5': 0.0,
}
# through-hole parts: (body height on its own side, pin length below the body)
THT = {
    'PJ301M12': (10.0, 3.5), 'PJ366ST': (10.0, 3.5), 'Alpha_T18_single': (6.5, 3.5), 'Alpha_T18_dual': (9.0, 3.5),
    'DW9': (9.0, 3.5),
    'IDC-Header_2x03_P2.54mm_Vertical': (9.1, 3.0), 'IDC-Header_2x05_P2.54mm_Vertical': (9.1, 3.0),
    'IDC-Header_2x12_P2.54mm_Vertical': (9.1, 3.0), 'IDC-Header_2x13_P2.54mm_Vertical': (9.1, 3.0),
    'PinSocket_1x36_P2.54mm_Vertical': (8.5, 3.0), 'PinHeader_1x36_P2.54mm_Vertical': (2.5 + 6.1, 3.0),
    'Stack_1x36_pins': (2.5 + 6.1, 3.0), 'Stack_1x36_socket': (8.5, 3.0),
}
STACK = ('PinSocket_1x36', 'PinHeader_1x36', 'Stack_1x36')

def load(key):
    return json.load(open(os.path.join(OUT, 'dump', key + '.json')))

def items(d, gap_side):
    """Things standing in the gap on this board: (ref, kind, height, box)."""
    out = []
    for f in d['footprints']:
        fp = f['fpid'].split(':')[-1]
        if fp.startswith(STACK):
            continue
        cy = f.get('courtyard')
        if fp in THT:
            body, pin = THT[fp]
            if f['layer'] == gap_side:
                out.append((f['ref'], fp, body, cy, 'body'))
            else:
                # solder tails on the gap side, at each drilled pad
                for p in f['pads']:
                    if p['drill'][0] > 0 and p['attr'] != 3:
                        x, y = p['pos']
                        r = max(p['size']) / 2
                        out.append((f['ref'] + '.' + p['num'], fp, max(pin - BOARD, 0.5), [x - r, y - r, x + r, y + r], 'tail'))
        else:
            if fp not in BODY:
                print('   no height for', fp, f['ref'])
                continue
            if f['layer'] == gap_side and BODY[fp] > 0:
                out.append((f['ref'], fp, BODY[fp], cy, 'body'))
    return out

def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])

def main():
    for name, front, rear in [('P5', 'p5-face', 'p5-engine'), ("Claude's", 'cl-control', 'cl-main')]:
        fa, re_ = items(load(front), 'B.Cu'), items(load(rear), 'F.Cu')
        print('=' * 10, name, ' gap %.1f mm' % GAP)
        for label, lst in (('front board, rear side', fa), ('rear board, front side', re_)):
            tall = sorted(lst, key=lambda t: -t[2])[:1][0]
            kinds = {}
            for t in lst:
                k = (t[1], t[4])
                kinds[k] = max(kinds.get(k, 0), t[2])
            print('  %s: %d items; tallest %.2f mm (%s %s)' % (label, len(lst), tall[2], tall[0], tall[1]))
            print('     ' + ', '.join('%s %s %.2f' % (k[0], k[1], v) for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])))
        pairs = []
        for a in fa:
            for b in re_:
                ox, oy = overlap(a[3], b[3])
                if ox > 0 and oy > 0:
                    pairs.append((a[2] + b[2], a, b, ox, oy))
        pairs.sort(key=lambda t: -t[0])
        print('  facing pairs that overlap in plan: %d; five tallest sums:' % len(pairs))
        for s, a, b, ox, oy in pairs[:5]:
            print('     %.2f mm = %s (%s, %.2f) + %s (%s, %.2f); overlap %.2f x %.2f mm; free %.2f mm' % (s, a[0], a[4], a[2], b[0], b[4], b[2], ox, oy, GAP - s))
        # what stands opposite the tallest rear-board parts
        for b in sorted(re_, key=lambda t: -t[2])[:3]:
            opp = [(a[2], a[0], a[4]) for a in fa if min(overlap(a[3], b[3])) > 0]
            print('     opposite %s (%.2f mm): %s' % (b[0], b[2], sorted(opp, reverse=True)[:4] or 'nothing'))
        # stack connector rows
        for key in (front, rear):
            for f in load(key)['footprints']:
                fp = f['fpid'].split(':')[-1]
                if fp.startswith(STACK):
                    xs = [p['pos'][0] for p in f['pads']]; ys = [p['pos'][1] for p in f['pads']]
                    print('     %s %s %s on %s: x %.2f, y %.2f to %.2f' % (key, f['ref'], fp, f['layer'], sum(xs) / len(xs), min(ys), max(ys)))

if __name__ == '__main__':
    main()
