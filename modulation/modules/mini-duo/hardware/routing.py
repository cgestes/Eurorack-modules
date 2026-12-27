"""Export KiCad pad contours, route Mini electronics and write native copper."""

import subprocess
import sys
from pathlib import Path
import pcbnew as p

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "NLC/scripts"))
from copper import BYPASSES

K = sys.argv[1]
core = K == "Core"
name = "Mini-D9X-" + K
D = Path(name)
project = D / name
T = Path("work")
file = str(project) + ".kicad_pcb"
b = p.LoadBoard(file)
W, H = 19.42 if K == "X" else 39.74, 110
F = {f.GetReference(): f for f in b.GetFootprints()}
xy = lambda pt: (p.ToMM(pt.x) - 60, p.ToMM(pt.y) - 40)
pos = lambda x, y: p.VECTOR2I(p.FromMM(x + 60), p.FromMM(y + 40))
net = {str(n): b.FindNet(str(n)) for n in b.GetNetInfo().NetsByName().keys()}


def obstacles():
    with (T / (K + ".pads")).open("w") as stream:
        if core:
            # The common Pico footprint includes an all-copper antenna keepout.
            for zone in F["A1"].Zones():
                if not zone.GetDoNotAllowTracks():
                    continue
                line = zone.Outline().Outline(0)
                print(
                    "NC_Keepout",
                    "A1.zone",
                    3,
                    32,
                    12,
                    line.PointCount(),
                    *(s for j in range(line.PointCount()) for s in xy(line.CPoint(j))),
                    file=stream,
                )
        for r, f in sorted(F.items()):
            for g in f.GraphicalItems():
                if g.GetLayer() != p.Edge_Cuts:
                    continue
                box = g.GetBoundingBox()
                x, y = xy(box.GetOrigin())
                u, v = xy(box.GetEnd())
                print(
                    "NC_Edge",
                    r + ".cut",
                    3,
                    x,
                    y,
                    4,
                    x - 0.17,
                    y - 0.17,
                    u + 0.17,
                    y - 0.17,
                    u + 0.17,
                    v + 0.17,
                    x - 0.17,
                    v + 0.17,
                    file=stream,
                )

            for i, pad in enumerate(f.Pads()):
                num = pad.GetNumber()
                namepin = r + "." + (num or "_")
                n = pad.GetNetname() or ("NC_" + namepin + "_" + str(i))
                mask = int(pad.IsOnLayer(p.F_Cu)) + 2 * int(pad.IsOnLayer(p.B_Cu))
                if not mask:
                    continue
                shape = p.SHAPE_POLY_SET()
                # KiCad applies the 0.30 mm edge rule to routed NPTH slots.
                # Enlarge their obstacle for the router only, never the drill.
                drill = pad.GetDrillSize()
                relief = pad.GetAttribute() == p.PAD_ATTRIB_NPTH and drill.x != drill.y
                pad.TransformShapeToPolygon(
                    shape,
                    p.B_Cu if mask == 2 else p.F_Cu,
                    p.FromMM(0.16) if relief else 0,
                    p.FromMM(0.001),
                    p.ERROR_OUTSIDE,
                )
                for k in range(shape.OutlineCount()):
                    line = shape.Outline(k)
                    print(
                        n,
                        namepin,
                        mask,
                        *xy(pad.GetPosition()),
                        line.PointCount(),
                        *(s for j in range(line.PointCount()) for s in xy(line.CPoint(j))),
                        file=stream,
                    )

        for u, pin, c in BYPASSES[K]:
            if (u, pin) not in ((10, 13), (10, 16)):
                print("PAIR", f"C{c}.1", f"U{u}.{pin}", file=stream)
        if core:
            print("PAIR U10.13 U10.15", file=stream)
            print("PAIR U10.15 U10.16", file=stream)


obstacles()
with (T / (K + ".pads")).open() as stream:
    subprocess.run([T / "route", "3", "160", T / (K + ".final"), str(W)], stdin=stream, check=True)


def segments():
    # A branch may share part of an existing trunk. Emit each atomic interval
    # once at the widest routed width, keeping endpoints at tees and vias.
    units = {}
    vias = set()
    stops = set()
    for line in (T / (K + ".final")).read_text().splitlines():
        n, *words = line.split()
        z, width, x, y, u, w = map(int, words)
        if not width:
            vias.add((n, x, y))
            continue
        if (x, y) > (u, w):
            x, y, u, w = u, w, x, y
        steps = max(u - x, abs(w - y))
        dx, dy = (u - x) // steps, (w - y) // steps
        stops.add((n, z, x, y))
        stops.add((n, z, u, w))
        for _ in range(steps):
            key = n, z, x, y, dx, dy
            units[key] = max(width, units.get(key, 0))
            x, y = x + dx, y + dy
    # The DAC escape points reserve a through via during negotiation. Drop
    # a reservation if the final connection stays entirely on the back.
    for n, x, y in sorted(vias):
        if n in {"SPI_CLK", "SPI_TX", "DAC_CS_N"} and y == 784 and x in {49, 57, 65}:
            if all((n, z, x, y) not in stops for z in (0, 2)):
                continue
        yield n, 0, 0, x, y, x, y
    for key in sorted(units):
        if key not in units:
            continue
        n, z, x, y, dx, dy = key
        width = units.pop(key)
        u, w = x + dx, y + dy
        while (n, z, u, w) not in stops and (n, u, w) not in vias and units.get((n, z, u, w, dx, dy)) == width:
            del units[n, z, u, w, dx, dy]
            u, w = u + dx, w + dy
        yield n, z, width, x, y, u, w


for n, z, width, x, y, u, w in segments():
    if not width:
        seg = p.PCB_VIA(b)
        seg.SetPosition(pos(x / 10, y / 10))
        seg.SetViaType(p.VIATYPE_THROUGH)
        seg.SetLayerPair(p.F_Cu, p.B_Cu)
        seg.SetDrill(p.FromMM(0.3))
        seg.SetWidth(p.FromMM(0.6))
    else:
        seg = p.PCB_TRACK(b)
        seg.SetLayer([p.F_Cu, p.B_Cu, p.In2_Cu][z])
        seg.SetStart(pos(x / 10, y / 10))
        seg.SetEnd(pos(u / 10, w / 10))
        seg.SetWidth(p.FromMM(width / 100))
    b.Add(seg)
    seg.SetNet(net[n])
for layer in (p.In1_Cu, p.In2_Cu):
    zone = p.ZONE(b)
    zone.SetLayer(layer)
    zone.SetNet(net["GND"])
    zone.SetLocalClearance(p.FromMM(0.18))
    zone.SetMinThickness(p.FromMM(0.18))
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    zone.Outline().NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        zone.Outline().Append(pos(x, y))
    b.Add(zone)
p.SaveBoard(file, b)
