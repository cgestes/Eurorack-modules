"""Combine the individually released KiCad boards without rerouting or mirroring."""

import json
import re
import shutil
import sys
import uuid
from pathlib import Path

import pcbnew as p
from assembly import NAMES, ROOT

sys.path[:0] = [str(ROOT), str(ROOT.parent / "tools")]
import fabrication as fab
from boardkit import via_rules


def stable_save(path, b, ids):
    # KiCad orders items by UUID before plotting. Preserve source IDs for
    # tracks and use reproducible ones for new fabrication features.
    def mark(item, key):
        ids[item.m_Uuid.AsString()] = str(
            uuid.uuid5(uuid.NAMESPACE_URL, "Rastouille/" + key)
        )

    for draw in b.GetDrawings():
        if draw.GetLayer() == p.Edge_Cuts:
            mark(draw, f"cut/{xy(draw.GetStart())}/{xy(draw.GetEnd())}")
    fp = b.FindFootprintByReference("MH1")
    mark(fp, "rail")
    for pad in fp.Pads():
        mark(pad, f"process/{xy(pad.GetPosition())}")
    p.SaveBoard(str(path), b)
    data = path.read_text()
    assert len(set(ids.values())) == len(ids)
    data = re.sub(
        r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}",
        lambda m: ids.get(m[0], m[0]),
        data,
    )
    path.write_text(data)
    p.SaveBoard(str(path), p.LoadBoard(str(path)))


# Top view, mm right/down from the finished panel's upper-left.
ORIGIN = (40, 40)
HEIGHT = 110
TAB = 5.28
GAP = 2
RAIL = 5
mm = p.FromMM


def point(x, y):
    return p.VECTOR2I(mm(round(x + ORIGIN[0], 6)), mm(round(y + ORIGIN[1], 6)))


def xy(q):
    return [round(p.ToMM(q.x) - ORIGIN[0], 6), round(p.ToMM(q.y) - ORIGIN[1], 6)]


def rect(x, y, u, v):
    a = p.SHAPE_POLY_SET()
    a.NewOutline()
    for i, j in [(x, y), (u, y), (u, v), (x, v)]:
        q = point(i, j)
        a.Append(q.x, q.y)
    return a


def frame(b, width, boards):
    full = "J" in boards
    solid = rect(0, 0, RAIL, HEIGHT)
    right = round(width - RAIL, 5)
    solid.BooleanAdd(rect(right, 0, width, HEIGHT))
    for x, w, h in boards.values():
        solid.BooleanAdd(rect(x, 0, x + w, h))
    # The right-hand rail widens below J to support Controls at its lower end.
    if full:
        solid.BooleanAdd(rect(171.76, 60, width, HEIGHT))
    bridges = []
    holes = []

    def group(x, stations, edges):
        for y in stations:
            bridges.append([x, y])
            solid.BooleanAdd(rect(x - 0.01, y - TAB / 2, x + GAP + 0.01, y + TAB / 2))
            for sign in edges:
                # The holes stay wholly on the sacrificial side of the final trim line.
                xx = x + 0.4 if sign == 1 else x + GAP - 0.4
                holes.extend(
                    [(round(xx, 4), round(y + 0.96 * i, 4)) for i in range(-2, 3)]
                )

    group(5, [5, 35, 51, 96], [-1])
    group(87.38, [27, 48, 70], [1, -1])
    group(169.76, [14, 42], [1, -1] if full else [1])
    group(169.76, [95], [1])
    if full:
        group(203.76, [12, 44], [1])
    solid.Simplify()
    assert solid.OutlineCount() == 1
    contours = []
    for chain in [solid.Outline(0)] + [
        solid.Hole(0, i) for i in range(solid.HoleCount(0))
    ]:
        n = chain.PointCount()
        pts = [chain.CPoint(i) for i in range(n)]
        contours.append([xy(q) for q in pts])
        for a, z in zip(pts, pts[1:] + pts[:1]):
            s = p.PCB_SHAPE(b)
            s.SetShape(p.SHAPE_T_SEGMENT)
            s.SetStart(p.VECTOR2I(a.x, a.y))
            s.SetEnd(p.VECTOR2I(z.x, z.y))
            s.SetLayer(p.Edge_Cuts)
            s.SetWidth(mm(0.1))
            b.Add(s)
    fids = [(3.85, 15), (width - 3.85, 23), (width - 3.85, 95)]
    tools = [(2.5, 6), (2.5, 104), (width - 2.5, 6)]
    return {
        "bridges": bridges,
        "perforations": holes,
        "tooling": tools,
        "fiducials": fids,
        "contours": contours,
    }


