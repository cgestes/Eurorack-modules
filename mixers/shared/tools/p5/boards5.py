"""Apply a reviewed ECO to the two P4 R3 carriers in panel coordinates (mm, Y down)."""

import json
import re
import sys
import subprocess
from pathlib import Path

import pcbnew as p
from design import ALIAS, HERE, OUT, P4, ROWS, STACK
from projects import FOOTPRINTS, footprints

X, Y, W, H = 100.2, 49.25, 49.73, 110
NAMES = ("Face", "Engine")
LAYERS = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu, "In2.Cu": p.In2_Cu}


def vec(x, y):
    return p.VECTOR2I(round(x * 1e6), round(y * 1e6))


def pos(x, y):
    return vec(x + 100, y + 40)


def xy(q):
    return [round(q.x / 1e6 - 100, 6), round(q.y / 1e6 - 40, 6)]


REQUIRE_COURTYARDS = True


def configure(name):
    folder = OUT / name
    folder.mkdir(exist_ok=True)
    file = folder / (name + ".kicad_pcb")
    template = json.loads((P4 / "Engine/Engine.kicad_pro").read_text())
    template["meta"]["filename"] = name + ".kicad_pro"
    if name == "Panel":
        net = template["net_settings"]
        net["netclass_patterns"] = [
            dict(row, pattern=tag + row["pattern"].replace("/", "__"))
            for row in net["netclass_patterns"]
            for tag in ("F_", "E_")
        ]
    ds = template["board"]["design_settings"]
    ds["rules"].update(
        min_text_height=1.0,
        min_text_thickness=0.15,
        min_silk_clearance=0.15,
        min_hole_clearance=0.20,
        min_hole_to_hole=0.25,
        min_clearance=0.15,
    )
    for k in ds["rule_severities"]:
        if ds["rule_severities"][k] == "warning":
            ds["rule_severities"][k] = "error"
    if REQUIRE_COURTYARDS:
        ds["rule_severities"]["missing_courtyard"] = "error"
    assert ds["drc_exclusions"] == []
    file.with_suffix(".kicad_pro").write_text(json.dumps(template, indent=2) + "\n")
    rules = (P4 / "Engine/Engine.kicad_dru").read_text()
    rules += """
(rule "Plated drill to foreign copper"
 (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
 (constraint hole_clearance (min 0.28mm)))
(rule "Plated through-hole annular ring"
 (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
 (constraint annular_width (min 0.15mm)))
"""
    file.with_suffix(".kicad_dru").write_text(rules)
    footprints(folder)
    return file


def zone(b, net, l, rect, priority=0):
    x, y, u, v = rect
    polygon_zone(b, net, l, ((x, y), (u, y), (u, v), (x, v)), priority)


def polygon_zone(b, net, l, points, priority):
    z = p.ZONE(b)
    z.SetLayer(l)
    z.SetNet(b.FindNet(net))
    z.SetLocalClearance(160000 if net == "GND" else 230000)
    z.SetMinThickness(150000 if net == "GND" else 250000)
    z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(priority)
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    poly = z.Outline()
    poly.NewOutline()
    for a, c in points:
        poly.Append(pos(a, c))
    b.Add(z)


def rear_probes(b, file, pads, changes):
    """Keep the P4 net identities, put all remaining probe lands on the case side."""
    for ref, (net, *_) in pads.items():
        number = int(ref[2:])
        q = changes["moves"][str(number)]
        f = p.FootprintLoad(str(FOOTPRINTS), "TestPad_1.5mm")
        b.Add(f)
        f.SetFPID(p.LIB_ID("MixerLocal", "TestPad_1.5mm"))
        f.SetReference(ref)
        f.SetValue(net.split("/")[-1])
        f.SetPosition(pos(*q))
        f.Flip(pos(*q), p.FLIP_DIRECTION_LEFT_RIGHT)
        f.Value().SetVisible(False)
        f.FindPadByNumber("1").SetNet(b.FindNet(net))
        x, y = changes["labels"][ref]
        label = f.GetValue() if number < 11 else f"VC{(number-11)//2+1}{'LR'[(number-11)%2]}"
        f.SetValue(label)
        signal = p.PCB_TEXT(b)
        signal.SetText(label)
        b.Add(signal)
        for field, width, offset in [(f.Reference(), 0.67, 0.82), (signal, 0.78, -0.82)]:
            field.SetLayer(p.B_SilkS)
            field.SetMirrored(True)
            field.SetTextSize(vec(width, 1))
            field.SetTextThickness(150000)
            field.SetTextAngleDegrees(0)
            field.SetPosition(pos(x, y + offset))
        f.Reference().SetVisible(True)


