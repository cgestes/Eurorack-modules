"""S7.8 + J1.2 detector margins and negative controls for mixed assemblies.

Allow 10 mV at TRIP beyond divider tolerances, 10 mV shared feed drop
on J and 30 nA at the tip of an empty jack. Sense leakage includes the
clamps and cable. These are assumptions to measure on the first article.
"""

from itertools import product
from math import inf


def margins(up, down, tip, series=0, *, divider=(110e3, 150e3), drift=0, leakage=100e-9):
    thick = 0.01 + 100e-6 * drift
    thin = 0.001 + 25e-6 * drift
    results = []
    for plugged in (False, True):
        worst = inf
        for a, b, c, d, e, f, g, h, i, j, k, l in product((-1, 1), repeat=12):
            supply = 3.3 + 0.15 * a
            top = divider[0] * (1 + thick * b)
            bottom = divider[1] * (1 + thick * c)
            trip = supply * bottom / (top + bottom) + 0.010 * d
            high, low = up * (1 + thick * e), down * (1 + thick * f)
            rt = tip * (1 + thick * g)
            back = (
                inf
                if plugged
                else rt + 390e3 * (1 + thick * h) + series * (1 + thin * i)
            )
            bias = supply - (0.010 if series and j > 0 else 0)
            sense = (bias / high + leakage * k + 30e-9 * l * rt / back) / (
                1 / high + 1 / low + 1 / back
            )
            # TRIP on + and sense on - makes a plugged input active low.
            worst = min(worst, sense - trip if plugged else trip - sense)
        results.append(worst)
    return results


def check():
    for drift, leakage in [(0, 100e-9), (60, 150e-9)]:
        print(f"Drift allowance {drift} °C, sense leakage ±{leakage*1e9:.0f} nA")
        # On TR, the series and base resistors form 200k to ground.
        # NPN conduction would only lower the empty-jack voltage.
        for name, args in [
            ("CV1-4", (2e6, 4.7e6, 2.2e6)),
            ("CLK/RST", (390e3, 1e6, 220e3)),
            ("TR1-4", (390e3, 1e6, 200e3)),
            ("J CV5-6", (2e6, 4.7e6, 2.2e6, 2210)),
        ]:
            empty, plugged = margins(*args, drift=drift, leakage=leakage)
            print(f"{name} min mV, empty {empty*1e3:.1f}, plugged {plugged*1e3:.1f}")
            assert min(empty, plugged) > 0.100
        # The pull-up is on J. With no cable only the 4M7 return remains.
        tol = 0.01 + 100e-6 * drift
        lower = 150e3 * (1 - tol)
        trip_min = 3.15 * lower / (lower + 110e3 * (1 + tol)) - 0.010
        absent = trip_min - leakage * 4.7e6 * (1 + tol)
        assert absent > 0.100
        print(f"J absent minimum margin {absent*1e3:.1f} mV")

    # A new accessory on old Controls can miss a patch. An old accessory
    # on new Controls can report a phantom patch. The cable fits both.
    old = margins(2e6, 3.3e6, 2.2e6, 2210, divider=(150e3, 270e3))
    new = margins(1.2e6, 4.7e6, 2.2e6, 2210)
    assert old[1] < 0 and new[0] < 0
    print(f"Mixed pairs fail as expected, {old[1]*1e3:.1f} and {new[0]*1e3:.1f} mV")


if __name__ == "__main__":
    check()
