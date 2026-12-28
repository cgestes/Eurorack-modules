"""Model S7.8 alternatives for a two-set order. Do not write factory files."""

import csv
import itertools
import math
from collections import Counter
from pathlib import Path

from rail_trial import RF, RG, SPAN

HERE = Path(__file__).resolve().parent
JOB = HERE.parents[3] / "production/sets/rastouille-with-j-set/eco"
EUR = 246.06 / 263.6242
FEE = 123.52 / 45
TRACO = 10.42  # single-unit ex-VAT proxy. Hand fitted, outside the PCBA price.


def read(path):
    with path.open(newline="") as f:
        return list(csv.reader(f))[1:]


PARTS = {
    c: (mpn, tier, int(n), int(m), int(loss), levels.split())
    for c, mpn, tier, n, m, loss, levels in read(HERE / "options-prices.csv")
}


def cost(c, n):
    if not n:
        return 0
    _, _, _, minimum, loss, prices = PARTS[c]
    qty = max(minimum, n + loss)
    return (
        qty
        * EUR
        * next(
            float(p)
            for x, p in (s.split("=") for s in reversed(prices))
            if qty >= int(x)
        )
    )


def compare():
    for original, alternative in [
        ("C2862796", "C2651684"),
        ("C2862796", "C2680185"),
        ("C2862796", "C2859652"),
        ("C527390", "C2670532"),
    ]:
        print(
            PARTS[alternative][0],
            "stock",
            PARTS[alternative][2],
            "EUR saved each",
            f"{(cost(original, 2) - cost(alternative, 2)) / 2:.2f}",
        )

    for folder, base, fees in [(JOB, 299.42, 32), (JOB / "low-fee", 261.47, 20)]:
        profile(folder, base, fees)


def profile(folder, base, fees):
    print(
        folder.name,
        "options: placements / paid / parts saving EUR / fee saving / estimated pair / extra hand-parts saving / total saved",
    )
    original = {
        ref: code
        for _, refs, _, code in read(folder / "BOM.csv")
        for ref in refs.split(",")
    }
    assert original["U10"] == "C2862796"
    assert original["R344"] == "C122538"
    assert original["R333"] == original["R334"] == "C705758"
    assert original["R205"] == original["R206"] == "C22976"
    assert original["R170"] == original["R171"] == "C23163"
    for first, code in [(72, "C723585"), (340, "C723585"), (336, "C122538")]:
        assert all(original[f"R{i}"] == code for i in range(first, first + 4))
    new = original.copy()

    def replace(refs, before, after=None):
        for r in refs.split():
            old = new.pop(r)
            assert old == before
            if after:
                new[r] = after

    def show(name):
        a, b = Counter(original.values()), Counter(new.values())
        changed = {c for c in a.keys() | b.keys() if a[c] != b[c]}
        materials = sum(cost(c, 2 * a[c]) - cost(c, 2 * b[c]) for c in changed) + local
        saved = sum(
            (int(c in a) - int(c in b)) for c in changed if PARTS[c][1] == "Extended"
        )
        for c in changed:
            if b[c]:
                _, _, n, m, loss, _ = PARTS[c]
                assert max(m, 2 * b[c] + loss) <= n
        delta = materials + FEE * saved
        print(
            name,
            len(new),
            fees - saved,
            *(
                f"{v:.2f}"
                for v in (
                    materials,
                    saved * FEE,
                    base - delta,
                    hand,
                    delta + hand,
                )
            ),
        )

    assert {r for r, c in original.items() if c == "C2873620"} == {"U11", "U15", "U16"}
    assert {r for r, c in original.items() if c == "C3658293"} == {
        "U17",
        "U18",
        "U103",
        "U104",
        "U105",
    }
    local = hand = 0
    show("S7.8 shared, keep boost")
    replace("U11", "C2873620", "C5214822")
    replace("U15 U16", "C2873620", "C2862599")
    show("share only comparators, keep boost")
    replace("U103 U104 U105", "C3658293", "C3658291")
    for idx in [*range(154, 164), 172, 173]:
        assert f"R{idx}" not in original
        new[f"R{idx}"] = "C25803"
    show("separate ICs and pull-ups with S7.8 passives")
    new = original.copy()
    if "L1" in original:
        replace("L1", "C2042973")
    else:
        local = 2 * 0.3416 * EUR
    hand = 2 * TRACO
    show("shared, omit boost")
    new = original.copy()
    local = hand = 0
    replace("U14", "C201698")
    replace("C21 C59", "C14663")
    replace("R21 R22 R23 R24", "C23162")
    replace("R25 R26", "C22775")
    show("keep boost, common parts, omit buffered I2C")


def pitch():
    print(
        "ideal mapping: span V / bits / cents per step / 121 notes peak cents / distinct levels for 5 Hz ±5 cent vibrato and 0.1 Vpp tremolo"
    )
    notes = [n / 12 for n in range(-60, 61)]
    wave = [math.sin(2 * math.pi * i / 1600) for i in range(1600)]
    for span, bits in itertools.product((SPAN, 10), (16, 14)):
        step = span / (1 << bits)

        def word(v, step=step, bits=bits):
            return max(-(1 << (bits - 1)), min((1 << (bits - 1)) - 1, round(v / step)))

        peak = max(abs(word(v) * step - v) for v in notes) * 1200
        counts = [len({word(depth * x) for x in wave}) for depth in (5 / 1200, 0.05)]
        print(f"{span:.4f}", bits, f"{step * 1200:.4f}", f"{peak:.4f}", *counts)
    # Also check every envelope decivolt from zero through +10 V.
    # ±4 V calibration reads back the physical output at known DAC codes.
    # Fit volts per code directly. Do not clip the correction to the user range.
    for bits, lo, hi in [(16, 256, 65280), (14, 128, 16127)]:
        worst = 0
        codes = []
        for signs in itertools.product((-1, 1), repeat=5):
            rf, rg, ra, rb = [
                v * (1 + s * 0.001) for v, s in zip([RF, RG, RF, RG], signs)
            ]
            ref = 2.5 + 0.005 * signs[-1]
            slope = ref * (1 + rf / rg + rf / ra + rf / rb) / (1 << bits)
            intercept = -ref * (rf / ra + rf / rb)
            mid = 1 << (bits - 1)
            k = round(4 * (1 << bits) / SPAN)
            a, b = [n * slope + intercept for n in (mid - k, mid + k)]
            for v in notes + [x / 10 for x in range(101)]:
                code = round(mid - k + 2 * k * (v - a) / (b - a))
                codes.append(code)
                worst = max(worst, abs(slope * code + intercept - v) * 1200)
        assert lo <= min(codes) and max(codes) <= hi
        print(
            bits,
            "bit, 32 linear corners x (121 notes + 101 envelope levels), codes",
            min(codes),
            max(codes),
            "peak cents",
            f"{worst:.4f}",
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    compare()
    pitch()
