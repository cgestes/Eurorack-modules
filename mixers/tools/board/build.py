"""KiCad Python: build, finish and measure the two B:MIX boards.

  build.py prepare NETLIST.xml PLACEMENTS.json control|main FOLDER   board without tracks, plus the input of route.cpp
  build.py finish control|main FOLDER                                import the routes, pour ground, save
"""
import json
import math
import re
import sys
from pathlib import Path
import pcbnew as p
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'NLC/scripts'), str(HERE.parent)]
import design as d
import labels
import values
import via_rules
from check import run
from netlist import datasheets, load

SHARED = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
def mm(v):
    return round(v * 1e6)                 # p.FromMM cuts off, which can leave a track end 1 nm beside its neighbour


LAYER = {'F.Cu': p.F_Cu, 'In1.Cu': p.In1_Cu, 'In2.Cu': p.In2_Cu, 'B.Cu': p.B_Cu}


def at(x, y):
    return p.VECTOR2I(mm(round(x + d.OFFSET[0], 4)), mm(round(y + d.OFFSET[1], 4)))


def slug(board):
    return 'B-MIX-' + board


def project(board):
    base = dict(bus_width=12, clearance=d.CLEARANCE, diff_pair_gap=.25, diff_pair_via_gap=.25, diff_pair_width=.2, line_style=0,
                microvia_diameter=.3, microvia_drill=.1, pcb_color='rgba(0, 0, 0, 0.000)', schematic_color='rgba(0, 0, 0, 0.000)',
                priority=2147483647, tuning_profile='', via_diameter=d.VIA, via_drill=d.DRILL, wire_width=6)
    rules = dict(max_error=.005, min_clearance=d.CLEARANCE, min_connection=0.0, min_copper_edge_clearance=.3, min_groove_width=0.0,
                 min_hole_clearance=.25, min_hole_to_hole=.25, min_microvia_diameter=.2, min_microvia_drill=.1, min_resolved_spokes=1,
                 min_silk_clearance=0.0, min_text_height=min(labels.SIZES), min_text_thickness=labels.STROKE, min_through_hole_diameter=d.DRILL,
                 min_track_width=d.TRACK, min_via_annular_width=.1, min_via_diameter=d.VIA, solder_mask_to_copper_clearance=0.0,
                 use_height_for_length_calcs=True)
    return dict(meta=dict(filename=slug(board) + '.kicad_pro', version=3), board=dict(design_settings=dict(rules=rules)),
                net_settings=dict(meta=dict(version=5), net_colors=None, netclass_assignments=None,
                                  classes=[dict(base, name='Default', track_width=d.TRACK), dict(base, name='Power', track_width=d.POWER_TRACK)],
                                  netclass_patterns=[dict(netclass='Power', pattern=n) for n in d.POWER_NETS]))


def save(b, board, folder):
    file = folder / (slug(board) + '.kicad_pcb')
    p.SaveBoard(str(file), b)
    file.with_suffix('.kicad_pro').write_text(json.dumps(project(board), indent=2) + '\n')
    via_rules.write_rule(folder, slug(board))
    with open(file.with_suffix('.kicad_dru'), 'a') as f:      # as close as KiCad's own 0402 footprint. Two lines of silkscreen may touch
        f.write('\n(rule "Silkscreen to pad"\n  (condition "A.Type == \'Pad\' || B.Type == \'Pad\'")\n  (constraint silk_clearance (min 0.099mm)))\n')
    return file


def region(boxes, inner, shrink, without=()):
    """Touching rectangles joined to one shape each, less the rectangles in without, and cut off at the inner board outline."""
    x0, y0, x1, y1 = d.OUTLINE
    shape = p.SHAPE_POLY_SET()
    for add, (x, y, X, Y) in [(True, q) for q in boxes] + [(False, q) for q in without]:
        grown = rectangle((x - (x <= x0), y - (y <= y0), X + (X >= x1), Y + (Y >= y1)))     # past the board edge, so that only inner borders shrink
        shape.BooleanAdd(grown) if add else shape.BooleanSubtract(grown)
    shape.Deflate(mm(shrink), p.CORNER_STRATEGY_ALLOW_ACUTE_CORNERS, mm(.005))
    shape.BooleanIntersection(rectangle(inner))
    return shape


