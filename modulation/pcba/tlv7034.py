"""Generate optional prototype BOMs for the TLV7034PWR comparator substitution."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from assembly import NAMES, ROOT

OUT = ROOT / "JLCPCB_PCBA"
ALT = OUT / "Alternates/TLV7034PWR"
REFS = ("U103", "U104", "U105")
FOOT = "TSSOP-14_4.4x5mm_P0.65mm"
JOBS = (
    OUT / NAMES["Panel"],
    OUT / "Panels/Core-Controls",
    OUT / "Panels/Core-Controls-J1",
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
    for ref in REFS:
        assert components[ref].findtext("value") == "TLV7044"
        assert components[ref].findtext("footprint") == "Package_SO:" + FOOT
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


def alternate(job, publish):
    hashes = json.loads((job.parent / "verified.json").read_text())["files"]
    for file in ("BOM.csv", "CPL.csv", "Orientation.csv", f"UPLOAD-{job.name}.zip"):
        assert (
            hashlib.sha256((job / file).read_bytes()).hexdigest()
            == hashes[job.name + "/" + file]
        )
    original = (job / "BOM.csv").read_bytes()
    old = f'TLV7044PWR,"{",".join(REFS)}",{FOOT},C3658877\n'.encode()
    assert original.count(old) == 1
    updated = original.replace(
        old, old.replace(b"7044", b"7034").replace(b"C3658877", b"C3658291")
    )
    parts = list(csv.DictReader(updated.decode().splitlines()))
    assert not any(b in updated for b in (b"C3658877", b"TLV7044"))
    with (job / "CPL.csv").open() as stream:
        placements = list(csv.DictReader(stream))
    assert Counter(r["Designator"] for r in placements) == Counter(
        ref for row in parts for ref in row["Designator"].split(",")
    )
    assert {
        r["Designator"]: (r["Layer"], int(r["Rotation"]))
        for r in placements
        if r["Designator"] in REFS
    } == {"U103": ("Bottom", 90), "U104": ("Bottom", 90), "U105": ("Bottom", 0)}
    path = ALT / f"BOM-{job.name}.csv"
    if publish:
        ALT.mkdir(exist_ok=True, parents=True)
        path.write_bytes(updated)
    assert path.read_bytes() == updated
    print(job.name, len(placements), "placements, one BOM line changed")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    base = ROOT / "Rastouille/hardware/Rastouille-Panel/Rastouille-Panel"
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
        alternate(job, args.write)


if __name__ == "__main__":
    main()
