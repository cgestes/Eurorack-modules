"""Generate the three Doseur front panels and a rack preview from Panel-map.csv.

Use the panel environment described in NLC/BUILD.md. See docs/panels/PREPARATION.md
for the KiCad footprint check and Gerber export.
"""

import argparse
import csv
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import cairosvg
from boardkit import panel
from boardkit.artwork import U, lettering, region
from boardkit.drawing import Drawing, label_boxes, steps
from boardkit.geometry import clean, defects, offset, repair
from klayout import db
from projects import PRODUCTS
from shapely import LineString, Point, Polygon, box
from shapely.ops import unary_union

H = 128.5
ROWS = [18 + 16 * i for i in range(6)]

FAMILY = {
    "B-CV": ("doseur-cv", "DOSEUR CV", 40.32),
    "B-MIX": ("doseur", "DOSEUR", 50.48),
    "B-SEND": ("doseur-send", "DOSEUR SEND", 70.8),
}
HOLE = {"pot": 7.2, "jack": 6.4, "switch": 5.2, "led": 2.5}


def controls(module):
    out = []
    with (ROOT / "mixers/shared/circuits/Panel-map.csv").open() as f:
        for r in csv.DictReader(f):
            if r["module"] != module:
                continue
            ref = r["symbol_refs"].split()[0]
            kind = {"RV": "pot", "SW": "switch", "J": "jack", "D": "led"}[ref.rstrip("0123456789")]
            out.append(
                dict(
                    ref=ref,
                    hole=HOLE[kind],
                    id=r["panel_id"],
                    kind=kind,
                    x=float(r["x_mm"]),
                    y=float(r["y_mm"]),
                )
            )
    return out


def stroke(points, width=0.24):
    return region(LineString(points).buffer(width / 2))


def arc(x, y, radius, start, end, width=0.24):
    return stroke(
        [
            (x + radius * math.cos(t), y + radius * math.sin(t))
            for t in steps(
                math.radians(start), math.radians(end), max(10, round((end - start) / 3))
            )
        ],
        width,
    )


def dial(module, x, y):
    """The right-hand scale fits the 5.88 mm from LEVEL to the finished edge."""
    r = {"B-MIX": 5.11, "B-CV": 5.88, "B-SEND": 6.24}[module]
    gold = arc(x, y, r, 128, 412, 0.24)
    for angle in range(130, 271 if module == "B-SEND" else 411, 20):
        t = math.radians(angle)
        depth = 0.44 if angle in (130, 270, 410) else 0.31
        gold += stroke([(x + s * math.cos(t), y + s * math.sin(t)) for s in (r - depth, r)], 0.22)
    if module == "B-CV":
        gold += region(Polygon([(x - 0.50, y - 6.78), (x + 0.50, y - 6.78), (x, y - 6.02)]))
    if module == "B-SEND":
        gold += arc(x, y, r - 0.8, 274, 410, 0.20)
        for angle in range(274, 411, 8):
            a, b = math.radians(angle), math.radians(angle + 3)
            gold += stroke(
                [
                    (x + (r - 0.80) * math.cos(a), y + (r - 0.8) * math.sin(a)),
                    (x + r * math.cos(b), y + r * math.sin(b)),
                ],
                0.20,
            )
    return gold


def ribbon(p, x0, x1, y, count, amplitude, period, phase, pitch=0.49):
    """Draw parallel strands, keeping a clear gap at the steepest parts of the wave."""
    spine = [
        (x, y + amplitude * math.sin(2 * math.pi * (x - x0) / period + phase))
        for x in steps(x0, x1, 1 + round((x1 - x0) * 4))
    ]
    # Let the wave run in front of vertical rails with a black gap either side.
    half = (count - 1) * pitch / 2
    p.cover(
        Polygon([(x, a - half) for x, a in spine] + [(x, a + half) for x, a in reversed(spine)]),
        0.48,
    )
    for j in range(count):
        color = "white" if j == count - 2 or (count >= 6 and j == count - 3) else "gold"
        p.line([(x, a - half + j * pitch) for x, a in spine], 0.205, color)


