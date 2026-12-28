"""Generate the S7.5 mechanical fit plate from the saved 16 HP control PCB."""

import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
J = HERE.parents[1] / "rastouille-j/hardware"
sys.path[:0] = [str(J), str(HERE.parents[3] / "tools")]
from face import family_mark, kicad, path
from boardkit.artwork import lettering, region
from boardkit.geometry import offset, repair, clean
from shapely import Point, LineString, box
from shapely.ops import unary_union
import cairosvg

W, H = 80.98, 128.50
C = W / 2
out = HERE / "Rastouille-Face"
review = HERE / "review"
# KiCad's EC11E origin is pad 1. The shaft offset in footprint coordinates
# (7.5, 2.5) becomes (2.5, -7.5) at 90 degrees. All other origins lie on axis.
kp = os.environ.get(
    "KP", "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
)
axes = json.loads(
    subprocess.check_output(
        [
            kp,
            "-c",
            """
import json, pcbnew as pcb, sys
board = pcb.LoadBoard(sys.argv[1])
edge, = [d for d in board.GetDrawings() if d.GetLayer()==pcb.Edge_Cuts]
assert (pcb.ToMM(edge.GetWidth()) > 0)
assert round(pcb.ToMM(edge.GetEnd().x-edge.GetStart().x),3) == 80.38
data = {}
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith(('SW','RV')) or (ref.startswith('J') and int(ref[1:])>=111):
        x,y = fp.GetPosition() - edge.GetStart()
        if ref=='SW105':
            assert fp.GetOrientationDegrees()==90 and 'EC11E' in fp.GetFPIDAsString()
        data[ref]=[round(pcb.ToMM(x)+.30,5), round(pcb.ToMM(y)+9.25,5)]
print(json.dumps(data))
""",
            HERE / "Rastouille-Panel/Rastouille-Panel.kicad_pcb",
        ]
    )
)
assert len(axes) == 35
holes = [("Rail", x, y, 5, 3.25) for y in (3, 125.5) for x in (7.5, 73.54)]
windows = [("LCD", C, 20.75, 35.08, 19.96)]
white, gold = family_mark(W)
white += lettering("RASTOUILLE", C, 6.6, 5.3, 25.8, gap=0.34)
for i in range(4):
    ref = f"SW{101 + i}"
    x, y = axes[ref]
    holes.append((ref, x, y, 6.4, 6.4))
    white += lettering(str(i + 1), x, y - 4.45 if i < 2 else y + 6.6, 2.7, 1.18)
x, y = axes["SW105"]
holes.append(("SW105", x + 2.5, y - 7.5, 7.5, 7.5))
white += lettering("EDIT", x + 2.5, 12.2, 2.95, 5.2, gap=0.22)
# Each row has a common legend between columns two and three.
for i in range(12):
    ref = f"RV{101 + i}"
    x, y = axes[ref]
    holes.append((ref, x, y, 7.5, 7.5))
    if i % 4 == 0:
        white += lettering(["RATE", "SHAPE", "LEVEL"][i // 4], C, y + 0.88, 2.45, 5.25, gap=0.2)
    for n in range(-5, 6):
        angle = math.radians(n * 30)

        def pt(r):
            return x + r * math.sin(angle), y - r * math.cos(angle)

        gold += region(LineString([pt(6.11), pt(7.14 if n in (-5, 0, 5) else 6.84)]).buffer(0.145))
    if i >= 8:
        for dx in (-5.85, 5.85):
            gold += region(box(x + dx - 0.62, y + 4.57, x + dx + 0.62, y + 4.82))
        gold += region(box(x + 5.73, y + 4.08, x + 5.97, y + 5.31))
jack_names = {115: "CLK", 116: "RST"}
for n, label in [(111, "CV"), (121, "TRIG"), (131, "OUT"), (141, "EOR")]:
    jack_names.update({n + i: f"{label} {i + 1}" for i in range(4)})
for n, label in jack_names.items():
    ref = f"J{n}"
    x, y = axes[ref]
    holes.append((ref, x, y, 6.4, 6.4))
    # The 11.5 mm pitch leaves a 2.3 mm band between 9.2 mm plug barrels.
    text = lettering(label, x, y + 6.47, 1.99, 5.3 if " " in label else 3.65, gap=0.19)
    if n >= 131:
        gold += region(box(x - 3.45, y + 4.76, x + 3.45, y + 6.74)) - text
        for radius in (4.72, 5.18):
            gold += region(
                Point(x, y).buffer(radius, quad_segs=48).boundary.buffer(0.11)
                & box(x - 6, y - 4.4, x + 6, y + 4.35)
            )
    else:
        white += text
# Three short voltage traces leave the top rail screws and key openings clear.
for mirror in (-1, 1):
    for n in range(3):
        trace = [(C + mirror * (15 + u / 10), 5 + n * 0.58 + 0.95 * math.sin(u / 24)) for u in range(122)]
        gold += region(LineString(trace).buffer(0.106))
white = repair(white, 150, True)
gold = repair(gold, 150, True)
cu = repair(clean(offset(gold, 145), 190, 200, 160), 156, True)
back = lettering("S7.5.1 / FIT", C, 6.6, 3, 13, gap=0.24)
assert (gold - cu).is_empty()
assert (offset(white, 175) & gold).is_empty()
cuts = [
    LineString([(x - (a - b) / 2, y), (x + (a - b) / 2, y)]).buffer(b / 2, quad_segs=60)
    for _, x, y, a, b in holes
]
cuts.extend(box(x - a / 2, y - b / 2, x + a / 2, y + b / 2) for _, x, y, a, b in windows)
assert len(cuts) == 40 and min(a.distance(b) for i, a in enumerate(cuts) for b in cuts[:i]) >= 1
ok = region(box(0.60, 0.60, W - 0.60, H - 0.60) - unary_union(cuts).buffer(0.55))
for film in (cu, gold, white, back):
    assert (film - ok).is_empty(), (film - ok).bbox()
kicad(
    cu,
    gold,
    white,
    back,
    out=out,
    w=W,
    holes=holes,
    windows=windows,
    title="Rastouille / trial fit",
    hp=16,
    revision="S7.5.1",
)
with (review / "Face-axes.csv").open("w", newline="") as f:
    tab = csv.writer(f, lineterminator="\n")
    tab.writerow(["Ref", "Axis X (mm)", "Axis Y (mm)", "Width (mm)", "Height (mm)", "Type"])
    for kind, rows in [("NPTH", holes), ("Window", windows)]:
        for ref, x, y, a, b in rows:
            tab.writerow([ref, round(x, 5), round(y, 5), a, b, kind])
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#101112"/>'
for layer, color in [
    (cu, "#191b1c"),
    (gold, "#f2c168"),
    (white, "#f7f5eb"),
    (region(unary_union(cuts)), "#71767a"),
]:
    svg += f'<path fill="{color}" fill-rule="evenodd" d="{path(layer)}"/>'
cairosvg.svg2png(bytestring=(svg + "</svg>").encode(), output_width=648, write_to=str(review / "Face.png"))
