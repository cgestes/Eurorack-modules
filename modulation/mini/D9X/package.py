"""Collect reviewed KiCad files once, then zip an editable project for local review."""

from pathlib import Path
import hashlib, shutil, sys, zipfile

here = Path(__file__).resolve().parent
cad = here / "CAD"
archive = here / "Mini-Rastouille-D9X-editable.zip"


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
    if cad.exists():
        sys.exit("CAD already exists. Review the fresh build separately before replacing it.")
    shutil.copytree(src, cad, ignore=shutil.ignore_patterns("work", "*.kicad_prl", ".DS_Store"))
    for f in (src / "work").iterdir():
        if f.suffix == ".erc":
            shutil.copyfile(f, cad / (f.stem + "-ERC.txt"))
        if f.suffix == ".json":
            shutil.copyfile(f, cad / (f.stem + "-DRC.json"))
    (cad / "SHA256SUMS").write_text(manifest(cad))
assert (cad / "SHA256SUMS").read_text() == manifest(cad)
root = "Mini-Rastouille-D9X/"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in files(cad):
        z.write(f, root + str(f.relative_to(here)))
    for f in (
        "README.md",
        "Mini-Rastouille-X.html",
        "Mini-Rastouille-X.png",
        "Mini-Rastouille-X-patched.png",
        "mini_x.h",
        "check_bits.cpp",
    ):
        z.write(here / f, root + f)
    for f in ("DESIGN-CHECKLIST.md", "PCB-DESIGN.md"):
        z.write(here.parents[2] / f, root + f)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for f in files(cad):
        assert z.read(root + str(f.relative_to(here))) == f.read_bytes()
    print(archive, len(z.namelist()), "entries, CAD matched byte for byte")
