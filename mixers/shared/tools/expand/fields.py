"""Measure local capacitive coupling with the independent review's dump.py and field.py."""

import csv, os, sys, tempfile, subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import PRODUCTS


def cases(module):
    if module == "B-CV":
        for i in "123456":
            for polarity, sections in (("−", "ABCD"), ("+", "B")):
                for section in sections:
                    yield "Engine", f"Net-(U{i}01{section}-{polarity})", 0.075
    else:
        for i in "456":
            for polarity, sections in (("−", "ABCD"), ("+", "BD")):
                for section in sections:
                    yield "Face", f"Net-(U{i}01{section}-{polarity})", 0.05
        for i in "123":
            for section in "ABCD":
                yield "Engine", f"Net-(U{i}01{section}-+)", 0.05


def solve(args):
    scripts, work, name, victim, step = args
    sys.path.insert(0, str(scripts))
    import field

    field.OUT = str(work)
    # The historical solver sanitises both + and minus to '_'. Separate keys
    # keep the positive and negative inputs of one section independent.
    key = name + ("-positive" if "+" in victim else "-negative")
    result = field.run(key, victim, 2.0, step, quiet=True)
    assert result["victim"] == victim and result["info"] == 0
    return result


def report(module, results):
    assert len(results) == 30
    with (PRODUCTS[module] / "Core/Coupling.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["Board", "Input", "Mesh mm", "Self pF", "Coupled net", "Mutual fF"])
        for (name, node, step), r in zip(cases(module), results):
            assert r["victim"] == node and r["info"] == 0
            values = r["mutual_pF"]
            for other, c in sorted(values.items()):
                writer.writerow(
                    [name, node, step, round(r["self_pF"], 5), other, round(1000 * c, 4)]
                )


def check(module, scripts, work):
    tasks = []
    for name in {name for name, _, _ in cases(module)}:
        folder = work / "dump"
        folder.mkdir(exist_ok=True)
        source = PRODUCTS[module] / name / (name + ".kicad_pcb")
        data = folder / (name + "-positive.json")
        subprocess.run(
            [os.environ["KICAD_PYTHON"], "-I", "-B", scripts / "dump.py", source, data], check=True
        )
        (folder / (name + "-negative.json")).write_bytes(data.read_bytes())
    for name, node, step in cases(module):
        tasks.append((scripts, work, name, node, step))
    with ProcessPoolExecutor(max_workers=3) as pool:
        report(module, list(pool.map(solve, tasks)))


if __name__ == "__main__":
    scripts = Path(sys.argv[1]).resolve()
    for module in ("B-CV", "B-SEND"):
        with tempfile.TemporaryDirectory() as work:
            check(module, scripts, Path(work))
