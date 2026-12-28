"""S7.5 CV model screen. Run with ngspice 47 and the local TI downloads in README.md."""

import argparse
import hashlib
import itertools
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
HW = HERE.parents[1] / "hardware"
sys.path.insert(0, str(HW))
import test_capture

# Per-channel TI models. Do not copy model files into this repository.
MODELS = {
    "TL074": (
        "sloj068/TL074.301",
        "a5f384a32ed660490d7ad57b82ddad836dfcf3b462d9dd8987e8fd4de603b1f3",
    ),
    "TL07XH_TL08XH": (
        "slom513a/tl07xh_tl08xh.lib",
        "f214c2d611ab9d1364d5f1ed66d0376df6c703261f6214164788a2aada2a6824",
    ),
    "TLV9302": (
        "sbomax4c/tlv9302.lib",
        "49f34c63b6b70a0ea244f2c4af41d4930bedca6b799e2cdefc34840bcf01b492",
    ),
    "OPAx191": (
        "sboma30b/OPAx191.LIB",
        "508a1261afa967d4049542fa3422bf77160cc7622074c750529e8c7d2b5069af",
    ),
}
RAILS = [(14, -10.85), (15, -11.5), (15, -12.5)]
PATHS = {15: "CV1-4", 48: "CLK/RST", 192: "J CV5/6"}
SWINGS = [(0, 3.3), (0, 5), (0, 9), (0, 10), (-5, 5)]
SOURCES = [0, 1000, 2000]


# Buffer series, upper and lower bias, feedback, FAST_REF top and bottom,
# optional extra shunt R344. Use ohms, with the original S7.5 default.
S75 = (100000, 20000, 20000, 274000, 10000, 9760)
S78 = (150000, 30000, 30000, 390000, 2210, 2210, 100000)


def sim(model, mask, rs, corner, vin, analysis, *, rails=RAILS, gate=S75):
    series, upper, lower, feedback, top, bottom, *trim = gate
    shunt = f"R344 ref 0 {trim[0]}" if trim else ""
    amp, data = model
    up, down = rails[corner + 1]
    logic = 3.3 + 0.15 * corner
    first = 2.2 * (1 + 0.05 * abs(corner)) + 0.1
    # Ground return is before the first series resistance on Controls, after it on J.
    net = f"""Rastouille + J, one channel
.include amp.lib
.options reltol=1e-5 vntol=1e-7 itl1=400 itl2=300
.temp 25
Vpos pos 0 {up}
Vneg neg 0 {down}
Vsrc src 0 {vin}
Rsrc src tip {max(rs, 0.001)}
Rret {"cv" if mask == 192 else "tip"} 0 {"220k" if mask == 48 else "2.2Meg"}
Rin tip cv 2210
Cin cv 0 {first}n
Xbuf cv buf pos neg buf {amp}
Rfilter buf adc 2210
Cfilter adc 0 22n
Radc adc bias 1meg
Vbias bias 0 2.25
Vcc rail 0 {logic}
Rtop rail ref {top}
Rbottom ref 0 {bottom}
{shunt}
Cref ref 0 100n
Rseries buf cmp {series}
Rup rail cmp {upper}
Rdown cmp 0 {lower}
Rfb cmp gate {feedback}
Cpin cmp 0 15p
Bcomp out 0 V={logic / 2}*(1+tanh((v(cmp)-v(ref)-{0.003 * corner})*2000))
Rdelay out gate 100
Cdelay gate 0 1n
.control
set wr_singlescale
set numdgt=11
{analysis}
quit
.endc
.end
"""
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        (folder / ".spiceinit").write_text("set ngbehavior=ps\n")
        (folder / "amp.lib").write_bytes(data)
        (folder / "check.cir").write_text(net)
        result = subprocess.run(
            ["ngspice", "-b", "check.cir"],
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
            timeout=45,
        )
        if (
            result.returncode
            or "aborted" in result.stderr.lower()
            or not (folder / "out").exists()
        ):
            raise RuntimeError(
                (amp, mask, rs, corner, vin, result.stderr[-700:], result.stdout[-300:])
            )
        return [
            tuple(map(float, r.split()))
            for r in (folder / "out").read_text().splitlines()
        ]


