"""Check the 64 HP front against KiCad's actual outline, drill and artwork plots."""

import hashlib
import itertools
import json
import math
import warnings
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import Counter

from gerbonara import GerberFile, ExcellonFile
from gerbonara.graphic_objects import Flash, Line, Region
from shapely import Point, Polygon, box, LineString, union_all
from shapely.ops import polygonize
from face import FACE, HEIGHT, WIDTH, WINDOW, REV, parts

if not __debug__:
    raise RuntimeError("Run fit checks with assertions enabled")

PLATE = FACE / "Bambam-panel.kicad_pcb"
CHECKS = FACE / "fit-checks.json"
BODY = (3.0, 26.5, 79.9, 90.4)
PIXELS = (6.41, 29.62, 76.49, 82.18)
RAILS = (9.25, 119.25)


def run(*args):
    subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.PIPE)


def xy(x, y):
    # KiCad drawing origin at (50,50). All drawings here use a front top-left datum.
    return round(x - 50, 6), round(-y - 50, 6)


def read_plots(folder):
    run("pcb", "drc", "--exit-code-violations", "-o", folder / "drc.txt", PLATE)
    run("pcb", "export", "drill", "-o", str(folder) + "/", PLATE)
    run(
        "pcb",
        "export",
        "gerbers",
        "--no-protel-ext",
        "--layers",
        "Edge.Cuts,F.Cu,F.Mask,F.Silkscreen,B.Silkscreen",
        "-o",
        str(folder) + "/",
        PLATE,
    )

    def objects(layer):
        return GerberFile.open(folder / f"Bambam-panel-{layer}.gbr").objects

    edges = objects("Edge_Cuts")
    assert all(isinstance(o, Line) for o in edges)
    lines = [LineString([xy(o.x1, o.y1), xy(o.x2, o.y2)]) for o in edges]
    plate, window = sorted(polygonize(lines), key=lambda p: -p.area)
    assert plate.is_valid and len(plate.interiors) == 1 and window.is_valid
    assert plate.bounds == (0, 0, 324.82, 128.5) and plate.envelope.equals(Polygon(plate.exterior))
    assert window.bounds == WINDOW and window.contains(box(*PIXELS))
    assert all(math.isclose(abs(x - y), 0.60, abs_tol=1e-6) for x, y in zip(WINDOW, PIXELS))
    assert abs(window.area - ((71.28 * 53.76) - (4 - math.pi))) < 0.01

    holes = []
    slots = []
    with warnings.catch_warnings():
        # KiCad emits the absolute-coordinate command just after the header.
        warnings.filterwarnings(
            "ignore",
            message=r".*G90 header statement found after end of header",
            category=SyntaxWarning,
        )
        drill = ExcellonFile.open(folder / "Bambam-panel.drl")
    for o in drill.objects:
        d = round(o.aperture.diameter, 4)
        if isinstance(o, Flash):
            holes.append((*xy(o.x, o.y), d))
        else:
            assert isinstance(o, Line)
            x, y = xy(o.x1, o.y1)
            u, v = xy(o.x2, o.y2)
            assert y == v and round(abs(x - u) + d, 3) == 5 and d == 3.25
            slots.append((round((x + u) / 2, 3), y))
    assert len(holes) == len(parts) == 117
    assert sorted(holes) == sorted((p["x"], p["y"], p["hole"]) for p in parts.values())
    assert len(slots) == 4
    for goal in itertools.product((7.5, 7.5 + 61 * 5.08), (3, 125.5)):
        assert min(math.dist(goal, p) for p in slots) < 0.06
    layers = {}
    for layer in ("F_Cu", "F_Mask", "F_Silkscreen", "B_Silkscreen"):
        objects_on_layer = objects(layer)
        assert all(o.polarity_dark and isinstance(o, (Region, Flash)) for o in objects_on_layer)
        layers[layer] = [
            [xy(*pt) for pt in o.outline] for o in objects_on_layer if isinstance(o, Region)
        ]
        assert layers[layer]
    return window, sorted(slots), layers