def balance(p):
    """Tilting waves occupy the space between the pairs of CV inputs."""
    for i, y in enumerate(ROWS[:-1]):
        ribbon(p, 13.3, 38.9, y + 7.98, 7, 0.81, 26.8, i * 1.14)
    for x in (6.76, 23.15, 34.1):
        p.line([(x, 108.1), (x, 109.0), (x + 1, 110.0)], 0.23)
        p.solid(Point(x, 108.1).buffer(0.37))
    p.line([(7.76, 110), (37.5, 110)], 0.23)
    ribbon(p, 2, 38.2, 116.6, 4, 0.40, 24, 1.3)


def pour(p):
    """Each stereo pair is a different bottle, with the toggle as its stopper."""
    for n, y in enumerate(ROWS):
        r = (1.95, 4.2, 3.0)[n % 3]
        left = 1.05
        top = 5.96
        heel = [
            (left + r - r * math.cos(t), top - r + r * math.sin(t))
            for t in steps(0, math.pi / 2, 24)
        ]
        shoulder = [(17.57 + 6.6 * t, top - 3.1 * t * t * (3 - 2 * t)) for t in steps(0, 1, 44)]
        # Vary the length of the inner contour with the bottle shape.
        inset = [(left + r, top)] if n % 3 == 1 else []
        for sign in (-1, 1):
            p.line([(x, y + sign * dy) for x, dy in heel + shoulder], 0.29)
            p.line([(x, y + sign * (dy - 0.65)) for x, dy in inset + shoulder], 0.205)
            if not inset:
                p.line([(3.95, y + sign * 5.31), (8.3, y + sign * 5.31)], 0.205)
        p.line([(left, y - top + r), (left, y + top - r)], 0.29)
        # A small label on every bottle, all different.
        cx, cy = 11.66, y - 3.65
        mark = [
            [[(cx - 1.9 + i * 0.95, cy + 0.9), (cx - 1.9 + i * 0.95, cy - 0.9)] for i in range(5)],
            [
                [(cx - 2.2 + i * 1.1, cy + (0.55 if i % 2 else -0.75) + k * 0.7) for i in range(5)]
                for k in range(2)
            ],
            [
                [
                    (cx - 2.1 + k * 0.6, cy - 0.85 + k * 0.8),
                    (cx + 2.1 - k * 0.6, cy - 0.85 + k * 0.8),
                ]
                for k in range(3)
            ],
            [[(cx + 2.1, cy), (cx, cy - 1), (cx - 2.1, cy), (cx, cy + 0.9), (cx + 2.1, cy)]],
            [
                [
                    (cx - 2.2 + i * 4.4 / 30, cy - 0.45 + k * 0.75 + 0.3 * math.sin(i * 0.63))
                    for i in range(31)
                ]
                for k in range(2)
            ],
            [[(cx - 2 + i * 1.5, cy + 0.85), (cx - 1 + i * 1.5, cy - 0.85)] for i in range(3)],
        ][n]
        for line in mark:
            p.line(line, 0.26)
        # Six curved takeoffs feed a common set of falling lines.
        x = 38.35 - 0.59 * n
        bend = min(1.6, x - 33.6)
        turn = [
            (x - bend + bend * math.sin(t), y + bend - bend * math.cos(t))
            for t in steps(0, math.pi / 2, 14)
        ]
        r = 1.0 + 0.59 * (5 - n)
        bottom = [
            (x - r + r * math.cos(t), 100.4 + r * math.sin(t)) for t in steps(0, math.pi / 2, 18)
        ]
        p.line([(33.35, y)] + turn + bottom + [(34.1 - 0.58 * (5 - n), 100.4 + r)], 0.23)


