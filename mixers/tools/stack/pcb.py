"""Generate one native board from a new KiCad XML export, placement, and copper paths.
Requires KiCad 10 Python. Never modifies the parent circuit.
"""

import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as p
from audio import feedback, role
from layout import (
    BASE,
    ECONOMIC,
    EDGE,
    MOUNTS,
    NAMES,
    OUT,
    P4,
    POS,
    RAILS,
    RAW,
    ROOT,
    bypass,
    fixed,
    read,
)

sys.path.insert(0, str(ROOT.parent / "NLC" / "scripts"))
import via_rules

lib = Path(
    os.environ.get(
        "KICAD10_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
    )
)
folder = Path(sys.argv[1])
i = int(sys.argv[2])
name = NAMES[i]
layers = int(sys.argv[3])
phase = sys.argv[4]
if "BMIX_OUTPUT" not in os.environ:
    raise SystemExit("Run build.py to generate a separate board pair")
dest = OUT / name
dest.mkdir(parents=True, exist_ok=True)
stem = dest / name
data = folder / name
parts, pins, groups = read(folder / "mix.xml")
datasheets = {
    c.get("ref"): c.findtext("datasheet") or ""
    for c in ET.parse(folder / "mix.xml").findall(".//components/comp")
}
# P4 uses the same base route as R2. The probes are added by production.py.
refs = sorted(r for r in groups[i] if not r.startswith("TP"))
nets = sorted({n for r in refs for n in pins[r].values()})


def vector(x, y):
    return p.VECTOR2I(round(1e6 * x), round(1e6 * y))


def pos(x, y):
    return vector(x + POS[0], y + POS[1])


def xy(q):
    return [round(q.x / 1e6 - POS[0], 6), round(q.y / 1e6 - POS[1], 6)]


def box(a):
    bb = a.GetBoundingBox()
    return xy(bb.GetOrigin()) + xy(bb.GetEnd())


def bounds(boxes):
    a, b, c, d = zip(*boxes)
    return [min(a), min(b), max(c), max(d)]


