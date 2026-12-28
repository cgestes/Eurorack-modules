#!/usr/bin/env python3
"""Build the offline parts list and check or adopt a Rackapp plan. Python 3.11+."""
import argparse
import csv
import json
from pathlib import Path
import re

RACK = Path(__file__).resolve().parents[1]
ROOT = RACK.parent
DATA = ROOT / "hardware/parts"
PLAN = DATA / "plan.json"
OUTPUT = RACK / "parts-data.js"
REPO = "https://github.com/cgestes/Eurorack-modules/blob/main/"
TOIL = {
    "gargler": ("GARGLER", "cc6701251257ad8d60ecf9358c6020f7c005504a"),
    "clonk": ("CLONK", "0c5384a283b0085635d96250e6de325e2f0803c7"),
    "wavefolder": ("EurorackWaveFolder", "68fb4062a0d521e063d089aaad802fc5979ca5d8"),
    "wavefreaker": ("EurorackWaveFreaker", "7a0da2e3a742e8c235bc596fd70a12364d38ecdc"),
    "rat": ("RAT", "0b6a7f2b98da0f27553e3c8f7c6a9ce87801e53d"),
}


def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def mixer_key(row):
    fp, value = row["Footprint"], row["Value"]
    if fp.startswith("Alpha_T18_"):
        return "mix" + value.upper()
    if fp.startswith("LED_"):
        return "led" + value
    if fp.startswith("SOIC-"):
        return value
    if m := re.fullmatch(r"(PinSocket_1|PinHeader_1|IDC-Header_2)x(\d+)_P2.54mm_Vertical", fp):
        return {"PinSocket_1": "s", "PinHeader_1": "h", "IDC-Header_2": "idc"}[m[1]] + str(int(m[2]))
    return fp


def build():
    parts, modules = {}, {}

    def add(key, family, name, spec, note="", url="", scope="Board"):
        if key in parts:
            raise ValueError(f"Duplicate component {key}")
        parts[key] = dict(family=family, name=name, spec=spec, note=note, url=url, scope=scope, per={})

    def count(mid, key, n=1):
        per = parts[key]["per"]
        per[mid] = per.get(mid, 0) + int(n)

    def source(mid, group, desc, url):
        modules[mid] = dict(group=group, desc=desc, url=url if url.startswith("https:") else REPO + url)

    # External Toil BOM snapshot, shared purchasing specifications and off-board items.
    for r in rows(DATA / "components.csv"):
        key = r["id"]
        add(key, r["family"], r["name"], r["spec"], r["note"], r["url"], r["scope"])
        for entry in r["counts"].split():
            mid, n = entry.split("=")
            count(mid, key, n)
    for mid, (repo, rev) in TOIL.items():
        source(mid, "Toil", "Thonk · bare boards", f"https://github.com/cgestes/{repo}/blob/{rev}/BOM/BOM.md")

    # PCBA is a separate read-only view. A quoted or uploaded BOM is not a receipt.
    def factory(mid, path):
        for r in rows(path):
            code = r.get("JLCPCB Part #") or r["LCSC Part #"]
            if not re.fullmatch(r"C\d+", code):
                raise ValueError(f"Invalid assembly code in {path}: {code}")
            key = "factory-" + code
            if key not in parts:
                add(key, "Factory", r["Comment"], code + " · " + r["Footprint"], r.get("MPN", ""),
                    "https://jlcpcb.com/partdetail/" + code, "Factory")
            count(mid, key, len(r["Designator"].split(",")))

    for mid in ("doseur", "doseur-send", "doseur-cv"):
        path = f"mixers/modules/{mid}/Hand-fit.csv"
        source(mid, "Doseur", ("P5.1 / P5" if mid == "doseur" else "P2") + " · hand-fit", path)
        for r in rows(path):
            count(mid, mixer_key(r))
        job = "doseur-main" if mid == "doseur" else mid
        factory(mid, f"mixers/production/sets/{job}-set/BOM.csv")

    for path in sorted(ROOT.glob("NLC/modules/*/output/pcba/manual-assembly.csv")):
        mid = path.parents[2].name
        source(mid, "NLC", "Manual after reflow", path.relative_to(ROOT).as_posix())
        for r in rows(path):
            mpn = r["MPN or specification"]
            if mpn == "PJ301M-12":
                count(mid, "PJ301M12")
            elif mpn.startswith("2x5 2.54mm keyed box header"):
                count(mid, "idc5")
            else:
                key = "nlc-" + mpn
                if key not in parts:
                    prefix = re.match("[A-Z]+", r["Reference"])[0]
                    family = {"RV": "Pots", "D": "LEDs", "SW": "Switches", "J": "Headers",
                              "U": "ICs"}.get(prefix, "Other")
                    if mpn.startswith("3296"):
                        family = "Trimmers"
                    elif mpn == "M20-9980546":
                        family = "Headers"
                    spec = (r["Manufacturer"] + " " + mpn).strip()
                    note = " · ".join(filter(None, (r["Supplier code"], r["Footprint"].split(":")[-1])))
                    value = r["Value"].split()[0] + " trim" if family == "Trimmers" else r["Value"]
                    add(key, family, value, spec, note)
                count(mid, key)
        factory(mid, f"NLC/production/boards/{mid}/{mid}-BOM.csv")

    for mid, job in [("tapage", "sets/tapage-set/Tapage-M2"), ("nocturne", "boards/nocturne/Nocturne-N1")]:
        path = f"clocks/modules/{mid}/hardware/BOM.csv"
        source(mid, "Clocks", "Hand and wave parts", path)
        for r in rows(path):
            if r["Assembly"] == "JLC":
                continue
            mpn = r["MPN"]
            key = "PJ301M12" if mpn == "PJ301M-12" else "clock-" + mpn.replace(" ", "-")
            if key not in parts:
                family = {"J": "Headers", "D": "LEDs", "SW": "Switches"}.get(re.match("[A-Z]+", r["Designators"])[0], "Hardware")
                add(key, family, r["Value"], r["Maker"] + " " + mpn, r["Assembly"] + " · " + r["Notes"], r["Source"])
            count(mid, key, r["Qty"])
        factory(mid, f"clocks/production/{job}-BOM.csv")

    # Standard S7.5.1 build. The LCD connects directly by wire. No header at J103 or parts for solder bridges.
    source("rastouille", "Modulation", "Standard PCBA · Core + Controls", "modulation/production/README.md")
    source("rastouille-j", "Modulation", "J1 · standard PCBA", "modulation/modules/rastouille-j/hardware/BOM.csv")
    for board in ("core", "controls", "j"):
        mid = "rastouille-j" if board == "j" else "rastouille"
        folder = f"modulation/production/boards/rastouille-{board}/"
        factory(mid, folder + "BOM.csv")
        for r in rows(folder + "Hand-fit.csv"):
            fp, ref, note = r["Footprint"], r["Ref"], r["Instructions"]
            if fp.startswith(("SolderJumper", "Wire")) or ref == "J103":
                continue
            key = {"PJ301M12": "PJ301M12", "Alpha_T18_single": "mixB100K", "IDC-Header_2x05_P2.54mm_Vertical": "idc5",
                   "Thonk_LP_LED": "thonk-orange", "Converter_DCDC_RECOM_R-78E-0.5_THT": "clock-R-78E5.0-0.5"}.get(fp, "ras-" + ref)
            if key not in parts:
                group = {"C": "Capacitors", "J": "Headers", "S": "Switches"}.get(ref[0], "Hardware")
                value = "Orange LED button" if key == "thonk-orange" else " ".join(r["Value"].split())
                add(key, group, value, fp, note, scope="Option" if ref == "J4" else "Board")
            count(mid, key)
    add("ras-display", "Hardware", "Waveshare 22224", "1.47 inch LCD")
    add("ras-leads", "Cables", "LCD leads", "Insulated · direct solder")
    count("rastouille", "ras-display")
    count("rastouille", "ras-leads", 8)
    for r in rows("modulation/modules/rastouille-j/hardware/BOM.csv"):
        ref = r["Reference"]
        if ref not in {"Stick", "Stick fixing", "Rails", "J204 J205 J206", "J207", "H1-H5", "J6 to J201"}:
            continue
        key = "stick-" + ref.replace(" ", "-")
        add(key, "Hardware" if r["Assembly"] == "Face" else "Cables", r["Part"], r["Specification"],
            r["Notes"], scope="Check" if ref in {"Rails", "Stick fixing"} else "Build")
        count("rastouille-j", key, r["Quantity"])

    catalogue = json.loads((RACK / "modules.js").read_text().split("window.RACK_CATALOGUE = ", 1)[1].rstrip(";\n"))
    missing = modules.keys() - {m["id"] for m in catalogue["modules"]}
    if missing:
        raise ValueError(f"Unknown Rackapp modules: {missing}")
    for key, p in parts.items():
        if not p["per"] or p["per"].keys() - modules.keys() or min(p["per"].values()) < 1:
            raise ValueError(f"Invalid allocation for {key}")
        if p["url"] and not p["url"].startswith("https://"):
            raise ValueError(f"Invalid URL for {key}")
    return modules, parts


