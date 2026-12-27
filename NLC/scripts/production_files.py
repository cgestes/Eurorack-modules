"""Locations of released factory inputs, independent of the CAD layout."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "tools"))
import gerbers


def job(slug, kind):
    group = {"electronics": "boards", "panel": "faceplates"}[kind]
    return ROOT / "production" / group / slug


def assembly_file(root, slug, name):
    if name in (f"{slug}-BOM.csv", f"{slug}-CPL.csv"):
        collection = root.parents[1] if root.parent.name == "modules" else root.parent
        return collection / "production/boards" / slug / name
    return root / "output/pcba" / name
