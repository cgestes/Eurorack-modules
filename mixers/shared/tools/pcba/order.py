"""Generate JLCPCB review files from the exact boards that passed the checks."""

import csv
import json
import math
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from carrier import FIDS, HOLES, OUT, REV, SINGLE, SOURCE, STATIONS, WIDTH, H, M, bites
from drawing import draw
from pricing import ECONOMIC, PARTS, report
from verify import sha, verify
from projects import historical_job, uploads

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stack"))
import parity


def run(*args):
    subprocess.run(["kicad-cli", "pcb", *map(str, args)], check=True)


def write(file, headers, rows):
    with file.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def supplier_positions(parts, catalog=PARTS):
    """Fit the numbered JLC lands in a right-handed view of the populated side."""
    # Original templates from 75894f0. New supplier package UUIDs identify
    # the JLCPCB viewer footprints, with centres in mm and Y pointing up.
    templates = json.loads(Path(__file__).with_name("jlc-pads.json").read_text())
    rows, changes, errors = [], [], {}
    for r in parts:
        ref = r["ref"]
        sku = catalog[r["value"]]["JLCPCB Part #"]
        sign = -1 if r["side"] == "Bottom" else 1
        pads = {n: (sign * (M + x), H - y) for n, x, y, *_ in r["pads"] if n}
        assert len(pads) == r["joints"], ref
        if sku in templates:
            template = templates[sku]
            mapping = template.get("kicad_pads", {})
            lands = {mapping.get(n, n): xy for n, xy in template["pads"].items()}
            assert len(lands) == len(template["pads"]), (ref, sku)
            assert pads.keys() == lands.keys(), (ref, sku)
            trials = []
            for angle, turn in enumerate((1, 1j, -1, -1j)):
                offsets = [complex(*pads[n]) - turn * complex(*lands[n]) for n in lands]
                centre = sum(offsets) / len(offsets)
                worst = max(abs(offset - centre) for offset in offsets)
                trials.append((worst, angle * 90, centre.real, centre.imag))
            error, angle, x, y = min(trials)
            assert error < 0.5, (ref, sku, error)
            errors[sku] = max(errors.get(sku, 0), round(error, 4))
            if angle != r["rot"]:
                changes.append(ref)
        else:
            assert pads.keys() == {"1", "2"} and ref.startswith(("R", "C", "FB")), ref
            assert not r["foot"].startswith("CP_"), ref
            (a, b), (c, d) = pads["1"], pads["2"]
            angle = round(math.degrees(math.atan2(d - b, c - a))) % 180
            x, y = (a + c) / 2, (b + d) / 2
        rows.append([ref, f"{sign * x:.5f}", f"{y:.5f}", r["side"], angle])
    return rows, {"angle_corrections": changes, "worst_pad_fit_mm": errors}


def hand_note(r):
    ref = r["ref"]
    if ref in ("J709", "J710", "J711", "J712"):
        part = "SSQ-136-01-G-S" if ref in ("J709", "J710") else "TSW-136-07-G-S"
        return f"Samtec {part} / 11.05 mm nominal mated gap / P4 R3 pair only"
    if r["value"] == "SSI2164":
        return "Fit first on Engine under magnification"
    if r["value"] in ("RED", "GREEN"):
        return "Fit after J709 and J710 and before panel hardware"
    return ""


def placement(folder, parts, catalog=PARTS):
    folder.mkdir(exist_ok=True, parents=True)
    by_sku = defaultdict(list)
    for r in parts:
        by_sku[r["value"]].append(r["ref"])
    write(
        folder / "BOM.csv",
        ["Comment", "Designator", "Footprint", "JLCPCB Part #"],
        [
            [
                value,
                ",".join(refs),
                catalog[value]["Footprint"],
                catalog[value]["JLCPCB Part #"],
            ]
            for value, refs in sorted(by_sku.items())
        ],
    )
    audit = {}
    if REV == "P4":
        positions, audit = supplier_positions(parts, catalog)
    else:
        positions = [
            [r["ref"], f"{r['x']:.5f}", f"{r['y']:.5f}", r["side"], f"{r['rot']:.0f}"]
            for r in parts
        ]
    write(
        folder / "CPL.csv",
        ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"],
        positions,
    )
    bom = list(csv.DictReader((folder / "BOM.csv").read_text().splitlines()))
    cpl = list(csv.DictReader((folder / "CPL.csv").read_text().splitlines()))
    refs = Counter(ref for row in bom for ref in row["Designator"].split(","))
    assert refs == Counter(row["Designator"] for row in cpl) == Counter(row["ref"] for row in parts)
    assert len(refs) == len(parts)
    assert len({r["JLCPCB Part #"] for r in bom}) == len(bom)
    return {
        **audit,
        "placements": len(parts),
        "unique_parts": len(bom),
        "joints": sum(r["joints"] for r in parts),
    }


