"""Turn the field-solver capacitances into crosstalk figures.

For a current-summing node with feedback or source resistance R, an aggressor voltage V couples V * w * Cm * R into
the audio path. The figure is 20 log10(2 pi f Cm R) at f = 20 kHz (it falls 6 dB per octave below)."""
import glob
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'out')
F = 20e3


def db(cm_pf, r):
    x = 2 * math.pi * F * cm_pf * 1e-12 * r
    return 20 * math.log10(x) if x > 0 else -999


def netinfo():
    root = ET.parse(os.path.join(OUT, 'net', 'cl.xml')).getroot()        # A2.10 netlist of 7f187df; P5 names are mapped to it
    info = {}
    for n in root.find('nets'):
        name = n.get('name')
        refs = [x.get('ref') for x in n.findall('node')]
        pins = [(x.get('ref'), x.get('pin')) for x in n.findall('node')]
        ch = {int(r[len(re.match(r'[A-Z]+', r).group())]) for r in refs if re.match(r'[A-Z]+[1-6]\d\d$', r)}
        info[name] = {'refs': refs, 'pins': pins, 'ch': ch}
    return info


INFO = netinfo()
LSET = {'R': {1, 2, 3, 4, 5, 6, 13}, 'C': {1, 2, 3, 4, 5}, 'J': {1}}
RSET = {'R': {7, 8, 9, 10, 11, 12, 14}, 'C': {6, 7, 8, 9, 10}, 'J': {2}}
VCA = {('U701', 'A'): (1, 'L'), ('U701', 'B'): (1, 'R'), ('U701', 'C'): (2, 'L'), ('U701', 'D'): (2, 'R'),
       ('U704', 'A'): (3, 'L'), ('U704', 'B'): (3, 'R'), ('U704', 'C'): (4, 'L'), ('U704', 'D'): (4, 'R'),
       ('U706', 'A'): (5, 'L'), ('U706', 'B'): (5, 'R'), ('U706', 'C'): (6, 'L'), ('U706', 'D'): (6, 'R')}


