"""P5 production schematic. Share the A2.10 circuit generator, keep older builds intact."""

import tempfile
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
P4 = ROOT / "boards/B-MIX-P4"
OUT = ROOT / "boards/B-MIX-P5"
SCH = OUT / "B-MIX"
sys.path.insert(0, str(HERE.parent))
import generate_kicad as g
from schematic import Board, Page, pin, rect, reg

ALIAS = {
    **{
        f"Net-(U{i}02{u}-+)": f"{signal}{i}"
        for i in range(1, 7)
        for u, signal in [("A", "LEVEL"), ("B", "RAMP")]
    },
    "Net-(C705-Pad1)": "METER_L",
    "Net-(C706-Pad1)": "METER_R",
    "Net-(D705-A)": "RED_L",
    "Net-(D706-A)": "RED_R",
}
STACK = {
    "J709": ("Face", "PinSocket", "A"),
    "J710": ("Face", "PinSocket", "C"),
    "J711": ("Engine", "PinHeader", "A"),
    "J712": ("Engine", "PinHeader", "C"),
}
ROWS = {
    "A": [
        "GND",
        "RF1L",
        "GND",
        "RF1R",
        "PEAK1",
        "+5C",
        "RF2L",
        "GND",
        "RF2R",
        "PEAK2",
        "GND",
        "RF3L",
        "GND",
        "RF3R",
        "PEAK3",
        "GND",
        "RF4L",
        "GND",
        "RF4R",
        "PEAK4",
        "GND",
        "RF5L",
        "GND",
        "RF5R",
        "PEAK5",
        "GND",
        "RF6L",
        "GND",
        "RF6R",
        "PEAK6",
        "OUT_L",
        "GND",
        "OUT_R",
        "BUS_L",
        "GND",
        "BUS_R",
    ],
    "C": [
        "GND",
        "LEVEL1",
        "+5C",
        "RAMP1",
        "GND",
        "GND",
        "LEVEL2",
        "GND",
        "RAMP2",
        "GND",
        "GND",
        "LEVEL3",
        "+5C",
        "RAMP3",
        "GND",
        "GND",
        "LEVEL4",
        "GND",
        "RAMP4",
        "GND",
        "GND",
        "LEVEL5",
        "METER_L",
        "RAMP5",
        "OK_R",
        "RED_R",
        "LEVEL6",
        "METER_R",
        "RAMP6",
        "OK_L",
        "RED_L",
        "+12A",
        "GND",
        "-12A",
        "GND",
        "GND",
    ],
}


def stack(b):
    for kind in ("PinHeader", "PinSocket"):
        reg(
            kind,
            "J",
            [(rect(-3, -72, 3, 72), [pin(i + 1, "~", -6, i * 4 - 70, leng=3) for i in range(36)])],
            f"Connector_{kind}_2.54mm:{kind}_1x36_P2.54mm_Vertical",
            False,
            False,
            (0, -76),
            (0, -74),
        )
    page = Page(
        b,
        "Stack",
        "P5    /    Board stack",
        "Two straight 1 x 36 rows at 2.54 mm. Pin 1 faces the top of each board. Match A to A and C to C.",
    )
    for ref, (board, kind, row) in STACK.items():
        x = 43 + (row == "C") * 150 + (board == "Engine") * 70
        page.obj(kind, x, 112, f"{board} {row}", ref=ref)
        for i, net in enumerate(ROWS[row]):
            page.left(x - 6, 42 + i * 4, "@" + net)
    page.txt(
        16,
        196,
        "Fit 8.5 mm sockets on the rear of Face and 2.5 mm headers on the front of Engine. Nominal gap 11 mm.",
    )
    page.txt(
        16,
        202,
        "P5 only. Red and green meter drives use row C. Ground separates OUT_L and OUT_R on row A.",
    )