def process(b, work, details):
    lib = work / "Process.pretty"
    lib.mkdir(exist_ok=True)
    name = "Carrier"
    items = [
        "(attr board_only exclude_from_pos_files exclude_from_bom)",
        '(fp_text reference "MH1" (at 0 0) (layer "F.SilkS") hide (effects (font (size 1 1)(thickness 0.15))))',
        '(fp_text value "Carrier" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1)(thickness 0.15))))',
    ]
    for x, y in details["fiducials"]:
        items.append(
            f'(pad "" smd circle (at {x:.5f} {y})(size 1 1)(layers "B.Cu" "B.Mask")(solder_mask_margin 0.5))'
        )
        items.append(
            f'(fp_circle (center {x:.5f} {y})(end {x + 1.05:.5f} {y})(stroke(width 0.05)(type default))(fill none)(layer "B.CrtYd"))'
        )
    for key, d in [("perforations", 0.6), ("tooling", 2)]:
        for x, y in details[key]:
            items.append(
                f'(pad "" np_thru_hole circle (at {x:.5f} {y:.5f})(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask"))'
            )
    (lib / (name + ".kicad_mod")).write_text(
        '(footprint "Carrier" (version 20240108)(generator "pcbnew")(layer "F.Cu")\n'
        + "\n".join(items)
        + "\n)\n"
    )
    f = p.FootprintLoad(str(lib), name)
    f.SetFPID(p.LIB_ID("Process", name))
    f.SetPosition(point(0, 0))
    b.Add(f)


