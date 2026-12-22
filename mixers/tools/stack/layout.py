"""B:MIX board split and fixed placements, in millimetres from the upper left panel corner."""

import csv
import os
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "kicad" / "B-MIX"
OUT = Path(os.environ.get("BMIX_OUTPUT", ROOT / "boards" / "B-MIX"))
NAMES = ("Face", "Engine")
EDGE = (0.20, 9.25, 49.93, 119.25)
POS = (100.0, 40.0)
RAILS = ("GND", "+5C", "+12A", "-12A")
RAW = ("/Supply/RAW_P", "/Supply/RAW_N", "Net-(Q703-S)", "Net-(Q704-S)")
# Jacks and RF termination, level controls, gating and meter drive.
FRONT = {
    "J01",
    "J02",
    "C01",
    "C06",
    "R01",
    "R07",
    "D02",
    "D03",
    "SW01",
    "RV01",
    "Q01",
    "D04",
    "C11",
    "C12",
}
FRONT.update(f"R{n}" for n in range(15, 26))
SHARED = {
    "J701",
    "J702",
    "J703",
    "RV701",
    "U702",
    "U703",
    "U705",
    "U707",
    "Q701",
    "Q702",
    "D702",
    "D704",
    "D705",
    "D706",
    "C724",
    "C725",
    "C728",
    "C731",
    "C705",
    "C706",
}
SHARED.update(f"R{n}" for n in (*range(732, 737), *range(740, 745)))


def side(r):
    prefix, row, idx = re.fullmatch(r"([A-Z]+)(\d)(\d\d)", r).groups()
    return int(r not in SHARED if row == "7" else prefix + idx not in FRONT)


def read(xml):
    d = ET.parse(xml)
    parts = {
        c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
        for c in d.findall(".//components/comp")
    }
    pins = defaultdict(dict)
    for net in d.findall(".//nets/net"):
        for node in net:
            pins[node.get("ref")][node.get("pin")] = net.get("name")
    assert set(parts) == set(pins) and len(parts) == 572
    groups = [{r for r in parts if side(r) == i} for i in (0, 1)]
    common = set.intersection(*[{n for r in group for n in pins[r].values()} for group in groups])
    a = []
    b = []
    for i in range(1, 7):
        a.extend(["GND", f"Net-(C{i}01-Pad1)", "GND", f"Net-(C{i}06-Pad1)", f"Net-(C{i}11-Pad1)"])
        b.extend(["GND", f"Net-(U{i}02A-+)", "GND", f"Net-(U{i}02B-+)", "GND"])
    a.extend(
        ["/Main_sum/OUT_L", "/Main_sum/OUT_R", "GND", "/Headphones/PH_L", "/Headphones/PH_R", "GND"]
    )
    b.extend(
        ["Net-(RV701A-CW)", "Net-(RV701A-W)", "GND", "Net-(RV701B-W)", "Net-(RV701B-CW)", "GND"]
    )
    # Interleave +5 and the output LED drive around the bottom of the stack.
    for j, n in {
        1: "GND",
        6: "+5C",
        11: "GND",
        16: "GND",
        21: "OK_L",
        23: "OK_R",
        26: "Net-(D705-A)",
        28: "Net-(D706-A)",
    }.items():
        a[j - 1] = n
    for j, n in {3: "+5C", 13: "+5C", 23: "Net-(C705-Pad1)", 28: "Net-(C706-Pad1)"}.items():
        b[j - 1] = n
    assert set(a + b) == common, (common - set(a + b), set(a + b) - common)
    for i, group in enumerate(groups):
        for j, strip in enumerate((a, b)):
            key = ["PinSocket", "PinHeader"][i]
            ref = f"J{709 + i * 2 + j}"
            group.add(ref)
            parts[ref] = (f"STACK {j + 1}", f"Connector_{key}_2.54mm:{key}_1x36_P2.54mm_Vertical")
            pins[ref] = {str(k + 1): net for k, net in enumerate(strip)}
    return parts, pins, groups


