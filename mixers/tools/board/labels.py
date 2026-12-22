"""KiCad Python: print the reference of every larger part beside it, on free silkscreen, and the net name beside every test pad.

Each reference may stand anywhere near its part, upright or turned a quarter to the left. It keeps clear of pads, parts,
other printing, the screws and the board edge. Together they take the places that leave each one closest to its own part.
"""
import itertools
import math
import random
import pcbnew as p
import design as d

CELL = .05                                           # mm, raster of the free silkscreen
SIZES = (1.0, .8)                                    # letter height in mm, the larger one where it fits
STROKE = .15                                         # JLCPCB prints no thinner line
TO_PAD, TO_BODY, TO_PRINT, TO_EDGE = .15, .1, .15, .4
FAR = 4.0                                            # mm, the farthest a reference may stand from its part
BESIDE, LINES = 1.3, (-.45, .75)                     # mm from the middle of a test pad to its text, and up or down to the two lines
SILK, FAB = {'F': p.F_SilkS, 'B': p.B_SilkS}, {'F': p.F_Fab, 'B': p.B_Fab}
COPPER = {'F': p.F_Cu, 'B': p.B_Cu}


def printed(ref):
    """Everything but the small passives, which are only on the placement drawings."""
    return ref.startswith(('U', 'J', 'D', 'Q', 'SW', 'RV')) or ref in d.ELECTROLYTICS


def side_of(f):
    return 'B' if f.IsFlipped() else 'F'


def rect(box, more=0.0):
    return (box.GetLeft() / 1e6 - d.OFFSET[0] - more, box.GetTop() / 1e6 - d.OFFSET[1] - more,
            box.GetRight() / 1e6 - d.OFFSET[0] + more, box.GetBottom() / 1e6 - d.OFFSET[1] + more)


def body(f):
    """The outline of a part as (left, top, right, bottom): its drawing on the Fab layer, or the pad of a test point."""
    boxes = [rect(g.GetBoundingBox(), -g.GetWidth() / 2e6) for g in f.GraphicalItems()
             if g.GetClass() == 'PCB_SHAPE' and g.GetLayer() == FAB[side_of(f)]] or [rect(q.GetBoundingBox()) for q in f.Pads()]
    return tuple(pick(v) for pick, v in zip((min, min, max, max), zip(*boxes)))


def apart(a, b):
    """Gap between two boxes, 0 where they touch."""
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


class Free:
    """Which boxes on one side of the board are free of obstacles, answered from a summed raster."""

    def __init__(self, obstacles):
        x, y, X, Y = d.OUTLINE
        self.x, self.y = x, y
        self.nx, self.ny = round((X - x) / CELL), round((Y - y) / CELL)
        rows = [bytearray(self.nx) for _ in range(self.ny)]
        for u, v, U, V in [*obstacles, (x, y, X, y + TO_EDGE), (x, Y - TO_EDGE, X, Y), (x, y, x + TO_EDGE, Y), (X - TO_EDGE, y, X, Y)]:
            a, b = max(0, math.floor((u - x) / CELL)), min(self.nx, math.ceil((U - x) / CELL))
            if b > a:
                for j in range(max(0, math.floor((v - y) / CELL)), min(self.ny, math.ceil((V - y) / CELL))):
                    rows[j][a:b] = b'\1' * (b - a)
        self.sum = [[0] * (self.nx + 1)]
        for row in rows:
            self.sum.append([a + b for a, b in zip(self.sum[-1], itertools.accumulate(row, initial=0))])

    def __call__(self, u, v, U, V):
        a, b = math.floor((u - self.x) / CELL + 1e-6), math.ceil((U - self.x) / CELL - 1e-6)
        c, e = math.floor((v - self.y) / CELL + 1e-6), math.ceil((V - self.y) / CELL - 1e-6)
        if a < 0 or c < 0 or b > self.nx or e > self.ny:
            return False
        s = self.sum
        return s[e][b] - s[c][b] - s[e][a] + s[c][a] == 0