def compose(work, full, eco=False):
    alljobs = json.loads((ROOT / "production/boards/verified.json").read_text())
    if eco:
        assert full
        alljobs[NAMES["J"]].update(
            source="modules/rastouille-j/hardware/Rastouille-J-Set/Rastouille-J.kicad_pcb",
            layers=4,
        )
        for key in ("Core", "Panel"):
            alljobs[NAMES[key]]["source"] = (
                f"modules/rastouille/hardware/Rastouille-Eco-{key}/Rastouille-{key}.kicad_pcb"
            )
    boards = {"Core": (7, 80.38, 110), "Panel": (89.38, 80.38, 110)}
    if full:
        boards["J"] = (171.76, 32, 58)
    width = 210.76 if full else 176.76
    work.mkdir(parents=True, exist_ok=True)
    path = work / "Rastouille.kicad_pcb"
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    b.GetDesignSettings().SetAuxOrigin(point(0, HEIGHT))
    refs = {}
    ids = {}
    drills = {}
    envelope = {}
    libraries = ["Process"]
    source_vias = 0
    for key, (x, w, h) in boards.items():
        src = ROOT / alljobs[NAMES[key]]["source"]
        if key != "Core":
            libraries.append(key)
            shutil.copytree(
                src.parent / "Rastouille.pretty",
                work / (key + ".pretty"),
                dirs_exist_ok=True,
            )
        # Read holes from the independent source in its own coordinate system.
        fab.native(src, work, alljobs[NAMES[key]]["layers"], 0)
        data = json.loads((work / "native.json").read_text())
        source_vias += data["vias"]
        ((left, _, _, bottom),) = data["rectangles"]
        drills[key] = {
            kind: [[u - left, bottom - v, *rest] for u, v, *rest in holes]
            for kind, holes in data["holes"].items()
        }
        a = p.LoadBoard(str(src))
        (edge,) = [s for s in a.GetDrawings() if s.GetLayer() == p.Edge_Cuts]
        assert edge.GetShape() == p.SHAPE_T_RECT
        start = edge.GetStart()
        end = edge.GetEnd()
        turn = key == "J"
        assert (p.ToMM(end.x - start.x), p.ToMM(end.y - start.y)) == (
            (h, w) if turn else (w, h)
        )
        delta = point(x + w if turn else x, 0) - start

        def put(item, turn=turn, start=start, delta=delta):
            if turn:
                item.Rotate(start, p.EDA_ANGLE(-90, p.DEGREES_T))
            item.Move(delta)
            b.Add(item)

        def connect(item, original, key=key):
            n = original.GetNetname()
            if not n:
                item.SetNetCode(0)
                return
            name = key + "_" + n
            if not b.FindNet(name):
                b.Add(p.NETINFO_ITEM(b, name))
            item.SetNet(b.FindNet(name))

        for fp in a.GetFootprints():
            g = p.FOOTPRINT(fp)
            g.SetParent(b)
            ref = g.GetReference()
            assert ref not in refs, ref
            refs[ref] = key
            if fp.GetFPIDAsString().startswith("Rastouille:"):
                g.SetFPID(p.LIB_ID(key, fp.GetFPIDAsString().split(":")[1]))
            for pad, copy in zip(fp.Pads(), g.Pads()):
                assert pad.GetNumber() == copy.GetNumber()
                connect(copy, pad)
            put(g)
            bb = g.GetBoundingBox(False, False)
            envelope[ref] = xy(bb.GetOrigin()) + xy(bb.GetEnd())
        for t in a.GetTracks():
            if isinstance(t, p.PCB_VIA):
                g = p.PCB_VIA(b)
                g.SetPosition(t.GetPosition())
                g.SetWidth(t.GetWidth(p.F_Cu))
                g.SetDrill(t.GetDrillValue())
                g.SetLayerPair(p.F_Cu, p.B_Cu)
            else:
                assert t.Type() == p.PCB_TRACE_T
                g = p.PCB_TRACK(b)
                g.SetStart(t.GetStart())
                g.SetEnd(t.GetEnd())
                g.SetWidth(t.GetWidth())
                g.SetLayer(t.GetLayer())
            ids[g.m_Uuid.AsString()] = t.m_Uuid.AsString()
            connect(g, t)
            put(g)
        for z in a.Zones():
            g = p.ZONE(z)
            g.SetParent(b)
            connect(g, z)
            put(g)
        for t in a.GetDrawings():
            if t.GetLayer() == p.Edge_Cuts:
                continue
            assert t.Type() == p.PCB_TEXT_T, t.GetClass()
            g = p.PCB_TEXT(t)
            g.SetParent(b)
            put(g)
    details = frame(b, width, boards)
    process(b, work, details)
    (work / "fp-lib-table").write_text(
        "(fp_lib_table (version 7)\n"
        + "".join(
            f'(lib (name "{lib}")(type "KiCad")(uri "${{KIPRJMOD}}/{lib}.pretty")(options "")(descr ""))\n'
            for lib in libraries
        )
        + ")\n"
    )
    stable_save(path, b, ids)
    # Saving a new board writes KiCad defaults into the project. Apply the
    # actual host constraints after that save, including the via-hole rule.
    core = ROOT / alljobs[NAMES["Core"]]["source"]
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(core.with_suffix(ext), path.with_suffix(ext))
    b = p.LoadBoard(str(path))
    via_rules.require_rule(work, path.stem)
    gap = via_rules.measure(b)
    assert gap["offenders"] == [] and gap["tightest_hole_to_smd_pad_mm"] >= 0.2
    assert gap["vias"] == source_vias
    if not eco:
        assert gap["vias"] == (830 if full else 822)

    def plot(q):
        x, y = xy(q)
        return [x, round(HEIGHT - y, 6)]

    parts = {}
    for f in b.GetFootprints():
        if f.GetReference() == "MH1":
            continue
        pads = [
            {
                "n": t.GetNumber(),
                "xy": plot(t.GetPosition()),
                "paste": t.IsOnLayer(p.B_Paste),
                "net": t.GetNetname(),
            }
            for t in f.Pads()
        ]
        parts[f.GetReference()] = {
            "pads": pads,
            "foot": f.GetFPIDAsString().split(":")[-1],
            "xy": plot(f.GetPosition()),
            "bottom": f.IsFlipped(),
        }
    assert refs.keys() == parts.keys()
    details.update(
        width=width,
        tab=TAB,
        gap=GAP,
        height=HEIGHT,
        boards=boards,
        parts=parts,
        drills=drills,
        boxes=envelope,
        refs=refs,
        via_gap=gap["tightest_hole_to_smd_pad_mm"],
        vias=gap["vias"],
    )
    (work / "plan.json").write_text(json.dumps(details))


if __name__ == "__main__":
    compose(Path(sys.argv[1]), sys.argv[2] in ("full", "eco"), sys.argv[2] == "eco")
