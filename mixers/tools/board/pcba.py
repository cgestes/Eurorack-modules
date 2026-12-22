"""KiCad Python: put both B:MIX boards in one panel and write the files for machine assembly.

The machine fills one side only. The control board is turned over in the panel, so that both machine sides are on top.

  pcba.py panel FOLDER          B-MIX-panel.kicad_pcb from the two saved boards in FOLDER
  pcba.py files FOLDER OUTPUT   parts list, placement list and hand-fitting list for that panel
"""
import collections
import csv
import json
import math
import sys
from pathlib import Path
import pcbnew as p
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'NLC/scripts'), str(HERE.parent)]
import build
import design as d
import parts
import values

mm = build.mm
W, H = round(d.OUTLINE[2] - d.OUTLINE[0], 2), round(d.OUTLINE[3] - d.OUTLINE[1], 2)
RAIL, GAP, TAB = 5.0, 2.0, 5.0
LEFT = {'control': RAIL + GAP, 'main': RAIL + 2 * GAP + W}        # left edge of each board in the panel
SIZE = (2 * RAIL + 3 * GAP + 2 * W, H)
SHEET = (60.0, 40.0)                                              # panel corner on the KiCad sheet
TABS = (16.0, 55.0, 94.0)                                         # tab centres, from the top
BITE, PITCH, OUT = 0.6, 1.0, 0.15                                 # breakaway holes: size, pitch, distance outside the board edge
HOLES = [(2.5, 3.5), (2.5, H - 3.5), (SIZE[0] - 2.5, 3.5), (SIZE[0] - 2.5, H - 3.5)]
FIDUCIALS = [(3.85, 9.0), (3.85, H - 9.0), (SIZE[0] - 3.85, 12.0)]   # three, so that the panel fits one way only

NOT_PARTS = ('BITE', 'TOOL', 'FID', 'HOLE', 'TP')            # test points are bare copper, nothing is fitted


def at(x, y):
    return p.VECTOR2I(mm(round(x + SHEET[0], 4)), mm(round(y + SHEET[1], 4)))


TURNED = {b for b in d.BOARDS if d.MACHINE[b] == 'B'}
OTHER = {p.F_Cu: p.B_Cu, p.B_Cu: p.F_Cu, p.In1_Cu: p.In2_Cu, p.In2_Cu: p.In1_Cu}


def shift(board):
    """How far a board moves from its own file into the panel, in KiCad units. Turning over keeps its place."""
    a = at(LEFT[board], 0)
    return p.VECTOR2I(a.x - mm(round(d.OUTLINE[0] + d.OFFSET[0], 4)), a.y - mm(round(d.OUTLINE[1] + d.OFFSET[1], 4)))


def rect(x, y, X, Y):
    s = p.SHAPE_POLY_SET()
    s.NewOutline()
    for q in ((x, y), (X, y), (X, Y), (x, Y)):
        v = at(*q)
        s.Append(v.x, v.y)
    return s


def drill(b, name, holes, size):
    f = p.FOOTPRINT(b)
    f.SetReference(name)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetAttributes(p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_BOARD_ONLY)
    f.SetPosition(at(*holes[0]))
    b.Add(f)
    for q in holes:
        a = p.PAD(f)
        a.SetAttribute(p.PAD_ATTRIB_NPTH)
        a.SetShape(p.PAD_SHAPE_CIRCLE)
        a.SetSize(p.VECTOR2I(mm(size), mm(size)))
        a.SetDrillSize(p.VECTOR2I(mm(size), mm(size)))
        a.SetLayerSet(p.PAD.UnplatedHoleMask())
        f.Add(a)
        a.SetPosition(at(*q))


