"""Cross-check D9X from exported netlists and native boards, independent of generators."""

import csv
from pathlib import Path
from itertools import product


def audit(maps, pcbs, expect, checks, write, readxy, bom):
    core, panel, x = (maps[k] for k in ("Core", "Panel", "X"))
    cable = "REF3 MOD1 GND MOD2 BIAS_X XD GND CVX GND XG1 GND XG2".split()
    harness = [["Core", "X", "Pin", "Signal"]]
    for num, net in enumerate(cable, 1):
        assert core["J4", str(num)] == x["J201", str(num)] == net
        harness.append(["J4", "J201", num, net])
    for role, ref in [("Core", "J4"), ("X", "J201")]:
        fp = pcbs[role].FindFootprintByReference(ref)
        assert fp.IsFlipped() and fp.GetValue() == "BM12B-SRSS-TB"
        assert [p.GetNetname() for p in fp.Pads() if p.GetNumber() == "MP"] == ["GND", "GND"]
        if role == "Core":
            box = fp.GetBoundingBox(False, False)
            assert readxy(box.GetEnd())[0] < 12.2, "X plug beneath Pico"
    write("Harness.csv", harness)
    # Check that all original jack pins keep both their function and their position.
    with open(Path(__file__).parents[1] / "D9/CAD/Stack.csv") as f, open("Stack.csv") as g:
        original = list(csv.reader(f))[1:]
        actual = list(csv.reader(g))[1:]
    assert len(actual) == 48 and len(original) == 44
    assert [r[:2] + r[3:] for r in original] == [r[:2] + r[3:] for r in actual[:26] + actual[30:]]
    expect(core, "J2", {1: "MOD1", 2: "GND", 3: "MOD2", 4: "XD"})
    expect(core, "R401", {1: "3V3", 2: "BIAS_X"})
    expect(core, "R402", {1: "CVX", 2: "GND"})
    expect(core, "C401", {1: "CVX", 2: "GND"})
    expect(core, "U15", {12: "CVX", 13: "BUF4", 14: "BUF4"})
    expect(core, "R403", {1: "BUF4", 2: "AIN4"})
    expect(core, "C402", {1: "AIN4", 2: "GND"})
    expect(core, "U12", {6: "XLOG1", 7: "XLOG2"})
    expect(core, "U13", {9: "XLOG1", 10: "GND", 8: "XDRV1", 12: "XLOG2", 13: "GND", 11: "XDRV2"})
    expect(x, "J202", {"S": "GND", "T": x["R201", "1"], "TN": x["R202", "1"]})
    assert x["J202", "T"] != x["J202", "TN"]
    expect(x, "R201", {2: "CVX"})
    expect(x, "R202", {2: "XD"})
    expect(x, "R203", {1: "XD", 2: "BIAS_X"})
    expect(panel, "U104", {5: "TRIP", 6: "XD", 7: "CVX_N"})
    expect(panel, "R503", {1: "XD", 2: "GND"})
    expect(panel, "C503", {1: "XD", 2: "GND"})
    expect(panel, "D501", {1: "GND", 2: "3V3", 3: "XD"})
    expect(panel, "R504", {1: "3V3", 2: "CVX_N"})
    for i in range(2):
        j = str(i + 1)
        expect(x, f"RV{201 + i}", {1: "GND", 2: "MOD" + j, 3: "REF3"})
        fp = pcbs["X"].FindFootprintByReference(f"RV{201 + i}")
        px = [readxy(fp.FindPadByNumber(str(a)).GetPosition())[0] for a in range(1, 4)]
        assert px[0] < px[1] < px[2]
        for kind in ("C", "R"):
            expect(panel, kind + str(501 + i), {1: "MOD" + j, 2: "GND"})
        expect(core, f"D{401 + i}", {1: "GND", 2: "VA5", 3: "XDRV" + j})
        expect(core, f"R{404 + i}", {1: "XLOG" + j, 2: "GND"})
        expect(core, f"R{406 + i}", {1: "XDRV" + j, 2: "XG" + j})
        expect(x, f"J{203 + i}", {"T": "XG" + j, "TN": None, "S": "GND"})
    values = {r: v for (_, v, _), refs in bom.items() for r in refs}
    for ref, expected in {
        "R401": "1k",
        "R402": "2M2  0.1%",
        "R403": "2k21  0.1%",
        "R201": "2k21  0.1%",
        "R202": "390k",
        "R203": "1M2",
        "R503": "3M3",
        "R504": "100k",
        "R404": "47k",
        "R405": "47k",
        "R406": "1k  0.5W",
        "R407": "1k  0.5W",
        "R501": "4M7",
        "R502": "4M7",
        "C401": "2n2 C0G",
        "C402": "22n C0G",
        "C503": "1n C0G",
        "C501": "100n",
        "C502": "100n",
        "RV201": "B100k",
        "RV202": "B100k",
    }.items():
        assert values[ref] == expected, (ref, values[ref])
    checks.append(
        "X harness pin identity, all 44 original pad positions, ADC path, both gates, wipers and insertion detector passed."
    )
    # Conservative 1% independent resistor corners. Signed margin is relative to TRIP.
    empty, plugged = [], []
    for signs in product([0.99, 1.01], repeat=6):
        pull, down, normal, tip, top, bot = [
            s * v for s, v in zip(signs, [1201000, 3300000, 390000, 2202210, 150000, 270000])
        ]
        trip = 3.3 * bot / (bot + top)
        for out, conductance in ((empty, 1 / (tip + normal)), (plugged, 0)):
            out.append(3.3 / (1 + pull * (1 / down + conductance)) - trip)
    assert max(empty) < 0 < min(plugged)
    checks.append(
        f"XD minus TRIP at 3.3 V, 1% ideal corners. Empty at most {max(empty):.3f} V, plugged at least +{min(plugged):.3f} V. Excludes leakage and transients."
    )
    checks.append(
        f"Gate resistor only. 5.25 V to ground at 990 ohm gives {5.25**2 / 990 * 1000:.1f} mW. Against -13.2 V gives {(5.25 + 13.2) ** 2 / 990 * 1000:.1f} mW. Check driver current, rail injection and thermal derating on bench."
    )
    with open("XAxes.csv") as table:
        axes = [(float(r["X mm"]), float(r["Y mm"])) for r in csv.DictReader(table) if r["Part"] != "Rail"]
    assert axes == [(10.01, y) for y in (22, 44, 71, 91, 111)]
    checks.append(
        "X at 10 mm diameter for both caps and plugs. Cap gap 12 mm, plug gap 10 mm, nearest cap to plug 17 mm. Verify grip and cable exit in rack."
    )
