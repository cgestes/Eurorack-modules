"""Draw the physical control bodies at their released Face PCB positions and angles."""

import csv
from html import escape

import pcbnew as p
from projects import CIRCUITS as CAD, FOOTPRINTS as LIB, PRODUCTS
from values import DISPLAY

ink = "#162f40"
green = "#007569"
rust = "#a74217"
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="Arial, sans-serif">',
    '<rect width="210" height="297" fill="white"/>',
]


def text(x, y, s, size=2.8, color=ink, weight=400, anchor="start"):
    svg.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(s)}</text>'
    )


def rect(x, y, w, h, fill="none", edge=ink, r=0):
    svg.append(
        f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{r:.3f}" fill="{fill}" stroke="{edge}" stroke-width=".14"/>'
    )


def circle(x, y, r, color=green):
    svg.append(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{color}" stroke-width=".16"/>'
    )


def cross(x, y, color=ink):
    svg.append(
        f'<path d="M{x - 1} {y}h2 M{x} {y - 1}v2" stroke="{color}" stroke-width=".15"/>'
    )


def hardware(part, x, y, turn):
    f = p.FootprintLoad(str(LIB), part)
    svg.append(f'<g transform="translate({x} {y}) rotate({turn})">')
    for item in f.GraphicalItems():
        if item.GetLayer() == p.F_Fab and item.GetShape() == p.SHAPE_T_RECT:
            a, b = [n / 1e6 for n in item.GetStart()]
            u, v = [n / 1e6 for n in item.GetEnd()]
            rect(a, b, u - a, v - b, "#f1f5f6", "#8b9fa7")
    for pad in f.Pads():
        a, b = [n / 1e6 for n in pad.GetPosition()]
        dx, dy = [n / 1e6 for n in pad.GetDrillSize()]
        rect(
            a - dx / 2,
            b - dy / 2,
            dx,
            dy,
            "#f7d8c6" if pad.GetNumber() in ("1", "S") else "white",
            ink,
            min(dx, dy) / 2,
        )
    if part.startswith(("Alpha", "Tayda")):
        circle(0, 0, 3.5)
    elif part.startswith("PJ"):
        circle(0, 0, 3)
    else:
        circle(0, 0, 2.475)
    cross(0, 0)
    svg.append("</g>")


text(13, 15, "Doseur   /   Panel hardware", 6, ink, 700)
text(197, 14, "1 : 1     •     FIT STUDY", 3.3, green, 700, "end")
text(
    13,
    23,
    "Print on A4 at actual size. Verify both 50 mm scales before testing parts. Do not drill from this sheet.",
)
text(
    13,
    29,
    "Front view. Grey shows the body, orange marks pin 1 or sleeve, and the cross marks the shaft or barrel.",
    2.65,
)
with (CAD / "Panel-map.csv").open() as panel:
    rows = list(csv.DictReader(panel))
with (CAD / "Parts-review.csv").open() as f:
    parts = {
        (row["module"], r): row["candidate footprint"].split(":")[-1]
        for row in csv.DictReader(f)
        for r in row["refs"].split()
    }
assert len(rows) == 81
x0 = 14
for m, w, hp in [("B-CV", 40.32, 8), ("B-MIX", 50.48, 10), ("B-SEND", 70.8, 14)]:
    rect(x0, 37, w, 128.5)
    text(
        x0 + w / 2,
        43,
        DISPLAY[m] + "    /    " + str(hp) + " HP",
        3,
        ink,
        700,
        "middle",
    )
    board = p.LoadBoard(str(PRODUCTS[m] / "Face/Face.kicad_pcb"))
    for row in rows:
        if row["module"] != m:
            continue
        refs = row["symbol_refs"].split()
        ref = refs[0]
        components = [board.FindFootprintByReference(r) for r in refs]
        # All three board generators use a front-panel origin at (100, 40).
        for axis, origin in (("x", 100), ("y", 40)):
            actual = sum(getattr(c.GetPosition(), axis) for c in components) / (len(refs) * 1e6)
            assert abs(actual - origin - float(row[axis + "_mm"])) <= .005, (m, refs, axis)
        x, y = x0 + float(row["x_mm"]), 37 + float(row["y_mm"])
        if ref.startswith("D"):
            circle(x, y, 1, rust)
            continue
        component = components[0]
        assert component.GetFPID().GetLibItemName() == parts[m, ref], (m, ref)
        hardware(parts[m, ref], x, y, -component.GetOrientationDegrees() % 360)
    x0 += w + 10
text(13, 175, "Bracket slot centres", 4, ink, 700)
text(
    13,
    181,
    "The slots are longer than in the drawings (1.8 mm), as JLCPCB asks. Compare both tabs on a loose part before soldering.",
    2.75,
)
for x, name, t, info in [
    (40, "Alpha_T18_single", "Alpha single", "9.60 mm   /   2.3 × 1.1"),
    (105, "Alpha_T18_dual", "Alpha dual", "9.50 mm   /   2.3 × 1.1"),
    (170, "Tayda_RV9312NO_T18", "Tayda single", "9.50 mm   /   2.5 × 1.2"),
]:
    hardware(name, x, 193, -90)
    text(x, 209, t, 3.1, green, 700, "middle")
    text(x, 215, info, 2.7, ink, 400, "middle")
text(13, 228, "Dry fit before assembly", 4, ink, 700)
for i, (m, msg) in enumerate(
    [
        (
            "Doseur",
            "Check J703 at far right, RV701 pointer and switch reach. Use washers under 11.76 mm.",
        ),
        (
            "Doseur CV",
            "Keep stack pins clear of jack bodies. Check solder access in the narrow gap between sockets.",
        ),
        (
            "Doseur Send",
            "Confirm that both gangs turn together and that knob pointers follow the intended arc.",
        ),
    ]
):
    text(13, 236 + 7 * i, m, 2.8, rust, 700)
    text(40, 236 + 7 * i, msg, 2.7)
svg.append(
    '<path d="M14 268v4m0 -2h50m0 -2v4 M185 228h4m-2 0v50m-2 0h4" stroke="#162f40" stroke-width=".23" fill="none"/>'
)
text(14, 278, "50 mm horizontal", 2.6)
text(181, 277, "50 mm vertical", 2.6, ink, 400, "end")
svg.append("</svg>")
(CAD / "Checks/fit.svg").write_text("\n".join(svg) + "\n")
