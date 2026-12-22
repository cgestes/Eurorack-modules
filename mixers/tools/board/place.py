"""Place the parts of one board: python3 place.py GEOMETRY.json control|main OUTPUT.json [seconds] [seeds] [refs]

Write the seconds as +20 to improve the placement already in OUTPUT.json instead of starting afresh, or as +20:0.3
to change little of it, for example to fit in one more part. The number after the colon is the heat, 6 if left out.
With refs, such as TP1,TP2, only those parts and the small ones within 3 mm of them move."""
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import design as d

HERE = Path(__file__).resolve().parent
MARGIN = {'control': .10, 'main': .10}
KEEP = .30                                # room around through-hole pads


def weight(name, pins, value):
    kinds = {value[r] for r, _ in pins}
    if re.search(r'-−\)$', name) and {'OPA1679', 'SSI2164'} <= kinds:      # the VCA's output current, which picks up hum and crosstalk
        return 12
    if re.search(r'-[−+]\)$', name) and any(value[r] in ('OPA1679', 'SSI2164', 'TLV9064') for r, _ in pins):
        if name.endswith('-−)') and 'OPA1679' in kinds:
            return 5 if name in d.BUS_NODES else 9                              # 68k feedback: the most sensitive nodes on the board
        return 3
    if re.search(r'Net-\(U7\d\d[A-D]-IN\)', name):
        return 4
    if re.search(r'Net-\((RV701[AB]-W|U709[AB]-−)\)', name):              # headphones: the 10k wipers and the driven outputs
        return 8
    if name.startswith('PH_'):
        return 3
    if name in d.POWER_NETS:
        return 4
    return 1.6 if re.match(r'Net-|/|VC\d', name) else 1


