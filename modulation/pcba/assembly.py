"""JLCPCB Economic assembly. The view of numbered lands is from the component side."""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARTS = {row["ValueKey"]: row for row in csv.DictReader((HERE / "parts.csv").open())}
LANDS = json.loads((HERE / "lands.json").read_text())
LABELS = {"Core": "Core-S7.5-68R", "Panel": "Controls-S7.5.1", "J": "Joystick-J1"}
NAMES = {"Core": "rastouille-core", "Panel": "rastouille-controls", "J": "rastouille-j"}
COUNT = {"Core": 235, "Panel": 128, "J": 9}
DETECTORS = ("U103", "U104", "U105")
DETECTOR_FOOT = "TSSOP-14_4.4x5mm_P0.65mm"
MANUAL = {
    "C9": "Front. Fit before stacking. 4.7 uF 50 V X7R 1206, C29823",
    "C10": "Front. Fit before stacking. 10 uF 50 V X7R 1210, C138687",
    "J103": "Direct solder eight wires by signal name to Waveshare 22224. Check gap.",
    "J3": "Shrouded power. Pin 1 and red stripe at -12V.",
    "J4": "Optional 2.54 mm I2C header. Leave jumpers open.",
    "SW105": "Alps EC11E15244B2. Align before soldering.",
    "A1": "Pico 2. Confirm USB access and orientation before soldering.",
}


