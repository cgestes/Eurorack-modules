"""P4 probe card. Use the finished outline as datum, never the rail or CPL origin."""

import csv
import re
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import ARCHIVE

import pcbnew as p

from carrier import H, W, X, Y


def draw_probes(folder):
    with (folder / "Core/Test-points.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="270mm" height="210mm" '
        'viewBox="0 0 180 140" font-family="Helvetica,Arial,sans-serif" fill="#163445">',
        '<rect width="180" height="140" fill="white"/>',
    ]

    def text(x, y, label, size=2.15, bold=False, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}">{escape(label)}</text>'
        )

    text(5, 7, "Doseur   /   P4 R3     •     Test points", 4, True)
    text(175, 7, "A2.10     /     BOTH BOARDS VIEWED FROM TOP", 2.3, True, "end")
    for i, name in enumerate(("Engine", "Face")):
        b = p.LoadBoard(str(folder / name / (name + ".kicad_pcb")))
        x0 = 5 + i * 55
        text(x0, 14, name + ("   /   stack side" if not i else "   /   panel side"), 2.6, True)
        svg.append(f'<g transform="translate({x0},17)">')
        svg.append(f'<rect width="{W}" height="{H}" fill="#f3f7f6" stroke="#516a73" stroke-width=".2"/>')
        for f in sorted(b.GetFootprints(), key=lambda fp: fp.GetReference()):
            if f.IsFlipped() or f.GetReference().startswith(("TP", "MH")):
                continue
            # Courtyards include the empty area between the pot and jack pins.
            bodies = [g.GetBoundingBox() for g in f.GraphicalItems()
                      if g.GetLayer() == p.F_Fab and isinstance(g, p.PCB_SHAPE)]
            for other in bodies[1:]:
                bodies[0].Merge(other)
            for box in [*(a.GetBoundingBox() for a in f.Pads()), *bodies[:1]]:
                x, y = p.ToMM(box.GetOrigin())
                w, h = p.ToMM(box.GetSize())
                svg.append(
                    f'<rect x="{x-X:.3f}" y="{y-Y:.3f}" width="{w:.3f}" height="{h:.3f}" '
                    'rx=".12" fill="#cbd9dc" stroke="#91a9ac" stroke-width=".08"/>'
                )
        for g in b.GetDrawings():
            if g.GetLayer() == p.Edge_Cuts and g.GetShape() == p.SHAPE_T_CIRCLE:
                x, y = p.ToMM(g.GetCenter())
                svg.append(f'<circle cx="{x-X:.3f}" cy="{y-Y:.3f}" r="1.1" fill="#516a73"/>')
        for row in rows:
            if row["Board"] != name:
                continue
            ref = row["Reference"]
            x, y = float(row["X from left mm"]), float(row["Y from top mm"])
            pad = b.FindFootprintByReference(ref).FindPadByNumber("1")
            px, py = p.ToMM(pad.GetPosition())
            assert abs(px - X - x) < 0.001 and abs(py - Y - y) < 0.001
            svg.append(
                f'<circle cx="{x}" cy="{y}" r="1.23" stroke="#163445" stroke-width=".14" fill="#ffca55"/>'
            )
            text(x, y + .46, ref[2:], 1.33, True, "middle")
        svg.append("</g>")

    for x, label, a in [(115, "Ref", "start"), (125, "Net", "start"), (159, "X", "end"), (175, "Y", "end")]:
        text(x, 14, label, 2.35, True, a)
    for i, row in enumerate(rows):
        y = 20.25 + 4.98 * i
        if i % 2 == 0:
            svg.append(f'<rect x="114" y="{y-3.1}" width="62" height="4.98" fill="#edf3f3"/>')
        net = re.sub(r"/Channel_(\d)/VC_", r"VC\1", row["Net"]).split("/")[-1]
        text(115, y, row["Reference"], bold=True)
        text(125, y, net)
        for x, key in [(159, "X from left mm"), (175, "Y from top mm")]:
            text(x, y, f"{float(row[key]):.2f}", align="end")
    text(5, 132, "Probe before stacking. Coordinates in mm from each trimmed board’s top left. X increases right and Y down.", 2.32, True)
    text(5, 136, "Markers enlarged for reading. Exposed diameter 1.5 mm except TP6 at 1.0 mm. Use TP4 for ground.", 2.22)
    svg.append("</svg>")
    (folder / "Test-points.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    draw_probes(ARCHIVE / "B-MIX-P4")
