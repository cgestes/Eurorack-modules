"""Replay the expanders with the selected routes. Rebuild into a fresh output directory by default."""

import os, subprocess, sys
from pathlib import Path
import tempfile

here = Path(__file__).resolve().parent
kpython = os.environ.get(
    "KICAD_PYTHON",
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3",
)


def call(*args):
    subprocess.run(args, check=True)


def replay(module, w):
    output = Path(os.environ["EXPANDER_BOARDS"]) / module
    assert module in ("B-CV", "B-SEND") and not output.exists(), output
    call(sys.executable, here / "project.py", module, w)
    for name in ["Face", "Engine"]:
        call(kpython, here / "cores.py", module, w, name, "route")
        call(
            "kicad-cli",
            "pcb",
            "drc",
            "--refill-zones",
            "--save-board",
            "--all-track-errors",
            "--exit-code-violations",
            "-o",
            w / (name + ".drc"),
            output / name / (name + ".kicad_pcb"),
        )
    call(kpython, here / "panelize.py", module, w, "panel")
    call(kpython, here / "release.py", module, w)


if __name__ == "__main__":
    dest = Path(sys.argv[2]).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    os.environ["EXPANDER_BOARDS"] = str(dest)
    with tempfile.TemporaryDirectory() as work:
        replay(sys.argv[1], Path(work))
