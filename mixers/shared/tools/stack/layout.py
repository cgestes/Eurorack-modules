"""B:MIX board split and fixed placements, in millimetres from the upper left panel corner."""

import csv
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import ARCHIVE, MIXERS, footprints

OUT = Path(os.environ.get("BMIX_OUTPUT", ARCHIVE / "B-MIX"))
NAMES = ("Face", "Engine")
P4 = os.environ.get("BMIX_ECONOMIC") == "P4"
ECONOMIC = P4 or os.environ.get("BMIX_ECONOMIC") == "1"
EDGE = (0.20, 9.25, 49.93, 119.25)
POS = (100.0, 40.0)
RAILS = ("GND", "+5C", "+12A", "-12A")
RAW = ("/Supply/RAW_P", "/Supply/RAW_N", "Net-(Q703-S)", "Net-(Q704-S)")
TEST_NETS = {
    f"TP{i}": net
    for i, net in enumerate(
        [
            "+12A", "-12A", "+5C", "GND", "/Supply/RAW_P", "/Supply/RAW_N",
            "BUS_L", "BUS_R", "/Headphones/PH_L", "/Headphones/PH_R",
            *(f"/Channel_{ch}/VC_{side}" for ch in range(1, 7) for side in "LR"),
        ],
        1,
    )
}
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
if P4:
    SHARED.update({"U709", "C707", "C708", "C734", "C735", *(f"R{n}" for n in range(745, 751))})

# Panel coordinates. Insulated M2 hardware, 4 mm maximum outside diameter.
MOUNTS = ((30.4, 25.9), (36.15, 105.45)) if P4 else ()


def side(r):
    if r in TEST_NETS:
        return int(r not in ("TP9", "TP10"))
    prefix, row, idx = re.fullmatch(r"([A-Z]+)(\d)(\d\d)", r).groups()
    return int(r not in SHARED if row == "7" else prefix + idx not in FRONT)


def legacy_project(work):
    """Use the last pre-P5 parent. read() drops its 22 probes for P1–P3."""
    folder = work / "parent"
    if not folder.exists():
        bundle = work / "parent.zip"
        subprocess.run(
            [
                "git", "archive", "--format=zip", "--output", bundle.resolve(),
                "eb451d7c7fc0152eb22212821d0e300b3a7a986f22322d26f4bdcc6968f26cfd:mixers/kicad/B-MIX",
                "*.kicad_sch", "*.kicad_pro", "*.kicad_sym", "sym-lib-table",
            ],
            cwd=MIXERS.parent, check=True,
        )
        with zipfile.ZipFile(bundle) as archive:
            archive.extractall(folder)
        # The archived project has no library table, so ERC cannot find MixerLocal.
        footprints(folder)
    return folder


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
    assert set(parts) == set(pins) and len(parts) == 572 + len(TEST_NETS)
    for r, net in TEST_NETS.items():
        diameter = "1.0" if r == "TP6" else "1.5"
        assert pins[r] == {"1": net} and parts[r] == (
            net.split("/")[-1], f"MixerLocal:TestPad_{diameter}mm"
        ), (r, pins[r], parts[r])
        if not P4:
            del pins[r], parts[r]
    groups = [{r for r in parts if side(r) == i} for i in (0, 1)]
    common = set.intersection(*[{n for r in group for n in pins[r].values()} for group in groups])
    a = []
    b = []
    for i in range(1, 7):
        a.extend(["GND", f"RF{i}L", "GND", f"RF{i}R", f"PEAK{i}"])
        b.extend(["GND", f"Net-(U{i}02A-+)", "GND", f"Net-(U{i}02B-+)", "GND"])
    a.extend(["OUT_L", "OUT_R", "GND", "/Headphones/PH_L", "/Headphones/PH_R", "GND"])
    b.extend(["HPT_L", "Net-(RV701A-W)", "GND", "Net-(RV701B-W)", "HPT_R", "GND"])
    if P4:
        # R2 carries the low-impedance stereo bus and two dedicated rail feeds.
        a[-3:] = ["BUS_L", "GND", "BUS_R"]
        b[-6:] = ["GND", "+12A", "GND", "-12A", "GND", "GND"]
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
    # P1-P4 share the archived P1 centres. P5.1 swapped the headphone jack and pot on the current map.
    pos = {}
    for row in csv.DictReader((ARCHIVE / "B-MIX/Panel-map-P1.csv").read_text().splitlines()):
        refs = row["symbol_refs"].split()
        x, y = float(row["x_mm"]), float(row["y_mm"])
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
    if ECONOMIC:
        economic_engine(pos)
        if P4:
            for channel in range(1, 7):
                audio_channel(pos, channel)
            pos.update(
                # Headphone path on Face, directly between the two output jacks.
                U709=(23.2, 110.60, 90, 1),
                C734=(25.1, 105.85, 90, 1),
                C735=(21.3, 115.35, -90, 1),
                R747=(24.8, 115.55, 0, 1),
                R750=(21.3, 105.55, 0, 1),
                R746=(31.2, 113, 90, 1),
                R749=(31.2, 110, 90, 1),
                C707=(23.5, 117.95, 0, 1),
                C708=(40.6, 106.45, 0, 1),
                R745=(31.2, 116.5, 90, 1),
                R748=(31.2, 106.0, -90, 1),
                # Clear insulated fasteners and keep ceramics out of rail tabs.
                C212=(27.8, 23.3, 0, 1),
                C218=(29.7, 22.7, 180, 0),
                R233=(32.4, 29.1, 90, 0),
                R638=(39.3, 106.8, -90, 0),
                R773=(1.82, 103.4, 180, 0),
                R771=(1.8, 45.9, 90, 0),
                C413=(1.83, 56.6, 90, 0),
                C415=(48.4, 63.5, -90, 0),
                C416=(48.2, 53.0, 180, 0),
                R429=(48.1, 51.3, -90, 0),
                R435=(48.5, 65.7, 270, 0),
                C615=(46.5, 117.7, 0, 0),
                C616=(43.6, 113.2, -90, 0),
                R629=(48.9, 108.3, -90, 0),
            )
    return pos


