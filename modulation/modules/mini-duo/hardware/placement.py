"""D9X.1 four-layer prototype. KiCad netlist import and local placement
adapted from the Rastouille S7.5 layout generator. Run in the generated directory.
"""

import os, sys, re, math, json
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from boardkit import via_rules
from copper import DESIGNS

K = sys.argv[1]
core = K == "Core"
T = Path("work")
ext = K == "X"
name = "Mini-D9X-" + K
D = Path(name)
project = D / name
b = p.BOARD()
b.SetCopperLayerCount(4)
b.SetFileName(str(project.absolute()) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle("Mini Rastouille  /  " + K + "  •  D9X.1")
identity = DESIGNS[K]
title.SetRevision(identity)
b.SetTitleBlock(title)
W, H = (19.42 if ext else 39.74), 110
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
        return "F" if r.startswith("RV") or r in ("J202", "J203", "J204") else "B"
    if core:
        return "F" if r in ["J1", "J2", "C9", "C10"] else "B"
    return "F" if r.startswith(("SW", "RV")) or r.startswith("J1") and int(r[1:]) >= 111 else "B"


for c in root.findall("components/comp"):
    r = c.get("ref")
    lib, model = c.findtext("footprint").split(":")
    folder = D if lib == "MiniD9" else Path(os.environ["FP"])
    f = p.FootprintLoad(str(folder / (lib + ".pretty")), model)
    b.Add(f)
    F[r] = f
    f.SetFPID(p.LIB_ID(lib, model))
    f.SetReference(r)
    f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM & ~p.FP_EXCLUDE_FROM_POS_FILES)
    if r.startswith("TP"):
        f.SetAttributes(f.GetAttributes() | p.FP_EXCLUDE_FROM_BOM)
    for field in f.GetFields():
        if field.GetName() == "Datasheet":
            field.SetText(c.findtext("datasheet") or "")
    f.SetValue(c.findtext("value"))
    f.SetPath(p.KIID_PATH("/" + uid + c.find("sheetpath").get("tstamps") + c.findtext("tstamps").split()[0]))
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
    if r == "A1":
        # Two raised 1x20 sockets. The daughterboard overhangs low SMDs
        # and J2 solder tails. Reserve both physical rows and the USB exit.
        assert box[0] > 0 and box[2] < W and box[3] < H
        for g in f.GraphicalItems():
            if g.GetLayer() == p.B_CrtYd:
                row = inflate(rect(g), 0.20)
                assert not any(overlap(row, bb) for bb, _ in occupied)
                occupied.append((row, r))
        occupied.append(((17.8, 102, 30, H), r))
    elif side(r) == "B":
        for bb, who in occupied:
            assert not overlap(box, bb), (r, who, box, bb)
        occupied.append((inflate(box, 0.12), r))
    else:
        for pad in f.Pads():
            if pad.IsOnLayer(p.B_Cu):
                occupied.append((inflate(rect(pad), 0.38), r))
        for g in f.GraphicalItems():
            if g.GetLayer() == p.Edge_Cuts:
                occupied.append((inflate(rect(g), 0.5), r))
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
    for i in range(0, 200):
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
                box = inflate(shift(bo, x, y), 0.001)
                if min(box[0], box[1], W - box[2], H - box[3]) < 0.32:
                    continue
                if (
                    (r.startswith("TP") or r in ("L1", "C11"))
                    and core
                    and overlap(box, (12.2, 55.6, 35.6, 110))
                ):
                    continue
                if any(overlap(box, bb) for bb in (nearby if i < 36 else (b for b, _ in occupied))):
                    continue
                if sc < best:
                    best, bopt = sc, (x, y, a)
        if i / 4 > math.sqrt(best) + 0.1:
            break
    assert best < 1e6, (r, len(placed), [a for a in F if a not in placed])
    locate(r, *bopt)


def cap(c, u, n, k=1):
    near("C" + str(c), pin("U" + str(u), n), k)


def attach(r, u, n, k=1):
    near(r, pin(u, n), k)


