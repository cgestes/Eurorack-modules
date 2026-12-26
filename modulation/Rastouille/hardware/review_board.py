"""Write an offline copper/assembly viewer using the final, audited KiCad files."""

import hashlib, json
from pathlib import Path
from projects import project
import pcbnew as p

out = Path("review")
audit = json.loads((out / "layout-checks.json").read_text())
boards = {}


def xy(a):
    return [round(p.ToMM(a.x) - 60, 4), round(p.ToMM(a.y) - 40, 4)]


def box(a):
    bb = a.GetBoundingBox()
    return [
        p.ToMM(bb.GetX()) - 60,
        p.ToMM(bb.GetY()) - 40,
        p.ToMM(bb.GetRight()) - 60,
        p.ToMM(bb.GetBottom()) - 40,
    ]


for k in ("Core", "Panel", "X"):
    name = "Rastouille-" + k
    path = project(name) / (name + ".kicad_pcb")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == audit[k]["board_sha256"]
    b = p.LoadBoard(str(path))
    tracks = []
    pads = []
    parts = {}
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            tracks.append([t.GetNetname(), "via", *xy(t.GetPosition())])
        else:
            tracks.append(
                [
                    t.GetNetname(),
                    b.GetLayerName(t.GetLayer()),
                    *xy(t.GetStart()),
                    *xy(t.GetEnd()),
                    p.ToMM(t.GetWidth()),
                ]
            )
    for f in b.GetFootprints():
        ref = f.GetReference()
        side = "B" if f.IsFlipped() else "F"
        boxes = [box(g) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)] or [
            box(a) for a in f.Pads()
        ]
        bb = [round(op(q[i] for q in boxes), 4) for i, op in enumerate((min, min, max, max))]
        if ref.startswith("J1") and len(ref) == 4 and int(ref[1:]) >= 111:
            x, y = xy(f.GetPosition())
            bb = [x - 4.1, y - 4.1, x + 4.1, y + 4.1]
        parts[ref] = [f.GetValue(), side, *bb]
        for a in f.Pads():
            surf = "T" if a.IsOnLayer(p.F_Cu) and a.IsOnLayer(p.B_Cu) else side
            poly = p.SHAPE_POLY_SET()
            a.TransformShapeToPolygon(
                poly, p.B_Cu if surf == "B" else p.F_Cu, 0, p.FromMM(0.015), p.ERROR_OUTSIDE
            )
            for i in range(poly.OutlineCount()):
                line = poly.Outline(i)
                outline = [xy(line.CPoint(j)) for j in range(line.PointCount())]
                pads.append(
                    [
                        a.GetNetname(),
                        ref,
                        a.GetNumber(),
                        surf,
                        outline,
                        *xy(a.GetPosition()),
                        p.ToMM(a.GetDrillSize().x),
                    ]
                )
    boards[k] = dict(tracks=tracks, pads=pads, parts=parts, stats=audit[k])
data = json.dumps(boards, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
(out / "Rastouille-routing.html").write_text(Path("viewer.in.html").read_text().replace("/*DATA*/", data))