def obstacles(b, side):
    out = []
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.IsOnLayer(COPPER[side]) or q.HasHole():
                out.append(rect(q.GetBoundingBox(), TO_PAD))
        if side_of(f) == side and not f.GetReference().startswith('HOLE') and f.GetReference() not in d.TEST_PADS:
            out.append(tuple(v + s * TO_BODY for v, s in zip(body(f), (-1, -1, 1, 1))))
        if side_of(f) == side and f.GetReference() in d.TEST_PADS:
            out += [rect(t.GetBoundingBox(), TO_PRINT) for t in (f.Reference(), f.Value())]
        for g in f.GraphicalItems():
            if g.GetLayer() == SILK[side]:
                if g.GetClass() == 'PCB_SHAPE' and g.GetShape() == p.SHAPE_T_SEGMENT:
                    s, e = g.GetStart(), g.GetEnd()             # in short steps, because a slanted line fills little of its box
                    n = 1 if s.x == e.x or s.y == e.y else math.ceil(math.dist(s, e) / 2e5)
                    more = g.GetWidth() / 2e6 + TO_PRINT
                    at = [((s.x + (e.x - s.x) * i / n) / 1e6 - d.OFFSET[0], (s.y + (e.y - s.y) * i / n) / 1e6 - d.OFFSET[1]) for i in range(n + 1)]
                    out += [(min(u[0], w[0]) - more, min(u[1], w[1]) - more, max(u[0], w[0]) + more, max(u[1], w[1]) + more) for u, w in zip(at, at[1:])]
                else:
                    out.append(rect(g.GetBoundingBox(), TO_PRINT))
    out += [rect(t.GetBoundingBox(), TO_PRINT) for t in b.GetDrawings() if t.GetLayer() == SILK[side]]
    k = d.SPACER_KEEP + .1                                       # hidden under the screw head or the spacer
    return out + [(x - k, y - k, x + k, y + k) for x, y in d.SPACERS]


def ink(b, ref, size, cache={}):
    """Printed width and height of a reference."""
    if (ref, size) not in cache:
        t = p.PCB_TEXT(b)
        t.SetText(ref)
        t.SetTextSize(p.VECTOR2I(round(size * 1e6), round(size * 1e6)))
        t.SetTextThickness(round(STROKE * 1e6))
        box = t.GetEffectiveTextShape().BBox()
        cache[ref, size] = box.GetWidth() / 1e6, box.GetHeight() / 1e6
    return cache[ref, size]


def options(b, ref, own, free, others, vias):
    """Free places for one reference, best first: (cost, x, y, angle, size, box)."""
    out = []
    for size in SIZES:
        w, h = ink(b, ref, size)
        for angle, u, v in ((0, w / 2, h / 2), (90, h / 2, w / 2)):
            reach_x, reach_y = FAR + u, FAR + v
            for i in range(round((own[0] - reach_x) * 10), round((own[2] + reach_x) * 10) + 1):
                for j in range(round((own[1] - reach_y) * 10), round((own[3] + reach_y) * 10) + 1):
                    x, y = i / 10, j / 10
                    box = (x - u, y - v, x + u, y + v)
                    if not free(*box):
                        continue
                    gap = apart(box, own)
                    if gap > FAR:
                        continue
                    off = min(abs(x - (own[0] + own[2]) / 2), abs(y - (own[1] + own[3]) / 2))
                    out.append((gap + .08 * off + (.4 if angle else 0) + (.6 if size < 1 else 0), x, y, angle, size, box, gap))
    full = []
    for cost, x, y, angle, size, box, gap in sorted(out)[:1500]:
        cost += sum(.25 for c in vias if box[0] - .2 < c[0] < box[2] + .2 and box[1] - .2 < c[1] < box[3] + .2)
        near = min((apart(box, o) for o in others), default=9)
        if near < gap + .3:                                      # it would seem to name the neighbour
            cost += 1.5 + 2 * (gap - near)
        full.append((cost, x, y, angle, size, box))
    return sorted(full)


def clash(a, b):
    return a[0] - TO_PRINT < b[2] and b[0] - TO_PRINT < a[2] and a[1] - TO_PRINT < b[3] and b[1] - TO_PRINT < a[3]


