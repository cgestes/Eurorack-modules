"""Check that the saved boards match their review evidence. Writes nothing."""

from pathlib import Path
from projects import project
import json, hashlib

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
    assert (base / name).is_file(), name
for proof in ["trigger-tests", "capture-tests", "viewer-tests", "bench-checks", "player-tests"]:
    assert "PASS" in (base / "review" / (proof+".txt")).read_text()
for image in ("Rastouille-meter.uf2", "Rastouille-performance.uf2"):
    digest = hashlib.sha256((base / "performance" / image).read_bytes()).hexdigest()
    assert f"{digest}  {image}" in (base / "performance/tests.txt").read_text()
assert "135000 captured rises" in (base / "review/trigger-tests.txt").read_text()
print("PASS boards and review evidence match")
