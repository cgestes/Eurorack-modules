"""Keep drilled vias out of surface-mount solder pads.

An open 0.30 mm hole in a pad draws solder off the joint. KiCad's stock rules
permit it on the same net, so every electronics project carries a custom DRC
rule, and each subject's layout check measures the drilled holes independently.
The rule helpers need only ordinary Python; measure() needs KiCad's pcbnew.
"""

from pathlib import Path
import hashlib
import json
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
BODY = f'''(rule "{RULE}"
  (condition "A.Type == 'Via' && B.Type == 'Pad' && B.Pad_Type == 'SMD'")
  (constraint physical_hole_clearance (min {MIN_HOLE_TO_PAD_MM}mm)))
'''
TEXT = f"(version 1)\n# Written and required by tools/boardkit/via_rules.py.\n{BODY}"


def rule_file(electronics, slug):
    return Path(electronics) / (slug + ".kicad_dru")


def write_rule(electronics, slug):
    rule_file(electronics, slug).write_text(TEXT)


def _rules(text):
    # Boards made before the shared module name other scripts in the comment.
    return [line for line in text.splitlines() if not line.startswith("#")]


def require_rule(electronics, slug):
    file = rule_file(electronics, slug)
    assert file.is_file() and _rules(file.read_text()) == _rules(TEXT), (
        slug,
        "missing or altered " + RULE + " rule",
        str(file),
    )


def require_clear(root, slug):
    """Refuse an NLC module without fresh, passing via evidence for its actual board."""
    electronics = Path(root) / "electronics"
    require_rule(electronics, slug)
    report = Path(root) / "validation/layout-checks.json"
    assert report.is_file(), (slug, "solder pads not measured; run check_layout.py")
    layout = json.loads(report.read_text())
    vias = layout.get("solder_pad_vias", {})
    board = hashlib.sha256((electronics / (slug + ".kicad_pcb")).read_bytes()).hexdigest()
    assert layout.get("board_sha256") == board, (
        slug,
        "stale solder-pad measurement; run check_layout.py on this board",
    )
    found = {k: vias.get(k) for k in METHOD}
    assert found == METHOD, (
        slug,
        "solder pads not measured by the current method; run check_layout.py",
        found,
    )
    assert vias.get("vias_in_smd_pads") == 0 and vias.get("offenders") == [], (
        slug,
        "vias in solder pads",
        vias.get("offenders"),
    )
    # The summary must agree with its own minimum. Only a board without vias or
    # without SMD pads has no gap to report.
    gap = vias.get("tightest_hole_to_smd_pad_mm")
    if gap is None:
        assert vias.get("vias") == 0 or vias.get("smd_pads") == 0, (
            slug,
            "no minimum via gap reported; run check_layout.py",
        )
    else:
        assert type(gap) in (int, float) and math.isfinite(gap) and gap >= MIN_HOLE_TO_PAD_MM, (
            slug,
            "invalid or insufficient minimum via gap",
            gap,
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
