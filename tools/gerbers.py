"""Rebuild flat factory ZIPs from checked-in Gerbers and Excellon drills."""

import argparse
import hashlib
import io
import json
import os
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYERS = {
    ".gtl",
    ".gbl",
    ".g1",
    ".g2",
    ".gts",
    ".gbs",
    ".gto",
    ".gbo",
    ".gtp",
    ".gbp",
    ".gm1",
    ".gbr",
    ".drl",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(names):
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError("Duplicate layer name")
    for n in names:
        if (
            Path(n).name != n
            or "\\" in n
            or ":" in n
            or Path(n).suffix.lower() not in LAYERS
        ):
            raise ValueError(f"Unexpected factory file {n!r}")
    if not {".gm1", ".gtl", ".gbl", ".drl"} <= {Path(n).suffix.lower() for n in names}:
        raise ValueError("Expected outline, top and bottom copper, and drills")


def atomic(path, data):
    if path.is_file() and not path.is_symlink() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    try:
        os.chmod(f.name, 0o644)
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def pack(job, record, files):
    # Old releases have different member order, timestamps and compression.
    # Preserve them so existing factory receipts still verify.
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, metadata in record["layers"].items():
            if digest(files[name]) != metadata["sha256"]:
                raise ValueError(f"{job}: changed layer {name}")
            timestamp = datetime.fromisoformat(metadata["time"])
            entry = zipfile.ZipInfo(name, timestamp.timetuple()[:6])
            entry.create_system = 3
            entry.external_attr = record["mode"] << 16
            archive.writestr(entry, files[name], zipfile.ZIP_DEFLATED, record["level"])
    data = data.getvalue()
    if digest(data) != record["sha256"]:
        raise ValueError(
            f"{job}: ZIP differs from the verified release (check compression library)"
        )
    return data


def publish(source, job, *, name=None, level=6):
    """Import a verified export. Only the design's release script calls this."""
    raw = source.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        validate(archive.namelist())
        files = {n: archive.read(n) for n in archive.namelist()}
        record = {
            "archive": name or source.name,
            "sha256": digest(raw),
            "level": level,
            "mode": archive.infolist()[0].external_attr >> 16,
            "layers": {
                e.filename: {
                    "sha256": digest(files[e.filename]),
                    "time": datetime(*e.date_time).isoformat(),
                }
                for e in archive.infolist()
            },
        }
    if pack(job, record, files) != raw:
        raise ValueError(f"{source}: cannot reproduce archive")
    folder = job / "gerbers"
    folder.mkdir(parents=True, exist_ok=True)
    surplus = {p.name for p in folder.iterdir()} - files.keys() - {".DS_Store"}
    if surplus:
        raise ValueError(
            f"{folder}: remove obsolete files after review: {sorted(surplus)}"
        )
    for filename, data in files.items():
        atomic(folder / filename, data)
    atomic(job / "job.json", (json.dumps(record, indent=2) + "\n").encode())
    return build(job)


def build(job, *, check=False):
    """Validate all inputs before replacing a local ZIP. Never regenerate CAD."""
    record = json.loads((job / "job.json").read_text())
    name = record["archive"]
    if (
        Path(name).name != name
        or "\\" in name
        or ":" in name
        or not name.endswith(".zip")
    ):
        raise ValueError(f"Invalid upload name {name!r}")
    folder = job / "gerbers"
    names = record["layers"].keys()
    validate(names)
    actual = {f.name for f in folder.iterdir()} - {".DS_Store"}
    if actual != set(names):
        raise ValueError(
            f"{folder}: missing or extra files: {sorted(actual ^ set(names))}"
        )
    files = {}
    for n in names:
        path = folder / n
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Expected regular file {path}")
        files[n] = path.read_bytes()
    data = pack(job, record, files)
    target = job / name
    if check:
        if target.exists() and target.read_bytes() != data:
            raise ValueError(f"Stale {target}. Rebuild without --check.")
    else:
        atomic(target, data)
    return target


def select(selectors):
    jobs = sorted(p.parent for p in ROOT.glob("*/production/**/job.json"))
    orphans = {p.parent for p in ROOT.glob("*/production/**/gerbers")} - set(jobs)
    if orphans:
        raise ValueError(f"Missing job.json in {min(orphans)}")
    if not selectors:
        return jobs
    selected = set()
    for arg in selectors:
        path = Path(arg).resolve()
        matches = [
            j
            for j in jobs
            if j == path or path in j.parents or arg in j.relative_to(ROOT).parts
        ]
        if not matches:
            raise ValueError(f"No production jobs found for {arg!r}")
        selected.update(matches)
    return sorted(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "jobs", nargs="*", help="Collection, job folder or set name. Default: all."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="Verify without writing files"
    )
    mode.add_argument("--list", action="store_true", help="List jobs without building")
    args = parser.parse_args()
    try:
        jobs = select(args.jobs)
        if not jobs:
            parser.error("No job manifests found")
        # Compression and hashing release the GIL, so threads run side by side.
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            results = (
                jobs
                if args.list
                else pool.map(lambda job: build(job, check=args.check), jobs)
            )
            for result in results:
                print(result.relative_to(ROOT))
        print(
            len(jobs),
            "jobs",
            "listed" if args.list else "verified" if args.check else "ready",
        )
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
