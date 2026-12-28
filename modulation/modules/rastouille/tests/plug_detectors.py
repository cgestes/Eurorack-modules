"""Static margins for the four S7.7 TLV9034 detector networks.

Assume +/-100 nA total leakage at each sense node and another +/-30 nA
through each empty tip return. Allow 10 mV at TRIP for offset, hysteresis
and shared threshold error in addition to the divider tolerances. An open
normal contact is a plugged jack. No transient or power-up model here.
"""

from itertools import product
from math import inf


def margins(name, up, down, tip, series=0):
    for plugged in (False, True):
        worst = inf
        for a, b, c, d, e, f, g, h, i, j, k, l in product((-1, 1), repeat=12):
            supply = 3.3 + 0.15 * a
            top, bottom = 150e3 * (1 + 0.01 * b), 270e3 * (1 + 0.01 * c)
            trip = supply * bottom / (top + bottom) + 0.010 * d
            high, low = up * (1 + 0.01 * e), down * (1 + 0.01 * f)
            rt = tip * (1 + 0.01 * g)
            back = (
                inf
                if plugged
                else rt + 390e3 * (1 + 0.01 * h) + series * (1 + 0.001 * i)
            )
            bias = supply - (0.010 if series and j > 0 else 0)
            sense = (bias / high + 100e-9 * k + 30e-9 * l * rt / back) / (
                1 / high + 1 / low + 1 / back
            )
            # TRIP on + and sense on - makes a plugged input active low.
            worst = min(worst, sense - trip if plugged else trip - sense)
        print(
            name,
            "plugged" if plugged else "empty",
            "minimum margin",
            f"{worst * 1e3:.1f} mV",
        )
        assert worst > 0.100


if __name__ == "__main__":
    margins("CV1-4", 1.2e6, 3.3e6, 2.2e6)
    margins("CLK/RST", 390e3, 1e6, 220e3)
    # The series and base resistors form 200k to ground. NPN conduction
    # would only lower the empty-jack voltage.
    margins("TR1-4", 390e3, 1e6, 200e3)
    margins("J1 CV5-6", 1.2e6, 3.3e6, 2.2e6, 2210)
    # With no J harness there is no pull-up, only the 3M3 return.
    assert 100e-9 * 3.3e6 * 1.01 < 3.15 * 267.3 / (267.3 + 151.5) - 0.010
