"""Run native KiCad schematic parity on one physical half of the B:MIX stack."""

import json
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from layout import NAMES, P4, TEST_NETS, legacy_project, read
from projects import footprints


def project(folder, name, xml):
    """Keep the original sheets, wires, pin numbers and values in a temporary project.
    Only the components of the other half get on_board=no. KiCad uses a pin's
    reference to name an unlabeled net. Preserve the parent name with a label
    when that pin is on the other PCB. Never derive names from the PCB.
    """
    parts, pins, groups = read(xml)
    active = groups[NAMES.index(name)]
    expected = {ref for ref in active if ref not in {"J709", "J710", "J711", "J712"}}
    assigned = set()
    # These resistors terminate the anonymous nets whose naming pin is off-board.
    if name == "Face":
        anchors = {f"R{i}{j}": "2" for i in range(1, 7) for j in (23, 24)}
    else:
        anchors = {f"R{n}": "2" for n in (731, 739, 757, 762)}
        if not P4:
            anchors.update(R746="1", R749="1")

    def adapt(line, channel):
        if not line.startswith("(symbol (lib_id "):
            return line
        refs = re.findall(r'\(reference "([^"]+)"', line)
        if not refs or refs[0].startswith("#"):
            return line
        ref = refs[channel - 1] if channel else refs[0]
        assert (ref in parts or (not P4 and ref in TEST_NETS)) and "(on_board yes)" in line, ref
        if ref not in active:
            return line.replace("(on_board yes)", "(on_board no)")
        assigned.add(ref)
        if ref not in anchors:
            return line
        pin = anchors.pop(ref)
        net = pins[ref][pin]
        assert net.startswith("Net-(")
        # Generated A2:R pin 2 is 200 mil right, A2:RV pin 1 is 200 mil above.
        match = re.match(r'\(symbol \(lib_id "A2:(RV?)"\) \(at ([\d.]+) ([\d.]+) 0\)', line)
        assert match and (match[1], pin) in {("R", "2"), ("RV", "1")}, ref
        x, y = float(match[2]), float(match[3])
        if pin == "2":
            x += 5.08
        else:
            y -= 5.08
        return (
            line
            + f'\n(global_label "{net}" (shape bidirectional)(at {x:.5f} {y:.5f} 0)(effects (font (size 1 1)) (justify left))(uuid "{uuid.uuid4()}"))'
        )

    # Each channel has different auto-names. Give its existing instance a
    # private copy of the shared sheet for this check only.
    for source in legacy_project(xml.parent).glob("*.kicad_sch"):
        for channel in range(1, 7) if source.stem == "Channel" else [0]:
            filename = f"Channel_{channel}.kicad_sch" if channel else source.name
            lines = []
            for line in source.read_text().splitlines():
                if line.startswith("(sheet ") and '"Channel.kicad_sch"' in line:
                    instance = re.search(r'"Sheetname" "(Channel_\d)"', line)[1]
                    line = line.replace("Channel.kicad_sch", instance + ".kicad_sch")
                lines.append(adapt(line, channel))
            (folder / filename).write_text("\n".join(lines) + "\n")
    assert not anchors and assigned == expected, (anchors, expected - assigned)
    return len(expected)


def check(board, xml):
    name = board.stem
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
            shutil.copyfile(board.with_suffix(ext), folder / ("B-MIX" + ext))
        parent = legacy_project(xml.parent)
        shutil.copyfile(parent / "sym-lib-table", folder / "sym-lib-table")
        for path in ["fp-lib-table", "MixerLocal.pretty", "Process.pretty"]:
            src = board.parent / path
            if src.is_dir():
                shutil.copytree(src, folder / path)
            elif src.is_file():
                shutil.copyfile(src, folder / path)
        if not (folder / "fp-lib-table").exists():
            footprints(folder)
        shutil.copyfile(parent / "A2.kicad_sym", folder / "A2.kicad_sym")
        count = project(folder, name, xml)
        report = folder / "drc.json"
        result = subprocess.run(
            [
                "kicad-cli",
                "pcb",
                "drc",
                "--exit-code-violations",
                "--refill-zones",
                "--all-track-errors",
                "--schematic-parity",
                "--format",
                "json",
                "-o",
                report,
                folder / "B-MIX.kicad_pcb",
            ],
            check=False,
        )
        data = json.loads(report.read_text())
        for key in ["violations", "unconnected_items", "schematic_parity"]:
            assert not data[key], (board, key, len(data[key]), data[key][:3])
        result.check_returncode()
        return data, {"schematic_components": count, "schematic_parity_issues": 0}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", nargs="+", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        xml = Path(td) / "parent.xml"
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                xml,
                legacy_project(xml.parent) / "B-MIX.kicad_sch",
            ],
            check=True,
        )
        for board in args.boards:
            if ("B-MIX-P4" in board.resolve().parts) != P4:
                parser.error("Use BMIX_ECONOMIC=P4 for P4 only")
            _, report = check(board, xml)
            print(board, report)
