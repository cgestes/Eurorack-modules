"""Place, export DSN, autoroute (Freerouting), import SES, fill planes, and DRC-verify Rastouille S7 Core & Panel PCBs.

Run with KiCad 10's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 place_and_route.py [--place-only]
"""
from pathlib import Path
import argparse, json, math, os, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
import pcbnew as p

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SHARE = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport')
CLI = os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
JAR = Path(os.environ.get('FREEROUTING_JAR', '/private/tmp/bongo-freerouting.jar'))
sys.path.insert(0, str(REPO / 'NLC/scripts'))
import via_rules

ORIGIN_X, ORIGIN_Y = 60.0, 40.0
W16 = 16 * 5.08 - 0.3  # 80.98 mm
BX, BY, BW, BH = 0.30, 9.25, W16 - 0.60, 110.00  # 80.38 x 110.00 mm (Elby 110 mm envelope)

POWER_TRUNK = {'+12A', 'POS_IN', 'NEG_IN', 'REG5', 'VSYS', 'BOOST'}
POWER_FINE = {'-12A', 'V15', 'VA5', 'VIO3', '3V3', 'REF3'}
POWER_NETS = POWER_TRUNK | POWER_FINE

def v(x, y): return p.VECTOR2I(p.FromMM(x), p.FromMM(y))
def pos(x, y): return v(x + ORIGIN_X, y + ORIGIN_Y)
def xy(pt): return p.ToMM(pt.x) - ORIGIN_X, p.ToMM(pt.y) - ORIGIN_Y
def box_mm(bb): return (p.ToMM(bb.GetX()) - ORIGIN_X, p.ToMM(bb.GetY()) - ORIGIN_Y,
                        p.ToMM(bb.GetRight()) - ORIGIN_X, p.ToMM(bb.GetBottom()) - ORIGIN_Y)
def expand(a, d): return (a[0]-d, a[1]-d, a[2]+d, a[3]+d)
def intersects(a, b): return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]
def translated(a, x, y): return (a[0]+x, a[1]+y, a[2]+x, a[3]+y)

def courtyard_local(f):
    """Courtyard bounding box in mm relative to footprint origin (at current orientation/side)."""
    f.SetPosition(pos(0, 0))
    rects = []
    for g in f.GraphicalItems():
        if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd):
            rects.append(box_mm(g.GetBoundingBox()))
    for a in f.Pads():
        rects.append(box_mm(a.GetBoundingBox()))
    return (min(r[0] for r in rects), min(r[1] for r in rects),
            max(r[2] for r in rects), max(r[3] for r in rects))

def export_netlist(board_name, work):
    proj = f'Rastouille-{board_name}'
    sch = HERE / proj / f'{proj}.kicad_sch'
    out = work / f'{proj}.xml'
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(out), str(sch)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ET.parse(out).getroot()

def load_footprint(board_name, fp_id):
    lib, name = fp_id.split(':')
    if lib == 'Rastouille':
        lib_path = HERE / f'Rastouille-{board_name}' / 'Rastouille.pretty'
    else:
        lib_path = SHARE / 'footprints' / f'{lib}.pretty'
    f = p.FootprintLoad(str(lib_path), name)
    assert f is not None, f'Could not load footprint {fp_id} from {lib_path}'
    f.SetFPID(p.LIB_ID(lib, name))
    return f

