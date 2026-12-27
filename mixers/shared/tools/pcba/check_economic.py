"""Cross-check the saved Economic factory packages and assembly lists without KiCad."""

import csv
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import ARCHIVE as BOARDS, historical_job, uploads


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def check_slots(drill, name, hand, face_count=59):
    """Compare KiCad's metric G85 cuts with panel hardware in carrier coordinates."""

    def um(mm):
        return round(float(mm) * 1000)

    jack = (2100, 1000, (6480, 3380, -4920))
    layout = {
        "PJ301M12": jack,
        "PJ366ST": jack,
        "Alpha_T18_single": (1100, 2300, (4800, -4800)),
        "Alpha_T18_dual": (1100, 2300, (4750, -4750)),
    }
    expected = Counter()
    for row in hand:
        if row["Board"] == name and row["Footprint"] in layout:
            assert row["Side"] == "Top"
            x, y = um(row["Mid X mm"]), um(row["Mid Y mm"])
            width, height, offsets = layout[row["Footprint"]]
            angle = float(row["Rotation"])
            if row["Footprint"].startswith("Alpha_") and angle in (90, 270):
                # RV701 has its pins above the shaft. Its symmetric tabs
                # now run horizontally, including on the reflected carrier.
                expected.update((x + dx, y, height, width) for dx in offsets)
            else:
                assert angle == 0 or (row["Footprint"].startswith("Alpha_") and angle == 180)
                expected.update((x, y + dy, width, height) for dy in offsets)
    assert sum(expected.values()) == (face_count if name == "Face" else 0)

    assert "METRIC" in drill.splitlines()
    tools = {t: um(d) for t, d in re.findall(r"^(T\d+)C([\d.]+)$", drill, re.M)}
    actual = Counter()
    diameter = None
    for line in drill.splitlines():
        if re.fullmatch(r"T\d+", line):
            diameter = tools[line]
        elif "G85" in line:
            cut = re.fullmatch(r"X([\d.]+)Y([\d.]+)G85X([\d.]+)Y([\d.]+)", line)
            assert cut and diameter is not None, line
            x, y, u, v = map(um, cut.groups())
            # G85 specifies tool centre travel. Each rounded end adds one radius.
            dx, dy = abs(u - x), abs(v - y)
            assert min(dx, dy) == 0 and max(dx, dy) >= diameter >= 500, line
            actual[(x + u) / 2, (y + v) / 2, diameter + dx, diameter + dy] += 1
    assert actual == expected, (actual - expected, expected - actual)