def rectangle(box):
    x, y, X, Y = box
    shape = p.SHAPE_POLY_SET()
    shape.NewOutline()
    for q in ((x, y), (X, y), (X, Y), (x, Y)):
        v = at(*q)
        shape.Append(v.x, v.y)
    return shape


def zone(b, name, layer, box, connection=p.ZONE_CONNECTION_THERMAL, priority=0, clearance=.2):
    z = p.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(name))
    z.SetLocalClearance(mm(clearance))
    z.SetThermalReliefGap(mm(.2))
    z.SetThermalReliefSpokeWidth(mm(.3))
    z.SetMinThickness(mm(.2))
    z.SetPadConnection(connection)
    z.SetAssignedPriority(priority)
    z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    shape = box if isinstance(box, p.SHAPE_POLY_SET) else rectangle(box)
    for i in range(shape.OutlineCount()):                # copied: the zone owns its outline
        z.Outline().AddOutline(shape.Outline(i))
        for h in range(shape.HoleCount(i)):
            z.Outline().AddHole(shape.Hole(i, h), i)
    b.Add(z)
    return z


def text(b, x, y, s, layer, size=1.0, angle=0, just=None):
    t = p.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(at(x, y))
    t.SetLayer(layer)
    t.SetTextSize(p.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * .15))
    t.SetTextAngleDegrees(angle)
    t.SetMirrored(layer == p.B_SilkS)
    b.Add(t)


def tab_vias(b):
    """Ground vias all round the tab of the regulator, to carry its heat to the inner ground plane."""
    f = b.FindFootprintByReference('U712')
    if not f:
        return []
    pads = [q for g in b.GetFootprints() for q in g.Pads() if q.IsOnCopperLayer()]
    tab = max((q for q in f.Pads()), key=lambda q: q.GetBoundingBox().GetWidth() * q.GetBoundingBox().GetHeight())
    box, away = tab.GetBoundingBox(), d.DRILL / 2 + .25
    u, v, U, V = box.GetLeft() / 1e6 - away, box.GetTop() / 1e6 - away, box.GetRight() / 1e6 + away, box.GetBottom() / 1e6 + away
    n, m = int(U - u), int(V - v)
    ring = [(u + (U - u) * i / n, y) for i in range(n + 1) for y in (v, V)] + [(x, v + (V - v) * i / m) for i in range(1, m) for x in (u, U)]
    x0, y0, x1, y1 = d.OUTLINE
    out = []
    for x, y in ring:
        x, y = round(x - d.OFFSET[0], 1), round(y - d.OFFSET[1], 1)
        inside = x0 + .7 < x < x1 - .7 and y0 + .7 < y < y1 - .7
        if inside and all(gap(q, x, y) >= (d.DRILL / 2 + .2 if q.GetNetname() == 'GND' else d.VIA / 2 + .4) for q in pads):
            out.append((x, y))
    return sorted(set(out))


def gap(pad, x, y):
    """From a point to the nearest copper of a pad, in mm. Not less than the real distance by more than the corner rounding."""
    box = pad.GetBoundingBox()
    c = at(x, y)
    return math.hypot(max(box.GetLeft() - c.x, 0, c.x - box.GetRight()), max(box.GetTop() - c.y, 0, c.y - box.GetBottom())) / 1e6


