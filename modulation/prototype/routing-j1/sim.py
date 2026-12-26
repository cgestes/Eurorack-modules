"""Steady reference budget, contact sensing, and cap-switch timing on S7.5."""

from pathlib import Path
import tempfile, sys, subprocess
from itertools import product

sys.path[:0] = ["../studies/joystick", "../routing-s7.5"]
import check_j6, test_x

check_j6.host()
assert check_j6.shunt(330, "J")[0] < 0
for load in ("J", "X", "none"):
    low, high = check_j6.shunt(68, load)
    assert low > 0.100 and high < 15
check_j6.fourth()
print("J201 normal sense model with 2.2 nF input capacitor. Time excludes host debounce.")
with tempfile.TemporaryDirectory() as d:
    base = Path(d)
    assert max(test_x.transient(base, v, 2.2) for v in [-10, 0, 5, 10]) < 8
    # End points for the switch time constants. REF3 is ideal and stable in
    # each branch. The panel load and capacitor are on the far end of J6.
    lines = [
        "MOD4 cap timing",
        "Vkey key 0 PULSE(0 1 5m 1u 1u 30m 100m)",
        ".model cap sw(ron=1 roff=1e11 vt=.5 vh=.05)",
    ]
    refs = []
    for i, (ref, r1, r2, ret, cap) in enumerate(
        product((2.967, 3.033), (0.99, 1.01), (0.99, 1.01), (0.99, 1.01), (0.8, 1.2))
    ):
        refs.append(ref)
        lines.extend(
            [
                f"V{i} ref{i} 0 {ref}",
                f"Ra{i} ref{i} f{i} {22000 * r1}",
                f"S{i} f{i} m{i} key 0 cap",
                f"Rb{i} m{i} 0 {47000 * r2}",
                f"Rc{i} m{i} 0 {4.7e6 * ret}",
                f"C{i} m{i} 0 {100 * cap}n",
            ]
        )
    lines.extend(
        [
            ".control",
            "set wr_singlescale",
            "tran 10u 65m",
            "wrdata cap.dat " + " ".join(f"v(m{i})" for i in range(len(refs))),
            "quit",
            ".endc",
            ".end",
        ]
    )
    spice = "\n".join(lines) + "\n"
    (base / "cap.cir").write_text(spice)
    subprocess.run(["ngspice", "-b", "cap.cir"], cwd=d, check=True, capture_output=True)
    data = [list(map(float, row.split())) for row in (base / "cap.dat").read_text().splitlines()]
    assert data[-1][0] >= 0.0649
    on = []
    off = []
    v = []
    for i, ref in enumerate(refs, 1):
        peak = max(row[i] for row in data)
        v.append(peak)
        assert peak > 0.65 * ref and data[-1][i] < 0.005 * ref
        on.append(1000 * next(row[0] for row in data if row[i] > 0.55 * ref) - 5)
        off.append(
            1000 * next(row[0] for row in data if row[0] > 0.035 and row[i] < 0.2 * ref) - 35
        )
    print(
        "ngspice. 32 corners. REF3 3 V +/-33 mV ideal. R +/-1%, C +/-20%, Ron 1 ohm. No contact bounce."
    )
    print(
        f"MOD4 closed {min(v):.3f} .. {max(v):.3f} V, crossing 55% on press {min(on):.2f} .. {max(on):.2f} ms, 20% on release {min(off):.2f} .. {max(off):.2f} ms"
    )
    assert max(on) < 4 and max(off) < 9
