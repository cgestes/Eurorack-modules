"""Draws Schematic.svg, reads the connections back from the drawn lines and compares them with circuit.py. Also writes Wiring.md."""
from html import escape
W, H = 1460, 1130

class Sheet:
    def __init__(s): s.pins, s.wires, s.labels, s.svg, s.dots = {}, [], [], [], []
    def line(s, *p, w=1.6, c=''): s.svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in p)}" stroke-width="{w}" {c}/>')
    def text(s, x, y, t, a='start', k=''): s.svg.append(f'<text x="{x}" y="{y}" text-anchor="{a}" class="{k}">{escape(str(t))}</text>')
    def pin(s, ref, name, x, y): s.pins[ref, name] = (x, y)
    def wire(s, *p):
        assert all(a[0] == b[0] or a[1] == b[1] for a, b in zip(p, p[1:])), p
        s.wires += zip(p, p[1:]); s.line(*p)
    def name(s, x, y, net, side='up'):                 # supply flag or named end
        s.labels.append((x, y, net))
        if net == 'GND':
            s.line((x, y), (x, y+8)); [s.line((x-d, y+8+k*5), (x+d, y+8+k*5)) for k, d in enumerate((11, 7, 3))]
        elif side == 'up': s.line((x, y), (x, y-7)); s.line((x-9, y-7), (x+9, y-7)); s.text(x, y-12, net, 'middle', 'n')
        elif side == 'left': s.line((x, y), (x-6, y)); s.text(x-10, y+5, net, 'end', 'n')
        else: s.line((x, y), (x+6, y)); s.text(x+10, y+5, net, 'start', 'n')
    def two(s, ref, kind, val, x, y, d, p):            # two-pin part, 60 long, d = 'h' or 'v', p = names of first and second pin
        T = (lambda a, b: (x+a, y+b)) if d == 'h' else (lambda a, b: (x-b, y+a))
        s.pin(ref, p[0], *T(0, 0)); s.pin(ref, p[1], *T(60, 0))
        if kind == 'R': s.line(T(0, 0), T(12, 0)); s.line(T(48, 0), T(60, 0)); s.line(T(12, -7), T(48, -7), T(48, 7), T(12, 7), T(12, -7))
        elif kind == 'C':
            s.line(T(0, 0), T(27, 0)); s.line(T(33, 0), T(60, 0)); s.line(T(27, -12), T(27, 12), w=2.4); s.line(T(33, -12), T(33, 12), w=2.4)
            if p[0] == '+': s.text(x+8, y+20, '+', k='n')
        else:                                          # diode: first pin is the anode if p[0] == 'A'
            s.line(T(0, 0), T(60, 0)); a, k = (20, 40) if p[0] == 'A' else (40, 20)
            s.line(T(a, -9), T(a, 9), T(k, 0), T(a, -9), c='fill="#fff"'); s.line(T(k, -9), T(k, 9), w=2.4)
        if d == 'h': s.text(x+30, y-13, f'{ref}  {val}', 'middle')
        else: s.text(x+17, y+27, ref); s.text(x+17, y+42, val)
    def amp(s, ref, x, y, top, bottom, out, signs):    # inputs at (x, y) and (x, y+40), output at (x+120, y+20)
        s.pin(ref, top, x, y); s.pin(ref, bottom, x, y+40); s.pin(ref, out, x+120, y+20)
        s.line((x, y), (x+20, y)); s.line((x, y+40), (x+20, y+40)); s.line((x+100, y+20), (x+120, y+20))
        s.line((x+20, y-20), (x+20, y+60), (x+100, y+20), (x+20, y-20)); s.text(x+26, y+6, signs[0], k='s'); s.text(x+26, y+45, signs[1], k='s')
        s.text(x+50, y+25, ref, 'middle'); s.text(x+14, y-5, top, 'end', 'p'); s.text(x+14, y+35, bottom, 'end', 'p'); s.text(x+106, y+14, out, k='p')
    def supply(s, ref, x, y, h, up, dn):
        s.pin(ref, up, x, y); s.pin(ref, dn, x, y+h); s.line((x, y), (x, y+h/2-18)); s.line((x, y+h/2+18), (x, y+h))
        s.line((x-26, y+h/2-18), (x+26, y+h/2-18), (x+26, y+h/2+18), (x-26, y+h/2+18), (x-26, y+h/2-18)); s.text(x, y+h/2+5, ref, 'middle'); s.text(x+5, y+h/2-22, up, k='p'); s.text(x+5, y+h/2+30, dn, k='p')
    def jack(s, ref, val, x, y, right):                # plug side faces away from the wiring
        d = 1 if right else -1
        s.pin(ref, 'T', x, y); s.pin(ref, 'S', x, y+30); s.line((x, y), (x+d*14, y), (x+d*20, y+7), (x+d*26, y)); s.line((x, y+30), (x+d*40, y+30), (x+d*40, y-10)); s.line((x+d*34, y-10), (x+d*46, y-10), (x+d*46, y+14), (x+d*34, y+14), (x+d*34, y-10), c='fill="#fff"')
        s.text(x+d*12, y-20, f'{ref}  {val}', 'start' if right else 'end', 'b')
    def box(s, ref, val, x, y, w, h, pins, side):
        s.line((x, y), (x+w, y), (x+w, y+h), (x, y+h), (x, y)); s.text(x+w/2, y-10, val, 'middle', 'b')
        for name, py in pins.items():
            px = x+w if side == 'r' else x; s.pin(ref, name, px, py); s.text(px-7 if side == 'r' else px+7, py+5, name, 'end' if side == 'r' else 'start')
    def title(s, x, y, t, sub=''): s.text(x, y, t, k='t'); s.text(x, y+18, sub, k='n')

