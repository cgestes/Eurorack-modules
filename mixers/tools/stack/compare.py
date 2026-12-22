"""Compare every saved B:MIX PCB pair with an independent A2.9 KiCad XML export."""

import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as p
from layout import TEST_NETS, side

BOARDS = Path(__file__).resolve().parents[2] / "boards"
STACK = {"J709", "J710", "J711", "J712"}


def compare(xml):
    schematic = ET.parse(xml)
    parts = {
        c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
        for c in schematic.findall(".//components/comp")
    }
    nets = {
        (node.get("ref"), node.get("pin")): net.get("name")
        for net in schematic.findall(".//nets/net")
        for node in net
    }
    assert STACK <= parts.keys()
    for ref in STACK:
        del parts[ref]
        for pin in range(1, 37):
            del nets[ref, str(pin)]
    assert len(parts) == 572 and len(nets) == 1532 and len(set(nets.values())) == 367
    with (BOARDS / "B-MIX/Stack.csv").open() as stream:
        stack = {
            (row[side], row["Pin"]): row["Net"]
            for row in csv.DictReader(stream)
            for side in ("Face", "Engine")
        }
    assert len(stack) == 144
    for folder in ("B-MIX", "B-MIX-P2", "B-MIX-P3", "B-MIX-P4"):
        if folder == "B-MIX-P4":
            # Independent R2 wire list. Check the actual pads, including return contacts.
            for refs, swaps in [
                (("J709", "J711"), {34: "BUS_L", 35: "GND", 36: "BUS_R"}),
                (("J710", "J712"), {31: "GND", 32: "+12A", 34: "-12A", 35: "GND"}),
            ]:
                for ref in refs:
                    for number, net in swaps.items():
                        stack[ref, str(number)] = net
        seen = {}
        pads = {}
        for name in ("Face", "Engine"):
            board = p.LoadBoard(str(BOARDS / folder / name / (name + ".kicad_pcb")))
            for fp in board.GetFootprints():
                ref = fp.GetReference()
                if ref in TEST_NETS:
                    assert folder == "B-MIX-P4" and ("Face", "Engine")[side(ref)] == name
                if ref == "MH1" and folder != "B-MIX":
                    assert all(not a.GetNetname() for a in fp.Pads())
                    continue
                assert ref not in seen
                lib = fp.GetFPID()
                seen[ref] = (
                    fp.GetValue(),
                    str(lib.GetLibNickname()) + ":" + str(lib.GetLibItemName()),
                )
                for pad in fp.Pads():
                    if not pad.GetNumber():
                        assert not pad.GetNetname()
                        continue
                    key = ref, pad.GetNumber()
                    assert key not in pads
                    pads[key] = pad.GetNetname()
        if folder == "B-MIX-P4":
            for ref, net in TEST_NETS.items():
                assert pads.pop((ref, "1")) == net
                size = "1.0" if ref == "TP6" else "1.5"
                assert seen.pop(ref) == (net.split("/")[-1], f"MixerLocal:TestPad_{size}mm")
        assert seen.keys() == parts.keys() | STACK
        for ref, part in parts.items():
            assert seen[ref] == part, (folder, ref, seen[ref], part)
        expected = {**nets, **stack}
        assert pads.keys() == expected.keys(), pads.keys() ^ expected.keys()
        for key, net in expected.items():
            assert pads[key] == net, (folder, key, pads[key], net)
        print(
            folder,
            len(parts),
            "components,",
            len(nets),
            "schematic pins,",
            len(stack),
            "stack pins",
            len(TEST_NETS) if folder == "B-MIX-P4" else 0,
            "additional probe pads",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path, help="KiCad XML netlist of f6d910d including Stack")
    compare(parser.parse_args().xml)
