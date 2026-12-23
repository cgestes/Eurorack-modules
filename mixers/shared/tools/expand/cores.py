"""Build expander cores from the production netlist and the saved layout in panel mm."""

import sys, re, csv, os
import xml.etree.ElementTree as ET
from pathlib import Path
from project import (
    OUT,
    HERE,
    NAMES,
    CV,
    MODULE,
    REV,
    TITLE_REV,
    PRODUCT,
    STACKPOS,
    STACK,
    IDC,
    EDGE,
    RAILS,
    RAW,
    BYPASS,
    side,
)
from collections import defaultdict
import pcbnew as p
import boards5

from projects import CIRCUITS, FOOTPRINTS

boards5.OUT = OUT
folder = Path(sys.argv[2])
name = sys.argv[3]
phase = sys.argv[4]
i = NAMES.index(name)
data = folder / (MODULE + "-" + name)
lib = Path(
    os.environ.get(
        "KICAD10_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
    )
)
stem = OUT / name / name
xml = ET.parse(folder / (MODULE + "-" + REV + ".xml"))
parts = {
    c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
    for c in xml.findall(".//components/comp")
}
pins = defaultdict(dict)
for n in xml.findall(".//nets/net"):
    for node in n:
        pins[node.get("ref")][node.get("pin")] = n.get("name")
refs = sorted(r for r in parts if side(r) == name)
nets = sorted({n for r in refs for n in pins[r].values()})
datasheets = {
    c.get("ref"): c.findtext("datasheet") or "" for c in xml.findall(".//components/comp")
}
POS = (100.0, 40.0)
layers = 4


