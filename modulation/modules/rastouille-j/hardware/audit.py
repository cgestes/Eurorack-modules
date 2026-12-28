"""Validate the harness and passive network from the exported KiCad netlists.
Separately read the plotted mechanical features, KLayout artwork and drills.
"""

import csv, math, json, sys, warnings
from collections import Counter
import xml.etree.ElementTree as ET
from pathlib import Path
from gerbonara import GerberFile, ExcellonFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM
from klayout import db
import face  # Puts tools/ on the path.
from boardkit.geometry import defects


def read(name):
    schema = ET.parse("tmp/" + name + ".xml")
    return (
        {
            (node.get("ref"), node.get("pin")): net.get("name")
            for net in schema.findall("nets/net")
            for node in net.findall("node")
        },
        {c.get("ref"): c.findtext("value") for c in schema.findall("components/comp")},
    )


J, j = read("J")
C, core = read("Core")
assert core["R1"] == "68R" and C["R1", "1"] == "3V3" and C["R1", "2"] == "REF3"
assert core["U2"] == "LM4040A30IDBZR"
assert j["J201"] == core["J6"] == "BM14B-SRSS-TB"
assert len(j) == 15
src = Path("../../rastouille/hardware/Rastouille-Core/Rastouille-Core.kicad_pcb")
if src.exists():
    assert (
        src.read_bytes().replace(b'"330R"', b'"68R"')
        == Path("host-68R/Rastouille-Core/Rastouille-Core.kicad_pcb").read_bytes()
    )
want = "REF3 MOD1 MOD2 MOD3 MOD4 GND XD5 BIAS_X XD6 GND CV5 GND CV6 GND".split()
assert list(csv.reader(open("Harness.csv")))[1:] == [
    ["J6", "J201", str(i), v] for i, v in enumerate(want, 1)
]
for pin, name in list(enumerate(want, 1)) + [("MP", "GND")]:
    assert C["J6", str(pin)] == J["J201", str(pin)] == name


def group(ref, *pins):
    assert [J[ref, str(i + 1)] for i in range(len(pins))] == list(pins), ref


for i in range(3):
    group(f"J{204 + i}", "REF3", f"MOD{i + 1}", "GND")
group("J207", "/FEED", "MOD4")
group("R207", "REF3", "/FEED")
group("R208", "MOD4", "GND")
for i in range(2):
    ref = f"J{202 + i}"
    assert J[ref, "S"] == "GND"
    group(f"R{201 + i}", J[ref, "T"], f"CV{i + 5}")
    group(f"R{203 + i}", J[ref, "TN"], f"XD{i + 5}")
    group(f"R{205 + i}", f"XD{i + 5}", "BIAS_X")
assert len(set(J.values())) == 16
assert [j[f"R{201 + i}"] for i in range(8)] == ["2k21  0.1%"] * 2 + ["390k"] * 2 + ["1M2"] * 2 + [
    "22k",
    "47k",
]
print("Pinout, jack normal contacts, MOD4 divider, R1 and both ends of all 14 conductors verified")
P = Path("tmp/plots/Rastouille-J-Face")
E = Path("tmp/plots/Rastouille-J")


def read_film(directory, ext):
    return GerberFile.open(next(directory.glob("*." + ext))).objects


def drills(directory, kind):
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=".*G90 header statement found after end of header.*",
            category=SyntaxWarning,
        )
        file = ExcellonFile.open(next(directory.glob("*-" + kind + ".drl")))
    origin = 50 if directory == P else 80
    found = []
    for o in file.objects:
        assert o.unit == MM and isinstance(o, (go.Flash, go.Line))
        dia = o.aperture.diameter
        if isinstance(o, go.Line):
            assert o.y1 == o.y2
            x, y, a = (o.x1 + o.x2) / 2, o.y1, abs(o.x1 - o.x2) + dia
        else:
            x, y, a = o.x, o.y, dia
        found.append(tuple(round(i, 4) for i in (x - origin, -y - origin, a, dia)))
    return Counter(found)


for d, width, height in ((P, 60.6, 128.5), (E, 58, 32)):
    origin = 50 if d == P else 80

    def point(x, y):
        return round(x - origin, 4), round(-y - origin, 4)

    outline = read_film(d, "gm1")
    lines = []
    arcs = []
    for obj in outline:
        assert obj.unit == MM
        a, b = point(obj.x1, obj.y1), point(obj.x2, obj.y2)
        if isinstance(obj, go.Line):
            lines.append(tuple(sorted([a, b])))
        else:
            assert isinstance(obj, go.Arc) and obj.clockwise
            assert point(obj.x1 + obj.cx, obj.y1 + obj.cy) == (30.3, 54)
            arcs.append((a, b))
    corners = [(0, 0), (width, 0), (width, height), (0, height)]
    assert Counter(lines) == Counter(
        tuple(sorted((corners[i], corners[(i + 1) % 4]))) for i in range(4)
    )
    assert sorted(arcs) == ([((9.8, 54), (50.8, 54)), ((50.8, 54), (9.8, 54))] if d == P else [])
    for ext in ["gtl", "gbl", "gto", "gbo", "gts", "gbs"]:
        objects = read_film(d, ext)
        if not (d == P and ext == "gbl"):
            assert len(objects), ext
        else:
            assert not objects