def rear(led_diameter=3):
    """Provisional fitting envelopes from the Bands study, viewed through the front."""
    shapes = {"LCD": box(*BODY).buffer(0.2, join_style="mitre")}
    for ref, p in parts.items():
        x, y, k = p["x"], p["y"], p["type"]
        if k == "indicator":
            shapes[ref] = Point(x, y).buffer(led_diameter / 2, quad_segs=96)
            continue
        if k == "pot":
            sizes = (
                (7.15, 8.65, 7.15, 5.1) if p["field"].endswith("mix") else (7.15, 5.1, 7.15, 8.65)
            )
        elif k == "key":
            sizes = (3.5,) * 4 if y > 92 else (4.5,) * 4
        else:
            sizes = {
                "jack": (6.25, 4.75, 7.8, 4.75),
                "encoder": (7, 7.5, 7, 7.5),
                "switch": (2.8, 4.35, 2.8, 4.35),
            }[k]
        l, t, r, b = sizes
        shapes[ref] = box(x - l, y - t, x + r, y + b)
    return shapes


def closest(shapes):
    gap, a, b = min(
        (round(p.distance(q), 6), a, b)
        for (a, p), (b, q) in itertools.combinations(shapes.items(), 2)
    )
    assert gap > 0, (a, b)
    return dict(gap_mm=round(gap, 4), between=[a, b])


def measure(window, slots, layers):
    assert Counter(p["type"] for p in parts.values()) == dict(
        pot=45, encoder=4, key=18, jack=29, switch=3, indicator=18
    )
    cutouts = {
        r: Point(p["x"], p["y"]).buffer(p["hole"] / 2, quad_segs=128) for r, p in parts.items()
    }
    for i, (x, y) in enumerate(slots):
        cutouts["rail" + str(i)] = LineString([(x - 0.875, y), (x + 0.875, y)]).buffer(
            1.625, quad_segs=128
        )
    cutouts["window"] = window
    material = box(0, 0, WIDTH, HEIGHT)
    voids = union_all(list(cutouts.values()))
    assert material.contains(voids)
    clearance = {}
    for layer, minimum in (("F_Cu", 0.5), ("F_Silkscreen", 0.15), ("B_Silkscreen", 0.15)):
        ink = union_all([Polygon(vertices).buffer(0) for vertices in layers[layer]])
        assert material.contains(ink)
        gap = min(ink.distance(voids), ink.distance(material.boundary))
        assert gap >= minimum, (layer, gap)
        clearance[layer] = round(gap, 4)
        if layer == "F_Silkscreen":
            # The input ticks and letters must remain separate after plotting.
            for c in parts.values():
                if c["type"] == "jack" and c["y"] < 108:
                    x, y = c["x"], c["y"] - 5.16
                    assert not ink.intersects(box(x - 6.7, y - 0.30, x + 6.7, y - 0.18)), c[
                        "control"
                    ]
    back = rear()
    keep = box(0, RAILS[0], WIDTH, RAILS[1])
    assert all(keep.contains(s) for s in back.values())

    def front_gap(first, second):
        return round(
            min(
                math.hypot(a["x"] - b["x"], a["y"] - b["y"]) - (a["cap"] + b["cap"]) / 2
                for a in parts.values()
                if a["type"] == first
                for b in parts.values()
                if b["type"] == second and a != b
            ),
            4,
        )

    gaps = {
        k: front_gap(*k.split("/"))
        for k in ("pot/pot", "jack/jack", "key/jack", "key/pot", "key/encoder")
    }
    assert min(gaps.values()) > 0
    return dict(
        design="BB64-FP " + REV,
        board_sha256=hashlib.sha256(PLATE.read_bytes()).hexdigest(),
        panel_mm=[WIDTH, HEIGHT, 1.6],
        control_axes=99,
        indicator_windows=18,
        rail_centres_mm=slots,
        window_bounds_mm=list(window.bounds),
        minimum_material=closest(cutouts),
        minimum_edge_mm=round(voids.distance(material.boundary), 4),
        artwork_to_cuts_mm=clearance,
        front_rim_gaps_mm=gaps,
        rear_3mm_indicator=closest(back),
        rear_3_9mm_flange=closest(rear(3.9)),
        rear_to_110mm_boundary_mm=round(min(s.distance(keep.boundary) for s in back.values()), 4),
    )


def check(write=False):
    with tempfile.TemporaryDirectory() as d:
        plots = read_plots(Path(d))
    data = json.dumps(measure(*plots), indent=2) + "\n"
    if write:
        CHECKS.write_text(data)
    assert CHECKS.read_text() == data, "Stale faceplate fit report"
    return plots


if __name__ == "__main__":
    check("--write" in sys.argv)
    print(CHECKS.read_text())