def schematic():
    OUT.mkdir(exist_ok=True)
    b = Board("B-MIX", "Six-channel stereo mixer    /    P5    /    10 HP", g.INFO)
    for i in "123456":
        g.channel(b, i)
        p = b.pages[-1]
        p.wire((65, 188), (65, 177))
        p.label(65, 177, f">LEVEL=LEVEL{i}")
        p.wire((170, 154), (170, 148))
        p.label(170, 148, f">RAMP=RAMP{i}")
    g.summer(b, "M")
    p = b.pages[-1]
    for j, s in enumerate("LR"):
        x = 66 + 154 * j
        p.wire((x, 142), (x, 135))
        p.label(x, 135, "@METER_" + s)
    g.headphones(b, jack_probes=True)
    g.indicators(b)
    p = b.pages[-1]
    for j, s in enumerate("LR"):
        y = 95 + j * 41
        p.wire((232, y), (232, y - 7))
        p.label(232, y - 7, "@RED_" + s)
    g.links(b)
    g.supply(b, rear_probes=True)
    stack(b)
    q = b.pages[1:]
    g.index(
        b,
        [
            (32, 104, 56, q[:3]),
            (78, 104, 56, q[3:6]),
            (124, 155, 130, q[6:8]),
            (145, 155, 130, q[8:10]),
            (166, 103, 92, q[10:]),
        ],
        (
            "P5 only. Face J709 / J710 mate to Engine J711 / J712. See Stack for the pinout.",
            "A2.10 with 20 Engine rear pads. Check PH_L and PH_R at J703 tip and ring.",
        ),
    )
    with tempfile.TemporaryDirectory() as td:
        b.save(Path(td), {})
        shutil.copytree(Path(td) / "B-MIX", SCH, dirs_exist_ok=True)


def netlist(sch, dest):
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            str(dest),
            str(sch),
        ],
        check=True,
    )
    xml = ET.parse(dest)
    parts = {
        c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
        for c in xml.findall(".//components/comp")
    }
    pins = {
        (p.get("ref"), p.get("pin")): n.get("name") for n in xml.findall(".//nets/net") for p in n
    }
    return parts, pins


def verify(work):
    src = SCH / "B-MIX.kicad_sch"
    subprocess.run(
        ["kicad-cli", "sch", "erc", "--exit-code-violations", "-o", str(work / "P5.erc"), str(src)],
        check=True,
    )
    old, circuit = netlist(ROOT / "kicad/B-MIX/B-MIX.kicad_sch", work / "original.xml")
    new, pins = netlist(src, work / "P5.xml")
    assert len(old) == 594 and len(circuit) == 1554
    for ref, contact, net in [("TP9", "T", "PH_L"), ("TP10", "R", "PH_R")]:
        assert circuit.pop((ref, "1")) == circuit["J703", contact] == "/Headphones/" + net
        del old[ref]
    assert old["TP6"] == ("RAW_N", "MixerLocal:TestPad_1.0mm")
    old["TP6"] = ("RAW_N", "MixerLocal:TestPad_1.5mm")
    assert new.keys() == old.keys() | STACK.keys() and old.items() <= new.items()
    expect = {k: ALIAS.get(n, n) for k, n in circuit.items()}
    for ref, (_, _, row) in STACK.items():
        expect.update({(ref, str(i)): n for i, n in enumerate(ROWS[row], 1)})
    diff = [(k, n, pins.get(k)) for k, n in expect.items() if pins.get(k) != n]
    assert not diff and len(pins) == len(expect) == 1696, (len(diff), diff[:12])
    print("All 1552 retained A2.10 pins plus 144 stack pins match. TP9/10 use J703.")
    return new, pins


if __name__ == "__main__":
    schematic()
    with tempfile.TemporaryDirectory() as work:
        verify(Path(work))
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "export",
            "pdf",
            "-o",
            str(SCH / "B-MIX.pdf"),
            str(SCH / "B-MIX.kicad_sch"),
        ],
        check=True,
    )