geo = json.loads(
    (Path(__file__).resolve().parents[1] / "Mini-Rastouille.html")
    .read_text()
    .split('id="duos">')[1]
    .split("</script>")[0]
)[0]
assert geo["id"] == 9
# Header/socket pin-one positions must agree in the rack front view.
if not ext:
    locate("J1" if core else "J101", W / 2 - 15.24, 16 - 9.25 + 1.27, 90 if core else -90, True)
    first = geo["signalY"] - 9.25 - 10.16 - 5.08
    locate("J2" if core else "J102", W / 2 - 1.27, first, 0 if core else 180, True)
if core:
    locate("A1", 23.90, 82.4, 0)
    locate("J4", 3.8, 66, 90)
    occupied.append(((6.7, 62, 8.5, 70), "J4 label"))
    locate("J3", 26, 16.3, -90)
    locate("U3", 6.2, 21.3, 180)
    # As on S7.5, hand fit both bypasses directly beside U3 on the stack side.
    locate("C9", 8.0, 13.5, 90)
    locate("C10", 8.0, 26.4, -90)
    locate("L1", 3.35, 35.9, -90)
    locate("U1", 34.55, 28.7, 90)
    locate("U12", 33.1, 47.9)
    locate("U9", 23.90, 77, 90)
    locate("U10", 6.4, 82)
    locate("U11", 6.4, 95.1)
    locate("U15", 10.6, 53.2, 180)
    locate("U17", 12.1, 47.4, 180)
    locate("C11", 4.12, 44.75, -90)
    locate("C2", 15.4, 26.7, 90)
    locate("C4", 22.9, 26.7, 90)
    locate("U4", 26.1, 36.3, 90)
    locate("U5", 13.55, 37.7, 90)
    occupied.append(((12.25, 12.6, 13.75, 20.0), "negative rail legend"))
    for cc, uu, nn in [(15, 5, 1), (16, 5, 3), (13, 4, 1), (14, 4, 3)]:
        cap(cc, uu, nn)
    # Keep the ADC reference and supply fan-outs in pin order. Leave DAC
    # reset and FAULT_N room to escape below the QFN, beside C37.
    locate("C24", 23.75, 82.8, -90)
    locate("C32", 26.0, 82.8, -90)
    locate("C30", 28.82, 83.5, -90)
    locate("C37", 4.1, 86.55, 180)
    locate("C33", 6.95, 87.35, -90)
    locate("C35", 9.25, 87.35, -90)
    locate("C41", 10.85, 83.5, 90)
    for ref, x, y, angle in [
        ("C22", 18.6, 83.5, -90),
        ("C21", 21.2, 83.5, -90),
        ("C23", 18.6, 70.5, 90),
        ("C402", 21.2, 70.5, 90),
    ]:
        locate(ref, x, y, angle)
    for ref, y in (("TP6", 59.7), ("TP4", 64.1), ("TP3", 68.5), ("TP2", 72.9)):
        locate(ref, 10.2, y)
    occupied.append(((11.65, 57.6, 13, 75.0), "AIN legends"))
    locate("TP1", 10.2, 2.1)
    occupied.append(((2, 1, 8.6, 3.2), "reset legend"))
    occupied.append(((0.4, 85.5, 2.1, 91.2), "fault legend"))
    locate("TP5", 1.62, 84.0)
    locate("C39", 8.15, 76.6, 90)
    occupied.append(((4.25, 77.1, 6.95, 78.9), "DAC serial escape"))
    near("U7", (24, 43))
    near("U8", (26, 49))
    locate("U13", 26.4, 64.35, 90)
    near("U2", (23, 50))
    near("U6", (19, 40))
    for r, other, n in [
        ("D1", "J3", 9),
        ("D2", "J3", 1),
        ("D3", "U1", 3),
        ("D12", "U10", 28),
        ("D13", "U10", 27),
    ]:
        attach(r, other, n)
    for cc, uu, nn in [
        (18, 7, 14),
        (19, 8, 5),
        (20, 12, 16),
        (64, 15, 4),
        (65, 15, 11),
        (26, 9, 30),
        (28, 9, 34),
        (46, 11, 4),
        (48, 11, 11),
        (50, 13, 14),
        (72, 17, 3),
        (17, 6, 3),
    ]:
        cap(cc, uu, nn)
    for ref, pin_no in (("R41", 1), ("R44", 7)):
        attach(ref, "U11", pin_no)
    for ref, pin_no in (("R45", 3), ("R46", 6)):
        attach(ref, "U13", pin_no)
    for i in [0, 1]:
        pin_no = (2, 6)[i]
        attach("C" + str(43 + 2 * i), "U11", pin_no)
        attach("R" + str(40 + 3 * i), "U11", pin_no)
        attach("R" + str(72 + i), "U11", pin_no)
        attach("C" + str(60 + i), "U11", pin_no)
    for cc, uu, nn in [
        (25, 9, 9),
        (27, 9, 30),
        (29, 9, 34),
        (31, 9, 7),
        (34, 10, 28),
        (36, 10, 27),
        (38, 10, 30),
        (40, 10, 15),
        (47, 11, 4),
        (49, 11, 11),
        (5, 1, 1),
        (6, 1, 3),
    ]:
        cap(cc, uu, nn)
    for i in range(3):
        attach("R" + str(35 + i), "C" + str(21 + i), 1, 2)
    attach("R403", "C402", 1, 2)
    cap(401, 15, 12)
    attach("R402", "C401", 1)
    for i in range(2):
        attach("D" + str(401 + i), "U13", 8 + 3 * i, 3)
        attach("R" + str(406 + i), "U13", 8 + 3 * i)
        attach("R" + str(404 + i), "U13", 9 + 3 * i)
    for i in [1, 2]:
        attach("C" + str(i * 2 - 1), "D" + str(i), i)
    for r, other, n in [
        ("C7", "A1", 39),
        ("C8", "A1", 36),
        ("C12", "L1", 2),
        ("Q5", "U7", 1),
        ("R2", "U4", 3),
        ("R3", "U5", 3),
        ("R1", "U2", 1),
        ("Q1", "J2", 5),
        ("Q2", "J2", 7),
        ("D4", "U13", 3),
        ("D5", "U13", 6),
        ("D6", "Q1", 1),
        ("D7", "Q2", 1),
    ]:
        attach(r, other, n)