def fixed():
    site = {}
    for row in csv.DictReader((CIRCUITS / "Panel-map.csv").read_text().splitlines()):
        if row["module"] != MODULE:
            continue
        x, y = float(row["x_mm"]), float(row["y_mm"])
        names = row["symbol_refs"].split()
        if len(names) == 2:
            for r, dx in zip(names, (-0.54, 0.54)):
                site[r] = (x + dx, y, -90, 0)
        else:
            r = names[0]
            site[r] = (x, y, 180 if CV and r.startswith("RV") else 0, 0)
    for r, (board, kind, k) in STACK.items():
        x, y, a = STACKPOS[k]
        site[r] = (x, y, a + (180 if board == "Face" else 0), int(board == "Face"))
    for j, (x, y) in enumerate(IDC):
        site[f"J{701+j}"] = (x, y, 180, 1, True)
    if CV:
        for j in range(6):
            y = 18 + 16 * j
            site[f"U{j+1}01"] = (7.15, y, 0, 0)
            for d, sign in [(2, 1), (3, -1)]:
                site[f"D{j+1}0{d}"] = (13.25, y + sign * 2.35, 180, 0)
            site[f"C{j+1}05"] = (2.1, y, 180, 0)
            site[f"D{j+1}01"] = (28.6, y + 1, 180, 1)
            site[f"R{j+1}01"] = (30.8, y - 3.4, 0, 1)
            site[f"R{j+1}02"] = (30.8, y + 5, 0, 1)
        site.update(
            U701=(25.1, 82, 90, 0),
            C703=(24.4, 104, 180, 0),
            Q701=(28.6, 93.1, 0, 0),
            FB701=(27.7, 96.7, 0, 0),
            C707=(22.6, 89.6, -90, 0),
            C708=(27.6, 89.6, -90, 0),
        )
        site.update(
            C704=(31.75, 101, -90, 0),
            C705=(29.1, 98.3, 180, 0),
            C706=(20.85, 90.1, -90, 0),
            C709=(29.4, 89.55, -90, 0),
            R706=(30.35, 86.35, 90, 0),
            R707=(30.35, 82.4, 90, 0),
        )
        probes = [(25.2, 98.4), (23, 77), (24, 85), (33, 102), (22.6, 17), (22.6, 65)]
        probes.extend((23.2, 24 + 3.15 * j) for j in range(12))
    else:
        for j in range(3):
            x = 8.55 + 22.8 * j
            site[f"U{j+4}01"] = (x, 58, 90, 1)
            site[f"C{j+4}06"] = (x, 63.15, -90, 1)
            site[f"C{j+4}07"] = (x + 0.19, 52.85, 90, 1)
            for key, dx, yy, a in [
                ("C01", 1.52, 62.55, 0),
                ("R07", 1.52, 63.72, 0),
                ("C02", -3.98, 61.25, 180),
                ("R08", -3.98, 60.08, 180),
                ("C03", -1.28, 53.42, 180),
                ("R21", -1.28, 52.25, 180),
                ("C04", 1.69, 53.42, 0),
                ("R22", 1.69, 52.25, 0),
            ]:
                site[key[0] + str(j + 4) + key[1:]] = (x + dx, yy, a, 1)
            y = 24 + 19 * j
            site[f"U{j+1}01"] = (27, y, 0, 0)
            site[f"C{j+1}01"] = (21.8, y, 180, 0)
            site[f"C{j+1}02"] = (32.2, y, 0, 0)
        site.update(
            U701=(31, 81, 0, 0),
            U702=(42, 72, 0, 0),
            U703=(46, 88, 0, 0),
            U704=(50.8, 72, 180, 0),
            U705=(51, 108, 0, 0),
            C705=(22.4, 109, 180, 0),
            C708=(24.65, 95, 90, 0),
            Q701=(31, 108, 0, 0),
            Q702=(31, 98, 0, 0),
            FB701=(30.5, 111.4, 0, 0),
            FB702=(30.5, 94.6, 0, 0),
            C712=(43.35, 105.7, 180, 0),
            C713=(43.35, 110.3, 180, 0),
            C715=(25.8, 81, 180, 0),
            C716=(45.15, 69, 90, 0),
            C717=(49, 81.7, 90, 0),
            C718=(47.7, 75, -90, 0),
        )
        site.update(
            C706=(24.6, 115.95, 180, 0),
            C707=(26.75, 113.5, 180, 0),
            C709=(24.7, 87.1, 180, 0),
            C710=(27, 89.25, 180, 0),
            C711=(42.9, 103.3, 180, 0),
            C714=(42.9, 112.3, 180, 0),
            R719=(43, 114.4, 180, 0),
        )
        probes = [(22, 108), (22, 93), (46, 116.1), (52, 116.1), (27, 108), (27, 98)]
        probes.extend((50, 67.8 + j * 3.35) for j in range(6))
    for j, (x, y) in enumerate(probes):
        site[f"TP{j+1}"] = (x, y, 180, 1)
    return {r: q for r, q in site.items() if r in refs}


def vector(x, y):
    return p.VECTOR2I(round(1e6 * x), round(1e6 * y))


def pos(x, y):
    return vector(x + POS[0], y + POS[1])


def xy(q):
    return [round(q.x / 1e6 - POS[0], 6), round(q.y / 1e6 - POS[1], 6)]


def box(a):
    bb = a.GetBoundingBox()
    return xy(bb.GetOrigin()) + xy(bb.GetEnd())


b = p.BOARD()
b.SetCopperLayerCount(layers)
b.SetFileName(str(stem) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle(PRODUCT + "   /   " + name)
title.SetRevision(TITLE_REV)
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
            str(FOOTPRINTS if key == "MixerLocal" else lib / (key + ".pretty")), fn
        )
    copy = cache[foot].Duplicate(False)
    copy.thisown = False
    f = p.Cast_to_FOOTPRINT(copy)
    b.Add(f)
    fp[ref] = f
    f.SetFPID(p.LIB_ID(key, fn))
    f.SetReference(ref)
    f.SetValue(val)
    f.GetField("Datasheet").SetText(datasheets[ref])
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
locked = fixed()
for r, q in locked.items():
    orient(fp[r], *q)
layout = HERE / (data.name + ".pos")
if layout.exists():
    for line in layout.read_text().splitlines():
        r, x0, y0, a, z = line.split()
        assert r not in locked
        locked[r] = (float(x0), float(y0), int(a), int(z))
        orient(fp[r], *locked[r])
