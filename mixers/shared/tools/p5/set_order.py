"""One of each Doseur module per Economic panel. Run with KiCad Python."""

import json
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import factory
import panel
import parity5
from boards5 import p, vec
from design import netlist
from factory import panel_xy, read, run, sha, via_rules, write
from order import stencil
from panel import at, rect
from pricing import has_economic_loading_fee
from projects import PRODUCTS

# Each source panel already has the Face flipped. Translate each half, never flip again.
# Digit in factory references, project, left edge of column, finished width (mm).
COLUMNS = [("1", "B-MIX", 7, 49.73), ("2", "B-SEND", 65.73, 70.05), ("3", "B-CV", 144.78, 39.57)]
WIDTH, HEIGHT = 191.35, 229
FIDS = [(3.85, 12), (WIDTH - 3.85, 17), (3.85, HEIGHT - 12)]
HOLES = [(2.5, 5), (WIDTH - 2.5, 5), (WIDTH - 2.5, HEIGHT - 5)]


def reference(digit, ref):
    letters, number = re.fullmatch(r"([A-Z]+)([0-9]+)", ref).groups()
    return letters + digit + number


def offset(column, x):
    """Translation from a source panel in top-left coordinates."""
    _, _, left, width = column
    engine = x > 8 + width
    return (round(left - (9 + width if engine else 7), 6), 119 if engine else 0)


def place(column, src, dest):
    digit = column[0]

    def move(item):
        item.Move(vec(*offset(column, panel_xy(item.GetPosition())[0])))
        dest.Add(item)

    def connect(new, old):
        name = old.GetNetname()
        if not name:
            new.SetNetCode(0)
            return
        assert name.startswith(("F_", "E_"))
        name = digit + "_" + name
        if not dest.FindNet(name):
            dest.Add(p.NETINFO_ITEM(dest, name))
        new.SetNet(dest.FindNet(name))

    for f in src.GetFootprints():
        if f.GetReference() == "MH1":
            continue
        g = p.FOOTPRINT(f)
        g.SetParent(dest)
        # Assembly references are unique. Preserve the printed local legend for repairs.
        r = f.Reference()
        if r.IsVisible():
            label = p.PCB_TEXT(dest)
            label.SetAttributes(r.GetAttributes())
            label.SetText(f.GetReference())
            label.SetTextAngle(r.GetDrawRotation())
            label.SetPosition(r.GetPosition())
            label.SetLayer(r.GetLayer())
            move(label)
            g.Reference().SetVisible(False)
        g.SetReference(reference(digit, f.GetReference()))
        for old, new in zip(f.Pads(), g.Pads()):
            assert old.GetNumber() == new.GetNumber()
            connect(new, old)
        move(g)
    for objects in (src.GetTracks(), src.Zones(), src.GetDrawings()):
        for old in objects:
            if old.GetLayer() == p.Edge_Cuts:
                continue
            new = p.ZONE(old) if isinstance(old, p.ZONE) else old.Duplicate()
            new.SetParent(dest)
            if not isinstance(old, p.PCB_TEXT):
                connect(new, old)
            move(new)


def frame(dest, folder, sources):
    # Four continuous 5 mm rails tied together by a central crossbar. Each
    # finished edge retains its original three tabs, holes and 2 mm routed gap.
    solid = rect(0, 112, WIDTH, 117)
    for x in [c[2] - 7 for c in COLUMNS] + [WIDTH - 5]:
        solid.BooleanAdd(rect(x, 0, x + 5, HEIGHT))
    bites = []
    for c, src in zip(COLUMNS, sources):
        left, width = c[2:]
        for y in (0, 119):
            solid.BooleanAdd(rect(left, y, left + width, y + 110))
        for a in src.FindFootprintByReference("MH1").Pads():
            if a.GetDrillSize().x == p.FromMM(0.6):
                x, y = panel_xy(a.GetPosition())
                dx, dy = offset(c, x)
                bites.append((round(x + dx, 5), round(y + dy, 5)))
        for dy in (0, 119):
            for edge, start in ((left, left - 2), (left + width, left + width)):
                ys = sorted(y for x, y in bites if abs(edge - x) <= 0.51 and dy <= y <= dy + 110)
                assert len(ys) == 15
                for y in ys[2::5]:
                    solid.BooleanAdd(rect(start - 0.01, y - 2.3, start + 2.01, y + 2.3))
    assert len(set(bites)) == 180
    panel.add_outline(dest, solid)
    dest.Add(panel.process_footprint(folder, fids=FIDS, holes=HOLES, perforations=bites))