elif ext:
    for ref, y in [("RV201", 22), ("RV202", 44), ("J202", 71), ("J203", 91), ("J204", 111)]:
        locate(ref, W / 2, y - 9.25, 90 if ref.startswith("RV") else 0, True)
    locate("J201", W / 2, 49.75, 0)
    locate("R201", 6.4, 66.67, 180)
    locate("R202", 6.4, 58.37, 180)
    locate("R203", 4, 57.5, 90)
else:
    for i in range(2):

        def control(ref, x, y, angle=0):
            locate(ref, x - 0.30, y - 9.25, -angle, True)

        control(f"SW{101 + i}", *geo["keys"][i])
        for j in range(3):
            control(f"RV{101 + i + 4 * j}", geo["rowX"][j][i], geo["potY"][j], geo["potRotation"][j][i])
            control(f"J{[121, 111, 131][j] + i}", geo["jackX"][i], geo["jackY"][j][i], geo["jackRotation"][i])
    for ref, (_, x, y, a) in zip(["J115", "J141", "J142"], geo["middle"]):
        control(ref, x, y, a)
    control("SW105", geo["edit"][0] - 7.5, geo["edit"][1] - 2.5)
    locate("J103", W / 2, 26 - 9.25, 90)
    for ref, x, y in [("U101", 10, 42), ("U106", 30, 37), ("U103", 11, 71), ("U104", 29, 71)]:
        near(ref, (x, y))
    for cc, uu, nn in [(107, 101, 16), (113, 106, 16), (115, 103, 4), (116, 104, 4)]:
        cap(cc, uu, nn)
    for i, r in enumerate([101, 102, 105, 106, 109, 110]):
        attach("C" + str(101 + i), "RV" + str(r), 2)
    for i, r in enumerate([111, 112, 115]):
        attach("R" + str(108 + 2 * i), "J" + str(r), "T")
        attach("R" + str(109 + 2 * i), "J" + str(r), "T")
        attach("C" + str(110 + i), "R" + str(109 + 2 * i), 2)
    for i in range(5):
        attach("D" + str(101 + i), "U103" if i < 4 else "U104", [2, 6, 9, 13, 2][i], 3)
    for i in [108, 109]:
        attach("C" + str(i), "J103", 1)
    attach("R134", "U103", 3, 2)
    attach("C114", "R134", 2)
    attach("D501", "U104", 6, 3)
    attach("C503", "U104", 6)
    for i in range(2):
        attach("C" + str(501 + i), "U101", 2 + 2 * i)
        attach("R" + str(501 + i), "C" + str(501 + i), 1)
