"""Read-only review of native boards against fresh KiCad XML netlists.

Run with KiCad Python after exporting netlists into validation/design-review.
Distances describe the layout, not electrical or mechanical qualification.
"""
from pathlib import Path
from collections import defaultdict
import json
import math
import sys
import xml.etree.ElementTree as ET
import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ['hypster', 'triple-sloth', 'bongo-fury', 'lets-splosh',
         'choral-generator', 'razors', 'valmorification']


def point(v):
    return p.ToMM(v.x), p.ToMM(v.y)


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def bounds(item):
    b = item.GetBoundingBox()
    return tuple(p.ToMM(x) for x in (b.GetX(), b.GetY(), b.GetRight(), b.GetBottom()))


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def audit(slug, staged=False):
    root = ROOT/'modules'/slug
    board_root = ROOT / 'tmp/layout-revision/work' / slug if staged else root
    b = p.LoadBoard(str(board_root / 'electronics' / (slug + '.kicad_pcb')))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    xml = ET.parse(ROOT / 'validation/design-review' / slug / 'schematic.net').getroot()
    components = {c.attrib['ref']: c for c in xml.findall('./components/comp')}
    expected = {}
    power_pins = defaultdict(set)
    for net in xml.findall('./nets/net'):
        for node in net.findall('node'):
            expected[(node.attrib['ref'], node.attrib['pin'])] = net.attrib['name']
            if node.attrib.get('pintype')=='power_in':power_pins[node.attrib['ref']].add(node.attrib['pin'])
    mismatches = []
    actual = {}
    for ref, f in fps.items():
        c = components.get(ref)
        if c is None:
            mismatches.append([ref, 'not in native schematic'])
            continue
        lib_id = f.GetFPID()
        footprint = str(lib_id.GetLibNickname()) + ':' + str(lib_id.GetLibItemName())
        for key, value in [('value', f.GetValue()), ('footprint', footprint)]:
            if c.findtext(key) != value:
                mismatches.append([ref, key, c.findtext(key), value])
        for pad in f.Pads():
            key = ref, pad.GetNumber()
            actual[key] = pad.GetNetname()
            if key in expected and pad.GetNetname() != expected[key]:
                mismatches.append([ref, pad.GetNumber(), expected[key], pad.GetNetname()])
    for key in expected:
        if key not in actual:
            mismatches.append([*key, 'schematic pin missing from board'])
    assert set(fps) == set(components), (slug, set(fps) ^ set(components))

    raw_nodes = defaultdict(list)
    raw_prefix = '/' if slug == 'bongo-fury' else ''
    for key, net in actual.items():
        if net in (raw_prefix + 'RAW_P', raw_prefix + 'RAW_N'):
            raw_nodes[net.lstrip('/')].append(':'.join(key))
    positive = 'D1' if slug == 'bongo-fury' else 'D901'
    negative = 'D2' if slug == 'bongo-fury' else 'D902'
    power_ok = (actual[positive, '1'] == '+12V' and actual[positive, '2'] == raw_prefix + 'RAW_P'
                and actual[negative, '1'] == raw_prefix + 'RAW_N' and actual[negative, '2'] == '-12V'
                and set(raw_nodes['RAW_P']) == {'J1:9', 'J1:10', positive + ':2'}
                and set(raw_nodes['RAW_N']) == {'J1:1', 'J1:2', negative + ':1'}
                and all(actual['J1', str(n)] == 'GND' for n in range(3, 9)))

    if slug == 'bongo-fury':
        near = {f'C{i}0{j}': f'U{i}01' for i in range(1, 4) for j in (6, 7)}
    else:
        d = json.loads((root / 'design.json').read_text())
        # Connect the reviewed circuit definitions to the native schematic,
        # rather than relying only on a matching board/netlist pair.
        for ref, part in d['parts'].items():
            for pin, net in part['pins'].items():
                if net is not None and expected.get((ref, pin)) != net:
                    mismatches.append([ref, pin, 'circuit definition vs native schematic',
                                       net, expected.get((ref, pin))])
        near = {r: part['near'] for r, part in d['parts'].items() if part.get('near')}
    bypass = []
    for cap, ic in near.items():
        for cp in fps[cap].Pads():
            rail = cp.GetNetname()
            if rail not in ('+12V', '-12V', '+5V'):
                continue
            supply = [ip for ip in fps[ic].Pads() if ip.GetNetname() == rail and ip.GetNumber() in power_pins[ic]]
            assert supply, (slug, cap, ic, rail)
            gap = min(distance(point(cp.GetPosition()), point(ip.GetPosition())) for ip in supply)
            bypass.append({'capacitor': cap, 'ic': ic, 'rail': rail,
                           'rail_pad_centre_distance_mm': round(gap, 3)})

    # A different IC's capacitor can be physically nearer than the assigned
    # one. Count every fitted 100n rail-to-ground capacitor before flagging gaps.
    eligible = defaultdict(list)
    for ref, f in fps.items():
        if not ref.startswith('C') or not f.GetValue().startswith('100n'):
            continue
        pads = list(f.Pads())
        if not any(a.GetNetname() == 'GND' for a in pads):
            continue
        for pad in pads:
            if pad.GetNetname() in ('+12V', '-12V', '+5V'):
                eligible[pad.GetNetname()].append((ref, pad))
    nearest_bypass = []
    for ref, f in fps.items():
        if not ref.startswith('U'):
            continue
        for pad in f.Pads():
            rail = pad.GetNetname()
            if rail not in eligible or pad.GetNumber() not in power_pins[ref]:
                continue
            dist, cap = min((distance(point(pad.GetPosition()), point(cp.GetPosition())), cr)
                            for cr, cp in eligible[rail])
            nearest_bypass.append({'ic': ref, 'supply_pin': pad.GetNumber(), 'rail': rail,
                                   'nearest_100n': cap, 'pad_centre_distance_mm': round(dist, 3)})

    # Test the usually missed cross-side case: a through-hole lead beneath
    # the body of a component mounted on the opposite face.
    collisions = []
    bodies = {}
    for ref, f in fps.items():
        layer = p.B_CrtYd if f.IsFlipped() else p.F_CrtYd
        shapes = [bounds(g) for g in f.GraphicalItems()
                  if isinstance(g, p.PCB_SHAPE) and g.GetLayer() == layer]
        if shapes:
            bodies[ref] = (min(a[0] for a in shapes), min(a[1] for a in shapes),
                           max(a[2] for a in shapes), max(a[3] for a in shapes))
    for ref, f in fps.items():
        for pad in f.Pads():
            if pad.GetAttribute() != p.PAD_ATTRIB_PTH:
                continue
            for other, bb in bodies.items():
                if fps[other].IsFlipped() != f.IsFlipped() and overlap(bounds(pad), bb):
                    collisions.append({'lead': ref + ':' + pad.GetNumber(), 'opposite_body': other})

    nets = defaultdict(lambda: {'track_length_mm': 0, 'vias': 0})
    for track in b.GetTracks():
        entry = nets[track.GetNetname()]
        if isinstance(track, p.PCB_VIA):
            entry['vias'] += 1
        else:
            entry['track_length_mm'] += p.ToMM(track.GetLength())
    for entry in nets.values():
        entry['track_length_mm'] = round(entry['track_length_mm'], 3)
    report = {'components': len(fps), 'native_schematic_to_pcb_mismatches': mismatches,
              'both_power_rails_series_protected': power_ok,
              'raw_power_nodes': dict(raw_nodes),
              'decoupling_placement': sorted(bypass, key=lambda x: -x['rail_pad_centre_distance_mm']),
              'nearest_available_100n': sorted(nearest_bypass, key=lambda x: -x['pad_centre_distance_mm']),
              'opposite_side_lead_courtyard_intersections': collisions,
              'routed_net_geometry': dict(sorted(nets.items())),
              'physical_fit_verified': False, 'analogue_function_verified': False}
    out = (ROOT / 'tmp/layout-revision' / (slug + '-native-audit.json') if staged
           else ROOT / 'validation/design-review' / slug / 'native-audit.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(slug, 'net/value/footprint mismatches:', len(mismatches), 'protected:', power_ok,
          'cross-side intersections:', len(collisions),
          'largest bypass pad distances:', bypass and report['decoupling_placement'][:2], flush=True)
    assert not mismatches and power_ok and not collisions, slug


if __name__ == '__main__':
    for slug in [s for s in sys.argv[1:] if s != '--staged'] or SLUGS:
        audit(slug, '--staged' in sys.argv)
