"""Compare mixed CV and wide swings, or verify the S7.8 OPA4991 with --shared."""

import hashlib
import itertools
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import dac
import inputs
import recovery

RAILS = ((10.85, -10.85), (11.5, -11.5), (12.5, -12.5))
HASH = "6d3a35a37112e04b5ccbd67e70a3c04fe3e859b97f9dcff1d0c6d34a95e507ea"
RF, RG = 100000, 30000
SPAN = 2 * dac.REF * (1 + RF / RG)


def check_inputs(pool, model, rails=RAILS, gate=inputs.S75):
    print(
        "Input model / rails / max trimmed mV over ±10 V / monotonicity errors / gate errors / 1 ms misses per 72 / longest passing us"
    )
    for corner, volts in enumerate(rails, -1):
        cases = list(itertools.product([model], inputs.PATHS, inputs.SOURCES, [corner]))
        plateaus = list(pool.map(lambda p: inputs.dc(*p, rails=rails, gate=gate), cases))
        pulses = list(pool.map(lambda p: recovery.run(*p, rails=rails, gate=gate), cases))
        extra, missed, settle = zip(*pulses)
        peak = max(p[2] for p in plateaus)
        reversals = sum(p[-1] for p in plateaus)
        print(
            model[0],
            *volts,
            f"{peak:.6f}",
            reversals,
            sum(extra),
            sum(missed),
            f"{max(settle):.2f}",
            flush=True,
        )
        if model[0] == "OPA2991":
            assert peak < 0.02 and not (reversals or sum(extra) or sum(missed))
    if model[0] != "OPA2991":
        return
    replay(pool, model, rails, gate)


def replay(pool, model, rails, gate):
    cases = itertools.product(
        [model], inputs.PATHS, inputs.SOURCES, (-1, 0, 1), inputs.SWINGS
    )
    rows = list(pool.map(lambda p: inputs.pulses(*p, rails=rails, gate=gate), cases))
    edges = "".join(" ".join(map(str, [mask, *ts])) + "\n" for mask, ts in rows)
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "phase"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O2",
                inputs.HW / "bench/phase.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        subprocess.run([exe], input=edges, text=True, check=True)


def measure(model, load, cap, supplies, codes):
    task = (model[1], load, cap, *supplies, False)
    assert min(codes) >= 256 and max(codes) <= 65280
    return dac.traces(task, codes, amp=model[0], rf=RF, rg=RG)


def trim(model, rails=RAILS[1]):
    # One nominal, high-impedance meter calibration. Freeze it across all loads and rails.
    mid = 32768
    k = round(4 * 65536 / SPAN)
    _, meter, _ = measure(model, "1G", 100, rails, [mid, mid - k, mid + k, mid, mid])

    def sample(end):
        return next(v for t, v, *_ in reversed(meter) if t < end)

    a, b = sample(0.00199), sample(0.00399)
    assert abs(a + 4) < 0.05 and abs(b - 4) < 0.05
    return (a + b) / 2, 2 * k / (b - a)


def drive(case):
    model, load, cap, supplies, (offset, codes_per_volt), targets = case
    codes = [round(32768 + (y - offset) * codes_per_volt) for y in targets]
    times, trace, ac = measure(model, load, cap, supplies, codes)
    err = 0
    peak = 0
    for start, end, prev, y in zip(times, times[1:] + [8e-3], targets, targets[1:]):
        values = [(t - start, v) for t, v, *_ in trace if start <= t < end]
        err = max(err, max(abs(v - y) for t, v in values if t >= 0.0009))
        peak = max(
            peak, max(max(v - max(y, prev), min(y, prev) - v) for t, v in values)
        )
    return (
        max(v for _, v in ac),
        max(abs(v) for _, _, v, _ in trace),
        max(abs(i) * 4000 for *_, i in trace),
        peak * 1e3,
        err * 1e3,
    )


def gate_extremes():
    # Worst independent resistor drift for a 60 °C excursion, including
    # purchase tolerance. The 1% pair is 100 ppm/°C and thin film 25 ppm/°C.
    tolerances = (0.016, 0.0025, 0.0025, 0.016, 0.0025, 0.0025, 0.0025)
    results = []
    for signs in itertools.product((-1, 1), repeat=7):
        values = tuple(
            r * (1 + t * sign)
            for r, t, sign in zip(inputs.S78, tolerances, signs, strict=True)
        )
        parallel = 1 / (1 / values[5] + 1 / values[6])
        for v, offset, low, drop in itertools.product(
            (3.15, 3.45), (-0.003, 0.003), (0, 0.1), (0, 0.1)
        ):
            up, down = inputs.test_capture.trip(
                v, offset, low, v - drop, *values[:5], parallel
            )
            assert 1.7 < up < 2.4 and 0.5 < down < 1.1
            results.append((up, down, values))
    rise, fall, _ = zip(*results)
    print(
        f"{len(results)} gate corners, rise {min(rise):.3f}..{max(rise):.3f} V, "
        f"release {min(fall):.3f}..{max(fall):.3f} V", flush=True
    )
    return max(results, key=lambda x: x[0])[2], min(results, key=lambda x: x[1])[2]


