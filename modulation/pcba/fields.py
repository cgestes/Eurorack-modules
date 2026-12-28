"""First-article coupling screen. Report all conductors including power rails."""

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from assembly import LABELS, ROOT, write

sys.path.insert(0, str(ROOT.parent / "tools"))
from boardkit import field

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


def run(dest, panel_j=False, eco=False):
    field.OUT = str(dest)
    (dest / "dump").mkdir(exist_ok=True)
    records = []
    for board, victims in targets.items():
        if panel_j and board != "J":
            continue
        module = "rastouille" if board == "Panel" else "rastouille-j"
        base = ROOT / "modules" / module / "hardware"
        if board == "Core":
            base = base / "host-68R"
        src = base / f"Rastouille-{board}" / f"Rastouille-{board}.kicad_pcb"
        if eco:
            # S7.8 changes the gate reference and the high-impedance plug network.
            victims = victims + {
                "Core": ["FAST_REF"],
                "Panel": ["TRIP", "XD5", "XD6"],
                "J": ["XD5", "XD6"],
            }[board]
            src = (
                ROOT
                / "modules/rastouille/hardware"
                / f"Rastouille-Eco-{board}"
                / f"Rastouille-{board}.kicad_pcb"
            )
            if board == "J":
                src = base / "Rastouille-J-Set/Rastouille-J.kicad_pcb"
        if panel_j:
            # Model J1 after cutting the panel, in its original orientation.
            # Its through barrels retain annuli, with no inner routing or zones.
            copy = dest / src.name
            subprocess.run(
                [
                    os.environ["KP"],
                    "-I",
                    "-c",
                    (
                        "import pcbnew as p, sys; b=p.LoadBoard(sys.argv[1]); "
                        "b.SetCopperLayerCount(4); p.SaveBoard(sys.argv[2],b)"
                    ),
                    src,
                    copy,
                ],
                check=True,
            )
            src = copy
        tag = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
        subprocess.run(
            [
                os.environ["KP"],
                "-I",
                Path(field.__file__).with_name("dump.py"),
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
                        ("J1.2-4L" if board == "J" else f"{board}-S7.8")
                        if eco
                        else LABELS[board] + ("-4L" if panel_j else ""),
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
        ROOT / "modules/rastouille/hardware/review/eco/Coupling.csv"
        if eco
        else ROOT
        / "production"
        / ("Panel-J1-Coupling.csv" if panel_j else "Coupling.csv"),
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
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--eco", action="store_true", help="S7.8 host with DAC80504")
    mode.add_argument(
        "--panel-j", action="store_true", help="screen J1 on the four-layer panel stack"
    )
    parser.add_argument("work", type=Path, nargs="?")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        run(args.work or Path(tmp), args.panel_j, args.eco)
