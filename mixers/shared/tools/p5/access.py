"""Audit printed references and test access using the actual saved P5 cores."""

import csv
import json
from boards5 import p, X, Y, W, H, OUT, HERE
from layout import TEST_NETS
from verify import bounds, separation


def rectangle(bb):
    return tuple(
        round(v / 1e6 - origin, 6)
        for v, origin in zip(
            (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()), (X, Y, X, Y)
        )
    )


def body(f):
    layer = p.B_Fab if f.IsFlipped() else p.F_Fab
    shapes = [
        rectangle(g.GetBoundingBox())
        for g in f.GraphicalItems()
        if isinstance(g, p.PCB_SHAPE) and g.GetLayer() == layer
    ]
    return [bounds(shapes)] if shapes else []


def ink(field):
    shape = p.SHAPE_POLY_SET()
    field.TransformTextToPolySet(shape, 0, 1000, p.ERROR_OUTSIDE)
    return rectangle(shape.BBox())


def face_title_clearance(board, flipped):
    """Conservative gaps around the full ink box, including tented via drills."""
    layer, copper, mask = (
        (p.B_SilkS, p.B_Cu, p.B_Mask) if flipped else (p.F_SilkS, p.F_Cu, p.F_Mask)
    )
    (title,) = [
        g for g in board.GetDrawings()
        if isinstance(g, p.PCB_TEXT) and g.GetLayer() == layer and g.GetText() == "DOSEUR P5.1"
    ]
    box = ink(title)
    pads, holes = [], []
    for pad in board.GetPads():
        if pad.IsOnLayer(copper) or pad.IsOnLayer(mask):
            margin = max(0, pad.GetSolderMaskExpansion(mask)) / 1e6
            pads.append(separation(box, rectangle(pad.GetBoundingBox())) - margin)
        if pad.GetDrillSize().x:
            hole = p.SHAPE_POLY_SET()
            pad.TransformHoleToPolygon(hole, 0, 1000, p.ERROR_OUTSIDE)
            holes.append(separation(box, rectangle(hole.BBox())))
    for via in board.GetTracks():
        if isinstance(via, p.PCB_VIA):
            pt = via.GetPosition()
            point = (pt.x / 1e6 - X, pt.y / 1e6 - Y)
            holes.append(separation(box, point + point) - via.GetDrillValue() / 2e6)
    assert min(pads) >= 0.4 and min(holes) >= 0.3, (min(pads), min(holes))
    return dict(pad_mm=round(min(pads), 4), hole_mm=round(min(holes), 4))


def label_distances(board):
    """Match the production audit, then disambiguate courtyard ties using printed ink."""
    labels = {}
    critical = {"Q704", "FB702", "D401", "D501", "U602", "TP20", "FB701"}
    for f in board.GetFootprints():
        field = f.Reference()
        if not field.IsVisible():
            continue
        physical = body(f) + [rectangle(pad.GetBoundingBox()) for pad in f.Pads()]
        labels[f.GetReference()] = (
            f.GetLayer(),
            rectangle(f.GetBoundingBox(False)),
            physical,
            field,
        )
    ties = []
    margins = {}
    for ref, (layer, envelope, physical, field) in labels.items():
        others = {k: o for k, o in labels.items() if k != ref and o[0] == layer}
        text = rectangle(field.GetBoundingBox())
        own = separation(text, envelope)
        other, near = min((separation(text, o[1]), k) for k, o in others.items())
        assert other >= own - 1e-5, (ref, own, near, other)
        if abs(other - own) < 1e-5:
            ties.append(ref)
        if ref in critical:
            printed = ink(field)
            own = min(separation(printed, z) for z in physical)
            other, near = min((separation(printed, z), k) for k, o in others.items() for z in o[2])
            assert other > own, (ref, own, near, other)
            margins[ref] = round(other - own, 4)
    return dict(
        printed=len(labels),
        nearer_another=0,
        envelope_ties=sorted(ties),
        priority_ink_margin_mm=margins,
    )


