"""Read KiCad footprints, write an export-only copy with a common lower-left datum."""

import json
import math
import sys
from pathlib import Path

import pcbnew as p

src, dest = map(Path, sys.argv[1:3])
omit = set(sys.argv[3:])
b = p.LoadBoard(str(src))
(edge,) = [e for e in b.GetDrawings() if e.GetLayer() == p.Edge_Cuts]
assert edge.GetShape() == p.SHAPE_T_RECT
origin = p.VECTOR2I(edge.GetStart().x, edge.GetEnd().y)
b.GetDesignSettings().SetAuxOrigin(origin)


def xy(point):
    return [round(p.ToMM(point.x - origin.x), 6), round(p.ToMM(origin.y - point.y), 6)]


parts = {}
for fp in b.GetFootprints():
    r = fp.GetReference()
    assert r not in parts
    pads = []
    for pad in fp.Pads():
        layers = pad.GetLayerSet()
        if r.startswith("TP"):
            assert pad.IsOnLayer(p.B_Mask) and not pad.IsOnLayer(p.B_Paste)
            assert not pad.IsOnLayer(p.F_Paste)
        # Remove stencil openings only for selected local placements.
        if r in omit:
            layers.RemoveLayer(p.B_Paste)
            pad.SetLayerSet(layers)
        pads.append(
            {
                "n": pad.GetNumber(),
                "xy": xy(pad.GetPosition()),
                "net": pad.GetNetname(),
                "paste": pad.IsOnLayer(p.B_Paste),
                "hole": list(map(p.ToMM, pad.GetDrillSize())),
            }
        )
    parts[r] = {
        "value": fp.GetValue(),
        "foot": fp.GetFPIDAsString().split(":")[-1],
        "side": "Bottom" if fp.IsFlipped() else "Top",
        "xy": xy(fp.GetPosition()),
        "pads": pads,
        "angle": fp.GetOrientationDegrees(),
    }
    if r in ["SW101", "SW102", "SW103", "SW104"]:
        assert parts[r]["foot"] == "Thonk_LP_LED" and fp.GetOrientationDegrees() == 0
        # Supplier front view, two round reliefs above, single slot below.
        expected = [
            ("1", -2.54, 2.54, 1, 1),
            ("1", 2.54, 2.54, 1, 1),
            ("2", -2.54, -2.54, 1, 1),
            ("2", 2.54, -2.54, 1, 1),
            ("A", 2.7, 0, 1, 1),
            ("K", -2.7, 0, 1, 1),
            ("", -1.25, 1.75, 1.2, 1.2),
            ("", 1.25, 1.75, 1.2, 1.2),
            ("", 0, -2.25, 2.5, 1.5),
        ]
        assert sorted(
            (
                q["n"],
                *[round(a - z, 5) for a, z in zip(q["xy"], parts[r]["xy"])],
                *q["hole"],
            )
            for q in pads
        ) == sorted(expected)
        nets = {
            "1": "GND",
            "2": "KEY" + r[-1] + "_N",
            "A": "LED_A" + r[-1],
            "K": "GND",
            "": "",
        }
        assert all(q["net"] == nets[q["n"]] for q in pads)
test_points = [v["xy"] for ref, v in parts.items() if ref.startswith("TP")]
assert all(
    math.dist(a, b) >= 1.5 for i, a in enumerate(test_points) for b in test_points[:i]
)
p.SaveBoard(str(dest / src.name), b)
(dest / "geometry.json").write_text(
    json.dumps({"parts": parts, "size": [xy(edge.GetEnd())[0], xy(edge.GetStart())[1]]})
)
