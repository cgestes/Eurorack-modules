"""Generate the Rastouille S7.5 boards from the KiCad netlists and routed centre lines."""

import os, sys, re, math, json
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
here = Path(__file__).resolve()
if len(here.parents) > 4:  # rebuild.sh runs a copy and sets PYTHONPATH.
    sys.path.insert(0, str(here.parents[4] / "tools"))
from boardkit import via_rules

K = sys.argv[1]
core = K == "Core"
ext = K == "X"
T = Path(os.environ["T"])
name = "Rastouille-" + K
D = Path(name)
project = D / name
b = p.BOARD()
b.SetCopperLayerCount(4)
b.SetFileName(str(project.absolute()) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle("Rastouille  /  " + K + "  •  D1 Compact")
eco = "--eco" in sys.argv and not ext
title.SetRevision("S7.8" if eco else "S7.5.1" if K=="Panel" else "S7.5")
b.SetTitleBlock(title)
W, H = (19.42 if ext else 80.38), 110
v = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
pos = lambda x, y: v(60 + x, 40 + y)
xy = lambda pt: (p.ToMM(pt.x) - 60, p.ToMM(pt.y) - 40)
root = ET.parse(T / (K + ".xml"))
uid = re.search(r'\(uuid "?([a-f0-9-]+)', project.with_suffix(".kicad_sch").read_text())[1]
net = {}
pins = {}
for n in root.findall("nets/net"):
    s = n.get("name")
    net[s] = p.NETINFO_ITEM(b, s)
    b.Add(net[s])
    for node in n.findall("node"):
        pins[node.get("ref"), node.get("pin")] = s
F = {}


def side(r):
    if ext:
        return "B" if r == "J201" or r.startswith("R2") else "F"
    return (
        "F"
        if (
            r in ["J1", "J2", "J5", "C9", "C10"]
            if core
            else r.startswith(("SW", "RV")) or r.startswith("J1") and int(r[1:]) >= 111
        )
        else "B"
    )


for c in root.findall("components/comp"):
    r = c.get("ref")
    lib, model = c.findtext("footprint").split(":")
    folder = D if lib == "Rastouille" else Path(os.environ["FP"])
    f = p.FootprintLoad(str(folder / (lib + ".pretty")), model)
    b.Add(f)
    F[r] = f
    f.SetFPID(p.LIB_ID(lib, model))
    f.SetReference(r)
    f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM & ~p.FP_EXCLUDE_FROM_POS_FILES)
    for field in f.GetFields():
        if field.GetName() == "Datasheet":
            field.SetText(c.findtext("datasheet") or "")
    f.SetValue(c.findtext("value"))
    f.SetPath(
        p.KIID_PATH("/" + uid + c.find("sheetpath").get("tstamps") + c.findtext("tstamps").split()[0])
    )
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for pad in f.Pads():
        s = pins.get((r, pad.GetNumber()))
        if s:
            pad.SetNet(net[s])
    if side(r) == "B":
        f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(0)
    f.SetPosition(pos(0, 0))


def rect(g):
    a = g.GetBoundingBox()
    return (
        p.ToMM(a.GetX()) - 60,
        p.ToMM(a.GetY()) - 40,
        p.ToMM(a.GetRight()) - 60,
        p.ToMM(a.GetBottom()) - 40,
    )


