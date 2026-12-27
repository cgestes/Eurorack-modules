"""Plot and verify all blanks individually and the optional 1 HP carrier."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from klayout import db

from artwork import ROOT, U, read_study
from boards import (
    AFTER_DARK,
    COUPON,
    LAYER_NAMES,
    PANELS,
    dimensions,
    generate,
    make_board,
)
from geometry import defects, repair, separate
from proofs import preview
from signals import draw
from sizes import DESIGNS, FRAME, JOBS, ORIGINS, STRIPS, mount_size
from verify import check_plots, read_plots, require

ALL_JOBS = (*JOBS, *PANELS, COUPON)

LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
EXTENSIONS = ("gtl", "gbl", "gts", "gbs", "gto", "gbo", "gm1", "drl")


sys.path.insert(0, str(ROOT.parent / "tools"))
import gerbers


def production_job(release, name):
    """The two JLC finishes and original artwork share one design folder."""
    if name == FRAME:
        return release / "production/sets/strips-1hp-set"
    variant = {"01-hatch": "hatch", "03-relief": "relief", "sample": "hatch"}.get(release.name)
    base = release.parent.parent if variant and release.parent.name == "jlcpcb" else release
    kind = "coupons" if name == COUPON else "faceplates"
    return base / "production" / kind / name / (variant or "original")


def released_zip(release, name):
    return gerbers.build(production_job(release, name))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export(cli, board, directory):
    directory.mkdir()

    def run(*args):
        process = subprocess.run(
            [cli, "pcb", *args, str(board)], check=False, capture_output=True, text=True
        )
        if process.returncode:
            raise RuntimeError(f"{process.args}\n{process.stdout}\n{process.stderr}")

    report = directory / "drc.json"
    run("drc", "--format", "json", "-o", str(report))
    drc = json.loads(report.read_text())
    for key in ("violations", "unconnected_items", "schematic_parity"):
        require(not drc[key], f"{board.name} {key} {drc[key]}")
    out = str(directory) + os.sep
    run("export", "gerbers", "-l", LAYERS, "-o", out)
    run("export", "drill", "--excellon-oval-format", "alternate", "-o", out)
    return drc


def pack_and_read(plots, archive, name, fab=AFTER_DARK):
    """Keep only fab inputs in a flat ZIP. Validate the bytes from the ZIP."""
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for ext in EXTENSIONS:
            (file,) = plots.glob(f"*.{ext}")
            z.write(file, file.name)
    with ZipFile(archive) as z:
        require(
            z.testzip() is None and len(z.namelist()) == len(EXTENSIONS),
            "Archive integrity",
        )
        z.extractall(plots / "unpacked")
    return read_plots(plots / "unpacked", name, fab)


def origin(i, side):
    # The array reverses left-to-right when the whole frame is turned over.
    x, y = ORIGINS[-1 - i if side else i]
    return round(x * U), round(y * U)


def pack_strips(designs):
    frame = [{k: db.Region() for k in LAYER_NAMES} for _ in range(2)]
    for i, name in enumerate(STRIPS):
        for side, face in enumerate(designs[name]):
            for k, r in face.items():
                frame[side][k] += r.moved(*origin(i, side))
    return frame


def unpack_strips(frame):
    strips = {n: [] for n in STRIPS}
    for i, name in enumerate(STRIPS):
        for side, face in enumerate(frame):
            x, y = origin(i, side)
            inside = db.Region(db.Box(x, y, x + 5000, y + 128500))
            strips[name].append(
                {k: (r & inside).moved(-x, -y) for k, r in face.items()}
            )
    return strips


def drawings(name, folder):
    result = []
    for side, which in enumerate(("front", "reverse")):
        path = folder / f"{name}-{which}.svg"
        path.write_text(draw(name, side))
        result.append(separate(read_study(path, DESIGNS[name][3])))
    return result


def one(job, cli, release, fab=AFTER_DARK):
    print(f"Building {job}", flush=True)
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        local = stage / "result"
        directory = local / ("modules" if release == ROOT and job not in (FRAME, COUPON) else "") / job
        directory.mkdir(parents=True)
        if fab != AFTER_DARK:
            from jlcpcb_fab import faces_for

            faces = faces_for(job, fab)
            board = make_board(job, stage / "project", faces, fab)
        elif job in PANELS or job == COUPON:
            board, faces = generate(job, stage)
        else:
            if job == FRAME:
                originals = {name: drawings(name, directory) for name in STRIPS}
                faces = pack_strips(originals)
            else:
                faces = drawings(job, directory)
            board = make_board(job, stage / "project", faces)
        archive = stage / f"{job}-rev{fab.revision_for(job)}.zip"
        for attempt in range(3):
            plots = stage / f"plots{attempt}"
            drc = export(cli, board, plots)
            actual = pack_and_read(plots, archive, job, fab)
            if fab == AFTER_DARK or attempt == 2:
                break
            # A KiCad polygon bridge can introduce a short edge at a new angle.
            # Repair only a failing window, then replot and recheck all layers.
            changed = False
            for master, result in zip(faces, actual):
                mask = result["Mask"]
                if not defects(mask, fab.limits["Mask"]).is_empty():
                    master["Mask"] = repair(mask, fab.limits["Mask"])
                    changed = True
            if not changed:
                break
            board = make_board(job, stage / "project", faces, fab)
        w, h, mounts = dimensions(job, fab)
        receipt = {
            "size_mm": [w, h],
            "npth_mm": mount_size(job),
            "centres_mm_from_upper_left": mounts,
            "kicad_version": drc["kicad_version"],
            "drc_violations": len(drc["violations"]),
            "unconnected_items": len(drc["unconnected_items"]),
            "kicad_pcb_sha256": digest(board),
            "zip_sha256": digest(archive),
            "plots": check_plots(job, actual, faces, fab),
        }
        if job == FRAME:
            receipt["strips"] = {}
            for name, pair in unpack_strips(actual).items():
                receipt["strips"][name] = check_plots(name, pair, originals[name])
                preview(name, pair, directory / (name + ".png"), scale=18)
        preview(
            job,
            actual,
            directory / "front-back.png",
            scale=12 if job in PANELS or job == COUPON else 10,
            fab=fab,
        )
        for f in (board, board.with_suffix(".kicad_pro")):
            shutil.copyfile(f, directory / f.name)
        (directory / "checks.json").write_text(json.dumps(receipt, indent=2) + "\n")
        target = production_job(release, job)
        upload = "UPLOAD-strips-1hp-set.zip" if job == FRAME else "UPLOAD-" + archive.name
        gerbers.publish(archive, target, name=upload, level=9)
        shutil.copytree(local, release, dirs_exist_ok=True)
        print(f"Passed {job}", flush=True)


def design_dir(release, name):
    if release == ROOT and name not in (FRAME, COUPON):
        return release / "modules" / name
    return release / name


def read_collection(release):
    designs = {}
    receipts = {}
    with TemporaryDirectory() as tmp:
        for name in ALL_JOBS:
            archive = released_zip(release, name)
            receipt = json.loads((design_dir(release, name) / "checks.json").read_text())
            receipts[name] = receipt
            require(receipt["zip_sha256"] == digest(archive), name + " ZIP changed")
            require(
                receipt["kicad_pcb_sha256"]
                == digest(design_dir(release, name) / f"{name}.kicad_pcb"),
                name + " board changed",
            )
            folder = Path(tmp) / name
            with ZipFile(archive) as z:
                require(
                    all(Path(p).name == p for p in z.namelist()),
                    "Unexpected archive path",
                )
                z.extractall(folder)
            faces = read_plots(folder, name)
            if name == FRAME:
                framed = unpack_strips(faces)
            else:
                designs[name] = faces
    # Compare outside views so the back of each strip is matched to its own
    # position after turning the entire carrier over.
    for name in STRIPS:
        for side, single, original in zip("FB", designs[name], framed[name]):
            for layer in LAYER_NAMES:
                require(
                    (single[layer] ^ original[layer]).is_empty(),
                    f"{name} {side}.{layer} differs from the 1 HP carrier",
                )
    (release / "checks.json").write_text(json.dumps(receipts, indent=2) + "\n")
    return designs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--only", nargs="+", choices=ALL_JOBS)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--proof-only", action="store_true")
    parser.add_argument(
        "--kicad-cli",
        default=shutil.which("kicad-cli")
        or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
    )
    args = parser.parse_args()
    if not args.proof_only:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = {
                pool.submit(one, name, args.kicad_cli, args.output): name
                for name in args.only or ALL_JOBS
            }
            errors = []
            for future in as_completed(jobs):
                try:
                    future.result()
                except (RuntimeError, ValueError, OSError, AssertionError) as exc:
                    errors.append(jobs[future])
                    print("Failed", jobs[future], exc, flush=True)
                    print(exc.__cause__, flush=True)
            require(not errors, "Build failed for " + ", ".join(errors))
    if (
        not args.only
        or args.proof_only
        or all((design_dir(args.output, name) / "checks.json").exists() for name in ALL_JOBS)
    ):
        from series_proofs import proofs

        proofs(read_collection(args.output), args.output)


if __name__ == "__main__":
    main()
