#!/usr/bin/env python3
"""Build the offline catalogue from subject manifests. Python 3.11+, no packages."""
import argparse
import json
from pathlib import Path
import re
import tomllib

RACK = Path(__file__).resolve().parents[1]
ROOT = RACK.parent
GITHUB = "https://github.com/cgestes/Eurorack-modules/"
# Keep the two existing direct URLs. Everything else goes in the generated tree.
ENTRIES = {"joystick.html", "cogneuse.html"}
# A submission can stop at a quote. Unrecognised states stay in the history only.
ORDER_STATES = {"ordered", "at the fab", "in production", "shipped", "delivered", "received", "tested"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


def local(folder, name):
    path = (folder / name).resolve()
    require(path.is_relative_to(ROOT) and path.is_file(), f"Missing or outside repo: {folder} / {name}")
    return path.relative_to(ROOT).as_posix()


def records():
    for folder in sorted(ROOT.glob("*/modules/*")):
        if not folder.is_dir() or folder.name.startswith((".", "_")):
            continue
        path = folder / "module.toml"
        require(path.is_file(), f"Missing module manifest {path}")
        record = read(path)
        key = record["id"]
        require(key == path.parent.name and re.fullmatch("[a-z0-9-]+", key), f"Invalid ID in {path}")
        yield path.parent, record


def indexes():
    for folder in sorted(ROOT.glob("*/prototypes")):
        if folder.parent == RACK:
            continue
        index = folder / "index.toml"
        require(index.is_file(), f"Missing prototype index {index}")
        yield folder, read(index)["pages"]


def submission(ref, key, records):
    """Resolve either a local upload number or an original lot/number pair."""
    match = re.fullmatch(r"(?:([^/]+)/)?([0-9]+)", ref)
    require(match, f"Invalid submission {ref} in {key}")
    origin, number = match.groups()
    if origin:
        require(origin != key and origin in records and number in records[origin][1]["submissions"],
                f"Unknown original submission {ref} in {key}")
    folder, original = records[origin or key]
    manifest = folder / "submissions" / number / "manifest.json"
    snapshot = json.loads(manifest.read_text())
    require(snapshot["run"] == (origin or key) and snapshot["submission"] == int(number),
            f"Wrong run or submission in {manifest}")
    # A repeat can use the same artwork for a different quantity.
    run = records[key][1]
    quantity = snapshot.get("quantity", {})
    if origin:
        same_sets = run.get("sets") is not None and run["sets"] == original.get("sets")
        quantity = run.get("quantities", {}).get(ref, quantity if same_sets else {})
    boards = [dict(module=b["module"], revision=b.get("revision"), printed=b.get("printed"))
              for b in snapshot["boards"]]
    upload = dict(number=number, job=snapshot["job"], boards=boards,
                  panels=quantity.get("panels"), each=quantity.get("boards_of_each"),
                  assemblyUnknown="quantity assembled" in snapshot.get("unknown", []))
    if origin:
        upload["original"] = origin
    return upload


def fabrication_runs(root, modules):
    """Index lots before resolving references so directory order never matters."""
    records = {}
    for path in sorted(root.glob("*/production/history/*/*/run.toml")):
        run = read(path)
        key, ids = run["id"], run["modules"]
        require(key == path.parent.name and key not in records, f"Invalid or duplicate run {key} in {path}")
        require(len(set(ids)) == len(ids) and set(ids) <= modules.keys(), f"Invalid modules in {path}")
        require((path.parent / "events.md").is_file(), f"Missing event log for {key}")
        records[key] = path.parent, run

    runs = []
    for key, (folder, run) in records.items():
        status = run["status"].strip()
        ordered = status.lower() in ORDER_STATES
        refs = run["submissions"]
        superseded = set(run.get("superseded", []))
        require(superseded.issubset(refs), f"Unknown superseded submission in {key}")
        require(all(ref in refs and "/" in ref for ref in run.get("quantities", {})),
                f"Quantities must refer to a reused submission in {key}")
        uploads, previous, seen = [], [], set()
        for ref in refs:
            upload = submission(ref, key, records)
            identity = upload.get("original", key), int(upload["number"])
            require(identity not in seen, f"Duplicate submission {ref} in {key}")
            seen.add(identity)
            (previous if ref in superseded else uploads).append(upload)
        if ordered:
            require(uploads, f"No current submission in {key}")
            require("superseded" in run or len({u["job"] for u in uploads}) == len(uploads),
                    f"Repeated job in {key}: list superseded submissions or set superseded = [] if all were ordered")
        lot = dict(id=key, modules=run["modules"], sent=str(run["sent"]), supplier=run["supplier"],
                   status=status, ordered=ordered, sets=run.get("sets"),
                   source=GITHUB + "blob/main/" + folder.relative_to(root).as_posix(), uploads=uploads)
        if previous:
            lot["superseded"] = previous
        runs.append(lot)
    return sorted(runs, key=lambda r: (r["sent"], r["id"]), reverse=True)


def destination(folder, page):
    return page.get("entry", f"prototypes/{folder.parent.name}/{page['file']}")


def shelves():
    docs, shelves, pictures = {}, {}, {}
    for folder, record in records():
        key = record["id"]
        if record.get("keep_shelf"):
            continue
        shelves[key], pictures[key] = [], []
        for doc in record.get("documents", []):
            path = local(folder, doc["path"])
            require(docs.setdefault(doc["id"], path) == path, f"Conflicting document {doc['id']}")
            shelves[key].append((doc["id"], doc["title"]))
        for pic in record.get("pictures", []):
            pictures[key].append((local(folder, pic["path"]), pic["caption"]))
    return docs, shelves, pictures


def outputs():
    data = json.loads((RACK / "catalog.json").read_text())
    order = data.pop("order")
    modules = {m["id"]: m for m in data.pop("external")}
    for folder, record in records():
        key = record["id"]
        require(key not in modules and key not in {"prototypes", "orders"}, f"Duplicate or reserved module {key}")
        for field in ("keep_shelf", "documents", "pictures", "boards"):
            record.pop(field, None)
        if "rack_engine" in record:
            record["engine"] = record.pop("rack_engine")
        record["source"] = folder.relative_to(ROOT).as_posix()
        record["subject"] = folder.parents[1].name
        record.setdefault("links", []).append(["Folder", GITHUB + "tree/main/" + record["source"]])
        modules[key] = record
    require(len(order) == len(set(order)) and set(order) <= modules.keys(), "Invalid module order")
    data["modules"] = [modules[k] for k in order + sorted(modules.keys() - set(order))]
    for m in data["modules"]:
        require(m["collection"] in {c["id"] for c in data["collections"]}, f"Unknown collection for {m['id']}")
        require(m["stage"] in {"blank", *(s["id"] for s in data["stages"])}, f"Unknown stage for {m['id']}")
        if "expands" in m:
            require(m["expands"]["of"] in modules, f"Unknown host for {m['id']}")
    for item in data["defaultRack"]["items"]:
        require(item["id"] in modules, f"Unknown module in default rack: {item['id']}")
    shelves()  # Check the documentation and picture sources, too.
    pages, defaults, files = {}, {}, {}
    for directory, entries in indexes():
        subject = directory.parent.name
        listed = set()
        for p in entries:
            key, name, ids = p["id"], p["file"], p["modules"]
            require(re.fullmatch("[a-z0-9-]+", key) and key not in pages, f"Invalid or duplicate page {key}")
            require(name not in listed and Path(name).name == name and name.endswith(".html"), f"Invalid page {name}")
            listed.add(name)
            source = directory / name
            require(source.is_file() and not source.is_symlink(), f"Expected a source file at {source}")
            require(len(set(ids)) == len(ids) and set(ids) <= modules.keys(), f"Invalid associations for {key}")
            href = destination(directory, p)
            require("entry" not in p or href in ENTRIES, f"Invalid entry for {key}")
            require(href not in files, f"Duplicate destination {href}")
            content = source.read_bytes()
            if href == "cogneuse.html":
                content = content.replace(b'<base href="../../rack/">\n', b'')
            files[href] = content
            pages[key] = dict(id=key, title=p["title"], subject=subject, href=href, modules=ids)
            if p.get("module_fragment"):
                pages[key]["moduleFragment"] = True
            if (RACK / "previews" / f"{key}.webp").is_file():
                pages[key]["preview"] = f"previews/{key}.webp"
            for mid in ids:
                modules[mid].setdefault("prototypes", []).append(key)
            for mid in p.get("default_for", []):
                require(mid in ids and mid not in defaults, f"Invalid or duplicate default for {mid} in {directory}")
                defaults[mid] = key
        require(listed == {f.name for f in directory.glob("*.html")}, f"Unlisted prototype in {directory}")
    for m in data["modules"]:
        if "prototypes" in m:
            require(m["id"] in defaults, f"Missing default for {m['id']}")
            # Keep each subject's own experiments together before related work elsewhere.
            m["prototypes"].sort(key=lambda key: (key != defaults[m["id"]], pages[key]["subject"] != m.get("subject")))
    data["prototypes"] = list(pages.values())
    data["runs"] = fabrication_runs(ROOT, modules)
    text = "// Generated by rack/tools/catalog.py from module.toml, prototypes/index.toml, production/history and rack/catalog.json.\n"
    text += "window.RACK_CATALOGUE = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"
    files["modules.js"] = text.encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on stale or missing offline copies")
    args = parser.parse_args()
    files = outputs()
    stale = []
    for name, content in files.items():
        dest = RACK / name
        if not dest.is_file() or dest.read_bytes() != content:
            stale.append(name)
            if not args.check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
    for dest in (RACK / "prototypes").glob("*/*.html"):
        if dest.relative_to(RACK).as_posix() not in files:
            stale.append(str(dest))
            if not args.check:
                dest.unlink()
    if args.check and stale:
        raise SystemExit("Run python3 rack/tools/catalog.py to update " + ", ".join(stale))
    print(f"Rackapp catalogue and {len(files) - 1} offline pages {'checked' if args.check else 'built'}")


if __name__ == "__main__":
    main()