rails = {"+12A", "-12A", "3V3", "V15", "GND", "VIO3", "VA5", "VSYS", "REF3", "REG5"}
for r in sorted(F, key=lambda a: a.startswith("TP")):
    if r in placed:
        continue
    targets = [
        (n, t)
        for n, s, x, y in pp(r)
        if s and s not in rails
        for q in reversed(placed)
        for k, t in pads[q].items()
        if pins.get((q, k)) == s and not q.startswith("TP")
    ]
    assert targets, r
    near(r, targets[0][1], targets[0][0])
assert placed.keys() == F.keys()
print(K, len(placed), "footprints placed")

(T / (K + ".place")).write_text(json.dumps(placed))
edge = p.PCB_SHAPE(b)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(pos(0, 0))
edge.SetEnd(pos(W, H))
edge.SetLayer(p.Edge_Cuts)
edge.SetWidth(p.FromMM(0.05))
b.Add(edge)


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
                "min_track_width": 0.15,
                "min_via_diameter": 0.6,
                "min_through_hole_diameter": 0.3,
                "min_via_annular_width": 0.15,
            },
            "track_widths": [0, 0.15, 0.25, 0.5],
        }
    }
    opt["net_settings"] = {
        "meta": {"version": 5},
        "classes": [
            {
                "name": "Default",
                # KiCad 10 SVG plots otherwise omit every default-width wire.
                "wire_width": 6,
                "bus_width": 12,
                "line_style": 0,
                "schematic_color": "rgba(0, 0, 0, 0.000)",
                "clearance": 0.15,
                "track_width": 0.15,
                "via_diameter": 0.60,
                "via_drill": 0.3,
            }
        ],
    }
    pro.write_text(json.dumps(opt, indent=2) + "\n")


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
    label(identity, 23.9, 92, 1.07, back=False)
    for net, y in (("AIN4", 59.7), ("AIN3", 64.1), ("AIN2", 68.5), ("AIN1", 72.9)):
        label(net, 12.35, y, 0.8, angle=90)
    label("CONV_RST_N", 4.65, 2.1, 0.80)
    label("FAULT_N", 1.2, 88.4, 0.80, angle=90)
    label("-12V / 1", 13, 16.3, 0.87, angle=90)
    label("J4  /  X", 7.6, 66, 0.90, angle=90)
elif not ext:
    label(identity, 9.3, 1.65, 1)
    # Detection nodes. Probe with the two boards on a stack extender.
    label("CV1", 3.8, 101.6, 0.8)
    label("CV2", 35.7, 99.9, 0.8, angle=90)
    label("TR1", 3.8, 91.4, 0.8)
    label("TR2", 35.7, 89.7, 0.8, angle=90)
    label("CLK", 26.5, 66, 0.8)
    label("TRIP", 14.9, 80.6, 0.8, angle=90)
if ext:
    label(identity, W / 2, 37, 1)
    label("D9X.1   /   J201", W / 2, 44.5, 0.94)
    label("POWER OFF", W / 2, 18.3, 0.95)
    label("MINI  X", W / 2, 23.3, 1.35)
    for ref, y in (("RV201", 7.5), ("RV202", 29.5), ("J202", 61.75), ("J203", 81.75), ("J204", 101.75)):
        label(ref, W / 2 if ref.startswith("RV") else 14.8, y, 0.94)
    label("R201", 4.8, 68.45, 0.88)
    label("R202", 6.35, 60.15, 0.88)
    label("R203", 3.95, 55.15, 0.88)
save()
