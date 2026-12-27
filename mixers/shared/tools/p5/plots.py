"""Reconcile machine placement and test access with actual Gerber/Excellon features."""

import re
import zipfile
import csv
from collections import Counter, defaultdict
from panel import TOOLING, FIDS, HOLES, LEFT, SIZE, SHEET, STATIONS, TOP_TABS, H, W, bites
from boards5 import OUT, p
from order import run, stencil, units
from check_economic import check_slots
from check_tabs import check_tabs
from projects import set_job, uploads


def site(x, y):
    return round(x * 1e6), round((H - y) * 1e6)


def gerbers(plots, parts, panel, probe_count=20):
    probes = list(csv.DictReader((OUT / "Core/Test-points.csv").read_text().splitlines()))
    assert len(probes) == probe_count
    for ext in ("gtl", "gbl", "gts", "gbs"):
        data = next(plots.glob("*." + ext)).read_text()
        assert "%FSLAX46Y46*%" in data
        apertures = dict(re.findall(r"%ADD(\d+)C,([.\d]+)\*%", data))
        points = {}
        for line in data.splitlines():
            setting = re.fullmatch(r"D(\d+)\*", line)
            if setting:
                ap = setting[1]
            flash = re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line)
            if flash:
                points[int(flash[1]), int(flash[2])] = ap
        if ext == "gtl":
            for r in parts:
                for k, x, y, *_ in r["pads"]:
                    assert units(x, y) in points, (r["ref"], k, x, y)
        if ext == "gbs":
            # Every rear opening must be a pad or a tooling feature. Reject
            # unexpected exposed vias as well as missing probe openings.
            mask = {
                site(a.GetPosition().x / 1e6 - SHEET[0], a.GetPosition().y / 1e6 - SHEET[1])
                for a in panel.GetPads()
                if a.IsOnLayer(p.B_Mask)
            }
            assert not re.search(r"^G36|D0[12]\*", data, re.M)
            assert points.keys() == mask, (
                list(mask - points.keys())[:3],
                list(points.keys() - mask)[:3],
            )
        if ext[1] == "t":
            for q in FIDS:
                assert float(apertures[points[site(*q)]]) == (1 if ext == "gtl" else 2)
        for row in probes:
            name = row["Board"]
            assert name == "Engine" and row["Side"] == "Bottom"
            if ext[1] != "b":
                continue
            u = float(row["X from left mm"])
            pt = site(LEFT[name] + u, float(row["Y from top mm"]))
            assert float(apertures[points[pt]]) == float(row["Diameter mm"]), (
                row["Reference"],
                ext,
            )
    edge = next(plots.glob("*.gm1")).read_text()
    coords = [(int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)", edge)]
    assert {min(coords), max(coords)} == {(0, 0), site(SIZE[0], H - SIZE[1])}


def drills(plots, manual, slots=59):
    # RV701 has symmetric horizontal tabs. Reflection preserves the pair.
    # Reverse X for the left panel half before evaluating G85 centres and cutter travel.
    drill = next(plots.glob("*-PTH.drl")).read_text()
    transformed = [
        {
            **r,
            "Mid X mm": LEFT["Face"] + W - float(r["X from left mm"]),
            "Mid Y mm": H - float(r["Y from top mm"]),
        }
        for r in manual
        if r["Board"] == "Face"
    ]
    check_slots(drill, "Face", transformed, slots)
    raw = next(plots.glob("*-NPTH.drl")).read_text()
    tools = {t: float(d) for t, d in re.findall(r"^(T\d+)C([\d.]+)$", raw, re.M)}
    actual = defaultdict(set)
    for line in raw.splitlines():
        if line in tools:
            tool = tools[line]
        m = re.fullmatch(r"X([.\d]+)Y([.\d]+)", line)
        if m:
            actual[tool].add(tuple(round(float(i) * 1e6) for i in m.groups()))
    assert actual[TOOLING] == {site(*q) for q in HOLES}
    assert actual[0.6] == {site(*q) for q in bites()}
    assert 2.2 not in actual
    return dict(
        plated=len(re.findall(r"^X", drill, re.M)),
        unplated=len(re.findall(r"^X", raw, re.M)),
        slots=slots,
        tooling=3,
        mouse_bites=len(actual[0.6]),
    )


def plot(work, auto, manual, stats, product="B-MIX-P5.1", probes=20, slots=59, flashes=1296):
    folder = set_job(OUT)
    file = OUT / "Panel/Panel.kicad_pcb"
    plots = work / "Gerbers"
    plots.mkdir()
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
    gerbers(plots, auto, p.LoadBoard(str(file)), probes)
    stats["drills"] = drills(plots, manual, slots)
    assert stencil(work, "Panel", file, plots, auto) == ".gtp"
    stats["paste_flashes"] = sum(len(r["paste"]) for r in auto)
    assert stats["paste_flashes"] == flashes
    files = sorted(f for f in plots.iterdir() if f.suffix != ".gbrjob")
    assert Counter(f.suffix for f in files) == Counter(
        ".gtl .g1 .g2 .gbl .gts .gbs .gto .gbo .gm1 .gtp .drl .drl".split()
    )
    assert all(f.stat().st_size > 100 for f in files)
    target = folder / f"UPLOAD-{folder.name}.zip"
    stale = set(folder.glob("*.zip")) - {target}
    assert not stale, f"Remove obsolete order ZIPs first: {stale}"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        bridges = sum(map(len, STATIONS)) + len(TOP_TABS)
        check_tabs(z, bridges, bridges + len(STATIONS[1]))
    uploads.publish(target, folder)
