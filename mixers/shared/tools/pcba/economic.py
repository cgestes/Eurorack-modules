"""Rebuild one Economic pair from the shared schematic and reviewed placement."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import ARCHIVE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", choices=["P3", "P4"], default="P3")
    rev = parser.parse_args().revision
    here = Path(__file__).resolve().parent
    target = ARCHIVE / f"B-MIX-{rev}"
    tables = target / "Core"
    with tempfile.TemporaryDirectory() as td:
        core = Path(td) / "Core"
        env = dict(os.environ, BMIX_ECONOMIC="P4" if rev == "P4" else "1", BMIX_OUTPUT=str(core))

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
        if rev == "P4":
            from check_economic import check
            from probes import draw_probes

            shutil.copyfile(core / "Test-points.csv", tables / "Test-points.csv")
            check(target)
            draw_probes(target)


if __name__ == "__main__":
    main()
