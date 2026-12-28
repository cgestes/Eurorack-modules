"""Compare Fable field runs on both P5 revisions, with the original P4 reference columns."""

import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[4] / "tools")]
from boardkit import field
from projects import PRODUCTS

OUT = PRODUCTS["B-MIX"]
BASE = "5469cda"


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


def baseline(path):
    return subprocess.check_output(
        ["git", "show", f"{BASE}:mixers/boards/B-MIX-P5/{path}"], cwd=OUT
    )


def boards():
    for name in ("Face", "Engine"):
        path = f"{name}/{name}.kicad_pcb"
        for rev, content in [(BASE, baseline(path)), ("rear", (OUT / path).read_bytes())]:
            yield name, rev, content, "p5-" + hashlib.sha256(content).hexdigest()[:8]


def summarize(work):
    # Join the raw fields on the victim, not on solver order. A blank entry
    # is below the solver reporting threshold, not necessarily zero coupling.
    fields = {}
    for name, rev, _, tag in boards():
        data = {}
        for file in sorted((work / "out/field").glob(tag + "__*__m2_d*.json")):
            d = json.loads(file.read_text())
            assert d["board"] == tag and d["info"] == 0 and d["victim"] not in data
            dx = float(file.stem.split("_d")[-1])
            data[d["victim"]] = (dx, {"self": d["self_pF"], **d["mutual_pF"]})
        assert len(data) == (52 if name == "Engine" else 4), (name, rev, len(data))
        fields[name, rev] = (tag, data)
    with (OUT / "Core/Rear-fields.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "Board",
                "Victim",
                "Grid mm",
                "Aggressor",
                "5469cda board SHA256 prefix",
                "5469cda pF",
                "Rear board SHA256 prefix",
                "Rear pF",
            ]
        )
        for name in ("Face", "Engine"):
            before, a = fields[name, BASE]
            after, b = fields[name, "rear"]
            assert a.keys() == b.keys()
            for v, (dx, old) in sorted(a.items()):
                d, new = b[v]
                assert dx == d
                for n in sorted(old.keys() | new.keys()):
                    writer.writerow(
                        [name, v, dx, n, before[3:], old.get(n, ""), after[3:], new.get(n, "")]
                    )
    _, engine = fields["Engine", "rear"]
    old = {v: m for v, (dx, m) in fields["Engine", BASE][1].items()}
    new = {v: m for v, (dx, m) in engine.items()}
    sys.path.insert(0, str(work / "scripts"))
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

    # P4 did not change. Carry over its historical results and independently
    # verify that this run reproduces the P5 front-pad values at displayed precision.
    head, *previous = csv.reader(baseline("Core/Coupling.csv").decode().splitlines())
    rows = []
    for group, who, signal, r in cases():
        prev = previous[len(rows)]
        assert prev[:3] == [group, " ".join(who), str(r)]
        before = read(old, who, signal, r)
        assert prev[6:] == list(map(str, before)), (who, prev[6:], before)
        rows.append([*prev[:6], *before, *read(new, who, signal, r)])
    assert len(rows) == len(previous)
    # These probes are near the opposite channel. Compare both directions
    # explicitly, including the headphone feeds on Face. No P4 values were
    # recorded for these rows in the original comparison.
    for family, name, victim, source, ohms in [
        ("Stereo bus", "Engine", "Net-(U708D-+)", "BUS_L", 20000),
        ("Stereo bus", "Engine", "Net-(U708B-+)", "BUS_R", 20000),
        ("Headphone feed", "Face", "HPT_L", "HPT_R", 8500),
        ("Headphone feed", "Face", "HPT_R", "HPT_L", 8500),
    ]:
        row = [family, victim, ohms, "", "", ""]
        for rev in (BASE, "rear"):
            field = fields[name, rev][1][victim][1]
            row.extend(read({victim: field}, [victim], source, ohms))
        rows.append(row)
    with (OUT / "Core/Coupling.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                *head[:6],
                "P5 5469cda aggressor",
                "Front pF",
                "Front dB",
                "P5 rear aggressor",
                "Rear pF",
                "Rear dB",
            ]
        )
        writer.writerows(rows)


def run(review, python, work):
    (work / "scripts").mkdir()
    (work / "out/dump").mkdir(parents=True)
    (work / "out/net").mkdir()
    shutil.copy(review / "scripts/xtalk.py", work / "scripts")
    field.OUT = str(work / "out")
    subprocess.run(
        [
            "kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
            "-o", work / "out/net/cl.xml", OUT / "Schematic/B-MIX.kicad_sch",
        ],
        check=True,
    )
    # Reuse only the node names and mesh steps from the published comparison.
    with (OUT / "Core/Rear-fields.csv").open() as stream:
        grids = {(r["Board"], r["Victim"], float(r["Grid mm"])) for r in csv.DictReader(stream)}
    assert len(grids) == 56
    for name, rev, content, tag in boards():
        pcb = work / (tag + ".kicad_pcb")
        pcb.write_bytes(content)
        subprocess.run(
            [python, "-I", Path(field.__file__).with_name("dump.py"), pcb, work / "out/dump" / (tag + ".json")],
            check=True,
        )
        for board, victim, dx in sorted(grids):
            if board != name:
                continue
            result = field.run(tag, victim, margin=2, dx=dx)
            assert result["info"] == 0, (name, rev, victim)
    summarize(work)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        run(Path(sys.argv[1]).resolve(), sys.argv[2], Path(td))
