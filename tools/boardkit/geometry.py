"""Manufacturing geometry. Region coordinates are integer micrometres."""

import pyclipper as pc
from klayout import db

LIMIT = {"Cu": 153, "Mask": 102, "SilkS": 127}


def defects(r, minimum):
    """Necks and slots between opposing edges, plus all distinct island gaps.

    Exclude tangents along the same rounded tip from the neck/notch test.
    No angle filter for spacing between disjoint polygons.
    """
    opts = (minimum, False, db.Region.Euclidian, 45)
    return r.width_check(*opts) + r.space_check(*opts) + r.isolated_check(minimum)


def offset(r, delta):
    """Round joins, with less than 2 um chord error. Reverse winding for Clipper."""
    if r.is_empty():
        return db.Region()
    paths = []
    for p in r.each_merged():
        paths.append([(v.x, v.y) for v in p.each_point_hull()][::-1])
        for h in range(p.holes()):
            paths.append([(v.x, v.y) for v in p.each_point_hole(h)][::-1])
    op = pc.PyclipperOffset(arc_tolerance=1.5)
    op.AddPaths(paths, pc.JT_ROUND, pc.ET_CLOSEDPOLYGON)
    tree = op.Execute2(delta)
    result = db.Region()

    def points(node):
        return [db.Point(*xy) for xy in node.Contour]

    def collect(node):
        for outer in node.Childs:
            poly = db.Polygon(points(outer))
            for inner in outer.Childs:
                poly.insert_hole(points(inner))
                collect(inner)
            result.insert(poly)

    collect(tree)
    return result.merged()


def clean(r, width, gap, check):
    # Closing resolves short pinches in negative space. Opening removes acute
    # slivers of positive artwork. Preserve the centre lines of regular strokes.
    small, large = width // 2 + 11, gap // 2 + 11
    r = r.merged().smoothed(3, False)
    r = offset(offset(offset(r, large), -large - small), small).smoothed(3, False)
    return repair(r, check)


def bridged(r):
    """Rebuild the shape after joining holes to their hull on the KiCad grid."""
    plot = db.Region()
    for p in r.each_merged():
        plot.insert(p.to_simple_polygon())
    return plot.merged()


def repair(r, check, for_plot=False):
    # Fill pinches locally, without re-offsetting unrelated thin details.
    for i in range(12):
        issues = defects(bridged(r) if for_plot else r, check)
        if issues.is_empty():
            return r.merged()
        bad = issues.polygons(7).merged()
        local = offset(bad, 2 * check)
        grown = r | offset(bad, round(check * (0.30 + 0.04 * i)))
        radius = round(check * 0.6)
        r = (grown | offset(offset(grown & local, radius), -radius)).merged()
    raise ValueError(f"Could not resolve {issues.count()} features at {check} um")


def separate(paint):
    metal, exposed, white = paint
    silk = clean(white, 130, 130, LIMIT["SilkS"])
    cu = clean(metal, 160, 160, LIMIT["Cu"])
    # Leave room for mask registration and silk alignment. A window may
    # extend over the black substrate, which does not take plating.
    protected = offset(silk, 180)
    mask = clean(offset(exposed & cu, 35) - protected, 125, 125, LIMIT["Mask"])
    return {"Cu": cu, "Mask": mask, "SilkS": silk}