def router_input(b, board):
    """The problem for route.cpp: pads, widths, and the groups of pads that share a way into a plane."""
    x, y, X, Y = d.OUTLINE
    planes = {'GND': [(x, y, X, Y)], **d.supply_in2(board)}
    names, pads, members = {}, [], {}
    value = {f.GetReference(): f.GetValue() for f in b.GetFootprints()}
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        for q in f.Pads():
            through = q.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH)
            mask = 3 if through else q.IsOnLayer(p.F_Cu) + 2 * q.IsOnLayer(p.B_Cu)
            if not mask:
                continue
            box, c = q.GetBoundingBox(), q.GetPosition()
            hx, hy = box.GetWidth() / 2e6, box.GetHeight() / 2e6
            shape = q.GetShape()
            r = {p.PAD_SHAPE_CIRCLE: min(hx, hy), p.PAD_SHAPE_OVAL: min(hx, hy), p.PAD_SHAPE_RECT: 0,
                 p.PAD_SHAPE_ROUNDRECT: q.GetRoundRectCornerRadius() / 1e6}[shape]
            if q.GetAttribute() == p.PAD_ATTRIB_NPTH:    # 0.25 mm from a bare hole to copper
                hx, hy, r = hx + .1, hy + .1, r + .1
            if f.GetReference().startswith('HOLE'):      # nothing but ground under the screw heads and the spacer
                hx = hy = r = d.SPACER_KEEP - d.CLEARANCE
            net = -1
            if q.GetNetname():
                net = names.setdefault(q.GetNetname(), len(names))
                members.setdefault(q.GetNetname(), []).append((f.GetReference(), q.GetNumber(), len(pads), through))
            pads.append((net, mask, int(through), int(f.GetReference() in d.TEST_PADS), c.x / 1e6 - d.OFFSET[0], c.y / 1e6 - d.OFFSET[1], hx, hy, r))
    if board == 'main':                                  # already there when the router starts, so it keeps clear of them
        pads += [(names['GND'], 3, 1, 0, x_, y_, d.VIA / 2, d.VIA / 2, d.VIA / 2) for x_, y_ in tab_vias(b)]
    widths = [d.TRACK, d.GROUND_TRACK, d.POWER_TRACK, d.WIDE_TRACK]
    # 2: quiet, 1: what quiet nodes must not pick up, so audio and the supplies, 0: ground and slow control voltages
    def priority(name):                                  # how much a net insists on a short, straight path
        if d.tone(name) == 2:
            return d.quietness(name)
        if name.startswith('/Main_sum/NEG_'):
            return 2
        return 3 if name.endswith(('-−)', '-IN)')) else 2 if name in d.RAILS else 1
    supplies = [q for boxes in d.supply_in2(board).values() for q in boxes]
    out = [' '.join(map(str, (x, y, X - x, Y - y, .1, d.CLEARANCE, d.VIA, d.DRILL, .3, via_rules.MIN_HOLE_TO_PAD_MM + .02, len(widths), *[w / 2 for w in widths]))),
           ' '.join(map(str, (d.QUIET_GAP, len(supplies), *[v for q in supplies for v in q]))), str(len(names))]
    for name in names:
        pins = members[name]
        regions, groups = [], []
        if name in planes:
            regions = [(u + .8, v + .8, U - .8, V - .8) for u, v, U, V in planes[name]]
            left = {(r, n): i for r, n, i, _ in pins}
            if name != 'GND':                # a chip pin and its bypass capacitor go into the plane together
                for cap, chip in d.BYPASS.items():
                    pin = (chip, d.SUPPLY.get(value.get(chip), {}).get(name))
                    if pin in left and (cap, '1') in left:
                        groups.append((1, [left.pop(pin), left.pop((cap, '1'))]))
            for r, n, i, through in pins:
                if (r, n) in left and not (name == 'GND' and through):
                    own = 10 if name == 'GND' and r in d.BYPASS else 0      # a bypass capacitor gets its own ground via
                    groups.append((own + 1 if name == 'GND' or r in d.TEST_PADS or r[0] in 'RC' and value[r] not in (values.C_ELEC, values.C_BULK) else 2, [i]))
        elif len(pins) > 1:
            pins.sort(key=lambda q: q[0] in d.TEST_PADS)
            groups = [(3 if name in d.WIDE_NETS else 2 if name in d.ENTRY_NETS else 0, [i for *_, i, _ in pins])]
        out.append(' '.join(map(str, (name.replace(' ', '_'), priority(name), int(bool(regions)), d.tone(name), d.loudness(name), len(regions), *[v for q in regions for v in q], len(groups),
                                      *[v for c, g in groups for v in (c, len(g), *g)]))))
    out += [str(len(pads))] + [' '.join(map(str, q)) for q in pads]
    return '\n'.join(out) + '\n', list(names)


