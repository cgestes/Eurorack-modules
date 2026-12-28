"""Audit exported XML against native saved board pins and mechanics. KiCad Python."""

from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET
import pcbnew as p
import csv, json, math, sys
from audit_x import audit

base = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(base / "tools"))
from boardkit import via_rules
import copper

if not __debug__:
    sys.exit("Run with assertions enabled")


def write(file, rows):
    with open(file, "w", newline="") as out:
        csv.writer(out).writerows(rows)


def readxy(pos):
    return p.ToMM(pos.x) - 60, p.ToMM(pos.y) - 40


bom = defaultdict(list)
maps = {}
pcbs = {}
checks = []
probe_map = [["Board", "Reference", "Legend", "Net", "X mm", "Y mm"]]
power = [copper.POWER]
loops = [copper.LOOPS]
for role in ["Core", "Panel", "Face", "X", "XFace"]:
    name = "Mini-D9X-" + role
    ext = role.startswith("X")
    face = role.endswith("Face")
    f = Path(name) / (name + ".kicad_pcb")
    b = p.LoadBoard(str(f))
    pcbs[role] = b
    report = json.loads(Path("work/" + role + ".json").read_text())
    assert not report["violations"] and not report["schematic_parity"], role
    unrouted = len(report["unconnected_items"])
    assert not unrouted, role
    assert bool(list(b.GetTracks())) != face
    if not face:
        stats = copper.audit(role, b, f, power, loops)
        Path(role + "-Routing.json").write_text(json.dumps(stats, indent=2) + "\n")
    w, h = ((20.02 if ext else 40.34), 128.5) if face else ((19.42 if ext else 39.74), 110)
    outlines = [a for a in b.GetDrawings() if a.GetLayer() == p.Edge_Cuts]
    boxes = [(*readxy(a.GetStart()), *readxy(a.GetEnd())) for a in outlines if a.GetShape() == p.SHAPE_T_RECT]
    assert any(max(abs(i - j) for i, j in zip(c, (0, 0, w, h))) < 0.00001 for c in boxes)
    checks.append(f"{role}: {w} x {h} mm. No geometry or parity violations. {unrouted} unrouted connections.")
    if face:
        apertures = [
            (round(x, 3), round(y, 3))
            for a in outlines
            if a.GetShape() == p.SHAPE_T_CIRCLE
            for x, y in [readxy(a.GetCenter())]
        ]
        assert len(apertures) == (7 if ext else 20) and len(boxes) == (1 if ext else 4)
        rails = {(7.5, 3), (7.5, 125.5)}
        if not ext:
            rails.update({(32.9, 3), (32.9, 125.5)})
        assert rails <= set(apertures)
        with open("XAxes.csv" if ext else "Axes.csv") as table:
            axes = {r["Part"]: (float(r["X mm"]), float(r["Y mm"])) for r in csv.DictReader(table)}
        for ref, (x, y) in axes.items():
            if ref not in ("LCD", "Rail"):
                fx, fy = readxy(pcbs["X" if ext else "Panel"].FindFootprintByReference(ref).GetPosition())
                offset = (7.8, 11.75) if ref == "SW105" else (0.30, 9.25)
                assert math.dist((fx + offset[0], fy + offset[1]), (x, y)) < 0.001, ref
            if ref in ["SW101", "SW102", "LCD"]:
                assert any(
                    abs((l + r) / 2 - x) < 0.001 and abs((t + bt) / 2 - y) < 0.001 for l, t, r, bt in boxes
                )
            else:
                assert (x, y) in apertures, ref
        continue
    via_rules.require_rule(f.parent, name)
    assert "0  Errors 0  Warnings 0" in Path("work/" + role + ".erc").read_text()
    root = ET.parse("work/" + role + ".xml")
    pins = {}
    for n in root.findall("nets/net"):
        signal = n.attrib["name"]
        if not signal.startswith("unconnected-"):
            assert len(n.findall("node")) >= 2, (role, signal)
        for node in n.findall("node"):
            pins[node.get("ref"), node.get("pin")] = signal
    maps[role] = pins
    parts = {c.get("ref"): c for c in root.findall("components/comp")}
    assert set(parts) == {f.GetReference() for f in b.GetFootprints()}
    slots = 0
    probes = []
    for ref, c in parts.items():
        fp = b.FindFootprintByReference(ref)
        if not ref.startswith("TP"):
            bom[role, c.findtext("value"), c.findtext("footprint")].append(ref)
        for a in fp.Pads():
            drill = a.GetDrillSize()
            if a.GetAttribute() == p.PAD_ATTRIB_PTH and drill.x != drill.y:
                assert min(drill.x, drill.y) > 0 and max(drill.x, drill.y) >= 2 * min(drill.x, drill.y), (
                    role,
                    ref,
                )
                slots += 1
            if ref.startswith("TP"):
                assert fp.IsFlipped()
                assert a.IsOnLayer(p.B_Mask) and not a.IsOnLayer(p.B_Paste)
                x, y = readxy(a.GetPosition())
                legend = a.GetNetname()
                if role == "Core":
                    assert y < 55.6 or x < 12.2 or x > 35.6, ref
                elif ref != "TP106":
                    legend = fp.GetValue()
                assert any(
                    isinstance(i, p.PCB_TEXT)
                    and i.GetLayer() == p.B_SilkS
                    and i.GetText() == legend
                    and math.dist((x, y), readxy(i.GetPosition())) < 6
                    for i in b.GetDrawings()
                ), ref
                assert all(math.dist((x, y), row[-2:]) >= 3 for row in probes)
                probes.append([role,ref,legend,a.GetNetname(), round(x, 3), round(y, 3)])
            key = (ref, a.GetNumber())
            if key[1]:
                assert a.GetNetname() == pins[key], key
            x, y = readxy(a.GetPosition())
            assert 0 < x < w and 0 < y < h, (role, ref, x, y)
        for g in fp.GraphicalItems():
            if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd):
                bx = g.GetBoundingBox()
                assert (
                    p.ToMM(bx.GetX()) >= 60
                    and p.ToMM(bx.GetRight()) <= 60 + w
                    and p.ToMM(bx.GetY()) >= 40
                    and p.ToMM(bx.GetBottom()) <= 40 + h
                ), ref
    assert len(probes) == (0 if ext else 6)
    probe_map.extend(sorted(probes))
    if role == "Core":
        assert {f.GetReference() for f in b.GetFootprints() if not f.IsFlipped()} == {"J1", "J2", "C9", "C10"}
    if role == "Panel":
        for ref in ("SW101", "SW102"):
            sw = b.FindFootprintByReference(ref)
            assert sw.GetFPIDAsString() == "MiniD9:Thonk_LP_LED"
            assert sum(a.GetAttribute() == p.PAD_ATTRIB_NPTH for a in sw.Pads()) == 3
            assert sw.FindPadByNumber("A").GetPosition().x > sw.FindPadByNumber("K").GetPosition().x
        assert slots == 37
    checks.append(
        f"{copper.DESIGNS[role]} has {slots} plated slots and {stats['ground_vias_checked']} ground vias landing in one filled In1 plane."
    )
    checks.append(
        f"{role}: ERC clean. {len(parts)} footprints including test pads. All numbered pads match XML."
    )