def problem(data, board, start=None, only=None):
    parts = {r: v for r, v in data['parts'].items() if d.board_of(r) == board}
    fixed = {r: v for r, v in d.fixed().items() if r in parts}
    if only:
        fixed.update({r: tuple(v) for r, v in start.items() if r not in only})
    value = {r: v for r, (v, _) in parts.items()}
    net_of = {(r, n): name for name, pins in data['nets'].items() for r, n in pins if r in parts}
    refs = sorted(parts, key=lambda r: (r not in fixed, r))
    index = {r: i for i, r in enumerate(refs)}
    pads = {r: [q for q in data['geo'][parts[r][1]]['pads']] for r in refs}
    def pad(r, n):
        return next(i for i, q in enumerate(pads[r]) if q['n'] == n)
    cells, lines = {}, []
    for r in refs:
        box = data['geo'][parts[r][1]]['box']
        cell = cells.setdefault(r, len(cells)) if r not in fixed else 0
        if r in fixed:
            x, y, a, s = fixed[r]
            pos = (x, y, a // 90, int(s == 'B'), 0, 1, 0)
        else:
            x, y, a, s = (start or {}).get(r, (25, 60, 0, 'F' if r in d.TEST_PADS else 'B' if r in d.HAND_REAR else d.MACHINE[board]))
            pos = (x, y, a // 90, int(s == 'B'), cell, 0, 0)
        lines.append(' '.join(map(str, [r, *box, *pos, len(pads[r]), *[v for q in pads[r] for v in (q['x'], q['y'])]])))
    obstacles = []
    for r, (x, y, a, s) in fixed.items():
        flip = -1 if s == 'B' else 1
        def turn(u, v):
            u *= flip
            return {0: (u, v), 90: (v, -u), 180: (-u, -v), 270: (-v, u)}[a]
        b = data['geo'][parts[r][1]]['box']
        (u, v), (U, V) = turn(b[0], b[1]), turn(b[2], b[3])
        obstacles.append((x + min(u, U) - .1, y + min(v, V) - .1, x + max(u, U) + .1, y + max(v, V) + .1, 2 if s == 'B' else 1))
        for q in pads[r]:
            if q['th']:
                u, v = turn(q['x'], q['y'])
                w, h = (q['w'], q['h']) if a % 180 == 0 else (q['h'], q['w'])
                k = KEEP
                obstacles.append((x + u - w / 2 - k, y + v - h / 2 - k, x + u + w / 2 + k, y + v + h / 2 + k, 3))
    obstacles += [(*box, 2) for box in d.RESERVED[board]]
    k = d.SPACER_KEEP
    obstacles += [(x - k, y - k, x + k, y + k, 3) for x, y in d.SPACERS]
    nets, stripes = [], []
    for name, pins in data['nets'].items():
        pins = [(r, n) for r, n in pins if r in parts]
        if name == 'GND' or len(pins) < 2:
            continue
        if name in d.RAILS:
            if board == 'main':
                lo, hi = d.STRIPES[name]
                stripes += [(index[r], pad(r, n), lo + .8, hi - .8, 1.6) for r, n in pins if r not in fixed]
            continue
        nets.append((weight(name, pins, value), pins))
        if name in d.BUS_NODES:              # pull every resistor to the op-amp pin, not just the outermost two
            hub = next(q for q in pins if q[0][0] == 'U')
            nets += [(1.5, [hub, q]) for q in pins if q != hub]
    for cap, chip in d.BYPASS.items():
        if cap in parts:
            rail = net_of[cap, '1']
            nets.append((16, [(cap, '1'), (chip, d.SUPPLY[value[chip]][rail])]))
            if value[chip] in d.GROUND:
                nets.append((1, [(cap, '2'), (chip, d.GROUND[value[chip]])]))
    for r in d.TEST_PADS:
        if r in parts:
            net = data['nets'][value[r]]
            at = d.TEST_PAD_AT.get(r) or next((q, n) for q, n in net if q in parts and value[q] in ('OPA1679', 'TLV9064'))
            assert list(at) in [list(q) for q in net], (r, at)
            nets.append((2, [(r, '1'), tuple(at)]))
    mates = []                           # parts to keep on one side. The sides are fixed now
    nets += [(w, pins) for pins, w in d.CLOSE if all(r in parts for r, _ in pins)]
    if board == 'control':                # the headphone amplifier takes +12 and -12 V straight from the stack
        nets += [(1, [('J711', '29'), ('C734', '1')]), (1, [('J711', '30'), ('C735', '1')])]
    # Few tracks fit between the pins of a stack row, so crossing one costs extra.
    walls = [2, d.STACK_X['J710'], 3, d.STACK_X['J712'], 3] if board == 'main' else [0]
    inset = d.EDGE_SMD - d.COURTYARD
    edge = [v + (inset if i < 2 else -inset) for i, v in enumerate(d.OUTLINE)]
    out = [' '.join(map(str, [*edge, MARGIN[board], 0, 0, 0, len(refs), len(obstacles), len(nets), len(stripes), *walls]))]
    out += lines + [' '.join(map(str, o)) for o in obstacles]
    out += [' '.join(map(str, [w, len(pins), *[v for r, n in pins for v in (index[r], pad(r, n))]])) for w, pins in nets]
    out += [' '.join(map(str, s)) for s in stripes]
    out += [str(len(mates))] + [f'{index[a]} {index[b]} {v}' for a, b, v in mates]
    return '\n'.join(out) + '\n'


def read(text):
    place = {}
    for line in text.splitlines()[1:]:
        ref, x, y, a, s = line.split()
        place[ref] = [float(x), float(y), int(a), 'FB'[int(s)]]
    return place


def main(geometry, board, output, seconds='200', seeds='5', only=None):
    data = json.loads(Path(geometry).read_text())
    seconds, _, heat = seconds.partition(':')
    heat = heat or '6'
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / 'anneal'
        subprocess.run(['clang++', '-O3', '-march=native', '-ffast-math', '-std=c++17', '-o', exe, HERE / 'anneal.cpp'], check=True)
        old = Path(output)
        start = json.loads(old.read_text()) if seconds.startswith('+') else {}
        if only:
            pads = only.split(',')
            small = {r for r, (_, name) in data['parts'].items() if r in start and r[0] in 'RC' and '0402' in name}
            only = {*pads, *(r for r in small if any(math.dist(start[r][:2], start[q][:2]) < 3 for q in pads))}
        text = problem(data, board, start, only)
        def run(seed, text=text, *extra):
            r = subprocess.run([exe, str(seed), str(float(seconds) * (.35 if extra else .65)), *(extra or [heat] * seconds.startswith('+'))], input=text, text=True, capture_output=True, check=True)
            return float(r.stdout.split()[0]), r.stdout, r.stderr
        with ThreadPoolExecutor(int(seeds)) as pool:
            results = sorted(pool.map(run, range(1, int(seeds) + 1)))
            print(board, 'first pass', [round(r[0]) for r in results])
            warm = problem(data, board, {**start, **read(results[0][1])}, only)
            results = sorted([results[0], *pool.map(lambda s: run(s, warm, heat), range(1, int(seeds) + 1))])
    print(board, 'scores', [round(r[0]) for r in results])
    print(results[0][2])
    Path(output).write_text(json.dumps({**start, **read(results[0][1])}, indent=0, sort_keys=True) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