def settle(places, seed=1, rounds=40000):
    """One place for every reference, so that none touches another."""
    rng, refs = random.Random(seed), sorted(places)
    now = {r: places[r][0] for r in refs}
    span = {r: [pick(q[5][k] for q in v) for k, pick in enumerate((min, min, max, max))] for r, v in places.items()}
    meets = {r: [s for s in refs if s != r and clash(span[r], span[s])] for r in refs}
    def around(r, q):
        return [s for s in meets[r] if clash(q[5], now[s][5])]
    best = None
    for k in range(rounds):
        heat = max(0, 1 - k / rounds * 1.3)
        r = rng.choice(refs)
        n = len(places[r])
        q = places[r][min(n - 1, int(n * rng.random() ** 3))]
        delta = q[0] - now[r][0] + 20 * (len(around(r, q)) - len(around(r, now[r])))
        if delta <= 0 or rng.random() < math.exp(-delta / (.02 + heat)):
            now[r] = q
        if k > rounds * .8 and k % 500 == 0 or k == rounds - 1:
            bad = sum(len(around(r, now[r])) for r in refs) // 2
            total = sum(q[0] for q in now.values())
            if best is None or (bad, total) < best[:2]:
                best = (bad, total, dict(now))
    return best


def write(t, side, size, angle, x, y, to=0):
    """Print a field with the middle of its letters at x, y. With to = -1 or 1 the letters begin at x and run towards smaller or larger x."""
    t.SetLayer(SILK[side])
    t.SetVisible(True)
    t.SetKeepUpright(False)
    t.SetTextSize(p.VECTOR2I(round(size * 1e6), round(size * 1e6)))
    t.SetTextThickness(round(STROKE * 1e6))
    t.SetHorizJustify(p.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(p.GR_TEXT_V_ALIGN_CENTER)
    t.SetMirrored(side == 'B')
    t.SetTextAngleDegrees(angle)
    at = p.VECTOR2I(round((x + d.OFFSET[0]) * 1e6), round((y + d.OFFSET[1]) * 1e6))
    t.SetPosition(at)
    box, q = t.GetEffectiveTextShape().BBox(), t.GetPosition()   # letters do not sit exactly on their anchor
    t.SetPosition(p.VECTOR2I(q.x + at.x - (box.GetRight(), box.Centre().x, box.GetLeft())[to + 1], q.y + at.y - box.Centre().y))


def test_pads(b):
    """The net name of every test pad beside it, and its reference below in smaller letters. All read in one direction."""
    for f in b.GetFootprints():
        if f.GetReference() in d.TEST_PADS:
            x, y, to = d.TEST_PADS[f.GetReference()]
            for t, size, down in zip((f.Value(), f.Reference()), SIZES, LINES):
                write(t, side_of(f), size, 0, x + to * BESIDE, y + down, to)


def place(b):
    """Put every reference on the silkscreen. Returns the refs that found no room."""
    test_pads(b)
    lost, report = [], []
    for side in 'FB':
        parts = {f.GetReference(): f for f in b.GetFootprints() if side_of(f) == side and printed(f.GetReference())}
        if not parts:
            continue
        free = Free(obstacles(b, side))
        bodies = {r: body(f) for r, f in parts.items()}
        vias = [(t.GetPosition().x / 1e6 - d.OFFSET[0], t.GetPosition().y / 1e6 - d.OFFSET[1]) for t in b.GetTracks() if t.Type() == p.PCB_VIA_T]
        places = {}
        for r in parts:
            x, y, X, Y = (v + s * (FAR + 5) for v, s in zip(bodies[r], (-1, -1, 1, 1)))
            near = [o for q, o in bodies.items() if q != r and o[0] < X and o[2] > x and o[1] < Y and o[3] > y]
            places[r] = options(b, r, bodies[r], free, near, [c for c in vias if x < c[0] < X and y < c[1] < Y])
        lost += [r for r in parts if not places[r]]
        places = {r: v for r, v in places.items() if v}
        bad, total, chosen = settle(places)
        for r in sorted(chosen):
            hit = [s for s in chosen if s != r and clash(chosen[r][5], chosen[s][5])]
            if hit:
                lost.append(r)
        for r, (_, x, y, angle, size, box) in chosen.items():
            write(parts[r].Reference(), side, size, angle, x, y)
            report.append((round(apart(box, bodies[r]), 2), r, size, angle))
    return sorted(set(lost)), sorted(report, reverse=True)