def write(path, headers, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def hand(r):
    if r in MANUAL:
        return MANUAL[r]
    if r.startswith("SW"):
        return "Thonk low profile orange. Two small reliefs north, + on right in front view."
    if r.startswith("RV"):
        return "Alpha T18 single B100K 9.60 mm bracket pitch"
    if r.startswith("JP"):
        return "Leave open"
    if r in ("J1", "J2", "J5", "J101", "J102", "J104"):
        return "2.54 mm stack. Match all three mated heights."
    if r in ("J204", "J205", "J206"):
        return "Stick leads. 1 REF3, 2 wiper, 3 GND"
    if r == "J207":
        return "Isolated cap switch. Neither lead grounded"
    if r.startswith("J"):
        return "10 mm switched mono Thonkiconn, check normal and align to plate"
    assert r in ("U1", "U3"), r
    return "Fit converter on rear. Verify orientation"


def place(r, f, code, library=LANDS):
    # KiCad native XY is viewed through the top. Reflect X before comparing to
    # a library face, then reflect only the centre back for the Bottom CPL.
    pads = {
        p["n"]: complex(-p["xy"][0], p["xy"][1])
        for p in f["pads"]
        if p["n"] and p["n"] != "MP"
    }
    xy = complex(-f["xy"][0], f["xy"][1])
    if code not in library:
        assert set(pads) == {"1", "2"} and r.startswith(("C", "R", "L")), r
        vector = pads["2"] - pads["1"]
        angle = round(math.degrees(math.atan2(vector.imag, vector.real))) % 360
        assert angle % 90 == 0 and abs((pads["1"] + pads["2"]) / 2 - xy) < 0.001
        assert not f["foot"].startswith("CP_")
        return xy, angle % 180, "Check inductor axis" if r == "L1" else ""
    lands = {k: complex(*v) for k, v in library[code]["pads"].items()}
    if r in ("J6", "J201"):
        mp = [complex(-p["xy"][0], p["xy"][1]) for p in f["pads"] if p["n"] == "MP"]
        # Pad 16 is the anchor on the pin 1 end.
        pads["16"], pads["15"] = sorted(mp, key=lambda pt: abs(pt - pads["1"]))
    assert pads.keys() == lands.keys(), (r, pads.keys(), lands.keys())
    trials = []
    for i, rot in enumerate([1, 1j, -1, -1j]):
        delta = [pads[n] - rot * v for n, v in lands.items()]
        centre = sum(delta) / len(delta)
        trials.append((max(abs(d - centre) for d in delta), 90 * i, centre))
    err, a, centre = min(trials)
    assert err < 0.5 and abs(centre - xy) < 0.4, (r, code, err, centre, xy)
    return centre, a, round(err, 5)


def placement(k, data, out, totals, omit, *, eco=False, catalog=PARTS, library=LANDS):
    parts = data["parts"]
    rows = defaultdict(list)
    cpl, manual, review, tests = [], [], [], []
    for r, f in sorted(parts.items()):
        if r.startswith("TP"):
            (q,) = f["pads"]
            assert not q["paste"]
            tests.append([r, q["net"], *q["xy"], f["side"]])
            continue
        if r.startswith("H"):
            assert k == "J" and f["value"] == "LACE"
            continue
        if not any(q["paste"] for q in f["pads"]):
            if r in omit:
                part = PARTS[f["value"].replace(" ", "")]
                assert part["JLCPCB"] == omit[r] and f["side"] == "Bottom"
                note = f"Fit before stack. {part['MPN']} ({omit[r]}). Inspect all pins."
            else:
                note = hand(r)
            manual.append([r, f["value"], f["foot"], f["side"], note])
            continue
        assert f["side"] == "Bottom" and all(q["hole"] == [0, 0] for q in f["pads"])
        key = f["value"].replace(" ", "")
        if key == "2n2C0G":
            key += f["foot"].split("_")[1]
        # Only these validated detectors allow the push-pull replacement.
        detector = k == "Panel" and r in DETECTORS
        if detector:
            assert (
                key == ("TLV9034PWR" if eco else "TLV7044") and f["foot"] == DETECTOR_FOOT
            )
            if not eco:
                key = "TLV7034"
        part = catalog[key]
        code = part["JLCPCB"]
        if detector:
            assert (part["MPN"], code) == (("TLV9034PWR", "C3658293") if eco else ("TLV7034PWR", "C3658291"))
        else:
            assert code != "C3658291"
        if part["Package"].isdigit():
            assert part["Package"] == f["foot"].split("_")[1]
        if r in ("R77", "R78"):
            assert code == "C22938" and key == "2M2"
        if r == "R1":
            assert code == "C27592" and key == "68R"
        totals[code].append((k, r))
        rows[code, part["MPN"], f["foot"]].append(r)
        centre, angle, error = place(r, f, code, library)
        cpl.append([r, f"{-centre.real:.5f}", f"{centre.imag:.5f}", "Bottom", angle])
        if error != "":
            q = next(p for p in f["pads"] if p["n"] == "1")
            review.append([r, code, *q["xy"], q["net"], angle, error])
    assert len(cpl) + len(omit) == ({"Core": 234, "Panel": 116, "J": 9}[k] if eco else COUNT[k]), (
        k,
        len(cpl),
    )
    assert len({r[0] for r in rows}) == len(rows)
    write(
        out / "BOM.csv",
        ["Comment", "Designator", "Footprint", "JLCPCB Part #"],
        (
            [mpn, ",".join(refs), foot, code]
            for (code, mpn, foot), refs in sorted(rows.items())
        ),
    )
    write(out / "CPL.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)
    write(
        out / "Hand-fit.csv",
        ["Ref", "Value", "Footprint", "Side", "Instructions"],
        manual,
    )
    write(
        out / "Orientation.csv",
        [
            "Ref",
            "JLCPCB",
            "Pad 1 X",
            "Pad 1 Y",
            "Pad 1 net",
            "Bottom angle",
            "Max land offset mm or check",
        ],
        review,
    )
    if tests:
        write(out / "Probes.csv", ["Ref", "Net", "X", "Y", "Side"], tests)
    matched = Counter(
        r
        for row in csv.DictReader((out / "BOM.csv").open())
        for r in row["Designator"].split(",")
    )
    assert matched == Counter(
        row["Designator"] for row in csv.DictReader((out / "CPL.csv").open())
    )
    assert set(matched.values()) == {1}
    return {
        "placements": len(cpl),
        "types": len(rows),
        "manual_rows": len(manual),
        "test_points": len(tests),
    }