def validate(plan, modules, parts):
    def quantity(n):
        return type(n) is int and 0 <= n <= 999999

    if (not isinstance(plan, dict) or set(plan) != {"version", "modules", "parts"} or
            type(plan["version"]) is not int or plan["version"] != 1
            or not isinstance(plan["modules"], dict) or not isinstance(plan["parts"], dict)):
        raise ValueError("Expected a Rackapp parts plan, version 1")
    for mid, n in plan["modules"].items():
        if mid not in modules or not quantity(n) or not 1 <= n <= 999:
            raise ValueError(f"Invalid module count for {mid}")
    for key, r in plan["parts"].items():
        if (key not in parts or parts[key]["scope"] == "Factory" or not isinstance(r, dict)
                or set(r) - {"stock", "ordered", "note", "include"} or type(r.get("include", True)) is not bool
                or not all(quantity(r.get(field, 0)) for field in ("stock", "ordered"))
                or not isinstance(r.get("note", ""), str) or len(r.get("note", "")) > 240):
            raise ValueError(f"Invalid purchase record for {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--save", type=Path, help="Adopt an exported plan as the repository default")
    args = parser.parse_args()
    modules, parts = build()
    plan = json.loads((args.save or PLAN).read_text(encoding="utf-8"))
    validate(plan, modules, parts)
    # One component per line for reviewable commits.
    def dump(obj):
        return json.dumps(obj, ensure_ascii=False)

    text = "// Generated by rack/tools/parts.py. Edit hardware/parts or the source BOMs.\n"
    text += "window.RACK_PARTS = {\n  plan: " + dump(plan) + ",\n  modules: " + dump(modules) + ",\n  parts: {\n"
    text += ",\n".join(f"    {dump(k)}: {dump(v)}" for k, v in parts.items()) + "\n  }\n};\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != text:
            raise SystemExit("Run python3 rack/tools/parts.py to refresh rack/parts-data.js")
    else:
        if args.save:
            PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        OUTPUT.write_text(text)
    print(f"Rackapp parts: {len(modules)} modules, {len(parts)} purchasing and factory lines")


if __name__ == "__main__":
    main()
