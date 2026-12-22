"""KiCad Python: check both saved boards against the schematic netlist, independently of build.py's data.

  check.py NETLIST.xml FOLDER REPORT.json

Run after `kicad-cli pcb drc`. DRC covers clearances and open connections. This covers what DRC cannot see:
that the two boards together are the schematic, that they plug into each other, and the PCB-DESIGN.md rules.
"""
import collections
import csv
import hashlib
import heapq
import json
import math
import sys
from pathlib import Path
import pcbnew as p
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'NLC/scripts'), str(HERE.parent)]
import design as d
import labels
import values
import via_rules
from netlist import load

STACK = {'J709': 'J710', 'J711': 'J712'}
mm = lambda v: v / 1e6


def pos(item):
    v = item.GetPosition()
    return mm(v.x) - d.OFFSET[0], mm(v.y) - d.OFFSET[1]


def copper(b, net, least=0):
    """The vias, the pads and the tracks of a net, at least this wide. Tracks come as {point: [(point, mm of track)]}."""
    tracks, vias = [], []
    for t in b.GetTracks():
        if t.GetNetname() == net and (t.Type() == p.PCB_VIA_T or t.GetWidth() >= round(least * 1e6)):
            (vias if t.Type() == p.PCB_VIA_T else tracks).append(t)
    pads = [(f.GetReference(), q.GetNumber(), q) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == net]
    xy = lambda v: (v.x / 1e6, v.y / 1e6)
    ends = [(xy(t.GetStart()), xy(t.GetEnd())) for t in tracks]
    links = collections.defaultdict(list)
    def link(u, v, length):
        links[u].append((v, length))
        links[v].append((u, length))
    for i, (t, (a, e)) in enumerate(zip(tracks, ends)):
        size = math.dist(a, e)
        def along(c):
            """Position on the track nearest to a point, and the distance to it."""
            s = 0 if size == 0 else min(size, max(0, ((c[0] - a[0]) * (e[0] - a[0]) + (c[1] - a[1]) * (e[1] - a[1])) / size))
            q = a if size == 0 else (a[0] + (e[0] - a[0]) * s / size, a[1] + (e[1] - a[1]) * s / size)
            return s, math.dist(q, c), q
        stops = [(0, (i, 0)), (size, (i, 1))]
        for j, other in enumerate(ends):
            if j != i and tracks[j].GetLayer() == t.GetLayer():
                stops += [(along(c)[0], (j, k)) for k, c in enumerate(other) if along(c)[1] < .01]
        for j, v in enumerate(vias):
            s, gap, _ = along(xy(v.GetPosition()))
            if gap < d.VIA / 2:
                stops.append((s, ('via', j)))
        for ref, number, q in pads:
            if q.IsOnLayer(t.GetLayer()):
                for c in (xy(q.GetPosition()), a, e):
                    s, _, near = along(c)
                    if q.HitTest(p.VECTOR2I(round(near[0] * 1e6), round(near[1] * 1e6))):
                        stops.append((s, (ref, number)))
                        break
        stops.sort(key=lambda q: q[0])
        for (s, u), (r, v) in zip(stops, stops[1:]):
            link(u, v, r - s)
    return vias, pads, links


def reach(links, start):
    """{point: mm of track} from the nearest of the starting points."""
    far = {k: 0 for k in start}
    queue = [(0, str(k), k) for k in far]
    while queue:
        length, _, u = heapq.heappop(queue)
        if length <= far[u]:
            for v, more in links[u]:
                if length + more < far.get(v, 1e9):
                    far[v] = length + more
                    heapq.heappush(queue, (far[v], str(v), v))
    return far


def feeds(b, net, plane):
    """{(ref, pad): mm of track} from the nearest via into the plane to every pad of a supply net."""
    vias, pads, links = copper(b, net)
    far = reach(links, [('via', j) for j, v in enumerate(vias) if plane.Contains(v.GetPosition())])
    return {(r, n): far[r, n] for r, n, _ in pads if (r, n) in far}


def run(b, net, one, other):
    """mm of track between two (ref, pad) of a net."""
    return reach(copper(b, net)[2], [one])[other]


