"""Generate and validate a new P1 board pair without overwriting existing files."""

import argparse
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from layout import BASE, NAMES, OUT, fixed


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def build(work, opts):
    here = Path(__file__).resolve().parent
    dest = opts.folder.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    os.environ["BMIX_OUTPUT"] = str(dest)
    run(
        "kicad-cli",
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "-o",
        work / "mix.xml",
        BASE / "B-MIX.kicad_sch",
    )
    run(sys.executable, here / "panel.py")
    compiler = os.environ.get("CXX", "clang++")
    if opts.place:
        run(compiler, "-std=c++17", "-O3", here / "place.cpp", "-o", work / "place")
    for i, name in enumerate(NAMES):
        layers = (2, 4)[i]
        board = dest / name / (name + ".kicad_pcb")

        def generate(phase, i=i, layers=layers):
            run(sys.executable, here / "pcb.py", work, i, layers, phase)

        def drc(name=name, board=board):
            run(
                "kicad-cli",
                "pcb",
                "drc",
                "--refill-zones",
                "--save-board",
                "--all-track-errors",
                "--exit-code-violations",
                "-o",
                work / (name + ".drc"),
                board,
            )

        with (work / (name + ".pos")).open("w") as stream:
            if opts.place:
                generate("geometry")
                with (work / (name + ".pl")).open() as source:
                    run(work / "place", i, (42, 39)[i], stdin=source, stdout=stream)
            else:
                locked = fixed()
                with (OUT / "Assembly.csv").open() as src:
                    for row in list(csv.reader(src))[1:]:
                        group, r, _, side, x, y, angle, _ = row
                        if group == name and r not in locked:
                            print(r, x, y, int(float(angle)) % 360, int(side == "B"), file=stream)
        generate("exchange")
        run(
            compiler,
            "-std=c++17",
            "-O3",
            "-DSIGNAL_LAYERS=" + str(2 + i),
            here / "route.cpp",
            "-o",
            work / "route",
        )
        with (work / (name + ".in")).open() as source:
            run(work / "route", work / (name + ".routes"), (555, 16)[i], stdin=source)
        generate("route")
        drc()
        run(sys.executable, here / "stitch.py", board)
        drc()
    run(sys.executable, here / "check.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New directory for the two PCB projects")
    parser.add_argument(
        "--place",
        action="store_true",
        help="Experiment with a fresh placement instead of reusing Assembly.csv",
    )
    with tempfile.TemporaryDirectory() as work:
        build(Path(work), parser.parse_args())
