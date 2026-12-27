"""Bundle the editable project and evidence. This does not generate production files."""

from pathlib import Path
from projects import project
import json, hashlib, zipfile

if not __debug__:
    raise SystemExit("Run with assertions enabled")
base = Path(__file__).parent.resolve()
manifest = json.loads((base / "review/layout-checks.json").read_text())
for k in ("Core", "Panel", "X"):
    case = manifest[k]
    board = project(f"Rastouille-{k}") / f"Rastouille-{k}.kicad_pcb"
    assert hashlib.sha256(board.read_bytes()).hexdigest() == case["board_sha256"]
    assert not any(case["drc"].values())
    assert (
        case["solder_pad_vias"]["offenders"] == []
        and case["solder_pad_vias"]["tightest_hole_to_smd_pad_mm"] >= 0.2
    )
    assert case["in1_filled_regions"] == 1
    method = case["solder_pad_vias"]
    assert method["pad_polygon_error_mode"]=="ERROR_OUTSIDE"
    assert method["pad_polygon_max_error_mm"]==.001 and method["comparison_tolerance_mm"]==0
    assert method["minimum_required_hole_to_pad_mm"]==.15 and method["vias_in_smd_pads"]==0
    assert method["tightest_hole_to_smd_pad_mm"]<100
assert manifest["stack_contacts"]==70 and manifest["harness_contacts"]==14
fit=json.loads((base/"review/fit.json").read_text())
assert fit["x_sha256"]==manifest["X"]["board_sha256"]
assert fit["face_sha256"]==hashlib.sha256((project("Rastouille-X-Face")/"Rastouille-X-Face.kicad_pcb").read_bytes()).hexdigest()
assert not json.loads((base/"review/Face-drc.json").read_text())["violations"]
files = [
    x
    for x in base.rglob("*")
    if x.is_file()
    and not any(i.startswith(".") or i == "__pycache__" for i in x.relative_to(base).parts)
    and x.suffix.lower() not in {".lib", ".zip", ".kicad_prl", ".pyc", ".bak", ".lck"}
    and not x.name.startswith("~")
]
for name in (
    "review/Rastouille-S7.5.pdf", "review/Face-axes.csv", "review/Face.png",
    "Rastouille-Face/Rastouille-Face.kicad_pcb",
    "review/Rastouille-routing.html", "review/viewer-tests.txt",
    "review/Rastouille-capture.html", "review/capture.png", "review/capture-tests.txt",
    "review/trigger-tests.txt", "test_capture.py", "bench/phase.cpp", "bench/preview.cpp",
    "review/X-fit.pdf", "review/x-tests.txt", "review/erc.txt",
    "review/front.png", "review/player-tests.txt", "review/bench-checks.txt",
    "Harness.csv", "Stack.csv", "BOM.csv", "README.md", "bench/README.md",
    "bench/Rastouille-S7.5-diagnostic.uf2",
    "performance/Rastouille-performance.uf2", "performance/Rastouille-meter.uf2",
    "performance/README.md", "performance/check.sh", "performance/calibrate.py",
    "performance/tests.txt",
):
    assert base / name in files, name
for proof in ["trigger-tests", "capture-tests", "viewer-tests", "bench-checks", "player-tests"]:
    assert "PASS" in (base / "review" / (proof+".txt")).read_text()
for image in ("Rastouille-meter.uf2", "Rastouille-performance.uf2"):
    digest = hashlib.sha256((base / "performance" / image).read_bytes()).hexdigest()
    assert f"{digest}  {image}" in (base / "performance/tests.txt").read_text()
assert "135000 captured rises" in (base / "review/trigger-tests.txt").read_text()
prefix = "Rastouille-S7.5"
dest = base / (prefix + "-editable.zip")
members = {x.relative_to(base).as_posix(): x for x in files}
if not (base / "player").exists():
    expander = base.parents[1] / "rastouille-x"
    for folder in ("Rastouille-X", "Rastouille-X-Face"):
        for source in project(folder).rglob("*"):
            if source.is_file() and not source.name.startswith(("~", ".")) and (
                source.suffix in {".kicad_pro", ".kicad_sch", ".kicad_pcb", ".kicad_mod", ".kicad_dru", ".kicad_sym"}
                or source.name in {"sym-lib-table", "fp-lib-table"}
            ):
                members[source.relative_to(expander / "hardware").as_posix()] = source
    for name in (
        "Rastouille.html",
        "Rastouille-X.html",
        "Rastouille-X.png",
        "check_expander.cjs",
        "check_expander.cpp",
        "check.cpp",
        "check_encoder.cpp",
        "check_cv.cpp",
        "check_shapes.cpp",
        "check_screen.cpp",
        "check_ping.cpp",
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
        # Mirror the checkout so the same build and test commands work after extraction.
        folder = "images" if name.endswith(".png") else "" if name.startswith("Rastouille") else "src"
        path = Path(folder) / name
        if name.endswith(".html"):
            source = (base.parent / "Rastouille.html").resolve().with_name(name)
        elif name == "Rastouille-X.png":
            source = expander / name
        else:
            source = base.parent / path
        members["player/" + path.as_posix()] = source
assert "player/Rastouille.html" in members and "player/src/pitch.h" in members
assert "player/Rastouille-X.html" in members
# Archive paths resolve from the extracted root. The source copy points to the shared player.
def data(name,source):
    content=source.read_bytes()
    if name=="README.md":
        content=content.replace(b"](../../rastouille-x/hardware/", b"](")
        content=content.replace(b"](../../../prototypes/Rastouille-X.html)", b"](player/Rastouille-X.html)").replace(b"](../src/voice.h)", b"](player/src/voice.h)")
    if name=="performance/README.md":
        content=content.replace(b"[J1 looper](../../../rastouille-j/hardware/looper/README.md)", b"J1 looper (separate distribution)")
    return content
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=8) as archive:
    for name, source in sorted(members.items()):
        archive.writestr(prefix + "/" + name,data(name,source))
with zipfile.ZipFile(dest) as archive:
    assert archive.testzip() is None
    for name, source in members.items():
        assert archive.read(prefix + "/" + name) == data(name,source)
    print(dest.name, len(members), "files verified")
