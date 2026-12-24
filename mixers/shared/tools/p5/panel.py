"""One top-assembly panel. Geometry adapted from mixer-claude-routing 0c8162a."""

from boards5 import OUT, NAMES, X, Y, W, H, configure, refill, p, sys, Path

mm = p.FromMM
SHEET = (60, 40)
RAIL, GAP, TAB = 5, 2, 5
PITCH = 0.90
# CV adds a rail above the assembly. The drill and placement origin stays bottom left.
TOP_TABS = {}
LEFT = {"Face": 7, "Engine": 58.73}
SIZE = (115.46, H)
FIDS = [(3.85, 12), (111.61, 17), (3.85, 98)]
TOOLING = 2.0
HOLES = [(2.5, 5), (112.96, 5), (112.96, 105)]
# First stock P4 right edge reversed, then the common break, then Engine right.
STATIONS = [(16.75, 48.75, 80.75), (9.75, 88.75), (7, 105)]
TURNED = {"Face"}


def bites():
    for edge, sign, group in [
        (LEFT["Face"], -1, 0),
        (LEFT["Face"] + W, 1, 1),
        (LEFT["Engine"], -1, 1),
        (LEFT["Engine"] + W, 1, 2),
    ]:
        for y in STATIONS[group]:
            offset = (
                0.13
                if group == 0
                else (
                    0.1
                    if group == 1 and sign == 1
                    else 0.50 if sign == -1 and y == 88.75 else -0.20
                )
            )
            for i in range(-2, 3):
                yield edge + sign * offset, y + PITCH * i


def process_footprint(dest, *, fids=None, holes=None, perforations=None):
    lib = dest / "Process.pretty"
    lib.mkdir(exist_ok=True)
    fn = "P5_Rails"
    body = """(attr board_only exclude_from_pos_files exclude_from_bom)
    (fp_text reference "MH1" (at -9 24)(layer "F.SilkS") hide (effects (font (size 1 1)(thickness 0.15))))
    (fp_text value "Tooling" (at -9 26)(layer "F.Fab") hide (effects (font (size 1 1)(thickness 0.15))))"""
    # Reserve the optical area around each fiducial on the removable rails.
    for x, y in (FIDS if fids is None else fids):
        body += f'\n(fp_circle (center {x:.5f} {y})(end {x+1.05:.5f} {y})(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
        for side in "F":
            body += f'\n(pad "" smd circle (at {x:.5f} {y})(size 1 1)(layers "{side}.Cu" "{side}.Mask")(solder_mask_margin 0.5))'
    holes = HOLES if holes is None else holes
    perforations = bites() if perforations is None else perforations
    for sites, d, mask in [(holes, TOOLING, 0.148), (perforations, 0.6, 0)]:
        for x, y in sites:
            body += f'\n(pad "" np_thru_hole circle (at {x:.5f} {y:.5f})(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask")(solder_mask_margin {mask}))'
    (lib / (fn + ".kicad_mod")).write_text(
        f'(footprint "{fn}" (version 20240108)(generator "pcbnew")(layer "F.Cu")\n{body}\n)\n'
    )

    file = dest / "fp-lib-table"
    file.write_text(
        file.read_text().rstrip()[:-1]
        + ' (lib (name "Process")(type "KiCad")(uri "${KIPRJMOD}/Process.pretty")(options "")(descr "P5 removable tooling")))\n'
    )
    f = p.FootprintLoad(str(lib), fn)
    f.SetFPID(p.LIB_ID("Process", fn))
    f.SetPosition(at(0, 0))
    return f


def at(x, y):
    return p.VECTOR2I(mm(round(x + SHEET[0], 4)), mm(round(y + SHEET[1], 4)))


def shift(board):
    """How far a board moves from its own file into the panel, in KiCad units. Turning over keeps its place."""
    a = at(LEFT[board], 0)
    return p.VECTOR2I(a.x - mm(round(X, 4)), a.y - mm(round(Y, 4)))


def rect(x, y, X, Y):
    s = p.SHAPE_POLY_SET()
    s.NewOutline()
    for q in ((x, y), (X, y), (X, Y), (x, Y)):
        v = at(*q)
        s.Append(v.x, v.y)
    return s


