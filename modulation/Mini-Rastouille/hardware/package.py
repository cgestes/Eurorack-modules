"""Collect reviewed KiCad files once, then zip an editable project for local review."""

from pathlib import Path
import hashlib, shutil, sys, zipfile

here = Path(__file__).resolve().parent
cad = here / "CAD"
expander = here.parents[1] / "Mini-Rastouille-X"
x_cad = expander / "hardware"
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
root = "Mini-Rastouille-D9X/"
members = {}
for folder in (cad, x_cad):
    assert (folder / "SHA256SUMS").read_text() == manifest(folder)
    for src in files(folder):
        members[src.relative_to(here.parents[1])] = src
for name in ("README.md", "Mini-Rastouille-X.html", "Mini-Rastouille-X.png",
             "Mini-Rastouille-X-patched.png", "mini_x.h", "check_bits.cpp"):
    members[Path(expander.name) / name] = expander / name
for name in ("DESIGN-CHECKLIST.md", "PCB-DESIGN.md"):
    members[Path(name)] = here.parents[2] / name
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, src in members.items():
        z.write(src, root + name.as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name, src in members.items():
        assert z.read(root + name.as_posix()) == src.read_bytes()
    print(archive, len(z.namelist()), "entries, CAD matched byte for byte")
