"""Generate and independently check the combined Economic PCBA jobs."""

import argparse
import csv
import json
import math
import shutil
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from assembly import HERE, LANDS, NAMES, ROOT, place, write
from build import OUT, export, fab, geometry
from fees import SNAPSHOT, snapshot
from panel_map import draw

DEST = OUT.parent / "sets"
JOBS = {"full": "rastouille-with-j-set", "host": "rastouille-set"}


def transform(plan, key, x, y):
    # Gerbers and bottom-side CPL both use XY as seen from above.
    if key == "J":
        x, y = y, plan["height"] - x
    return (round(plan["boards"][key][0] + x, 6), round(y, 6))


def files(key, filename):
    with (OUT / NAMES[key] / filename).open() as stream:
        return list(csv.reader(stream))


def placements(plan, out, *, read=files, library=LANDS, additions=None):
    groups = defaultdict(list)
    cpl = []
    review = []
    all_refs = set()
    fees = []
    tiers = snapshot()
    if additions:
        tiers.update(additions)
    for key in plan["boards"]:
        header, *rows = read(key, "BOM.csv")
        fees.append(sum(tiers[c][1] == "Extended" for c in {row[-1] for row in rows}))
        codes = {}
        for mpn, refs, foot, code in rows:
            assert tiers[code][0] == mpn, code
            for ref in refs.split(","):
                assert ref not in all_refs and plan["refs"][ref] == key
                assert foot == plan["parts"][ref]["foot"]
                all_refs.add(ref)
                groups[code, mpn, foot].append(ref)
                codes[ref] = code
        cpl_header, *positions = read(key, "CPL.csv")
        review_header, *pins = read(key, "Orientation.csv")
        for r, x, y, side, angle in positions:
            f = plan["parts"][r]
            assert side == "Bottom" and f["bottom"]
            # Refit numbered library lands directly to the combined KiCad file.
            centre, a, error = place(r, f, codes[r], library)
            actual = (-centre.real, centre.imag)
            expected = transform(plan, key, float(x), float(y))
            assert math.dist(actual, expected) < 0.00001, (r, actual, expected)
            rotation = (int(angle) + (90 if key == "J" else 0)) % 360
            assert rotation % (180 if error == "" else 360) == a, (r, a, rotation)
            cpl.append([r, *(f"{v:.5f}" for v in expected), side, rotation])
            if error != "":
                q = next(p for p in f["pads"] if p["n"] == "1")
                (src,) = [p for p in pins if p[0] == r]
                assert codes[r] == src[1] and q["net"] == key + "_" + src[4]
                assert tuple(q["xy"]) == transform(
                    plan, key, float(src[2]), float(src[3])
                )
                review.append([r, codes[r], *q["xy"], src[4], a, error])
    paste_refs = {
        r for r, f in plan["parts"].items() if any(q["paste"] for q in f["pads"])
    }
    assert Counter(row[0] for row in cpl) == Counter(all_refs) == Counter(paste_refs)
    assert len({code for code, _, _ in groups}) == len(groups)
    counts = Counter(tiers[code][1] for code, _, _ in groups)
    full = "J" in plan["boards"]
    if additions:
        assert full and (len(cpl), len(groups)) == (360, 65)
        assert counts == {"Basic": 28, "Preferred": 5, "Extended": 32}, counts
    else:
        assert (len(cpl), len(groups)) == ((372, 74) if full else (363, 73))
        assert counts["Extended"] == 45 and counts["Preferred"] == 5
    if full:
        assert ["J201", "181.82249", "81.00000", "Bottom", 90] in cpl
    write(
        out / "BOM.csv",
        header,
        (
            [mpn, ",".join(refs), foot, code]
            for (code, mpn, foot), refs in sorted(groups.items())
        ),
    )
    write(out / "CPL.csv", cpl_header, cpl)
    write(out / "Orientation.csv", review_header, review)
    # Minimum distance from a breakaway bridge to any placed footprint box.
    half = plan["tab"] / 2
    gap, ref = min(
        (
            math.hypot(
                max(a - x - plan["gap"], x - c, 0), max(b - y - half, y - d - half, 0)
            ),
            r,
        )
        for x, y in plan["bridges"]
        for r in all_refs
        for a, b, c, d in [plan["boxes"][r]]
    )
    assert gap >= 2, (ref, gap)
    return {
        "placements": len(cpl),
        "types": len(groups),
        "extended": counts["Preferred"] + counts["Extended"],
        "preferred": counts["Preferred"],
        "chargeable_extended": counts["Extended"],
        "shared_chargeable_loads_saved": sum(fees) - counts["Extended"],
        "closest_smt_to_tab": ref,
        "tab_gap_mm": round(gap, 5),
    }