def classify(net):
    """(kind, channel, side). kind: audio_pre, audio_post, bus, phones, rect, env, switch, ctl, supply, vg, other"""
    m = re.match(r'^Net-\((U70[146])([A-D])-IN\)$', net)
    if m:
        c, s = VCA[(m.group(1), m.group(2))]
        return 'vg', c, s
    m = re.match(r'^Net-\(U([1-6])01([A-D])-−\)$', net)
    if m:
        return 'vg', int(m.group(1)), 'L' if m.group(2) in 'AB' else 'R'
    m = re.match(r'^Net-\(U([1-6])02([A-D])-[−+]\)$', net)
    if m:
        return 'ctl', int(m.group(1)), 'L' if m.group(2) == 'C' else 'R' if m.group(2) == 'D' else ''
    if re.match(r'^Net-\(U708[A-D]-[−+]\)$', net):
        return 'vg', 7, 'L' if net[9] in 'AB' else 'R'
    m = re.match(r'^/Channel_(\d)/(.*)$', net)
    if m:
        c, n = int(m.group(1)), m.group(2)
        if n == 'MONO':
            return 'audio_pre', c, 'L'
        if n in ('N_L', 'N_R'):
            return 'audio_pre', c, n[-1]
        if n == 'LIVE':
            return 'switch', c, ''
        return 'ctl', c, n[-1] if n[-2:] in ('_L', '_R') else ''
    m = re.match(r'^RF(\d)([LR])$', net)
    if m:
        return 'audio_pre', int(m.group(1)), m.group(2)
    m = re.match(r'^(POST|THRU)(\d)([LR])$', net)
    if m:
        return 'audio_post', int(m.group(2)), m.group(3)
    m = re.match(r'^(CV|VC)(\d)([LR])$', net)
    if m:
        return 'ctl', int(m.group(2)), m.group(3)
    m = re.match(r'^(KNOB|PEAK|MUTE)(\d)$', net)
    if m:
        return {'KNOB': 'ctl', 'PEAK': 'env', 'MUTE': 'switch'}[m.group(1)], int(m.group(2)), ''
    if net in ('BUS_L', 'BUS_R', 'OUT_L', 'OUT_R', 'DNML', 'DNMR', 'UPML', 'UPMR', '/Main_sum/NEG_L', '/Main_sum/NEG_R'):
        return 'bus', 7, 'L' if net.rstrip('_')[-1] == 'L' else 'R'
    if net in ('HPT_L', 'HPT_R', 'PH_L', 'PH_R', '/Headphones/PH_L', '/Headphones/PH_R') or re.match(r'^Net-\((C70[78]-Pad2|RV701[AB]-W|U709[AB]-−)\)$', net):
        side = 'L' if re.search(r'(_L$|C707|RV701A|U709A)', net) else 'R'
        return 'phones', 7, side
    if net in ('PK_L', 'PK_R') or re.match(r'^Net-\(D70[13]-Pad[12]\)$', net):
        return 'rect', 7, ''
    if re.match(r'^Net-\(C70[56]-Pad1\)$', net):
        return 'env', 7, ''
    if net in ('OK_L', 'OK_R') or re.match(r'^Net-\((D70[56]-A|U710[AB]-OC|R757-Pad1|R762-Pad1|C71[01]-Pad1)\)$', net):
        return 'switch', 7, ''
    if net in ('+12A', '-12A', '+5C', 'GND', 'RAW_P', 'RAW_N', '/Supply/RAW_P', '/Supply/RAW_N', 'Net-(Q703-S)', 'Net-(Q704-S)'):
        return 'supply', 0, ''
    if net in ('UP_REF', '/Overload/TRIP', '/Main_sum/LVL_L', '/Main_sum/LVL_R'):
        return 'ctl', 7, ''
    inf = INFO.get(net)
    if inf:
        ch = next(iter(inf['ch'])) if len(inf['ch']) == 1 else 7
        side = ''
        kinds = set()
        for r in inf['refs']:
            mm = re.match(r'([A-Z]+)(\d)(\d\d)$', r)
            if not mm:
                continue
            k, c, nn = mm.group(1), int(mm.group(2)), int(mm.group(3))
            if c <= 6:
                if nn in LSET.get(k, ()):
                    side = 'L'
                if nn in RSET.get(k, ()):
                    side = 'R'
        m = re.match(r'^Net-\(([A-Z]+)(\d)(\d\d)', net)
        if m:
            k, nn = m.group(1), int(m.group(3))
            if k == 'C' and nn in (2, 7) and int(m.group(2)) <= 6:
                return 'audio_pre', ch, side
            if k == 'J' and int(m.group(2)) <= 6:
                return 'audio_pre', ch, 'R'
            if k == 'D' and nn == 1 and int(m.group(2)) <= 6:
                return 'rect', ch, 'L' if net.endswith('Pad1)') else 'R'
            if k == 'C' and nn in (4, 9) and int(m.group(2)) <= 6:
                return 'vg', ch, side
            if (k == 'C' and nn == 12) or k == 'SW' or (k == 'D' and nn == 4):
                return 'switch', ch, ''
            if k in ('Q', 'D', 'R') and int(m.group(2)) <= 6:
                return 'led', ch, ''
        return 'other', ch, side
    return 'other', 0, ''


VICT = [
    ('VCA input', r'^Net-\(U70[146][A-D]-IN\)$', 20e3),
    ('I-V node (VCA output)', r'^Net-\(U[1-6]01[BD]-−\)$', 20e3),
    ('Input stage summing node', r'^Net-\(U[1-6]01[AC]-−\)$', 68e3),
    ('Main bus summing nodes', r'^Net-\(U708[A-D]-−\)$', 10e3),
    ('Main bus + inputs', r'^Net-\(U708[BD]-\+\)$', 20e3),
]