def prepare(netlist, placements, board, folder):
    folder = Path(folder)
    parts, nets = load(netlist)
    sheets = datasheets(netlist)
    parts = {r: v for r, v in parts.items() if d.board_of(r) == board}
    place = {r: tuple(v) for r, v in json.loads(Path(placements).read_text()).items()}
    place.update({r: v for r, v in d.fixed().items() if r in parts})
    assert set(place) == set(parts), set(place) ^ set(parts)
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    for layer in (p.In1_Cu, p.In2_Cu):
        b.SetLayerType(layer, p.LT_POWER)
    net_of = {}
    for name, pins in sorted(nets.items()):
        here = [(r, n) for r, n in pins if r in parts]
        if here:
            b.Add(p.NETINFO_ITEM(b, name))
            net_of.update({q: name for q in here})
    for ref in sorted(parts):
        value, name = parts[ref]
        lib, part = name.split(':')
        f = p.FootprintLoad(str(d.PROJECT / 'MixerLocal.pretty' if lib == 'MixerLocal' else SHARED / (lib + '.pretty')), part)
        f.SetFPID(p.LIB_ID(lib, part))
        f.SetReference(ref)
        f.SetValue(value)
        f.SetField('Datasheet', sheets[ref].strip('~'))
        f.GetField('Datasheet').SetVisible(False)
        x, y, a, side = place[ref]
        b.Add(f)
        f.SetPosition(at(x, y))
        def where():
            return [((q.GetPosition().x - at(x, y).x) / 1e6, (q.GetPosition().y - at(x, y).y) / 1e6) for q in f.Pads()]
        want = where()
        if side == 'B':
            f.Flip(at(x, y), p.FLIP_DIRECTION_LEFT_RIGHT)
            want = [(-u, v) for u, v in want]
        want = [{0: (u, v), 90: (v, -u), 180: (-u, -v), 270: (-v, u)}[a] for u, v in want]
        for turn in (0, 90, 180, 270):                   # the angle that puts every pad where place.py had it
            f.SetOrientationDegrees(turn)
            if all(math.dist(u, v) < .002 for u, v in zip(where(), want)):
                break
        else:
            raise AssertionError((ref, 'no angle matches'))
        for pad in f.Pads():
            if pad.GetNumber():
                pad.SetNet(b.FindNet(net_of[ref, pad.GetNumber()]))
        if ref == 'U712':                                # the regulator sheds its heat into the ground copper
            for q in f.Pads():
                if q.GetNumber() == '2':
                    q.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
        r = f.Reference()                                # here for the assembly drawings. finish() prints the larger parts on the silkscreen
        r.SetLayer(p.B_Fab if side == 'B' else p.F_Fab)
        r.SetPosition(f.GetPosition())
        r.SetTextSize(p.VECTOR2I(mm(.5), mm(.5)))
        r.SetTextThickness(mm(.08))
        f.Value().SetVisible(False)
        if value in ('470R / 0.5W', '22R / 0.5W'):
            f.SetField('Rating', '0.5 W')
            f.GetField('Rating').SetVisible(False)
    for i, q in enumerate(d.SPACERS, 1 + d.BOARDS.index(board) * len(d.SPACERS)):      # not in the schematic, so marked as board only
        lib, part = d.SPACER.split(':')
        f = p.FootprintLoad(str(SHARED / (lib + '.pretty')), part)
        f.SetFPID(p.LIB_ID(lib, part))
        f.SetReference(f'HOLE{i}')
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        f.SetAttributes(p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_BOARD_ONLY)
        b.Add(f)
        f.SetPosition(at(*q))
    x, y, X, Y = d.OUTLINE
    edge = p.PCB_SHAPE(b, p.SHAPE_T_RECT)
    edge.SetStart(at(x, y))
    edge.SetEnd(at(X, Y))
    edge.SetLayer(p.Edge_Cuts)
    edge.SetWidth(mm(.1))
    b.Add(edge)
    inner = (x + .4, y + .4, X - .4, Y - .4)
    zone(b, 'GND', p.In1_Cu, inner)
    supplies = d.supply_in2(board)
    for name, boxes in supplies.items():
        zone(b, name, p.In2_Cu, region(boxes, inner, .15))
    ground = region([d.OUTLINE], inner, .15, [q for boxes in supplies.values() for q in boxes])
    for i in range(ground.OutlineCount()):               # one zone for each piece
        zone(b, 'GND', p.In2_Cu, p.SHAPE_POLY_SET(ground.Outline(i)))
    file = save(b, board, folder)
    b = p.LoadBoard(str(file))
    p.ZONE_FILLER(b).Fill(b.Zones())
    save(b, board, folder)                # KiCad rewrites the project file, so put our rules back
    b = p.LoadBoard(str(file))
    text_, names = router_input(b, board)
    file.with_suffix('.route.in').write_text(text_)
    file.with_suffix('.route.nets').write_text(json.dumps(names))
    print(slug(board), len(parts), 'parts', b.GetNetCount(), 'nets')