def yard(f):
    return bounds(
        [box(g) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
        or [box(a) for a in f.Pads()]
    )


def expand(d, x):
    return [d[0] - x, d[1] - x, d[2] + x, d[3] + x]


b = p.BOARD()
b.SetCopperLayerCount(layers)
b.SetFileName(str(stem) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle("B:MIX   /   " + name)
title.SetRevision("A2.9   P4 R2" if P4 else "A2.9   P1")
b.SetTitleBlock(title)
net = {}
for n in nets:
    net[n] = p.NETINFO_ITEM(b, n)
    b.Add(net[n])
fp = {}
cache = {}
for ref in refs:
    val, foot = parts[ref]
    key, fn = foot.split(":")
    if foot not in cache:
        cache[foot] = p.FootprintLoad(
            str((BASE if key == "MixerLocal" else lib) / (key + ".pretty")), fn
        )
    copy = cache[foot].Duplicate(False)
    copy.thisown = False
    f = p.Cast_to_FOOTPRINT(copy)
    b.Add(f)
    fp[ref] = f
    f.SetFPID(p.LIB_ID(key, fn))
    f.SetReference(ref)
    f.SetValue(val)
    if ref in datasheets:
        f.GetField("Datasheet").SetText(datasheets[ref])
    else:
        assert ref in ("J709", "J710", "J711", "J712")
        f.SetAttributes(f.GetAttributes() | p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_POS_FILES)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for a in f.Pads():
        if a.GetNumber():
            a.SetNet(net[pins[ref][a.GetNumber()]])
    assert set(pins[ref]) == {a.GetNumber() for a in f.Pads() if a.GetNumber()}


def orient(f, x, y, a, z, center=False):
    if f.IsFlipped() != bool(z):
        f.Flip(f.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a)
    f.SetPosition(pos(x, y))
    if center:
        q = [xy(t.GetPosition()) for t in f.Pads()]
        f.Move(vector(x - sum(u for u, v in q) / len(q), y - sum(v for u, v in q) / len(q)))


def pads(f):
    return {a.GetNumber(): xy(a.GetPosition()) for a in f.Pads() if a.GetNumber()}


x, y, X, Y = EDGE
pts = [(x, y), (X, y), (X, Y), (x, Y)]
for a, c in zip(pts, pts[1:] + pts[:1]):
    t = p.PCB_SHAPE(b)
    t.SetShape(p.SHAPE_T_SEGMENT)
    t.SetStart(pos(*a))
    t.SetEnd(pos(*c))
    t.SetLayer(p.Edge_Cuts)
    t.SetWidth(50000)
    b.Add(t)
for mx, my in MOUNTS:
    hole = p.PCB_SHAPE(b)
    hole.SetShape(p.SHAPE_T_CIRCLE)
    hole.SetCenter(pos(mx, my))
    hole.SetEnd(pos(mx + 1.1, my))
    hole.SetLayer(p.Edge_Cuts)
    hole.SetWidth(50000)
    b.Add(hole)
locked = fixed()
blocks = []
for r in refs:
    if r in locked:
        f = fp[r]
        orient(f, *locked[r])
        z = int(f.IsFlipped())
        blocks.append((z, r, yard(f)))
        for a in f.Pads():
            if a.GetAttribute() != p.PAD_ATTRIB_SMD:
                blocks.append((1 - z, r + "." + a.GetNumber(), expand(box(a), 0.2)))
        if r in ["J709", "J710", "J711", "J712"]:
            print(r, pads(f)["1"], pads(f)["36"], yard(f))


def silk(t, x, y, z, h=0.82, angle=0):
    a = p.PCB_TEXT(b)
    if P4:
        h = max(h, 1.0)
    a.SetText(t)
    a.SetPosition(pos(x, y))
    a.SetTextSize(vector(h, h))
    a.SetTextThickness(p.FromMM(0.15))
    a.SetLayer([p.F_SilkS, p.B_SilkS][z])
    a.SetMirrored(bool(z))
    a.SetTextAngleDegrees(angle)
    b.Add(a)
    blocks.append((z, t, expand(box(a), 0.26)))


if i:
    for label, x0, y0 in [
        ("CV IN", 44, 22.2),
        ("ROW OUT", 6.1, 21.5),
        ("UP", 6, 68),
        ("DOWN", 6, 110),
        ("1  -12V", 44, 78.5),
        ("POWER", 44, 103.6),
    ]:
        silk(label, x0, y0, 1, 0.85)
    silk("B:MIX   /   A2.9    ENGINE" + (" R2" if P4 else ""), 24.5, 116.8, 1, 1.05)
    silk("1", 8.8, 11, 0)
    silk("2", 37.4, 11, 0)
else:
    if P4:
        silk("B:MIX P4 R2", 22, 42, 0)
    else:
        silk("B:MIX   /   A2.9    FACE", 23, 115.0, 1, 0.87)
    silk("1", 9.2, 12, 1)
    silk("2", 32, 12, 1)
if P4:
    if i:
        for index, vca in enumerate(("U701", "U704", "U706")):
            silk(vca, 20.75, 26 + 32 * index, 0)
    else:
        for j in range(6):
            silk("G", 30.55, 12.45 + j * 16, 0)
            silk("R", 30.55, 14.10 + j * 16, 0)
        for x0 in (11.66, 23.48):
            silk("G", x0 - 1.95, 105.6, 0)
            silk("R", x0 - 1.95, 107.2, 0)
if phase == "geometry":
    with open(data.with_suffix(".pl"), "w") as stream:

        def line(*args):
            print(*args, file=stream)

        line(*EDGE)
        line(len(blocks))
        for z, r, bb in blocks:
            line(z, *bb)
        line(len(refs))
        for r in refs:
            f = fp[r]
            isfixed = r in locked
            line(r, int(isfixed), len(pins[r]))
            for k, n in sorted(pins[r].items()):
                line(k, nets.index(n) if n not in RAILS else -1)
            if isfixed:
                line(int(f.IsFlipped()), *xy(f.GetPosition()), f.GetOrientationDegrees())
                for k, pt in sorted(pads(f).items()):
                    line(*pt)
            else:
                for z in [0, 1]:
                    for a in range(0, 360, 90):
                        orient(f, 0, 0, a, z)
                        line(*yard(f))
                        for k, pt in sorted(pads(f).items()):
                            line(*pt)
        pairs = [(u, k, c) for (u, k), c in bypass().items() if u in refs]
        line(len(pairs))
        for u, k, c in pairs:
            line(u, k, c)
    data.with_suffix(".blocks").write_text(json.dumps(blocks))
    sys.exit(0)
if phase != "fixed":
    for row in data.with_suffix(".pos").read_text().splitlines():
        r, x0, y0, a, z = row.split()
        if r not in locked:
            orient(fp[r], float(x0), float(y0), int(a), int(z))
else:
    for r, f in fp.items():
        if r not in locked:
            b.Remove(f)


def save():
    if i == 0:
        shutil.copy(BASE / "fp-lib-table", dest)
        shutil.copytree(BASE / "MixerLocal.pretty", dest / "MixerLocal.pretty", dirs_exist_ok=True)
    p.SaveBoard(str(stem) + ".kicad_pcb", b)
    via_rules.write_rule(dest, name)
    rules = {
        "min_clearance": 0.15,
        "min_track_width": 0.15,
        "min_via_diameter": 0.5,
        "min_through_hole_diameter": 0.25,
        "min_via_annular_width": 0.125,
        "min_hole_clearance": 0.2,
        "min_hole_to_hole": 0.25,
        "min_copper_edge_clearance": 0.3,
    }
    if P4:
        rules["min_silk_clearance"] = 0.15
    proj = {
        "meta": {"filename": name + ".kicad_pro", "version": 1},
        "board": {"design_settings": {"rules": rules}},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.15,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                },
                {
                    "name": "Power",
                    "clearance": 0.15,
                    "track_width": 0.5,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ],
            "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in RAILS + RAW],
        },
    }
    stem.with_suffix(".kicad_pro").write_text(json.dumps(proj, indent=2) + "\n")


