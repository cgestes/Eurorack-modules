"""CV pitch input checks for S7.2 vs S7.3. All results are modeled, not hardware readings."""

import csv
from itertools import product
from math import floor
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "review" / "simulation"
RADC = 1e6
BIAS = 2.25
R = 2210
TIP = 2.2e6
LSB = 20.48 / 65536


def corrected(adc_v, length):
    """16-bit ADC followed by nominal range-0 correction at full precision."""
    code = max(-32768, min(32767, floor(adc_v / LSB + 0.5)))
    return (code * LSB * (RADC + length) - BIAS * length) / RADC


def measure(v, source, buffered, rt=TIP, r1=R, r2=R, z=RADC, offset=0, ib=0):
    # Thevenin equivalent of the source and panel pull-down.
    tip = rt if buffered else 220e3
    g = tip / (tip + source)
    r = r1 + source * g
    x = v * g
    if buffered:
        x += offset - r * ib
        r = 0
    pin = (x * z + BIAS * (r + r2)) / (z + r + r2)
    return corrected(pin, R if buffered else 2 * R)


def chromatic(v):
    return floor(12 * v + 0.5)


def capture(source, scale, start, end, delay_us):
    # Explicit time integration, dt = 0.125 us. Example constrained follower
    # with 0.20 V/us slew and a 2 mA output current limit. These assumptions
    # are sensitivities, not a SPICE model or worst-case guarantees for U15.
    dt = 0.125
    c = 15e-3 * scale  # uF
    g = TIP / (TIP + source)
    a = drive = start * g
    b = (drive * RADC + BIAS * R) / (RADC + R)
    samples = []
    # The ADC data in hand at the requested time may be up to one scan old.
    for i in range(8 * delay_us + 1):
        if i >= 8 * delay_us - 1500 and i % 4 == 0:
            samples.append(corrected(b, R))
        target = end * g
        a += dt * (target - a) / ((R + source * g) * c)
        drive += min(0.20 * dt, max(-0.20 * dt, a - drive))
        current = min(0.002, max(-0.002, (drive - b) / R))
        b += dt * (current + (BIAS - b) / RADC) / c
    return sum(chromatic(v) == chromatic(end) for v in samples), len(samples)


def generate():
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / "pitch.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "revision",
                "source_ohm",
                "span_V",
                "notes_correct",
                "total",
                "error_5V_cents",
                "worst_abs_cents",
            ]
        )
        for buffered, source, bipolar in product([False, True], [0, 1000, 2000], [False, True]):
            steps = range(-60, 61) if bipolar else range(121)
            measured = [measure(n / 12, source, buffered) for n in steps]
            hits = sum(chromatic(v) == n for n, v in zip(steps, measured))
            error = max(abs(v - n / 12) * 1200 for n, v in zip(steps, measured))
            at5 = (measure(5, source, buffered) - 5) * 1200
            writer.writerow(
                [
                    "S7.3" if buffered else "S7.2",
                    source,
                    "±5" if bipolar else "0 to 10",
                    hits,
                    len(steps),
                    round(at5, 3),
                    round(error, 3),
                ]
            )
            if buffered:
                assert hits == 121 and error < 12
            if source == 1000 and not buffered and not bipolar:
                assert hits == 96
    # Input offset and bias ranges taken as assumptions from the ±15 V table.
    # No measured calibration. All tests are on exact note centers.
    worst = cases = 0
    for src, rt, r1, r2, z, os, ib in product(
        [0, 1000, 2000],
        [0.99, 1.01],
        [0.999, 1.001],
        [0.999, 1.001],
        [0.85, 1.15],
        [-0.0005, 0.0005],
        [-30e-9, 30e-9],
    ):
        for n in range(-60, 121):
            x = measure(n / 12, src, True, TIP * rt, R * r1, R * r2, RADC * z, os, ib)
            assert chromatic(x) == n
            worst = max(worst, 1200 * abs(x - n / 12))
            cases += 1
    print(f"{cases} exact note-center cases, worst modeled input error {worst:.2f} cents")
    with (OUT / "pitch-capture.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["source_ohm", "cap_factor", "from_V", "to_V", "wait_us", "correct", "phases"])
        for src, scale, edge, delay in product(
            [0, 1000, 2000],
            [0.95, 1, 1.05],
            [(0, 5), (5, 0), (-5, 5), (5, -5), (0, 10), (10, 0)],
            [250, 500, 1000],
        ):
            hits, total = capture(src, scale, *edge, delay)
            writer.writerow([src, scale, *edge, delay, hits, total])
            if delay == 1000:
                assert hits == total
    print("All 54 one-millisecond capture cases passed for 376 sample ages each.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    generate()
