"""Cross-check the saved Economic factory packages and assembly lists without KiCad."""

import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

BOARDS = Path(__file__).resolve().parents[2] / "boards"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def check(folder):
    core = json.loads((folder / "Core/Validation.json").read_text())
    reports = json.loads((folder / "Validation.json").read_text())
    original = json.loads((BOARDS / "B-MIX/Validation.json").read_text())
    assert core["schematic_netlist_sha256"] == original["schematic_netlist_sha256"]
    revision = folder.name.split("-")[-1]
    if revision == "P3":
        assert core["boards"]["Face"]["board_sha256"] == original["boards"]["Face"]["board_sha256"]
    else:
        assert revision == "P4"
        for name in ("Face", "Engine"):
            assert core["boards"][name]["audio_checks"] == reports[name]["audio_checks"]
    assert (folder / "Core/Stack.csv").read_bytes() == (BOARDS / "B-MIX/Stack.csv").read_bytes()
    assert core["erc_violations"] == 0 and core["matching_stack_contacts"] == 72
    catalog = {r["JLCPCB Part #"]: r for r in rows(folder / "Catalog.csv")}
    assert all("Economic" in r["PCBA type"] for r in catalog.values())
    assembly = rows(folder / "Core/Assembly.csv")
    hand = rows(folder / "Hand-fit.csv")
    assert len(assembly) == 576 and len(hand) == 56
    used = set()
    for name, side, count, paste in [
        ("Face", "Bottom", 136, ".gbp"),
        ("Engine", "Top", 384, ".gtp"),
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
        order = folder / "Orders" / name
        archive = order / f"{name}-{revision}-Gerbers.zip"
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
        assert Counter(ref for r in items for ref in r["Designator"].split(",")) == Counter(machine)
        for r in items:
            sku = r["JLCPCB Part #"]
            assert catalog[sku]["Value"] == r["Comment"]
            used.add(sku)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None and all("/" not in f for f in z.namelist())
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