def write_project_rules(proj_dir, proj_name):
    """Write matching 4-layer fabrication rules into .kicad_pro and .kicad_dru AFTER SaveBoard()."""
    pro = proj_dir / f'{proj_name}.kicad_pro'
    d = json.loads(pro.read_text())
    d.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {}).update({
        'min_clearance': 0.15,
        'min_track_width': 0.15,
        'min_copper_edge_clearance': 0.25,
        'min_hole_clearance': 0.20,
        'min_hole_to_hole': 0.25,
        'min_via_diameter': 0.55,
        'min_via_annular_width': 0.125,
        'min_through_hole_diameter': 0.30,
        'min_silk_clearance': 0.10,
        'min_text_thickness': 0.15,
        'solder_mask_min_width': 0.0,
    })
    ns = d.setdefault('net_settings', {})
    ns['classes'] = [
        {
            'bus_width': 12, 'clearance': 0.15, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25,
            'diff_pair_width': 0.2, 'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1,
            'name': 'Default', 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'priority': 2147483647,
            'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': 0.20,
            'via_diameter': 0.60, 'via_drill': 0.30, 'wire_width': 6
        },
        {
            'bus_width': 12, 'clearance': 0.15, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25,
            'diff_pair_width': 0.2, 'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1,
            'name': 'PowerTrunk', 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'priority': 1,
            'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': 0.50,
            'via_diameter': 0.60, 'via_drill': 0.30, 'wire_width': 6
        },
        {
            'bus_width': 12, 'clearance': 0.15, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25,
            'diff_pair_width': 0.2, 'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1,
            'name': 'PowerFine', 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'priority': 2,
            'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': 0.25,
            'via_diameter': 0.60, 'via_drill': 0.30, 'wire_width': 6
        }
    ]
    ns['netclass_assignments'] = {
        **{n: ['PowerTrunk'] for n in sorted(POWER_TRUNK)},
        **{n: ['PowerFine'] for n in sorted(POWER_FINE)},
    }
    pro.write_text(json.dumps(d, indent=2) + '\n')
    via_rules.write_rule(proj_dir, proj_name)

def configure_board_rules(b, proj_dir, proj_name):
    b.SetCopperLayerCount(4)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(p.FromMM(1.6))
    ds.m_MinClearance = p.FromMM(0.15)
    ds.m_TrackMinWidth = p.FromMM(0.15)
    ds.m_ViasMinSize = p.FromMM(0.55)
    ds.m_MinThroughDrill = p.FromMM(0.30)
    ds.m_HoleToHoleMin = p.FromMM(0.25)
    ds.m_HoleClearance = p.FromMM(0.20)
    ds.m_CopperEdgeClearance = p.FromMM(0.25)
    ds.m_SilkClearance = p.FromMM(0.10)
    write_project_rules(proj_dir, proj_name)

def add_edge_cuts(b):
    e = p.PCB_SHAPE(b)
    e.SetShape(p.SHAPE_T_RECT)
    e.SetStart(pos(BX, BY))
    e.SetEnd(pos(BX + BW, BY + BH))
    e.SetLayer(p.Edge_Cuts)
    e.SetWidth(p.FromMM(0.05))
    b.Add(e)

def add_gnd_plane(b):
    gnd = b.FindNet('GND')
    assert gnd is not None
    z = p.ZONE(b)
    z.SetNet(gnd)
    z.SetLayer(p.In1_Cu)
    z.SetIsFilled(True)
    z.SetLocalClearance(p.FromMM(0.20))
    z.SetMinThickness(p.FromMM(0.20))
    z.SetThermalReliefGap(p.FromMM(0.25))
    z.SetThermalReliefSpokeWidth(p.FromMM(0.30))
    poly = z.Outline()
    poly.NewOutline()
    inset = 0.35
    for x, y in [(BX+inset, BY+inset), (BX+BW-inset, BY+inset),
                 (BX+BW-inset, BY+BH-inset), (BX+inset, BY+BH-inset)]:
        poly.Append(pos(x, y))
    b.Add(z)
    return z

def add_text(b, txt, x, y, size, layer, angle=0.0):
    t = p.PCB_TEXT(b)
    t.SetText(txt)
    t.SetPosition(pos(x, y))
    t.SetTextSize(v(size, size))
    t.SetTextThickness(p.FromMM(0.15))
    t.SetTextAngleDegrees(angle)
    t.SetLayer(layer)
    t.SetMirrored(layer == p.B_SilkS)
    b.Add(t)