def fixed():
    # Coordinates of footprint origins, KiCad rotation, copper side, centre on pad array?
    pos = {}
    for row in csv.DictReader((ROOT / "kicad" / "Panel-map.csv").read_text().splitlines()):
        if row["module"] != "B-MIX":
            continue
        refs = row["symbol_refs"].split()
        x, y = float(row["x_mm"]), float(row["y_mm"])
        if row["panel_id"] == "hpjack":
            x = 28.05
        if row["panel_id"].startswith("meter"):
            y = 106.25
        if len(refs) == 2:
            for r, d in zip(refs, (-0.54, 0.54)):
                pos[r] = (x, y + d, 0, 0)
        else:
            pos[refs[0]] = (x, y, 0, 0)
    for j, x in enumerate((11.66, 34.65)):
        pos["J" + str(709 + j)] = (x, 12, 180, 1)
        pos["J" + str(711 + j)] = (x, 12, 0, 0)
    for r, x, y in [
        (704, 43.35, 45),
        (705, 5.0, 42.48),
        (706, 5.0, 76.77),
        (707, 5.0, 99.63),
        (708, 43.35, 91),
    ]:
        pos[f"J{r}"] = (x, y, 180, 1, True)
    # Back of the control PCB. The strip between the jack barrels and switch pins
    # takes a column of SOICs, with bypass pads in the spaces between jack pins.
    for j, n in enumerate([703, 702, 705, 707]):
        pos[f"U{n}"] = (22.99, [22, 42, 70, 90][j], 180, 1)
    for i in range(1, 7):
        y = 18 + (i - 1) * 16 + (-0.8 if i % 2 else 0.8)
        pos[f"U{i}02"] = (28.65, 15.2 + (i - 1) * 10.7, 0, 1)
        pos[f"U{i}01"] = (23.2, y, 180 if i % 2 else 0, 0)
    for j, r in enumerate([701, 704, 706]):
        pos[f"U{r}"] = (23.2, 26 + j * 32, -90, 0)
    pos.update(
        U708=(17.9, 110, 0, 0),
        U709=(37.5, 111, 0, 0),
        U710=(17, 95, 0, 1),
        U711=(27, 99, 180, 1),
        U712=(27, 79, 180, 1),
        C712=(18, 62, 0, 1),
        C715=(18, 71, 180, 1),
    )
    for i in range(1, 7):
        y = 18 + (i - 1) * 16 + (-0.8 if i % 2 else 0.8)
        for k in (19, 20):
            right = (i % 2 == 1) == (k == 19)
            pos[f"C{i}{k}"] = (28.0 if right else 18.4, y - 0.8, 90, 0)
        pos[f"C{i}21"] = (24.05, 15.2 + (i - 1) * 10.7 - 0.8, 90, 1)
    for j, k in enumerate([722, 726, 729]):
        pos[f"C{k}"] = (30.1, 28.5 + 32 * j, 0, 0)
        pos[f"C{k + 1}"] = (16.3, 28.5 + 32 * j, 180, 0)
    pos.update(
        C719=(31.3, 74.6, 180, 1),
        C720=(31.3, 83.5, 180, 1),
        C732=(13.2, 110.8, 270, 0),
        C733=(22.6, 110.8, 270, 0),
        C734=(40.1, 106.7, 90, 0),
        C735=(35.1, 115.3, 270, 0),
        C736=(18.8, 98.4, 270, 1),
        R759=(19, 92.35, 0, 1),
        C737=(24.7, 92.8, 90, 1),
    )
    # Place both six-way mix buses as straight single-layer rows at U708.
    for j in range(6):
        pos[f"R{701 + j}"] = (3.1 + j * 1.65, 107.875, 270, 0)
        pos[f"R{715 + j}"] = (24.1 + j * 1.65, 110.475, 270, 0)
    pos.update(
        C701=(15.4, 106.35, 180, 0),
        R707=(12.1, 105.0, 180, 0),
        C703=(21.2, 113.7, 0, 0),
        R721=(24.5, 113.7, 0, 0),
        C702=(14.6, 113.7, 180, 0),
        R708=(14.6, 115.35, 180, 0),
        C704=(20.4, 106.35, 0, 0),
        R722=(20.4, 104.7, 0, 0),
    )
    return pos


def bypass():
    b = {}
    for i in range(1, 7):
        b[f"U{i}01"] = [(4, f"C{i}19"), (11, f"C{i}20")]
        b[f"U{i}02"] = [(4, f"C{i}21")]
    for j, u in enumerate([701, 704, 706]):
        b[f"U{u}"] = [(16, f"C{722 + [0, 4, 7][j]}"), (9, f"C{723 + [0, 4, 7][j]}")]
    for u, p, c in [
        (702, 4, 724),
        (703, 14, 725),
        (705, 14, 728),
        (707, 4, 731),
        (710, 8, 736),
        (711, 14, 737),
    ]:
        b[f"U{u}"] = [(p, f"C{c}")]
    b.update(
        U708=[(4, "C732"), (11, "C733")],
        U709=[(8, "C734"), (4, "C735")],
        U712=[(1, "C719"), (3, "C720")],
    )
    return {(r, str(p)): c for r, seq in b.items() for p, c in seq}