def on(p, a, b): return min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]) and (p[0]-a[0])*(b[1]-a[1]) == (p[1]-a[1])*(b[0]-a[0])

def connections(s):
    """Groups of pins joined by drawn lines. A line end or pin touching another line joins it; plain crossings do not."""
    items = [('w', a, b) for a, b in s.wires]+[('p', k, v) for k, v in s.pins.items()]+[('l', n, (x, y)) for x, y, n in s.labels]
    up = list(range(len(items)))
    def f(i):
        while up[i] != i: i = up[i]
        return i
    for i, p in enumerate(items):
        for j, q in enumerate(items[:i]):
            P = [p[1], p[2]] if p[0] == 'w' else [p[2]]; Q = [q[1], q[2]] if q[0] == 'w' else [q[2]]
            if any(on(a, *Q) if q[0] == 'w' else a in Q for a in P) or (p[0] == 'w' and any(on(b, *P) for b in Q)): up[f(i)] = f(j)
    named = {}
    for i, it in enumerate(items):
        if it[0] == 'l':
            if it[1] in named: up[f(i)] = f(named[it[1]])
            else: named[it[1]] = i
    g = {}
    for i, it in enumerate(items):
        e = g.setdefault(f(i), (set(), set()))
        if it[0] == 'p': e[0].add(it[1])
        if it[0] == 'l': e[1].add(it[1])
    return [e for e in g.values()]

