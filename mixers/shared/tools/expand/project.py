"""Production copies of the expander circuits. Run from mixers with the module as argument."""

import os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "p5")]
from projects import PRODUCTS, circuit, install_schematic
import generate_kicad as g
import schematic as sch
from schematic import Board, Page, pin, rect, reg
from design import netlist

MODULE = sys.argv[1]
assert MODULE in ("B-CV", "B-SEND")
CV = MODULE == "B-CV"
REV = g.v.EXPANDER_REV[MODULE]
TITLE_REV = g.v.REVISIONS[MODULE] + "   " + REV
PRODUCT = g.v.DISPLAY[MODULE]
if "EXPANDER_BOARDS" in os.environ:
    OUT = Path(os.environ["EXPANDER_BOARDS"]) / MODULE
else:
    OUT = PRODUCTS[MODULE]
SCH = OUT / "Schematic"
BASE = circuit(MODULE)
W = 39.57 if CV else 70.05
EDGE = (0.20, 9.25, round(0.2 + W, 4), 119.25)
NAMES = ("Face", "Engine")
RAILS = ("GND", "+5C", "+12A", "-12A")
RAW = ("/Supply/RAW_P", "/Supply/RAW_N", "Net-(Q701-S)", "Net-(Q702-S)")
if CV:
    ROWS = [
        [s for i in "123456" for s in ("K" + i, "GND", "BAL" + i, "GND", "VC" + i, "+5C")],
        ["GND", "GND", "+5C", "GND"] * 3,
    ]
    ALIAS = {f"/Control_{i}/{net}": net + i for i in "123456" for net in ("K", "BAL", "VC")}
    PROBES = ["+12A", "+5C", "GND", "/Supply/RAW_P", "VMID", "VKNEE"] + ["CV" + s for s in g.PAIRS]
    STACKPOS = [(17.2, 13, 0), (5.6, 116, 90)]
    IDC = [(33.47, 38), (33.47, 88)]
    BYPASS = {
        **{(f"U{i}01", "4"): f"C{i}05" for i in "123456"},
        ("U701", "1"): "C707",
        ("U701", "3"): "C708",
    }
else:
    ROWS = [
        [
            s
            for i in "123456"
            for s in ("TAP" + i + "L", "GND", "TAP" + i + "R", "GND", "GND", "GND")
        ],
        "GND GND UPAL GND UPAR GND UPBL GND UPBR GND UPCL GND UPCR GND UP_REF GND DNAL GND DNAR GND DNBL GND DNBR GND DNCL GND DNCR GND PK_C GND GREEN_C OK_C RED_C GND GND GND".split(),
    ]
    for pos, val in {
        11: "+12A",
        17: "-12A",
        23: "PK_A",
        24: "PK_B",
        29: "GREEN_A",
        30: "OK_A",
        32: "RED_A",
        34: "GREEN_B",
        35: "OK_B",
        36: "RED_B",
    }.items():
        assert ROWS[0][pos - 1] == "GND"
        ROWS[0][pos - 1] = val
    ALIAS = {
        f"/Sends_{j}_{j+1}/TAP_{k+1}{s}": f"TAP{j+k}{s}"
        for j in (1, 3, 5)
        for k in range(2)
        for s in "LR"
    }
    for i, c in enumerate("ABC"):
        ALIAS[f"Net-(D{701+i}-A)"] = "RED_" + c
        ALIAS[f"Net-(D{403+i*100}-K)"] = "GREEN_" + c
    PROBES = ["+12A", "-12A", "+5C", "GND", "/Supply/RAW_P", "/Supply/RAW_N"] + [
        "DN" + c + s for c in "ABC" for s in "LR"
    ]
    STACKPOS = [(18.9, 12, 0), (66, 12, 0)]
    IDC = [(7.5, 33), (57, 33), (7.5, 76), (57, 76), (35.4, 103)]
    BYPASS = {
        (f"U{i}01", k): f"C{i}0{j+(5 if i>=4 else 0)}"
        for i in range(1, 7)
        for k, j in [("4", 1), ("11", 2)]
    }
    BYPASS.update(
        {
            ("U701", "4"): "C715",
            ("U702", "8"): "C716",
            ("U703", "14"): "C717",
            ("U704", "8"): "C718",
            ("U705", "1"): "C712",
            ("U705", "3"): "C713",
        }
    )
STACK = {
    f"J{709+2*j+i}": (board, kind, i)
    for j, (board, kind) in enumerate(zip(NAMES, ("PinSocket", "PinHeader")))
    for i in range(2)
}


def side(ref):
    if ref in STACK:
        return STACK[ref][0]
    if ref.startswith("TP"):
        return "Engine"
    typ, k, num = re.fullmatch(r"([A-Z]+)(\d)(\d\d)", ref).groups()
    i, j = int(k), int(num)
    face = typ == "RV" or (typ == "J" and i != 7)
    if CV:
        face |= i != 7 and ((typ == "R" and j <= 2) or (typ == "D" and j == 1))
    else:
        face |= (
            i in (4, 5, 6)
            and (typ in ("U", "D") or (typ == "C" and j != 5) or (typ == "R" and j <= 32))
        ) or (typ == "D" and i == 7)
    return "Face" if face else "Engine"


