"""Check S7.5.1 connectivity and the TLV7034PWR selection in each factory BOM."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from assembly import DETECTOR_FOOT, DETECTORS, NAMES, ROOT

sys.path.insert(0, str(ROOT.parent / "tools"))
import gerbers

OUT = ROOT / "production/boards"
JOBS = (
    OUT / NAMES["Panel"],
    OUT.parent / "sets/rastouille-set",
    OUT.parent / "sets/rastouille-with-j-set",
)


def check_outputs(xml):
    # TI SLVSE13J, table 4-3, PW14. A push-pull replacement would conflict
    # with a second driver, a pull-up to another rail or a wired-OR output.
    root = ElementTree.parse(xml)
    components = {c.get("ref"): c for c in root.findall("components/comp")}
    nets = {n.get("name"): list(n) for n in root.findall("nets/net")}
    pins = {
        (p.get("ref"), int(p.get("pin"))): net
        for net, nodes in nets.items()
        for p in nodes
        if p.get("pin").isdigit()
    }
    outputs = set()
    for ref in DETECTORS:
        assert components[ref].findtext("value") == "TLV7044"
        assert components[ref].findtext("footprint") == "Package_SO:" + DETECTOR_FOOT
        assert pins[ref, 4] == "3V3" and pins[ref, 11] == "GND"
        for plus, minus, out in [(3, 2, 1), (5, 6, 7), (10, 9, 8), (12, 13, 14)]:
            assert pins[ref, plus] == "TRIP" and pins[ref, minus] != "TRIP"
            name = pins[ref, out]
            nodes = nets[name]
            assert len(nodes) == 3 and name not in outputs
            outputs.add(name)
            (res,) = [p.get("ref") for p in nodes if p.get("pintype") == "passive"]
            assert components[res].findtext("value") == "100k"
            assert pins[res, 1] == "3V3" and pins[res, 2] == name
            (receiver,) = [p for p in nodes if p.get("pintype") == "input"]
            chip = receiver.get("ref")
            assert chip in ("U106", "U107") and receiver.get("pinfunction").startswith(
                "D"
            )
            assert components[chip].findtext("value") == "74HCS165D"
            assert pins[chip, 16] == "3V3" and pins[chip, 8] == "GND"
    assert len(outputs) == 12


def check_job(job):
    gerbers.build(job)
    hashes = json.loads((job.parent / "verified.json").read_text())["files"]
    for file in ("BOM.csv", "CPL.csv", "Orientation.csv", f"UPLOAD-{job.name}.zip"):
        assert (
            hashlib.sha256((job / file).read_bytes()).hexdigest()
            == hashes[job.name + "/" + file]
        )
    with (job / "BOM.csv").open() as stream:
        parts = list(csv.DictReader(stream))
    assert not any(
        r["JLCPCB Part #"] == "C3658877" or r["Comment"] == "TLV7044PWR" for r in parts
    )
    assert [
        (r["Comment"], r["Designator"], r["Footprint"])
        for r in parts
        if r["JLCPCB Part #"] == "C3658291"
    ] == [("TLV7034PWR", ",".join(DETECTORS), DETECTOR_FOOT)]
    with (job / "CPL.csv").open() as stream:
        placements = list(csv.DictReader(stream))
    assert Counter(r["Designator"] for r in placements) == Counter(
        ref for row in parts for ref in row["Designator"].split(",")
    )
    assert {
        r["Designator"]: (r["Layer"], int(r["Rotation"]))
        for r in placements
        if r["Designator"] in DETECTORS
    } == {"U103": ("Bottom", 90), "U104": ("Bottom", 90), "U105": ("Bottom", 0)}
    with (job / "Orientation.csv").open() as stream:
        assert sorted(
            (r["Ref"], int(r["Bottom angle"]))
            for r in csv.DictReader(stream)
            if r["JLCPCB"] == "C3658291"
        ) == [("U103", 90), ("U104", 90), ("U105", 0)]
    print(job.name, len(placements), "placements, U103-U105 use TLV7034PWR C3658291")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    argparse.ArgumentParser(description=__doc__).parse_args()
    base = ROOT / "modules/rastouille/hardware/Rastouille-Panel/Rastouille-Panel"
    cli = os.getenv("KICAD_CLI", "kicad-cli")
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "controls.xml"
        subprocess.run(
            [
                cli,
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                xml,
                base.with_suffix(".kicad_sch"),
            ],
            check=True,
        )
        check_outputs(xml)
        subprocess.run(
            [
                cli,
                "pcb",
                "drc",
                "--schematic-parity",
                "--refill-zones",
                "--severity-all",
                "--exit-code-violations",
                "-o",
                Path(tmp) / "drc.txt",
                base.with_suffix(".kicad_pcb"),
            ],
            check=True,
        )
    for job in JOBS:
        check_job(job)


if __name__ == "__main__":
    main()
