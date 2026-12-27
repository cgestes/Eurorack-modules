"""Publish the three expansion schematics. Fail if KiCad loses visible wires."""

from pathlib import Path
import xml.etree.ElementTree as ET
import shutil

src = Path("work/plots")
plots = list(src.glob("*.svg"))
assert len(plots) == 20
for f in plots:
    groups = ET.parse(f).findall(".//{*}g")
    assert not any(
        "fill:none; stroke:none;" in g.get("style", "") and g.find("{*}path") is not None for g in groups
    ), f
for role in ["Core", "Panel", "X"]:
    suffix = "" if role == "X" else "-Expansion"
    shutil.copyfile(src / f"Mini-D9X-{role}{suffix}.svg", f"{role}-Expansion.svg")
with open("Checks.txt", "a") as out:
    out.write("All 20 native schematic plots checked for invisible wire groups.\n")
