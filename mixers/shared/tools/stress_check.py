#!/usr/bin/env python3
"""Mixer stress diagnostics and comparison with A2.7. Run with Python 3 and ngspice. No project files are written.

Headroom and package heating are estimates. Only the peak detector uses SPICE.
See ../../docs/reviews/A2.7-REVIEW.md for the component data, assumptions and bench checks.
"""
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import values as v
from values import num

CHECKS = Path(__file__).resolve().parents[1] / "circuits" / "Checks"
RAIL = 12.0
AMBIENT = 40.0


def headroom():
    gain = num(v.R_IN) / (num(v.R_IN) + num(v.R_RF))
    print("Midband, aligned sources, dB per channel relative to full level")
    print("Vpk in   count   Vpk requested   cut to avoid clip   for 6 dB margin")
    for peak in (5, 10):
        for n in (1, 2, 3, 6, 12):
            requested = n * peak * gain
            db = 20 * math.log10(v.BUS_CLIP / requested)
            print(f"{peak:6} {n:7} {requested:15.2f} {min(0., db):19.2f} {min(0., db-6):17.2f}")
    print("0 dB means no cut needed. 12 sources assumes two equal rows, ignoring link loss.")
    print(f"10% duty +/-10 V at jack, AC settled, required output of inverting buffer "
          f"{20 * .9 * gain:.2f} V (magnitude, before input clipping)")
    for level in (.25, .35, .50, .75):
        track = num(v.POT_LEVEL)
        lower = 1 / (1 / (track * (1-level)) + 1 / num(v.R_TAPER))
        db = -v.VCC * lower / (lower + track * level) * (2/3) / v.VC_LAW
        out = 6 * gain * 10**(db/20)
        print(f"Nominal level {level:.0%} ({db:.2f} dB), 6 x 5 Vpk demand {out*5:.2f} Vpk, "
              f"6 x 10 Vpk demand {out*10:.2f} Vpk")
    for peak in (5, 10, 12):
        print(f"Row driven at {peak} V with receiver clamped at 0.5 V, "
              f"{1000 * (peak - .5) / (num(v.R_LINK) + num(v.R_ROW_IN)):.1f} mA requested before driver limiting")


def phone_load(bus, wave, load, scale=1, pad=v.R_PH):
    """Midband full-volume demand and stereo thermal estimate at 40 C ambient."""
    if wave not in ("square", "sine"):
        raise ValueError(wave)
    pot = num(v.POT_AUDIO) * scale
    shunt = 1 / (1 / pot + 1 / num(v.R_PHW))
    drive = bus * shunt / (num(pad) + shunt)
    total = load + num(v.R_PHO)
    mean_abs, mean_sq = (2/math.pi, .5) if wave == "sine" else (1., 1.)
    # Ideal push-pull stage plus idle power. Subtract power in both external resistors.
    chip = 4 * RAIL * v.PHONES_IQ + 2 * (RAIL * mean_abs * drive - mean_sq * drive**2) / total
    return drive / total, chip, AMBIENT + chip * v.PHONES_THETA


def phones():
    print(f"Phones at maximum, both channels driven, +/-{RAIL:g} V, ambient {AMBIENT:g} C")
    print("Vpk bus   shape    load   pot   pad   Ipk/ch    chip W    Tj estimate")
    for bus, wave, load, scale, pad in [
        (5, "square", 32, 1, v.R_PH),
        (9.9, "square", 32, 1, v.R_PH),
        (10, "square", 32, 1, v.R_PH),
        (v.BUS_CLIP, "sine", 32, 1, v.R_PH),
        (v.BUS_CLIP, "square", 32, 1, v.R_PH),
        (v.BUS_CLIP, "square", 32, 1.2, v.R_PH),
        (v.BUS_CLIP, "square", 250, 1, v.R_PH),
        (v.BUS_CLIP, "square", 32, 1, "20k"),
        (v.BUS_CLIP, "square", 32, 1.2, "20k"),
    ]:
        pot = num(v.POT_AUDIO) * scale
        current, chip, tj = phone_load(bus, wave, load, scale, pad)
        print(f"{bus:7.1f} {wave:>8} {load:6} {pot/1000:4.0f}k {pad:>5} "
              f"{1000*current:6.1f} mA {chip:8.3f} {tj:10.1f} C")
    print("20k is the A2.7 reference for R745/R748. Assumes linear drive. No thermal protection model.")


def detector_cases(isolation, cases, supply=v.VCC):
    circuit = (CHECKS / "peak.cir").read_text().split(".control")[0]
    circuit, count = re.subn(r"(?m)^Vs sig 0 .*", "Vs sig 0 STIMULUS", circuit)
    if count != 1:
        raise ValueError("Check peak.cir stimulus")
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "detector.cir"
        params, count = re.subn(r"(?m)^\.param r_mout=.*", f".param r_mout={num(isolation):g}", v.spice())
        if count != 1:
            raise ValueError("Check r_mout definition")
        params, count = re.subn(r"(?m)^\.param vcc=\S+", f".param vcc={supply:g}", params)
        if count != 1:
            raise ValueError("Check vcc definition")
        (path.parent / "values.inc").write_text(params)
        for label, src in cases:
            path.write_text(circuit.replace("STIMULUS", src) + """
.control
tran 1u 31m
let delta=v(sense)-v(ref)
meas tran margin max delta
meas tran minimum min v(hold)
quit
.endc
.end
""")
            run = subprocess.run(["ngspice", "-b", path.name], cwd=td, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
            values = dict(re.findall(r"(?m)^(margin|minimum)\s+=\s+([-+.\deE]+)", run.stdout))
            if len(values) != 2 or re.search(r"aborted|failed|fatal|error:", run.stdout, re.I):
                raise RuntimeError(run.stdout)
            yield label, float(values['margin']), float(values['minimum'])


def detector(isolation):
    print(f"Local detector, {isolation} isolation, nominal diode model, ideal comparator")
    print("Stimulus                         max sense - ref   min hold")
    cases = [("5 V, 4 ms pulse", "PULSE(0 5 1m 1u 1u 4m 100m)")]
    for peak in (10.5, v.BUS_CLIP):
        for width in (100, 500, 1000, 2000, 4000):
            cases.append((f"{peak:g} V, {width} us pulse", f"PULSE(0 {peak} 1m 1u 1u {width}u 100m)"))
    for peak in (10, 10.5, v.BUS_CLIP):
        cases.append((f"{peak:g} Vpk, 1 kHz sine, 30 ms", f"SIN(0 {peak} 1k 1m)"))
    for label, margin, minimum in detector_cases(isolation, cases):
        print(f"{label:31} {margin*1000:10.1f} mV {minimum:10.3f} V")
    print("A negative margin means no comparator trip. The Schmitt input is not modeled.")


if __name__ == "__main__":
    if (CHECKS / "values.inc").read_text() != v.spice():
        raise ValueError("values.inc is stale")
    print(v.REV, "diagnostics, no sign-off")
    headroom()
    phones()
    detector(v.R_MOUT)
    print("A2.7 reference detector")
    detector("4k7")
