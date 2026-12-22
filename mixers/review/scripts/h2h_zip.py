"""Order ZIP against the panel board: Gerber and drill files re-exported from the committed panel with kicad-cli
(same origin) and compared line by line, ignoring only date/identity header lines."""
import collections, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def body(path):
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    return [l for l in lines if not re.search(r'CreationDate|Created by KiCad|^; DRILL file|TF.ProjectId|^; #@! TF.CreationDate', l)]


def flashes(lines):
    """(aperture definition, x, y) of every flash, so that aperture renumbering does not matter."""
    ap, cur, out = {}, None, collections.Counter()
    for l in lines:
        m = re.match(r'%ADD(\d+)(.*)\*%$', l)
        if m:
            ap[m.group(1)] = m.group(2); continue
        m = re.match(r'D(\d+)\*$', l)
        if m and int(m.group(1)) >= 10:
            cur = ap.get(m.group(1)); continue
        m = re.match(r'X(-?\d+)Y(-?\d+)D03\*$', l)
        if m:
            out[(cur, int(m.group(1)), int(m.group(2)))] += 1
    return out


for k in ('p5', 'cl'):
    a, b = os.path.join(ROOT, 'out/zip', k), os.path.join(ROOT, 'out/zip', k + '-re')
    print('==', k)
    for f in sorted(os.listdir(a)):
        pa, pb = os.path.join(a, f), os.path.join(b, f)
        x, y = body(pa), body(pb)
        if x == y:
            print('   %-30s %7d lines  identical to the re-export' % (f, len(x))); continue
        cx, cy = collections.Counter(x), collections.Counter(y)
        if cx == cy:
            print('   %-30s %7d lines  same lines in another order' % (f, len(x))); continue
        fx, fy = flashes(x), flashes(y)
        print('   %-30s lines %d / %d  DIFFERENT. flashes %d / %d; only in ZIP %d, only in re-export %d' % (f, len(x), len(y), sum(fx.values()), sum(fy.values()), sum((fx - fy).values()), sum((fy - fx).values())))
        for name, d in (('only in ZIP', fx - fy), ('only in re-export', fy - fx)):
            byap = collections.Counter()
            for (apd, X, Y), n in d.items():
                byap[apd] += n
            for apd, n in byap.most_common(6):
                ex = [(X / 1e6, Y / 1e6) for (a_, X, Y) in d if a_ == apd][:3]
                print('        %s: %d x %s  e.g. %s' % (name, n, apd, ex))
        nonflash_x = [l for l in x if not re.match(r'(X-?\d+Y-?\d+D03\*|%ADD|D\d+\*)$', l)]
        nonflash_y = [l for l in y if not re.match(r'(X-?\d+Y-?\d+D03\*|%ADD|D\d+\*)$', l)]
        print('        other lines equal:', collections.Counter(nonflash_x) == collections.Counter(nonflash_y))