def fixture(work, sources):
    """Native parity against the three production schematics, isolated per half."""
    parts, pins, fields = {}, {}, {}
    for (digit, project, _, width), src in zip(COLUMNS, sources):
        sch = PRODUCTS[project] / "Schematic" / (project + ".kicad_sch")
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "erc",
                "--exit-code-violations",
                "-o",
                str(work / (project + ".erc")),
                str(sch),
            ],
            check=True,
        )
        xml = work / (project + ".xml")
        local, nets = netlist(sch, xml)
        parts.update({reference(digit, r): pair for r, pair in local.items()})
        for comp in ET.parse(xml).findall(".//components/comp"):
            fields[reference(digit, comp.get("ref"))] = comp.findtext("datasheet") or ""
        halves = {
            f.GetReference(): "F_" if panel_xy(f.GetPosition())[0] < 8 + width else "E_"
            for f in src.GetFootprints()
            if f.GetReference() != "MH1"
        }
        assert halves.keys() == local.keys()
        for (ref, pin), name in nets.items():
            pins[reference(digit, ref), pin] = digit + "_" + halves[ref] + name.replace("/", "__")
    folder = work / "B-MIX"
    parity5.split(folder, parts, pins, fields)
    file = folder / "B-MIX.kicad_pcb"
    assert netlist(file.with_suffix(".kicad_sch"), work / "check.xml") == (parts, pins)
    return file, len(parts), len(pins)


def build(work, sources):
    file, count, pins = fixture(work, sources)
    original = PRODUCTS["B-MIX"] / "Panel/Panel.kicad_pcb"
    config = json.loads(original.with_suffix(".kicad_pro").read_text())
    config["meta"]["filename"] = file.with_suffix(".kicad_pro").name
    nets = config["net_settings"]
    nets["netclass_patterns"] = [
        dict(row, pattern=c[0] + "_" + row["pattern"])
        for row in nets["netclass_patterns"]
        for c in COLUMNS
    ]
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    b.GetDesignSettings().SetAuxOrigin(at(0, HEIGHT))
    for c, src in zip(COLUMNS, sources):
        place(c, src, b)
    frame(b, file.parent, sources)
    p.SaveBoard(str(file), b)
    file.with_suffix(".kicad_pro").write_text(json.dumps(config, indent=2) + "\n")
    file.with_suffix(".kicad_dru").write_bytes(original.with_suffix(".kicad_dru").read_bytes())
    report = work / "drc.json"
    run(
        "drc",
        "--all-track-errors",
        "--refill-zones",
        "--save-board",
        "--schematic-parity",
        "--severity-all",
        "--exit-code-violations",
        "--format",
        "json",
        "-o",
        report,
        file,
    )
    data = json.loads(report.read_text())
    issues = {k: len(data[k]) for k in ("violations", "unconnected_items", "schematic_parity")}
    assert not any(issues.values()), issues
    return file, dict(issues, parts=count, pins=pins, erc=0)


def source_panels():
    sources, hashes = [], {}
    for _, project, *_ in COLUMNS:
        root = PRODUCTS[project]
        data = json.loads((root / "Validation.json").read_text())
        panel_info = (data.get("checks") or data["boards"])["Panel"]
        assert not any(
            panel_info[k] for k in ("violations", "unconnected_items", "schematic_parity")
        )
        files = data.get("orders") or data["order"]["files"]
        file = root / "Panel/Panel.kicad_pcb"
        assert sha(file) == panel_info["sha256"]
        for name, digest in files.items():
            assert sha(root / "Order" / name) == digest
        hashes[root.name] = dict(files, panel=sha(file), catalog=sha(root / "Catalog.csv"))
        sources.append(p.LoadBoard(str(file)))
    return sources, hashes


def translated(c, src):
    """Expected geometry from the released panels, including local net names."""

    def point(q):
        dx, dy = offset(c, q[0])
        return round(q[0] + dx, 6), round(q[1] + dy, 6)

    def net(name):
        return c[0] + "_" + name if name else ""

    for kind, *a in factory.geometry(src, "Panel"):
        if kind == "part":
            a[0], a[2] = reference(c[0], a[0]), point(a[2])
        elif kind == "pad":
            a[0], a[2], a[3] = reference(c[0], a[0]), net(a[2]), point(a[3])
        elif kind == "trace":
            a[0], a[2], a[3] = net(a[0]), point(a[2]), point(a[3])
        elif kind == "via":
            a[0], a[1] = net(a[0]), point(a[1])
        else:
            assert kind == "zone"
            a[0], a[2] = net(a[0]), tuple(sorted(map(point, a[2])))
        yield (kind, *a)


