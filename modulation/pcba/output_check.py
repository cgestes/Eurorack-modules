"""Compare the two U11 choices in the S7.5 output circuit using TI's local models."""

import argparse
import hashlib
import itertools
import subprocess
import tempfile
from pathlib import Path


# Do not redistribute TI's models. See production/sets/rastouille-with-j-set/README.md for the archives.
def measure(folder, amp, resistance, pf, rails):
    high, low = rails
    deck = f"""Rastouille S7.5, DAC1 to OUT1
.include {amp}.lib
V1 p 0 {high}
V2 n 0 {low}
Vin dac 0 dc 0 ac 1 pwl(0 0 5u 0 5.03u 10 2m 10 2.00003m 0 4m 0 4.00003m -5 6m -5 6.00003m 5 8m 5)
R44 dac inp 2210
C46 inp 0 10n
XDRV inp inv p n pre {amp}
R45 inv tip 4700
R46 pre tip 1000
C47 inv pre 180p
R72 inv fb 82k
C60 fb pre 2.2n
Rjack tip 0 {resistance}
Cjack tip 0 {pf}p
.control
set wr_singlescale
ac dec 100 1 50meg
wrdata gain.dat db(v(tip)) db(v(tip)/v(inp))
tran 0.5u 8m
wrdata step.dat v(tip)
quit
.endc
.end
"""
    (folder / "out.cir").write_text(deck)
    for name in ("gain.dat", "step.dat"):
        (folder / name).unlink(missing_ok=True)
    subprocess.run(
        ["ngspice", "-b", "out.cir"], cwd=folder, check=True, stdout=subprocess.DEVNULL
    )

    def read(name):
        return [
            tuple(map(float, s.split()))
            for s in (folder / name).read_text().splitlines()
        ]

    gain = read("gain.dat")
    step = read("step.dat")
    assert gain[-1][0] > 49e6 and step[-1][0] >= 0.007999
    peak = max(g for _, g, _ in gain)
    internal = max(g for _, _, g in gain)
    excursion = max(max(-v, v - 10, 0) for t, v in step if t < 0.004) * 1000

    def error(delay):
        return max(map(abs, errors_mv(step, delay)))

    return peak, internal, excursion, error(0.0009), error(0.0019)


def errors_mv(step, delay):
    return (
        1000 * (v - target)
        for t, v in step
        for start, end, target in [
            (0.000005, 0.002, 10),
            (0.002, 0.004, 0),
            (0.004, 0.006, -5),
            (0.006, 0.008, 5),
        ]
        if start + delay < t < end
    )


def meets_limits(peak, internal, excursion, settled):
    return peak < 0.1 and internal < 8 and excursion < 20 and settled < 0.25


def run(folder, amp, resistance, pf, rails):
    high, low = rails
    peak, internal, excursion, early, settled = measure(
        folder, amp, resistance, pf, rails
    )
    print(
        f"{amp} {high:4} {low:5} {resistance:4} {pf:5} {peak:7.3f} {internal:7.3f} {excursion:7.3f} {early:7.3f} {settled:7.3f}",
        flush=True,
    )
    # Retain the 0.9 ms target even for stress loads, and flag misses explicitly.
    if early >= 0.25:
        print(f"0.9 ms target missed for {amp}, {resistance}, {pf} pF at {rails}")
    assert meets_limits(peak, internal, excursion, settled)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("opa197", type=Path)
    p.add_argument("opa191", type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        (folder / ".spiceinit").write_text("set ngbehavior=ps\n")
        print("Model   V+    V-    ohm     pF   dB_DAC  dB_IN+  out_mV  0.9_mV  1.9_mV")
        for amp, path in [("OPAx197", args.opa197), ("OPAx191", args.opa191)]:
            data = path.read_bytes()
            print(amp, hashlib.sha256(data).hexdigest())
            assert (
                ".subckt " + amp + " IN+ IN- VCC VEE OUT"
            ).lower().encode() in data.lower()
            (folder / (amp + ".lib")).write_bytes(data)
            for r, c, rails in itertools.product(
                ("50k", "1G"), (100, 1000, 5000, 10000), ((15, -11.5), (14, -10.85))
            ):
                run(folder, amp, r, c, rails)


if __name__ == "__main__":
    main()
