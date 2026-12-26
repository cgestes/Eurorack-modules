"""Generate D9X.1 and its passive Mini X sidecar using D9's shared circuits."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "D9"))
import generate as d9
from generate import G, V, D, A, CAP12, Page, notes, connect, bridge

link = [V, "@MOD1", G, "@MOD2", "@BIAS_X", "@XD", G, "@CVX", G, "@XG1", G, "@XG2"]
d9.block(
    "Mini_X_link",
    "J",
    "Connector_JST:JST_SH_BM12B-SRSS-TB_1x12-1MP_P1.00mm_Vertical",
    [(i, s[1:]) for i, s in enumerate(link, 1)] + [("MP", "SHIELD")],
    [],
    11,
    5,
    "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
)


def cable(p, ref):
    connect(p, "Mini_X_link", 54, 81, {**dict(enumerate(link, 1)), "MP": G}, v="BM12B-SRSS-TB", ref=ref)


def core(b):
    p = Page(
        b,
        "Expansion",
        "Mini X   /   CV receiver and gate transmitters",
        "J4 to X J201. Only the wipers and contact signal continue to Panel J102. Never connect to a rack power ribbon.",
    )
    p.heading(15, 32, "01     /     Rear link to X")
    cable(p, "J4")
    bridge(p, 47, 131, "1k", D, "@BIAS_X", ref="R401")
    notes(
        p,
        15,
        149,
        "Straight-through, 12 contacts",
        "Power down before fitting X.",
        "BIAS_X is for R203 only.",
        "Pins 9 and 11 return gate currents.",
        "Gate bits 6 and 7 default low.",
    )
    p.line(92, 29, 92, 186)
    p.heading(103, 32, "02     /     CV X    •    U9 AIN3P    /    pin 23")
    p.left(121, 61, "@CVX", 8)
    p.wire((121, 61), (186, 61))
    p.shunt(134, 61, "R", "2M2  0.1%", dist=7, ref="R402", rp=(2, -1), vp=(2, 1))
    p.shunt(159, 61, "C", "2n2 C0G", dist=7, ref="C401", fp=CAP12)
    p.obj("ADA4096", 194, 58, "ADA4096-4ARUZ", ref="U15", u=4)
    p.wire((186, 55), (179, 55), (179, 43), (210, 43), (210, 58), (202, 58))
    p.wire((210, 58), (231, 58))
    p.label(217, 58, "@BUF4")
    p.R(235, 58, "2k21  0.1%", ref="R403")
    p.wire((239, 58), (278, 58))
    p.shunt(254, 58, "C", "22n C0G", dist=7, ref="C402", fp=CAP12)
    p.label(278, 58, "@AIN4")
    d9.probe(p, 292, 69, "@AIN4", "CV X")
    notes(
        p,
        103,
        84,
        "Bipolar modulation input",
        "R201 on X precedes the 2M2 return. Calibrate at the tip. Use only after CVX_N settles low.",
        "R402 holds the input at ground without the harness. There is no fast edge path for CV X.",
    )
    p.line(103, 103, 315, 103)
    p.heading(103, 111, "03     /     U12 Q6 and Q7 to U13 channels 3 and 4    •    0 to 5 V")
    for i in range(2):
        j = i + 1
        y = 128 + 31 * i
        bridge(p, 136, y, "47k", f"@XLOG{j}", G, ref=f"R{404 + i}")
        p.left(212, y, f"@XDRV{j}", 8)
        p.wire((212, y), (266, y))
        p.R(270, y, "1k  0.5W", fp="Resistor_SMD:R_1206_3216Metric", ref=f"R{406 + i}")
        p.right(274, y, f"@XG{j}", 10)
        p.obj("Clamp", 237, y + 6, "BAS70-04", ref=f"D{401 + i}")
        p.wire((237, y), (237, y + 2))
        p.left(231, y + 6, G, 3)
        p.right(243, y + 6, A, 3)
    p.txt(
        103,
        183,
        "See Control and Outputs for U12 and U13. Always latch a zero frame before enabling the outputs.",
        1.04,
        True,
    )


def panel(b):
    p = Page(
        b,
        "Expansion",
        "Mini X   /   Controls and normal contact",
        "J102 pins 1-4 carry MOD1, GND, MOD2 and XD. An unplugged cable removes the only positive bias at XD.",
    )
    p.heading(15, 32, "01     /     U101 Y6 and Y7    •    wiper filters and idle returns")
    for i in range(2):
        x = 44 + i * 123
        p.left(x - 8, 53, f"@MOD{i + 1}", 7)
        p.wire((x - 8, 53), (x + 31, 53))
        p.shunt(x, 53, "R", "4M7", ref=f"R{501 + i}", rp=(2, -1), vp=(2, 1))
        p.shunt(x + 31, 53, "C", "100n", ref=f"C{501 + i}")
    p.line(15, 81, 315, 81)
    p.heading(15, 89, "02     /     CV X    •    U106 bit 7    /    active low")
    p.left(38, 120, "@XD", 6)
    p.wire((38, 120), (146, 120))
    p.shunt(46, 120, "R", "3M3", ref="R503", rp=(2, -1), vp=(2, 1))
    p.shunt(73, 120, "C", "1n C0G", ref="C503")
    p.obj("Clamp", 106, 125, "BAS70-04", ref="D501")
    p.wire((106, 120), (106, 121))
    p.left(100, 125, G, 3)
    p.right(112, 125, D, 3)
    p.obj("TLV7044", 154, 123, "TLV7044", ref="U104", u=2)
    p.left(146, 126, "@TRIP", 6)
    p.right(162, 123, "@CVX_N", 24)
    p.R(175, 115, "100k", True, ref="R504", rp=(2, -1), vp=(2, 1))
    p.wire((175, 119), (175, 123))
    p.wire((175, 111), (175, 107))
    p.label(175, 107, D)
    notes(
        p,
        215,
        101,
        "Detection",
        "Input open at TN when patched.",
        "XD exceeds TRIP. U104B sinks bit 7.",
        "Ignore the biased tip of an empty jack.",
        "Check leakage at high temperature.",
    )
    notes(
        p,
        15,
        154,
        "Idle behaviour",
        "With X connected, R203 on X pulls XD up. An empty jack connects R202 to the CV return through R201.",
        "With X disconnected, R503 pulls XD down. Both MOD controls decay to zero through their 4M7 returns.",
        "Only insert or remove the internal cable with power off. Check plug debounce with worst-case contact overlap.",
    )


def sidecar(b):
    p = b.root
    p.heading(15, 32, "01     /     To D9X.1 Core J4")
    cable(p, "J201")
    notes(
        p,
        15,
        136,
        "4 HP    /    Passive panel",
        "One straight-through 12-way JST SH cable.",
        "Power down before connecting.",
        "No rack supply. No direct I2C connection.",
        "Use with Mini D9X.1 only.",
    )
    p.line(92, 29, 92, 186)
    p.heading(103, 32, "02     /     MOD    •    one depth per channel")
    for i in range(2):
        x = 126 + 105 * i
        p.obj("Pot", x, 57, "B100k", ref=f"RV{201 + i}")
        p.wire((x, 51), (x, 45))
        p.label(x, 45, V)
        p.wire((x, 63), (x, 69))
        p.label(x, 69, G)
        p.right(x + 7, 57, f"@MOD{i + 1}", 11)
    p.line(103, 78, 315, 78)
    p.heading(103, 87, "03     /     CV X   •   normal contact")
    p.obj("Jack", 117, 121, "CV X", ref="J202")
    p.right(125, 125, G)
    p.wire((125, 117), (133, 117), (133, 105), (151, 105))
    p.R(155, 105, "2k21  0.1%", ref="R201")
    p.right(159, 105, "@CVX", 15)
    p.wire((125, 121), (151, 121))
    p.R(155, 121, "390k", ref="R202")
    p.right(159, 121, "@XD", 20)
    p.R(168, 131, "1M2", True, ref="R203", rp=(2, -1), vp=(2, 1))
    p.wire((168, 127), (168, 121))
    p.wire((168, 135), (168, 140))
    p.label(168, 140, "@BIAS_X")
    p.line(208, 82, 208, 153)
    p.heading(217, 87, "04     /     Gate outputs")
    for i in range(2):
        y = 110 + 29 * i
        p.obj("OutJack", 269, y, f"GATE {1 + i}", ref=f"J{203 + i}")
        p.left(261, y - 4, f"@XG{1 + i}", 14)
        p.nc(261, y)
        p.left(261, y + 4, G)
    p.line(103, 155, 315, 155)
    notes(
        p,
        103,
        162,
        "Host-side components",
        "The two 1k gate resistors and the CV input return are on Core. The MOD filters are on Panel.",
        "The TN pull-up stays here so a missing cable reads as an empty jack. All three sleeves return to GND.",
    )


if __name__ == "__main__":
    for front, sheets in [
        (0, [d9.supply, d9.rails, d9.logic, d9.buffers, d9.adc, d9.dac, d9.outputs, d9.triggers, d9.schmitt, core]),
        (1, [d9.controls, d9.interface, d9.inputs, d9.patch, d9.detection, d9.digital, panel]),
        (2, []),
    ]:
        project = d9.Project(front, expanded=True)
        for draw in sheets:
            draw(project)
        (sidecar if front == 2 else d9.index)(project)
        project.write(Path(sys.argv[1]))
