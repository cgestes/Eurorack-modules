"""Read the saved KiCad board, including its ground fills."""

from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
import sys, json, collections

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from boardkit import via_rules as vr

name = "Rastouille-J"
D = Path(name)
b = p.LoadBoard(str(D / (name + ".kicad_pcb")))
vr.require_rule(D, name)
report = vr.measure(b)
assert not report["offenders"]
assert b.GetCopperLayerCount() == 2
assert {z.GetLayer() for z in b.Zones() if z.GetNetname() == "GND" and z.IsFilled()} == {
    p.F_Cu,
    p.B_Cu,
}
nets = ET.parse("tmp/J.xml")
pins = {
    (n.get("ref"), n.get("pin")): net.get("name")
    for net in nets.findall("nets/net")
    for n in net.findall("node")
}
seen = set()
n = 0
for f in b.GetFootprints():
    ref = f.GetReference()
    if ref.startswith("H"):
        continue
    assert f.IsFlipped() == (ref == "J201" or ref.startswith("R"))
    for pad in f.Pads():
        if not pad.GetNumber():
            continue
        pin = (ref, pad.GetNumber())
        assert pad.GetNetname() == pins[pin], pin
        n += 1
        seen.add(pin)
assert seen == set(pins) and n == 49
lengths = collections.defaultdict(float)
vias = []
for t in b.GetTracks():
    if isinstance(t, p.PCB_VIA):
        assert t.GetNetname() == "GND"
        a = t.GetPosition()
        vias.append([round(p.ToMM(a.x) - 80, 4), round(p.ToMM(a.y) - 80, 4)])
    else:
        lengths[t.GetNetname()] += p.ToMM(t.GetLength())
assert set(lengths) == set(pins.values()) - {"GND"}
report.update(
    {
        "connected_pads": n,
        "copper_layers": 2,
        "ground_vias_mm": vias,
        "signal_vias": 0,
        "trace_mm": {k: round(v, 3) for k, v in sorted(lengths.items())},
    }
)
Path("review/route.json").write_text(json.dumps(report, indent=2) + "\n")
print(
    n,
    "matching pads, ground stitching only, conservative hole to SMD",
    report["tightest_hole_to_smd_pad_mm"],
    "mm",
)