def stack(b):
    page = Page(
        b,
        "Stack",
        "Board stack    /    " + REV,
        "Fit 8.5 mm sockets at the rear of Face and 2.5 mm headers on the front of Engine. Match square pads. Gap 11 mm.",
    )
    for ref, (board, kind, i) in STACK.items():
        row = ROWS[i]
        n = len(row)
        part = kind + str(n)
        reg(
            part,
            "J",
            [
                (
                    rect(-3, -2 * n, 3, 2 * n),
                    [pin(k + 1, "~", -6, k * 4 - (n - 1) * 2, leng=3) for k in range(n)],
                )
            ],
            f"Connector_{kind}_2.54mm:{kind}_1x{n:02}_P2.54mm_Vertical",
            False,
            False,
            (0, -2 * n - 4),
            (0, -2 * n - 2),
        )
        x = 43 + i * 120 + (board == "Engine") * 56
        page.obj(part, x, 42 + (n - 1) * 2, f"{board} {i+1}", ref=ref)
        for k, net in enumerate(row):
            page.left(x - 6, 42 + k * 4, "@" + net)
    page.heading(252, 36, "Engine rear")
    for num, net in enumerate(PROBES, 1):
        if "/" in net:
            continue
        y = 36 + num * 8
        page.obj("Probe", 287, y, net, ref=f"TP{num}", fp="MixerLocal:TestPad_1.5mm")
        page.left(284, y, "@" + net)
    page.txt(
        16,
        202,
        "The raw supply pads are on the Supply sheet. All test pads are bare, with no paste or fitted parts.",
    )


def schematic():
    b = Board(
        MODULE,
        REV + "    /    " + ("Balance and VCA    /    8 HP" if CV else "Stereo sends    /    14 HP"),
        g.INFO,
    )
    b.small_passives = True
    if CV:
        for i in "123456":
            g.control(b, i)
            p = b.pages[-1]
            for x, y, n in [(39, 48, "K"), (82, 43, "BAL"), (172, 43, "VC")]:
                p.wire((x, y), (x, y - 6))
                p.label(x, y - 6, ">" + n + "=" + n + i)
    else:
        for j in (1, 3, 5):
            g.sends(b, j)
            p = b.pages[-1]
            for k in (0, 1):
                for a, s in enumerate("LR"):
                    y = 58 + k * 86 + a * 35
                    p.right(66, y, f">TAP_{k+1}{s}=TAP{j+k}{s}", 5)
        for c in "ABC":
            g.summer(b, c)
            p = b.pages[-1]
            p.right(148, 159, "<LAMP=GREEN_" + c, 4)
        g.indicators(b)
        for j, c in enumerate("ABC"):
            y = 95 + 41 * j
            p = b.pages[-1]
            p.wire((232, y), (232, y - 7))
            p.label(232, y - 7, "@RED_" + c)
    g.links(b)
    g.supply(b)
    p = next(p for p in b.pages if p.file == "Supply")
    for j, net in enumerate(PROBES, 1):
        if "/" in net:
            x = 36 + 40 * int(net.endswith("N"))
            p.obj("Probe", x, 150, net.split("/")[-1], ref=f"TP{j}", fp="MixerLocal:TestPad_1.5mm")
            p.left(x - 3, 150, net.split("/")[-1])
    stack(b)
    q = b.pages[1:]
    if CV:
        rows = [(38, 104, 50, q[:3]), (84, 104, 50, q[3:6]), (144, 103, 84, q[6:])]
    else:
        rows = [(34, 104, 49, q[:3]), (109, 104, 49, q[3:6]), (167, 61, 57, q[6:])]
    # Keep index captions inside their sheet boxes, preserving the full headings inside.
    for child in q:
        if not child.io:
            child.title = child.title.split("    /")[0]
    g.index(
        b,
        rows,
        (
            REV + "    /    Match Face and Engine by the two numbered rows. Use the original pin-for-pin Doseur cables.",
        ),
    )
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        b.save(Path(td), {})
        install_schematic(Path(td) / MODULE, SCH)


def verify(work):
    src = SCH / (MODULE + ".kicad_sch")
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "erc",
            "--exit-code-violations",
            "-o",
            str(work / (MODULE + ".erc")),
            str(src),
        ],
        check=True,
    )
    old, circuit = netlist(BASE / src.name, work / (MODULE + ".xml"))
    new, pins = netlist(src, work / (MODULE + "-" + REV + ".xml"))
    expect = {k: ALIAS.get(n, n) for k, n in circuit.items()}
    for ref, (_, _, i) in STACK.items():
        expect.update({(ref, str(k)): n for k, n in enumerate(ROWS[i], 1)})
    for k, n in enumerate(PROBES, 1):
        expect[f"TP{k}", "1"] = n
    diff = [(k, n, pins.get(k)) for k, n in expect.items() if pins.get(k) != n]
    assert not diff and pins == expect, (len(diff), diff[:15])
    changed = 0
    for ref, (v, f) in old.items():
        target = sch.SMALL.get(f, f) if v not in sch.KEEP_0603 else f
        assert new[ref] == (v, target), (ref, new[ref], v, target)
        changed += target != f
    assert len(new) == len(old) + 4 + len(PROBES)
    groups = [
        {n for (r, k), n in pins.items() if side(r) == board and r not in STACK} for board in NAMES
    ]
    assert groups[0] & groups[1] == set(sum(ROWS, [])), (groups[0] & groups[1]) ^ set(sum(ROWS, []))
    print(
        MODULE,
        len(circuit),
        "original pins preserved,",
        changed,
        "smaller passives,",
        len(pins),
        "pins with probes and stack",
    )
    return new, pins


if __name__ == "__main__":
    schematic()
    verify(Path(sys.argv[2]))
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "export",
            "pdf",
            "-o",
            str(SCH / (MODULE + ".pdf")),
            str(SCH / (MODULE + ".kicad_sch")),
        ],
        check=True,
    )