def process_holes(plan):
    for group, d in [("perforations", 0.6), ("tooling", 2)]:
        for x, y in plan[group]:
            yield x, round(plan["height"] - y, 6), d


def drills(plan, plots):
    expected = defaultdict(list)
    for key, source in plan["drills"].items():
        for kind, holes in source.items():
            for x, y, a, d, angle in holes:
                x, y = transform(plan, key, x, y)
                if key == "J":
                    angle = (angle + 90) % 180
                expected[kind].append([x, -y, a, d, angle])
    for x, y, d in process_holes(plan):
        expected["NPTH"].append([x, -y, d, d, 0])
    for kind, holes in expected.items():
        actual = fab.check_drills(plots / f"Rastouille-{kind}.drl", holes)
        if kind == "PTH":
            slots = [(a, d) for _, _, a, d in actual if a != d]
            assert len(slots) == (86 if "J" in plan["boards"] else 80)
            assert all(d >= 0.5 and a >= 2 * d for a, d in slots)
    return {
        "plated_slots": len(slots),
        "plated_drills": len(expected["PTH"]),
        "nonplated_drills": len(expected["NPTH"]),
    }


def flash(x, y, d):
    r = d / 2
    return (("Flash", True), (x, y), (-r, -r, r, r))


def films(plan, work, plots, references=None):
    # Independent reference, including every copper fill boundary, comes from
    # the individual jobs. No refill into the tabs or across boards is allowed.
    expected = defaultdict(Counter)
    layers = [".gtl", ".g1", ".g2", ".gbl", ".gbp", ".gts", ".gbs"]
    for key in plan["boards"]:
        ox, oy = transform(plan, key, 0, 0)
        name = NAMES[key]
        source = (
            references[key] if references else OUT / name / ("UPLOAD-" + name + ".zip")
        )
        with zipfile.ZipFile(source) as z:
            assert z.testzip() is None
            for file in z.namelist():
                ext = Path(file).suffix
                if ext not in layers:
                    continue
                ref = Path(z.extract(file, work / key))
                art = geometry(ref, -ox, -oy, key == "J")
                expected[ext].update(art)
                if not references and key == "J" and ext == ".gtl":
                    # Only annuli of plated vias and through-hole parts on J1
                    # carry over to the two new inner layers.
                    plated = {
                        transform(plan, key, x, y)
                        for x, y, *_ in plan["drills"][key]["PTH"]
                    }
                    rings = Counter(
                        {
                            k: v
                            for k, v in art.items()
                            if k[0] == ("Flash", True) and k[1] in plated
                        }
                    )
                    assert rings.total() == len(plated) == 25
                    for layer in (".g1", ".g2"):
                        expected[layer].update(rings)
    for x, y in plan["fiducials"]:
        for ext, d in [(".gbl", 1), (".gbs", 2)]:
            expected[ext][flash(round(x, 6), plan["height"] - y, d)] += 1
    for x, y, d in process_holes(plan):
        for ext in (".gts", ".gbs"):
            expected[ext][flash(x, y, d)] += 1
    for ext in layers:
        actual = geometry(next(plots.glob("*" + ext)))
        assert actual == expected[ext], (
            ext,
            (actual - expected[ext]).total(),
            (expected[ext] - actual).total(),
        )
    paste = Counter(
        tuple(q["xy"]) for f in plan["parts"].values() for q in f["pads"] if q["paste"]
    )
    assert paste == Counter(
        k[1] for k in expected[".gbp"].elements() if k[0] == ("Flash", True)
    )

    # Edge.Cuts must be a closed set of routed segments, including internal cuts.
    def point(q):
        return q[0], round(plan["height"] - q[1], 6)

    cuts = Counter(
        tuple(sorted((point(a), point(b))))
        for path in plan["contours"]
        for a, b in zip(path, path[1:] + path[:1])
    )
    actual = geometry(next(plots.glob("*.gm1")))
    assert (
        Counter(
            tuple(sorted(k[1])) for k in actual.elements() if k[0] == ("Line", True)
        )
        == cuts
    )
    assert actual.total() == len(cuts) and set(
        Counter(pt for seg in cuts for pt in seg).values()
    ) == {2}
    return {"paste_flashes": paste.total(), "edge_segments": len(cuts)}