write(
    "BOM.csv",
    [["Board", "Value", "Footprint", "Count", "References"]]
    + [[*k, len(v), " ".join(v)] for k, v in sorted(bom.items())],
)
core, panel = maps["Core"], maps["Panel"]


def expect(nets, ref, values):
    for num, name in values.items():
        actual = nets[ref, str(num)]
        assert actual.startswith("unconnected-") if name is None else actual == name, (ref, num, name, actual)


stack = [["Core", "Panel", "Pin", "Signal", "Face X mm", "Face Y mm"]]
for h, s, count in [("J1", "J101", 26), ("J2", "J102", 22)]:
    for i in range(1, count + 1):
        signal = core[h, str(i)]
        assert signal == panel[s, str(i)]
        pa, pb = [
            pcbs[role].FindFootprintByReference(ref).FindPadByNumber(str(i))
            for role, ref in [("Core", h), ("Panel", s)]
        ]
        assert math.dist(readxy(pa.GetPosition()), readxy(pb.GetPosition())) < 0.00001
        if h == "J2" and i % 2 == 0 and i != 4:
            assert signal == "GND"
        x, y = readxy(pa.GetPosition())
        stack.append([h, s, i, signal, round(x + 0.30, 4), round(y + 9.25, 4)])
write("Stack.csv", stack)
checks.append(f"All {len(stack) - 1} contacts match in net name, pin number and position.")
expect(core, "J3", {1: "NEG_IN", 2: "NEG_IN", 9: "POS_IN", 10: "POS_IN", **{i: "GND" for i in range(3, 9)}})
expect(core, "D1", {1: "+12A", 2: "POS_IN"})
expect(core, "D2", {1: "NEG_IN", 2: "-12A"})
expect(
    core,
    "A1",
    {
        1: "EDGE1_N",
        2: "EDGE2_N",
        4: "GATE0",
        5: "GATE1",
        6: "SHIFT_DRV",
        7: "DRIVE_N",
        9: "SR_LATCH",
        10: "SR_DATA",
        31: "ADC0",
        32: "GATE2",
        35: "REF3",
        39: "VSYS",
    },
)
assert readxy(pcbs["Core"].FindFootprintByReference("A1").FindPadByNumber("1").GetPosition())[1] > 106
expect(
    core,
    "U9",
    {
        16: "AIN1",
        18: "AIN2",
        21: "AIN3",
        23: "AIN4",
        **{i: "GND" for i in (12, 13, 14, 15, 17, 19, 20, 22, 24, 25, 26, 27)},
    },
)
expect(
    core,
    "U10",
    {
        5: "GND",
        6: "DAC1",
        8: "DAC1",
        17: "DAC2",
        19: "DAC2",
        20: "GND",
        33: "GND",
        **{i: None for i in (1, 2, 3, 4, 7, 18, 21, 22, 23, 24)},
    },
)
expect(core, "U17", {2: "GATE0", 1: "GATE1", 14: "GATE2", 3: "3V3", 12: "GND"})
expect(core, "U12", {4: "EOR_L1", 5: "EOR_L2", 13: "DRIVE_N", 15: "LED1", 1: "LED2"})
expect(core, "U13", {2: "EOR_L1", 3: "EOR_D1", 5: "EOR_L2", 6: "EOR_D2", 14: "VA5"})
expect(
    panel,
    "U106",
    dict(
        zip(
            [11, 12, 13, 14, 3, 4, 5, 6],
            "TR1_N TR2_N CV1_N CV2_N CLK_N KEY1_N KEY2_N CVX_N".split(),
        )
    ),
)
expect(
    panel,
    "U101",
    dict(
        zip(
            [13, 14, 15, 12, 1, 5, 2, 4, 3],
            "RATE1 RATE2 SHAPE1 SHAPE2 LEVEL1 LEVEL2 MOD1 MOD2 ADC_A".split(),
        )
    ),
)
for i in range(2):
    k = str(i + 1)
    for j, key in enumerate(("RATE", "SHAPE", "LEVEL")):
        expect(panel, "RV" + str(101 + 4 * j + i), {1: "GND", 2: key + k, 3: "REF3"})
    for ref, sig, normal in [(121, "TRIG", "TN_TR" + k), (131, "OUT", None), (141, "EOR", None)]:
        expect(panel, "J" + str(ref + i), {"S": "GND", "T": sig + k, "TN": normal})
    expect(core, "R" + str(45 + i), {1: "EOR_D" + k, 2: "EOR" + k})
    expect(core, "R" + str(41 + i * 3), {1: core["U11", str(1 + 6 * i)], 2: "OUT" + k})
    expect(core, "R" + str(40 + i * 3), {1: core["U11", str(2 + 4 * i)], 2: "OUT" + k})
for i, j in enumerate(["J111", "J112", "J115"]):
    signal = ["CV1", "CV2", "CLK_IN"][i]
    expect(panel, j, {"S": "GND", "TN": ["TN_CV1", "TN_CV2", "TN_CLK"][i]})
    expect(panel, "R" + str(109 + i * 2), {1: panel[j, "T"], 2: signal})
    expect(core, "U15", {[3, 5, 10][i]: signal})
    expect(core, "R" + str(35 + i), {1: "BUF" + str(i + 1), 2: "AIN" + str(i + 1)})
checks.append(
    "Rack diodes, ADC and DAC pin maps, GPIO, EOR drivers, output feedback, pot scan, plug bits and jack assignments passed."
)
audit(maps, pcbs, expect, checks, write, readxy, bom)
write("Probes.csv", probe_map)
write("Bypasses.csv", loops)
write("Power.csv", power)
checks.append("Routed engineering prototypes. Hardware qualification and fabrication release pending.")
Path("Checks.txt").write_text("\n".join(checks) + "\n")
print(*checks, sep="\n")