if phase == "fixed":
    save()
    sys.exit()
# Give the bypass at U707 and the negative-rail bypass at the summing amp
# their own short returns before allocating tracks. These positions are on
# the router's 100 um grid. Reserve the full via annulus on every layer.
if i:
    # On the two-sided Engine, leave room for R737 behind C733.
    cap = "C733"
    vx, vy = (233, 1108) if ECONOMIC else (234, 1114)
else:
    cap, vx, vy = "C731", 284, 888
ground_id = nets.index("GND") + 1
returns = [(cap, vx, vy)]
if i and P4:
    # Reserve local returns in the narrow gap between the OPA1679 and TLV9064.
    for j in range(3):
        returns.extend(
            [
                (f"C{2 * j + 1}19", 248, 171 + 320 * j),
                (f"C{2 * j + 2}20", 248, 348 + 320 * j),
                (f"C{2 * j + 2}21", 249, 384 + 320 * j),
            ]
        )
    # Reserve both long edges of the DPAK tab for heat spreading to In1.
    for vx in (418, 435, 453, 470):
        for vy in (625, 695):
            returns.append(("U712", vx, vy))
assert all(pins[c]["2"] == "GND" for c, _, _ in returns)
# Router exchange uses a 100 um grid. Physical obstacles retain sub-grid extents.
if phase == "exchange":
    with open(data.with_suffix(".in"), "w") as stream:
        print(500, file=stream)
        if P4:
            for idx, n in enumerate(nets, 1):
                if role(n):
                    print("audio", idx, role(n), file=stream)
            if i:
                for ic, cap, resistor in feedback():
                    print("feedback", ic, cap, file=stream)
                    print("feedback", resistor, cap, file=stream)
        for j, (mx, my) in enumerate(MOUNTS):
            print("pad", f"mount{j}", -1, -1, 10 * mx, 10 * my, 13, 13, 1, 0, 0, 1, file=stream)
        for r, f in fp.items():
            for j, a in enumerate(f.Pads()):
                if a.GetAttribute() == p.PAD_ATTRIB_SMD and not (
                    a.IsOnLayer(p.F_Cu) or a.IsOnLayer(p.B_Cu)
                ):
                    continue
                k = a.GetNumber()
                n = pins[r].get(k)
                u, v, h, jj = box(a)
                z = int(f.IsFlipped()) if a.GetAttribute() == p.PAD_ATTRIB_SMD else -1
                circle = a.GetShape() in [p.PAD_SHAPE_CIRCLE, p.PAD_SHAPE_OVAL]
                idx = nets.index(n) + 1 if n else -1
                print(
                    "pad",
                    r + "." + (k or "_" + str(j)),
                    idx,
                    z,
                    5 * (u + h),
                    5 * (v + jj),
                    5 * (h - u),
                    5 * (jj - v),
                    int(circle),
                    2 if n in RAILS[1:] + RAW else 0,
                    int(layers == 4 and n == "GND"),
                    (
                        5
                        if n in ("Net-(U708A-−)", "Net-(U708C-−)")
                        else 2
                        if n and n.startswith("Net-(U") and ("−" in n or "-IN" in n)
                        else 1
                    ),
                    file=stream,
                )
        for (u, k), c in bypass().items():
            if u in refs:
                assert pins[c]["1"] == pins[u][k]
                print("pair", u + "." + k, c + ".1", file=stream)
        for ordinal, (cap, vx, vy) in enumerate(returns):
            print(
                "pad",
                cap + ".return" + (str(ordinal) if cap == "U712" else ""),
                ground_id,
                -1,
                vx,
                vy,
                2.5,
                2.5,
                1,
                0,
                int(layers == 4),
                1,
                file=stream,
            )
    data.with_suffix(".nets").write_text("\n".join(nets) + "\n")
    sys.exit(0)