def panel(folder):
    folder = Path(folder)
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    for name in d.BOARDS:
        src = p.LoadBoard(str(folder / f'B-MIX-{name}.kicad_pcb'))
        by, tag = shift(name), name[0].upper() + ':'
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
            if not b.FindNet(tag + n):
                b.Add(p.NETINFO_ITEM(b, tag + n))
            return b.FindNet(tag + n)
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
    # One outline: rails, boards and tabs together. The gaps stay open at the top and bottom.
    solid = rect(0, 0, RAIL, H)
    solid.BooleanAdd(rect(SIZE[0] - RAIL, 0, SIZE[0], H))
    for x in LEFT.values():
        solid.BooleanAdd(rect(x, 0, x + W, H))
    gaps = [RAIL, LEFT['control'] + W, LEFT['main'] + W]
    for x in gaps:
        for y in TABS:
            solid.BooleanAdd(rect(x - .01, y - TAB / 2, x + GAP + .01, y + TAB / 2))
    solid.Simplify()
    assert solid.OutlineCount() == 1, 'the panel is in pieces'
    for chain in [solid.Outline(0)] + [solid.Hole(0, i) for i in range(solid.HoleCount(0))]:
        n = chain.PointCount()
        for i in range(n):
            s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
            u, v = chain.CPoint(i), chain.CPoint((i + 1) % n)
            s.SetStart(p.VECTOR2I(u.x, u.y))
            s.SetEnd(p.VECTOR2I(v.x, v.y))
            s.SetLayer(p.Edge_Cuts)
            s.SetWidth(mm(.1))
            b.Add(s)
    n = 0
    for x in LEFT.values():
        for edge in (x - OUT, x + W + OUT):
            for y in TABS:
                n += 1
                drill(b, f'BITE{n}', [(edge, y + (i - 2) * PITCH) for i in range(5)], BITE)
    for i, q in enumerate(HOLES, 1):
        drill(b, f'TOOL{i}', [q], 2.0)
    for i, q in enumerate(FIDUCIALS, 1):
        f = p.FootprintLoad(str(build.SHARED / 'Fiducial.pretty'), 'Fiducial_1mm_Mask2mm')
        f.SetFPID(p.LIB_ID('Fiducial', 'Fiducial_1mm_Mask2mm'))
        f.SetReference(f'FID{i}')
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        b.Add(f)
        f.SetPosition(at(*q))
    for layer, s in ((p.F_SilkS, f'B:MIX {values.REV} panel'), (p.B_SilkS, 'JLCJLCJLCJLC')):     # JLCPCB prints its order number there
        t = p.PCB_TEXT(b)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetTextSize(p.VECTOR2I(mm(1.2), mm(1.2)))
        t.SetTextThickness(mm(.18))
        t.SetTextAngleDegrees(90)
        t.SetMirrored(layer == p.B_SilkS)
        t.SetPosition(at(2.5, H / 2))
        b.Add(t)
    b.GetDesignSettings().SetAuxOrigin(at(0, H))                  # zero of the placement list, Gerbers and drill files
    file = build.save(b, 'panel', folder)
    same(p.LoadBoard(str(file)), folder)
    print('B-MIX-panel', f'{SIZE[0]:.2f} x {SIZE[1]:.2f} mm')


def same(b, folder):
    """The copper in the panel is the copper of the two checked boards, moved and turned over as a whole."""
    layers = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)
    def summary(board, name=None):
        """With a name: that part of the panel, moved and turned back to where the board file has it."""
        out, tag = collections.Counter(), name and name[0].upper() + ':'
        back, twice = shift(name) if name else None, name and 2 * at(LEFT[name] + W / 2, 0).x
        def xy(v):
            return (v.x, v.y) if not name else ((twice - v.x if name in TURNED else v.x) - back.x, v.y - back.y)
        def layer(l):
            return OTHER[l] if name in TURNED else l
        def mine(net):
            return not name or net.startswith(tag)
        for f in board.GetFootprints():
            if f.GetReference().startswith(('BITE', 'TOOL', 'FID')) or name and seen[f.GetReference()] != name:
                continue
            for q in f.Pads():
                n = q.GetNetname()
                box = q.GetBoundingBox()
                out['pad', f.GetReference(), q.GetNumber(), xy(q.GetPosition()), box.GetWidth(), box.GetHeight(),
                    tuple(sorted(layer(l) for l in layers if q.IsOnLayer(l))), n[2:] if name else n] += 1
        for t in board.GetTracks():
            n = t.GetNetname()
            if mine(n):
                via = t.Type() == p.PCB_VIA_T
                size = (t.GetWidth(p.F_Cu), t.GetDrillValue()) if via else (t.GetWidth(), layer(t.GetLayer()))
                out['track', size, xy(t.GetStart()), xy(t.GetEnd()), n[2:] if name else n] += 1
        for z in board.Zones():
            n = z.GetNetname()
            if mine(n):
                for l in z.GetLayerSet().Seq():
                    area = z.GetFilledPolysList(l).Area() / 1e12
                    assert area > 1, (n, 'zone is not filled')
                    out['zone', layer(l), n[2:] if name else n, round(area, 1)] += 1
        return out
    sources = {name: p.LoadBoard(str(folder / f'B-MIX-{name}.kicad_pcb')) for name in d.BOARDS}
    seen = {f.GetReference(): name for name, src in sources.items() for f in src.GetFootprints()}
    for name, src in sources.items():
        a, c = summary(src), summary(b, name)
        assert a == c, (name, list((a - c).items())[:4], list((c - a).items())[:4])
        print(name, 'copied exactly:', len(a), 'pads, tracks and zones', '(turned over)' * (name in TURNED))