def taps(p):
    """Three send strips, with flowing bands crossing the bus rails."""
    for x in (24, 46.8):
        p.line([(x, 12), (x, 103.3)], 0.23)
        for y in ROWS:
            p.line([(x - 4.1, y), (x + 4.1, y)], 0.25)
            p.solid(Point(x, y).buffer(0.5))
    for sign in (-1, 1):
        x = 35.4 + sign * 33.8
        p.line([(x - sign * 2.7, 11.9), (x, 11.9), (x, 14.4)], 0.25)
        for y in ROWS:
            p.line([(x, y + 3.6), (x, y + 12.4 if y < 98 else 103.45)], 0.25)
    for i, y in enumerate(ROWS[:-1]):
        ribbon(p, 1.6, 69.2, y + 7.70, 5, 0.88, 22.80, 0.15 * (i - 2), pitch=0.46)


ART = {"B-MIX": pour, "B-SEND": taps, "B-CV": balance}


def legends(module, items, w):
    white, gold = db.Region(), db.Region()
    _, name, _ = FAMILY[module]

    def say(t, x, y, size=2.1, width=None):
        return lettering(t, x, y, size, width or max(1.3, len(t) * 1.12 * size / 2.1), gap=0.18)

    title_width = {"B-CV": 19.2, "B-MIX": 16.4, "B-SEND": 30}[module]
    white += lettering(name, w / 2, 6.55, 4.9, title_width)
    mark, accent = panel.family_mark(w)
    white += mark
    gold += accent

    if module == "B-MIX":
        for t, x in (("L/M", 5.75), ("R", 17.57), ("ON", 28.05), ("LEVEL", 44.6)):
            white += say(t, x, 11.15)
        white += say("TEMP", 28.05, 25.5, 1.9)
        for n, y in enumerate(ROWS, 1):
            white += say(str(n), 11.66, y + 5.48, 2.65, 1.12 if n == 1 else 1.58)
        # Pair the volume and jack visually even when the jack holds a plug.
        x = next(k["x"] for k in items if k["id"] == "phones")
        white += region(
            LineString(
                [
                    (x + 1.55 * math.cos(a), 106.3 - 1.55 * math.sin(a))
                    for a in steps(0, math.pi, 26)
                ]
            ).buffer(0.18)
        )
        for dx in (-1.35, 1.35):
            white += region(box(x + dx - 0.24, 106.25, x + dx + 0.24, 107.12).buffer(0.12))
    elif module == "B-SEND":
        for t, x in zip("ABC", (12.6, 35.4, 58.2)):
            white += say(t, x, 11.25, 2.7, 2)
            white += say(t, x, 107.0, 2.7, 2)
            for sign in (-1, 1):
                gold += stroke([(x + sign * 1.9, 10.36), (x + sign * 6.2, 10.36)])
        for n, y in enumerate(ROWS, 1):
            white += say(str(n), 3.1, y + 1.1, 3.0, 1.2 if n == 1 else 1.7)
    else:
        for t, x in (("BAL", 6.76), ("BAL CV", 23.15), ("VCA CV", 34.1)):
            white += say(t, x, 10.96)
        for n, y in enumerate(ROWS, 1):
            white += say(str(n), 15.4, y + 1.1, 3.0, 1.2 if n == 1 else 1.7)
            white += say("L", 2.5, y + 7.3, 1.9) + say("R", 11.0, y + 7.3, 1.9)
        white += (
            say("-", 21.6, 106.4, 2.3, 1.5)
            + say("+", 24.7, 106.4, 2.3, 1.5)
            + say("+", 34.1, 106.4, 2.3, 1.5)
        )
        white += say("TO DOSEUR", 18.4, 114.0, 2.6, 14)
        for line in ([(27.6, 113.1), (37.6, 113.1)], [(36.4, 112.0), (37.6, 113.1), (36.4, 114.2)]):
            gold += region(LineString(line).buffer(0.17))
    for k in items:
        x, y = k["x"], k["y"]
        if k["kind"] == "pot":
            gold += dial(module, x, y)
        elif k["kind"] == "led":
            gold += region(Point(x, y).buffer(1.85).boundary.buffer(0.12))
        elif k["kind"] == "switch":
            gold += region(Point(x, y).buffer(4.58).boundary.buffer(0.12))
            gold += region(Polygon([(x - 0.63, y + 5.01), (x + 0.63, y + 5.01), (x, y + 5.65)]))
        elif k["kind"] == "jack":
            if module == "B-CV":
                gold += arc(x, y, 4.76, 208, 332) + arc(x, y, 4.76, 28, 152)
            elif k["id"].startswith(("main", "out", "hpjack")):
                # Reverse type in the mask opening stays visible above a patched output.
                phones = k["id"] == "hpjack"
                label, width, letter_width = (
                    ("PHONES", 9.65, 8.35) if phones else (k["id"][-1], 3.8, 1.55)
                )
                tab = region(box(x - width / 2, 104.82, x + width / 2, 107.30))
                # Repair the letters before subtraction so the diagonal in N stays joined.
                glyphs = lettering(label, x, 106.91, 2.38, letter_width, gap=0.21)
                gold += tab - repair(glyphs, 150)
                outer = 5.13 if phones else 4.98
                gold += arc(x, y, outer, 0, 360)
                gold += arc(x, y, outer - 0.46, 0, 360, 0.20)

    return white, gold


