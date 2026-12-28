"""Collect a reviewed KiCad build once, then check the saved files against their checksums.

Usage: collect.py [build folder]. Without a folder it only checks.
"""

from pathlib import Path
import hashlib, shutil, sys

here = Path(__file__).resolve().parent
cad = here / "CAD"
expander = here.parents[1] / "mini-x"
x_cad = expander / "hardware"


def files(folder):
    return sorted(
        p
        for p in folder.rglob("*")
        if p.is_file()
        and not p.name.startswith((".", "~"))
        and p.suffix != ".kicad_prl"
        and "__pycache__" not in p.parts
    )


def manifest(folder):
    return "".join(
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(folder)}\n"
        for f in files(folder)
        if f.name != "SHA256SUMS"
    )


if len(sys.argv) > 1:
    src = Path(sys.argv[1]).resolve()
    assert "All 20 native schematic plots checked" in (src / "Checks.txt").read_text()
    assert len(list(src.glob("*/*.kicad_sch"))) == 20
    assert len(list(src.glob("*/*.kicad_pcb"))) == 5
    if cad.exists() or x_cad.exists():
        sys.exit("CAD already exists. Review the fresh build separately before replacing it.")
    shutil.copytree(src, cad, ignore=shutil.ignore_patterns("work", "*.kicad_prl", ".DS_Store"))
    for f in (src / "work").iterdir():
        if f.suffix == ".erc":
            shutil.copyfile(f, cad / (f.stem + "-ERC.txt"))
        if f.suffix == ".json":
            shutil.copyfile(f, cad / (f.stem + "-DRC.json"))
    x_cad.mkdir()
    for path in list(cad.iterdir()):
        if path.name.startswith(("Mini-D9X-X", "X-", "XFace", "XAxes")):
            path.rename(x_cad / path.name)
    for folder in (cad, x_cad):
        (folder / "SHA256SUMS").write_text(manifest(folder))

if not __debug__:
    sys.exit("Run with assertions enabled")
for folder in (cad, x_cad):
    assert (folder / "SHA256SUMS").read_text() == manifest(folder), folder
print("PASS", len(files(cad)) + len(files(x_cad)), "CAD files match their checksums")
