"""Look up Economic PCBA feeder tiers for JLCPCB BOMs and write a CSV to stdout."""

import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("fees-2026-12-28.csv")
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2"


def snapshot():
    with SNAPSHOT.open(newline="") as src:
        items = list(csv.DictReader(src))
    parts = {p["JLCPCB"]: (p["MPN"], p["Economic tier"]) for p in items}
    if len(parts) != len(items) or any(
        tier not in {"Basic", "Preferred", "Extended"} for _, tier in parts.values()
    ):
        raise ValueError(f"{SNAPSHOT}: duplicate code or unknown tier")
    return parts


def lookup(code, mpn):
    # The exported order's "Lib Type" combines Preferred and ordinary Extended.
    body = json.dumps({"keyword": code, "currentPage": 1, "pageSize": 10})
    raw = subprocess.check_output(
        [
            "curl",
            "-fsSL",
            "--max-time",
            "20",
            "--retry",
            "2",
            "-H",
            "Content-Type: application/json",
            "--data",
            body,
            URL,
        ]
    )
    items = json.loads(raw)["data"]["componentPageInfo"]["list"]
    (item,) = [p for p in items if p["componentCode"] == code]
    return classify(item, code, mpn)


def classify(item, code, mpn):
    if (item["componentCode"], item["componentModelEn"]) != (code, mpn):
        raise ValueError(f"{code}: recheck supplier match for {mpn}")
    library = item["componentLibraryType"]
    preferred = item["preferredComponentFlag"]
    if library not in ("base", "expand") or not isinstance(preferred, bool):
        raise ValueError(f"{code}: unknown library tier")
    tier = "Basic" if library == "base" else "Preferred" if preferred else "Extended"
    return code, mpn, tier, item["stockCount"]


def catalogue(paths):
    parts = {}
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as src:
            for row in csv.DictReader(src):
                code, mpn = row["JLCPCB Part #"], row["Comment"]
                if (
                    not re.fullmatch(r"C[0-9]+", code)
                    or parts.setdefault(code, mpn) != mpn
                ):
                    raise ValueError(f"{path}: invalid or conflicting entry for {code}")
    if not parts:
        raise ValueError("Provide at least one populated BOM")
    return sorted(parts.items())


def output(rows):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["JLCPCB", "MPN", "Economic tier", "Stock"])
    writer.writerows(rows)


if __name__ == "__main__":
    result = []
    for code, mpn in catalogue(sys.argv[1:]):
        result.append(lookup(code, mpn))
        time.sleep(0.35)
    output(result)