def load(board_keys):
    res = {}
    for f in glob.glob(os.path.join(OUT, 'field', '*.json')):
        o = json.load(open(f))
        if o['board'] in board_keys:
            res.setdefault(o['victim'], {})
            for k, v in o['mutual_pF'].items():
                res[o['victim']][k] = res[o['victim']].get(k, 0) + v
            res[o['victim']]['__self'] = res[o['victim']].get('__self', 0) + o['self_pF']
    return res


def main():
    out = {}
    for lay, keys in (('P4', ('p4-face', 'p4-engine')), ('CL', ('cl-control', 'cl-main'))):
        res = load(keys)
        print('=' * 20, lay, '(%d victims solved)' % len(res))
        for title, pat, R in VICT:
            vs = sorted(v for v in res if re.match(pat, v))
            if not vs:
                continue
            cats = defaultdict(list)
            for v in vs:
                _, vc, vside = classify(v)
                for a, cm in res[v].items():
                    if a.startswith('__') or a.startswith('nc-') or a.startswith('unconnected'):
                        continue
                    kind, ac, aside = classify(a)
                    if kind in ('vg',):
                        continue
                    if kind == 'supply':
                        if a != 'GND':
                            cats['supply rail ' + a].append((cm, v, a))
                        continue
                    if kind in ('audio_pre', 'audio_post', 'bus', 'phones', 'rect'):
                        if vc == 7:
                            # bus nodes: any pre-fader audio is mute leakage; other side of the bus is L/R
                            if kind == 'audio_pre' or (kind == 'rect' and ac != 7):
                                cats['pre-fader audio into the bus (mute leakage)'].append((cm, v, a))
                            elif kind == 'audio_post':
                                if aside and vside and aside != vside:
                                    cats['left/right (other side, post-fader)'].append((cm, v, a))
                            elif kind in ('bus', 'phones'):
                                if aside and vside and aside != vside:
                                    cats['left/right (bus and phones nets)'].append((cm, v, a))
                            elif kind == 'rect':
                                cats['rectified meter nets'].append((cm, v, a))
                        elif ac != vc:
                            if kind == 'rect':
                                cats['rectified meter nets'].append((cm, v, a))
                            else:
                                cats['another channel or the bus'].append((cm, v, a))
                        else:
                            if kind == 'rect':
                                if aside != vside:
                                    cats['left/right of the same channel'].append((cm, v, a))
                                elif 'I-V' in title:
                                    cats['past a closed mute (own pre-VCA audio)'].append((cm, v, a))
                            elif aside != vside:
                                cats['left/right of the same channel'].append((cm, v, a))
                            elif kind == 'audio_pre' and 'I-V' in title:
                                cats['past a closed mute (own pre-VCA audio)'].append((cm, v, a))
                    elif kind in ('switch',):
                        cats['switching lines (mute, LED logic, comparator)'].append((cm, v, a))
                    elif kind in ('env', 'led'):
                        cats['meter envelope and LED nets'].append((cm, v, a))
            self_c = [res[v]['__self'] for v in vs]
            print('-- %s (R = %.0f k, %d nets). Total stray capacitance of the node: max %.2f pF, mean %.2f pF' % (title, R / 1e3, len(vs), max(self_c), sum(self_c) / len(self_c)))
            for cat in sorted(cats):
                rows = sorted(cats[cat], reverse=True)
                cm, v, a = rows[0]
                med = rows[len(rows) // 2][0]
                # worst per victim, then median over victims
                per = {}
                for c_, v_, a_ in rows:
                    per[v_] = max(per.get(v_, 0), c_)
                pv = sorted(per.values())
                print('     %-50s worst %.4f pF = %6.1f dB  (%s <- %s); median of the per-net worst %6.1f dB' % (cat, cm, db(cm, R), v, a, db(pv[len(pv) // 2], R)))
                out.setdefault(lay, {})[title + ' | ' + cat] = {'cm_pF': cm, 'dB_20k': db(cm, R), 'victim': v, 'aggressor': a, 'median_dB': db(pv[len(pv) // 2], R), 'second': [(round(c_, 4), v_, a_) for c_, v_, a_ in rows[1:4]]}
    json.dump(out, open(os.path.join(OUT, 'xtalk.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