def references(b, name):
    """Every larger part has its reference beside it on the silkscreen, clear of pads, parts and other printing."""
    named = [f for f in b.GetFootprints() if f.GetReference().startswith(('U', 'J', 'D', 'Q', 'SW', 'RV', 'TP')) or 'CP_Elec' in f.GetFPIDAsString()]
    out = dict(printed=len(named), smallest_mm=9, farthest=[], directions={}, over_a_via=0)
    vias = [p.SHAPE_CIRCLE(t.GetPosition(), t.GetDrillValue() // 2) for t in b.GetTracks() if t.Type() == p.PCB_VIA_T]
    ink = [(f.GetReference(), f.IsFlipped(), f.Reference().GetEffectiveTextShape()) for f in named]
    ink += [(t.GetText(), t.GetLayer() == p.B_SilkS, t.GetEffectiveTextShape()) for t in b.GetDrawings() if t.GetLayer() in (p.F_SilkS, p.B_SilkS)]
    ink += [(f.GetValue(), f.IsFlipped(), f.Value().GetEffectiveTextShape()) for f in named if f.GetReference() in d.TEST_PADS]
    edge = b.GetBoardEdgesBoundingBox()
    for i, f in enumerate(named):
        ref, back, shape = ink[i]
        t = f.Reference()
        copper_, silk = (p.B_Cu, p.B_SilkS) if back else (p.F_Cu, p.F_SilkS)
        assert t.IsVisible() and t.GetLayer() == silk and t.IsMirrored() == back, (name, ref, 'reference is not printed on its own side')
        height, stroke, angle = mm(t.GetTextHeight()), mm(t.GetTextThickness()), t.GetTextAngleDegrees() % 360
        assert height >= .8 and stroke >= .15 and angle in (0, 90), (name, ref, height, stroke, angle)
        for g in b.GetFootprints():
            for q in g.Pads():
                if q.IsOnLayer(copper_) or q.HasHole():
                    assert not shape.Collide(q.GetEffectiveShape(copper_), 100000), (name, ref, 'printed on pad', g.GetReference(), q.GetNumber())
            if g.IsFlipped() == back and not g.GetReference().startswith('HOLE'):
                assert labels.apart(labels.rect(shape.BBox()), labels.body(g)) > 0, (name, ref, 'printed under', g.GetReference())
        for j, (other, side, ink_) in enumerate(ink):
            assert j == i or side != back or not shape.Collide(ink_, 100000), (name, ref, 'touches', other)
        box = shape.BBox()
        assert edge.Contains(box.GetPosition()) and edge.Contains(box.GetEnd()), (name, ref, 'off the board')
        out['smallest_mm'] = min(out['smallest_mm'], height)
        out['farthest'].append((round(labels.apart(labels.rect(box), labels.body(f)), 2), ref))
        out['directions'].setdefault('back' if back else 'front', set()).add(int(angle))
        out['over_a_via'] += any(shape.Collide(v, 0) for v in vias)
    out['farthest'] = sorted(out['farthest'], reverse=True)[:4]
    assert out['farthest'][0][0] <= labels.FAR, (name, out['farthest'])
    out['directions'] = {k: sorted(v) for k, v in out['directions'].items()}
    return out


def test_pads(b, name):
    """Bare pads on the rear, each on the net printed beside it, with no solder paste and in no parts list.
    A probe tip on one of them reaches no other bare copper: that takes 1 mm. Vias are under the solder mask."""
    out, mask = {}, []
    assert b.GetDesignSettings().m_TentViasBack and not any(t.Type() == p.PCB_VIA_T and t.GetBackTentingMode() == p.TENTING_MODE_NOT_TENTED for t in b.GetTracks())
    for f in b.GetFootprints():
        mask += [(f.GetReference() + '.' + q.GetNumber(), q.GetEffectiveShape(p.B_Cu)) for q in f.Pads() if q.IsOnLayer(p.B_Mask) or q.HasHole()]
    for f in b.GetFootprints():
        ref = f.GetReference()
        if not ref.startswith('TP'):
            continue
        q, = f.Pads()
        (x, y), net = pos(f), q.GetNetname()
        assert f.GetValue() == net == values.TEST_POINTS[ref], (ref, f.GetValue(), net)
        assert q.GetShape() == p.PAD_SHAPE_CIRCLE and mm(q.GetSizeX()) == d.TEST_PAD and not q.HasHole(), ref
        assert f.IsFlipped() and q.IsOnLayer(p.B_Cu) and q.IsOnLayer(p.B_Mask) and not q.IsOnLayer(p.B_Paste), (ref, 'not a bare pad on the rear')
        assert f.GetAttributes() & p.FP_EXCLUDE_FROM_BOM and f.GetAttributes() & p.FP_EXCLUDE_FROM_POS_FILES, (ref, 'listed as a part')
        t = f.Value()
        assert t.IsVisible() and t.GetLayer() == p.B_SilkS and t.IsMirrored() and t.GetTextAngleDegrees() == 0 and mm(t.GetTextHeight()) == 1, (ref, 'net name not printed')
        assert labels.apart(labels.rect(t.GetEffectiveTextShape().BBox()), labels.body(f)) < 1, (ref, 'net name is too far away')
        near = min((mm(s.GetClearance(q.GetEffectiveShape(p.B_Cu))), other) for other, s in mask if other != ref + '.1')
        assert near[0] >= d.TEST_PAD_CLEAR, (ref, 'a probe could touch', near)
        u, v, U, V = d.CABLE
        assert not (u < x < U and v < y < V), (ref, 'under the power cable')
        out[ref] = [net, round(x, 2), round(y, 2), round(near[0], 2), near[1]]
    return dict(sorted(out.items(), key=lambda v: int(v[0][2:])))


def grounded(b, poly):
    """Per piece of copper: its area, and how many ground vias and ground pins go through it."""
    holes = [t.GetPosition() for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname() == 'GND']
    holes += [q.GetPosition() for f in b.GetFootprints() for q in f.Pads() if q.HasHole() and q.GetNetname() == 'GND']
    return sorted(([round(abs(poly.Outline(i).Area()) / 1e12, 1), sum(poly.Outline(i).PointInside(h) for h in holes)] for i in range(poly.OutlineCount())), reverse=True)


def quiet(b, name):
    """Distance on In2 from the supplies to the rear copper, vias and pins of the nodes that must not pick anything up."""
    supplies = [z.GetFilledPolysList(p.In2_Cu) for z in b.Zones() if z.IsOnLayer(p.In2_Cu) and z.GetNetname() != 'GND']
    copper = [t for t in b.GetTracks() if d.QUIET.fullmatch(t.GetNetname()) and t.IsOnLayer(p.B_Cu)]
    copper += [q for f in b.GetFootprints() for q in f.Pads() if d.QUIET.fullmatch(q.GetNetname()) and q.IsOnLayer(p.B_Cu)]
    near, worst = [], None
    for gap in (d.QUIET_KEEP, d.QUIET_GAP):
        near = [(t.GetNetname(), *[round(v, 1) for v in pos(t)]) for t in copper if any(s.Collide(t.GetEffectiveShape(p.B_Cu), round(gap * 1e6)) for s in supplies)]
        worst = worst if worst is not None else near
    assert not worst, (name, 'a supply is behind a quiet node', worst[:8])
    vias, length = collections.Counter(), collections.Counter()
    for t in b.GetTracks():
        if d.QUIET.fullmatch(t.GetNetname()):
            vias[t.GetNetname()] += t.Type() == p.PCB_VIA_T
            length[t.GetNetname()] += mm(t.GetLength()) if t.Type() != p.PCB_VIA_T else 0
    return dict(nets=len(length), rear_items=len(copper), closest_to_a_supply_mm=f'over {d.QUIET_KEEP}' if near else f'over {d.QUIET_GAP}',
                vias=sum(vias.values()), longest_mm=sorted(((round(v, 1), n) for n, v in length.items()), reverse=True)[:6])


def main(netlist, folder, report):
    parts, nets = load(netlist)
    net_of = {(r, n): name for name, pins in nets.items() for r, n in pins}
    boards = {b: p.LoadBoard(str(Path(folder) / f'B-MIX-{b}.kicad_pcb')) for b in d.BOARDS}
    out, where = {'schematic_sha256': d.schematic_digest()}, {}

    # 1. The two boards together are the schematic: every part once, same value, footprint and net on every pad.
    seen = {}
    for name, b in boards.items():
        holes = [f for f in b.GetFootprints() if f.GetReference().startswith('HOLE')]
        assert sorted(tuple(round(v, 3) for v in pos(f)) for f in holes) == sorted(d.SPACERS), (name, 'spacer holes')
        for f in b.GetFootprints():
            ref = f.GetReference()
            if f in holes:
                continue
            assert ref not in seen, (ref, 'on both boards')
            seen[ref] = name
            where[ref] = f
            assert (f.GetValue(), f.GetFPIDAsString()) == parts[ref], (ref, f.GetValue(), f.GetFPIDAsString(), parts[ref])
            pads = {q.GetNumber() for q in f.Pads() if q.GetNumber()}
            assert pads == {n for r, n in net_of if r == ref}, ref
            for q in f.Pads():
                if q.GetNumber():
                    assert q.GetNetname() == net_of[ref, q.GetNumber()], (ref, q.GetNumber(), q.GetNetname())
    assert set(seen) == set(parts), set(parts) ^ set(seen)

    # 2. The stack: same hole position and net on both boards, facing sides, and every crossing net has a pin.
    crossing = {n for n, pins in nets.items() if len({seen[r] for r, _ in pins if r not in {*STACK, *STACK.values()}}) > 1}
    carried = set()
    for low, high in STACK.items():
        a, b = where[low], where[high]
        assert (seen[low], seen[high], a.IsFlipped(), b.IsFlipped()) == ('control', 'main', True, False)
        for q in a.Pads():
            m = b.FindPadByNumber(q.GetNumber())
            assert math.dist(pos(q), pos(m)) < .001 and q.GetNetname() == m.GetNetname(), (low, q.GetNumber())
            carried.add(q.GetNetname())
    assert crossing == carried, crossing ^ carried
    out['stack'] = dict(pins=sum(len(where[r].Pads()) for r in STACK), nets=len(carried))

    # 3. Panel parts at the panel centres.
    with open(d.MIXERS / 'kicad/Panel-map.csv', encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['module'] == 'B-MIX']
    for r in rows:
        refs = r['symbol_refs'].split()
        x = [pos(where[q]) for q in refs]
        c = [sum(v) / len(x) for v in zip(*x)]
        assert math.dist(c, (float(r['x_mm']), float(r['y_mm']))) < .01, (r['panel_id'], c)
        assert all(seen[q] == 'control' and not where[q].IsFlipped() for q in refs)
    out['panel_sites'] = len(rows)

    for name, b in boards.items():
        res = out[name] = {}
        file = Path(folder) / f'B-MIX-{name}.kicad_pcb'
        res['sha256'] = hashlib.sha256(file.read_bytes()).hexdigest()
        box = b.GetBoardEdgesBoundingBox()
        res['size_mm'] = [round(mm(box.GetWidth()) - .1, 2), round(mm(box.GetHeight()) - .1, 2)]
        assert res['size_mm'] == [49.28, 110.0], res['size_mm']

        # 4. No drilled via in or at a solder pad.
        vias = via_rules.measure(b)
        assert vias['vias_in_smd_pads'] == 0, vias['offenders']
        rules = (Path(folder) / f'B-MIX-{name}.kicad_dru').read_text()
        assert rules.startswith(via_rules.TEXT) and 'Silkscreen to pad' in rules, (name, 'the DRC rules are missing or altered')
        res['vias'] = vias['vias']
        res['via_hole_to_pad_mm'] = vias['tightest_hole_to_smd_pad_mm']

        # 4a. JLCPCB: 0.45 mm between the holes of two plated pins or of a pin and a via, 0.2 mm between vias.
        drills = [(pos(t), mm(t.GetDrillValue()), 'via') for t in b.GetTracks() if t.Type() == p.PCB_VIA_T]
        pins = [(q, f.GetReference() + '.' + q.GetNumber()) for f in b.GetFootprints() for q in f.Pads() if q.HasHole() and q.GetAttribute() == p.PAD_ATTRIB_PTH]
        near = min((mm(q.GetEffectiveHoleShape().GetClearance(p.SHAPE_CIRCLE(p.VECTOR2I(round((c[0] + d.OFFSET[0]) * 1e6), round((c[1] + d.OFFSET[1]) * 1e6)), 0))) - size / 2, r)
                   for q, r in pins for c, size, _ in drills)
        assert near[0] >= .449, (name, 'a via hole is too close to a pin hole', near)
        slots = [(max(s) / min(s), f.GetReference(), q.GetNumber()) for f in b.GetFootprints() for q in f.Pads()
                 if q.GetAttribute() == p.PAD_ATTRIB_PTH for s in [(q.GetDrillSize().x, q.GetDrillSize().y)] if s[0] != s[1]]
        if slots:                                            # JLCPCB: a plated slot is at least twice as long as wide
            res['plated_slots'], res['slot_length_to_width'] = len(slots), round(min(slots)[0], 2)
            assert min(slots)[0] >= 2, (name, 'a plated slot is too short', sorted(slots)[:4])
        drills.sort()
        res['via_hole_to_pin_hole_mm'] = round(near[0], 3)
        res['via_hole_to_via_hole_mm'] = round(min(math.dist(a[0], c[0]) - (a[1] + c[1]) / 2 for i, a in enumerate(drills) for c in drills[i + 1:i + 60]), 3)
        assert res['via_hole_to_via_hole_mm'] >= .25

        # 4b. Room for the assembly line. JLCPCB asks for 2.5 mm from the component body to the board edge.
        edge = b.GetBoardEdgesBoundingBox()
        def margin(q):                                       # .05: half the outline width
            return mm(min(q.GetLeft() - edge.GetLeft(), q.GetTop() - edge.GetTop(), edge.GetRight() - q.GetRight(), edge.GetBottom() - q.GetBottom())) - .05
        body, pads = [], []
        for f in b.GetFootprints():
            if f.GetAttributes() & p.FP_SMD:
                shapes = [g for g in f.GraphicalItems() if g.GetLayer() in (p.F_Fab, p.B_Fab) and g.GetClass() == 'PCB_SHAPE']
                assert shapes, (f.GetReference(), 'no body outline')
                body.append((min(margin(g.GetBoundingBox()) for g in shapes), f.GetReference()))
                pads.append((min(margin(q.GetBoundingBox()) for q in f.Pads()), f.GetReference()))
        assert min(body)[0] >= d.EDGE_SMD, sorted(body)[:10]
        res['smd_body_to_edge_mm'], res['smd_pad_to_edge_mm'] = [round(min(v)[0], 3) for v in (body, pads)]

        # 4c. One side for the assembly machine. The hand-soldered exceptions are listed in design.py.
        for f in b.GetFootprints():
            if f.GetAttributes() & p.FP_SMD and f.GetReference() not in d.HAND_REAR and not f.GetValue() in ('GREEN', 'RED'):
                assert ('B' if f.IsFlipped() else 'F') == d.MACHINE[name], (f.GetReference(), 'wrong side for the machine')

        # 4d. Only ground copper under the screw heads and spacers, and no part within reach.
        holes = [f for f in b.GetFootprints() if f.GetReference().startswith('HOLE')]
        for hole in holes:
            c = hole.GetPosition()
            for t in b.GetTracks():
                gap = mm(t.GetEffectiveShape().GetClearance(p.SHAPE_CIRCLE(c, 0)))
                assert gap >= d.SPACER_KEEP - .01, (name, hole.GetReference(), t.GetNetname(), gap)
            for f in b.GetFootprints():
                for q in f.Pads() if f not in holes else ():
                    shapes = [q.GetEffectiveShape(l) for l in (p.F_Cu, p.B_Cu) if q.IsOnLayer(l)]
                    if q.HasHole():
                        shapes.append(q.GetEffectiveHoleShape())
                    gap = min((mm(s.GetClearance(p.SHAPE_CIRCLE(c, 0))) for s in shapes), default=99)    # 99: solder paste only
                    assert gap >= d.SPACER_KEEP - .01, (name, hole.GetReference(), f.GetReference(), gap)

        # 4e. Test pads and printed references.
        res['test_pads'] = test_pads(b, name)
        res['references'] = references(b, name)

        # 5. Planes: one GND island on In1, no signal tracks on the inner layers. Ground on In2 may be in several pieces,
        # each tied to In1 by several vias or ground pins.
        inner = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetLayer() in (p.In1_Cu, p.In2_Cu)]
        assert not inner, 'track on a plane layer'
        for z in b.Zones():
            for layer in z.GetLayerSet().Seq():
                if layer in (p.In1_Cu, p.In2_Cu):
                    poly = z.GetFilledPolysList(layer)
                    areas = sorted((abs(poly.Outline(i).Area()) / 1e12 for i in range(poly.OutlineCount())), reverse=True)
                    planes = res.setdefault('planes', {})
                    if layer == p.In2_Cu and z.GetNetname() == 'GND':
                        area, ties = grounded(b, poly)[0]
                        planes.setdefault('In2.Cu GND', []).append(dict(copper_mm2=round(area), ground_vias_and_pins=ties))
                        assert ties >= 2 and area / ties < 20, (name, 'ground on In2 is poorly tied', area, ties)
                    else:
                        planes[f'{b.GetLayerName(layer)} {z.GetNetname()}'] = dict(copper_mm2=round(areas[0]), stubs_mm2=[round(a, 2) for a in areas[1:]])
                    # A thermal spoke can end up cut off beside a via. That stub is under 0.5 mm2 and joins no parts.
                    assert max(areas[1:], default=0) < .5, (name, z.GetNetname(), areas)
        assert 'In1.Cu GND' in res['planes']

        # 5b. Quiet nodes: on the rear, and wherever they pass through the board, the copper behind them on In2 is ground.
        res['quiet_nets'] = quiet(b, name)

        # 6. Bypass capacitors: straight distance from capacitor pad to the chip's supply pin and to its ground via,
        # and the track between capacitor and pin.
        gnd = [pos(t) for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname() == 'GND']
        rows = []
        for cap, chip in d.BYPASS.items():
            if seen[cap] != name:
                continue
            assert seen[chip] == name
            c, u = where[cap], where[chip]
            rail = c.FindPadByNumber('1').GetNetname()
            pin = d.SUPPLY[parts[chip][0]][rail]
            q = u.FindPadByNumber(pin)
            assert q.GetNetname() == rail, (chip, pin)
            rows.append((round(math.dist(pos(q), pos(c.FindPadByNumber('1'))), 2),
                         round(min(math.dist(pos(c.FindPadByNumber('2')), v) for v in gnd), 2),
                         cap, chip + '.' + pin, round(run(b, rail, (cap, '1'), (chip, pin)), 2), 'same side' if c.IsFlipped() == u.IsFlipped() else 'opposite side'))
        res['bypass_worst'] = sorted(rows, reverse=True)[:6]
        res['bypass_ground_via_worst'] = max(r[1] for r in rows)
        assert max(r[0] for r in rows) <= d.BYPASS_REACH and max(r[1] for r in rows) <= d.BYPASS_GROUND, (name, sorted(rows, reverse=True)[:4], sorted(rows, key=lambda r: -r[1])[:4])
        res['bypass_track_worst'] = sorted(((r[4], r[2], r[3]) for r in rows), reverse=True)[:6]
        assert max(r[4] for r in rows) <= d.BYPASS_RUN, (name, res['bypass_track_worst'])
        if 'U712' in where and seen['U712'] == name:         # the regulator's heat goes through the vias beside its tab
            tab = max(where['U712'].Pads(), key=lambda q: q.GetBoundingBox().GetWidth()).GetBoundingBox()
            res['regulator_tab_vias'] = sum(max(mm(tab.GetLeft()) - d.OFFSET[0] - x, x + d.OFFSET[0] - mm(tab.GetRight()), mm(tab.GetTop()) - d.OFFSET[1] - y, y + d.OFFSET[1] - mm(tab.GetBottom())) < 1 for x, y in gnd)
            assert res['regulator_tab_vias'] >= 12
        rest = [(round(min(math.dist(pos(where[c].FindPadByNumber('2')), v) for v in gnd), 2), c) for c in d.SUPPLY_CAPS if seen[c] == name]
        if rest:                                             # the other capacitors at the power entry and the regulator
            assert all(where[c].FindPadByNumber('2').GetNetname() == 'GND' for _, c in rest)
            res['supply_cap_ground_via_worst'] = sorted(rest, reverse=True)[:3]
            assert max(rest)[0] <= d.BYPASS_GROUND, (name, sorted(rest, reverse=True))
        res['bypass_opposite_side'] = sum(r[5] != 'same side' for r in rows)

        # 6b. Copper between each chip's supply pin and its plane.
        long = []
        for z in b.Zones():
            rail = z.GetNetname()
            if rail in d.RAILS:
                pins = {(chip, pin[rail]) for chip, pin in ((r, d.SUPPLY.get(parts[r][0], {})) for r in seen if seen[r] == name) if rail in pin}
                fed = feeds(b, rail, z.GetFilledPolysList(z.GetFirstLayer()))
                assert pins <= set(fed), (name, rail, pins - set(fed))
                long += [(round(fed[q], 1), rail, '.'.join(q)) for q in pins]
        res['supply_feed_worst_mm'] = sorted(long, reverse=True)[:6]
        assert max(long)[0] <= d.FEED, sorted(long, reverse=True)[:12]

        # 7. Supply tracks: length by width.
        wide = collections.Counter()
        for t in b.GetTracks():
            if t.Type() != p.PCB_VIA_T and t.GetNetname() in d.POWER_NETS:
                wide[round(mm(t.GetWidth()), 2)] += mm(t.GetLength())
        res['supply_track_mm_by_width'] = {str(k): round(v, 1) for k, v in sorted(wide.items())}

        # 7b. The entry carries the whole supply current: wide tracks from part to part, and never a single via between two layers.
        # The thin track to a test pad carries none.
        for net in d.ENTRY_NETS:
            tracks = [t for t in b.GetTracks() if t.GetNetname() == net]
            if not tracks:
                continue
            vias, pads, links = copper(b, net, d.WIDE_TRACK if net in d.WIDE_NETS else d.POWER_TRACK)
            parts_ = [(r, n) for r, n, _ in pads if r not in d.TEST_PADS]
            assert set(parts_) <= set(reach(links, parts_[:1])), (name, net, 'a part is on a thin track')
            holes = [pos(t) for t in tracks if t.Type() == p.PCB_VIA_T]
            lone = [pos(v) for i, v in enumerate(vias) if ('via', i) in links and not any(0 < math.dist(pos(v), w) < 1.3 for w in holes)]
            assert not lone, (name, net, 'single via at', lone)
            res.setdefault('supply_entry', {})[net] = dict(vias=len(holes), wide_track_mm=round(sum(mm(t.GetLength()) for t in tracks if t.Type() != p.PCB_VIA_T and mm(t.GetWidth()) >= d.POWER_TRACK), 1),
                                                          thin_track_mm=round(sum(mm(t.GetLength()) for t in tracks if t.Type() != p.PCB_VIA_T and mm(t.GetWidth()) < d.POWER_TRACK), 1))

        # 8. Copper length of the op-amp summing nodes and VCA inputs, the nodes that pick up noise.
        length = collections.Counter()
        for t in b.GetTracks():
            if t.Type() != p.PCB_VIA_T:
                length[t.GetNetname()] += mm(t.GetLength())
        summing = {n: round(v, 1) for n, v in length.items() if n.endswith('-−)') or n.endswith('-IN)')}
        res['summing_nodes'] = dict(count=len(summing), worst_mm=sorted(((v, n) for n, v in summing.items()), reverse=True)[:8])
        res['track_mm'] = round(sum(length.values()))
    Path(report).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(out, indent=1, ensure_ascii=False))
    pads = {q for name in d.BOARDS for q in out[name]['test_pads']}
    assert len(pads) == len(values.TEST_POINTS)
    print('PASS', len(seen) - len(pads), 'parts,', len(pads), 'test pads and', len(net_of), 'pads in all agree with the schematic')


if __name__ == '__main__':
    main(*sys.argv[1:])