def knob(module):
    return 4.5 if module == "B-MIX" else 5.0


def design(module):
    slug, name, w = FAMILY[module]
    return dict(
        name=name, slug=slug, width=w, height=H, hp=round(w / 5.08), controls=controls(module)
    )


def artwork(module, d):
    items, w = d["controls"], d["width"]
    white, marks = legends(module, items, w)
    drills = [
        LineString([(x - (a - b) / 2, y), (x + (a - b) / 2, y)]).buffer(b / 2 + 0.55, quad_segs=48)
        for _, x, y, a, b in panel.holes(d)
    ]
    allowed = region(box(0.6, 0.6, w - 0.6, H - 0.6).difference(unary_union(drills)))
    assert (white - allowed).is_empty(), module
    white = repair(white, 150)
    # Check assembled legends against the same visible hardware as the preview.
    for k in items:
        radius = {
            "pot": knob(module),
            "jack": 5 if k["id"] == "hpjack" else 4.3,
            "switch": 4.2,
            "led": 1.25,
        }[k["kind"]]
        circle = region(Point(k["x"], k["y"]).buffer(radius))
        assert (white & circle).is_empty(), (module, k["ref"], "hidden legend")
    for ref, x, y, *_ in panel.holes(d):
        if ref == "rail":
            assert ((white | marks) & region(Point(x, y).buffer(3.0))).is_empty(), (module, x, y)

    bodies = []
    gold = repair((marks & allowed) - offset(white, 200), 150)

    p = Drawing()
    ART[module](p)
    # The knob scale stays clear where the art runs right up to it.
    scale = {"B-MIX": 0.7, "B-SEND": 1.15, "B-CV": 0.95}[module]
    for k in items:
        r = {"pot": knob(module) + scale, "jack": 4.47, "switch": 4.6, "led": 2.35}[k["kind"]]
        bodies.append(Point(k["x"], k["y"]).buffer(r, quad_segs=32))
    field = region(box(0.75, 9.6, w - 0.75, 118.3).difference(unary_union(bodies))) & allowed
    field = field - label_boxes(white, 600) - offset(gold, 290)
    shapes = [
        Polygon(
            [(q.x / U, q.y / U) for q in s.each_point_hull()],
            [[(q.x / U, q.y / U) for q in s.each_point_hole(i)] for i in range(s.holes())],
        )
        for s in field.each_merged()
    ]
    inks = p.regions(unary_union(shapes))
    white = repair(white | clean(inks["white"], 165, 165, 150), 150)
    art = clean(inks["gold"], 170, 170, 153).merged()
    art = art.with_area(0, round(0.25 * U * U), True)
    for gap in (195, 220, 280):
        total = repair((gold | art) - offset(white, gap), 150)
        if white.separation_check(total, 150).is_empty():
            break
    else:
        raise ValueError("Artwork crosses the legend clearance")
    source = (offset(total, 110) | total) & allowed
    try:
        copper = repair(source, 153) | total
    except ValueError:
        copper = clean(source, 170, 220, 153) | total
    copper &= offset(allowed, 40)
    assert (total - copper).area() < 1000, module
    for layer, r, minimum in (("copper", copper, 153), ("gold", total, 150), ("white", white, 150)):
        errors = defects(r, minimum)
        assert errors.is_empty(), (module, layer, errors.count())
    return copper, total, white