def dc(model, mask, rs, corner, *, rails=RAILS, gate=S75):
    # Use settled plateaus. Some PSpice models produce invalid DC sweep
    # points under ngspice. Verify the ADC resistor balance independently.
    import bisect

    values = [n / 4 for n in range(-41, 42)]
    wave = "0 0 0.099m 0 " + " ".join(
        f"{i + 0.1:.4f}m {v} {i + 1.099:.4f}m {v}" for i, v in enumerate(values)
    )
    data = sim(
        model,
        mask,
        rs,
        corner,
        "pwl(" + wave + ")",
        "tran 5u 83.1m 0 5u\nwrdata out v(src) v(tip) v(buf) v(adc)",
        rails=rails,
        gate=gate,
    )
    time = [r[0] for r in data]
    points = []
    for i, expected in enumerate(values):
        idx = bisect.bisect_left(time, (i + 1.09) / 1000)
        t, x, tip, buf, adc = data[idx]
        assert abs(x - expected) < 1e-6 and t < (i + 1.1) / 1000
        residual = abs(adc - (buf * 1e6 + 2210 * 2.25) / 1002210)
        assert residual < 1e-6, (model[0], rs, mask, corner, x, residual)
        points.append((x, tip, buf, adc))
    # Calibrate against the connected jack voltage. Keep quantization separate.
    _, lo, _, a = points[values.index(-4)]
    _, hi, _, b = points[values.index(4)]
    assert b > a and abs(lo + 4) < 0.05 and abs(hi - 4) < 0.05
    errors = [
        (x, 1000 * (lo + (adc - a) * (hi - lo) / (b - a) - tip))
        for x, tip, buf, adc in points
    ]

    def worst(left, right):
        return max(abs(e) for x, e in errors if left <= x <= right)

    return (
        worst(-5, 5),
        worst(0, 10),
        worst(-10, 10),
        points[1][2],
        points[-2][2],
        sum(y[3] < x[3] - 1e-6 for x, y in itertools.pairwise(points[1:-1])),
    )


def pulses(model, mask, rs, corner, swing, *, rails=RAILS, gate=S75):
    lo, hi = swing
    rows = sim(
        model,
        mask,
        rs,
        corner,
        f"pulse({lo} {hi} 100u 10n 10n 99.99u 200u)",
        "tran 100n 699u\nwrdata out v(gate)",
        rails=rails,
        gate=gate,
    )
    assert rows[-1][0] > 0.000698
    edges = []
    for t, v in rows:
        if (v > 1.65 + 0.075 * corner) != bool(len(edges) % 2):
            edges.append(t * 1e6)
    assert len(edges) == 6, (model[0], mask, rs, corner, swing, edges)
    return mask, edges


def get_model(root, name):
    file, sha = MODELS[name]
    data = (root / file).read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha, file
    return name, data


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--dc-only", action="store_true")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(args.jobs) as pool:
        binary = Path(td) / "phase"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-O2",
                "-Wall",
                "-Wextra",
                "-std=c++17",
                str(HW / "bench/phase.cpp"),
                "-o",
                str(binary),
            ],
            check=True,
        )
        test_capture.corners()
        for name in MODELS:
            model = get_model(args.root, name)
            print(name, MODELS[name][1], flush=True)
            print(
                "V+, V- / max abs calibrated mV bipolar5, unipolar10, bipolar10 / BUF at -10,+10 V (CV1 low Z) / largest reversed step count"
            )
            for index, rails in enumerate(RAILS):
                cases = list(itertools.product(PATHS, SOURCES, [index - 1]))
                results = list(
                    pool.map(lambda case, model=model: dc(model, *case), cases)
                )
                peaks = [max(r[j] for r in results) for j in range(3)]
                assert (
                    peaks[0] < 0.02
                    and peaks[1] < 0.02
                    and not any(r[-1] for r in results)
                )
                if name in ("TLV9302", "OPAx191"):
                    assert peaks[2] < 0.02
                elif index == 0:
                    assert peaks[2] > 100  # reproduce negative-end clipping

                print(
                    *rails,
                    " ".join(f"{v:.4f}" for v in [*peaks, *results[0][3:5]]),
                    max(r[-1] for r in results),
                    flush=True,
                )
            if args.dc_only:
                continue
            cases = list(itertools.product(PATHS, SOURCES, (-1, 0, 1), SWINGS))
            rows = list(pool.map(lambda case, model=model: pulses(model, *case), cases))
            delays = [t - i * 100 for _, ts in rows for i, t in enumerate(ts, 1)]
            for label, group in [("rise", delays[::2]), ("release", delays[1::2])]:
                print(
                    f"{label} delay {min(group):.2f}..{max(group):.2f} us",
                    flush=True,
                )
            lines = [" ".join(map(str, [mask, *ts])) for mask, ts in rows]
            subprocess.run(
                [str(binary)], input="\n".join(lines) + "\n", text=True, check=True
            )


if __name__ == "__main__":
    main()