def panel(product="Doseur", revision="A2.10   P5.1"):
    file = configure("Panel")
    project = file.with_suffix(".kicad_pro")
    settings = project.read_bytes()
    folder = OUT
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    for name in NAMES:
        src = p.LoadBoard(str(folder / name / f"{name}.kicad_pcb"))
        by, tag = shift(name), name[0] + "_"
        centre = at(LEFT[name] + W / 2, H / 2)

        def place(item):
            item.Move(by)
            if name in TURNED:
                item.Flip(centre, p.FLIP_DIRECTION_LEFT_RIGHT)
            b.Add(item)

        def net(item):
            """The boards share net names but not copper, so each keeps its own nets in the panel."""
            n = item.GetNetname()
            if not n:
                return None
            if not b.FindNet(tag + n.replace("/", "__")):
                b.Add(p.NETINFO_ITEM(b, tag + n.replace("/", "__")))
            return b.FindNet(tag + n.replace("/", "__"))

        for f in src.GetFootprints():
            g = p.FOOTPRINT(f)
            g.SetParent(b)
            for old, new in zip(f.Pads(), g.Pads()):
                assert old.GetNumber() == new.GetNumber()
                n = net(old)
                new.SetNetCode(0) if n is None else new.SetNet(n)
            place(g)
        for t in src.GetTracks():
            if t.Type() == p.PCB_VIA_T:
                g = p.PCB_VIA(b)
                g.SetPosition(t.GetPosition())
                g.SetWidth(t.GetWidth(p.F_Cu))
                g.SetDrill(t.GetDrillValue())
            else:
                assert t.Type() == p.PCB_TRACE_T
                g = p.PCB_TRACK(b)
                g.SetStart(t.GetStart())
                g.SetEnd(t.GetEnd())
                g.SetWidth(t.GetWidth())
                g.SetLayer(t.GetLayer())
            g.SetNet(net(t))
            place(g)
        for z in src.Zones():
            g = p.ZONE(z)
            g.SetParent(b)
            g.SetNet(net(z))
            place(g)
        for t in src.GetDrawings():
            if t.GetLayer() == p.Edge_Cuts:
                continue
            assert t.Type() == p.PCB_TEXT_T, t.GetClass()
            g = p.PCB_TEXT(t)
            g.SetParent(b)
            place(g)
    # Join the rails, boards and tabs before extracting the routing profile.
    solid = rect(0, 0, RAIL, H)
    solid.BooleanAdd(rect(SIZE[0] - RAIL, 0, SIZE[0], H))
    for x in LEFT.values():
        solid.BooleanAdd(rect(x, 0, x + W, H))
    gaps = [RAIL, LEFT["Face"] + W, LEFT["Engine"] + W]
    for x, TABS in zip(gaps, STATIONS):
        for y in TABS:
            solid.BooleanAdd(rect(x - 0.01, y - TAB / 2, x + GAP + 0.01, y + TAB / 2))
    if TOP_TABS:
        solid.BooleanAdd(rect(0, -RAIL - GAP, SIZE[0], -GAP))
        for x in (0, SIZE[0] - RAIL):
            solid.BooleanAdd(rect(x, -GAP, x + RAIL, 0))
        for x in TOP_TABS.values():
            solid.BooleanAdd(rect(x - TAB / 2, -GAP, x + TAB / 2, 0))
    add_outline(b, solid)
    b.Add(process_footprint(file.parent))
    title = b.GetTitleBlock()
    title.SetTitle(product + "   Economic    Face reversed + Engine")
    title.SetRevision(revision)
    b.SetTitleBlock(title)
    b.GetDesignSettings().SetAuxOrigin(at(0, H))
    p.SaveBoard(str(file), b)
    project.write_bytes(settings)
    return file


def add_outline(b, solid):
    solid.Simplify()
    assert solid.OutlineCount() == 1, "the panel is in pieces"
    for chain in [solid.Outline(0)] + [solid.Hole(0, i) for i in range(solid.HoleCount(0))]:
        n = chain.PointCount()
        for i in range(n):
            s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
            u, v = chain.CPoint(i), chain.CPoint((i + 1) % n)
            s.SetStart(p.VECTOR2I(u.x, u.y))
            s.SetEnd(p.VECTOR2I(v.x, v.y))
            s.SetLayer(p.Edge_Cuts)
            s.SetWidth(mm(0.1))
            b.Add(s)


if __name__ == "__main__":
    refill(panel(), Path(sys.argv[1]))
