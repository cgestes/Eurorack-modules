"""DAC80504 (gain 1, midscale reset) with ideal converter and 2.5 V reference.
Use --eco for the routed S7.6 network, or omit it for the original study.
"""

import itertools
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inputs import get_model

# S7.6 uses the same ratio with ten times the impedance to reduce channel coupling.
ECO = "--eco" in sys.argv
RF, RG = (100000, 30000) if ECO else (10000, 3000)
REF = 2.5
GAIN = 2 * (1 + RF / RG)
STEP = REF * GAIN / 65536
TARGETS = (0, 10, 0, -5, 5)


def code(v):
    return round(32768 + v / STEP)


def corners():
    minimum, maximum, missing, reset = 99, -99, 0, 0
    for signs in itertools.product((-1, 1), repeat=5):
        a, b, c, d, e = signs
        rf, rg, ra, rb = [
            r * (1 + s * 0.001) for r, s in zip([RF, RG, RF, RG], [a, b, c, d])
        ]
        ref = REF + e * 0.005
        gain = 1 + rf / rg + rf / ra + rf / rb
        offset = ref * (rf / ra + rf / rb)
        zero = gain * ref / 2 - offset
        reset = max(reset, abs(zero))
        minimum = min(minimum, gain * ref - offset)
        maximum = max(maximum, -offset)
        missing = max(missing, abs(10 - (gain * ref * code(10) / 65536 - offset)))
    print(
        f"Steps, nominal mV {1000 * STEP:.6f}, cents {1200 * STEP:.4f}, -5/0/+5/+10 codes",
        *[code(v) for v in [-5, 0, 5, 10]],
    )
    print(
        f"32 ratio and reference corners: common ideal span {maximum:.4f} to {minimum:.4f} V, worst midscale {reset * 1e3:.2f} mV, pretrim +10 V error {missing * 1e3:.2f} mV"
    )
    assert maximum < -10 and minimum > 10


def traces(task, codes, *, amp="OPAx191", rf=RF, rg=RG, feedback_pf=180):
    """Run the same load fixture at five explicit 16-bit code words."""
    data, r, c, high, low, branch = task
    compensation = "R72 inv fb 82k\nC60 fb pre 2.2n" if branch else "* omit R72 and C60"
    gain = 2 * (1 + rf / rg)
    assert len(codes) == 5 and min(codes) >= 0 and max(codes) < 65536
    steps = [REF * n / 65536 for n in codes]
    times = [5e-6, 2e-3, 4e-3, 6e-3]
    wave = f"0 {steps[0]} " + " ".join(
        f"{t} {x} {t + 30e-9} {y}" for t, x, y in zip(times, steps, steps[1:])
    )
    deck = f"""Rastouille proposed alternative, one {amp} channel
.include amp.lib
V1 pos 0 {high}
V2 neg 0 {low}
Vref ref 0 {REF}
Vdac dac 0 dc {steps[0]} ac 1 pwl({wave})
R44 dac inp 2210
C46 inp 0 10n
XDRV inp inv pos neg pre {amp}
Rf inv tip {rf}
Rg inv 0 {rg}
Ra inv ref {rf}
Rb inv ref {rg}
R46 pre tip 1000
C47 inv pre {feedback_pf}p
{compensation}
Rjack tip 0 {r}
Cjack tip 0 {c}p
.control
set wr_singlescale
ac dec 100 1 50meg
wrdata gain db(v(tip)/{gain})
tran 0.5u 8m
wrdata step v(tip) v(pre) i(Vref)
quit
.endc
.end
"""
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        (folder / ".spiceinit").write_text("set ngbehavior=ps\n")
        (folder / "amp.lib").write_bytes(data)
        (folder / "test.cir").write_text(deck)
        result = subprocess.run(
            ["ngspice", "-b", "test.cir"],
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
            timeout=40,
        )
        if result.returncode or "aborted" in result.stderr.lower():
            raise ValueError(result.stderr[-400:])

        def load(name):
            return [
                tuple(map(float, s.split()))
                for s in (folder / name).read_text().splitlines()
            ]

        trace = load("step")
        ac = load("gain")
    assert trace[-1][0] > 0.007999 and ac[-1][0] > 49e6

    return times, trace, ac


def channel(task):
    times, trace, ac = traces(task, [code(target) for target in TARGETS])

    def error(delay):
        return 1000 * max(
            abs(v - target)
            for t, v, _, _ in trace
            for start, end, target in zip(times, times[1:] + [8e-3], TARGETS[1:])
            if start + delay < t < end
        )

    return (
        max(x[1] for x in ac),
        max(x[2] for x in trace),
        max(abs(x[3]) * 4000 for x in trace),
        max(max(-v, v - 10, 0) for t, v, _, _ in trace if t < 0.004) * 1000,
        error(0.0009),
        error(0.0019),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data = get_model(Path(sys.argv[1]), "OPAx191")[1]
    if ECO:
        print("S7.6 100k / 30k network, 180 pF local feedback")
        delta = 3 * 15 / GAIN * (1 / RF + 1 / RG)
        print(
            f"Three -5 to +10 V transitions, reference delta {delta * 1000:.3f} mA, held +10 V sensitivity {10 / REF * delta * 0.1 * 1e6:.1f} uV at 0.1 ohm"
        )
    corners()
    print(
        "Load/pF/V+/V-/RC; normalized AC peak dB, drive max V, 4x ref mA, excursion mV, absolute mV after 0.9/1.9 ms"
    )
    tasks = list(
        itertools.product(
            [data],
            ["50k", "1G"],
            [100, 1000, 5000, 10000],
            [14, 15],
            [-10.85, -11.5],
            [False] if ECO else [True, False],
        )
    )
    with ThreadPoolExecutor(4) as pool:
        for task, result in zip(tasks, pool.map(channel, tasks)):
            assert (
                result[0] < 0.1
                and result[1] < 11.2
                and result[2] < 5
                and result[3] < 20
                and result[5] < 0.25
            )
            if ECO:
                assert result[2] < 0.32 and result[4] < 0.13
            assert (result[4] > 0.25) == task[-1]
            print(*task[1:], *(f"{v:.4f}" for v in result), flush=True)