def split_joints(lines):
    """Cut a track where another track of the same net ends on it, so that every joint is end to end."""
    tracks = [q.split() for q in lines if q.startswith('T')]
    ends = {}
    for _, net, layer, x, y, X, Y, _ in tracks:
        ends.setdefault((net, layer), set()).update([(float(x), float(y)), (float(X), float(Y))])
    out = [q for q in lines if not q.startswith('T')]
    for kind, net, layer, x, y, X, Y, width in tracks:
        a, b = (float(x), float(y)), (float(X), float(Y))
        size = math.dist(a, b)
        cuts = [q for q in ends[net, layer] if .001 < math.dist(a, q) and .001 < math.dist(b, q) and math.dist(a, q) + math.dist(q, b) - size < 1e-6]
        path = [a, *sorted(cuts, key=lambda q: math.dist(a, q)), b]
        out += [f'T {net} {layer} {u[0]} {u[1]} {v[0]} {v[1]} {width}' for u, v in zip(path, path[1:])]
    return out


def add_via(b, x, y, net='GND'):
    item = p.PCB_VIA(b)
    item.SetPosition(at(x, y))
    item.SetWidth(mm(d.VIA))
    item.SetDrill(mm(d.DRILL))
    item.SetNet(b.FindNet(net))
    b.Add(item)


def room_near(b, c, net, reach):
    """Returns free(s, ends, width): is there room at s, close to c, for a via of this net and for tracks from it
    to every (point, layers) in ends?"""
    near = lambda q: math.dist(q, c) < mm(reach)
    tracks = [t for t in b.GetTracks() if near(t.GetStart()) or near(t.GetEnd()) or t.HitTest(c, mm(reach - 2))]
    pads = [q for f in b.GetFootprints() for q in f.Pads() if near(q.GetPosition())]
    holes = [(t.GetPosition(), d.DRILL, .26) for t in tracks if t.Type() == p.PCB_VIA_T]
    holes += [(q.GetPosition(), max(q.GetDrillSize().x, q.GetDrillSize().y) / 1e6, .46) for q in pads if q.HasHole()]
    other = {l: [q.GetEffectiveShape(l) for q in tracks + pads if q.IsOnLayer(l) and q.GetNetname() != net] for l in (p.F_Cu, p.B_Cu)}
    room = mm(d.CLEARANCE + .005)
    def free(s, ends, width):
        return (all(math.dist(s, h) / 1e6 >= (size + d.DRILL) / 2 + more for h, size, more in holes)
                and all(gap(q, s.x / 1e6 - d.OFFSET[0], s.y / 1e6 - d.OFFSET[1]) >= d.DRILL / 2 + .17 for q in pads if not q.HasHole())
                and all(math.dist(s, at(*q)) >= mm(d.SPACER_KEEP + d.VIA / 2) for q in d.SPACERS)
                and not any(o.Collide(s, mm(d.VIA / 2) + room) for l in other for o in other[l])
                and not any(o.Collide(p.SHAPE_SEGMENT(s, e, mm(width)), room) for e, layers in ends for l in layers for o in other[l]))
    return free


def add_track(b, s, e, layer, width, net):
    t = p.PCB_TRACK(b)
    t.SetLayer(layer)
    t.SetStart(s)
    t.SetEnd(e)
    t.SetWidth(mm(width))
    t.SetNet(b.FindNet(net))
    b.Add(t)


