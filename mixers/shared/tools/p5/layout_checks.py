"""Local layout limits for the production boards and their assembly panels."""

import pcbnew as p


def check_vca_clearance(board, panel=False):
    """Keep In2 supply pours clear of the SSI2164 bodies, input pads and tracks."""
    prefix = "E_" if panel else ""
    names = {prefix + "+12A", prefix + "-12A"}
    rails = [
        (z.GetNetname(), z.GetFilledPolysList(p.In2_Cu))
        for z in board.Zones()
        if z.IsOnLayer(p.In2_Cu) and z.GetNetname() in names
    ]
    assert {net for net, _ in rails} == names and all(r.OutlineCount() for _, r in rails)

    def clear(shape, label):
        for rail, copper in rails:
            assert not copper.Collide(shape, 0), (rail, label)

    refs = ("U701", "U704", "U706")
    for ref in refs:
        box = board.FindFootprintByReference(ref).GetBoundingBox(False, False)
        shape = p.SHAPE_POLY_SET()
        shape.NewOutline()
        x, y = box.GetOrigin()
        u, v = box.GetEnd()
        for a, b in ((x, y), (u, y), (u, v), (x, v)):
            shape.Append(p.VECTOR2I(a, b))
        clear(shape, ref)
    inputs = {f"{prefix}Net-({ref}{unit}-IN)" for ref in refs for unit in "ABCD"}
    for items in (board.GetTracks(), board.GetPads()):
        checked = set()
        for item in items:
            net = item.GetNetname()
            if net in inputs:
                assert item.IsOnLayer(p.F_Cu) and not isinstance(item, p.PCB_VIA)
                shape = p.SHAPE_POLY_SET()
                item.TransformShapeToPolygon(shape, p.F_Cu, 0, p.FromMM(0.001), p.ERROR_OUTSIDE)
                clear(shape, net)
                checked.add(net)
        assert checked == inputs, inputs - checked


def check_send_tabs(board, panel=False):
    """Leave at least 0.50 mm of exposed land clearance for hand-soldering pots."""
    side = p.F_Cu if panel else p.B_Cu
    tabs, passives = [], []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        pot = ref.startswith("RV")
        if not pot and "0402" not in fp.GetFPIDAsString():
            continue
        for pad in fp.Pads():
            if not pad.IsOnLayer(side) or (pot and pad.GetNumber()):
                continue
            poly = p.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(poly, side, 0, p.FromMM(0.001), p.ERROR_OUTSIDE)
            (tabs if pot else passives).append((ref, pad.GetBoundingBox(), poly))
    assert len(tabs) == 36 and passives, len(tabs)
    clearance = p.FromMM(0.50)
    for pot, box, tab in tabs:
        box.Inflate(clearance + p.FromMM(0.002))
        for ref, bounds, pad in passives:
            if box.Intersects(bounds):
                assert not tab.Collide(pad, clearance), (pot, ref)