def probes(boards):
    engine = boards["Engine"]
    members = {f.GetReference(): f for f in engine.GetFootprints()}
    test = {k: n for k, n in TEST_NETS.items() if k not in ("TP9", "TP10")}
    assert {k for k in members if k.startswith("TP")} == set(test)
    assert not any(f.GetReference().startswith("TP") for f in boards["Face"].GetFootprints())
    for pin, key in zip("TR", ("TP9", "TP10")):
        assert (
            boards["Face"].FindFootprintByReference("J703").FindPadByNumber(pin).GetNetname()
            == TEST_NETS[key]
        )
        assert not any(a.GetNetname() == TEST_NETS[key] for a in engine.GetPads())
    flags = p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES
    exposed = [
        (ref, rectangle(a.GetBoundingBox()))
        for ref, f in members.items()
        for a in f.Pads()
        if a.IsOnLayer(p.B_Mask)
    ]
    headers = {r: body(f)[0] for r, f in members.items() if f.IsFlipped() and r.startswith("J")}
    signals = {
        g.GetText(): g
        for g in engine.GetDrawings()
        if isinstance(g, p.PCB_TEXT) and g.GetLayer() == p.B_SilkS
    }
    rows = []
    for ref, net in test.items():
        f = members[ref]
        assert f.IsFlipped() and f.GetAttributes() & flags == flags
        (a,) = f.Pads()
        assert a.GetNetname() == net and a.GetShape() == p.PAD_SHAPE_CIRCLE
        assert set(a.GetLayerSet().Seq()) == {p.B_Cu, p.B_Mask}
        assert a.GetSize().x == a.GetSize().y == 1500000
        assert a.GetDrillSize().x == 0
        q = a.GetPosition()
        x, y = round(q.x / 1e6 - X, 4), round(q.y / 1e6 - Y, 4)
        centre = (x, y, x, y)
        # Distance from pad rim to enclosing rectangles is conservative for rounded pins.
        gap, other = min((separation(centre, b) - 0.75, k) for k, b in exposed if k != ref)
        assert gap >= 1 and min(separation(centre, b) - 0.75 for b in headers.values()) >= 1, (
            ref,
            gap,
            other,
        )
        # Additional plug and cable envelope to the outboard edge, beyond J708's body.
        assert separation(centre, (35.9 - 0.2, 77.5 - 9.25, W, 104.7 - 9.25)) >= 0.75, ref
        if net.startswith("/Channel_"):
            _, channel, signal = net.split("/")
            label = "VC" + channel.split("_")[1] + signal[-1]
        else:
            label = net.rsplit("/", 1)[-1]
        assert f.GetValue() == label
        for field in (signals[label], f.Reference()):
            assert field.IsMirrored() and field.GetTextHeight() == 1000000
            assert field.GetDrawRotation().AsDegrees() == 0
            mark = ink(field)
            assert all(separation(mark, b) > 0 for _, b in exposed)
            assert all(separation(mark, b) > 0 for b in headers.values())
            assert min((separation(mark, b), k) for k, b in exposed if k in test)[1] == ref, (
                ref,
                label,
            )
        rows.append(
            [ref, net, "Engine", "Bottom", 1.5, x, y, round(W - x, 4), label, round(gap, 4), other]
        )
    with (OUT / "Core/Test-points.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "Reference",
                "Net",
                "Board",
                "Side",
                "Diameter mm",
                "X from left mm",
                "Y from top mm",
                "X from rear left mm",
                "Rear label",
                "Exposed gap mm",
                "Nearest exposed part",
            ]
        )
        writer.writerows(rows)
    draw(rows, headers, exposed)
    return dict(
        bottom_probes=len(rows),
        diameter_mm=1.5,
        min_exposed_gap_mm=min(r[9] for r in rows),
        jack_probes={"TP9": "J703 tip", "TP10": "J703 ring"},
    )


