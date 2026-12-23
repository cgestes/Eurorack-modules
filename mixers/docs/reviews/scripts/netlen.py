"""Lengths, layers and vias of the audio nets, on both layouts."""
import re
import sys
from collections import defaultdict

from lib import BOARDS, Board

GROUPS = [
    ('VCA input (U70x IN pins)', r'^Net-\(U70[146][A-D]-IN\)$'),
    ('VCA output / I-V summing node (Ux01B/D -)', r'^Net-\(U[1-6]01[BD]-−\)$'),
    ('Input stage summing node (Ux01A/C -)', r'^Net-\(U[1-6]01[AC]-−\)$'),
    ('VCA control VC_L/VC_R', r'^VC\d[LR]$'),
    ('Main summing nodes (U708 -)', r'^Net-\(U708[A-D]-−\)$'),
    ('Main sum + inputs (U708B/D +)', r'^Net-\(U708[BD]-\+\)$'),
    ('NEG_L/R', r'^/Main_sum/NEG_[LR]$'),
    ('BUS_L/R', r'^BUS_[LR]$'),
    ('OUT_L/R', r'^OUT_[LR]$'),
    ('POSTnL/R', r'^POST\d[LR]$'),
    ('N_L/N_R (input stage out)', r'^/Channel_\d/N_[LR]$'),
    ('RFnL/R (after 2k2)', r'^RF\d[LR]$'),
    ('Jack tip nets (MONO, J-PadT)', r'^(/Channel_\d/MONO|Net-\(J\d02-PadT\))$'),
    ('AC-coupled input (C102/C107 pad2)', r'^Net-\(C[1-6]0[27]-Pad2\)$'),
    ('Headphone: C707/8-Pad2', r'^Net-\(C70[78]-Pad2\)$'),
    ('Headphone: HPT_L/R', r'^HPT_[LR]$'),
    ('Headphone: pot wipers', r'^Net-\(RV701[AB]-W\)$'),
    ('Headphone: U709 feedback', r'^Net-\(U709[AB]-−\)$'),
    ('Headphone: PH_L/R', r'^PH_[LR]$'),
    ('UPML/UPMR/UP_REF/DNM', r'^(UPM[LR]|UP_REF|DNM[LR])$'),
    ('PK_L/PK_R (rectified bus)', r'^PK_[LR]$'),
    ('PEAKn', r'^PEAK\d$'),
    ('Rectifier anodes D101 etc', r'^Net-\(D[1-7]0[13]-Pad[12]\)$'),
    ('MUTEn (74HC14 out)', r'^MUTE\d$'),
    ('LIVE (74HC14 out)', r'^/Channel_\d/LIVE$'),
    ('OK_L/OK_R (74HC14 out)', r'^OK_[LR]$'),
    ('LED cathodes', r'^Net-\(D[1-7]0[24]-K\)$'),
    ('Red overload LED drive', r'^Net-\(D70[56]-A\)$'),
    ('Filtered level and mute-ramp nodes (Ux02A/B +)', r'^Net-\(U[1-6]02[AB]-\+\)$'),
    ('Gain-control summing inputs (Ux02C/D + and -)', r'^Net-\(U[1-6]02[CD]-[−+]\)$'),
    ('Meter envelope C705/C706', r'^Net-\(C70[56]-Pad1\)$'),
    ('Raw supply', r'^RAW_[PN]$'),
    ('Comparator outs', r'^Net-\(U710[AB]-OC\)$'),
    ('KNOBn', r'^KNOB\d$'),
    ('CVnL/R', r'^CV\d[LR]$'),
    ('THRUnL/R', r'^THRU\d[LR]$'),
]


def main():
    for lay, boards in BOARDS.items():
        bs = {k: Board(v) for k, v in boards.items()}
        print('=' * 20, lay)
        allnets = set()
        for b in bs.values():
            allnets |= set(b.by_net) | set(b.pads_by_net)
        for title, pat in GROUPS:
            rows = []
            for net in sorted(n for n in allnets if re.match(pat, n)):
                tot = 0
                parts = []
                nv = 0
                for bn, b in bs.items():
                    ln = b.net_len(net)
                    if ln or net in b.pads_by_net:
                        v = len(b.vias_by_net.get(net, []))
                        nv += v
                        tot += sum(ln.values())
                        parts.append('%s[%s v%d pads%d]' % (bn, ' '.join('%s %.2f' % (l.replace('.Cu', ''), x) for l, x in sorted(ln.items())), v, len(b.pads_by_net.get(net, []))))
                rows.append((tot, nv, net, ' '.join(parts)))
            if not rows:
                print('--', title, ': none')
                continue
            rows.sort(reverse=True)
            tots = [r[0] for r in rows]
            print('-- %s: n=%d total length max %.2f mean %.2f min %.2f; vias max %d sum %d' % (title, len(rows), max(tots), sum(tots) / len(tots), min(tots), max(r[1] for r in rows), sum(r[1] for r in rows)))
            show = rows if '-v' in sys.argv else rows[:3]
            for tot, nv, net, parts in show:
                print('     %-28s %7.2f mm %2d vias  %s' % (net, tot, nv, parts))


if __name__ == '__main__':
    main()