def fit(ours, theirs):
    """Turn and move that put JLCPCB's footprint on our pads, matched by pad number. Returns angle, x, y, worst error."""
    best = None
    for angle in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(angle))), round(math.sin(math.radians(angle)))
        turned = {n: (c * x - s * y, s * x + c * y) for n, (x, y) in theirs.items()}
        dx, dy = [sum(ours[n][k] - turned[n][k] for n in ours) / len(ours) for k in (0, 1)]
        worst = max(math.hypot(ours[n][0] - turned[n][0] - dx, ours[n][1] - turned[n][1] - dy) for n in ours)
        if best is None or worst < best[3]:
            best = (angle, dx, dy, worst)
    return best


def files(folder, output):
    b = p.LoadBoard(str(Path(folder) / 'B-MIX-panel.kicad_pcb'))
    known = json.loads((HERE / 'jlc-pads.json').read_text())
    zero = b.GetDesignSettings().GetAuxOrigin()
    bom, hand, cpl, worst = collections.defaultdict(list), collections.defaultdict(list), [], {}
    nat = lambda r: (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):]))
    for f in sorted((f for f in b.GetFootprints() if not f.GetReference().startswith(NOT_PARTS)), key=lambda f: nat(f.GetReference())):
        ref, value, shape = f.GetReference(), f.GetValue(), str(f.GetFPID().GetLibItemName())
        if not f.GetAttributes() & p.FP_SMD or value in parts.HAND or f.IsFlipped():
            hand[value, shape].append((ref, 'main' if d.board_of(ref) == 'main' else 'control', 'bottom' if f.IsFlipped() else 'top'))
            continue
        code, maker = parts.JLC[value, shape]
        bom[value, shape, code, maker].append(ref)
        # Seen from the side the part is on, y up. JLCPCB counts angles anticlockwise from there.
        flip = -1 if f.IsFlipped() else 1
        ours = {}
        for q in f.Pads():
            if q.GetNumber():
                v = q.GetPosition()
                ours.setdefault(q.GetNumber(), []).append((flip * (v.x - zero.x) / 1e6, (zero.y - v.y) / 1e6))
        assert all(len(v) == 1 for v in ours.values()), ref
        ours = {n: v[0] for n, v in ours.items()}
        if code in known:
            theirs = known[code]['pads']
            assert set(theirs) == set(ours), (ref, code, 'different pads')
            angle, x, y, error = fit(ours, theirs)
            worst[code] = max(worst.get(code, 0), round(error, 2))
            assert error < .5, (ref, code, 'the footprints do not match', error)
        else:
            assert len(ours) == 2 and ref[0] in 'RCF', (ref, 'needs the JLCPCB pad data')
            (x0, y0), (x1, y1) = ours['1'], ours['2']
            angle, x, y = round(math.degrees(math.atan2(y1 - y0, x1 - x0))) % 180, (x0 + x1) / 2, (y0 + y1) / 2
        cpl.append((ref, f'{flip * x:.3f}mm', f'{y:.3f}mm', 'Bottom' if f.IsFlipped() else 'Top', angle))
        assert 0 < flip * x < SIZE[0] and 0 < y < SIZE[1]
    out = Path(output)
    def table(name, head, rows):
        with open(out / name, 'w', encoding='utf-8', newline='') as f:
            csv.writer(f, lineterminator='\r\n').writerows([head, *rows])
    table('B-MIX-bom.csv', ['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'Manufacturer Part'],
          [(v, ','.join(r), s, c, m) for (v, s, c, m), r in bom.items()])
    table('B-MIX-cpl.csv', ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)
    table('B-MIX-hand.csv', ['Value', 'Quantity', 'Designator', 'Footprint', 'Board', 'Panel side', 'LCSC Part #', 'Part'],
          [(v, len(r), ' '.join(q[0] for q in r), s, ' '.join(sorted({q[1] for q in r})), ' '.join(sorted({q[2] for q in r})),
            *parts.JLC.get((v, s), ('', parts.HAND.get(v, '')))) for (v, s), r in hand.items()])
    placed = [r for v in bom.values() for r in v]
    by_hand = [q[0] for v in hand.values() for q in v]
    everything = {f.GetReference() for f in b.GetFootprints() if not f.GetReference().startswith(NOT_PARTS)}
    assert sorted(placed) == sorted(r[0] for r in cpl) and len(placed) + len(by_hand) == len(set(placed) | set(by_hand)) == len(everything)
    assert {r[3] for r in cpl} == {'Top'}, 'the machine works on one side only'
    small = sum(b.FindFootprintByReference(r).GetAttributes() & p.FP_SMD > 0 for r in by_hand)
    print(f'{len(placed)} parts by machine all on top, {len(bom)} part numbers. By hand: {small} surface-mount, {len(by_hand) - small} through-hole')
    print('worst pad mismatch with the JLCPCB footprint, mm:', worst)


if __name__ == '__main__':
    {'panel': panel, 'files': files}[sys.argv[1]](*sys.argv[2:])