def link_bypass(b):
    """A via and two short tracks between a bypass capacitor and its supply pin on the other side of the board, where the
    router went a long way round. The router joins a net as a whole, so it does not see that this pair belongs together."""
    added = 0
    for cap, chip in d.BYPASS.items():
        c, u = b.FindFootprintByReference(cap), b.FindFootprintByReference(chip)
        if not c or c.IsFlipped() == u.IsFlipped():
            continue
        a = c.FindPadByNumber('1')
        net = a.GetNetname()
        z = u.FindPadByNumber(d.SUPPLY[u.GetValue()][net])
        if run(b, net, (cap, '1'), (chip, z.GetNumber())) <= d.BYPASS_RUN - .5:
            continue
        A, Z = a.GetPosition(), z.GetPosition()
        free = room_near(b, A, net, 8)
        ends = [(q.GetPosition(), [p.B_Cu if q.GetParentFootprint().IsFlipped() else p.F_Cu]) for q in (a, z)]
        spots = [p.VECTOR2I(A.x + mm(i * .05), A.y + mm(j * .05)) for i in range(-40, 41) for j in range(-40, 41)]
        for s in sorted(spots, key=lambda s: math.dist(s, A) + math.dist(s, Z)):
            if math.dist(s, A) + math.dist(s, Z) > mm(d.BYPASS_RUN - .5):
                break
            if free(s, ends, .3):
                add_via(b, s.x / 1e6 - d.OFFSET[0], s.y / 1e6 - d.OFFSET[1], net)
                for e, (layer,) in ends:
                    add_track(b, s, e, layer, .3, net)
                print(f'{cap} linked to {chip} through a via at {s.x / 1e6:.2f}, {s.y / 1e6:.2f}')
                added += 1
                break
    return added


def twin_vias(b):
    """A second via beside each one that carries the whole supply current, joined to it on both sides of the board."""
    lone = []
    for net in d.ENTRY_NETS:
        for via in [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname() == net]:
            c = via.GetPosition()
            if not any(t.Type() == p.PCB_TRACE_T and t.GetNetname() == net and t.GetWidth() >= mm(d.POWER_TRACK) and t.HitTest(c) for t in b.GetTracks()):
                continue                                 # this one only leads to a test pad
            free = room_near(b, c, net, 5)
            spots = [p.VECTOR2I(c.x + mm(i * .05), c.y + mm(j * .05)) for i in range(-24, 25) for j in range(-24, 25)]
            spots = sorted((math.dist(s, c), s.x, s.y) for s in spots if mm(.57) <= math.dist(s, c) <= mm(1.2))
            for width in (d.POWER_TRACK, d.GROUND_TRACK):
                s = next((s for s in (p.VECTOR2I(x, y) for _, x, y in spots) if free(s, [(c, (p.F_Cu, p.B_Cu))], width)), None)
                if s:
                    break
            if not s:
                lone.append((net, round(c.x / 1e6 - d.OFFSET[0], 1), round(c.y / 1e6 - d.OFFSET[1], 1)))
                continue
            add_via(b, s.x / 1e6 - d.OFFSET[0], s.y / 1e6 - d.OFFSET[1], net)
            for layer in (p.F_Cu, p.B_Cu):
                add_track(b, s, c, layer, width, net)
    return lone


