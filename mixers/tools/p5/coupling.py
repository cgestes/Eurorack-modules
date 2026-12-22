"""Optional comparison with Fable's 29586de field data. Requires the independent review directory."""

import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "boards/B-MIX-P5"
PCB = OUT / "Engine/Engine.kicad_pcb"


def cases():
    yield "MX-5", ["Net-(U708B-+)"], "PK_L", 20000
    yield "MX-6", ["Net-(U501C-−)"], "POST4L", 68000
    for i in range(1, 7):
        yield "MX-7", [f"Net-(U{i}01D-−)"], f"/Channel_{i}/N_R", 20000
    for i in range(1, 7):
        yield "Left reference", [f"Net-(U{i}01B-−)"], f"/Channel_{i}/N_L", 20000
    for side, unit in [("L", "B"), ("R", "D")]:
        for supply in ["+12A", "-12A", "+5C"]:
            yield "Rail sum " + side, [f"Net-(U{i}01{unit}-−)" for i in range(1, 7)], supply, 20000
    for ic in "146":
        for unit in "ABCD":
            yield "VCA input", [f"Net-(U70{ic}{unit}-IN)"], "max other channel", 20000
    for unit in "AC":
        yield "Bus sum", [f"Net-(U708{unit}-−)"], "max rail", 10000
    for unit in "BD":
        yield "Bus positive input", [f"Net-(U708{unit}-+)"], "max rail", 20000


def summarize(review, work):
    digest = hashlib.sha256(PCB.read_bytes()).hexdigest()
    tag = "p5-" + digest[:8]

    def data(folder, key):
        result = {}
        for file in folder.glob(key + "__*__m2_d0.05.json"):
            d = json.loads(file.read_text())
            assert d["board"] == key and d["info"] == 0
            result[d["victim"]] = d["mutual_pF"]
        return result

    old = data(review / "out/field", "p4-engine")
    new = data(work / "out/field", tag)
    sys.path.insert(0, str(review / "scripts"))
    from xtalk import classify

    def read(items, who, signal, r):
        if signal.startswith("max "):
            (victim,) = who

            def take(n):
                if signal == "max rail":
                    return n in ("+12A", "-12A", "+5C")
                kind, ch, _ = classify(n)
                return (
                    kind in ("audio_pre", "audio_post", "bus", "phones")
                    and ch != classify(victim)[1]
                )

            c, src = max(((c, n) for n, c in items[victim].items() if take(n)), default=(0, ""))
        else:
            c = sum(items[v].get(signal, 0) for v in who)
            src = signal
        gain = round(20 * math.log10(2 * math.pi * 20000 * r * c * 1e-12), 2) if c else ""
        return [src, round(c, 8), gain]

    rows = []
    for group, who, signal, r in cases():
        rows.append(
            [group, " ".join(who), r, *read(old, who, signal, r), *read(new, who, signal, r)]
        )
    with (OUT / "Core/Coupling.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "Check",
                "Victims",
                "Ohms",
                "P4 29586de aggressor",
                "P4 pF",
                "P4 dB",
                "P5 " + digest[:8] + " aggressor",
                "P5 pF",
                "P5 dB",
            ]
        )
        writer.writerows(rows)


def run(review, python, work):
    # The solver caches a result by board key and victim. Isolate that cache.
    (work / "scripts").mkdir()
    (work / "out/dump").mkdir(parents=True)
    tag = "p5-" + hashlib.sha256(PCB.read_bytes()).hexdigest()[:8]
    shutil.copy(review / "scripts/field.py", work / "scripts")
    subprocess.run(
        [python, "-I", review / "scripts/dump.py", PCB, work / "out/dump" / (tag + ".json")],
        check=True,
    )
    sys.path.insert(0, str(work / "scripts"))
    import field

    for victim in sorted({v for _, vs, _, _ in cases() for v in vs}):
        field.run(tag, victim, margin=2, dx=0.05)
    summarize(review, work)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        run(Path(sys.argv[1]).resolve(), sys.argv[2], Path(td))