def hardware(module, d):
    s = []
    for _, x, y, *_ in panel.rack_mounts(d["hp"], d["width"]):
        s.append(
            f'<g transform="translate({x} {y})"><circle r="2.5" fill="url(#steel)" stroke="#8d938f" stroke-width=".1"/><path d="M-1.25 0H1.25M0-1.25V1.25" stroke="#3d4341" stroke-width=".66"/></g>'
        )
    hexagon = " ".join(
        f"{4.3 * math.cos((a + 0.5) * math.pi / 3):.3f},{4.3 * math.sin((a + 0.5) * math.pi / 3):.3f}"
        for a in range(6)
    )
    for k in d["controls"]:
        s.append(f'<g transform="translate({k["x"]} {k["y"]})">')
        if k["kind"] == "pot":
            angle = 0 if module == "B-CV" else (int(k["ref"][2:]) * 47 % 200) - 100
            s.append(
                f'<g transform="rotate({angle}) scale({knob(module) / 6})"><use href="#cap" xlink:href="#cap"/></g>'
            )
        elif k["kind"] == "jack":
            scale = 5 / 4.3 if k["id"] == "hpjack" else 1
            s.append(
                f'<polygon transform="scale({scale})" points="{hexagon}" fill="url(#steel)" stroke="#686b67" stroke-width=".12"/>'
                '<circle r="3.45" fill="#dbdbd1" stroke="#333631" stroke-width=".20"/>'
                '<circle r="2.94" fill="#535651" stroke="#fefdf5" stroke-width=".15"/>'
                '<circle r="2.38" fill="#080909" stroke="#1b1e19" stroke-width=".34"/>'
                '<path d="M-1.42 1.68 Q0 2.7 1.42 1.68" fill="none" stroke="#474842" stroke-width=".13"/>'
            )
        elif k["kind"] == "switch":
            tip = 0 if k["id"] in ("mode3", "mode5") else -3.88
            s.append(
                f'<polygon transform="scale(.97)" points="{hexagon}" fill="url(#steel)" stroke="#626763" stroke-width=".12"/>'
                '<circle r="2.6" fill="#82877d" stroke="#343734" stroke-width=".25"/>'
                '<circle r="2.15" fill="#191b18" stroke="#aaa99e" stroke-width=".15"/>'
                f'<path d="M-1.14 0L-1.4 {tip} H1.4 L1.14 0Q0 1.9 -1.14 0" fill="url(#lever)"/>'
                f'<circle cy="{tip}" r="1.40" fill="url(#steel)" stroke="#696f6a" stroke-width=".15"/>'
            )
        else:
            muted = k["id"] in ("sig3", "sig5")
            s.append(
                f'<circle r="1.25" fill="url(#{"red" if muted else "green"})" stroke="#f5ddd0" stroke-width=".09"/><circle cx="-.36" cy="-.4" r=".26" fill="#fff" fill-opacity=".75"/>'
            )
        s.append("</g>")
    return "".join(s)


