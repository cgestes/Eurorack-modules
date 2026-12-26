"""First-article coupling screen. Report all conductors including power rails."""

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from assembly import NAMES, ROOT, write

scripts = ROOT.parent / "mixers/docs/reviews/scripts"
sys.path.insert(0, str(scripts))
import field

targets = {
    "Core": ["ADC_REF", "DAC_REF"] + [f"AIN{i}" for i in range(1, 9)],
    "Panel": ["ADC_A", "ADC_B"],
    "J": ["MOD1", "MOD2", "MOD3"],
}
supplies = {
    "GND",
    "+12A",
    "-12A",
    "3V3",
    "REF3",
    "V15",
    "VA5",
    "VIO3",
    "VSYS",
    "REG5",
    "POS_IN",
    "NEG_IN",
    "BOOST",
    "BIAS_X",
    "/FEED",
}


def run(dest):
    field.OUT = str(dest)
    (dest / "dump").mkdir(exist_ok=True)
    records = []
    for board, victims in targets.items():
        base = (
            ROOT / ("Rastouille-J" if board != "Panel" else "Rastouille") / "hardware"
        )
        if board == "Core":
            base = base / "host-68R"
        src = base / f"Rastouille-{board}" / f"Rastouille-{board}.kicad_pcb"
        tag = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
        subprocess.run(
            [
                os.environ["KP"],
                "-I",
                scripts / "dump.py",
                src,
                dest / "dump" / f"{tag}.json",
            ],
            check=True,
        )
        for net in victims:
            dx = 0.10 if board == "Core" else 0.125
            result = field.run(tag, net, margin=2, dx=dx)
            assert result["info"] == 0 and result["self_pF"] > 0
            for other, value in sorted(
                result["mutual_pF"].items(), key=lambda z: -z[1]
            ):
                records.append(
                    [
                        NAMES[board],
                        tag,
                        net,
                        dx,
                        round(result["self_pF"], 6),
                        other,
                        "rail" if other in supplies else "signal",
                        round(value, 6),
                    ]
                )
    write(
        ROOT / "JLCPCB_PCBA/Coupling.csv",
        [
            "Board",
            "PCB SHA256 prefix",
            "Victim",
            "Mesh mm",
            "Self pF",
            "Aggressor",
            "Class",
            "Mutual pF",
        ],
        records,
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp))