np = drills(P, "NPTH")
assert np == Counter((x, y, a, b) for _, x, y, a, b in face.holes)
assert not drills(P, "PTH")
m3_seats = {(x, y) for x in (7.5, round(7.5 + 9 * 5.08, 2)) for y in (3, 125.5)}
assert all(np[x, y, 5, 3.25] == 1 for x, y in m3_seats)
jn = drills(E, "NPTH")
assert jn == Counter(
    [(x, 15, 3, 3) for x in (10, 48)]
    + [
        (x, y, 1.35, 1.35)
        for x, y in [(3, 4.2), (12.4, 2.1), (21.125, 2.1), (31.4, 4.2), (39.9, 4.2)]
    ]
)
assert all(np[round(x + 1.3, 2), y + 86, 6.4, 6.4] == 1 for x, y, a, b in jn if a == 3)
jp = drills(E, "PTH")
board = json.loads(Path("review/route.json").read_text())
assert jp == Counter(
    [(x, y, 0.3, 0.3) for x, y in board["ground_vias_mm"]]
    + [(x, y, 2.1, 1) for x in (10, 48) for y in (8.52, 11.62, 19.92)]
    + [
        (x, 4.2, 1, 1)
        for x in (5.46, 8, 10.54, 14.21, 16.75, 19.29, 22.96, 25.5, 28.04, 34.5, 37.04)
    ]
)
cu, gold, white, rear = face.layers()
plotted = {}
result = {}
for ext, ref, limit in [
    ("gtl", cu, 153),
    ("gts", gold, 102),
    ("gto", white, 127),
    ("gbo", rear.transformed(db.Trans(db.Trans.M90, 60600, 0)), 127),
]:
    film = db.Region()
    flashes = Counter()
    for obj in read_film(P, ext):
        assert obj.unit == MM
        if isinstance(obj, go.Flash):
            assert (obj.polarity_dark and ext == "gts") or (
                not obj.polarity_dark and ext in ["gto", "gbo"]
            )
            (x0, y0), (x1, y1) = obj.bounding_box()
            flashes[tuple(round(q, 4) for q in (obj.x - 50, -obj.y - 50, x1 - x0, y1 - y0))] += 1
            if not obj.polarity_dark:
                assert (
                    film
                    & db.Region(
                        db.Box(
                            round((x0 - 50) * 1000),
                            round((-y1 - 50) * 1000),
                            round((x1 - 50) * 1000),
                            round((-y0 - 50) * 1000),
                        )
                    )
                ).is_empty()
            continue
        assert isinstance(obj, go.Region) and not any(obj.arc_centers)
        poly = db.Polygon(
            [db.Point(round((x - 50) * 1000), round((-y - 50) * 1000)) for x, y in obj.outline]
        )
        if obj.polarity_dark:
            film.insert(poly)
        else:
            film -= db.Region(poly)
    assert flashes == (Counter() if ext == "gtl" else np)
    film = film.merged()
    difference = (ref ^ film).area() / max(1, ref.area())
    assert difference < 0.001, (ext, difference)
    assert defects(film, limit).is_empty(), ext
    plotted[ext] = film
    result[ext] = {"geometry_check_um": limit, "relative_difference": difference}
assert (plotted["gts"] - plotted["gtl"]).is_empty()


def check_mark(width, plotted):
    """Check all twelve glyphs and the three dots, dogleg and open terminal."""
    band = db.Region(db.Box(0, 118600, round(width * 1000), 122900))
    mark, accent = face.family_mark(width)
    letters = plotted["gto"] & band
    gold = plotted["gts"] & band
    assert (letters ^ face.repair(mark, 150)).area() < 1000
    assert (gold ^ face.repair(accent, 150)).area() < 1000
    assert (gold - plotted["gtl"]).is_empty()
    # The last shape is a continuous trace terminating in an annular pad.
    parts = sorted(gold.each_merged(), key=lambda p: p.bbox().left)
    assert [p.holes() for p in parts] == [0, 0, 0, 1]
    opening = db.Polygon(list(parts[-1].each_point_hole(0))).bbox()
    assert opening.center() == db.Point(round((width / 2 + 12.85) * 1000), 119540)
    assert min(opening.width(), opening.height()) >= 680
    glyphs = sorted(letters.each_merged(), key=lambda p: p.bbox().left)
    assert [g.holes() for g in glyphs] == [int(c in "ODAR") for c in "MODUL.ARCORE"]
    gap = min(b.bbox().left - a.bbox().right for a, b in zip(glyphs, glyphs[1:]))
    assert gap >= 200
    return dict(
        glyphs=len(glyphs),
        gold_dots=len(parts) - 1,
        min_gap_um=gap,
        trace_opening_um=opening.width(),
    )


mark = check_mark(60.6, plotted)
report = {
    "stack": "J1.0 / S7.5 Core 68R",
    "conductors_checked": 14,
    "panel_mm": [60.6, 128.5],
    "face_npth": sum(np.values()),
    "routed_bore_mm": 41,
    "fixed_M3_grid": sorted(m3_seats),
    "aligned_jacks": 2,
    "pcb_mm": [58, 32],
    "pcb_plated_holes_and_slots": sum(jp.values()),
    "pcb_npth": sum(jn.values()),
    "artwork": result,
    "family_mark": mark,
}
Path("review/plots.json").write_text(json.dumps(report, indent=2) + "\n")
print(
    "Both profiles, routed 41 mm cutout, all PTHs and NPTHs, panel films, mark and jack registration passed"
)