def shared(pool, model):
    # All three OPA4991 packages see filtered V15 and protected -12A.
    # TI supplies the OPA2991 single-channel macromodel for this family.
    check_inputs(pool, model, inputs.RAILS, inputs.S78)
    for label, gate in zip(("highest rise", "lowest release"), gate_extremes()):
        print(f"Replay with resistors at {label} threshold", flush=True)
        replay(pool, model, inputs.RAILS, gate)
    fixed = trim(model, inputs.RAILS[1])
    print("S7.8 DAC80504, 100k / 30k, OPA4991 with OPA2991 model")
    dac.corners()
    print("trim at +15/-11.5 V: offset V, codes/V", *fixed)
    print(
        "range / rails / load / cases / AC peak dB / drive V / 4x ref mA / excursion mV / worst error mV after 0.9 ms"
    )
    for mode, targets in [
        ("ENV10", [(0, 10, 0, -5, 5), (0, -5, 10, -5, 0)]),
        ("wide", [(0, -10, 10, -10, 0), (0, 10, -10, 10, 0)]),
    ]:
        for rails, load in itertools.product(
            inputs.RAILS, ["10k", "50k", "100k", "1G"]
        ):
            cases = itertools.product(
                [model], [load], [100, 1000, 5000, 10000], [rails], [fixed], targets
            )
            results = list(pool.map(drive, cases))
            ac, drive_v, ref, overshoot, error = [max(col) for col in zip(*results)]
            print(
                mode,
                *rails,
                load,
                len(results),
                *(f"{v:.5f}" for v in (ac, drive_v, ref, overshoot, error)),
                flush=True,
            )
            # Up to 4 * (2.5 V - V_inv) * (1/30k + 1/100k). At -10 V
            # this is 0.417 mA. Saturation breaks virtual ground. Bound
            # that stress separately, well below TI's 5 mA reference load.
            assert ac < 0.1 and drive_v < 13 and ref < 0.5
            if mode == "wide" and load == "10k" and rails[1] == -10.85:
                # The resistor alone drops 1 V at 1 mA, beyond the available swing.
                assert error > 150
            else:
                assert ref < (0.32 if mode == "ENV10" else 0.43)
                assert overshoot < 20 and error < 0.25, (
                    mode,
                    rails,
                    load,
                    overshoot,
                    error,
                )


def main(root):
    data = (root / "sbomb49/opa2991.lib").read_bytes()
    assert hashlib.sha256(data).hexdigest() == HASH
    rr = ("OPA2991", data)
    with ThreadPoolExecutor(5) as pool:
        if "--shared" in sys.argv:
            return shared(pool, rr)
        for model in [inputs.get_model(root, "TLV9302"), rr]:
            check_inputs(pool, model)
        print(
            "Driver / supply / load / cases / normalized AC peak dB / drive V / 4x reference mA / excursion mV / max mV after 0.9 ms with fixed ±4 V trim"
        )
        for model in [inputs.get_model(root, "OPAx191"), rr]:
            fixed = trim(model)
            for name, rails, loads in [
                ("rack", RAILS, ["50k", "1G"]),
                ("low rack", RAILS[:1], ["10k"]),
                ("low boost", [(14, -10.85)], ["10k", "50k", "1G"]),
            ]:
                cases = itertools.product(
                    [model],
                    loads,
                    [100, 1000, 5000, 10000],
                    rails,
                    [fixed],
                    [(0, 10, 0, -5, 5), (0, -5, 10, -5, 0)],
                )
                results = list(pool.map(drive, cases))
                peaks = [max(x) for x in zip(*results)]
                print(
                    model[0],
                    name,
                    "/".join(loads),
                    len(results),
                    *(f"{x:.5f}" for x in peaks),
                    flush=True,
                )
                if name == "low rack":
                    # With a 1k protection resistor, +10 V across 10k needs at least +11 V upstream.
                    assert peaks[4] > 100
                else:
                    assert (
                        peaks[0] < 0.1
                        and peaks[1] < 13
                        and peaks[2] < 0.32
                        and peaks[3] < 20
                        and peaks[4] < 0.25
                    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))
