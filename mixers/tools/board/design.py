"""Physical design of the two B:MIX boards: which part goes where, fixed positions, rules.

Coordinates are panel millimetres seen from the front, as in Panel-map.csv. Both boards use them,
so a stack pin has the same position on the control board and on the main board.
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

MIXERS = Path(__file__).resolve().parents[2]
sys.path.append(str(MIXERS / 'tools'))
import values

PROJECT = MIXERS / 'kicad/B-MIX'
BOARDS = ('control', 'main')
LAYERS = ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu')
OUTLINE = (0.6, 9.25, 49.88, 119.25)      # left, top, right, bottom: 110 mm high, inside the 10 HP panel
OFFSET = (100.0, 40.0)                    # panel origin on the KiCad sheet

TRACK, CLEARANCE, POWER_TRACK, GROUND_TRACK = 0.2, 0.15, 0.5, 0.3
VIA, DRILL = 0.5, 0.3
EDGE_SMD = 2.5                            # JLCPCB: component body to board edge
COURTYARD = 0.15                          # KiCad courtyards reach at least this far past the pads
RAILS = ('+12A', '-12A', '+5C')
# The whole supply current runs here on outer copper, from the power header through the MOSFETs to the ferrites.
ENTRY_NETS = ('RAW_P', 'RAW_N', 'Net-(Q703-S)', 'Net-(Q704-S)')
# Raw -12 V has the longest way, so it is wider. Raw +12 V passes between two stack pins, where only 0.5 mm fits.
WIDE_NETS, WIDE_TRACK = ('RAW_N', 'Net-(Q704-S)'), 1.0
POWER_NETS = RAILS + ENTRY_NETS

# Everything on the control board. The rest is on the main board.
CHANNEL_CONTROL = ('J01 J02 SW01 RV01 D02 D03 R01 C01 R07 C06 R20 R21 C12 R22 '
                   'C11 R15 R16 R17 R18 R19 Q01').split()
SHARED_CONTROL = ('J701 J702 J703 RV701 J709 J711 D702 D704 D705 D706 Q701 Q702 '
                  'U702 U703 U705 U707 U709 U710 U711 C705 C706 C709 C710 C711 '
                  'C724 C725 C728 C731 C734 C735 C736 C737 '
                  'R731 R732 R733 R734 R735 R736 R739 R740 R741 R742 R743 R744 R746 R747 R749 R750 '
                  'R751 R752 R753 R754 R755 R756 R757 R758 R759 R760 R761 R762').split()


def schematic_digest():
    """One hash over every sheet. The board report carries it, so that a later change to the schematic is noticed."""
    h = hashlib.sha256()
    for file in sorted(PROJECT.glob('*.kicad_sch')):
        h.update(file.name.encode() + b'\0' + file.read_bytes())
    return h.hexdigest()


def board_schematic(folder, board):
    """Turn a copy of the project into the schematic of one board: parts of the other board are marked as not on the board.

    KiCad compares a board with the schematic of the same name, so its own parity check can then run on each board."""
    name, away = 'B-MIX-' + board, 0
    for file in sorted(folder.glob('*.kicad_sch')):
        lines = file.read_text(encoding='utf-8').split('\n')
        for i, line in enumerate(lines):
            refs = set(re.findall(r'\(reference "([A-Z]+\d+)"\)', line)) if line.startswith('(symbol (lib_id ') else ()
            sides = {board_of(r) for r in refs}
            assert len(sides) < 2, (refs, 'one symbol, two boards')
            if refs and sides != {board}:
                assert line.count('(on_board yes)') == 1, refs
                lines[i] = line.replace('(on_board yes)', '(on_board no)')
                away += len(refs)
        file.write_text('\n'.join(lines).replace('(project "B-MIX"', f'(project "{name}"'), encoding='utf-8')
    (folder / 'B-MIX.kicad_sch').rename(folder / (name + '.kicad_sch'))
    return away


def split(ref):
    kind, copy, number = re.match(r'([A-Z]+)(\d)(\d\d)$', ref).groups()
    return kind, int(copy), number


# Bare pads for a probe, on the rear of the main board, where they can be reached while the module runs on the bench.
# x, y, and on which side of the pad its name is printed: -1 towards smaller x. Each stands where its net passes and few tracks do.
# The ground pad is between +12 V and +5 V, so that a slipping probe cannot join those two.
TEST_PADS = {'TP1': (29.5, 113.5, -1), 'TP4': (33.5, 113.5, 1), 'TP3': (39.5, 113.5, 1), 'TP2': (27.0, 84.5, 1),
             'TP5': (39.5, 78.5, 1), 'TP6': (32.0, 52.4, -1), 'TP7': (31.6, 103.5, -1), 'TP8': (31.6, 106.3, -1),
             **{f'TP{11 + 2 * i + j}': (x, round(y + 2.8 * j, 1), to) for i, (x, y, to) in enumerate(
                 ((13.3, 39.5, 1), (13.3, 12.4, 1), (13.3, 74.0, 1), (20.5, 53.0, -1), (39.5, 105.6, 1), (39.5, 98.0, 1))) for j in range(2)}}
TEST_PAD, TEST_PAD_CLEAR = 1.5, 1.0       # mm across, and to any other bare copper, so that a probe touches only one net
CABLE = (24.0, 53.3, 49.88, 74.9)         # the ribbon cable leaves the power header to either side. No test pad here


def board_of(ref):
    if ref in TEST_PADS:
        return 'main'
    kind, copy, number = split(ref)
    if copy == 7:
        return 'control' if ref in SHARED_CONTROL else 'main'
    return 'control' if kind + number in CHANNEL_CONTROL else 'main'


# The assembly machine works on one side of each board: the side that faces the other board.
# Everything else is soldered by hand: panel parts, headers, the LEDs, and these chips on the rear of the main board.
MACHINE = {'control': 'B', 'main': 'F'}
HAND_REAR = ('U701', 'U704', 'U706')
ELECTROLYTICS = ('C712', 'C715')           # the two supply capacitors that can be soldered the wrong way round

# Each 100 nF, the chip it serves and its supply pin.
SUPPLY = {'OPA1679': {'+12A': '4', '-12A': '11'}, 'SSI2164': {'+12A': '16', '-12A': '9'},
          'OPA1688': {'+12A': '8', '-12A': '4'}, 'TLV9064': {'+5C': '4'},
          '74HC14': {'+5C': '14'}, 'LM2903B': {'+5C': '8'}}
GROUND = {'TLV9064': '11', '74HC14': '7', 'LM2903B': '4', 'SSI2164': '8'}
BYPASS = {'C722': 'U701', 'C723': 'U701', 'C724': 'U702', 'C725': 'U703', 'C726': 'U704', 'C727': 'U704',
          'C728': 'U705', 'C729': 'U706', 'C730': 'U706', 'C731': 'U707', 'C732': 'U708', 'C733': 'U708',
          'C734': 'U709', 'C735': 'U709', 'C736': 'U710', 'C737': 'U711'}
for _i in '123456':
    BYPASS.update({f'C{_i}19': f'U{_i}01', f'C{_i}20': f'U{_i}01', f'C{_i}21': f'U{_i}02'})

# The other supply capacitors, at the power entry and the regulator. Their second pad is on ground.
SUPPLY_CAPS = ('C713', 'C714', 'C716', 'C717', 'C718', 'C719', 'C720', 'C721')

# Loops outside the chips that must stay short: (part, pad) lists with a weight.
CLOSE = [([('J708', '1'), ('Q704', '3')], 14), ([('Q704', '2'), ('FB702', '1')], 6),      # unprotected -12 V stays beside the power header
         ([('FB702', '2'), ('C715', '2')], 4), ([('J708', '10'), ('Q703', '3')], 8), ([('Q703', '2'), ('FB701', '1')], 5),
         ([('FB701', '2'), ('C712', '1'), ('C713', '1'), ('C714', '1')], 1.5),
         ([('FB702', '2'), ('C715', '2'), ('C716', '1'), ('C717', '1')], 1.5),
         ([('U712', '1'), ('C719', '1')], 5), ([('U712', '1'), ('C718', '1')], 3),
         ([('U712', '3'), ('C720', '1')], 5), ([('U712', '3'), ('C721', '1')], 3),
         ([('U712', '3'), ('R776', '1')], 1), ([('C714', '1'), ('U712', '1')], .5)]


# The router's random start. Others were tried: this one gave the least crosstalk.
ROUTER_SEED = {'control': 1, 'main': 11}


def stack_y(pin):
    return 14.0 + 2.54 * (pin - 1)


# The gap between the two jack columns is the only place on the control board that takes a SOIC-14.
CHIPS_CONTROL = {'U703': 26.0, 'U702': 40.0, 'U705': 66.0, 'U707': 88.0, 'U711': 109.0}

STACK_X = {'J709': 23.8, 'J710': 23.8, 'J711': 34.8, 'J712': 34.8}


def fixed():
    """ref -> (x, y, angle, side). x, y is the footprint origin."""
    out = {}
    with open(MIXERS / 'kicad/Panel-map.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['module'] != 'B-MIX':
                continue
            refs = row['symbol_refs'].split()
            x, y = float(row['x_mm']), float(row['y_mm'])
            if refs[0][0] == 'D':
                for ref, dx in zip(refs, (-.52, .52)):    # green and red share one window
                    out[ref] = (x + dx, y, 90, 'F')
            else:
                out[refs[0]] = (x, y, 0, 'F')
    for ref, x in STACK_X.items():
        out[ref] = (x, stack_y(1), 0, 'B' if ref in ('J709', 'J711') else 'F')
    # Cable headers on the rear, seen from the front. Pad 1 is the origin and even pins lie towards -x.
    for ref, cx, top in (('J706', 6.0, 15.0), ('J704', 6.0, 36.0), ('J707', 6.0, 104.0),
                         ('J705', 43.8, 15.0), ('J708', 43.8, 59.0)):
        out[ref] = (cx + 1.27, top, 0, 'B')
    for ref, y in CHIPS_CONTROL.items():
        out[ref] = (11.66, y, 0, 'B')
    out.update({ref: (x, y, 0, 'B') for ref, (x, y, _) in TEST_PADS.items()})
    return out


# Copper on In2, as (left, top, right, bottom). Ground fills whatever the supplies leave.
# The VCAs stand on the rear, so the plane under them is what their inputs and outputs couple to: that has to be ground.
# The same goes for the volume pot, its wipers and the stack pins of the headphone feed.
# FEED is the longest copper from a chip pin to its plane.
_L, _T, _R, _B = OUTLINE
VCA_BAND = (9.5, STACK_X['J710'])            # on the right as far as the stack row, whose holes break up a plane anyway
VCA_PINS = (12.1, 20.0)                    # keeps the VCAs clear of both edges
SUPPLY_IN2 = {'control': {'+5C': [OUTLINE]},
              'main': {'+12A': [(_L, _T, VCA_BAND[0], _B), (VCA_BAND[0], 110.0, 36.5, _B)],       # with the regulator at the bottom
                       '-12A': [(VCA_BAND[1], _T, 27.5, 95.0), (27.5, 58.5, 40.5, 68.5)],         # with an arm to the power entry
                       '+5C': [(27.5, _T, _R, 58.5), (40.5, 58.5, _R, 68.5), (27.5, 68.5, _R, 110.0),
                               (VCA_BAND[1], 106.5, 27.5, 110.0), (36.5, 110.0, _R, _B)]}}
GROUND_IN2 = {'control': [(21.5, 95.5, 26.1, 106.6), (31.6, 107.8, _R, _B)], 'main': []}
QUIET_GAP, QUIET_KEEP = 1.0, .7            # mm of ground on In2 past a quiet track or via on the rear, and the least at a chip pad
FEED = 30.0
BYPASS_REACH, BYPASS_GROUND = 2.2, 2.0     # mm, bypass capacitor to the chip's supply pin and to its own ground via
BYPASS_RUN = 3.0                           # mm of track between them

# M2.5 screws through both boards, with an 11 mm spacer between them. No part and no track within SPACER_KEEP of the centre.
SPACERS = ((29.0, 25.9), (29.0, 89.9))
SPACER, SPACER_KEEP = 'MountingHole:MountingHole_2.7mm_M2.5', 2.9

# Silkscreen, x and y in panel millimetres.
TITLE = {'control': (30.0, 10.5), 'main': (29.0, 116.6)}
MARKS = {'control': [],
         'main': [(43.8, 49.2, 'ROW OUT', 1.0), (43.8, 52.7, '-12V  PIN 1', 1.0), (43.8, 76.0, 'POWER', 1.0),
                  (6.0, 26.4, 'MAIN UP', 1.0), (6.0, 29.7, 'CV IN', 1.0), (6.0, 97.0, 'MAIN DOWN', 1.0)]}
# Kept free of parts on the rear, so that these labels stay readable.
RESERVED = {'control': [], 'main': [(38.8, 48.7, 48.8, 53.3), (39.8, 75.0, 47.8, 77.0), (1.0, 25.9, 11.0, 30.2), (1.0, 96.0, 11.0, 98.0)]}

# The printed pin 1 arrow beside each cable header on the left.
RESERVED['main'] += [(10.8, y - .7, 12.1, y + .7) for y in (15.0, 36.0, 104.0)]

# Virtual grounds that collect six channels each. Every millimetre picks up noise.
BUS_NODES = tuple(f'Net-(U708{s}-−)' for s in 'ABCD')


# Nodes that must not pick anything up: op-amp and VCA inputs that sum currents, and the feed and the wipers of the headphone volume pot.
# They run on the front, over the ground plane, or on the rear where In2 is ground too.
QUIET = re.compile(r'Net-\((U70[146][A-D]-IN|U[1-6]01[A-D]-−|U708[A-D]-−|U708[BD]-\+|RV701[AB]-W)\)|HPT_[LR]')


def tone(name):
    """2: a quiet node, which must not pick anything up. 1: a net that could be heard there. 0: neither."""
    if name == 'GND' or re.match(r'(/.*/)?(KNOB|LVL|VC\d|V_|LIVE|MONO|OK_|TRIP)', name):
        return 0
    return 2 if QUIET.fullmatch(name) else 1


def loudness(name):
    return 2 if name.startswith(('+12', '-12', 'RAW')) else 1


def quietness(name):
    """How little a quiet node may pick up. The inputs of the VCAs come first."""
    return 25 if name.endswith('-IN)') else 4 if name.startswith(('HPT', 'Net-(RV701')) else 8 if name.startswith('Net-(U708') else 10


def cut(box, hole):
    """What is left of a rectangle without another one, as rectangles that do not overlap."""
    x, y, X, Y = box
    u, v, U, V = max(x, hole[0]), max(y, hole[1]), min(X, hole[2]), min(Y, hole[3])
    if u >= U or v >= V:
        return [box]
    return [q for q in ((x, y, X, v), (x, V, X, Y), (x, v, u, V), (U, v, X, V)) if q[0] < q[2] and q[1] < q[3]]


def supply_in2(board):
    """net -> rectangles of its copper on In2."""
    out = {}
    for name, boxes in SUPPLY_IN2[board].items():
        for hole in GROUND_IN2[board]:
            boxes = [q for box in boxes for q in cut(box, hole)]
        out[name] = boxes
    return out
