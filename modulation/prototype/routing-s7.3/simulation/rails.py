"""Partial-power sensitivity test. Never substitutes for a PMEG3030EP IV curve or a scope."""

from pathlib import Path
import csv
import itertools
import math
import subprocess
import tempfile

DEST = Path(__file__).resolve().parents[1] / "review" / "simulation"


def deck(mode, current, knee):
    # The unpowered rail is floating for the entire 20 ms window. A current
    # source is deliberate here. The op amp model is invalid with a missing rail.
    # A pulse begins after DC initialisation. All capacitors at nominal value.
    if mode == "delayed_V15":
        drive = "Vgood n 0 -11.5"
    else:
        drive = "Vgood boost 0 15"
    clamps = (
        ""
        if knee is None
        else f"""
B12 0 p I=max(0, -v(p)-{knee})/1
B13 n 0 I=max(0, v(n)-{knee})/1"""
    )
    return f"""Rastouille S7.3 partial-power sensitivity. No vendor diode or converter model
{drive}
Iback p n pulse(0 {current}m 1u 0.1u 0.1u 30m 60m)
C10 boost 0 10u
L1 boost damp 22u
Rdcr damp p 0.2
C11 p 0 47u
C12 p 0 100n
C37 p 0 100n
C38 p 0 10u
C54 p 0 100n
C55 p 0 10u
C64 p 0 100n
C3 n 0 100n
C4 n 0 22u
C39 n 0 100n
C40 n 0 10u
C56 n 0 100n
C57 n 0 10u
C65 n 0 100n
Rleak1 p 0 1g
Rleak2 n 0 1g
{clamps}
.control
set wr_singlescale
tran 5u 20.001m
wrdata rails.dat v(p) v(n)
quit
.endc
.end
"""


def test(mode, current, knee):
    text = deck(mode, current, knee)
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        (d / "rails.cir").write_text(text)
        if current == 5 and knee == 0.25:
            (DEST / (mode + ".cir")).write_text(text)
        r = subprocess.run(
            ["ngspice", "-n", "-b", "rails.cir"],
            cwd=d,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=10,
        )
        values = [tuple(map(float, line.split())) for line in (d / "rails.dat").read_text().splitlines()]
        assert values[-1][0] >= 0.020001 - 1e-10 and all(
            len(row) == 3 and all(map(math.isfinite, row)) for row in values
        ), r.stdout[-300:]
    low = min(p for t, p, n in values)
    high = max(n for t, p, n in values)
    diff = min(p - n for t, p, n in values)
    margin = min(0.3 + low, 0.3 - high, 0.3 + diff)
    # Independent charge balance sanity check on both floating rails.
    if knee is None:
        cap = 77.4 if mode == "delayed_V15" else 42.4
        assert abs(max(-low, high) - current * 20 / cap) < 0.002
    else:
        assert max(-low, high) <= knee + 0.001 * current + 0.001
    return dict(
        case=mode,
        injected_mA=current,
        knee_V="open" if knee is None else knee,
        min_AVDD_V=round(low, 6),
        max_AVSS_V=round(high, 6),
        min_AVDD_minus_AVSS_V=round(diff, 6),
        min_reverse_margin_mV=round(1000 * margin, 2),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    DEST.mkdir(parents=True, exist_ok=True)
    rows = [
        test(*case)
        for case in itertools.product(
            ["delayed_V15", "absent_neg12"], [1, 5, 14], [None, 0.18, 0.25, 0.32]
        )
    ]
    for name in ["delayed_V15", "absent_neg12"]:
        subset = [r for r in rows if r["case"] == name and r["injected_mA"] == 5]
        assert [r["min_reverse_margin_mV"] > 0 for r in subset] == [False, True, True, False]
    with (DEST / "rails.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(
        len(rows),
        "rail sensitivity cases, illustrative 1 ohm linear clamps. Negative margin exceeds an absolute maximum.",
    )
