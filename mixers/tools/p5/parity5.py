"""Independent native KiCad checks, including a split-net schematic for the panel."""

import csv
import xml.etree.ElementTree as ET
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from design import Board, OUT, P4, SCH, g, netlist, pin, rect, reg, verify


def allocation():
    # PH_L and PH_R use the Face jack. Only Engine probes remain.
    result = {}
    for stem in ("Assembly", "Test-points"):
        for row in csv.DictReader((P4 / "Core" / (stem + ".csv")).read_text().splitlines()):
            ref = row["Reference"]
            assert ref not in result
            result[ref] = row["Board"]
    assert len(result) == 598
    for ref in ("TP9", "TP10"):
        assert result.pop(ref) == "Face"
    return result


def single(folder, name, active):
    # Keep the actual hierarchy. Only the parts on the other PCB leave the board.
    # Channel.kicad_sch is shared. Expand its instances before setting on_board.
    assigned = set()

    def adapt(line, channel):
        if line.startswith("(sheet ") and '"Channel.kicad_sch"' in line:
            instance = re.search(r'"Sheetname" "(Channel_\d)"', line)[1]
            return line.replace("Channel.kicad_sch", instance + ".kicad_sch")
        if not line.startswith("(symbol (lib_id "):
            return line
        refs = re.findall(r'\(reference "([^"]+)"', line)
        if not refs or refs[0].startswith("#"):
            return line
        ref = refs[channel - 1] if channel else refs[0]
        if ref not in active:
            return line.replace("(on_board yes)", "(on_board no)")
        assigned.add(ref)
        return line

    folder.mkdir()
    for source in SCH.glob("*.kicad_sch"):
        for channel in range(1, 7) if source.stem == "Channel" else [0]:
            filename = f"Channel_{channel}.kicad_sch" if channel else source.name
            (folder / filename).write_text(
                "".join(adapt(line, channel) for line in source.read_text().splitlines(True))
            )
    assert assigned == active, (name, active - assigned)
    for f in ["sym-lib-table", "A2.kicad_sym"]:
        shutil.copy(SCH / f, folder)


def split(folder, parts, pins):
    """Build a temporary parity fixture from the exported design only.

    A single schematic net becomes two electrically isolated nets until headers
    are soldered. Use one numbered passive symbol per package here. The real
    schematic (with all electrical types and units) is the one used for ERC.
    """
    design = Board("B-MIX", "Panel parity", g.INFO)
    page = design.root
    kinds = {}
    fields = {
        c.get("ref"): c.findtext("datasheet") or ""
        for c in ET.parse(folder.parent.parent / "P5.xml").findall(".//components/comp")
    }
    for i, (ref, (value, foot)) in enumerate(sorted(parts.items())):
        x, y = 40 + (i % 60) * 39, 18 + (i // 60) * 150
        nums = tuple(sorted(k for r, k in pins if r == ref))
        assert nums and len(nums) <= 36
        if ref.startswith("TP"):
            assert nums == ("1",)
            page.obj("Probe", x, y, value, ref=ref, fp=foot)
            page.left(x - 3, y, "@" + pins[ref, "1"])
            continue
        key = nums, fields[ref]
        if key not in kinds:
            kind = "Package" + str(len(kinds))
            kinds[key] = kind
            reg(
                kind,
                "X",
                [
                    (
                        rect(-3, -2, 3, len(nums) * 4 - 2),
                        [pin(n, "~", -6, j * 4, leng=3) for j, n in enumerate(nums)],
                    )
                ],
                src=fields[ref],
            )
        page.obj(kinds[key], x, y, value, ref=ref, fp=foot)
        for j, n in enumerate(nums):
            page.left(x - 6, y + j * 4, "@" + pins[ref, n])
    design.save(folder.parent, {})


def check(name, work, parts, pins):
    dest = work / name
    dest.mkdir()
    folder = dest / "B-MIX"
    byref = allocation()
    assert byref.keys() == parts.keys()
    active = {r for r in byref if name == "Panel" or byref[r] == name}
    expected = {
        (r, k): (byref[r][0] + "_" + net.replace("/", "__") if name == "Panel" else net)
        for (r, k), net in pins.items()
        if r in active
    }
    if name == "Panel":
        split(folder, parts, expected)
    else:
        single(folder, name, active)
    src = OUT / name
    for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
        shutil.copyfile(src / (name + ext), folder / ("B-MIX" + ext))
    shutil.copyfile(src / "fp-lib-table", folder / "fp-lib-table")
    for lib in src.glob("*.pretty"):
        shutil.copytree(lib, folder / lib.name, dirs_exist_ok=True)
    file = folder / "B-MIX.kicad_pcb"
    actual, nets = netlist(file.with_suffix(".kicad_sch"), dest / "check.xml")
    # XML includes off-board instances even with on_board=no. Native DRC filters them.
    actual = {r: v for r, v in actual.items() if r in active}
    nets = {k: v for k, v in nets.items() if k[0] in active}
    diff = [(key, net, nets.get(key)) for key, net in expected.items() if nets.get(key) != net]
    assert not diff and nets == expected, (len(diff), diff[:5], len(nets), len(expected))
    assert actual == {r: parts[r] for r in active}
    report = dest / "check.json"
    proc = subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--all-track-errors",
            "--refill-zones",
            "--schematic-parity",
            "--severity-all",
            "--exit-code-violations",
            "--format",
            "json",
            "-o",
            str(report),
            str(file),
        ]
    )
    result = json.loads(report.read_text())
    issues = {k: len(result[k]) for k in ("violations", "unconnected_items", "schematic_parity")}
    print(name, len(active), len(nets), issues, flush=True)
    if proc.returncode:
        for k in issues:
            print(str(result[k][:2])[:630])
        proc.check_returncode()
    assert not any(issues.values())
    return dict(parts=len(active), pins=len(nets), **issues)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        original = verify(w)
        for n in ("Face", "Engine", "Panel"):
            check(n, w, *original)
