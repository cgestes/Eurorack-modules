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
import values
import via_rules
from netlist import load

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
                 min_silk_clearance=0.0, min_text_height=.8, min_text_thickness=.1, min_through_hole_diameter=d.DRILL,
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
    return file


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
    outline = z.Outline()
    outline.NewOutline()
    x, y, X, Y = box
    for q in ((x, y), (X, y), (X, Y), (x, Y)):
        v = at(*q)
        outline.Append(v.x, v.y)
    b.Add(z)
    return z


def text(b, x, y, s, layer, size=1.0, angle=0, just=None):
    t = p.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(at(x, y))
    t.SetLayer(layer)
    t.SetTextSize(p.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(max(.12, size * .15)))
    t.SetTextAngleDegrees(angle)
    t.SetMirrored(layer == p.B_SilkS)
    b.Add(t)


def router_input(b, board):
    """The problem for route.cpp: pads, widths, and the groups of pads that share a way into a plane."""
    x, y, X, Y = d.OUTLINE
    planes = {'GND': (x, y, X, Y)}
    if board == 'control':
        planes['+5C'] = (x, y, X, Y)
    else:
        planes.update({name: (lo, y, hi, Y) for name, (lo, hi) in d.STRIPES.items()})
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
            pads.append((net, mask, int(through), c.x / 1e6 - d.OFFSET[0], c.y / 1e6 - d.OFFSET[1], hx, hy, r))
    widths = [d.TRACK, d.GROUND_TRACK, d.POWER_TRACK]
    # 2: op-amp and VCA inputs that sum currents, 1: audio, 0: supplies and slow control voltages
    def tone(name):
        if name in d.POWER_NETS or name == 'GND' or re.match(r'(/.*/)?(KNOB|MUTE|PEAK|CV|LVL|VC_|V_|LIVE|MONO|OK_|TRIP)', name):
            return 0
        return 2 if name.endswith(('-−)', '-IN)')) and any(value[r] in ('OPA1679', 'SSI2164') for r, *_ in members[name]) else 1
    out = [' '.join(map(str, (x, y, X - x, Y - y, .1, d.CLEARANCE, d.VIA, d.DRILL, .3, via_rules.MIN_HOLE_TO_PAD_MM + .02, len(widths), *[w / 2 for w in widths]))), str(len(names))]
    for name in names:
        pins = members[name]
        regions, groups = [], []
        if name in planes:
            u, v, U, V = planes[name]
            regions = [(u + .8, v + .8, U - .8, V - .8)]
            left = {(r, n): i for r, n, i, _ in pins}
            if name != 'GND':                # a chip pin and its bypass capacitor go into the plane together
                for cap, chip in d.BYPASS.items():
                    pin = (chip, d.SUPPLY.get(value.get(chip), {}).get(name))
                    if pin in left and (cap, '1') in left:
                        groups.append((1, [left.pop(pin), left.pop((cap, '1'))]))
            for r, n, i, through in pins:
                if (r, n) in left and not (name == 'GND' and through):
                    groups.append((1 if name == 'GND' or r[0] in 'RC' and value[r] not in (values.C_ELEC, values.C_BULK) else 2, [i]))
        elif len(pins) > 1:
            groups = [(2 if name in d.POWER_NETS else 0, [i for *_, i, _ in pins])]
        out.append(' '.join(map(str, (name.replace(' ', '_'), 3 if name.endswith(('-−)', '-IN)')) else 1, int(bool(regions)), tone(name), len(regions), *[v for q in regions for v in q], len(groups),
                                      *[v for c, g in groups for v in (c, len(g), *g)]))))
    out += [str(len(pads))] + [' '.join(map(str, q)) for q in pads]
    return '\n'.join(out) + '\n', list(names)


def prepare(netlist, placements, board, folder):
    folder = Path(folder)
    parts, nets = load(netlist)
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
        big = ref[0] == 'U' and ref != 'U712' or ref.startswith('RV')      # printed on the board, inside the body outline
        r = f.Reference()
        r.SetTextSize(p.VECTOR2I(mm(.8), mm(.8)))
        r.SetTextThickness(mm(.12))
        # Too dense for legible small-part names in silk. The assembly drawings carry them on the Fab layers.
        if not big:
            r.SetLayer(p.B_Fab if side == 'B' else p.F_Fab)
            r.SetPosition(f.GetPosition())
            r.SetTextSize(p.VECTOR2I(mm(.5), mm(.5)))
            r.SetTextThickness(mm(.08))
        else:
            r.SetPosition(at(x, y))
            r.SetTextAngleDegrees(90 if a % 180 == 0 and ref[0] == 'U' else 0)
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
    if board == 'control':
        zone(b, '+5C', p.In2_Cu, inner)
    else:
        for name, (lo, hi) in d.STRIPES.items():
            zone(b, name, p.In2_Cu, (max(inner[0], lo + .15), inner[1], min(inner[2], hi - .15), inner[3]))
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
            item = p.PCB_VIA(b)
            item.SetPosition(at(*v))
            item.SetWidth(mm(d.VIA))
            item.SetDrill(mm(d.DRILL))
        item.SetNet(b.FindNet(names[int(net)]))
        b.Add(item)
    x, y, X, Y = d.OUTLINE
    inner = (x + .4, y + .4, X - .4, Y - .4)
    for layer in (p.F_Cu, p.B_Cu):
        zone(b, 'GND', layer, inner)
    title = f'B:MIX {board.upper()}  {values.REV}'
    text(b, *d.TITLE[board], title, p.F_SilkS if board == 'main' else p.B_SilkS)
    for ref, (x, y, _, side) in d.fixed().items() if board == 'control' else ():
        if ref[0] == 'D':                                # green and red LEDs look alike before they light up
            text(b, x, y - 1.5, b.FindFootprintByReference(ref).GetValue()[0], p.F_SilkS, .8)
    for s in d.MARKS[board]:
        text(b, *s[:3], p.B_SilkS, *s[3:])
    p.ZONE_FILLER(b).Fill(b.Zones())
    save(b, board, folder)
    print(slug(board), 'finished,', len(b.GetTracks()), 'tracks and vias')


if __name__ == '__main__':
    {'prepare': prepare, 'finish': finish}[sys.argv[1]](*sys.argv[2:])