assert set(locked) == set(refs)
boards5.REQUIRE_COURTYARDS = True
file = boards5.configure(name)


def save():
    project = file.with_suffix(".kicad_pro")
    settings = project.read_bytes()
    p.SaveBoard(str(file), b)
    project.write_bytes(settings)


def role(n):
    if re.match(r"Net-\(U[1-6]01[A-D]-[−+]", n):
        return "sense"
    if n.startswith(("PK_", "RED_", "OK_", "GREEN_", "Net-(D", "Net-(R7", "Net-(U70", "/Overload")):
        return "meter"
    if n.startswith(("TAP", "IN", "UP", "S", "BAL", "VC", "K")):
        return "input"
    if n.startswith(("THRU", "/Bank", "DN", "CV", "/Control")):
        return "out"
    return ""


if phase == "exchange":
    with open(data.with_suffix(".in"), "w") as stream:
        print(int(EDGE[2] * 10), file=stream)
        for idx, n in enumerate(nets, 1):
            if role(n):
                print("audio", idx, role(n), file=stream)
        # Run the two feedback sides of each section on the component layer.
        if (CV and i) or (not CV and not i):
            for m in (range(1, 7) if CV else range(4, 7)):
                for j, out in enumerate((1, 7, 8, 14)):
                    cap = f"C{m}0{j+1}"
                    res = f"R{m}{([3,6,10,16] if CV else [7,8,21,22])[j]:02}"
                    for part in (f"U{m}01.{out}", res + ".2"):
                        print("feedback", part, cap + ".2", file=stream)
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
                    (1 if not CV and not i else 2) if n in RAILS[1:] + RAW else 0,
                    int(layers == 4 and n == "GND"),
                    (2 if n and n.startswith("Net-(U") and ("−" in n or "-IN" in n) else 1),
                    file=stream,
                )
        for (u, k), c in BYPASS.items():
            if u in refs:
                assert pins[c]["1"] == pins[u][k]
                print("pair", u + "." + k, c + ".1", file=stream)
    data.with_suffix(".nets").write_text("\n".join(nets) + "\n")
    sys.exit(0)
assert phase == "route"
# These files include the post-route edits around the summing inputs.
routes_dir = HERE / "routes"
assert nets == (routes_dir / (data.name + ".nets")).read_text().splitlines()
routes = (routes_dir / (data.name + ".routes")).read_text().splitlines()


def unique_copper(rows):
    """Split collinear overlaps at endpoints. Keep the widest track on each shared span."""
    # Router coordinates are integer tenths of a millimetre. Canonicalizing
    # both directions also catches branches routed back to an existing via.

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


records = (tuple(map(int, row.split())) for row in routes)
records = unique_copper(records)
for n, z, x1, y1, x2, y2, w in records:
    if z < 0:
        t = p.PCB_VIA(b)
        t.SetPosition(pos(x1 / 10, y1 / 10))
        t.SetWidth(500000)
        t.SetDrill(250000)
        t.SetLayerPair(p.F_Cu, p.B_Cu)
    else:
        t = p.PCB_TRACK(b)
        t.SetLayer([p.F_Cu, p.B_Cu, p.In2_Cu if i else p.In1_Cu][z])
        # Centre the three short summing links in the 0.48 mm gap
        # between R*17 and R*18, just off the 0.1 mm router grid.
        if not CV and not i and y1 == y2 == 562 and x1 in (27, 255, 483) and x2 - x1 == 22:
            assert nets[n - 1] in [f"Net-(U{m}01C-−)" for m in "456"]
            y1 = y2 = 562.6
        t.SetStart(pos(x1 / 10, y1 / 10))
        t.SetEnd(pos(x2 / 10, y2 / 10))
        t.SetWidth([150000, 220000, 500000][w])
    t.SetNet(net[nets[n - 1]])
    b.Add(t)
for layer in (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu):
    boards5.zone(b, "GND", layer, EDGE)
import finish

finish.widen(b)
finish.stitch(b, name)
finish.legend(b, name)
p.ZONE_FILLER(b).Fill(b.Zones())
save()
