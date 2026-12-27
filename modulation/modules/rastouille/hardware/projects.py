"""Locate S7.5 projects in the source tree, editable ZIP or scratch rebuild."""
from pathlib import Path


def project(name):
    here = Path(__file__).resolve().parent
    if name in ("Rastouille-X", "Rastouille-X-Face") and not (here / "Rastouille-X").is_dir():
        return here.parents[1] / "rastouille-x" / "hardware" / name
    return here / name
