"""Keep drilled vias out of surface-mount solder pads.

An open 0.30 mm hole in a pad draws solder off the joint. KiCad's stock rules
permit it on the same net, so every electronics project carries a custom DRC
rule, and check_layout.py measures the drilled holes independently.
The rule helpers need only ordinary Python; measure() needs KiCad's pcbnew.
"""

from pathlib import Path
import math

RULE = "no_via_in_smd_pad"
# 0.15 mm is the annular ring of our 0.60/0.30 mm via: closer than this and the
# via copper overlaps the solder pad.
MIN_HOLE_TO_PAD_MM = 0.15
PAD_ERROR_MM = 0.001
# Written into every report. The gate accepts evidence only from exactly this method.
METHOD = {
    "minimum_required_hole_to_pad_mm": MIN_HOLE_TO_PAD_MM,
    "pad_polygon_error_mode": "ERROR_OUTSIDE",
    "pad_polygon_max_error_mm": PAD_ERROR_MM,
    "comparison_tolerance_mm": 0,
}
TEXT = f'''(version 1)
# Written by scripts/via_rules.py; required by scripts/artifacts.py.
(rule "{RULE}"
  (condition "A.Type == 'Via' && B.Type == 'Pad' && B.Pad_Type == 'SMD'")
  (constraint physical_hole_clearance (min {MIN_HOLE_TO_PAD_MM}mm)))
'''


def rule_file(electronics, slug):
    return Path(electronics) / (slug + ".kicad_dru")


def write_rule(electronics, slug):
    rule_file(electronics, slug).write_text(TEXT)


def require_rule(electronics, slug):
    file = rule_file(electronics, slug)
    assert file.is_file() and file.read_text() == TEXT, (
        slug,
        "missing or altered " + RULE + " rule",
        str(file),
    )


def measure(board):
    """Return via count, tightest drilled-hole-to-SMD-pad gap and offenders."""
    import pcbnew as p

    pads = []
    for f in board.GetFootprints():
        for a in f.Pads():
            if a.GetAttribute() not in (p.PAD_ATTRIB_SMD, p.PAD_ATTRIB_CONN):
                continue
            for layer in (p.F_Cu, p.B_Cu):
                if not a.IsOnLayer(layer):
                    continue
                # Outward approximation: a rounded corner is never drawn smaller
                # than it is, so the reported gap is a lower bound.
                shape = p.SHAPE_POLY_SET()
                a.TransformShapeToPolygon(shape, layer, 0, p.FromMM(PAD_ERROR_MM), p.ERROR_OUTSIDE)
                pads.append((f.GetReference() + "." + a.GetNumber(), a.GetBoundingBox(), shape))
    vias = [t for t in board.GetTracks() if isinstance(t, p.PCB_VIA)]
    offenders = []
    tightest = None
    # Pads within 1 mm decide; look further only if no via is that close to any pad.
    for reach in (p.FromMM(1), p.FromMM(1000)):
        if tightest is not None:
            break
        for via in vias:
            at = via.GetPosition()
            radius = p.ToMM(via.GetDrillValue()) / 2
            for name, bounds, shape in pads:
                if not (
                    bounds.GetX() - reach < at.x < bounds.GetRight() + reach
                    and bounds.GetY() - reach < at.y < bounds.GetBottom() + reach
                ):
                    continue
                gap = (
                    0 if shape.Contains(at) else p.ToMM(int(math.sqrt(shape.SquaredDistance(at))))
                ) - radius
                tightest = gap if tightest is None else min(tightest, gap)
                if gap < MIN_HOLE_TO_PAD_MM:  # No tolerance: the gap is already a lower bound.
                    offenders.append(
                        {
                            "pad": name,
                            "net": via.GetNetname(),
                            "at_mm": [round(p.ToMM(at.x), 4), round(p.ToMM(at.y), 4)],
                            "hole_to_pad_mm": math.floor(gap * 1e4) / 1e4,
                        }
                    )
    return {
        "vias": len(vias),
        "smd_pads": len(pads),
        **METHOD,
        "tightest_hole_to_smd_pad_mm": None if tightest is None else math.floor(tightest * 1e4) / 1e4,
        "vias_in_smd_pads": len(offenders),
        "offenders": offenders,
    }