def draw(rows, headers, exposed):
    """Rear view, coordinates as held upright, Y down. No front/rear overlay."""
    locations = json.loads((HERE / "Rear.json").read_text())["labels"]
    dst = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1450" height="1540" viewBox="0 0 145 154">',
        "<title>Doseur P5 · Test access from the case side</title>",
        '<rect width="145" height="154" fill="#faf9f5"/>',
        '<g font-family="Helvetica, Arial, sans-serif" fill="#152f36">',
    ]

    def text(x, y, s, size=2, color="#152f36", weight=400, align="start", angle=0):
        dst.append(
            f'<text transform="translate({x} {y}) rotate({angle})" text-anchor="{align}" font-size="{size}" fill="{color}" font-weight="{weight}">{s}</text>'
        )

    def rect(x, y, w, h, fill, r=0):
        dst.append(
            f'<rect x="{x:.4f}" y="{y:.4f}" width="{w:.4f}" height="{h:.4f}" rx="{r}" fill="{fill}"/>'
        )

    groups = ["#c65722", "#177663", "#365e99"]
    text(8, 9, "Doseur   /   P5", 3.9, weight=700)
    text(137, 9, "ENGINE    /    REAR VIEW    +    BENCH CHECKS", 2.3, "#436571", 700, "end")
    rect(8, 12, 129, 0.2, "#b8c7c7")
    text(8, 18, "Top edge   ↑", 2.2, weight=700)
    text(57.73, 18, "49.73 × 110 mm", 2, "#436571", 400, "end")
    dst.append('<g transform="translate(8 22)">')
    rect(0, 0, W, H, "#16323b", 0.45)
    for k, (x, y, u, z) in exposed:
        if k.startswith("TP"):
            continue
        rect(W - u, y, u - x, z - y, "#85979a", 0.35)
    for ref, (x, y, u, z) in headers.items():
        power = ref == "J708"
        rect(W - u, y, u - x, z - y, "#91502a" if power else "#33505a", 0.45)
        label = (
            ref
            + "   "
            + {"J704": "CV IN", "J705": "ROW OUT", "J706": "UP", "J707": "DOWN", "J708": "POWER"}[
                ref
            ]
        )
        text(W - (u + x) / 2 + 0.55, (y + z) / 2, label, 1.58, "#fff", 700, "middle", -90)
    for ref, _, _, _, _, _, y, x, label, *_ in rows:
        number = int(ref[2:])
        col = ["#ffb681", "#82e1cb", "#aed3ff"][0 if number <= 6 else 1 if number <= 8 else 2]
        dst.append(f'<circle cx="{x}" cy="{y}" r=".75" fill="{col}"/>')
        lx, ly = locations[ref]
        text(W + 0.2 - lx, ly - 9.25 - 0.36, label, 1.32, col, 700, "middle")
        text(W + 0.2 - lx, ly - 9.25 + 1.23, ref, 1.13, "#fff", 400, "middle")
    text(6.6, 70.15, "1    −12V", 1.3, "#ffcfad", 700, "middle")
    text(19.93, 108.0, "DOSEUR    /    ENGINE P5", 1.4, "#a3bcc0", 700, "middle")
    dst.append("</g>")
    text(66, 18, "Rear pad centres", 2.8, weight=700)
    text(137, 18, "mm from upper left", 2.1, "#436571", 400, "end")
    for x, s in [(66, "REF"), (82, "NET"), (116, "X   →"), (137, "Y   ↓")]:
        text(x, 24, s, 1.85, "#436571", 700, "end" if x > 100 else "start")
    for i, (ref, _, _, _, _, _, y, x, label, *_) in enumerate(rows):
        color = groups[0 if i < 6 else 1 if i < 8 else 2]
        ty = 29 + i * 4.74 + 1.35 * (i >= 6) + 1.35 * (i >= 8)
        rect(66, ty - 3.32, 71, 0.12, "#d1dcdd")
        text(66, ty, ref, 2.4, color, 700)
        text(82, ty, label, 2.4, weight=700)
        text(116, ty, f"{x:.2f}", 2.42, align="end")
        text(137, ty, f"{y:.2f}", 2.42, align="end")
    text(66, 131, "All 20 pads are 1.50 mm. Use TP4 as ground.", 2.12, "#436571")
    rect(8, 136, 129, 0.2, "#b8c7c7")
    text(8, 141.4, "POWER  /  J708", 2.28, groups[0], 700)
    text(8, 145.5, "Keep the keyed ribbon clear of TP5 and TP6.", 2.18)
    text(8, 149, "Route it out over the left edge in this view.", 2.18)
    text(76, 141.4, "HEADPHONES  /  J703 ON FRONT", 2.28, groups[1], 700)
    text(76, 145.5, "Use a stereo breakout. TP9 is PH_L at the tip.", 2.18)
    text(76, 149, "TP10 is PH_R at the ring. Sleeve is ground.", 2.18)
    dst.append("</g></svg>")
    (OUT / "Test-points.svg").write_text("\n".join(dst) + "\n")
