"""Every component value and design constant of B:MIX, B:SEND and B:CV, in one place.

The schematic generator, the netlist check, the calculations and the SPICE models all read this file.
Change a value here, then run tools/update_kicad.py.
"""
import re

REV = 'A2.10'

# Audio input: jack -> RF filter -> AC coupling -> inverting buffer
R_RF, C_RF = '2k2', '150p C0G'
C_AC = '4u7/50V X7R'
R_IN, C_IN = '68k', '10p C0G'

# SSI2164 cell and current-to-voltage converter
R_VCA, C_IV = '20k', '68p C0G'
R_SNUB, C_SNUB = '220R', '1n2 C0G'

# Level knob (linear pot with a wiper shunt for the taper) and its filter
POT_LEVEL = 'B100k'
R_TAPER = '10k'
R_LVL, C_LVL = '10k', '100n'

# Mute switch debounce and click-free ramp
R_PULL, R_DEB, C_DEB = '10k', '1k', '220n'
R_CLOSE, R_OPEN, C_SLEW = '150k', '6k8', '100n'

# B:CV input filter and gain-control summer (three equal legs, gain 2)
R_CVPD, R_CVF, C_CVF = '4k7', '1k', '10n'
R_LEG, R_SUMG, C_SUMG = '100k', '10k', '68p C0G'

# Buses. The first op-amp sums the local row. The second adds UP - UP_REF and restores polarity.
R_MAIN, C_MAIN = '10k', '22p C0G'
R_SEND, C_SEND = '47k', '10p C0G'
R_BUS, C_BUS = '10k', '22p C0G'
R_UP, R_UPG = '20k', '10k'
# Ties UP_REF to local ground when no cable is fitted. All sides share this node through R_BUS, so an open
# pin would leak treble from left to right. 100 ohm is still far above the cable, so ground sensing works.
R_REFPD = '100R'
R_LINK = '100R'
R_OUT = '470R / 0.5W'
R_ROW_IN, R_ROWPD = '2k2', '1M'  # receiver series resistor, then pulldown

# Level indicators and peak warning
R_MIN = '20k'                   # one per detector diode on the input indicators
R_MOUT, R_MATT = '1k', '20k'   # output meters: isolation, then attack after the peak tap
C_MET = '47n'
R_DIVT, R_DIVB = '470k', '100k'
R_BASE, R_EMIT, R_DARK = '1k', '1k', '470k'
R_TRIPT, R_TRIPB, C_TRIP = '20k', '10k', '100n'
R_DIS, R_HOLD, C_HOLD, R_RED = '1k', '470k', '47n', '1k'

# Headphones
R_PH, R_PHW, R_PHO = '56k', '100k', '22R / 0.5W'
POT_AUDIO = 'A10k'

# B:CV balance and VCA. GL and GR run from +5 V (unity) to 0 V (off).
POT_BAL = 'B10k'
R_K, R_BAL, R_PANF = '100k', '200k', '200k'
R_NORM = '470R'
R_CLAMP = '2k2'
R_SLOPE = '1M'                  # gentle part: 2 dB per volt
R_KNEEV, R_KNEEG = '6k8', '10k'  # steep part near zero, in series with a diode
R_CMD = '100k'
C_CTL = '10p C0G'
R_MIDT, R_MIDB = '10k', '10k'           # VMID = 2.5 V
R_KNT, R_KNB, R_KNTRIM = '100k', '20k', '1M'  # VKNEE = 0.82 V

C_REF = '1u'

# Supply and shared parts
# Schottky diodes: one family of SOT-23 pairs. The arrows show the current, and pin 3 is the shared pin.
D_CLAMP = 'BAS70-04'            # 1 -> 3 -> 2, holds pin 3 between the rails on 1 and 2
D_COMK = 'BAS70-05'             # 1 -> 3 <- 2, common cathode: the higher input wins
D_COMA = 'BAS70-06'             # 1 <- 3 -> 2, common anode: the lower input wins
FERRITE = '600R@100MHz'
C_ELEC, C_BULK, C_REG, C_BYP = '47u/25V Elec', '10u/25V', '1u', '100n'
R_PRELOAD = '470R'

