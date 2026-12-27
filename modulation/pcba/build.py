"""Replot one-sided PCBA jobs in temporary directories, verify and publish together."""

import argparse
import json
import shutil
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from assembly import HERE, NAMES, PARTS, ROOT, placement, write
from gerbonara import GerberFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM
from tlv7034 import check_outputs

sys.path.insert(0, str(ROOT))
import fabrication as fab

if not __debug__:
    sys.exit("Run with assertions enabled")
OUT = ROOT / "production/boards"
J = ROOT / "modules/rastouille-j/hardware"
H = ROOT / "modules/rastouille/hardware"
JOBS = {"Core": fab.JOBS[0], "Panel": fab.JOBS[1], "J": fab.JOBS[5]}


def geometry(f, ox=0, oy=0, clockwise=False):
    # Compare plotted graphic primitives after translation, including zone
    # outlines, aperture dimensions and clear primitives. Ignore X2 metadata.
    result = Counter()
    for item in GerberFile.open(f).objects:
        assert item.unit == MM
        t = (type(item).__name__, item.polarity_dark)

        def xy(x, y):
            if clockwise:
                x, y = y, -x
            return round(x - ox, 6), round(y - oy, 6)

        if isinstance(item, go.Region):
            result[t, tuple(xy(*p) for p in item.outline)] += 1
        else:
            assert isinstance(item, (go.Flash, go.Line, go.Arc))
            p = (
                xy(item.x, item.y)
                if isinstance(item, go.Flash)
                else (xy(item.x1, item.y1), xy(item.x2, item.y2))
            )
            if isinstance(item, go.Arc):
                centre = (item.cy, -item.cx) if clockwise else (item.cx, item.cy)
                p += (*centre, item.clockwise)
            (x, y), (u, v) = item.aperture.bounding_box(MM)
            bounds = (y, -u, v, -x) if clockwise else (x, y, u, v)
            result[t, p, tuple(round(v, 5) for v in bounds)] += 1
    return result


# Keep the exposed-pad DAC in reflow even if it has to be consigned.
SHORTAGES = {
    "Core": {
        "J6": "C7279911",
        "R46": "C2075482",
        "R49": "C2075482",
        "R52": "C2075482",
        "R55": "C2075482",
    },
    "Panel": {
        "U106": "C2864745",
        "U107": "C2864745",
    },
    "J": {"J201": "C7279911"},
}


def export(pcb, work, layers):
    cli = fab.CLI
    plots = work / "plots"
    plots.mkdir()
    films = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts,B.Paste"
    if layers == 4:
        films += ",In1.Cu,In2.Cu"
    fab.run(
        cli,
        "pcb",
        "export",
        "gerbers",
        "-l",
        films,
        "--subtract-soldermask",
        "--use-drill-file-origin",
        "-o",
        str(plots) + "/",
        pcb,
    )
    fab.run(
        cli,
        "pcb",
        "export",
        "drill",
        "--excellon-separate-th",
        "--drill-origin",
        "plot",
        "--excellon-oval-format",
        "route",
        "-o",
        str(plots) + "/",
        pcb,
    )
    return plots


