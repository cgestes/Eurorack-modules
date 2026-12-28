"""Bounds and small-lot price deltas. Only source hardware and procurement data are read."""

import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[3]
JOB = MOD / "production/sets/rastouille-with-j-set"
EUR = Decimal("246.06") / Decimal("263.6242")


def lines(path):
    with path.open(newline="") as src:
        return list(csv.DictReader(src))


def prices():
    parts = {r["Code"]: r for r in lines(HERE / "prices.csv")}

    def cost(code, n):
        if not n:
            return Decimal(0)
        row = parts[code]
        qty = max(int(row["Minimum"]), n + int(row["Extra"]))
        levels = [p.split("=") for p in row["USD steps"].split()]
        return qty * next(Decimal(p) for k, p in levels[::-1] if int(k) <= qty)

    baseline = {r["JLCPCB Part #"]: r for r in lines(JOB / "BOM-Full.csv")}
    for code in parts.keys() & baseline.keys():
        assert parts[code]["Part"] == baseline[code]["Comment"]
    assert baseline["C208539"]["Designator"] == "U15,U16"
    assert baseline["C5215493"]["Designator"] == "U10"
    assert baseline["C5214822"]["Designator"] == "U11"
    for size in (2, 5):
        print(
            f"{size} sets: candidate / parts saving per set in EUR / change in paid codes per order"
        )
        n = Counter(
            {c: size * len(r["Designator"].split(",")) for c, r in baseline.items()}
        )

        def scenario(label, changes, n=n, size=size):
            delta = Decimal(0)
            fees = 0
            for code, diff in changes.items():
                qty = n[code] + size * diff
                assert qty >= 0 and parts[code]["Tier"] == "Extended"
                fees += int(qty > 0) - int(n[code] > 0)
                delta += cost(code, n[code]) - cost(code, qty)
            print(f"{label:32} {delta * EUR / size:6.2f} {fees:+d}")

        for code in ["C96507", "C4370424", "C2862599", "C5214822", "C654042"]:
            scenario("U15/U16 " + parts[code]["Part"], {"C208539": -2, code: 2})
        for code in ["C2915305", "C3035991", "C2680186", "C2862796"]:
            scenario("U10 " + parts[code]["Part"], {"C5215493": -1, code: 1})
        # Gain network replaces the 4k7 feedback. Omit the former 82k / 2n2 branch.
        # Take credit for the deleted Extended code only. Ignore tiny Basic savings.
        assert baseline["C107043"]["Designator"] == "C60,C61,C62,C63"
        scenario(
            "DAC80504 incl. gain resistors",
            {"C5215493": -1, "C2862796": 1, "C95204": 8, "C136963": 8, "C107043": -4},
        )
        scenario("U11 TLV9304 only", {"C5214822": -1, "C2862599": 1})
        scenario("DNP U14 (J4 I2C lost)", {"C201698": -1})
        scenario("U106/U107 PWR (new layout)", {"C2864745": -2, "C2867845": 2})
        scenario("U103-105 TLV9034 (wrong pins)", {"C3658291": -3, "C3658293": 3})
        print("Hypothetical if unavailable. No stock reserved.")


def limits():
    for rail in (-10.85, -11.5, -12.5):
        print(
            f"V- {rail:g}: V- + 4 = {rail + 4:.2f} V, V- + 1.5 = {rail + 1.5:.2f} V, TLV930x V- - 0.1 = {rail - 0.1:.2f} V"
        )
    for v in [5, 10, 13.2]:
        # A rail held at zero, no source impedance, minimum series resistor.
        ma = 1000 * v / (2210 * 0.999)
        print(
            f"{v:g} V ideal clamp to 0 V: {ma:.3f} mA/pin, {4 * ma:.2f} mA/quad, {8 * ma:.2f} mA for eight"
        )
    # Removing a follower connects the ADC and the comparator divider to the first RC.
    # Solve DC with the gate already high or low. Voltage change at the jack input of
    # the ADC filter depends on which state the comparator retained within hysteresis.
    ref = 3.3 * 9760 / 19760
    g = 1 / 20e3 + 1 / 20e3 + 1 / 274e3
    rcmp = 100e3 + 1 / g
    for source in [0, 1000, 2000]:
        rs = 2210 + source * 2.2e6 / (source + 2.2e6)
        total = 1 / rs + 1 / rcmp + 1 / (1e6 + 2210)

        def seen(gate, source=source, rs=rs, total=total):
            th = (3.3 / 20e3 + gate / 274e3) / g
            node = (
                1.4 * 2.2e6 / (source + 2.2e6) / rs + th / rcmp + 2.25 / (1e6 + 2210)
            ) / total
            sense = (node / 100e3 + g * th) / (g + 1 / 100e3)
            assert (sense > ref) == bool(gate)
            return (node * 1e6 + 2210 * 2.25) / (1e6 + 2210)

        jump = abs(seen(3.3) - seen(0))
        print(
            f"No follower, 1.4 V CV, {source} ohm: same-source ADC difference {jump * 1e3:.3f} mV, {jump * 1200:.2f} cents"
        )
    for source in [1000, 2000]:
        vdrop = 5 * source / (2.2e6 + source)
        print(
            f"5 V, 2.2 Mohm jack, {source} ohm source: {vdrop * 1e3:.3f} mV, {vdrop * 1200:.2f} cents loading"
        )
    print("Analytical 30 C delta, drift only, typical:")
    for name, drift in [("legacy TL074", 18), ("TL074H", 2), ("TLV9304", 2)]:
        print(name, round(drift * 30 * 0.0012, 3), "cents")
    # U11 cannot be bridged on a local-sense DAC without paying for the 1k series resistor.
    print(
        "U11 bypass: ideal DAC at +10 V behind 1k into 50k drops %.2f mV" % (1e4 / 51)
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    limits()
    prices()