def units(x, y):
    return round((M + x) * 1e6), round((H - y) * 1e6)


def check_plots(folder, name, parts):
    # Reconcile every machine-placed component's copper flash on its actual side.
    count = 0
    for side, cu, mask in [("Top", "gtl", "gts"), ("Bottom", "gbl", "gbs")]:
        for layer, dia in [(cu, 1.0), (mask, 2.0)]:
            data = next(folder.glob("*." + layer)).read_text()
            assert "%FSLAX46Y46*%" in data
            apertures = dict(re.findall(r"%ADD(\d+)C,([.\d]+)\*%", data))
            points = {}
            for line in data.splitlines():
                setting = re.fullmatch(r"D(\d+)\*", line)
                if setting:
                    ap = setting[1]
                site = re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line)
                if site:
                    points[(int(site[1]), int(site[2]))] = ap
            for fid in FIDS:
                assert float(apertures[points[units(*fid)]]) == dia
            if REV == "P4" and side == "Top":
                with (SOURCE / "Test-points.csv").open() as stream:
                    probes = [r for r in csv.DictReader(stream) if r["Board"] == name]
                assert len(probes) == (2 if name == "Face" else 20)
                for r in probes:
                    pt = units(float(r["X from left mm"]), float(r["Y from top mm"]))
                    assert float(apertures[points[pt]]) == float(r["Diameter mm"]), (layer, r)
            if layer == cu:
                for r in parts:
                    if r["side"] == side:
                        for k, x, y, *_ in r["pads"]:
                            assert units(x, y) in points, (name, r["ref"], k, x, y)
                            count += 1
    assert count == sum(r["joints"] for r in parts)
    drill = next(folder.glob("*-NPTH.drl")).read_text().splitlines()
    tools = {}
    actual = defaultdict(set)
    for row in drill:
        if m := re.fullmatch(r"T(\d+)C([.\d]+)", row):
            tools[m[1]] = float(m[2])
        if m := re.fullmatch(r"T(\d+)", row):
            tool = tools[m[1]]
        if m := re.fullmatch(r"X([.\d]+)Y([.\d]+)", row):
            actual[tool].add((round(float(m[1]) * 1e6), round(float(m[2]) * 1e6)))
    assert actual[1.152] == {units(*q) for q in HOLES}
    assert actual[0.6] == {units(*q) for q in bites(name)}
    outline = next(folder.glob("*.gm1")).read_text()
    coords = [(int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)", outline)]
    assert {min(coords), max(coords)} == {(0, 0), (round(WIDTH * 1e6), round(H * 1e6))}
    return count


def stencil(work, name, file, plots, parts):
    """Plot only the selected machine side. Keep the saved library footprints intact."""
    side, extension = ("B", ".gbp") if name == "Face" else ("F", ".gtp")

    # Front LEDs are on the other side. The three SSI2164s share the factory side.
    def omit(match):
        fp = match.group(0)
        if '(property "Value" "SSI2164"' in fp:
            assert fp.count(' "F.Paste"') == 16
            return fp.replace(' "F.Paste"', "")
        return fp

    temporary = work / file.name
    temporary.write_text(re.sub(r"(?ms)^\t\(footprint .*?^\t\)\n", omit, file.read_text()))
    run(
        "export",
        "gerbers",
        "--use-drill-file-origin",
        "--layers",
        side + ".Paste",
        "-o",
        str(plots) + "/",
        temporary,
    )
    data = next(plots.glob("*" + extension)).read_text()
    actual = Counter()
    ref = None
    for line in data.splitlines():
        if line == "%TD*%":
            ref = None
        if tag := re.fullmatch(r"%TO.C,([^*]+)\*%", line):
            ref = tag[1]
        if site := re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line):
            actual[ref, (int(site[1]), int(site[2]))] += 1
    expected = Counter((r["ref"], units(x, y)) for r in parts for x, y in r["paste"])
    assert actual == expected and {ref for ref, _ in actual} == {r["ref"] for r in parts}
    return extension