def bbox(f):
    boxes = [rect(g) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
    if not boxes:
        boxes = [rect(a) for a in f.Pads()]
    return tuple(op(b[i] for b in boxes) for i, op in enumerate((min, min, max, max)))


def center(box):
    x, y, u, w = box
    return ((x + u) / 2, (y + w) / 2)


def pp(r):
    return [(a.GetNumber(), a.GetNetname(), *xy(a.GetPosition())) for a in F[r].Pads() if a.GetNumber()]


placed = {}
occupied = []
pads = {}


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inflate(box, z):
    return (box[0] - z, box[1] - z, box[2] + z, box[3] + z)


def shift(box, x, y):
    return (box[0] + x, box[1] + y, box[2] + x, box[3] + y)


def locate(r, x, y, a=0, anchor=False):
    f = F[r]
    f.SetOrientationDegrees(a)
    f.SetPosition(pos(0, 0))
    u, w = (0, 0) if anchor else center(bbox(f))
    x, y = round(x - u, 5), round(y - w, 5)
    f.SetPosition(pos(x, y))
    box = bbox(f)
    if side(r) == "B":
        for bb, who in occupied:
            assert not overlap(box, inflate(bb, -0.075)), (r, who)
        occupied.append(
            (
                inflate(
                    box,
                    {
                        "U10": 1.32,
                        "U9": 0.98,
                        "U7": 0.72,
                        "U11": 0.6,
                        "U14": 0.63,
                        "U104": 0.57,
                        "U103": 0.57,
                        "U105": 0.57,
                    }.get(r, 0.08),
                ),
                r,
            )
        )
    else:
        for pad in f.Pads():
            if pad.IsOnLayer(p.B_Cu):
                occupied.append((inflate(rect(pad), 0.38), r))
    pads[r] = dict((n, (x, y)) for n, s, x, y in pp(r))
    placed[r] = (side(r), x, y, a, *box)


def pin(r, n):
    return pads[r][str(n)]


def near(r, t, contact=None, angles=(0, 90, 180, -90), dist=0):
    # Minimise the distance from the actual supply/signal pad, including courtyard constraints.
    tx, ty = t
    f = F[r]
    candidates = []
    for a in angles:
        f.SetOrientationDegrees(a)
        f.SetPosition(pos(0, 0))
        box = bbox(f)
        cx, cy = center(box)
        px, py = next(((x, y) for n, s, x, y in pp(r) if n == str(contact)), (cx, cy))
        candidates.append((a, shift(box, -cx, -cy), cx - px, cy - py))
    best = 1e6
    nearby = [bb for bb, who in occupied if overlap(inflate(bb, 16), (tx, ty, tx, ty))]
    for i in range(0, 250):
        for u, w in (
            [(0, 0)]
            if not i
            else [(s * i, j) for s in (-1, 1) for j in range(-i, i + 1)]
            + [(j, s * i) for s in (-1, 1) for j in range(-i + 1, i)]
        ):
            score = (u * u + w * w) / 16
            if score > best + 0.2 or score < dist**2:
                continue
            for a, bo, dx, dy in candidates:
                x, y = round((tx + dx + u / 4) * 10) / 10, round((ty + dy + w / 4) * 10) / 10
                sc = (x - tx - dx) ** 2 + (y - ty - dy) ** 2 + 0.02 * ((x - tx) ** 2 + (y - ty) ** 2)
                if sc >= best:
                    continue
                box = shift(bo, x, y)
                if min(box[0], box[1], W - box[2], H - box[3]) < 0.32:
                    continue
                if any(overlap(box, bb) for bb in (nearby if i < 36 else (b for b, _ in occupied))):
                    continue
                if sc < best:
                    best, bopt = sc, (x, y, a)
        if i / 4 > math.sqrt(best) + 0.1:
            break
    assert best < 1e6, r
    locate(r, *bopt)


def cap(c, u, n, k=1):
    near("C" + str(c), pin("U" + str(u), n), k)


def attach(r, u, n, k=1):
    near(r, pin(u, n), k)


if "reuse" in sys.argv:
    for r, (l, x, y, a, *box) in json.loads((T / (K + ".place")).read_text()).items():
        locate(r, x, y, a, True)
elif ext:
    for i, y in enumerate((10,29,48,67)):
        locate("RV" + str(201+i), W/2, y, 0, True)
    for i, y in enumerate((85,102)):
        locate("J" + str(202+i), W/2, y, 0, True)
    locate("J201", W/2, 38.5, 180)
    for i in range(2):
        attach("R" + str(201+i), "J" + str(202+i), "T")
        attach("R" + str(203+i), "J" + str(202+i), "TN")
        attach("R" + str(205+i), "R" + str(203+i), 2)
else:
    # Separate 2 x 4 stack, aligned to J1. The J6 harness exits the rear.
    locate("J5" if core else "J104", 58.6625-1.27, 62.50, 0 if core else 180, True)
    if not core:
        # Centre the PCB 0.30 mm inboard, 9.25 mm down from the D1 panel origin.
        w = 80.98
        for i in range(12):
            locate("RV" + str(101 + i), w * ((i % 4) + 0.5) / 4 - 0.3, 30.25 + 17.5 * (i // 4), 0, True)
        sw = (w - 38.5) / 2
        for i in range(4):
            locate(
                "SW" + str(101 + i),
                sw * (i % 2 + 0.5) / 2 - 0.3,
                11.50 + (-5.4 if i < 2 else 5.4),
                0,
                True,
            )
        locate("SW105", w - sw / 2 - 2.8, 19, 90, True)
        for j, row in enumerate(
            [
                [121, 122, 123, 124, 141, 143],
                [111, 112, 113, 114, 142, 144],
                [131, 132, 133, 134, 115, 116],
            ]
        ):
            for i, k in enumerate(row):
                locate(
                    "J" + str(k),
                    [8.44, 21.31, 34.17, 47.04, 59.91, 72.78][i] - 0.3,
                    79.35 + j * 11.5,
                    -60,
                    True,
                )
    for i, (x, y) in enumerate([(58.6625, 43), (38.4175, 48)]):
        locate(
            "J" + str((1 if core else 101) + i),
            x - 1.27,
            y - (15.24 if i == 0 else 21.59),
            0 if core else 180,
            True,
        )
    if core:
        locate("A1", 77.44, 21.3, 90, True)
        locate("J3", 12.4, 6.1, -90)
        locate("U1", 17.9, 28, 180)
        locate("U3", 5.8, 34.9, 180)
        locate("U4", 7, 60, 90)
        locate("U5", 7, 72, 90)
        locate("U7", 28.7, 32.2, 0)
        locate("U8", 31, 26.3, -90)
        locate("U9", 25, 51, 180)
        locate("U10", 25, 70, 0)
        locate("U11", 26, 94, 0)
        locate("U12", 47.5, 32, 0)
        locate("U13", 47.5, 47, 0)
        locate("U14", 71, 37, 0)
        locate("U15", 48, 62, 180)
        locate("J4", 77, 37, 180)
        locate("J6", 60, 81, 180)
        locate("U16", 47, 74, 180)
        for i,x in enumerate((48,64)):
            locate(f"U{17+i}",x,92,0)
        for i,x in enumerate((45,55,65,75)):
            locate(f"U{19+i}",x,105,90)
        locate("U23",74.2,78,180)
        locate("U24",74.2,88,180)

    else:
        locate("J103", 18.1725, 39, 180)
    if core:
        locate("C2", 17.2, 19.5, 180)
        locate("C4", 6.5, 19.5, 180)
        locate("D1", 18.5, 14, 180)
        locate("D2", 6.5, 14, 180)
        # Two hand-fit MLCCs directly at the through-pins on the opposite face.
        locate("C9", 8.55, 28.54)
        locate("C10", 8.6, 38.7)
        near("U6", (12, 78))
        near("U2", (49, 23.5))
        # Mirror the four feedback networks around the op-amp, preserving pin order.
        for i, (dx, dy) in enumerate([(-1, 1), (-1, -1), (1, -1), (1, 1)]):

            def op(r, x, y, a):
                locate(r, 26 + dx * x, 94 + dy * y, a)

            op("C" + str(47 + 2 * i), 5.9, 3.10, -90 * dy)
            op("R" + str(45 + 3 * i), 7.85, 3.10, -90 * dy)
            op("R" + str(72 + i), 10.35, 4.35, -90 * dy)
            if eco:
                op("R" + str(336 + i), 12.35, 4.35, 90 * dy)
                op("R" + str(340 + i), 14.35, 4.35, 90 * dy)
            else:
                op("C" + str(60 + i), 12.35, 4.35, 90 * dy)
            op("R" + str(46 + 3 * i), 7.15, 9.15, -90 * dy)
            op("C" + str(46 + 2 * i), 2.50, 4.90, 180 if dx < 0 else 0)
            op("R" + str(44 + 3 * i), 2.35, 7.15, 0 if dx < 0 else 180)
            if dy > 0:
                op("C" + str(54 + 2 * (dx > 0)), 6.4, 0, 180 if dx < 0 else 0)
                op("C" + str(55 + 2 * (dx > 0)), 10.55, 0, 90)
        for c, x in [(41, 22.2), (37, 24.45), (39, 26.7), (45, 28.95)]:
            if not eco:
                locate("C" + str(c), x, 76.45, -90)
        if eco:
            locate("D12", 18.25, 74, 90)
            locate("D13", 32.85, 74, -90)
            for c, n in [(41, 7), (43, 16), (45, 1)]:
                cap(c, 10, n)
        locate("C11", 8.4, 51, 180)
        locate("D3", 24.65, 17.1, 90)
        for c, u, n in [
            (28, 9, 9),
            (30, 9, 30),
            (32, 9, 34),
            (36, 9, 7),
            (34, 9, 5),
            (43, 10, 13),
            (17, 6, 3),
            (18, 7, 14),
            (19, 8, 5),
            (20, 12, 16),
            (21, 14, 8),
            (59, 14, 1),
            (58, 13, 14),
            (64, 15, 4),
            (65, 15, 11),
            (70, 16, 4), (71, 16, 11),
            (72, 17, 3), (73, 18, 3), (74, 19, 14), (75, 20, 14),
            (76, 21, 14), (77, 22, 14), (78, 23, 16), (79, 24, 16),
            (5, 1, 1),
            (6, 1, 3),
            (13, 4, 1),
            (14, 4, 3),
            (15, 5, 1),
            (16, 5, 3),
        ]:
            if not eco or u != 10:
                cap(c, u, n)
        if not eco:
            locate("D12", 18.25, 74, 90)
            locate("D13", 32.85, 74, -90)
        for c, k in [(29, 28), (31, 30), (33, 32), (35, 36), (38, 37), (40, 39), (42, 41), (44, 43)]:
            if not eco or c not in (38, 40):
                attach("C" + str(c), "C" + str(k), 1)
        locate("L1", 13.7, 40.5, -90)
        for i in (12,):
            attach("C" + str(i), "L1", 2)
        for i, n in enumerate([16, 18, 21, 23, 25, 27]):
            cap(22 + i, 9, n)
            attach("R" + str(37 + i), "C" + str(22 + i), 1, 2)
        for r, u, n, k in [
            ("C8", "A1", 36, 1),
            ("C7", "A1", 39, 1),
            ("C1", "D1", 1, 1),
            ("C3", "D2", 2, 1),
            ("R1", "U2", 1, 2),
            ("R8", "U7", 3, 1),
            ("R9", "U7", 6, 1),
            ("R16", "U8", 4, 1),
            ("R18", "U9", 36, 1),
            ("R19", "U10", 15 if eco else 9, 1),
            ("R27", "A1", 14, 1),
            ("R28", "A1", 15, 1),
            ("R29", "A1", 12, 1),
        ]:
            attach(r, u, n, k)
        for i in range(4):
            attach("D" + str(i + 4), "U13", [3, 6, 8, 11][i], 3)
            attach("R" + str(i + 56), "D" + str(i + 4), 3)
            near("Q" + str(1 + i), (65 + 9 * (i % 2), 52 + 14 * (i // 2)))
            attach("D" + str(8 + i), "Q" + str(i + 1), 1)
            for j in range(3):
                attach(
                    "R" + str(60 + 3 * i + j), "Q" + str(i + 1), 3 if j == 2 else 1, 1 if j == 1 else 2
                )
        for i in range(2):
            cap(68+i, 9, 12+2*i)
            attach("R" + str(79+i), "C" + str(68+i), 1, 2)
            cap(66+i, 16, 3+2*i)
            attach("R" + str(77+i), "C" + str(66+i), 1)
        attach("R76","J6",8)
        attach("R335","A1",26)
        for i in range(8):
            part="U"+str(17+i//4)
            pad=5+2*(i%4)
            for j in [3,0,1,2]:
                attach(f"R{301+4*i+j}",part,pad,1 if j==2 else 2)
        near("C80",(55.5,98.5))
        attach("R333","C80",1,2)
        attach("R334","C80",1)
        if eco: attach("R344","C80",1)
        near("Q5", (20, 34))
        for i in range(3):
            near("JP" + str(1 + i), (69 + i * 3, 45))
    else:
        for i, (x, y, a) in enumerate(
            [(30, 42, 0), (48, 42, 0), (25, 82, 0), (28, 69, 0), (63, 80, 0), (26, 54, 90), (48, 61, 90)]
        ):
            near("U" + str(101 + i), (x, y), angles=[a, 0, 90])
        near("U108",(34,38))
        for c, u, n in [
            (135,108,14),
            (113, 101, 16),
            (114, 102, 16),
            (123, 106, 16),
            (124, 107, 16),
            (126, 103, 3 if eco else 4),
            (127, 104, 3 if eco else 4),
            (128, 105, 3 if eco else 4),
        ]:
            if not eco or u != 10:
                cap(c, u, n)
        for i in [115, 116]:
            attach("C" + str(i), "J103", 1)
        for i in range(12):
            attach("C" + str(101 + i), "RV" + str(101 + i), 2)
        for i in range(10):
            u = 103 if i < 4 else 104 if i < 8 else 105
            d = "D" + str(101 + i)
            attach(d, "U" + str(u), ([4, 6, 8, 10] if eco else [2, 6, 9, 13])[i % 4], 3)
            for j in range(3):
                attach("R" + str(124 + 3 * i + j), d, 3, 1 if j == 2 else 2)
            attach("TP" + str(101 + i), d, 3)
        for i in range(6):
            j = "J" + str(111 + i)
            attach("R" + str(113 + 2 * i), j, "T")
            attach("C" + str(117 + i), "R" + str(113 + 2 * i), 2)
            attach("R" + str(112 + 2 * i), j, "T")
        for i in range(2):
            attach("D" + str(111+i), "U105", 8+2*i if eco else 9+4*i, 3)
            attach("C" + str(133+i), "D" + str(111+i), 3)
            attach("R" + str(170+i), "D" + str(111+i), 3)
            if not eco: attach("R" + str(172+i), "U107", 11+i, 2)
        for i, slot in enumerate((1,5,2,4)):
            cap(129+i, 102, slot)
            attach("R" + str(166+i), "C" + str(129+i), 1)
        near("R164", (48, 74))
        attach("R165", "R164", 2)
        attach("C125", "R164", 2)
    rails = ["+12A", "-12A", "3V3", "V15", "GND", "VIO3", "VA5", "VSYS", "REF3", "REG5"]
    for r, f in F.items():
        if r in placed:
            continue
        targets = [
            (n, t)
            for n, s, x, y in pp(r)
            if s and (s not in rails or r.startswith("TP"))
            for q in placed
            for k, t in pads[q].items()
            if pins.get((q, k)) == s and not q.startswith("TP")
        ]
        if not targets:
            targets = [
                (
                    "1",
                    pin(
                        {"R2": "U4", "R3": "U5", "TP9": "J3", "TP112": "J101"}[r],
                        3 if r.startswith("R") or core else 2,
                    ),
                )
            ]
        near(r, targets[0][1], targets[0][0])
assert len(placed) == len(F)
print(K, len(placed), "footprints")
(T / (K + ".place")).write_text(json.dumps(placed))
edge = p.PCB_SHAPE(b)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(pos(0, 0))
edge.SetEnd(pos(W, H))
edge.SetLayer(p.Edge_Cuts)
edge.SetWidth(p.FromMM(0.05))
b.Add(edge)
with (T / (K + ".pads")).open("w") as stream:
    if core:
        # The common Pico footprint includes an all-copper antenna keepout.
        for zone in F["A1"].Zones():
            if not zone.GetDoNotAllowTracks():
                continue
            line = zone.Outline().Outline(0)
            print(
                "NC_Keepout",
                "A1.zone",
                3,
                32,
                12,
                line.PointCount(),
                *(s for j in range(line.PointCount()) for s in xy(line.CPoint(j))),
                file=stream,
            )
    for r, f in F.items():
        for i, pad in enumerate(f.Pads()):
            num = pad.GetNumber()
            namepin = r + "." + (num or "_")
            n = pad.GetNetname() or ("NC_" + namepin + "_" + str(i))
            mask = int(pad.IsOnLayer(p.F_Cu)) + 2 * int(pad.IsOnLayer(p.B_Cu))
            if not mask:
                continue
            shape = p.SHAPE_POLY_SET()
            # KiCad applies the 0.30 mm edge rule to routed NPTH slots.
            # Enlarge their obstacle for the router only, never the drill.
            drill = pad.GetDrillSize()
            relief = pad.GetAttribute() == p.PAD_ATTRIB_NPTH and drill.x != drill.y
            pad.TransformShapeToPolygon(
                shape, p.B_Cu if mask == 2 else p.F_Cu, p.FromMM(.16) if relief else 0, p.FromMM(0.001), p.ERROR_OUTSIDE
            )
            for k in range(shape.OutlineCount()):
                line = shape.Outline(k)
                print(
                    n,
                    namepin,
                    mask,
                    *xy(pad.GetPosition()),
                    line.PointCount(),
                    *(s for j in range(line.PointCount()) for s in xy(line.CPoint(j))),
                    file=stream,
                )


def save():
    p.SaveBoard(str(project) + ".kicad_pcb", b)
    via_rules.write_rule(D, name)
    pro = project.with_suffix(".kicad_pro")
    opt = json.loads(pro.read_text())
    opt["board"] = {
        "design_settings": {
            "meta": {"version": 2},
            "rules": {
                "min_clearance": 0.15,
                "min_copper_edge_clearance": 0.3,
                "min_hole_clearance": 0.2,
                "min_hole_to_hole": 0.25,
                "min_track_width": 0.16,
                "min_via_diameter": 0.6,
                "min_through_hole_diameter": 0.3,
                "min_via_annular_width": 0.15,
            },
            "track_widths": [0, 0.16, 0.25, 0.5],
        }
    }
    opt["net_settings"] = {
        "meta": {"version": 5},
        "classes": [
            {
                "name": "Default",
                "clearance": 0.15,
                "track_width": 0.16,
                "via_diameter": 0.60,
                "via_drill": 0.3,
            }
        ],
    }
    pro.write_text(json.dumps(opt, indent=2) + "\n")


if "blank" in sys.argv:
    save()
    quit()


def label(s, x, y, size, back=True, angle=0):
    t = p.PCB_TEXT(b)
    t.SetLayer(p.B_SilkS if back else p.F_SilkS)
    t.SetText(s)
    t.SetMirrored(back)
    t.SetTextSize(v(size, size))
    t.SetTextThickness(p.FromMM(max(0.15, size * 0.16)))
    t.SetTextAngle(p.EDA_ANGLE(angle, p.DEGREES_T))
    t.SetPosition(pos(x, y))
    b.Add(t)


if core:
    label("-12V", 0.87, 6, 0.86, angle=90)
    label("1  /  -12V", 7.4, 1.82, 0.9, False)
    label("RASTOUILLE", 60, 95, 2.4, False)
    label("RAS-CORE S7.8" if eco else "CORE   /   S7.5", 60, 99, 1.35, False)
    label("PICO 2    +    D1 COMPACT", 60, 103, 0.92, False)
    for i, txt in enumerate(["V", "G", "D", "C"]):
        label(txt, 79.48, 33.19 + 2.54 * i, 0.82)
    label("J6  /  J1  68R" if eco else "J6  /  X", 60, 89.2, 1, False)
elif ext:
    label("X    /    S7.5", W/2, 1.8, 0.95)
    label("J201", 4.4, 33.9, 0.83)
else:
    label("RAS-CTRL S7.8" if eco else "RASTOUILLE    /    S7.5.1", 40, 4, 1.6)
    label("PANEL    +    D1 COMPACT", 40, 8, 0.95)


def segments():
    # A branch may share part of an existing trunk. Emit each atomic interval
    # once at the widest routed width, keeping endpoints at tees and vias.
    units = {}
    vias = set()
    stops = set()
    for line in (T / (K + ".final")).read_text().splitlines():
        n, *words = line.split()
        z, width, x, y, u, w = map(int, words)
        if not width:
            vias.add((n, x, y))
            continue
        if (x, y) > (u, w):
            x, y, u, w = u, w, x, y
        steps = max(u - x, abs(w - y))
        dx, dy = (u - x) // steps, (w - y) // steps
        stops.add((n, z, x, y))
        stops.add((n, z, u, w))
        for _ in range(steps):
            key = n, z, x, y, dx, dy
            units[key] = max(width, units.get(key, 0))
            x, y = x + dx, y + dy
    for n, x, y in sorted(vias):
        yield n, 0, 0, x, y, x, y
    for key in sorted(units):
        if key not in units:
            continue
        n, z, x, y, dx, dy = key
        width = units.pop(key)
        u, w = x + dx, y + dy
        while (
            (n, z, u, w) not in stops
            and (n, u, w) not in vias
            and units.get((n, z, u, w, dx, dy)) == width
        ):
            del units[n, z, u, w, dx, dy]
            u, w = u + dx, w + dy
        yield n, z, width, x, y, u, w


for n, z, width, x, y, u, w in segments():
    if not width:
        seg = p.PCB_VIA(b)
        seg.SetPosition(pos(x / 10, y / 10))
        seg.SetViaType(p.VIATYPE_THROUGH)
        seg.SetLayerPair(p.F_Cu, p.B_Cu)
        seg.SetDrill(p.FromMM(0.3))
        seg.SetWidth(p.FromMM(0.6))
    else:
        seg = p.PCB_TRACK(b)
        seg.SetLayer([p.F_Cu, p.B_Cu, p.In2_Cu][z])
        seg.SetStart(pos(x / 10, y / 10))
        seg.SetEnd(pos(u / 10, w / 10))
        seg.SetWidth(p.FromMM(width / 100))
    b.Add(seg)
    seg.SetNet(net[n])
for layer in (p.In1_Cu, p.In2_Cu):
    zone = p.ZONE(b)
    zone.SetLayer(layer)
    zone.SetNet(net["GND"])
    zone.SetLocalClearance(p.FromMM(0.18))
    zone.SetMinThickness(p.FromMM(0.18))
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    zone.Outline().NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        zone.Outline().Append(pos(x, y))
    b.Add(zone)
save()