def check(folder):
    core = json.loads((folder / "Core/Validation.json").read_text())
    reports = json.loads((folder / "Validation.json").read_text())
    original = json.loads((BOARDS / "B-MIX/Validation.json").read_text())
    revision = folder.name.split("-")[-1]
    stack = rows(BOARDS / "B-MIX/Stack.csv")
    if revision == "P3":
        assert core["schematic_netlist_sha256"] == original["schematic_netlist_sha256"]
        assert core["boards"]["Face"]["board_sha256"] == original["boards"]["Face"]["board_sha256"]
    else:
        assert revision == "P4"
        assert core["p1_stack_normalized_sha256"] == original["schematic_netlist_sha256"]
        pins = {
            "J709": {34: "BUS_L", 35: "GND", 36: "BUS_R"},
            "J710": {31: "GND", 32: "+12A", 34: "-12A", 35: "GND"},
        }
        for row in stack:
            row["Net"] = pins[row["Face"]].get(int(row["Pin"]), row["Net"])
        for name in ("Face", "Engine"):
            assert core["boards"][name]["audio_checks"] == reports[name]["audio_checks"]
    assert rows(folder / "Core/Stack.csv") == stack
    assert core["erc_violations"] == 0 and core["matching_stack_contacts"] == 72
    catalog = {r["JLCPCB Part #"]: r for r in rows(folder / "Catalog.csv")}
    assert all("Economic" in r["PCBA type"] for r in catalog.values())
    if revision == "P4":
        probes = rows(folder / "Core/Test-points.csv")
        assert [r["Reference"] for r in probes] == [f"TP{i}" for i in range(1, 23)]
        for r in probes:
            assert r["Board"] == ("Face" if r["Reference"] in ("TP9", "TP10") else "Engine")
            assert r["Side"] == "Top"
            assert float(r["Diameter mm"]) == (1.0 if r["Reference"] == "TP6" else 1.5)
        parts = rows(Path(__file__).with_name("parts.csv"))
        for r in parts:
            if r["Value"] in {"RED", "GREEN"}:
                continue
            entry = catalog[r["JLCPCB Part #"]]
            assert (entry["Value"], entry["Source"]) == (r["Value"], r["Source"])
            assert entry["Catalog title"].startswith(r["MPN"])
    assembly = rows(folder / "Core/Assembly.csv")
    hand = rows(folder / "Hand-fit.csv")
    assert len(assembly) == 576 and len(hand) == 56
    used = set()
    for name, side, count, paste in [
        ("Face", "Bottom", 147 if revision == "P4" else 136, ".gbp"),
        ("Engine", "Top", 373 if revision == "P4" else 384, ".gtp"),
    ]:
        board = folder / name / (name + ".kicad_pcb")
        parent, report = core["boards"][name], reports[name]
        assert report["board_sha256"] == hashlib.sha256(board.read_bytes()).hexdigest()
        assert report["parent_sha256"] == parent["board_sha256"]
        assert report["tracks_vias_sha256"] == parent["tracks_vias_sha256"]
        for result in (parent, report):
            assert result["drc_violations"] == result["unconnected"] == 0
            assert result["schematic_parity_issues"] == 0
            assert result["schematic_components"] == parent["footprints"] - 2
        assert report["via_check"]["vias_in_smd_pads"] == 0
        assert report["via_check"]["tightest_hole_to_smd_pad_mm"] >= 0.15
        order = historical_job(revision, name)
        archive = uploads.build(order)
        bom, cpl = (order / "Economic" / f for f in ("BOM.csv", "CPL.csv"))
        for path in (archive, bom, cpl):
            digest = report["order_files_sha256"][str(path.relative_to(order))]
            assert digest == hashlib.sha256(path.read_bytes()).hexdigest(), path
        positions = rows(cpl)
        machine = {r["Designator"] for r in positions}
        assert len(positions) == len(machine) == count
        assert {r["Layer"] for r in positions} == {side}
        all_parts = {r["Reference"] for r in assembly if r["Board"] == name}
        manual = {r["Reference"] for r in hand if r["Board"] == name}
        assert machine.isdisjoint(manual) and machine | manual == all_parts
        items = rows(bom)
        if revision == "P4":
            assert not any(r.startswith("TP") for r in all_parts)
            assert report["production"] == parent["production"]
            checks = report["production"]
            assert checks["over_3mm"] == 0 and checks["max_return_mm"] <= 3
            assert checks["test_points"] == (2 if name == "Face" else 20)
            assert sum(checks["printed_references"].values()) == (67 if name == "Face" else 60)
            assert len(manual) == (46 if name == "Face" else 10)
            assert max(report["Economic"]["worst_pad_fit_mm"].values()) < 0.5
            skus = {r["Designator"]: r["JLCPCB Part #"] for r in items}
            if name == "Engine":
                assert skus["Q703"] == "C141561" and skus["Q704"] == "C727384"
                assert skus["U710"] == "C110543" and skus["U712"] == "C58069"
                angles = {r["Designator"]: int(r["Rotation"]) for r in positions}
                assert angles["U712"] == 0 and angles["Q704"] == angles["U710"] == 270
        assert Counter(ref for r in items for ref in r["Designator"].split(",")) == Counter(machine)
        for r in items:
            sku = r["JLCPCB Part #"]
            assert catalog[sku]["Value"] == r["Comment"]
            used.add(sku)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None and all("/" not in f for f in z.namelist())
            if revision == "P4":
                # The two 2.2 mm M2 cutouts are pairs of Gerber semicircles.
                # Check both boards in the common lower-left carrier coordinates.
                (outline,) = (f for f in z.namelist() if f.endswith(".gm1"))
                arcs = re.findall(r"X(\d+)Y(\d+)I(-?1100000)J0D01\*", z.read(outline).decode())
                centres = Counter((int(x) - int(i), int(y)) for x, y, i in arcs)
                assert centres == {(37200000, 93350000): 2, (42950000, 13800000): 2}
                (plated,) = (f for f in z.namelist() if f.endswith("-PTH.drl"))
                check_slots(z.read(plated).decode(), name, hand)
            (stencil,) = (f for f in z.namelist() if f.endswith((".gbp", ".gtp")))
            assert stencil.endswith(paste)
            assert set(re.findall(r"%TO\.C,([^*]+)\*%", z.read(stencil).decode())) == machine
        print(name, len(machine), "factory placements,", len(manual), "hand-fitted parts")
    assert used == set(catalog)
    print(len(used), "distinct factory part numbers in the Economic catalog snapshot")


if __name__ == "__main__":
    for revision in ("P3", "P4"):
        print(revision)
        check(BOARDS / f"B-MIX-{revision}")
