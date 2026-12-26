"""Feasibility study for Rastouille. No KiCad or firmware changes."""

import math
from pathlib import Path
import subprocess
import tempfile


MODEL = """Rastouille alternative fixed bipolar driver, DC only
* Ideal reference and DAC. One unit of Vcode is one DAC count.
Vref ref 0 2.5
Vcode count 0 0
Bdac dac 0 v=v(ref)*v(count)/65536
Rtop ref bias 32.1k
Rbottom bias 0 22.1k
Rin dac sum 10k
Rfb jack sum 44.2k
* Finite open-loop gain, no dynamics, current limit or offset.
Eamp drive 0 bias sum 1e6
Rprotect drive jack 1k
Rload jack 0 {load}
.control
set wr_singlescale
set numdgt=12
dc Vcode 0 65535 1
wrdata sweep.dat v(jack) v(drive)
quit
.endc
.end
"""

LSB = 2.5 * 4.42 / 65536


def sweep(work, load):
    circuit = work / "driver.cir"
    circuit.write_text(MODEL.format(load=load))
    subprocess.run(["ngspice", "-b", circuit.name], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    previous = math.inf
    points = {}
    targets = {round(32768 - v / LSB): v for v in (-5, 0, 5)}
    with (work / "sweep.dat").open() as results:
        for index, row in enumerate(results):
            code, jack, drive = map(float, row.split())
            assert code == index and jack < previous
            assert abs(jack - (32768 - code) * LSB) < 35e-6
            assert abs(drive) < 6
            previous = jack
            if index in targets:
                target = targets[index]
                assert abs(jack - target) < LSB / 2 + 35e-6
                points[target] = jack
    assert index == 65535 and len(points) == 3
    print(f"{load:>5} load   " + "   ".join(
        f"code {k:5d}  {points[v]:+.6f} V" for k, v in targets.items()))
    return points


def check():
    print("Nominal steps referred to the jack, in microvolts")
    print(f"S5.1  IN {3 / 4096 / 0.27 * 1e6:.2f}  OUT {0.0005 * 6.04 * 1e6:.2f}")
    print(f"CV16  IN {10.24 / 65536 * 1e6:.2f}  OUT {10 / 65536 * 1e6:.2f}")
    for rate in (8000, 32000):
        frame_us = 1e6 / rate
        out_us = 5 * 24 / 12.5
        # One conversion per output frame at 32 kHz. Scan each CV at 8 kHz.
        n = 4 * 8000 // rate
        wire_us = out_us + n * 32 / 12.5
        print(f"SPI clocks only   {wire_us:.2f} us / {frame_us:.2f} us frame")
        assert wire_us < frame_us and n * rate == 32000 < 500000
    # Planning lower bound, no sense current, rail ripple or isolation network.
    # Table 7.5 of the DAC81404 data sheet, up to 10 mA load.
    for load in (1e5, 5e4):
        current = 10 / load
        min_rail = 10 + current * 1000 + 1.25
        assert current < .01
        print(f"+10 V with 1k series and {load/1e3:g}k load needs >= {min_rail:.2f} V at AVDD")
    print(f"Fixed bipolar alternative only, DAC80504   OUT {LSB * 1e6:.2f} uV")
    with tempfile.TemporaryDirectory() as work:
        unloaded, one, two = [sweep(Path(work), r) for r in ("1T", "100k", "50k")]
    for v in unloaded:
        assert max(abs(unloaded[v] - p[v]) for p in (one, two)) < 1e-6
    print("3 x 65,536 DC points passed. No noise, stability or real-time measurements.")


if __name__ == "__main__":
    check()