def plot(k, td, out, totals, omit):
    source, stem, w, h, layers, _hp = JOBS[k]
    base = fab.board(ROOT / source)
    src = fab.board(J / "host-68R/Rastouille-Core") if k == "Core" else base
    if k == "Core":
        assert base.read_bytes().replace(b'"330R"', b'"68R"') == src.read_bytes()
    bare = fab.gerbers.build(fab.bare_upload(stem).parent)
    meta = json.loads((ROOT / "uploads.json").read_text())[str(bare.relative_to(ROOT))]
    assert fab.sha(base) == meta["board_sha256"] and fab.sha(bare) == meta["zip_sha256"]
    work = td / k
    work.mkdir()
    out.mkdir()
    cli = fab.CLI
    flags = ["--severity-all", "--exit-code-violations"]
    fab.run(
        cli, "sch", "erc", *flags, "-o", work / "erc", src.with_suffix(".kicad_sch")
    )
    fab.run(
        cli,
        "pcb",
        "drc",
        *flags,
        "--schematic-parity",
        "--refill-zones",
        "-o",
        work / "drc",
        src,
    )
    if k == "Panel":
        xml = work / "controls.xml"
        fab.run(
            cli,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            xml,
            src.with_suffix(".kicad_sch"),
        )
        check_outputs(xml)
    fab.run(fab.KP, Path(fab.__file__), "--native", src, work, layers, 0)
    native = json.loads((work / "native.json").read_text())
    assert (
        native["min_gap"] == meta["min_via_hole_to_smd_mm"]
        and native["vias"] == meta["vias"]
    )
    fab.run(fab.KP, HERE / "native.py", src, work, *omit)
    data = json.loads((work / "geometry.json").read_text())
    assert data["size"] == [w, h]
    info = placement(k, data, out, totals, omit)
    pcb = work / src.name
    shutil.copyfile(src.with_suffix(".kicad_pro"), pcb.with_suffix(".kicad_pro"))
    plots = export(pcb, work, layers)
    ((x, top, right, y),) = native["rectangles"]
    assert abs(right - x - w) < 1e-5 and abs(y - top - h) < 1e-5
    with zipfile.ZipFile(bare) as z:
        names = z.namelist()
        for name in names:
            if name.endswith(".drl"):
                continue
            a = geometry(Path(z.extract(name, work / "ref")), x, -y)
            b = geometry(plots / name)
            assert a == b, (
                k,
                name,
                len(a - b),
                len(b - a),
                str(next(iter(a - b), None))[:160],
                str(next(iter(b - a), None))[:160],
            )
    for kind, holes in native["holes"].items():
        drills = [[a - x, b - y, *rest] for a, b, *rest in holes]
        actual = fab.check_drills(plots / (src.stem + "-" + kind + ".drl"), drills)
        if kind == "PTH":
            slots = [(a, d) for _, _, a, d in actual if a != d]
            assert all(d >= 0.5 and a >= 2 * d for a, d in slots)
            assert len(slots) == {"Core": 0, "Panel": 80, "J": 6}[k]
            info["plated_slots"] = len(slots)
    (paste,) = plots.glob("*.gbp")
    names.append(paste.name)
    expected = Counter(
        tuple(round(v, 5) for v in q["xy"])
        for f in data["parts"].values()
        for q in f["pads"]
        if q["paste"]
    )
    actual = Counter()
    for o in GerberFile.open(paste).objects:
        assert isinstance(o, go.Flash) and o.polarity_dark and o.unit == MM
        actual[round(o.x, 5), round(o.y, 5)] += 1
    assert actual == expected, (
        len(actual),
        len(expected),
        list((expected - actual).keys())[:2],
    )
    info.update(
        paste_flashes=sum(actual.values()),
        source=str(src.relative_to(ROOT)),
        sha256=fab.sha(src),
        bare_sha256=fab.sha(bare),
        via_minimum_mm=native["min_gap"],
        layers=layers,
        size_mm=[w, h],
    )
    dest = out / ("UPLOAD-" + NAMES[k] + ".zip")
    with zipfile.ZipFile(dest, "w") as z:
        for name in sorted(names):
            z.writestr(
                zipfile.ZipInfo(name),
                fab.stable((plots / name).read_bytes()),
                zipfile.ZIP_DEFLATED,
            )
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name in names:
            assert z.read(name) == fab.stable((plots / name).read_bytes())
    print(k, info, flush=True)
    return info


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true", help="publish standard jobs")
    modes.add_argument(
        "--hand-shortages",
        type=Path,
        metavar="NEW_DIRECTORY",
        help="generate reduced-paste jobs for local completion",
    )
    args = parser.parse_args()
    dest = args.hand_shortages or OUT
    if args.hand_shortages and dest.exists():
        parser.error("Choose an unused path to keep both sets separate.")
    skip = SHORTAGES if args.hand_shortages else {k: {} for k in NAMES}
    with tempfile.TemporaryDirectory() as d:
        td = Path(d)
        staging = td / "release"
        staging.mkdir()
        totals = defaultdict(list)
        report = {
            name: plot(k, td, staging / name, totals, skip[k])
            for k, name in NAMES.items()
        }
        catalog = {p["JLCPCB"]: p for p in PARTS.values()}
        assert (
            catalog.keys()
            - {code for items in skip.values() for code in items.values()}
            == totals.keys()
        )
        if args.hand_shortages:
            report["manual_additions"] = skip
        rows = []
        for code, refs in sorted(totals.items()):
            v = catalog[code]
            n = len(refs)
            rows.append(
                [
                    code,
                    v["MPN"],
                    v["Tier"],
                    n,
                    2 * n,
                    5 * n,
                    v["Presale"],
                    v["Overseas"],
                    "Source first" if int(v["Presale"]) < 5 * n else "Recheck at quote",
                    " ".join(k + "." + r for k, r in refs),
                    v["Source"],
                ]
            )
        write(
            staging / "Sourcing.csv",
            [
                "Code",
                "MPN",
                "Tier",
                "One set",
                "Two sets",
                "Five sets",
                "Presale",
                "Overseas",
                "Action for five",
                "Refs",
                "URL",
            ],
            rows,
        )
        report["files"] = {
            str(p.relative_to(staging)): fab.sha(p)
            for p in sorted(staging.rglob("*"))
            if p.is_file()
        }
        (staging / "verified.json").write_text(json.dumps(report, indent=2) + "\n")
        if args.write or args.hand_shortages:
            shutil.copytree(staging, dest, dirs_exist_ok=args.write)
        for name in NAMES.values():
            folder = dest / name
            if args.write or args.hand_shortages:
                fab.gerbers.publish(folder / f"UPLOAD-{name}.zip", folder)
            else:
                fab.gerbers.build(folder)
        for f in staging.rglob("*"):
            if f.is_file():
                assert f.read_bytes() == (dest / f.relative_to(staging)).read_bytes(), f
        for name in NAMES.values():
            assert sorted(
                p.name
                for p in (dest / name).iterdir()
                if p.name not in {"gerbers", "job.json", "bare"}
                and not p.name.startswith(".")
            ) == sorted(p.name for p in (staging / name).iterdir())
        print("Three jobs verified,", len(rows), "unique codes")


if __name__ == "__main__":
    build()