def build():
    s = Sheet(); w, n = s.wire, s.name
    s.title(40, 40, 'Power', 'From the rack or a bench supply. D1 and D2 block a reversed plug.')
    s.box('J1', 'J1', 40, 90, 70, 160, {'+12': 110, 'GND': 170, '-12': 230}, 'r')
    s.two('D1', 'D', '1N5819', 140, 110, 'h', 'AK'); s.two('D2', 'D', '1N5819', 140, 230, 'h', 'KA')
    w((110, 110), (140, 110)); w((110, 230), (140, 230)); w((200, 110), (470, 110)); w((200, 230), (470, 230)); w((110, 170), (330, 170)); n(130, 170, 'GND')
    s.two('C1', 'C', '10 µF', 240, 110, 'v', '+-'); s.two('C2', 'C', '10 µF', 240, 170, 'v', '+-'); s.two('C3', 'C', '100 nF', 330, 110, 'v', '12'); s.two('C4', 'C', '100 nF', 330, 170, 'v', '12')
    s.supply('U1', 430, 110, 120, '8', '4'); n(470, 110, '+12V', 'right'); n(470, 230, '-12V', 'right')

    s.title(600, 40, 'Sender', '0 V low, 5 V clock high, 8 V where the data bit is 0.')
    s.box('A', 'Pico 2, sender', 600, 90, 130, 220, {'GP0 (1)': 110, 'GP2 (4)': 170, 'GP3 (5)': 250, 'GND (3)': 290}, 'r')
    w((730, 110), (780, 110)); w((730, 170), (780, 170)); s.two('R2', 'R', '56k', 780, 110, 'h', '12'); s.two('R1', 'R', '33k', 780, 170, 'h', '12')
    s.text(735, 103, 'DATA', k='n'); s.text(735, 163, 'CLK', k='n')
    w((840, 110), (880, 110), (880, 170)); w((840, 170), (960, 170)); s.amp('U1', 960, 170, '3', '2', '1', '+−')
    w((960, 210), (930, 210), (930, 260), (980, 260)); s.two('R3', 'R', '4.7k', 980, 260, 'h', '12'); w((1040, 260), (1100, 260), (1100, 190)); s.two('R4', 'R', '3.3k', 930, 260, 'v', '12'); n(930, 320, 'GND')
    w((1080, 190), (1140, 190)); s.two('R5', 'R', '1k', 1140, 190, 'h', '12'); w((1200, 190), (1260, 190)); s.jack('J2', 'LINK OUT', 1260, 190, True); n(1260, 220, 'GND')
    w((730, 250), (770, 250)); s.two('R21', 'R', '1k', 770, 250, 'h', '12'); n(830, 250, 'REF_RX', 'right'); w((730, 290), (750, 290)); n(750, 290, 'GND')

    s.title(40, 340, 'Buffered mult', 'Or put your own mult between J2 and J5.')
    s.jack('J3', 'MULT IN', 120, 440, False); n(120, 470, 'GND'); w((120, 440), (250, 440)); s.two('R6', 'R', '100k', 170, 440, 'v', '12'); n(170, 500, 'GND')
    s.amp('U1', 250, 440, '5', '6', '7', '+−'); w((250, 480), (232, 480), (232, 530), (385, 530), (385, 460)); w((370, 460), (400, 460)); s.two('R7', 'R', '1k', 400, 460, 'h', '12'); w((460, 460), (470, 460))
    s.jack('J4', 'MULT OUT', 470, 460, True); n(470, 490, 'GND')

    s.title(40, 620, 'Supply for U2', '5 V from the receiver\'s USB.')
    n(100, 690, 'VBUS'); w((100, 690), (220, 690)); s.two('C5', 'C', '100 nF', 100, 690, 'v', '12'); n(100, 750, 'GND'); s.supply('U2', 220, 690, 100, '8', '4'); n(220, 790, 'GND')

    s.title(40, 870, 'Notes')
    for k, t in enumerate(['U1 is a TL072, U2 an LM393. Small numbers are chip pins.', 'Numbers in brackets are Pico board pins.', 'Lines join only at a dot or a corner.', 'Straight test: cable from J2 to J5.', 'Mult test: J2 to J3, then J4 to J5.', 'REF_RX is a wire from R21 to the receiver. It is only', 'for measuring: a real module does not have it.']): s.text(40, 898+k*21, t)

    s.title(600, 370, 'Receiver', 'U2 detects the clock at 2.0 V and the data at 6.4 V.')
    s.jack('J5', 'LINK IN', 660, 440, False); n(660, 470, 'GND'); w((660, 440), (740, 440)); s.two('R8', 'R', '68k', 740, 440, 'h', '12'); w((800, 440), (980, 440)); s.two('R9', 'R', '33k', 815, 440, 'v', '12'); n(815, 500, 'GND')
    w((870, 440), (870, 680), (980, 680))
    for ref, y, neg, pos, out, a, b, h, p in (('A', 440, '2', '3', '1', ('R10', '27k'), ('R11', '5.6k'), 'R12', 'R13'), ('B', 680, '6', '5', '7', ('R14', '10k'), ('R15', '18k'), 'R16', 'R17')):
        s.amp('U2', 980, y, neg, pos, out, '−+'); w((980, y+40), (960, y+40), (960, y+120)); w((908, y+120), (1010, y+120))
        s.two(a[0], 'R', a[1], 908, y+60, 'v', '12'); n(908, y+60, '+3V3'); s.two(b[0], 'R', b[1], 908, y+120, 'v', '12'); n(908, y+180, 'GND')
        s.two(h, 'R', '120k', 1010, y+120, 'h', '12'); w((1070, y+120), (1140, y+120), (1140, y+20)); w((1100, y+20), (1280, y+20)); s.two(p, 'R', '2.2k', 1140, y-40, 'v', '12'); n(1140, y-40, '+3V3')
    s.text(1200, 453, 'CLK_N', k='n'); s.text(1200, 693, 'DATA_N', k='n')
    s.text(600, 965, 'Copy of a', k='n'); s.text(600, 981, 'Rastouille', k='n'); s.text(600, 997, 'TRIG input', k='n')
    w((700, 440), (700, 1000), (720, 1000)); s.two('R18', 'R', '100k', 720, 1000, 'h', '12'); w((780, 1000), (960, 1000)); s.two('R19', 'R', '100k', 800, 1000, 'v', '12'); n(800, 1060, 'GND')
    s.two('D3', 'D', '1N4148', 880, 1000, 'v', 'KA'); n(880, 1060, 'GND')
    s.pin('Q1', 'B', 960, 1000); s.pin('Q1', 'C', 1000, 960); s.pin('Q1', 'E', 1000, 1040); s.line((960, 1000), (980, 1000)); s.line((980, 980), (980, 1020), w=2.6); s.line((980, 992), (1000, 975), (1000, 960)); s.line((980, 1008), (1000, 1025), (1000, 1040)); s.line((990, 1022), (1000, 1025), (998, 1014)); s.text(1012, 1000, 'Q1'); s.text(1012, 1015, '2N3904'); n(1000, 1040, 'GND')
    w((1000, 960), (1000, 940), (1280, 940)); s.two('R20', 'R', '10k', 1090, 880, 'v', '12'); n(1090, 880, '+3V3'); s.text(1200, 933, 'TRIG_N', k='n')
    s.box('B', 'Pico 2, receiver', 1280, 420, 140, 660, {'GP6 (9)': 460, 'GP7 (10)': 560, 'GP1 (2)': 700, '3V3 (36)': 800, 'VBUS (40)': 850, 'GP8 (11)': 940, 'GP22 (29)': 1000, 'GND (28)': 1050}, 'l')
    for y, net in ((560, 'REF_RX'), (800, '+3V3'), (850, 'VBUS')): w((1260, y), (1280, y)); n(1260, y, net, 'left')
    w((1280, 1000), (1240, 1000), (1240, 1050), (1280, 1050)); n(1240, 1050, 'GND'); s.text(1232, 1030, 'makes it the receiver', 'end', 'n')
    return s

