"""Add short ground returns in copper already connected by the completed router."""

import math
import sys
from pathlib import Path

import pcbnew as p
from layout import MOUNTS, P4, POS, bypass


def point(t):
    return p.ToMM(t.GetPosition())


def seg_distance(x, y, u, v, a, b):
    dx = a - u
    dy = b - v
    t = max(0.0, min(1.0, ((x - u) * dx + (y - v) * dy) / (dx * dx + dy * dy))) if dx or dy else 0
    return math.hypot(x - u - dx * t, y - v - dy * t)


def stitch(file):
    b = p.LoadBoard(str(file))
    pads = {}
    boxes = []
    holes = []
    other = []
    for f in b.GetFootprints():
        for a in f.Pads():
            if a.GetNumber():
                pads[f.GetReference(), a.GetNumber()] = a
            q = a.GetBoundingBox()
            boxes.append((*p.ToMM(q.GetOrigin()), *p.ToMM(q.GetEnd())))
            if a.GetNetname() == "GND" and a.GetAttribute() != p.PAD_ATTRIB_SMD:
                holes.append(point(a))
    tracks = []
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            if t.GetNetname() == "GND":
                holes.append(point(t))
            else:
                other.append(point(t))
        elif t.GetNetname() != "GND":
            tracks.append((*p.ToMM(t.GetStart()), *p.ToMM(t.GetEnd()), p.ToMM(t.GetWidth()) / 2))
    filled = {
        z.GetLayer(): z.GetFilledPolysList(z.GetLayer())
        for z in b.Zones()
        if z.GetNetname() == "GND"
    }
    keys = [(c, "2") for c in bypass().values() if (c, "2") in pads]
    keys.extend(sorted(k for k, a in pads.items() if k[0][0] == "U" and a.GetNetname() == "GND"))
    if P4 and file.stem == "Face":
        # Connect the two pours locally at filters, meter returns and wiper loads.
        keys.extend(
            sorted(
                k
                for k, a in pads.items()
                if a.GetAttribute() == p.PAD_ATTRIB_SMD
                and a.GetNetname() == "GND"
                and k not in keys
            )
        )
    count = 0
    for key in keys:
        a = pads[key]
        assert a.GetNetname() == "GND"
        x, y = point(a)
        at = point(a)
        dist = min(math.dist(at, pt) for pt in holes)
        if dist < 1.46:
            continue
        side = p.B_Cu if a.IsOnLayer(p.B_Cu) else p.F_Cu
        target = p.In1_Cu if p.In1_Cu in filled else (p.B_Cu if side == p.F_Cu else p.F_Cu)
        near = [q for q in boxes if q[0] < x + 3 and q[1] < y + 3 and q[2] > x - 3 and q[3] > y - 3]
        obstacles = [
            q
            for q in tracks
            if min(q[0], q[2]) < x + 3
            and max(q[0], q[2]) > x - 3
            and min(q[1], q[3]) < y + 3
            and max(q[1], q[3]) > y - 3
        ]
        vias = [q for q in holes + other if math.dist(q, at) < 3.2]
        candidates = []
        for i in range(-23, 24):
            for j in range(-23, 24):
                u = round(x, 1) + i / 10
                v = round(y, 1) + j / 10
                d = math.hypot(u - x, v - y)
                if 0.85 < d < min(dist - 0.05, 2.4):
                    candidates.append((d, u, v))
        for d, u, v in sorted(candidates):
            if P4 and (
                not (100.85 <= u <= 149.28 and 49.9 <= v <= 158.6)
                or any(math.hypot(u - POS[0] - x0, v - POS[1] - y0) < 2.4 for x0, y0 in MOUNTS)
            ):
                continue
            loc = p.VECTOR2I(round(u * 1e6), round(v * 1e6))
            if not filled[target].Contains(loc) or not filled[side].Contains(loc):
                continue
            if any(
                math.hypot(max(0, left - u, u - right), max(0, top - v, v - bottom)) < 0.41
                for left, top, right, bottom in near
            ):
                continue
            if any(math.hypot(u - X, v - Y) < 0.68 for X, Y in vias):
                continue
            if any(seg_distance(u, v, *s[:4]) < s[4] + 0.41 for s in obstacles):
                continue
            if not all(
                filled[side].Contains(
                    p.VECTOR2I(
                        round((x + (u - x) * k / 24) * 1e6), round((y + (v - y) * k / 24) * 1e6)
                    )
                )
                for k in range(25)
            ):
                continue
            via = p.PCB_VIA(b)
            via.SetPosition(loc)
            via.SetLayerPair(p.F_Cu, p.B_Cu)
            via.SetWidth(500000)
            via.SetDrill(250000)
            via.SetNet(a.GetNet())
            b.Add(via)
            holes.append((u, v))
            count += 1
            break
        else:
            print(key, "existing return", round(dist, 2))
    if count:
        p.SaveBoard(str(file), b)
    print(file.name, count, "local ground stitches")


if __name__ == "__main__":
    for file in sys.argv[1:]:
        stitch(Path(file).resolve())