def core(name):
    file = configure(name)
    plan = json.loads((HERE / (name + ".json")).read_text())
    rear = json.loads((HERE / "Rear.json").read_text())
    old_pads = json.loads((HERE.parent / "stack" / (name + ".json")).read_text())["tp"]
    # Delete only the old dedicated stubs. Some probes sat on live tracks.
    for net, _, points, width in old_pads.values():
        for a, z in zip(points, points[1:]):
            plan["tracks"]["remove"].append([net, "F.Cu", a, z, width])
    if name == "Engine":
        for key in ("tracks", "vias"):
            plan[key]["add"].extend(rear[key])
    src = P4 / name / file.name
    data = src.read_text()
    for expr, count in [
        (r'footprint "Process:[^\n]+', 1),
        (r'footprint "MixerLocal:TestPad_[^\n]+', len(old_pads)),
        ("zone", 2 if name == "Face" else 4),
    ]:
        data, matches = re.subn(r"(?ms)^\t\(" + expr + r"\n.*?^\t\)\n", "", data)
        assert matches == count, (expr, matches)
    file.write_text(data)
    b = p.LoadBoard(str(file))
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetAuxOrigin(vec(X, Y + H))
    title = b.GetTitleBlock()
    title.SetTitle("Doseur   /   " + name)
    title.SetRevision("A2.10   P5.1" if name == "Face" else "A2.10   P5")
    b.SetTitleBlock(title)
    for d in list(b.GetDrawings()):
        if d.GetLayer() == p.Edge_Cuts:
            b.Delete(d)
        elif isinstance(d, p.PCB_TEXT):
            t = d.GetText()
            if "REMOVE RAIL" in t or (
                name == "Face" and t in ("G", "R") and xy(d.GetPosition())[1] > 102
            ):
                b.Delete(d)
            elif "B:MIX" in t:
                d.SetText("DOSEUR P5.1" if name == "Face" else "DOSEUR  /  A2.10   ENGINE P5")
                if name == "Face":
                    # Between the J302 sleeve and the two rows of tented vias.
                    d.SetPosition(pos(25.0, 41.4))
                else:
                    # Leave the lower-left tap free of lettering so TP7 can
                    # sit beyond the right bus input trace on the back.
                    d.SetPosition(pos(30.0, 116.8))
    corners = [(X, Y), (X + W, Y), (X + W, Y + H), (X, Y + H)]
    for a, c in zip(corners, corners[1:] + corners[:1]):
        t = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
        t.SetStart(vec(*a))
        t.SetEnd(vec(*c))
        t.SetLayer(p.Edge_Cuts)
        t.SetWidth(50000)
        b.Add(t)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref in STACK:
            board, kind, row = STACK[ref]
            assert board == name
            fp.SetValue(f"{board} {row}")
            fp.SetAttributes(fp.GetAttributes() & ~p.FP_BOARD_ONLY)
            for a in fp.Pads():
                net = ROWS[row][int(a.GetNumber()) - 1]
                old = {v: k for k, v in ALIAS.items()}.get(net, net)
                a.SetNet(b.FindNet(old))
        if ref in plan["moved"]:
            at, angle = plan["moved"][ref]
            fp.SetPosition(pos(*at))
            fp.SetOrientationDegrees(angle)
        field = fp.Reference()
        if field.IsVisible():
            field.SetTextSize(vec(0.60 if ref == "FB701" else 0.67, 1.0))
            if ref in plan.get("labels", {}):
                x, y, angle = plan["labels"][ref]
                field.SetPosition(pos(x, y))
                field.SetTextAngleDegrees(angle)
    if name == "Engine":
        rear_probes(b, file, old_pads, rear)
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if isinstance(t, p.PCB_VIA):
            row = [n, xy(t.GetPosition()), t.GetWidth(p.F_Cu) / 1e6, t.GetDrillValue() / 1e6]
            group = plan["vias"]["remove"]
        else:
            row = [
                n,
                b.GetLayerName(t.GetLayer()),
                xy(t.GetStart()),
                xy(t.GetEnd()),
                t.GetWidth() / 1e6,
            ]
            group = plan["tracks"]["remove"]
        if row in group:
            b.Delete(t)
            group.remove(row)
    for key in ("tracks", "vias"):
        assert not plan[key]["remove"], plan[key]["remove"][:2]
    for net, l, a, c, d in plan["tracks"]["add"]:
        t = p.PCB_TRACK(b)
        t.SetStart(pos(*a))
        t.SetEnd(pos(*c))
        t.SetWidth(round(d * 1e6))
        t.SetLayer(LAYERS[l])
        t.SetNet(b.FindNet(net))
        b.Add(t)
    for net, q, d, h in plan["vias"]["add"]:
        v = p.PCB_VIA(b)
        v.SetPosition(pos(*q))
        v.SetWidth(round(d * 1e6))
        v.SetDrill(round(h * 1e6))
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetNet(b.FindNet(net))
        b.Add(v)
    # Keep one continuous ground reference and a quiet area below the bus.
    for l in (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu):
        zone(b, "GND", l, (0.51, 9.25, 49.62, 119.25))
    if name == "Engine":
        # Leave In2 to GND beneath the three SSI2164s and their input runs.
        # Keep the existing rail width between packages and every routed feed.
        for net, outer, inner, cut in [("-12A", 1, 19.5, 15), ("+12A", 34.9, 19.8, 26.6)]:
            path = [(outer, 10), (inner, 10)]
            for y in (26, 58, 90):
                path.extend([(inner, y - 7), (cut, y - 7), (cut, y + 7), (inner, y + 7)])
            path.extend([(inner, 99.5), (outer, 99.5)])
            polygon_zone(b, net, p.In2_Cu, path, 1)
        zone(b, "+5C", p.In2_Cu, (35.2, 10, 49.2, 99.5), 1)
    else:
        zone(b, "+5C", p.In2_Cu, (27, 10, 49.2, 95), 1)
    p.SaveBoard(str(file), b)
    data = file.read_text()
    for old, new in ALIAS.items():
        data = data.replace('"' + old + '"', '"' + new + '"')
    file.write_text(data)
    return file


def refill(file, work):
    report = work / (file.stem + ".drc")
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--all-track-errors",
            "--refill-zones",
            "--save-board",
            "-o",
            str(report),
            str(file),
        ],
        check=True,
    )
    return report


if __name__ == "__main__":
    for name in sys.argv[2:] or NAMES:
        refill(core(name), Path(sys.argv[1]))