def main(parts, nets, here):
    s = build()
    want = {frozenset(v) for v in nets.values()}; found = connections(s); got = {frozenset(p) for p, _ in found if p}
    drawn, listed = set(s.pins), {(r, p) for r, (_, _, q) in parts.items() for p in q}
    assert drawn == listed, ('pins', drawn ^ listed); assert want == got, ('nets differ', [sorted(x) for x in want ^ got])
    for p, names in found:
        for k in names: assert set(nets[k]) == p, k
    values = ' '.join(s.svg)
    for r, (k, v, _) in parts.items():
        if k == 'R': assert f'>{r}  {v}<' in values or (f'>{r}<' in values and f'>{v}<' in values), r
    ends = [p for w in s.wires for p in w]+list(s.pins.values())+[(x, y) for x, y, _ in s.labels]
    for p in sorted(set(ends)):                          # a dot where three or more line ends meet, or an end meets a line
        legs = sum((a == p)+(b == p) or 2*on(p, a, b) for a, b in s.wires)+sum(v == p for v in s.pins.values())
        if legs > 2: s.svg.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="3.6" class="d"/>')
    css = 'polyline{fill:none;stroke:#1a1a1a;stroke-linejoin:round;stroke-linecap:round}polyline[fill]{fill:#fff}text{font:13px Helvetica,Arial,sans-serif;fill:#1a1a1a}.t{font-size:19px;font-weight:700}.b{font-weight:700}.n{fill:#4a5a70}.p{font-size:11px;fill:#4a5a70}.s{font-size:18px}.d{fill:#1a1a1a}'
    (here/'Schematic.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="LINK bench circuit"><style>{css}</style><rect width="{W}" height="{H}" fill="#fff"/>{"".join(s.svg)}</svg>\n')
    nice = lambda r, p: f'{r} {p}' if parts[r][0] not in ('R', 'C') else r
    order = lambda n: (n not in ('GND', '+12V', '-12V', '+3V3', 'VBUS'), n)
    kinds = {}
    for r, (k, v, _) in parts.items(): kinds.setdefault((k, v), []).append(r)
    bom = [(('Resistor ' if k == 'R' else 'Capacitor ' if k in ('C', 'elco') else '')+v.replace('10u', '10 µF electrolytic, 25 V').replace('100n', '100 nF ceramic'), rs) for (k, v), rs in kinds.items() if k not in ('jack', 'power', 'pico')]
    text = ['# Parts and wiring', '', 'Written by `circuit.py` from the parts list it simulates.', '', '## Parts', '', '| Part | Quantity | References |', '|---|---|---|', '| Raspberry Pi Pico 2 | 2 | A, B |', '| 3.5 mm mono jack | 4 | J2 to J5 |', '| ±12 V supply lead | 1 | J1 |',
            *[f'| {v} | {len(r)} | {", ".join(r)} |' for v, r in sorted(bom)], '', '5% resistors are fine.', '', '## Wiring', '', 'Everything on one line is joined. Tick each line with a meter before powering.', '', '| Net | Connect |', '|---|---|',
            *[f'| {n} | {", ".join(nice(*x) for x in nets[n])} |' for n in sorted(nets, key=order)], '']
    (here/'Wiring.md').write_text('\n'.join(text)); print(f'drawing matches the parts list: {len(parts)} parts, {len(listed)} pins, {len(nets)} nets')