def tie_islands(b, smallest=1.0):
    """A via to the ground plane in every piece of outer ground copper over 1 mm2 that has none, where one fits,
    and one more beside each supply capacitor whose nearest ground via is over 1 mm away."""
    holes = [(t.GetPosition(), d.DRILL, .26) for t in b.GetTracks() if t.Type() == p.PCB_VIA_T]
    pads = [q for f in b.GetFootprints() for q in f.Pads()]
    holes += [(q.GetPosition(), max(q.GetDrillSize().x, q.GetDrillSize().y) / 1e6, .46) for q in pads if q.HasHole()]
    ground = [t.GetPosition() for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname() == 'GND']
    ground += [q.GetPosition() for q in pads if q.HasHole() and q.GetNetname() == 'GND']
    copper = {l: [t for t in b.GetTracks() if t.IsOnLayer(l) and t.GetNetname() != 'GND'] + [q for q in pads if q.IsOnLayer(l) and q.GetNetname() != 'GND'] for l in (p.F_Cu, p.B_Cu)}
    smd = [q for q in pads if not q.HasHole()]
    def fits(c):
        x, y = c.x / 1e6 - d.OFFSET[0], c.y / 1e6 - d.OFFSET[1]
        return (all(math.dist((c.x, c.y), (h.x, h.y)) / 1e6 >= (size + d.DRILL) / 2 + room for h, size, room in holes)
                and all(math.dist((x, y), q) >= d.SPACER_KEEP + d.VIA / 2 for q in d.SPACERS)
                and all(gap(q, x, y) >= d.DRILL / 2 + .17 for q in smd)
                and not any(t.GetEffectiveShape(l).Collide(c, mm(d.VIA / 2 + d.CLEARANCE + .005)) for l, items in copper.items() for t in items))
    added = 0
    caps = [b.FindFootprintByReference(c).FindPadByNumber('2') for c in (*d.BYPASS, *d.SUPPLY_CAPS) if b.FindFootprintByReference(c)]
    far = [q for q in caps if min(math.dist(q.GetPosition(), g) for g in ground) > 1e6]
    for z in b.Zones():
        if z.GetNetname() != 'GND' or z.GetLayer() not in copper:
            continue
        fill = z.GetFilledPolysList(z.GetLayer())
        for i in range(fill.OutlineCount()):
            one = p.SHAPE_POLY_SET(fill.Outline(i))
            for h in range(fill.HoleCount(i)):
                one.AddHole(fill.Hole(i, h), 0)
            box = one.BBox()
            for q in far:
                if q.IsOnLayer(z.GetLayer()) and one.Collide(q.GetPosition(), mm(.4)):
                    c = q.GetPosition()
                    near = sorted((math.hypot(u, v), u, v) for u in range(-12, 13) for v in range(-12, 13) if math.hypot(u, v) <= 12)
                    for _, u, v in near:
                        s = p.VECTOR2I((c.x // 100000 + u) * 100000, (c.y // 100000 + v) * 100000)
                        if one.Contains(s) and fits(s):
                            add_via(b, s.x / 1e6 - d.OFFSET[0], s.y / 1e6 - d.OFFSET[1])
                            ground.append(s)
                            holes.append((s, d.DRILL, .26))
                            added += 1
                            break
            if one.Area() < smallest * 1e12 or any(one.Contains(q) for q in ground):
                continue
            spots = [p.VECTOR2I(u, v) for u in range(box.GetLeft() // 100000 * 100000, box.GetRight(), 100000) for v in range(box.GetTop() // 100000 * 100000, box.GetBottom(), 100000)]
            for c in spots:
                if one.Contains(c) and fits(c):
                    add_via(b, c.x / 1e6 - d.OFFSET[0], c.y / 1e6 - d.OFFSET[1])
                    ground.append(c)
                    holes.append((c, d.DRILL, .26))
                    added += 1
                    break
    return added


def finish(board, folder):
    folder = Path(folder)
    file = folder / (slug(board) + '.kicad_pcb')
    b = p.LoadBoard(str(file))
    names = json.loads(file.with_suffix('.route.nets').read_text())
    for line in split_joints(file.with_suffix('.route.out').read_text().splitlines()):
        kind, net, *v = line.split()
        v = [float(q) for q in v]
        if kind == 'T':
            item = p.PCB_TRACK(b)
            item.SetLayer((p.F_Cu, p.B_Cu)[int(v[0])])
            item.SetStart(at(v[1], v[2]))
            item.SetEnd(at(v[3], v[4]))
            item.SetWidth(mm(v[5]))
        else:
            add_via(b, *v, names[int(net)])
            continue
        item.SetNet(b.FindNet(names[int(net)]))
        b.Add(item)
    for q in tab_vias(b):
        add_via(b, *q)
    link_bypass(b)
    print(slug(board), 'supply entry vias that stayed single:', twin_vias(b))
    x, y, X, Y = d.OUTLINE
    inner = (x + .4, y + .4, X - .4, Y - .4)
    for layer in (p.F_Cu, p.B_Cu):
        zone(b, 'GND', layer, inner)
    p.ZONE_FILLER(b).Fill(b.Zones())
    print(slug(board), tie_islands(b), 'ground vias added')
    title = f'B:MIX {board.upper()}  {values.REV}'
    text(b, *d.TITLE[board], title, p.B_SilkS)
    for ref, (x, y, _, side) in d.fixed().items() if board == 'control' else ():
        if ref[0] == 'D':                                # green and red LEDs look alike before they light up
            text(b, x, y - 1.7, b.FindFootprintByReference(ref).GetValue()[0], p.F_SilkS)
    for s in d.MARKS[board]:
        text(b, *s[:3], p.B_SilkS, *s[3:])
    lost, printed = labels.place(b)
    print(slug(board), len(printed), 'references printed, no room for', lost, 'farthest', printed[:4])
    p.ZONE_FILLER(b).Fill(b.Zones())
    save(b, board, folder)
    print(slug(board), 'finished,', len(b.GetTracks()), 'tracks and vias')


if __name__ == '__main__':
    {'prepare': prepare, 'finish': finish}[sys.argv[1]](*sys.argv[2:])
