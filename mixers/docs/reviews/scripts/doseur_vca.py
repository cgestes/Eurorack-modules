"""Recompute supply coupling to the twelve SSI2164 inputs on the saved P5 Engine."""

import csv
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(repo / "tools"))
from boardkit import field

engine = repo / "mixers/modules/doseur/Engine/Engine.kicad_pcb"
key = hashlib.sha256(engine.read_bytes()).hexdigest()
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["Engine SHA256", "Input", "+12A fF", "-12A fF", "+5C fF", "POST3R fF"])
with tempfile.TemporaryDirectory() as work:
    field.OUT = work
    dump = Path(work) / "dump"
    dump.mkdir()
    subprocess.run(
        [
            os.environ["KICAD_PYTHON"],
            "-I",
            Path(field.__file__).with_name("dump.py"),
            engine,
            dump / (key + ".json"),
        ],
        check=True,
        stdout=sys.stderr,
    )
    for ic in (701, 704, 706):
        for unit in "ABCD":
            victim = f"Net-(U{ic}{unit}-IN)"
            result = field.run(key, victim, margin=2, dx=0.05, quiet=True)
            assert result["info"] == 0 and result["victim"] == victim
            mutual = result["mutual_pF"]
            writer.writerow(
                [key, victim]
                + [
                    round(1000 * mutual[n], 4) if n in mutual else ""
                    for n in ("+12A", "-12A", "+5C", "POST3R")
                ]
            )
