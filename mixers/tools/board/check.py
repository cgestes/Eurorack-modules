"""KiCad Python: check both saved boards against the schematic netlist, independently of build.py's data.

  check.py NETLIST.xml FOLDER REPORT.json

Run after `kicad-cli pcb drc`. DRC covers clearances and open connections. This covers what DRC cannot see:
that the two boards together are the schematic, that they plug into each other, and the PCB-DESIGN.md rules.
"""
import collections
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
import pcbnew as p
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'NLC/scripts')]
import design as d
import via_rules
from netlist import load

STACK = {'J709': 'J710', 'J711': 'J712'}
mm = lambda v: v / 1e6


def pos(item):
    v = item.GetPosition()
    return mm(v.x) - d.OFFSET[0], mm(v.y) - d.OFFSET[1]


def main(netlist, folder, report):
    parts, nets = load(netlist)
    net_of = {(r, n): name for name, pins in nets.items() for r, n in pins}
    boards = {b: p.LoadBoard(str(Path(folder) / f'B-MIX-{b}.kicad_pcb')) for b in d.BOARDS}
    out, where = {}, {}

    # 1. The two boards together are the schematic: every part once, same value, footprint and net on every pad.
    seen = {}
    for name, b in boards.items():
        for f in b.GetFootprints():
            ref = f.GetReference()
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
        via_rules.require_rule(folder, f'B-MIX-{name}')
        res['vias'] = vias['vias']
        res['via_hole_to_pad_mm'] = vias['tightest_hole_to_smd_pad_mm']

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

        # 5. Planes: one GND island on In1, no signal tracks on the inner layers.
        inner = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetLayer() in (p.In1_Cu, p.In2_Cu)]
        assert not inner, 'track on a plane layer'
        for z in b.Zones():
            for layer in z.GetLayerSet().Seq():
                if layer in (p.In1_Cu, p.In2_Cu):
                    poly = z.GetFilledPolysList(layer)
                    areas = sorted((abs(poly.Outline(i).Area()) / 1e12 for i in range(poly.OutlineCount())), reverse=True)
                    # A thermal spoke can end up cut off beside a via. That stub is under 0.5 mm2 and joins no parts.
                    res.setdefault('planes', {})[f'{b.GetLayerName(layer)} {z.GetNetname()}'] = dict(
                        copper_mm2=round(areas[0]), stubs_mm2=[round(a, 2) for a in areas[1:]])
                    assert max(areas[1:], default=0) < .5, (name, z.GetNetname(), areas)
        assert 'In1.Cu GND' in res['planes']

        # 6. Bypass capacitors: straight distance from capacitor pad to the chip's supply pin and to its ground via.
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
                         cap, chip + '.' + pin, 'same side' if c.IsFlipped() == u.IsFlipped() else 'opposite side'))
        res['bypass_worst'] = sorted(rows, reverse=True)[:6]
        res['bypass_ground_via_worst'] = max(r[1] for r in rows)
        res['bypass_opposite_side'] = sum(r[4] != 'same side' for r in rows)

        # 7. Supply tracks: length by width.
        wide = collections.Counter()
        for t in b.GetTracks():
            if t.Type() != p.PCB_VIA_T and t.GetNetname() in d.POWER_NETS:
                wide[round(mm(t.GetWidth()), 2)] += mm(t.GetLength())
        res['supply_track_mm_by_width'] = {str(k): round(v, 1) for k, v in sorted(wide.items())}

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
    print('PASS', len(seen), 'parts', len(net_of), 'pads agree with the schematic')


main(*sys.argv[1:])