DEFS = """<defs>
<linearGradient id="lever"><stop stop-color="#656862"/><stop offset=".36" stop-color="#eeeee4"/><stop offset="1" stop-color="#747871"/></linearGradient>
<g id="cap">
<circle r="5.9" fill="url(#knob)" stroke="#60625d" stroke-width=".16"/>
<circle r="5.53" stroke="#555854" stroke-dasharray=".16 .805" stroke-width=".46" fill="none"/>
<circle r="5.05" fill="#1c1e1e" stroke="#474c45" stroke-width=".16"/>
<circle r="4.48" fill="#2b2e2f" stroke="#101210" stroke-width=".2"/>
<path d="M0 -5.57 V-2.96" stroke="#f8f6ea" stroke-width=".46" stroke-linecap="round"/>
</g><radialGradient id="knob" cx=".42" cy=".34" r=".66"><stop stop-color="#343938"/><stop offset=".6" stop-color="#191c1c"/><stop offset="1" stop-color="#0b0c0c"/></radialGradient>
<linearGradient id="steel" x2="1" y2="1"><stop stop-color="#eeeee5"/><stop offset=".26" stop-color="#838881"/><stop offset=".56" stop-color="#e4e6df"/><stop offset=".80" stop-color="#767a71"/><stop offset="1" stop-color="#bebfb6"/></linearGradient>
<radialGradient id="red" cx=".4" cy=".36" r=".7"><stop stop-color="#ff7a58"/><stop offset="1" stop-color="#a81f12"/></radialGradient>
<radialGradient id="green" cx=".4" cy=".36" r=".7"><stop stop-color="#7dffb2"/><stop offset="1" stop-color="#17a45c"/></radialGradient></defs>"""


def rack(folder, fab=False):
    folder.mkdir(parents=True, exist_ok=True)
    views = {"Assembled": [], "Bare": []}
    left = 0
    for module, (slug, _, w) in FAMILY.items():
        d = design(module)
        layers = artwork(module, d)
        base = panel.face_svg(d, *layers)
        if fab:
            from panel_fab import export

            export(PRODUCTS[module], d, layers, "P5.1" if module == "B-MIX" else "P2")
        else:
            # Keep the individual assembled drawings available for layout studies.
            single = (
                f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}mm" height="{H}mm" viewBox="0 0 {w} {H}">'
                f"{DEFS}{base}{hardware(module, d)}</svg>"
            )
            (folder / f"{slug}-lines.svg").write_text(single)
            cairosvg.svg2png(
                bytestring=single.encode(),
                write_to=str(folder / f"{slug}-lines.png"),
                output_height=1542,
            )
        for name, drawings in views.items():
            overlay = hardware(module, d) if name == "Assembled" else ""
            drawings.append(f'<g transform="translate({left} 0)">{base}{overlay}</g>')
        left += w + 0.7
        print(slug, len(d["controls"]), "apertures", flush=True)
    width = left - 0.7
    for name, drawings in views.items():
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}mm" height="{H}mm" viewBox="0 0 {width} {H}">'
            f'{DEFS}<rect width="{width}" height="{H}" fill="#323436"/>{"".join(drawings)}</svg>'
        )
        if name == "Bare":
            (folder / f"{name}.svg").write_text(svg)
        cairosvg.svg2png(
            bytestring=svg.encode(), write_to=str(folder / f"{name}.png"), output_height=1542
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Output directory for rack previews")
    parser.add_argument(
        "--fab",
        metavar="KICAD_PYTHON",
        help="Check Face hardware, update fit sheet and write each FrontPanel project and upload ZIP",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    if args.fab:
        subprocess.run([args.fab, Path(__file__).with_name("generate_fit.py")], check=True)
    rack(args.folder.resolve(), bool(args.fab))
