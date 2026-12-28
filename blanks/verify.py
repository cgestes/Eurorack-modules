"""Re-read the plotted files. No board editor or preview SVG is used for these tests."""

import warnings
from collections import Counter
from itertools import pairwise

from gerbonara import ExcellonFile, GerberFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM
from klayout import db
from shapely import LineString, Point

from boards import AFTER_DARK, COUPON, PANELS, RELIEF, dimensions
from sizes import BIG_KICK, DESIGNS, FRAME, STRIPS, mount_size, outlines

from boardkit.artwork import U, region
from boardkit.geometry import defects


def require(test, message):
    if not test:
        raise ValueError(message)


def point(x, y):
    # KiCad absolute coordinates -> panel-local, Y increasing down.
    return db.Point(round((x - 50) * U), round((-y - 50) * U))


def segment(obj):
    require(
        isinstance(obj, go.Line) and obj.unit == MM,
        "Expected a straight metric segment",
    )
    return tuple(
        sorted(
            [
                (point(x, y).x, point(x, y).y)
                for x, y in ((obj.x1, obj.y1), (obj.x2, obj.y2))
            ]
        )
    )


def read_art(path, slots, back, w, hole):
    result = db.Region()
    flashes = []
    for obj in GerberFile.open(path).objects:
        require(
            obj.unit == MM and obj.polarity_dark,
            f"Unexpected units or polarity in {path}",
        )
        if isinstance(obj, go.Flash):
            p = point(obj.x, obj.y)
            a = obj.aperture
            measure = (a.diameter, a.diameter) if hasattr(a, "diameter") else (a.w, a.h)
            flashes.append((p.x, p.y, *measure))
        else:
            require(
                isinstance(obj, go.Region) and not any(obj.arc_centers),
                f"Unexpected artwork in {path}",
            )
            result.insert(db.Polygon([point(x, y) for x, y in obj.outline]))
    expected = [(round(x * U), round(y * U), *hole) for x, y in slots]
    require(sorted(flashes) == sorted(expected), f"Wrong slot apertures in {path}")
    if back:
        result.transform(db.Trans(db.Trans.M90, round(w * U), 0))
    return result.merged()


def check_rail(name, fab=AFTER_DARK):
    """Constrain the design itself independently of the Gerber export."""
    w, h, mounts = dimensions(name, fab)
    if name == FRAME:
        _, opening, *strips = outlines(name, w, h)
        x, y, a, b = opening
        require(min(x, y, w - x - a, h - y - b) >= 5.08, "Carrier too thin")
        require(len(strips) == len(STRIPS), "Missing strip")
        last = x
        holes = []
        for strip, (sx, sy, sw, sh) in zip(STRIPS, strips):
            check_rail(strip)
            require((sw, sh) == (5, 128.5), "Wrong strip dimensions")
            require(
                min(sx - last, sy - y, x + a - sx - sw, y + b - sy - sh) >= 2.54,
                "Routing gap",
            )
            holes.extend((sx + u, sy + v) for u, v in dimensions(strip)[2])
            last = sx + sw
        require(sorted(holes) == sorted(mounts), "Strip drills misplaced")
        return
    hp = 8 if name == COUPON else PANELS[name] if name in PANELS else DESIGNS[name][0]
    require(
        fab.routing_allowance < hp * 5.08 - w < 0.5,
        f"Unexpected {name} panel allowance",
    )
    require(
        {y for x, y in mounts} == ({3} if name == COUPON else {3, 125.5}),
        "Rail position",
    )
    mw, mh = mount_size(name)
    fixed_left = name == BIG_KICK and fab != AFTER_DARK
    if fixed_left:
        require(len(mounts) == 2 and (mw, mh) == (3.4, 3.4), "Big Kick M3 holes")
    for x, y in mounts:
        if fixed_left:
            require(abs(x - (7.5 - 5.08)) < 1e-6, "Big Kick left rail position")
        else:
            grid = (x - w / 2) / 5.08 + (hp - 1) / 2
            require(abs(grid - round(grid)) < 1e-6, f"Off-grid mounting hole in {name}")
        require(
            min(x - mw / 2, w - x - mw / 2, y - mh / 2, h - y - mh / 2) >= 0.65,
            f"Thin mounting edge in {name}",
        )
        for x2, y2 in mounts:
            if y2 == y and x2 > x:
                require(x2 - x - mw >= 1, f"Thin web between holes in {name}")


