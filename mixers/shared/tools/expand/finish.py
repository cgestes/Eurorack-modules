"""Final copper, connector identification and probe access. All offsets are in panel mm."""

from collections import defaultdict
from math import hypot, dist, ceil, floor
from project import EDGE, W, CV, REV, PRODUCT, BYPASS, IDC, PROBES
from boards5 import p, pos, xy, vec, zone


def rect(g):
    b = g.GetBoundingBox()
    return (*xy(b.GetOrigin()), *xy(b.GetEnd()))


def bounds(boxes):
    a, b, c, d = zip(*boxes)
    return min(a), min(b), max(c), max(d)


def gap(a, b):
    return hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def stitch(b, name):
    engine = name == "Engine"
    plane = p.In1_Cu if engine else p.In2_Cu
    core = p.In2_Cu if engine else p.In1_Cu
    # Keep plane copper away from the sums. These secondary pours supplement
    # the routed rails and do not replace any of their point-to-point links.
    if CV:
        zone(b, "+5C", core, EDGE, 1)
    elif engine:
        zone(b, "+12A", core, (0.2, 9.25, 26.8, 119.25), 1)
        zone(b, "-12A", core, (27.2, 9.25, 45, 68), 1)
        zone(b, "+5C", core, (27.2, 68.4, 70.25, 119.25), 1)

    # Stitch only against a complete first fill. An empty plane can silently
    # discard hundreds of ground vias even though the final DRC still passes.
    for _ in range(2):
        if not p.ZONE_FILLER(b).Fill(b.Zones()):
            continue
        filled = {
            z.GetLayer(): z.GetFilledPolysList(z.GetLayer())
            for z in b.Zones()
            if z.GetNetname() == "GND"
        }
        if all(filled[layer].OutlineCount() for layer in (plane, p.F_Cu, p.B_Cu)):
            break
    else:
        raise RuntimeError(f"{name}: missing ground copper before stitching")
    grid = defaultdict(list)

    def mark(box, ob):
        x, y, u, v = box
        for a in range(floor((x - 1) / 2), floor((u + 1) / 2) + 1):
            for d in range(floor((y - 1) / 2), floor((v + 1) / 2) + 1):
                grid[a, d].append(ob)

    ground, signals, thermal = [], [], []
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            x, y = xy(t.GetPosition())
            (ground if t.GetNetname() == "GND" else signals).append((x, y))
            mark((x, y, x, y), (x, y, x, y, 0.68))
        elif t.GetNetname() != "GND":
            mark(rect(t), (*xy(t.GetStart()), *xy(t.GetEnd()), 0.415 + p.ToMM(t.GetWidth()) / 2))
    bypass = []
    for f in b.GetFootprints():
        r = f.GetReference()
        for a in f.Pads():
            mark(rect(a), (*rect(a), 0))
            if a.GetNetname() != "GND":
                continue
            if a.GetAttribute() == p.PAD_ATTRIB_PTH:
                ground.append(xy(a.GetPosition()))
            elif r in BYPASS.values() or r.startswith("U"):
                x, y = xy(a.GetPosition())
                if f.GetValue().startswith("L78"):
                    for delta in (-2.4, -0.8, 0.8, 2.4):
                        for s in (-1, 1):
                            thermal.append(
                                (x + s * 3.48, y + delta) if CV else (x + delta, y + s * 3.48)
                            )
                else:
                    bypass.append((x, y))

    def near(point):
        return min(dist(point, g) for g in ground)

    def try_via(x, y):
        if not (1.1 <= x <= W - 0.70 and 9.91 <= y <= 118.55):
            return False
        for a, c, u, v, r in grid[int(x // 2), int(y // 2)]:
            if not r:
                if max(a - x, x - u, c - y, y - v) < 0.411:
                    return False
            else:
                dx, dy = u - a, v - c
                t = (
                    max(0, min(1, ((x - a) * dx + (y - c) * dy) / (dx * dx + dy * dy)))
                    if dx or dy
                    else 0
                )
                if hypot(x - a - t * dx, y - c - t * dy) < r:
                    return False
        loc = pos(x, y)
        if not filled[plane].Contains(loc) or not any(
            filled[z].Contains(loc) for z in (p.F_Cu, p.B_Cu)
        ):
            return False
        via = p.PCB_VIA(b)
        via.SetPosition(loc)
        via.SetWidth(500000)
        via.SetDrill(250000)
        via.SetLayerPair(p.F_Cu, p.B_Cu)
        via.SetNet(b.FindNet("GND"))
        b.Add(via)
        mark((x, y, x, y), (x, y, x, y, 0.68))
        ground.append((x, y))
        return True

    def add(pt, radius, step=0.2):
        x, y = pt
        k = ceil(radius / step)
        for a, c in offsets(k):
            if hypot(a, c) * step > radius:
                break
            if try_via(round(x + a * step, 3), round(y + c * step, 3)):
                return True
        return False

    from functools import lru_cache

    @lru_cache(None)
    def offsets(k):
        return sorted(
            ((a, c) for a in range(-k, k + 1) for c in range(-k, k + 1)),
            key=lambda q: q[0] ** 2 + q[1] ** 2,
        )

    for pt in thermal:
        if near(pt) > 0.85:
            add(pt, 0.65, 0.1)
    for pt in bypass:
        if near(pt) > 1.24:
            add(pt, 1.45, 0.05)
    for pt in sorted(signals):
        if near(pt) > 1.8:
            add(pt, 2.94, 0.1)
    for row in range(26):
        for j in range(ceil(W / 4.15) + 1):
            pt = (min(1.35 + 4.15 * j, W - 1.05), 10.45 + row * 4.29)
            if near(pt) > 3.05:
                add(pt, 1.3)
    print(
        "return max",
        max(near(pt) for pt in signals),
        "bypass max",
        max((near(pt) for pt in bypass), default=0),
        "GND sites",
        len(ground),
    )


def widen(b):
    # Widen unobstructed feed segments. Leave tight pin escapes as routed.
    from project import RAW

    obstacles = []
    for a in b.GetPads():
        obstacles.append(
            (
                a.GetNetname(),
                (
                    (p.B_Cu if a.IsOnLayer(p.B_Cu) else p.F_Cu)
                    if a.GetAttribute() == p.PAD_ATTRIB_SMD
                    else None
                ),
                *rect(a),
                0,
            )
        )
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            x, y = xy(t.GetPosition())
            obstacles.append((t.GetNetname(), None, x, y, x, y, 0.25))
        else:
            obstacles.append(
                (
                    t.GetNetname(),
                    t.GetLayer(),
                    *xy(t.GetStart()),
                    *xy(t.GetEnd()),
                    p.ToMM(t.GetWidth()) / 2,
                )
            )
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            continue
        n = t.GetNetname()
        if n not in RAW and not (
            not CV and t.GetLayer() != p.B_Cu and n in ("-12A", "+12A") and t.GetWidth() == 220000
        ):
            continue
        x, y = xy(t.GetStart())
        u, v = xy(t.GetEnd())
        box = min(x, u), min(y, v), max(x, u), max(y, v)
        obs = [
            (a, c, d, e, r)
            for nn, l, a, c, d, e, r in obstacles
            if nn != n
            and l in (None, t.GetLayer())
            and gap(box, (min(a, d), min(c, e), max(a, d), max(c, e))) < 1.2
        ]
        steps = ceil(hypot(u - x, v - y) * 20)
        limit = 0.4 if n in RAW else 0.25
        for j in range(steps + 1):
            X, Y = x + (u - x) * j / steps, y + (v - y) * j / steps
            for a, c, d, e, r in obs:
                if r:
                    dx, dy = d - a, e - c
                    z = (
                        max(0, min(1, ((X - a) * dx + (Y - c) * dy) / (dx * dx + dy * dy)))
                        if dx or dy
                        else 0
                    )
                    margin = hypot(X - a - z * dx, Y - c - z * dy) - r
                else:
                    margin = hypot(max(a - X, X - d, 0), max(c - Y, Y - e, 0))
                limit = min(limit, margin - 0.18)
        for width in (0.8, 0.65, 0.5, 0.4, 0.32):
            if width / 2 <= limit and t.GetWidth() < round(width * 1e6):
                t.SetWidth(round(width * 1e6))
                break


def legend(b, name):
    """Allocate legible space for the actual ink, on the fitted side of each device."""
    obstacles = [[], []]
    refs = {f.GetReference(): f for f in b.GetFootprints()}
    body = {}
    for r, f in refs.items():
        z = int(f.IsFlipped())
        fab = []
        for g in f.GraphicalItems():
            if not isinstance(g, p.PCB_SHAPE):
                continue
            if g.GetLayer() in (p.B_SilkS, p.F_SilkS):
                obstacles[z].append(rect(g))
            if g.GetLayer() in (p.B_Fab, p.F_Fab):
                fab.append(rect(g))
        body[r] = bounds(fab or [rect(a) for a in f.Pads()])
        obstacles[z].append(body[r])
        for a in f.Pads():
            for j, layer in enumerate((p.F_Mask, p.B_Mask)):
                if a.IsOnLayer(layer):
                    obstacles[j].append(rect(a))

    def write(label, x, y, z, width=0.71, rot=0, f=None, strict=True):
        field = f if f is not None else p.PCB_TEXT(b)
        if f is None:
            field.SetText(label)
        field.SetTextSize(vec(width, 1))
        field.SetTextThickness(150000)
        field.SetLayer([p.F_SilkS, p.B_SilkS][z])
        field.SetMirrored(bool(z))
        field.SetTextAngleDegrees(rot)
        field.SetPosition(pos(x, y))
        shape = p.SHAPE_POLY_SET()
        field.TransformTextToPolySet(shape, 0, 1000, p.ERROR_OUTSIDE)
        bb = shape.BBox()
        box = (*xy(bb.GetOrigin()), *xy(bb.GetEnd()))
        if strict and not clear(box, obstacles[z]):
            print("check silk", label, x, y, box)
        if f is None:
            b.Add(field)
        else:
            field.SetVisible(True)
        obstacles[z].append(box)

    def clear(box, obs):
        x, y, u, v = box
        return (
            x > 0.51
            and y > 9.6
            and u < EDGE[2] - 0.31
            and v < 118.9
            and not any(
                x < a2 + 0.205 and u > a - 0.205 and y < c2 + 0.205 and v > c - 0.205
                for a, c, a2, c2 in obs
            )
        )

    if name == "Engine":
        for k, (x, y) in enumerate(IDC, 1):
            f = refs[f"J70{k}"]
            power = k == len(IDC)
            span = 5.1 + (len(list(f.Pads())) / 2 - 1) * 1.27
            write("1 -12V" if power else "1 " + f.GetValue(), x, y - span - 1.28, 1, 0.75)
            write(
                "POWER" if power else f.GetReference(),
                x,
                y + span + 1.24,
                1,
                0.72,
                f=None if power else f.Reference(),
            )
            if power:
                write(
                    f.GetReference(),
                    x + (3.2 if CV else 0),
                    y + span + 2.99,
                    1,
                    0.72,
                    f=f.Reference(),
                )
        for j in range(1, len(PROBES) + 1):
            f = refs[f"TP{j}"]
            x, y = xy(f.GetPosition())
            r = f.GetReference()
            if CV and j >= 7:
                write(r, x + 2.86, y, 1, 0.70, f=f.Reference())
                write(f.GetValue(), x - 2.85, y, 1, 0.67)
            elif not CV and j >= 7:
                write(r, x - 2.85, y, 1, 0.70, f=f.Reference())
                write(f.GetValue(), x - 6.9, y, 1, 0.76)
            else:
                if CV:
                    u, v = [
                        (24.4, 94.7),
                        (23, 73.4),
                        (24, 81.1),
                        (34, 105.5),
                        (22.6, 13.3),
                        (22.6, 68.65),
                    ][j - 1]
                else:
                    u, v = [
                        (22, 111.7),
                        (23.4, 89.5),
                        (46, 112.6),
                        (52, 112.6),
                        (27, 104.4),
                        (27, 94.3),
                    ][j - 1]
                write(r, u, v + 0.85, 1, 0.71, f=f.Reference())
                write(f.GetValue(), u, v - 0.85, 1, 0.75)

    # First-fit sites around the pins and real body. Opposite-side THT lands are obstacles too.
    def place(r, field, z, limits, width=0.68, near=None):
        a, c, d, e = limits
        x = (a + d) / 2
        y = (c + e) / 2
        near = near or (x, y)
        obs = [q for q in obstacles[z] if gap(q, limits) < 14]
        trial = []
        for rot in (0, 90):
            w, h = (len(r) * width * 1.14 + 0.24) / 2, 0.68
            if rot:
                w, h = h, w
            for m in range(32):
                v = 0.28 + m * 0.23
                if trial and v > min(t[0] for t in trial) + 1:
                    break
                for shift in range(-20, 21):
                    dx = shift * 0.35
                    for u, k in [
                        (x + dx, c - h - v),
                        (x + dx, e + h + v),
                        (a - w - v, y + dx),
                        (d + w + v, y + dx),
                    ]:
                        box = (u - w, k - h, u + w, k + h)
                        score = (
                            gap(box, limits)
                            + 0.32 * hypot(u - near[0], k - near[1])
                            + 0.35 * (rot != 0)
                        )
                        if trial and score > trial[0][0]:
                            continue
                        if clear(box, obs):
                            trial = [(score, u, k, rot)]
        if not trial:
            return False
        _, u, k, rot = trial[0]
        write(r, u, k, z, width, rot, field)
        return True

    priority = []
    for r, f in refs.items():
        if f.Reference().IsVisible():
            continue
        if r.startswith(("J", "RV", "U", "Q", "FB", "D")) or f.GetValue() == "47u/25V Elec":
            priority.append(r)
    for r in sorted(priority, key=lambda k: (not k.startswith("J7"), not k.startswith("U"), k)):
        f = refs[r]
        z = int(f.IsFlipped())
        targets = [rect(a) for a in f.Pads()]
        bb = bounds([body[r]] + targets)
        anchor = None
        if r.startswith("J7"):
            anchor = xy(f.FindPadByNumber("1").GetPosition())
            bb = tuple(q + d for q, d in zip((*anchor, *anchor), (-1.5, -1.5, 1.5, 1.5)))
        if not place(r, f.Reference(), z, bb, near=anchor):
            print("unplaced legend", r)
    label = f"{PRODUCT.upper()} {REV} {name.upper()}"
    if name == "Engine":
        write(label, 8.5 if CV else 34, 14.4, 1, 0.78)
    else:
        write(label, 26.6 if CV else 35.4, 109 if CV else 34, 1, 0.78 if CV else 0.65)
