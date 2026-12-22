"""Apply the reviewed P4 production details after the A2.9 routing pass.

All coordinates are panel millimetres, with Y down. No replacement copper
is applied unless the original track or via matches the reviewed geometry.
"""

import json
import math
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as p
from layout import BASE, POS, RAILS, RAW, TEST_NETS


def vec(x, y):
    return p.VECTOR2I(round(x * 1e6), round(y * 1e6))


def pos(x, y):
    return vec(x + POS[0], y + POS[1])


def point(q):
    return [round(x / 1e6 - base, 6) for x, base in zip(q, POS)]


def finish(file):
    b = p.LoadBoard(str(file))
    plan = json.loads(Path(__file__).with_name(file.stem + ".json").read_text())
    layers = {"F.Cu": p.F_Cu, "In2.Cu": p.In2_Cu, "B.Cu": p.B_Cu}
    title = b.GetTitleBlock()
    title.SetRevision("A2.10   P4 R3")
    b.SetTitleBlock(title)
    for drawing in list(b.GetDrawings()):
        if isinstance(drawing, p.PCB_TEXT):
            text = drawing.GetText()
            if text in ("U701", "U704", "U706", "1", "2"):
                b.Delete(drawing)
            elif "B:MIX" in text:
                drawing.SetText(text.replace("A2.9", "A2.10").replace("R2", "R3"))

    def trace(n, layer, start, end, width):
        t = p.PCB_TRACK(b)
        t.SetStart(pos(*start))
        t.SetEnd(pos(*end))
        t.SetWidth(round(width * 1e6))
        t.SetLayer(layers[layer])
        t.SetNet(b.FindNet(n))
        b.Add(t)

    def via(n, xy):
        v = p.PCB_VIA(b)
        v.SetPosition(pos(*xy))
        v.SetWidth(500000)
        v.SetDrill(250000)
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetNet(b.FindNet(n))
        b.Add(v)

    # Power feeds and adjacent controls on Engine, two via shifts on Face.
    remove, cut = plan.get("remove", []), plan.get("cut", [])
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if isinstance(t, p.PCB_VIA):
            row = [n, point(t.GetPosition()), t.GetWidth(p.F_Cu) / 1e6, t.GetDrillValue() / 1e6]
            group = cut
        else:
            row = [n, b.GetLayerName(t.GetLayer()), point(t.GetStart()), point(t.GetEnd()), t.GetWidth() / 1e6]
            group = remove
        if row in group:
            b.Delete(t)
            group.remove(row)
    assert not remove and not cut, (remove, cut)
    for row in plan.get("add", []):
        trace(*row)
    for n, xy in plan.get("vias", []):
        via(n, xy)
    for xy in plan.get("returns", []):
        via("GND", xy)

    lib = file.parent / "MixerLocal.pretty"
    lib.mkdir(exist_ok=True)
    shutil.copyfile(BASE / "fp-lib-table", file.parent / "fp-lib-table")
    for ref, (net, diameter, points, width) in plan["tp"].items():
        key = f"TestPad_{diameter:.1f}mm"
        shutil.copyfile(BASE / lib.name / (key + ".kicad_mod"), lib / (key + ".kicad_mod"))
        f = p.FootprintLoad(str(lib), key)
        b.Add(f)
        f.SetFPID(p.LIB_ID("MixerLocal", key))
        f.SetReference(ref)
        f.SetValue(net.split("/")[-1])
        f.SetPosition(pos(*points[0]))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        f.FindPadByNumber("1").SetNet(b.FindNet(net))
        for a, z in zip(points, points[1:]):
            trace(net, "F.Cu", a, z, width)

    for ref, (x, y, angle) in plan.get("labels", {}).items():
        f = b.FindFootprintByReference(ref)
        field = f.Reference()
        field.SetVisible(True)
        field.SetLayer(p.B_SilkS if f.IsFlipped() else p.F_SilkS)
        field.SetMirrored(f.IsFlipped())
        field.SetPosition(pos(x, y))
        field.SetTextSize(vec(0.67, 0.80))
        field.SetTextThickness(150000)
        field.SetTextAngleDegrees(angle)
    p.SaveBoard(str(file), b)


