"""J1.0, hand-routed in mm in front view, with KiCad Python 10."""

from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
import re, json, os, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from boardkit import via_rules

name = "Rastouille-J"
D = Path(name)
project = D / name
b = p.BOARD()
b.SetCopperLayerCount(2)
b.SetFileName(str(project.absolute()) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle("Rastouille J   /   12 HP   /   Passive J6")
title.SetRevision("J1.0")
b.SetTitleBlock(title)
W, H = 58, 32
v = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
pos = lambda x, y: v(80 + x, 80 + y)
xy = lambda pt: (round(p.ToMM(pt.x) - 80, 5), round(p.ToMM(pt.y) - 80, 5))
root = ET.parse("tmp/J.xml")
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
    return "B" if r.startswith("R") or r == "J201" else "F"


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
        p.KIID_PATH(
            "/" + uid + c.find("sheetpath").get("tstamps") + c.findtext("tstamps").split()[0]
        )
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


def place(ref, x, y, angle=0):
    F[ref].SetOrientationDegrees(angle)
    F[ref].SetPosition(pos(x, y))


place("J201", 29, 22)
place("J202", 10, 15)
place("J203", 48, 15)
if "--probe" in sys.argv:
    for ref in ("J201", "R201", "J202"):
        print(
            ref,
            [(pad.GetNumber(), pad.GetNetname(), xy(pad.GetPosition())) for pad in F[ref].Pads()],
        )
    quit()
# 86 mm below panel datum. Bushing axes at (11.3,101) and (49.3,101).
for i, x in enumerate((5.46, 14.21, 22.96, 34.5)):
    place(f"J{204 + i}", x, 4.2)
place("R201", 10, 23.5, -90)
place("R202", 44, 19.92, 180)
place("R203", 14.2, 11.62)
place("R204", 44, 11.62, 180)
place("R205", 28.2, 17.4)
place("R206", 31, 15.2, 180)
place("R207", 27.5, 1.4)
place("R208", 37.04, 9, -90)
edge = p.PCB_SHAPE(b)
edge.SetLayer(p.Edge_Cuts)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(pos(0, 0))
edge.SetEnd(pos(W, H))
edge.SetWidth(p.FromMM(0.05))
b.Add(edge)
# Pairs of holes support thread lacing. Adjacent loops share a hole.
for i, x in enumerate([3, 12.4, 21.125, 31.4, 39.9]):
    f = p.FOOTPRINT(b)
    f.SetReference("H" + str(i + 1))
    f.SetValue("LACE")
    f.SetAttributes(p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    b.Add(f)
    f.SetPosition(pos(x, 2.1 if i in (1, 2) else 4.2))
    hole = p.PAD(f)
    hole.SetAttribute(p.PAD_ATTRIB_NPTH)
    hole.SetShape(p.PAD_SHAPE_CIRCLE)
    hole.SetSize(v(1.35, 1.35))
    hole.SetDrillSize(v(1.35, 1.35))
    hole.SetLayerSet(p.PAD.UnplatedHoleMask())
    hole.SetPosition(f.GetPosition())
    f.Add(hole)


def pin(ref, n):
    return xy(F[ref].FindPadByNumber(str(n)).GetPosition())


def run(sig, *pts, front=False, width=0.25):
    for a, c in zip(pts, pts[1:]):
        if a == c:
            continue
        dx, dy = abs(a[0] - c[0]), abs(a[1] - c[1])
        assert min(dx, dy, abs(dx - dy)) < 1e-5, (sig, a, c)
        t = p.PCB_TRACK(b)
        t.SetStart(pos(*a))
        t.SetEnd(pos(*c))
        t.SetWidth(p.FromMM(width))
        t.SetLayer(p.F_Cu if front else p.B_Cu)
        b.Add(t)
        t.SetNet(net[sig])


def j(n):
    return pin("J201", n)


def r(n, k):
    return pin("R" + str(200 + n), k)


def w(n, k):
    return pin("J" + str(200 + n), k)


# The only front signal is the REF3 spine along the control row.
for i in [4, 5, 6]:
    x, y = w(i, 1)
    run("REF3", (x, 0.9), (x, y), front=True, width=0.36)
    if i < 6:
        run("REF3", (x, 0.9), (w(i + 1, 1)[0], 0.9), front=True, width=0.36)
run("REF3", w(4, 1), (5.46, 5.46), (7, 7), (12, 7), (22.5, 17.5), j(1), width=0.4)
run("REF3", w(6, 1), (22.96, 2.4), (23.96, 1.4), r(7, 1), width=0.32)
run("/FEED", r(7, 2), (33.5, 1.4), (34.5, 2.4), w(7, 1))
run("MOD1", w(4, 2), (9.8, 6), (13.5, 6), (23.5, 16), j(2))
run("MOD2", w(5, 2), (16.75, 7.5), (24.5, 15.25), j(3))
run("MOD3", w(6, 2), j(4))
run("MOD4", w(7, 2), r(8, 1))
run("MOD4", r(8, 1), (34, 8.175), (26.5, 15.675), j(5))
run("XD5", j(7), (28.5, 18.525), r(5, 1))
run("XD5", j(7), (28.5, 23.1), (26, 25.6), (18, 25.6), (15.025, 22.625), r(3, 2))
run("BIAS_X", r(5, 2), (29.5, 17.4), j(8))
run("BIAS_X", (29.5, 17.4), (29.5, 15.875), r(6, 2))
run("XD6", j(9), (30.5, 16.525), r(6, 1), (35.405, 11.62), r(4, 2))
run("CV5", j(11), (32.5, 23), (28, 27.5), (13.175, 27.5), r(1, 2))
run("CV6", j(13), (34.5, 18.55), (35.5, 17.55), (40.805, 17.55), r(2, 2))
for n in (2, 3):
    for k, i in (("T", n - 1), ("TN", n + 1)):
        run(pins["J" + str(200 + n), k], w(n, k), r(i, 1), width=0.32)
# Short ground returns at each end of the fine-pitch header, the sense
# section, both MP tabs and the switch pull-down.
for x, y in [
    (27.5, 22.65),
    (31.5, 18.55),
    (33.5, 18.55),
    (35.5, 18.55),
    (19.7, 23.2),
    (38.4, 23.2),
    (38.65, 9.825),
    (30.55, 13.3),
]:
    via = p.PCB_VIA(b)
    via.SetPosition(pos(x, y))
    via.SetViaType(p.VIATYPE_THROUGH)
    via.SetLayerPair(p.F_Cu, p.B_Cu)
    via.SetDrill(p.FromMM(0.3))
    via.SetWidth(p.FromMM(0.65))
    b.Add(via)
    via.SetNet(net["GND"])
for layer in (p.F_Cu, p.B_Cu):
    z = p.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net["GND"])
    z.SetLocalClearance(p.FromMM(0.25))
    z.SetMinThickness(p.FromMM(0.20))
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    z.Outline().NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        z.Outline().Append(pos(x, y))
    b.Add(z)
for i, n in enumerate(("X", "Y", "Z", "CAP")):
    x, y = w(i + 4, 1)
    center = x + (1.27 if i == 3 else 2.54)
    label(f"J{204 + i}  " + n, center + (1.35 if i == 3 else 0), 8.35 if i == 2 else 1.47, 0.84)
    for k, s in enumerate(("F", "4") if i == 3 else ("+", "W", "G")):
        label(s, x + 2.54 * k, 6.27, 0.85)
    label(n, center, 1.5, 1, False)
for i in range(1, 9):
    x, y = pin(f"R{200 + i}", 1)
    if i in (1, 8):
        label("R" + str(200 + i), x + 2.6 if i == 1 else x + 3.4, y + 0.825, 0.8)
    else:
        x = (x + pin(f"R{200 + i}", 2)[0]) / 2
        if i == 7:
            label("R207", 30.7, 1.47, 0.8)
        elif i in (5, 6):
            label("R" + str(200 + i), x + (-3.45 if i == 5 else 3.45), y, 0.8)
        else:
            label("R" + str(200 + i), x, y - 1.6, 0.8)
for i in (2, 3):
    x = pin(f"J{200 + i}", "S")[0]
    label("CV " + str(i + 3), x, 29.4, 1.15)
    label("J" + str(i + 200), x - 4.1, 14.8, 0.93, angle=90)
    label("CV " + str(i + 3), x, 25, 1.5, False)
label("1", 21, 20, 0.85)
label("14", 37.5, 20, 0.85)
label("J201   /   CORE J6   1-1", 29, 26.6, 0.9)
label("RASTOUILLE J     /     J1.0", 29, 29.65, 1.1)
label("RASTOUILLE J", 29, 14, 2, False)
label("J1.0    /    12 HP", 29, 18, 1, False)
label("CORE R1 = 68R", 29, 24, 1, False)
label("POWER OFF TO PATCH J6", 29, 28, 1, False)


def save():
    p.SaveBoard(str(project) + ".kicad_pcb", b)
    via_rules.write_rule(D, name)
    pro = project.with_suffix(".kicad_pro")
    opt = json.loads(pro.read_text())
    opt["board"] = {
        "design_settings": {
            "meta": {"version": 2},
            "rules": {
                "min_clearance": 0.18,
                "min_copper_edge_clearance": 0.5,
                "min_hole_clearance": 0.2,
                "min_hole_to_hole": 0.25,
                "min_track_width": 0.20,
                "min_via_diameter": 0.6,
                "min_through_hole_diameter": 0.3,
                "min_via_annular_width": 0.15,
            },
            "track_widths": [0, 0.20, 0.25, 0.5],
        }
    }
    opt["net_settings"] = {
        "meta": {"version": 5},
        "classes": [
            {
                "name": "Default",
                "clearance": 0.18,
                "track_width": 0.20,
                "via_diameter": 0.60,
                "via_drill": 0.3,
            }
        ],
    }
    pro.write_text(json.dumps(opt, indent=2) + "\n")


save()
