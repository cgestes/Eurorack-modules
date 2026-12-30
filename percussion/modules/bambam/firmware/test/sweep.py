"""Time factory patches or Stress 27 with active USB capture. Requires pyserial."""
import csv
import re
import sys
import time
from pathlib import Path

import serial

status = re.compile(r'p (\d+) (.+?) \| bpm (\d+) \| gap (\d+) \| width (\d+) \| fold (\d+) \| (loop|one-shot) (live|cache)(?: \| .*)?')


def send(port, commands):
    port.write(('\n'.join(commands) + '\n').encode())
    lines = [port.readline().decode().strip() for _ in commands]
    if not all(status.fullmatch(line) for line in lines):
        raise RuntimeError(lines)
    return lines[-1]


def measure(port, index, edits=False):
    initial = send(port, ['stress'] if index == 128 else [f'p {index}', 'loop', 'reset'])
    if edits:
        # Same ranges as the live benchmark. Keep the three attacks close together.
        deadline = time.monotonic() + 13
        count = 0
        while time.monotonic() < deadline:
            i, param = divmod(count, 4)
            command = (f'gap {i % 4}', f'fold {50 + i % 15}',
                       f'width {100 - i % 6}', f'bpm {195 + i % 12}')[param]
            initial = send(port, [command])
            count += 1
            time.sleep(.022)
        print('Control commands', count)
    else:
        bpm = int(status.fullmatch(initial).group(3))
        time.sleep(24 if index == 128 else 3 * 60 / bpm + 0.045)
    patch, name, bpm, *_ = status.fullmatch(initial).groups()
    current = send(port, ['stats'])
    stats = port.readline().decode().strip()
    if current != initial or int(patch) != index or status.fullmatch(current).groups()[-2:] != ('loop', 'live'):
        raise RuntimeError(f'Controls changed during measurement of {initial} to {current}')
    values = {k: float(v) if '.' in v else int(v) for k, v in re.findall(r'(\w+)=([\d.]+)', stats)}
    print(current, stats, flush=True)
    remaining = 100 - values['graph_peak']
    return dict(patch=index, name=name, bpm=int(bpm), **values, headroom_pct=round(remaining, 2),
                headroom_us=round(remaining * 1280000 / 44100, 1))


def run(port, mode):
    stress = mode != 'factory'
    report = Path(f'build/{mode}.csv')
    port.write(b'panel\n')
    print(port.readline().decode().strip(), flush=True)
    for _ in range(2):
        print(port.readline().decode().strip(), flush=True)
    old = status.fullmatch(port.readline().decode().strip())
    if not old:
        raise RuntimeError('Expected the BAMBAM panel firmware in idle mode')
    patch, name, bpm, gap, width, fold, play, cache = old.groups()
    restore = [f'p {patch}', f'bpm {bpm}', f'gap {gap}', f'width {width}', f'fold {fold}', cache,
               'loop' if play == 'loop' else 'stop']
    rows = []
    try:
        send(port, ['live'])
        for index in ([128] if stress else range(128)):
            rows.append(measure(port, index, edits=mode == 'edits'))
    finally:
        print('Restored', send(port, restore))
    with report.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print('Lowest headroom', min(rows, key=lambda a: a['headroom_pct']))
    minimum_hits = {'factory': 3, 'stress': 79, 'edits': 42}[mode]
    if any(row['late'] or row['usb_off'] or row['alloc_fail'] or row['limited']
           or row['hits'] < minimum_hits or row['cached'] or row['graph_peak'] >= 80
           for row in rows):
        raise SystemExit(f'Inspect the counters in {report}')


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--stress'], ['--edits']):
        raise SystemExit('Usage: python3 test/sweep.py PORT [--stress | --edits]')
    with serial.Serial(sys.argv[1], 115200, timeout=1) as device:
        run(device, sys.argv[2][2:] if len(sys.argv) == 3 else 'factory')