def economic_engine(pos):
    """Populate Engine on the stack side. Keep the low-current summing buses in place."""
    for i in range(1, 7):
        sign = 1 if i % 2 else -1
        y = 18 + (i - 1) * 16 - sign * 0.8
        pos[f"U{i}01"] = (19.25, y, 180 if sign > 0 else 0, 0)
        pos[f"U{i}02"] = (28.82, y - sign * 2, 0, 0)
        for k in (19, 20):
            right = (sign > 0) == (k == 19)
            pos[f"C{i}{k}"] = (24 if right else 14.5, y + sign * 0.8, -90 * sign, 0)
        pos[f"C{i}21"] = (24, y - sign * 2.55, 90 * sign, 0)
    for j, (u, c) in enumerate([(701, 722), (704, 726), (706, 729)]):
        y = 26 + 32 * j
        pos[f"U{u}"] = (20.75, y, -90, 0)
        pos[f"C{c}"] = (27.65, y + 2.5, 0, 0)
        pos[f"C{c + 1}"] = (14.4, y + 1.7, 90, 0)
    # Reserve the narrow lane between the send connector and stack header
    # for the six pairs of AC input capacitors.
    for i, (a, b) in enumerate(
        [
            (14.35, 19.2),
            (28.2, 33.2),
            (39, 44),
            (49.3, 54.4),
            (75.5, 80.6),
            (97.1, 102.2),
        ],
        1,
    ):
        for k, y in [(2, a), (7, b)]:
            pos[f"C{i}0{k}"] = (8.59, y, 90 if i in (2, 3, 4, 5) else -90, 0)
    pos.update(
        U710=(5.2, 88.5, 0, 0),
        C736=(7.1, 85.85, 0, 0),
        U711=(5.1, 65.25, 180, 0),
        C737=(2.6, 71, 0, 0),
        U712=(43.1, 66.0, 0, 0),
        C719=(38.6, 61.5, 0, 0),
        C720=(38.6, 70.5, 0, 0),
        C712=(43, 76.5, 0, 0),
        C715=(41.68, 101.1, 0, 0),
        C713=(38.6, 82.7, 90, 0),
        C716=(48.2, 101.3, 270, 0),
        C714=(41.2, 82.7, 270, 0),
        C717=(47.8, 105.7, 0, 0),
        FB701=(38.7, 86.2, 180, 0),
        FB702=(47.8, 96.6, -90, 0),
        Q703=(38.8, 91.2, 0, 0),
        Q704=(47.7, 90.4, 90, 0),
        C710=(5.9, 71, 0, 0),
        C711=(7.4, 59.4, 180, 0),
        R756=(9.0, 71.4, 90, 0),
        R761=(4.2, 59.4, 180, 0),
        C709=(4.8, 92.4, 90, 0),
        R751=(3.2, 92.4, 90, 0),
        R752=(5.0, 94.85, 0, 0),
        R753=(1.65, 92.1, 90, 0),
        R754=(2.65, 84.9, 180, 0),
        R758=(8.55, 92.1, 90, 0),
        R759=(6.6, 92.15, 90, 0),
        R747=(35.65, 105.75, 90, 0),
        R750=(42.8, 111.5, 270, 0),
    )


def audio_channel(pos, channel):
    """P4 mirrored pairs about each SSI2164. Coordinates below are for the upper half."""
    upper = channel % 2 == 1
    centre = 26 + 32 * ((channel - 1) // 2)

    def put(key, x, y, angle):
        ref = key[0] + str(channel) + key[1:]
        yy = centre + (y - 26 if upper else 26 - y)
        pos[ref] = (x, round(yy, 3), (angle if upper else -angle) % 360, 0)

    put("U01", 19.25, 15.70, 180 if upper else 0)
    put("C19" if upper else "C20", 24, 16.32 if upper else 16.43, -90)
    put("C20" if upper else "C19", 14.45, 15.24, 90)
    put("C21", 24.4 if upper else 24.2, 14.35 if upper else 14.5, 90)
    # Feedback components flank the two ends of the OPA1679 pad array.
    for left, x, angle in [(True, 16.9, 0), (False, 21.6, 180)]:
        right_signal = upper == left
        put("C08" if right_signal else "C05", x, 12.30, angle)
        # R608 clears the output amplifier network below the last pair.
        rx = 22.35 if channel == 6 and not left else x
        put("R08" if right_signal else "R06", rx, 11.16, angle)
        put(
            "C10" if right_signal else "C03",
            x if right_signal else (17.04 if left else 21.46),
            19.08,
            angle,
        )
        put("R12" if right_signal else "R02", x, 20.13, angle)
    put("R09", 14.45 if upper else 24, 12.93 if upper else 12.09, -90)
    put("R03", 24 if upper else 14.45, 18.27 if upper else 17.78, 90)
    # Keep both the 20k input feed and 220R/1.2nF stability network at each VCA.
    put("R10" if upper else "R04", 19.22, 21.20, 180)
    put("R11" if upper else "R05", 17.12, 21.20, 180)
    put("C09" if upper else "C04", 14.8, 21.20, 180)
    put("R04" if upper else "R10", 24.05, 20.13, 180)
    put("R05" if upper else "R11", 24.05, 21.20, 0)
    put("C04" if upper else "C09", 26.4, 21.20, 0)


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
