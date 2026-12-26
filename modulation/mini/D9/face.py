"""Make a trial face from the saved Panel PCB. All axes relative to upper left."""

from pathlib import Path
import math, sys
import csv
import json
import pcbnew as p

variant = "D9X" if "--x" in sys.argv else "D9"
ext = "--sidecar" in sys.argv
base = "Mini-" + variant + "-"
source = base + ("X" if ext else "Panel")
ref = Path(source) / (source + ".kicad_pcb")
panel = p.LoadBoard(str(ref))
board = p.BOARD()
name = base + ("XFace" if ext else "Face")
d = Path(name)
d.mkdir()
file = d / name
title = p.TITLE_BLOCK()
title.SetTitle("Mini Rastouille " + variant + (" / 4 HP expander" if ext else " / 8 HP fit study"))
title.SetRevision("D9X.1" if variant == "D9X" else "D9.0")
board.SetTitleBlock(title)
geo = json.loads(
    (Path(__file__).resolve().parents[1] / "Mini-Rastouille.html")
    .read_text()
    .split('id="duos">')[1]
    .split("</script>")[0]
)[0]


def vec(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def point(x, y):
    return vec(x + 60, y + 40)


def shape(kind, x, y, u, v, silk=False):
    a = p.PCB_SHAPE(board)
    a.SetShape(kind)
    a.SetLayer(p.F_SilkS if silk else p.Edge_Cuts)
    a.SetWidth(p.FromMM(0.18 if silk else 0.05))
    a.SetStart(point(x, y))
    a.SetEnd(point(u, v))
    board.Add(a)


def txt(x, y, text, height=1.05, angle=0):
    a = p.PCB_TEXT(board)
    a.SetText(text)
    a.SetTextSize(vec(height, height))
    a.SetTextThickness(p.FromMM(max(0.16, height * 0.16)))
    a.SetTextAngle(p.EDA_ANGLE(angle, p.DEGREES_T))
    a.SetPosition(point(x, y))
    a.SetLayer(p.F_SilkS)
    board.Add(a)


holes = []


def hole(ref, label, x, y, w, h=None):
    if h is None:
        shape(p.SHAPE_T_CIRCLE, x, y, x + w / 2, y)
        h = w
    else:
        shape(p.SHAPE_T_RECT, x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    holes.append([ref, label, round(x, 4), round(y, 4), w, h])


def axis(ref):
    f = panel.FindFootprintByReference(ref)
    x, y = f.GetPosition()
    return p.ToMM(x) - 60 + 0.30, p.ToMM(y) - 40 + 9.25


if ext:
    shape(p.SHAPE_T_RECT, 0, 0, 20.02, 128.50)
    for y in (3, 125.5):
        hole("Rail", "M3", 7.5, y, 3.4)
    txt(10.01, 9.3, "MINI X", 1.58)
    for i, ref in enumerate(("RV201", "RV202")):
        x, y = axis(ref)
        hole(ref, "MOD " + str(i + 1), x, y, 7.5)
        txt(x, y + 8.1, "MOD " + str(i + 1), 1.32)
        for t in range(-5, 6):
            a = math.radians(t * 30)
            r = 5.9
            u = r + (1.45 if t in [-5, 0, 5] else 0.72)
            shape(
                p.SHAPE_T_SEGMENT,
                x + r * math.sin(a),
                y - r * math.cos(a),
                x + u * math.sin(a),
                y - u * math.cos(a),
                True,
            )
    shape(p.SHAPE_T_SEGMENT, 3.5, 56.9, 16.52, 56.9, True)
    for ref, label in [("J202", "CV X"), ("J203", "GATE 1"), ("J204", "GATE 2")]:
        x, y = axis(ref)
        hole(ref, label, x, y, 6.4)
        txt(x, y - 7.6, label, 1.31)
        if ref != "J202":
            shape(p.SHAPE_T_RECT, x - 5.3, y - 5.3, x + 5.3, y + 5.3, True)
    txt(10.01, 120.4, "MODUL.ARCORE", 1.00)
else:
    shape(p.SHAPE_T_RECT, 0, 0, 40.34, 128.50)
    for x in [7.5, 32.9]:
        for y in [3, 125.5]:
            hole("Rail", "M3", x, y, 3.4)
    txt(20.17, 3.6, "RASTOUILLE", 1.50)
    txt(20.17, 6.8, "MINI / 2", 1.05)
    txt(20.17, 125.3, "MODUL.ARCORE", 1.16)
    hole("LCD", "Window", *geo["lcd"], 35.08, 19.96)
    x, y = axis("SW105")
    hole("SW105", "EDIT", x + 7.5, y + 2.5, 7.5)
    txt(20.17, 46.6, "EDIT")
    for i in range(2):
        ref = f"SW{101 + i}"
        x, y = axis(ref)
        hole(ref, "CH " + str(i + 1), x, y, 7.6, 7.6)
        txt(x, y - 5.3, str(i + 1), 1.1)
        for j, k in enumerate(["RATE", "SHAPE", "LEVEL"]):
            ref = f"RV{101 + i + j * 4}"
            x, y = axis(ref)
            hole(ref, k + str(i + 1), x, y, 7.5 if j < 2 else 7.4)
            txt(x, y + (7.1 if j < 2 else 5.85), k)
            for t in range(-5, 6):
                a = math.radians(t * (30 if j < 2 else 28))
                r = 5.6 if j < 2 else 4.2
                u = r + (0.98 if t in [-5, 0, 5] else 0.55)
                shape(
                    p.SHAPE_T_SEGMENT,
                    x + r * math.sin(a),
                    y - r * math.cos(a),
                    x + u * math.sin(a),
                    y - u * math.cos(a),
                    True,
                )
            if j == 2:
                txt(x - 5.15, y + 4.0, "-")
                txt(x + 5.15, y + 4.0, "+")
        for num, label in [(121, "TRIG"), (111, "CV"), (131, "OUT")]:
            ref = f"J{num + i}"
            x, y = axis(ref)
            hole(ref, label + str(i + 1), x, y, 6.4)
            txt(38.26 if i else 2.08, y, label, 1.18, 90)
            if num == 131:
                shape(p.SHAPE_T_CIRCLE, x, y, x + 4.83, y, True)
                txt(x, 120.8, "CH " + str(i + 1), 1.08)
    for ref, k in [("J115", "CLK"), ("J141", "EOR 1"), ("J142", "EOR 2")]:
        x, y = axis(ref)
        hole(ref, k, x, y, 6.4)
        txt(x, y - 6.45, k, 1.15)
        if k != "CLK":
            shape(p.SHAPE_T_RECT, x - 5, y - 4.9, x + 5, y + 4.9, True)
with open("XAxes.csv" if ext else "Axes.csv", "w", newline="") as out:
    table = csv.writer(out)
    table.writerow(["Part", "Function", "X mm", "Y mm", "Trial width mm", "Trial height mm"])
    table.writerows(holes)
p.SaveBoard(str(file) + ".kicad_pcb", board)
(file.with_suffix(".kicad_pro")).write_text(
    json.dumps({"meta": {"filename": name + ".kicad_pro", "version": 1}}, indent=2)
)