# Board-to-board stack of B:MIX, pins 1 to 36 from top to bottom. The control board carries the panel parts,
# the main board the audio path and the cables. STACK_A sits beside the jacks, STACK_C beside the knobs.
_G, _P, _N, _F = 'GND', '+12A', '-12A', '+5C'
STACK_A = ['RF1L', _G, 'RF1R', _G, _G, _G, 'RF2L', _G, 'RF2R', _G, _G, 'RF3L', _G, 'RF3R', _G, _G, 'RF4L', _G,
           'RF4R', _G, _G, 'RF5L', _G, 'RF5R', _G, _G, 'RF6L', _G, 'RF6R', _G, 'OUT_L', 'OUT_R', _G, 'HPT_L', _G, 'HPT_R']
STACK_C = [_G, 'KNOB1', 'PEAK1', 'MUTE1', _G, _F, _G, 'KNOB2', 'PEAK2', 'MUTE2', _G, _F, _G, 'KNOB3', 'PEAK3', 'MUTE3', _G, _G,
           _G, 'KNOB4', 'PEAK4', 'MUTE4', _G, _F, _G, 'KNOB5', 'PEAK5', 'MUTE5', _P, _N, 'KNOB6', 'PEAK6', 'MUTE6', _G, 'PK_L', 'PK_R']

# Bare copper pads for a probe on the rear of the B:MIX main board. Each is on the net of the same name.
# TP9 and TP10 were PH_L and PH_R. Those nets never leave the control board, so probe them at the headphone jack.
TEST_POINTS = {'TP1': '+12A', 'TP2': '-12A', 'TP3': '+5C', 'TP4': 'GND', 'TP5': 'RAW_P', 'TP6': 'RAW_N', 'TP7': 'BUS_L', 'TP8': 'BUS_R',
               **{f'TP{11 + i}': f'VC{1 + i // 2}{"LR"[i % 2]}' for i in range(12)}}

# Device figures used by the calculations
VCC = 5.0
VC_LAW = 0.033          # SSI2164, volts per dB
PHONES_IQ = 0.0016      # OPA1688 typical idle current per amplifier
PHONES_THETA = 116.1    # OPA1688 SOIC-8 reference-board junction-to-ambient, deg C/W
BUS_CLIP = 11.2         # OPA1679 swing on +/-12 V, estimated
# BAS70 family fitted to the Diodes Inc. DS11007 typical curve: 0.30 V at 0.1 mA, 0.38 V at 1 mA
DIODE_MODEL = 'D(IS=2.9e-9 N=1.09 RS=20 XTI=2 EG=0.69)'
# Phase margin at unity gain. 55 degrees is in the TLV9064 table. 60 for the OPA1679 is a cautious reading
# of its phase-margin plot at 50 pF or less, not a guaranteed value.
GBW = {'OPA1679': 16e6, 'TLV9064': 10e6}
PM_UNITY = {'OPA1679': 60.0, 'TLV9064': 55.0}
C_STRAY = 14e-12        # op-amp input plus board capacitance at a summing node


def num(value):
    """'4k7' -> 4700.0, '4u7/50V X7R' -> 4.7e-06, 'B100k' -> 100000.0"""
    m = re.match(r'^[AB]?(\d+)([RkMpnu])(\d*)', value)
    return float(m[1] + '.' + (m[3] or '0')) * {
        'R': 1, 'k': 1e3, 'M': 1e6, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6}[m[2]]


def spice():
    """The .param block included by every SPICE model in kicad/Checks."""
    keep = [k for k, v in globals().items()
            if k.startswith(('R_', 'C_', 'POT_')) and isinstance(v, str)]
    lines = [f'.param {k.lower()}={num(globals()[k]):.6g}' for k in keep]
    lines += [f'.param vcc={VCC:g} vc_law={VC_LAW:g}', f'.model Dsch {DIODE_MODEL}']
    return ('* Generated from tools/values.py by tools/update_kicad.py. Do not edit.\n'
            + '\n'.join(lines) + '\n')