assert phase == "route"
routes = data.with_suffix(".routes").read_text().splitlines()
routes.extend(f"{ground_id} -1 {vx} {vy} 0 0 0" for _, vx, vy in returns)


def unique_copper(rows):
    """Split collinear overlaps at endpoints. Keep the widest track on each shared span."""
    # Router coordinates are integer tenths of a millimetre. Canonicalizing
    # both directions also catches branches routed back to an existing via.
    from collections import defaultdict

    lines = defaultdict(list)
    for n, z, x, y, u, v, w in rows:
        if z < 0:
            yield n, z, x, y, u, v, w
            continue
        a, b = sorted(((x, y), (u, v)))
        dx = int(b[0] != a[0])
        dy = (b[1] > a[1]) - (b[1] < a[1])
        assert (u - x) * dy == (v - y) * dx
        lines[n, z, dx, dy, x * dy - y * dx].append((a, b, w))
    for (n, z, *_), spans in lines.items():
        points = sorted({q for a, b, _ in spans for q in (a, b)})
        for start, end in zip(points, points[1:]):
            widths = [w for a, b, w in spans if a <= start and end <= b]
            if widths:
                yield n, z, *start, *end, max(widths)


def face_back_routes(rows):
    # The 0.1 mm router grid cannot thread the enlarged J302 sleeve and
    # Channel 3 LVL without crossing layers. Keep the two reviewed B.Cu
    # paths here, with a 70 µm shift at the R417 dogleg. PEAK4 keeps its
    # original via and front run. Coordinates are in panel millimetres.
    r417 = nets.index("Net-(R417-Pad1)") + 1
    peak4 = nets.index("PEAK4") + 1
    for row in rows:
        if row[0] != r417 and not (row[0] == peak4 and row[1] == 1):
            yield row
    for n, points in [
        (
            r417,
            [
                (20.5, 38.2),
                (20.9, 38.2),
                (22.3, 39.6),
                (22.3, 41.9),
                (21.6, 42.6),
                (19.5, 42.6),
                (19.3, 42.8),
                (19.3, 43.67),
                (19.0, 43.97),
                (19.0, 44.1),
                (18.5, 44.6),
                (15.4, 44.6),
                (15.2, 44.8),
            ],
        ),
        (
            peak4,
            [
                (15.3, 42.7),
                (15.3, 43.0),
                (12.2, 46.1),
                (11.5, 46.1),
                (9.0, 48.6),
                (9.0, 51.8),
                (10.5, 53.3),
            ],
        ),
    ]:
        for a, c in zip(points, points[1:]):
            start, end = sorted((a, c))
            yield n, 1, *(x * 10 for x in (*start, *end)), 0


records = (tuple(map(int, row.split())) for row in routes)
if P4:
    records = unique_copper(records)
    if name == "Face":
        records = face_back_routes(records)
for n, z, x1, y1, x2, y2, w in records:
    if z < 0:
        t = p.PCB_VIA(b)
        t.SetPosition(pos(x1 / 10, y1 / 10))
        t.SetWidth(500000)
        t.SetDrill(250000)
        t.SetLayerPair(p.F_Cu, p.B_Cu)
    else:
        t = p.PCB_TRACK(b)
        t.SetLayer([p.F_Cu, p.B_Cu, p.In2_Cu][z])
        t.SetStart(pos(x1 / 10, y1 / 10))
        t.SetEnd(pos(x2 / 10, y2 / 10))
        t.SetWidth([150000, 220000, 500000][w])
    t.SetNet(net[nets[n - 1]])
    b.Add(t)
for layer in [p.F_Cu, p.B_Cu] + ([p.In1_Cu, p.In2_Cu] if layers == 4 else []):
    zone = p.ZONE(b)
    zone.SetLayer(layer)
    zone.SetNet(net["GND"])
    zone.SetLocalClearance(160000)
    zone.SetMinThickness(150000)
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    poly = zone.Outline()
    poly.NewOutline()
    for x0, y0 in pts:
        q = pos(x0, y0)
        poly.Append(q.x, q.y)
    b.Add(zone)
p.ZONE_FILLER(b).Fill(b.Zones())
save()