def generate(work, out, mode):
    out.mkdir(parents=True)
    fab.run(fab.KP, HERE / "carrier.py", work, mode)
    plan = json.loads((work / "plan.json").read_text())
    pcb = work / "Rastouille.kicad_pcb"
    for refill in ([], ["--refill-zones"]):
        fab.run(
            fab.CLI,
            "pcb",
            "drc",
            "--severity-all",
            "--exit-code-violations",
            *refill,
            "-o",
            work / "drc.txt",
            pcb,
        )
    plots = export(pcb, work, 4)
    info = {
        "boards": [NAMES[k] for k in plan["boards"]],
        "size_mm": [plan["width"], plan["height"]],
        "layers": 4,
        "vias": plan["vias"],
        "via_minimum_mm": plan["via_gap"],
        "bridges": len(plan["bridges"]),
        "mouse_bites": len(plan["perforations"]),
    }
    info.update(placements(plan, out))
    info.update(drills(plan, plots))
    info.update(films(plan, work, plots))
    draw(plan, out / "Rear.svg")
    pack(plots, out / ("UPLOAD-" + out.name + ".zip"))
    print(out.name, info, flush=True)
    return info


def pack(plots, dest):
    names = sorted(f.name for f in plots.iterdir() if f.suffix != ".gbrjob")
    assert Counter(Path(f).suffix for f in names) == Counter(
        [
            ".gtl",
            ".g1",
            ".g2",
            ".gbl",
            ".gts",
            ".gbs",
            ".gto",
            ".gbo",
            ".gbp",
            ".gm1",
            ".drl",
            ".drl",
        ]
    )
    with zipfile.ZipFile(dest, "w") as z:
        for n in names:
            z.writestr(
                zipfile.ZipInfo(n),
                fab.stable((plots / n).read_bytes()),
                zipfile.ZIP_DEFLATED,
            )
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and all(
            z.read(n) == fab.stable((plots / n).read_bytes()) for n in names
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="publish both panel jobs")
    args = parser.parse_args()
    inputs = json.loads((OUT / "verified.json").read_text())
    for name in NAMES.values():
        fab.gerbers.build(OUT / name)
        assert fab.sha(ROOT / inputs[name]["source"]) == inputs[name]["sha256"]
    for f, h in inputs["files"].items():
        assert fab.sha(OUT / f) == h, f
    with tempfile.TemporaryDirectory() as td:
        staged = Path(td) / "out"
        receipt = {
            name: generate(Path(td) / mode, staged / name, mode)
            for mode, name in JOBS.items()
        }
        receipt["fee_snapshot_sha256"] = fab.sha(SNAPSHOT)
        receipt["inputs_sha256"] = fab.sha(OUT / "verified.json")
        receipt["files"] = {
            str(f.relative_to(staged)): fab.sha(f)
            for f in sorted(staged.rglob("*"))
            if f.is_file()
        }
        (staged / "verified.json").write_text(json.dumps(receipt, indent=2) + "\n")
        if args.write:
            shutil.copytree(staged, DEST, dirs_exist_ok=True)
        for name in JOBS.values():
            folder = DEST / name
            if args.write:
                fab.gerbers.publish(folder / f"UPLOAD-{name}.zip", folder)
            else:
                fab.gerbers.build(folder)
        for f in staged.rglob("*"):
            if f.is_file():
                assert f.read_bytes() == (DEST / f.relative_to(staged)).read_bytes(), f
        for name in JOBS.values():
            assert {
                f.name
                for f in (DEST / name).iterdir()
                if f.name
                not in {
                    "gerbers",
                    "job.json",
                    "hybrid",
                    "low-fee",
                    "verified.json",
                    "README.md",
                    "Parts-estimate.csv",
                    "BOM-Full.csv",
                    "Orientation-Full.csv",
                    "Output-check.txt",
                }
                and not f.name.startswith(".")
            } == {f.name for f in (staged / name).iterdir()}, name
        print("Both panel jobs verified.")


if __name__ == "__main__":
    main()
