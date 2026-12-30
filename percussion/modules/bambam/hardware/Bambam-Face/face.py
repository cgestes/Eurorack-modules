"""BAMBAM 64 HP. One FR4 / ENIG faceplate, with mechanical dimensions in mm."""

from math import cos, sin, radians
from shapely import LineString, Point, box, Polygon
from klayout import db
import csv
from pathlib import Path
import sys

FACE = Path(__file__).resolve().parent
REV = "P1.2"
sys.path.insert(0, str(FACE.parents[4] / "tools"))
from boardkit import panel
from boardkit.artwork import lettering, region, U, font
from boardkit.geometry import separate, offset

WIDTH = 324.82
HEIGHT = 128.5
WINDOW = (5.81, 29.02, 77.09, 82.78)  # 0.6 mm past the active pixels on each side
SLUG = "Bambam"


# Front view, measured right and down from the plate's upper left.
def apertures():
    with (FACE / "Bands.csv").open(newline="") as src:
        for c in csv.DictReader(src):
            for key in ("x", "y", "hole", "cap"):
                c[key] = float(c[key] or 0)
            yield c


parts = {p["ref"]: p for p in apertures()}


def paint():
    face = dict(
        hp=64,
        width=WIDTH,
        height=HEIGHT,
        name="BAMBAM",
        slug=SLUG,
        controls=[p for p in parts.values() if p["hole"]],
    )
    gold, white, metal = db.Region(), db.Region(), db.Region()

    def line(pts, w=0.23, dest=gold):
        dest.insert(region(LineString(pts).buffer(w / 2)))

    def label(text, x, y, height=1.86, limit=15, dest=white):
        # Centre by the actual glyph box, including digits and punctuation.
        t = font("din")
        width = (
            sum(t["hmtx"][t.getBestCmap()[ord(c)]][0] for c in text) * height / t["glyf"]["H"].yMax
        )
        glyph = lettering(
            text,
            x,
            y,
            height * t["head"].unitsPerEm / t["glyf"]["H"].yMax,
            min(width, limit),
            gap=0.19,
        )
        mid = glyph.bbox().center()
        dest.insert(glyph.moved(round(x * U) - mid.x, round(y * U) - mid.y))

    def ring(x, y, r, width=0.25, dest=gold):
        dest.insert(region(Point(x, y).buffer(r) - Point(x, y).buffer(r - width)))

    def rounded(b, r):
        x, y, u, v = b
        return box(x + r, y + r, u - r, v - r).buffer(r)

    def frame(b, r, weight=0.28, dest=gold):
        shape = rounded(b, r)
        dest.insert(region(shape - shape.buffer(-weight)))

    def scale(x, y, accent):
        ink = gold if accent else white

        def at(r, a):
            return x + r * cos(radians(a)), y + r * sin(radians(a))

        line([at(5.96, 135 + i * 3) for i in range(91)], 0.2, ink)
        for i in range(19):
            a = 135 + i * 15
            line(
                [at(5.65, a), at(6.76 if i % 3 == 0 else 6.26, a)],
                0.28 if i % 3 == 0 else 0.19,
                ink,
            )

    label("BAMBAM", WIDTH / 2, 3.55, 3.92, 20)
    for start, end in ((14, 148), (177, 311)):
        for t in range(4):
            line(
                [
                    (
                        start + (end - start) * i / 146,
                        3.48 + 0.55 * (t - 1.5) * cos(i * 0.108 + t * 0.27),
                    )
                    for i in range(147)
                ],
                0.19,
            )
    mark, accent = panel.family_mark(WIDTH)
    white.insert(mark.moved(-114 * U, round(3.35 * U)))
    gold.insert(accent.moved(-114 * U, round(3.35 * U)))
    frame((4.91, 28.12, 77.99, 83.68), 1.9, 0.26)
    for i, name in enumerate(("A  /  PUNCH", "B  /  BASS", "C  /  TEXTURE")):
        x = 95 + i * 41
        field = Polygon(
            [
                (x, 6.6),
                (x + 36.9, 6.6),
                (x + 39.4, 9.1),
                (x + 39.4, 80.3),
                (x + 45.5, 84.6),
                (x + 45.5, 93.25),
                (x + 5, 93.25),
                (x + 5, 84.6),
                (x, 80.3),
            ]
        )
        metal.insert(region(field))
        line(
            [
                (x + 0.4, 9),
                (x + 0.4, 80.1),
                (x + 5.25, 84.35),
                (x + 5.25, 93.05),
                (x + 44.9, 93.05),
            ],
            0.28,
        )
        line(
            [
                (x + 3, 6.8),
                (x + 36.65, 6.8),
                (x + 39, 9.15),
                (x + 39, 80.4),
                (x + 45, 84.6),
                (x + 45, 93.05),
            ],
            0.22,
        )
        label(name, x + 10.3, 9.65, 2.1, 17.4, gold)
        for row in range(4):
            mx, my = x + 19.65, 16.9 + 19.1 * row
            line(
                [
                    (mx + a, my + b)
                    for a, b in [
                        (-3.2, 0),
                        (-2.1, 0),
                        (-1.5, -0.88),
                        (-0.8, 1.08),
                        (0.12, -1.23),
                        (0.86, 0.64),
                        (1.6, 0),
                        (3.2, 0),
                    ]
                ],
                0.25,
            )
    for s, e in ((219.5, 322.5), (220, 322.5)):
        y = 26 if s < 220 else 71.4
        if y == 26:
            line([(s, y), (e, y)], 0.25)
        else:
            line([(s, y), (258, y)], 0.25)
            label("OUTPUT", 271, y, 2, 13, gold)
            line([(284, y), (e, y)], 0.25)
    line([(86, 93.05), (98, 93.05)], 0.25)
    line([(223, 93.05), (323, 93.05)], 0.25)
    label("EDIT", 85.6, 22.2, 1.95, 11, gold)
    for j in range(4):
        x = 10.7 + 20.5 * j
        line([(x, 26.15), (41.45 + (j - 1.5) * 17.5, 27.7)], 0.21)
    # Dual names on the processor shafts follow the two maintained levers.
    names = [
        "PITCH DECAY",
        "DECAY",
        "POSITION",
        "PRE-FOLD",
        "DRIVE",
        "LEVEL",
        "DRY / DIST",
        "FOLD / GRIND",
        "ATTACK",
        "DECAY",
        "POSITION",
        "PRE-FOLD",
        "DRIVE",
        "LEVEL",
        "DRY / DIST",
        "FOLD / GRIND",
        "RING",
        "NOISE",
        "DECAY",
        "PRE-FOLD",
        "DRIVE",
        "LEVEL",
        "DRY / DIST",
        "FOLD / GRIND",
        "FOLD",
        "MOTION / SLOPE",
        "FOCUS / MOTION",
        "BIAS / BITE",
        "DRIVE / HEAT",
        "FOLD LEVEL",
        "SAG",
        "TIME",
        "PUSH",
        "RECTIFY / SPLIT",
        "PEAK / BODY",
        "RES / TEETH",
        "TONE",
        "GRIND LEVEL",
        "WIDTH",
        "FX DETUNE",
        "M1",
        "M2",
        "M3",
        "M4",
        "SUB LEVEL",
    ]
    for i, name in enumerate(names, 1):
        p = parts["RV" + str(i)]
        x, y = p["x"], p["y"]
        scale(x, y, i <= 8 or 17 <= i <= 32 or i >= 41)
        label(name, x, y + 7.82, 1.76 if i <= 40 else 1.94, 14.4 if i < 25 else 14.15)
    for i in range(1, 5):
        p = parts["EN" + str(i)]
        x, y = p["x"], p["y"]
        ring(x, y, 5.92, 0.28, white)
        label(str(i), x, 92.42, 2.25, 4, gold)
    for i in range(1, 19):
        p = parts["SW" + str(i)]
        x, y = p["x"], p["y"]
        text = p["control"].upper()
        if i <= 6:
            # Labels flank the illuminated keys so the legends stay visible while playing.
            label("ON" if i % 2 else "FX", x + (-8.4 if i % 2 else 7.9), y, 1.96, 4.15, white)
        elif i <= 10:
            label(text[-1] if i <= 9 else "VIEW", x, y - 7.22, 1.85, 9)
        elif i == 11:
            label("MONO", x, y - 7.66, 1.84, 10)
        else:
            label(text, x, 120.26, 1.63, 9.2)
        ring(x, y, p["hole"] / 2 + (0.96 if i <= 6 else 0.69), 0.22, gold if i <= 6 else white)
    for j, (top, bottom) in enumerate([("CLASSIC", "FONDERIE"), ("CLASSIC", "SPLIT")]):
        x = 271 + j * 15
        label(top, x, 9.22, 1.62, 12)
        label(bottom, x, 21.21, 1.62, 12)
        label("FOLD" if j == 0 else "GRIND", x + 7.13, 15.2, 1.56, 5.32, gold)
    for j, t in enumerate(("PRE", "POST", "BAND")):
        label(t, 242.32, 10.6 + j * 3.5, 1.61, 6.2, gold if j == 1 else white)
    for i in range(1, 30):
        p = parts["J" + str(i)]
        x, y = p["x"], p["y"]
        out = i >= 16 and p["control"] in ("A OUT", "B OUT", "C OUT", "F OUT", "G OUT", "L/M", "R")
        label(p["control"], x, 95.28 if y < 108 else 121.23, 1.67, 13, gold if out else white)
        if out:
            ring(x, y, 5.36, 0.3)
        else:
            line([(x - 2.1, y - 5.16), (x + 2.1, y - 5.16)], 0.21, white)
    clear = region(rounded(WINDOW, 1))
    for _, x, y, a, b in panel.holes(face):
        clear += region(LineString([(x - (a - b) / 2, y), (x + (a - b) / 2, y)]).buffer(b / 2))
    copper = (metal + gold) - offset(clear, 630)
    ink = white - offset(clear, 290)
    layers = separate((copper, gold, ink))
    rear = lettering("BB64-FP " + REV, 164, 109.25, 3.6, 19, gap=0.3)
    return face, layers, rear


if __name__ == "__main__":
    d, layers, rear = paint()
    panel.write_board(d, layers["Cu"], layers["Mask"], layers["SilkS"], rear, FACE, REV)
    board = FACE / (SLUG + "-panel.kicad_pcb")
    # Boardkit drills the circular apertures. Mill the LCD opening with R1 corners.
    coords = (
        box(WINDOW[0] + 1, WINDOW[1] + 1, WINDOW[2] - 1, WINDOW[3] - 1)
        .buffer(1, quad_segs=12)
        .exterior.coords
    )
    edges = [
        f'(gr_line(start {50 + x:.4f} {50 + y:.4f})(end {50 + u:.4f} {50 + v:.4f})(stroke(width .05)(type default))(layer "Edge.Cuts"))'
        for (x, y), (u, v) in zip(coords, coords[1:])
    ]
    board.write_text(board.read_text().rstrip()[:-1] + "\n".join(edges) + ")\n")