def read_plots(folder, name, fab=AFTER_DARK):
    check_rail(name, fab)
    w, h, slots = dimensions(name, fab)

    def file(suffix):
        (path,) = folder.glob(f"*.{suffix}")
        return path

    mw, mh = mount_size(name)
    span = (mw - mh) / 2
    expected_edges = Counter()
    usable = db.Region()
    for i, (x, y, dx, dy) in enumerate(outlines(name, w, h)):
        x0, y0, x1, y1 = [round(n * U) for n in (x, y, x + dx, y + dy)]
        vertices = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        expected_edges.update(
            tuple(sorted((v, vertices[(j + 1) % 4]))) for j, v in enumerate(vertices)
        )
        if name != FRAME or i >= 2:
            usable += db.Region(db.Box(x0 + 500, y0 + 500, x1 - 500, y1 - 500))
    outline = [segment(a) for a in GerberFile.open(file("gm1")).objects]
    require(Counter(outline) == expected_edges, f"Outline mismatch for {name}")
    drill = file("drl")
    require(
        "NonPlated,NPTH" in drill.read_text()
        and drill.read_text().count("G85") == (len(slots) if span else 0),
        f"Incorrect drill type for {name}",
    )
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=".*G90 header statement found after end of header.*",
            category=SyntaxWarning,
        )
        hits = ExcellonFile.open(drill).objects
    expected = []
    clearance = db.Region()
    for sx, sy in slots:
        a, b = (sx - span, sy), (sx + span, sy)
        expected.append(
            ((round(a[0] * U), round(sy * U)), (round(b[0] * U), round(sy * U)))
        )
        center = LineString([a, b]) if span else Point(sx, sy)
        clearance += region(center.buffer(mh / 2 + 0.5, quad_segs=32))
    actual = []
    for o in hits:
        require(
            o.aperture.diameter == mh and o.unit == MM, f"Drill diameter for {name}"
        )
        if span:
            actual.append(segment(o))
        else:
            require(isinstance(o, go.Flash), f"Expected round mounting hole for {name}")
            pos = point(o.x, o.y)
            actual.append(((pos.x, pos.y),) * 2)
    require(
        sorted(actual) == sorted(expected),
        f"Mounting hole position or pitch wrong for {name}",
    )
    faces = []
    for side in "tb":
        art = {}
        # read_art mirrors the back for viewing, so its hole keepouts must follow.
        keep = usable - clearance
        if side == "b":
            keep = keep.transformed(db.Trans(db.Trans.M90, round(w * U), 0))
        for layer, ext in [("Cu", "l"), ("Mask", "s"), ("SilkS", "o")]:
            r = read_art(
                file("g" + side + ext),
                slots if layer == "Mask" else [],
                side == "b",
                w,
                (mw, mh),
            )
            require(
                not r.is_empty() and (r - keep).is_empty(),
                f"{name} {side} {layer} edge clearance",
            )
            art[layer] = r
        faces.append(art)
    return faces


def check_coupon(face):
    """Measure all 60 bars and the spaces between them in the final plots."""
    for column, layers in enumerate([{"Cu"}, {"Cu", "Mask"}, {"SilkS"}]):
        x = 11450 + 9000 * column
        sample = db.Region(db.Box(x - 200, 18000, x + 8600, 39200))
        expected = db.Region()
        for row, width in enumerate([180, 220, 280, 350, 450]):
            top = 20600 + 4180 * row - 7 * width // 2
            for bar in range(4):
                y = top + bar * 2 * width
                expected.insert(db.Box(x, y, x + 8400, y + width))
        for layer, r in face.items():
            target = expected if layer in layers else db.Region()
            require(
                ((r & sample) ^ target).is_empty(),
                f"Incorrect coupon column {column} on {layer}",
            )


def check_wordmark(name, side, face, fab):
    """Inspect the visible MODUL.ARCORE shapes after plotting and back mirroring."""
    w, _, _ = dimensions(name, fab)
    if name == COUPON:
        if side == "B":
            return None
        top, bottom, half = 1700, 4500, 6900
    elif w < 14:
        # The 1 and 2 HP faces have no wordmark.
        return None
    else:
        top, bottom = 119000, 122300
        half = 6250 if name == "washer-3hp" else 8450 if side == "F" else 7000
    mid = round(w * U / 2)
    box = db.Region(db.Box(mid - half, top, mid + half, bottom))
    # The hatch version has continuous copper backing the gold letters.
    layer = "SilkS" if side == "F" else "Cu" if fab == RELIEF else "Mask"
    glyphs = sorted((face[layer] & box).each_merged(), key=lambda p: p.bbox().left)
    label = f"{name} {side}.{layer} MODUL.ARCORE"
    require(len(glyphs) == 12, f"{label} missing or joined characters")
    require(
        [p.holes() for p in glyphs] == [int(c in "ODAR") for c in "MODUL.ARCORE"],
        f"{label} closed or damaged letter counters",
    )
    gap = min(b.bbox().left - a.bbox().right for a, b in pairwise(glyphs))
    require(gap >= 200, f"{label} gap only {gap} um")
    return {"layer": layer, "characters": len(glyphs), "min_gap_um": gap}


def check_plots(name, faces, source, fab=AFTER_DARK):
    checks = {}
    if name == COUPON:
        check_coupon(faces[0])
        checks["calibration_bars_verified"] = 60
    for side, face, master in zip("FB", faces, source):
        info = {}
        for layer, r in face.items():
            label = f"{name} {side}.{layer}"
            # KiCad joins holes by an out-and-back edge. Its endpoint can be
            # quantized by a micrometre on an oblique parent edge.
            diff = (master[layer] ^ r).area() / U**2
            area = r.area() / U**2
            require(diff < 0.001 * area, f"{label} area changed by {diff} mm2")
            require(
                r.strange_polygon_check().is_empty(), f"{label} has invalid geometry"
            )
            problems = defects(r, fab.limits[layer])
            require(
                problems.is_empty(), f"{label} has {problems.count()} narrow features"
            )
            info[layer] = {
                "area_mm2": round(area, 3),
                "xor_vs_source_mm2": round(diff, 5),
                "min_check_um": fab.limits[layer],
                "feature_errors": 0,
            }
        require(
            face["Mask"].separation_check(face["SilkS"], fab.silk_gap).is_empty(),
            f"Ink too close to mask window in {name} {side}",
        )
        gold = face["Mask"] & face["Cu"]
        if fab != AFTER_DARK:
            require(
                (face["Mask"] - face["Cu"]).is_empty(),
                f"Unbacked mask opening in {name} {side}",
            )
            if mark := check_wordmark(name, side, face, fab):
                info["wordmark"] = mark
        require(
            gold.area() > 0 and gold.area() < face["Cu"].area(),
            f"Missing material in {name} {side}",
        )
        info["gold_mm2"] = round(gold.area() / U**2, 3)
        info["silk_to_mask_at_least_um"] = fab.silk_gap
        checks[side] = info
    return checks
