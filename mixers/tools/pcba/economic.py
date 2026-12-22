"""Rebuild P3 from the common schematic, reviewed placement and unchanged P1 Face."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    here = Path(__file__).resolve().parent
    target = here.parents[1] / "boards" / "B-MIX-P3"
    tables = target / "Core"
    with tempfile.TemporaryDirectory() as td:
        core = Path(td) / "Core"
        env = dict(os.environ, BMIX_ECONOMIC="1", BMIX_OUTPUT=str(core))

        def run(*args):
            subprocess.run([str(s) for s in args], check=True, env=env)

        run(sys.executable, here.parent / "stack" / "build.py", core)
        run(sys.executable, here / "carrier.py")
        for board in ["Face", "Engine"]:
            run(
                "kicad-cli",
                "pcb",
                "drc",
                "--refill-zones",
                "--save-board",
                "--all-track-errors",
                "--exit-code-violations",
                "-o",
                core / (board + ".drc"),
                target / board / (board + ".kicad_pcb"),
            )
        run(sys.executable, here / "order.py")
        for name in ("Assembly.csv", "Stack.csv", "Bypass.csv", "Validation.json"):
            shutil.copyfile(core / name, tables / name)


if __name__ == "__main__":
    main()