def assembly(work, folder, file, board, stats):
    """One BOM row per supplier code. Cross-check all supplier offsets and rotations."""
    from order import supplier_positions

    by_code, catalog, expected, refs = defaultdict(list), {}, {}, {}
    for c in COLUMNS:
        digit, project, _, _ = c
        root = PRODUCTS[project]
        parts = {r["JLCPCB Part #"]: r for r in read(root / "Catalog.csv")}
        for r in read(root / "Order/BOM.csv"):
            code = r["JLCPCB Part #"]
            part = parts[code]
            assert part["Footprint"] == r["Footprint"] and part["Value"] == r["Comment"]
            first = catalog.setdefault(code, part)
            assert all(first[k] == part[k] for k in ("MPN", "Tier", "Footprint"))
            for local in r["Designator"].split(","):
                ref = reference(digit, local)
                assert ref not in refs
                by_code[code].append(ref)
                refs[ref] = code
        for r in read(root / "Order/CPL.csv"):
            ref = reference(digit, r["Designator"])
            x, y = float(r["Mid X"]), float(r["Mid Y"])
            dx, dy = offset(c, x)
            assert ref not in expected and r["Layer"] == "Top"
            expected[ref] = [
                f"{x + dx:.5f}",
                f"{y + HEIGHT - 110 - dy:.5f}",
                "Top",
                int(r["Rotation"]),
            ]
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
        work / "native.csv",
        file,
    )
    native = {r["Ref"]: r for r in read(work / "native.csv") if r["Side"] == "top"}
    assert refs.keys() == expected.keys() == native.keys() and len(refs) == 969
    assert len(catalog) == 49

    # The shared fitter and stencil use a 110 mm high carrier with a left margin.
    def local(q):
        x, y = panel_xy(q)
        return x - factory.M, y - (HEIGHT - 110)

    auto = []
    for ref, code in sorted(refs.items()):
        f = board.FindFootprintByReference(ref)
        assert not f.IsFlipped() and native[ref]["Side"] == "top"
        assert native[ref]["Package"] == catalog[code]["Footprint"]
        pads = [(a.GetNumber(), *local(a.GetPosition())) for a in f.Pads() if a.GetNumber()]
        paste = [local(a.GetPosition()) for a in f.Pads() if a.IsOnLayer(p.F_Paste)]
        auto.append(
            dict(
                ref=ref,
                value=code,
                side="Top",
                foot=native[ref]["Package"],
                joints=len(pads),
                pads=pads,
                paste=paste,
                rot=f.GetOrientationDegrees() % 360,
            )
        )
    positions, audit = supplier_positions(auto, catalog)
    assert {ref: values for ref, *values in positions} == expected
    write(folder / "CPL.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], positions)
    names = {"C7209894": "2k2 125mW", "C25879": "2k2 62.5mW"}
    rows = sorted(
        [names.get(code, r["Value"]), ",".join(sorted(by_code[code])), r["Footprint"], code]
        for code, r in catalog.items()
    )
    assert len({r[0] for r in rows}) == len(rows)
    write(folder / "BOM.csv", ["Comment", "Designator", "Footprint", "JLCPCB Part #"], rows)
    charged = sum(has_economic_loading_fee(r["Tier"]) for r in catalog.values())
    assert charged == 23
    stats["assembly"] = dict(
        audit,
        placements=len(positions),
        unique_parts=len(rows),
        paid_loads=charged,
        joints=sum(r["joints"] for r in auto),
    )
    assert stats["assembly"]["joints"] == 2403
    return auto


def fabrication(work, folder, file, auto, stats):
    plots = work / "Gerbers"
    plots.mkdir(exist_ok=True)
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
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
    assert stencil(work, "Panel", file, plots, auto) == ".gtp"
    stats["paste_flashes"] = sum(len(r["paste"]) for r in auto)
    assert stats["paste_flashes"] == 2412
    files = sorted(f for f in plots.iterdir() if f.suffix != ".gbrjob")
    assert Counter(f.suffix for f in files) == Counter(
        ".gtl .g1 .g2 .gbl .gts .gbs .gto .gbo .gm1 .gtp .drl .drl".split()
    )
    target = folder / "Doseur-Set-P5-P2-Gerbers.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name.replace("B-MIX", "Doseur-Set"))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        stats["plots"] = verify_plots(z)


def features(archive, suffix):
    """KiCad 4.6 mm plots and metric Excellon. Compare from the lower left in nm."""
    (name,) = [name for name in archive.namelist() if name.endswith(suffix)]
    data = archive.read(name).decode()
    if suffix.endswith("drl"):
        tools = dict(re.findall(r"^(T\d+)C([.\d]+)$", data, re.M))
        for line in data.splitlines():
            if line in tools:
                tool = tools[line]
            if line.startswith("X"):
                pts = re.findall(r"X([.\d]+)Y([.\d]+)", line)
                assert len(pts) == (2 if "G85" in line else 1)
                yield tool, tuple((round(float(x) * 1e6), round(float(y) * 1e6)) for x, y in pts)
        return
    assert "%FSLAX46Y46*%" in data
    apertures = dict(re.findall(r"^%ADD(\d+)(.*)\*%$", data, re.M))
    region = False
    previous = None
    for line in data.splitlines():
        if line in ("G36*", "G37*"):
            region = line == "G36*"
        if m := re.fullmatch(r"D(\d+)\*", line):
            aperture = apertures[m[1]]
        if line.startswith("X"):
            m = re.fullmatch(r"X(-?\d+)Y(-?\d+)(.*D0[123])\*", line)
            assert m, line
            q = int(m[1]), int(m[2])
            if m[3] == "D03":
                yield aperture, (q,)
            elif not region and m[3] != "D02":
                assert previous is not None
                yield (aperture, m[3]), (previous, q)
            previous = q


def verify_plots(archive):
    """All drilled features, flashed lands and legend strokes must match the source orders."""
    out = {}
    for suffix in (
        "-PTH.drl",
        "-NPTH.drl",
        ".gtp",
        ".gts",
        ".gbs",
        ".gtl",
        ".gbl",
        ".g1",
        ".g2",
        ".gto",
        ".gbo",
    ):
        actual = Counter(features(archive, suffix))
        expected = Counter()
        for c in COLUMNS:
            with zipfile.ZipFile(next((PRODUCTS[c[1]] / "Order").glob("*.zip"))) as source:
                for tool, points in features(source, suffix):
                    x = points[0][0] / 1e6
                    if x < 5 or x > 11 + 2 * c[3]:
                        continue  # the individual tooling rails are replaced
                    dx, dy = offset(c, x)
                    pts = tuple(
                        (u + round(dx * 1e6), v + (HEIGHT - 110 - dy) * 10**6) for u, v in points
                    )
                    expected[tool, pts] += 1
        for sites, tool in (
            (HOLES, {"-NPTH.drl": "2.000", ".gts": "C,2.296000", ".gbs": "C,2.296000"}),
            (FIDS, {".gtl": "C,1.000000", ".gts": "C,2.000000"}),
        ):
            if suffix in tool:
                for x, y in sites:
                    expected[tool[suffix], ((round(x * 1e6), round((HEIGHT - y) * 1e6)),)] += 1
        assert actual == expected, (
            suffix,
            (actual - expected).most_common(1),
            (expected - actual).most_common(1),
        )
        out[suffix] = sum(actual.values())
    edges = [points for _, points in features(archive, ".gm1")]
    ends = Counter(q for pair in edges for q in pair)
    assert len(edges) == 196 and set(ends.values()) == {2}
    assert min(ends) == (0, 0) and max(ends) == (round(WIDTH * 1e6), HEIGHT * 10**6)
    for _, _, left, width in COLUMNS:
        for x in (left, left + width):
            for y in (0, 110, 119, HEIGHT):
                assert (round(x * 1e6), y * 10**6) in ends
    out["slots"] = sum(len(ps) == 2 for _, ps in features(archive, "-PTH.drl"))
    assert out["slots"] == 161
    assert Counter(t for t, _ in features(archive, "-NPTH.drl")) == {
        "0.600": 180,
        "2.000": 3,
        "3.000": 33,
    }
    return out


def main(work):
    assert __debug__ and WIDTH <= 250 and HEIGHT <= 250
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise ValueError("Choose an empty build directory")
    sources, hashes = source_panels()
    file, checks = build(work, sources)
    board = p.LoadBoard(str(file))
    holes = via_rules.measure(board)
    assert not holes["offenders"] and holes["vias_in_smd_pads"] == 0
    checks["hole_to_smd_mm"] = holes["tightest_hole_to_smd_pad_mm"]
    expected = Counter(item for c, src in zip(COLUMNS, sources) for item in translated(c, src))
    assert Counter(factory.geometry(board, "Panel")) == expected
    checks["geometry"] = Counter(item[0] for item in expected.elements())
    stats = dict(inputs=hashes, dimensions_mm=[WIDTH, HEIGHT], designs=6, checks=checks)
    folder = work / "Set/Order"
    folder.mkdir(parents=True)
    auto = assembly(work, folder, file, board, stats)
    fabrication(work, folder, file, auto, stats)
    stats["orders"] = {f.name: sha(f) for f in folder.iterdir()}
    (folder.parent / "Validation.json").write_text(
        json.dumps(stats, indent=2, sort_keys=True) + "\n"
    )
    print("PASS", stats["orders"])


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run with KiCad Python and an empty build directory, assertions enabled")
    main(Path(sys.argv[1]).resolve())
