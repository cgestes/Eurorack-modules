"""Static REF3 and control checks for a proposed passive J. No CAD changes."""
import csv
from itertools import product
from pathlib import Path

S75 = Path(__file__).resolve().parents[1] / "rastouille/hardware"


def host(folder=S75, eco=False):
    with (folder / "Harness.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    names = "REF3 MOD1 MOD2 MOD3 MOD4 GND XD5 BIAS_X XD6 GND CV5 GND CV6 GND"
    assert rows == [["J6", "J201", str(n), name] for n, name in enumerate(names.split(), 1)]
    with (folder / "Stack.csv").open() as f:
        assert [r[3] for r in csv.reader(f) if r[0] == "J5"] == (
            "MOD1 MOD2 MOD3 MOD4 GND GND XD5 XD6".split())
    with (folder / "BOM.csv").open() as f:
        parts = {(r[0], ref): r[3] for r in csv.reader(f) for ref in r[1].split()}
    assert parts["Core", "R1"] == ("68R" if eco else "330R")
    assert parts["Core", "U2"] == ("LM4040AIM3-3.0" if eco else "LM4040A30IDBZR")
    if eco:
        for i in range(2):
            assert parts["J", f"R{205+i}"] == "2M"
            assert parts["Panel", f"R{170+i}"] == "4M7"
        assert parts["Panel", "R164"] == "110k" and parts["Panel", "R165"] == "150k"
        assert parts["J", "R207"] == "22k" and parts["J", "R208"] == "47k"
        for ref in ("J204", "J205", "J206"):
            assert parts["J", ref].endswith("10k")
    for i in range(4):
        assert parts["Panel", f"R{166+i}"] == "4M7"
        assert parts["Panel", f"C{129+i}"] == "100n"
    print("S7.8" if eco else "S7.5", "reference, four control filters, J6 and J5 pin maps match")


def shunt(feed, accessory):
    # Monotone bounds. For the maximum load put every wiper at REF3
    # and short the optional FSR (equivalent to pressing the cap).
    # At minimum, omit wiper leakage, release the switch and open the FSR.
    currents = []
    for rail, ref, r1, pico, load, adc in product(
            (3.15, 3.45), (2.967, 3.033), (.99, 1.01),
            (.95, 1.05), (-1, 1), (150e-6, 250e-6)):
        source = (rail - ref) * (1/(feed*r1) + 1/(201*pico))
        pot = 100000 * (1 + .2*load)
        sink = 12*ref/pot + adc
        if accessory == 'X':
            sink += 4*ref/pot
        if accessory == 'J':
            # 10k ±10% plus ~3% allowance for temperature drift.
            sink += 3*ref/(10000*(1+.13*load))
            if load < 0:
                sink += ref/(.99*(22000 + 47000))
        if accessory != 'none' and load < 0:
            # Conservative extra bound for all four Panel returns.
            sink += 4*ref/(4.7e6*.99)
        currents.append((source-sink)*1e3)
    print(f"R1 {feed:3} ohm / {accessory:4}   shunt budget {min(currents):+.3f} .. {max(currents):+.3f} mA")
    return min(currents), max(currents)


def fourth():
    # Normalised MOD4 control voltage and RC with the existing Panel return.
    def node(upper, lower, ret):
        r = 1/(1/lower+1/ret)
        return r/(upper+r), 1/(1/upper+1/r), r
    v, charge, release = node(22000,47000,4.7e6)
    pressed = [node(22000*a,47000*b,4.7e6*c)[0]
               for a,b,c in product((.99,1.01),repeat=3)]
    assert min(pressed) > .6
    print(f"MOD4 closed {v:.3f} of REF3, {v*3:.3f} V, nominal RC press {charge*1e-4:.2f} ms / release {release*1e-4:.2f} ms")


if __name__ == '__main__':
    host()
    host(S75 / "review/eco", eco=True)
    # Negative budget means the reference cannot hold the target voltage.
    assert shunt(330, 'J')[0] < 0
    for accessory in ('J', 'X', 'none'):
        lo, hi = shunt(68, accessory)
        assert lo > .100 and hi < 15
    fourth()
