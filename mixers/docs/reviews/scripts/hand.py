"""Hand-soldering access: for every hand-soldered joint, the nearest pad of a machine-placed part on the side where
the iron works (bounding-box edge to edge), and facing-part overlap between the two boards."""
import json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'out')


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return math.hypot(dx, dy)


def hand(f):
    r = f['ref']
    if f['tht']:
        return 'tht'
    if re.match(r'U70[146]$', r):
        return 'vca'
    if 'LED' in f['fpid']:
        return 'led'
    return None


for key in ('p5-face', 'p5-engine', 'cl-control', 'cl-main'):
    d = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    fps = [f for f in d['footprints'] if f['pads']]
    machine = [(f, p) for f in fps if not hand(f) and f['smd'] for p in f['pads']]
    print('==', key, 'machine pads', len(machine), 'sides', sorted(set(f['layer'] for f, _ in machine)))
    res = {}
    for f in fps:
        h = hand(f)
        if not h:
            continue
        for p in f['pads']:
            if not p['net'] and not p['num']:
                continue
            if h == 'tht':
                side = 'B.Cu' if f['layer'] == 'F.Cu' else 'F.Cu'      # solder side
            else:
                side = f['layer']
            best = (9e9, None)
            for mf, mp in machine:
                if mf['layer'] != side:
                    continue
                g = gap(p['bbox'], mp['bbox'])
                if g < best[0]:
                    best = (g, mf['ref'] + '.' + mp['num'])
            k = (h, side)
            if k not in res or best[0] < res[k][0]:
                res[k] = (best[0], f['ref'] + '.' + p['num'], best[1])
            res.setdefault((h, side, 'n'), [0])[0] += 1
            if best[0] < 0.8:
                res.setdefault((h, side, 'lt0.8'), []).append((round(best[0], 2), f['ref'] + '.' + p['num'], best[1]))
    for k, v in sorted(res.items(), key=str):
        if len(k) == 2:
            print('   %-4s joints soldered on %s: nearest machine pad %.2f mm (%s to %s); joints %d' % (k[0], k[1], v[0], v[1], v[2], res[(k[0], k[1], 'n')][0]))
        elif k[2] == 'lt0.8':
            print('        under 0.8 mm: %d  %s' % (len(v), sorted(v)[:8]))
    # SSI2164 pitch / pads
    for f in fps:
        if hand(f) == 'vca':
            print('   ', f['ref'], f['fpid'], f['layer'], [round(x, 2) for x in f['pos']], 'rot', f['rot'], 'pad', f['pads'][0]['size'])