def plot(work, name, file, folder, parts):
    plots = work / "Gerbers"
    plots.mkdir()
    inner = ",In1.Cu,In2.Cu" if name == "Engine" else ""
    layers = f"F.Cu{inner},B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    run(
        "export",
        "gerbers",
        "--use-drill-file-origin",
        "--layers",
        layers,
        "-o",
        str(plots) + "/",
        file,
    )
    run(
        "export",
        "drill",
        "--excellon-separate-th",
        "--drill-origin",
        "plot",
        "--excellon-units",
        "mm",
        "-o",
        str(plots) + "/",
        file,
    )
    n = check_plots(plots, name, parts)
    paste = stencil(work, name, file, plots, parts) if SINGLE else None
    files = sorted(f for f in plots.iterdir() if f.suffix != ".gbrjob")
    extensions = [
        ".gtl",
        ".gbl",
        ".gts",
        ".gbs",
        ".gto",
        ".gbo",
        ".gm1",
        ".drl",
        ".drl",
    ] + ([".g1", ".g2"] if inner else [])
    if paste:
        extensions.append(paste)
    assert Counter(f.suffix for f in files) == Counter(extensions)
    assert all(f.stat().st_size > 100 for f in files)
    target = folder / (f"{name}-{REV}-Gerbers.zip")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
    return n


def main():
    boards = {}
    audit = {}
    manual = []
    for name in STATIONS:
        file = OUT / name / (name + ".kicad_pcb")
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            pos = work / "native.csv"
            xml = work / "mix.xml"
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
                    parity.legacy_project(work) / "B-MIX.kicad_sch",
                ],
                check=True,
            )
            drc, parity_report = parity.check(file, xml)
            run(
                "export",
                "pos",
                "--format",
                "csv",
                "--units",
                "mm",
                "--smd-only",
                "--use-drill-file-origin",
                "-o",
                pos,
                file,
            )
            parts, checks = verify(name, pos, drc)
            checks.update(parity_report)
            assert all(row["gap_mm"] >= row["target_mm"] for row in checks["clearances"].values())
            draw(name, parts)
            auto = boards[name] = [r for r in parts if r["auto"]]
            folder = historical_job(REV, name)
            for tier in ["Economic"] if SINGLE else ["Standard", "Economic"]:
                entries = [r for r in auto if tier == "Standard" or r["side"] == ECONOMIC[name]]
                checks[tier] = placement(folder / tier, entries)
            for r in parts:
                if r["auto"] and r["side"] == ECONOMIC[name]:
                    continue
                manual.append(
                    [
                        name,
                        "Economic" if SINGLE else "Economic only" if r["auto"] else "Both tiers",
                        r["ref"],
                        r["value"],
                        r["foot"],
                        r["side"],
                        r["x"],
                        r["y"],
                        r["rot"],
                        PARTS.get(r["value"], {}).get("JLCPCB Part #", ""),
                        *([hand_note(r)] if REV == "P4" else []),
                    ]
                )
            assert sha(file) == checks["board_sha256"]
            checks["confirmed_smt_pad_flashes"] = plot(work, name, file, folder, auto)
            if SINGLE:
                checks["confirmed_paste_apertures"] = sum(len(r["paste"]) for r in auto)
            uploads.publish(folder / f"{name}-{REV}-Gerbers.zip", folder)
            checks["order_files_sha256"] = {
                str(path.relative_to(folder)): sha(path)
                for path in sorted(folder.rglob("*"))
                if path.is_file() and path.suffix in (".csv", ".zip")
            }
            audit[name] = checks
    assert {r["value"] for entries in boards.values() for r in entries} == set(PARTS) - (
        {"GREEN", "RED"} if SINGLE else set()
    )
    write(
        OUT / "Hand-fit.csv",
        [
            "Board",
            "Required for",
            "Reference",
            "Value",
            "Footprint",
            "Side",
            "Mid X mm",
            "Mid Y mm",
            "Rotation",
            "JLCPCB Part #",
            *(["Assembly note"] if REV == "P4" else []),
        ],
        manual,
    )
    if SINGLE:
        assert len(manual) == 56
    report(boards)
    (OUT / "Validation.json").write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
