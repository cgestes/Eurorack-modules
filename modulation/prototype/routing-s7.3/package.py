"""Bundle the editable project and evidence. This does not generate production files."""

from pathlib import Path
import json, hashlib, zipfile

if not __debug__:
    raise SystemExit("Run with assertions enabled")
base = Path(__file__).parent.resolve()
manifest = json.loads((base / "review/layout-checks.json").read_text())
for k in ("Core", "Panel"):
    case = manifest[k]
    board = base / f"Rastouille-{k}" / f"Rastouille-{k}.kicad_pcb"
    assert hashlib.sha256(board.read_bytes()).hexdigest() == case["board_sha256"]
    assert not any(case["drc"].values())
    assert (
        case["solder_pad_vias"]["offenders"] == []
        and case["solder_pad_vias"]["tightest_hole_to_smd_pad_mm"] >= 0.2
    )
    assert case["in1_filled_regions"] == 1
files = [
    x
    for x in base.rglob("*")
    if x.is_file()
    and not any(i.startswith(".") or i == "__pycache__" for i in x.relative_to(base).parts)
    and x.suffix.lower() not in {".lib", ".zip", ".kicad_prl", ".pyc", ".bak", ".lck"}
    and not x.name.startswith("~")
]
for name in (
    "review/Rastouille-S7.3.pdf",
    "review/Rastouille-simulation.html",
    "review/Rastouille-routing.html",
    "review/simulation/pitch.csv",
    "review/simulation/pitch-capture.csv",
    "review/simulation/repeat.csv",
    "review/simulation/clock.csv",
    "review/simulation/rails.csv",
    "bench/Rastouille-S7.3-diagnostic.uf2",
):
    assert base / name in files, name
prefix = "Rastouille-S7.3"
dest = base / (prefix + "-editable.zip")
members = {x.relative_to(base).as_posix(): x for x in files}
if not (base / "player").exists():
    for name in (
        "Rastouille.html",
        "Rastouille-modes.html",
        "Rastouille-shapes.html",
        "Rastouille-pitch.png",
        "preview.in.html",
        "modes.in.html",
        "shapes.in.html",
        "shape-names.js",
        "voice.h",
        "pitch.h",
        "shapes.h",
        "ping.h",
        "screen.h",
        "monitor.h",
        "encoder.h",
        "browser.cpp",
        "check_pitch.cpp",
        "check_player.cjs",
        "build_preview.py",
    ):
        members["player/" + name] = base.parent / name
assert "player/Rastouille.html" in members and "player/pitch.h" in members
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=8) as archive:
    for name, source in sorted(members.items()):
        archive.write(source, prefix + "/" + name)
with zipfile.ZipFile(dest) as archive:
    assert archive.testzip() is None
    for name, source in members.items():
        assert archive.read(prefix + "/" + name) == source.read_bytes()
    print(dest.name, len(members), "files verified")