def build_board(board_name, work):
    proj = f'Rastouille-{board_name}'
    proj_dir = HERE / proj
    nl = export_netlist(board_name, work)
    b = p.BOARD()
    b.SetFileName(str(proj_dir / f'{proj}.kicad_pcb'))
    configure_board_rules(b, proj_dir, proj)

    tb = p.TITLE_BLOCK()
    tb.SetTitle(f'Rastouille S7 / {board_name}')
    tb.SetRevision('S7 engineering prototype')
    b.SetTitleBlock(tb)

    # Create nets
    pad_nets = {}
    net_refs = {}
    for net in nl.findall('./nets/net'):
        nm = net.attrib['name']
        ni = p.NETINFO_ITEM(b, nm)
        b.Add(ni)
        net_refs[nm] = []
        for node in net.findall('node'):
            pad_nets[(node.attrib['ref'], node.attrib['pin'])] = ni
            net_refs[nm].append(node.attrib['ref'])

    # Load all footprints
    fps = {}
    comp_meta = {}
    for c in nl.findall('./components/comp'):
        ref = c.attrib['ref']
        val = c.findtext('value')
        fp_id = c.findtext('footprint')
        f = load_footprint(board_name, fp_id)
        b.Add(f)
        f.SetReference(ref)
        f.SetValue(val)
        ds = c.findtext('datasheet') or ''
        if ds and ds != '~':
            f.SetField('Datasheet', ds)
        f.SetExcludedFromBOM(False)
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        for pad in f.Pads():
            key = (ref, pad.GetNumber())
            if key in pad_nets:
                pad.SetNet(pad_nets[key])
        fps[ref] = f
        comp_meta[ref] = (val, fp_id)

    # Occupancy trackers per side: F.Cu and B.Cu + through-hole pads on both sides
    occ_f, occ_b = [], []
    placed = {}

    def record_occ(ref, side, pad_margin=0.22, body_margin=0.12):
        f = fps[ref]
        cb = expand(box_mm(f.GetBoundingBox()), 0.0)
        # Compute accurate courtyard + pad boxes at placed position
        rects = [box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
        if rects:
            cr = (min(r[0] for r in rects), min(r[1] for r in rects),
                  max(r[2] for r in rects), max(r[3] for r in rects))
        else:
            cr = cb
        (occ_f if side == 'F' else occ_b).append(expand(cr, body_margin))
        for pad in f.Pads():
            pb = expand(box_mm(pad.GetBoundingBox()), pad_margin)
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                occ_f.append(pb)
                occ_b.append(pb)
            else:
                (occ_f if side == 'F' else occ_b).append(pb)

    def place_exact(ref, x, y, angle, side, pad_margin=0.22, body_margin=0.12):
        f = fps[ref]
        if side == 'B' and not f.IsFlipped():
            f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        elif side == 'F' and f.IsFlipped():
            f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(angle)
        f.SetPosition(pos(x, y))
        placed[ref] = (x, y, angle, side)
        record_occ(ref, side, pad_margin, body_margin)

    def place_centered_header(ref, cx, cy, angle, side):
        """Place a 2xN header/socket so its pad centroid is exactly at (cx, cy)."""
        f = fps[ref]
        if side == 'B' and not f.IsFlipped():
            f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(angle)
        f.SetPosition(pos(0, 0))
        ps = [xy(a.GetPosition()) for a in f.Pads()]
        px = sum(q[0] for q in ps) / len(ps)
        py = sum(q[1] for q in ps) / len(ps)
        place_exact(ref, cx - px, cy - py, angle, side, pad_margin=0.25, body_margin=0.18)

    # Mezzanine header coordinates shared identically by Core (F.Cu) and Panel (B.Cu)!
    # Placed VERTICALLY in the clean 6.50 mm corridors between pot columns (zero PTH-in-courtyard!):
    #   Corridor 1 (between Ch1 & Ch2): x = 18.47 mm -> J1/J101 (2x13, 33.0 mm tall, y = 40.5..73.5)
    #   Corridor 3 (between Ch3 & Ch4): x = 58.96 mm -> J2/J102 (2x18, 45.7 mm tall, y = 34.1..79.9)
    MEZZ_J1 = (18.47, 57.0, 0.0)
    MEZZ_J2 = (58.96, 57.0, 0.0)

    if board_name == 'Panel':
        side_w = (W16 - 38.5) / 2
        # Reserve front LCD carrier keepout on F.Cu
        occ_f.append((W16/2 - 19.5, 9.5, W16/2 + 19.5, 32.0))

        # 12 Alpha pots on F.Cu
        pot_ys = [39.5, 57.0, 74.5]
        for r_idx, py in enumerate(pot_ys):
            for c_idx in range(4):
                ref = f'RV{101 + 4*r_idx + c_idx}'
                px = W16 * (c_idx + 0.5) / 4
                place_exact(ref, px, py, 0.0, 'F', pad_margin=0.20, body_margin=0.05)

        # 4 Illuminated keys on F.Cu
        for i in range(4):
            kx = side_w * (i % 2 + 0.5) / 2
            ky = 20.75 + (-5.4 if i < 2 else 5.4)
            place_exact(f'SW{101+i}', kx, ky, 0.0, 'F', pad_margin=0.20, body_margin=0.05)

        # EC11E encoder on F.Cu (shaft offset in KiCad footprint is (7.5, 2.5); rotated 90 deg -> (-2.5, 7.5))
        enc = fps['SW105']
        enc.SetOrientationDegrees(90.0)
        enc.SetPosition(pos(0, 0))
        # In RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm, shaft center is at local (7.5, 2.5).
        # Rotating by +90 deg in KiCad CCW: local (7.5, 2.5) -> (2.5, -7.5) in screen Y-down! Let's check pad B/C/A:
        ex, ey = W16 - side_w / 2, 20.75
        # Use KiCad pad centroid offset: shaft is at (7.5, 2.5) in unrotated footprint; compute exact transform:
        rad = math.radians(-90.0)  # KiCad SetOrientationDegrees(+90) is CCW in math -> -90 in Y-down
        sx = 7.5 * math.cos(rad) - 2.5 * math.sin(rad)
        sy = 7.5 * math.sin(rad) + 2.5 * math.cos(rad)
        place_exact('SW105', ex - sx, ey - sy, 90.0, 'F', pad_margin=0.20, body_margin=0.05)

        # 18 PJ301M12 jacks @ 60 deg on F.Cu (exact D1-Compact 6x3 coordinates)
        jxs = [8.44, 21.31, 34.17, 47.04, 59.91, 72.78]
        jys = [88.6, 100.1, 111.6]
        jack_grid = [
            ('J121', jxs[0], jys[0]), ('J122', jxs[1], jys[0]), ('J123', jxs[2], jys[0]), ('J124', jxs[3], jys[0]),
            ('J141', jxs[4], jys[0]), ('J143', jxs[5], jys[0]),
            ('J111', jxs[0], jys[1]), ('J112', jxs[1], jys[1]), ('J113', jxs[2], jys[1]), ('J114', jxs[3], jys[1]),
            ('J142', jxs[4], jys[1]), ('J144', jxs[5], jys[1]),
            ('J131', jxs[0], jys[2]), ('J132', jxs[1], jys[2]), ('J133', jxs[2], jys[2]), ('J134', jxs[3], jys[2]),
            ('J115', jxs[4], jys[2]), ('J116', jxs[5], jys[2]),
        ]
        for jref, jx, jy in jack_grid:
            place_exact(jref, jx, jy, -60.0, 'F', pad_margin=0.15, body_margin=0.02)

        # Rear mezzanine sockets J101 & J102 (vertical in pot corridors, 180 deg on B.Cu mates pin-for-pin with Core 0 deg on F.Cu)
        # and LCD breakout J103 (vertical in middle Corridor 2, completely clear of LCD carrier and all 12 pots!)
        place_centered_header('J101', MEZZ_J1[0], MEZZ_J1[1], 180.0, 'B')
        place_centered_header('J102', MEZZ_J2[0], MEZZ_J2[1], 180.0, 'B')
        place_centered_header('J103', 38.72, 48.0, 0.0, 'B')

        # Guide targets for Panel ICs on B.Cu
        ic_targets = {
            'U101': (30.5, 48.0),   # 4051 RATE/LEVEL near J101
            'U102': (48.0, 48.0),   # 4051 SHAPE near J101
            'U106': (28.0, 22.0),   # 74HC165 keys + TR near SW101-104
            'U107': (52.0, 22.0),   # 74HC165 CV + CLK/RST
            'U103': (28.0, 68.0),   # TLV7044 CV1-4
            'U104': (46.0, 68.0),   # TLV7044 TR1-4
            'U105': (68.0, 68.0),   # TLV7044 CLK/RST
        }
        auto_side_pref = lambda ref: ['B']
    else:
        # Core PCB: Front (F.Cu) has mating male headers J1 & J2
        place_centered_header('J1', *MEZZ_J1, 'F')
        place_centered_header('J2', *MEZZ_J2, 'F')

        # Rear (B.Cu) tall / rack-facing THT parts — completely clear of J1 (x=18.47) and J2 (x=58.96)!
        # Pico 2 vertically in center-rear (x=38.72, y=14..64), USB port right at top edge!
        place_centered_header('A1', 38.72, 39.0, 0.0, 'B')
        # Rack 2x5 power header on lower-left rear (pin 1 = -12V clearly marked outside shroud)
        place_centered_header('J3', 11.5, 96.0, 0.0, 'B')
        # Rear 1x4 I2C header (Gliss / Trill) on top-right rear
        place_centered_header('J4', 73.5, 22.0, 0.0, 'B')
        # DC-DC converters spaced cleanly apart on lower-left/mid-rear (zero U1/U3 overlap!)
        place_centered_header('U1', 25.0, 96.0, 0.0, 'B')
        place_centered_header('U3', 40.0, 98.0, 0.0, 'B')

        # Guide targets for Core ICs (clean mixed-signal floorplan: analog right/bottom near J2, digital top/left near J1/A1)
        ic_targets = {
            'U9':  (70.0, 56.0),  # ADS8688A right beside J2 CV/CLK/RST pins
            'U10': (48.0, 78.0),  # DAC81404 near J2 OUT pins
            'U11': (66.0, 102.0), # OPA4197 output drivers
            'U13': (71.0, 80.0),  # SN74LV4T125 EOR drivers near J2 EOR pins
            'U12': (26.0, 24.0),  # 74HC595 near J1 LED pins & A1 SPI0
            'U14': (65.0, 22.0),  # TCA9517A right beside rear J4 I2C header
            'U7':  (36.0, 74.0),  # 74LVC125 SPI0 buffer between Pico and ADC/DAC
            'U8':  (28.0, 72.0),  # SN74LVC1G125 MISO buffer
            'U4':  (24.0, 82.0),  # TPS7B6950 VA5
            'U5':  (33.0, 82.0),  # TPS7B6933 VIO3
            'U6':  (44.0, 70.0),  # TLV803E reset supervisor
            'U2':  (26.0, 62.0),  # LM4040 REF3 near Pico pin 35
            'L1':  (48.0, 102.0), # 22 uH V15 LC filter inductor beside U3
            'C2':  (19.0, 110.0), 'C4': (10.5, 110.0), 'C11': (48.0, 111.0),
            'JP1': (73.5, 34.0), 'JP2': (68.0, 34.0), 'JP3': (68.0, 38.0),
        }
        # Put tall/rear-accessible parts (electrolytics, jumpers, power diodes) on B.Cu;
        # put dense SMDs primarily on F.Cu with B.Cu fallback!
        def auto_side_pref(ref):
            if ref in ('C2', 'C4', 'C11', 'JP1', 'JP2', 'JP3', 'D1', 'D2', 'D3', 'L1'):
                return ['B', 'F']
            if ref.startswith('TP'):
                return ['B', 'F']
            return ['F', 'B']

    # Build peer connectivity map so passives cluster near their parent IC/jack/connector
    part_nets = {ref: set() for ref in fps}
    for (ref, _pin), ni in pad_nets.items():
        nm = ni.GetNetname()
        if nm and nm != 'GND' and not nm.startswith('unconnected-'):
            part_nets[ref].add(nm)

    # Sort remaining components: ICs & inductors & big 2512/electrolytic first, then bypass caps, then resistors/diodes, then test pads
    rest = [r for r in fps if r not in placed]
    def part_area(ref):
        f = fps[ref]
        bb = courtyard_local(f)
        return (bb[2]-bb[0]) * (bb[3]-bb[1])
    def part_prio(ref):
        if ref in ic_targets: return 0
        if ref.startswith('U'): return 1
        if ref.startswith(('L', 'D', 'Q', 'JP')): return 2
        if ref.startswith('C'): return 3
        if ref.startswith('R'): return 4
        if ref.startswith('TP'): return 6
        return 5
    rest.sort(key=lambda r: (part_prio(r), -part_area(r), r))

    # Candidate grid (0.75 mm step across board interior)
    grid = [(round(BX + 0.8 + i * 0.75, 3), round(BY + 0.8 + j * 0.75, 3))
            for i in range(int((BW - 1.6) / 0.75) + 1)
            for j in range(int((BH - 1.6) / 0.75) + 1)]
    bounds = (BX + 0.45, BY + 0.45, BX + BW - 0.45, BY + BH - 0.45)

    for ref in rest:
        f = fps[ref]
        # Compute target from explicit table or centroid of already-placed connected peers
        if ref in ic_targets:
            tx, ty = ic_targets[ref]
        else:
            peers = []
            for nm in part_nets[ref]:
                # Weight signal nets strongly, power rails lightly
                w_net = 0.25 if nm in POWER_NETS else 2.0
                for other in net_refs.get(nm, []):
                    if other != ref and other in placed:
                        peers.append((placed[other][0], placed[other][1], w_net))
            if peers:
                tw = sum(q[2] for q in peers)
                tx = sum(q[0]*q[2] for q in peers) / tw
                ty = sum(q[1]*q[2] for q in peers) / tw
            else:
                tx, ty = W16 / 2, BY + BH / 2

        # Score grid points by Manhattan distance to target
        pts = sorted(grid, key=lambda q: abs(q[0]-tx) + abs(q[1]-ty))
        placed_ok = False
        sides = auto_side_pref(ref)
        for side in sides:
            if side == 'B' and not f.IsFlipped():
                f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
            elif side == 'F' and f.IsFlipped():
                f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
            occ = occ_f if side == 'F' else occ_b
            best = None
            for angle in (0.0, 90.0):
                f.SetOrientationDegrees(angle)
                local_bb = expand(courtyard_local(f), 0.14)
                for x, y in pts:
                    sc = abs(x-tx) + abs(y-ty)
                    if best and sc >= best[0]:
                        break
                    bb = translated(local_bb, x, y)
                    if bb[0] < bounds[0] or bb[1] < bounds[1] or bb[2] > bounds[2] or bb[3] > bounds[3]:
                        continue
                    if any(intersects(bb, o) for o in occ):
                        continue
                    best = (sc, x, y, angle)
                    break
            if best:
                _, x, y, angle = best
                bm = 0.85 if ref in ('U9', 'U10') else 0.12
                place_exact(ref, x, y, angle, side, pad_margin=0.18, body_margin=bm)
                placed_ok = True
                break
        if not placed_ok:
            raise RuntimeError(f'{board_name}: could not place {ref} ({comp_meta[ref]})')

    add_edge_cuts(b)
    add_gnd_plane(b)
    if board_name == 'Core':
        # Required -12V / PIN 1 rear silkscreen mark aligned with J3 pins 1-2 (NEG_IN) and +12V at pins 9-10
        add_text(b, '+12V', 11.5, 83.4, 0.95, p.B_SilkS)
        add_text(b, '-12V PIN1', 4.0, 101.1, 0.90, p.B_SilkS, angle=90.0)
        add_text(b, 'I2C0', 73.5, 14.5, 0.90, p.B_SilkS)
        add_text(b, '4 SCL', 67.2, 18.19, 0.85, p.B_SilkS)
        add_text(b, '3 SDA', 67.2, 20.73, 0.85, p.B_SilkS)
        add_text(b, '2 GND', 67.2, 23.27, 0.85, p.B_SilkS)
        add_text(b, '1 PWR', 67.2, 25.81, 0.85, p.B_SilkS)
        add_text(b, 'RASTOUILLE S7 CORE', W16 / 2, BY + 2.0, 1.0, p.F_SilkS)
    else:
        add_text(b, 'RASTOUILLE S7 PANEL', W16 / 2, BY + 2.0, 1.0, p.B_SilkS)

    b.BuildListOfNets()
    b.BuildConnectivity()

    pcb_file = proj_dir / f'{proj}.kicad_pcb'
    p.SaveBoard(str(pcb_file), b)
    write_project_rules(proj_dir, proj)
    dsn_file = pcb_file.with_suffix('.dsn')
    assert p.ExportSpecctraDSN(b, str(dsn_file)), f'DSN export failed for {proj}'

    # Patch DSN: mark In1.Cu as (type power) paired with KiCad's exported (plane GND (polygon In1.Cu ...))
    # so Freerouting places ZERO tracks on In1.Cu while routing vias freely through it.
    # Route at >= 0.18 mm clearance (above 0.15 mm DRC min), with 0.50 mm PowerTrunk / 0.25 mm PowerFine.
    import re
    dsn_text = dsn_file.read_text()
    dsn_text = re.sub(r'\(layer In1\.Cu\s+\(type signal\)', '(layer In1.Cu\n      (type power)', dsn_text)
    dsn_text = dsn_text.replace('(clearance 200)', '(clearance 180)')
    m = re.search(r'(\(class kicad_default\b)([\s\S]*?)(\n\s*\(circuit)', dsn_text)
    if m:
        tokens = re.findall(r'"[^"]+"|\S+', m.group(2))
        trunks = [t for t in tokens if t.strip('"') in POWER_TRUNK]
        fines = [t for t in tokens if t.strip('"') in POWER_FINE]
        rest_toks = [t for t in tokens if t.strip('"') not in POWER_NETS]
        extra = ''
        if trunks:
            extra += (
                '\n    (class PowerTrunk ' + ' '.join(trunks) +
                '\n      (circuit\n        (use_via "Via[0-3]_600:300_um")\n      )'
                '\n      (rule\n        (width 500)\n        (clearance 200)\n      )\n    )'
            )
        if fines:
            extra += (
                '\n    (class PowerFine ' + ' '.join(fines) +
                '\n      (circuit\n        (use_via "Via[0-3]_600:300_um")\n      )'
                '\n      (rule\n        (width 250)\n        (clearance 180)\n      )\n    )'
            )
        dsn_text = dsn_text[:m.start()] + m.group(1) + ' ' + ' '.join(rest_toks) + m.group(3) + dsn_text[m.end():]
        idx = dsn_text.rfind('\n  (wiring')
        assert idx > 0
        close_net = dsn_text.rfind('  )', 0, idx)
        dsn_text = dsn_text[:close_net] + extra + '\n' + dsn_text[close_net:]
    dsn_file.write_text(dsn_text)
    print(f'{proj}: placed {len(fps)} footprints on 4 layers; DSN exported -> {dsn_file.name}', flush=True)
    return pcb_file, dsn_file, fps

def verify_mezzanine_alignment(core_fps, panel_fps):
    for c_ref, p_ref, n in [('J1', 'J101', 26), ('J2', 'J102', 36)]:
        cpads = {a.GetNumber(): xy(a.GetPosition()) for a in core_fps[c_ref].Pads()}
        ppads = {a.GetNumber(): xy(a.GetPosition()) for a in panel_fps[p_ref].Pads()}
        max_err = 0.0
        for i in range(1, n + 1):
            cx, cy = cpads[str(i)]
            px, py = ppads[str(i)]
            err = math.hypot(cx - px, cy - py)
            max_err = max(max_err, err)
            assert err < 0.01, f'Mezzanine mismatch {c_ref}.{i} ({cx:.2f},{cy:.2f}) vs {p_ref}.{i} ({px:.2f},{py:.2f})'
        print(f'Mezzanine {c_ref} <-> {p_ref} ({n} pins): EXACT match (max error {max_err:.4f} mm)')

def autoroute(dsn_file, max_passes=40):
    ses_file = dsn_file.with_suffix('.ses')
    log_file = dsn_file.with_suffix('.router.log')
    ses_file.unlink(missing_ok=True)
    cmd = [
        'java', '-Djava.awt.headless=true', '-jar', str(JAR),
        '-de', str(dsn_file), '-do', str(ses_file),
        '--router.autorouter.via_in_pad=false',
        '--router.autorouter.via_touching_pad=false',
        f'--router.autorouter.max_passes={max_passes}',
        '--router.max_threads=4',
    ]
    print(f'Running Freerouting on {dsn_file.name} (max_passes={max_passes})...', flush=True)
    with log_file.open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    text = log_file.read_text(errors='replace')
    assert 'via_in_pad = true' not in text and 'via_touching_pad = true' not in text, \
        f'Freerouting enabled via-in-pad on {dsn_file.name}'
    assert ses_file.is_file(), f'No SES produced for {dsn_file.name}; check {log_file}'
    print(f'Freerouting finished {ses_file.name}', flush=True)
    return ses_file

def finalize_board(pcb_file, ses_file):
    b = p.LoadBoard(str(pcb_file))
    assert p.ImportSpecctraSES(b, str(ses_file)), f'Failed to import {ses_file}'

    # Ensure every track meets >= 0.16 mm fabrication floor (above 0.15 mm DRC min)
    for t in b.GetTracks():
        if t.Type() == p.PCB_TRACE_T and t.GetWidth() < p.FromMM(0.16):
            t.SetWidth(p.FromMM(0.16))

    # Ensure solid GND plane exists on In1.Cu and verify zero traces on In1.Cu
    in1_tracks = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetLayer() == p.In1_Cu]
    print(f'{pcb_file.name}: In1.Cu non-plane tracks = {len(in1_tracks)}')
    if not list(b.Zones()):
        add_gnd_plane(b)

    filler = p.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    b.BuildConnectivity()
    p.SaveBoard(str(pcb_file), b)
    write_project_rules(pcb_file.parent, pcb_file.stem)

    # Check via-in-SMD-pad clearance independently using repo via_rules
    vias = via_rules.measure(b)
    print(f'{pcb_file.name}: vias={vias["vias"]}, smd_pads={vias["smd_pads"]}, '
          f'tightest_hole_to_smd={vias["tightest_hole_to_smd_pad_mm"]} mm, '
          f'vias_in_smd_pads={vias["vias_in_smd_pads"]}')

    # Run native KiCad 10 DRC
    drc_json = pcb_file.with_suffix('.drc.json')
    subprocess.run([CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '-o', str(drc_json), str(pcb_file)],
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rpt = json.loads(drc_json.read_text())
    errs = [v for v in rpt.get('violations', []) if v.get('severity') == 'error']
    warns = [v for v in rpt.get('violations', []) if v.get('severity') == 'warning']
    unconn = rpt.get('unconnected_items', [])
    print(f'{pcb_file.name} DRC: {len(errs)} errors, {len(warns)} warnings, {len(unconn)} unconnected')
    if errs:
        from collections import Counter
        print('  Error breakdown:', dict(Counter(e['type'] for e in errs)))
    if warns:
        from collections import Counter
        print('  Warning breakdown:', dict(Counter(w['type'] for w in warns)))
    return len(errs), len(unconn), vias

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--place-only', action='store_true')
    ap.add_argument('--passes', type=int, default=40)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        core_pcb, core_dsn, core_fps = build_board('Core', work)
        panel_pcb, panel_dsn, panel_fps = build_board('Panel', work)
        verify_mezzanine_alignment(core_fps, panel_fps)

    if args.place_only:
        return

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_panel = pool.submit(autoroute, panel_dsn, args.passes)
        f_core = pool.submit(autoroute, core_dsn, args.passes)
        panel_ses = f_panel.result()
        core_ses = f_core.result()

    for pcb, ses in [(panel_pcb, panel_ses), (core_pcb, core_ses)]:
        finalize_board(pcb, ses)

if __name__ == '__main__':
    main()