def verify_legend(b, *, use_printed_extents=False):
    """Check actual stroke envelopes against bodies, exposed pads and other refs."""
    counts = Counter()
    for cu, fab, silk in ((p.F_Cu, p.F_Fab, p.F_SilkS), (p.B_Cu, p.B_Fab, p.B_SilkS)):
        occupied = []
        labels = []
        for f in b.GetFootprints():
            ref = f.GetReference()
            occupied.extend((ref, a.GetBoundingBox()) for a in f.Pads() if a.IsOnLayer(cu))
            if f.GetLayer() != cu or ref == "MH1":
                continue
            shapes = [g.GetBoundingBox() for g in f.GraphicalItems()
                      if isinstance(g, p.PCB_SHAPE) and g.GetLayer() == fab]
            if shapes:
                body = shapes[0]
                for shape in shapes[1:]:
                    body.Merge(shape)
                occupied.append((ref, body))
            field = f.Reference()
            required = ref.startswith(("U", "D", "Q", "J", "TP", "RV", "SW", "FB")) or ref in ("C712", "C715")
            assert field.IsVisible() == required, ref
            if required:
                assert field.GetLayer() == silk and field.IsMirrored() == f.IsFlipped(), ref
                assert field.GetDrawRotation().AsDegrees() in (0, 90), ref
                assert field.GetTextHeight() >= 800000 and field.GetTextThickness() >= 150000
                ink = p.SHAPE_POLY_SET()
                field.TransformTextToPolySet(ink, 0, 1000, p.ERROR_OUTSIDE)
                labels.append((ref, field.GetBoundingBox(), ink.BBox()))
                counts[b.GetLayerName(silk)] += 1
        for ref, bounds, ink in labels:
            for other, shape in occupied:
                # Tight labels can have font whitespace extending over a land.
                # Always check the full envelope of the printed strokes.
                area = ink if use_printed_extents else bounds
                assert not area.Intersects(shape), ("Silk obstruction", ref, other)
        for i, (ref, _, ink) in enumerate(labels):
            for other, _, shape in labels[:i]:
                assert not ink.Intersects(shape), ("Silk overlap", ref, other)
    return dict(counts)


def verify_production(b, name):
    """Run on both finished cores and carriers after zone refill."""
    plan = json.loads(Path(__file__).with_name(name + ".json").read_text())
    probes = {f.GetReference(): f for f in b.GetFootprints() if f.GetReference() in TEST_NETS}
    assert probes.keys() == plan["tp"].keys()
    flags = p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES
    for r, f in probes.items():
        assert f.GetAttributes() & flags == flags and not f.IsFlipped()
        a, = f.Pads()
        assert a.GetNetname() == TEST_NETS[r] and a.GetShape() == p.PAD_SHAPE_CIRCLE
        assert set(a.GetLayerSet().Seq()) == {p.F_Cu, p.F_Mask}
        assert a.GetSize().x == a.GetSize().y == (1000000 if r == "TP6" else 1500000)

    holes = [a.GetPosition() for f in b.GetFootprints() for a in f.Pads()
             if a.GetNetname() == "GND" and a.GetDrillSize().x]
    vias = defaultdict(list)
    ends = defaultdict(list)
    for t in b.GetTracks():
        net = t.GetNetname()
        if isinstance(t, p.PCB_VIA):
            vias[net].append(t.GetPosition())
        else:
            for q in (t.GetStart(), t.GetEnd()):
                ends[net].append((q, t.GetLayer()))
            if net in (RAW[0], RAW[2]):
                assert t.GetWidth() >= (800000 if t.GetLayer() == p.In2_Cu else 500000)
    if name == "Engine":
        for net, expected in ((RAW[0], 2), (RAW[2], 4)):
            assert len(vias[net]) == expected
            for q in vias[net]:
                assert sum(math.dist(q, z) < 1100000 for z in vias[net]) == 2, net
    # A stitch has to enter pours on two layers. Count actual changes of
    # signal layer by finding track ends inside the via land.
    pours = [z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if z.GetNetname() == "GND"]
    ground = {tuple(q) for q in vias["GND"]}
    for x, y in plan["returns"]:
        q = pos(x, y)
        assert tuple(q) in ground and sum(poly.Contains(q) for poly in pours) >= 2, (x, y)
    holes.extend(vias["GND"])
    distances = [
        min(math.dist(q, z) for z in holes) / 1e6
        for net, points in vias.items() if net not in RAILS + RAW
        for q in points if len({l for z, l in ends[net] if math.dist(q, z) < 250000}) >= 2
    ]
    assert max(distances) <= 3
    return {
        "printed_references": verify_legend(b),
        "test_points": len(probes),
        "signal_layer_changes": len(distances),
        "max_return_mm": round(max(distances), 4),
        "over_3mm": sum(d > 3 for d in distances),
        "added_ground_stitches": len(plan["returns"]),
        "vias": sum(map(len, vias.values())),
    }


if __name__ == "__main__":
    finish(Path(sys.argv[1]))
