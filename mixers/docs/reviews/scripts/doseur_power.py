"""Check the mixer Engine rail paths without crediting its In2 pours."""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import lib
from decouple import graph, pad_nodes
from power import all_paths


def report(board, net, bead, current_ma):
    # Use the same copper and via model as power.py. A full rail load at the
    # most resistive IC path is a screening case, not a loaded-board measurement.
    routes = graph(board, net)
    source = board.pad(bead, 2)
    assert source["net"] == net
    paths = all_paths(routes, pad_nodes(routes, source))
    loads = []
    pads = board.pads_by_net[net]
    for pad in pads:
        name = pad["ref"] + "." + pad["num"]
        candidates = [paths[n] for n in pad_nodes(routes, pad) if n in paths]
        assert candidates, (net, name, "no routed path from bead")
        if pad["ref"].startswith("U"):
            resistance, length = min(candidates)
            loads.append((resistance, length, name))
    resistance, length, worst = max(loads)
    (zone,) = [z for z in board.zones if z["net"] == net]
    area = zone["filled"]["In2.Cu"]["area_mm2"]
    print(f"{net} from {bead}.2 reaches all {len(pads)} pads by tracks. In2 fill {area:.1f} mm2.")
    print(f"  Highest IC path resistance at {worst}, {length:.1f} mm, {1000 * resistance:.1f} mOhm.")
    print(f"  Putting {current_ma} mA on that path alone gives {current_ma * resistance:.1f} mV.")


if __name__ == "__main__":
    scripts = Path(__file__).resolve().parent
    pcb = scripts.parents[2] / "modules/doseur/Engine/Engine.kicad_pcb"
    print("Engine", hashlib.sha256(pcb.read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory() as work:
        lib.OUT = work
        target = Path(work) / "dump/engine.json"
        target.parent.mkdir()
        subprocess.run(
            [os.environ["KICAD_PYTHON"], "-I", scripts / "dump.py", pcb, target],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        engine = lib.Board("engine")
        report(engine, "+12A", "FB701", 111)
        report(engine, "-12A", "FB702", 77)
