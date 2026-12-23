"""Independent measurements on reloaded, filled KiCad boards."""

import heapq, math
from collections import defaultdict
from boards5 import p
from project import RAILS, RAW, OUT


def routed(board, pin, cap):
    """Shortest continuous component-side copper between the two pad centres."""
    net = pin.GetNetname()
    layer = p.F_Cu if pin.IsOnLayer(p.F_Cu) else p.B_Cu
    assert net == cap.GetNetname() and cap.IsOnLayer(layer)

    def point(q):
        return (q.x, q.y)

    adj = defaultdict(list)

    def link(a, b):
        d = math.dist(a, b) / 1e6
        adj[a].append((b, d))
        adj[b].append((a, d))

    for t in board.GetTracks():
        if isinstance(t, p.PCB_VIA) or t.GetLayer() != layer or t.GetNetname() != net:
            continue
        link(point(t.GetStart()), point(t.GetEnd()))
    for pad in (pin, cap):
        centre = point(pad.GetPosition())
        for q in list(adj):
            if q != centre and pad.HitTest(p.VECTOR2I(*q)):
                link(q, centre)
    todo = [(0, point(pin.GetPosition()))]
    seen = set()
    while todo:
        d, node = heapq.heappop(todo)
        if node == point(cap.GetPosition()):
            return round(d, 4)
        if node in seen:
            continue
        seen.add(node)
        for q, l in adj[node]:
            heapq.heappush(todo, (d + l, q))
    raise AssertionError((pin.GetParentFootprint().GetReference(), net, "no local path"))


def details(board, name, parts, write):
    from factory import xy, bbox

    rails = defaultdict(float)
    for t in board.GetTracks():
        if isinstance(t, p.PCB_VIA) or t.GetNetname() not in RAILS[1:] + RAW:
            continue
        rails[t.GetNetname(), board.GetLayerName(t.GetLayer()), t.GetWidth() / 1e6] += (
            t.GetLength() / 1e6
        )
    write(
        OUT / "Core" / (name + "-Rails.csv"),
        ["Net", "Layer", "Width mm", "Total mm"],
        [list(k) + [round(v, 3)] for k, v in sorted(rails.items())],
    )
    faces = {r["ref"]: r for r in parts if r["board"] == name}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in faces:
            continue
        # The wide outline is useful for IDC pin one. The fitted part can be offset
        # from its KiCad origin, particularly on the rotated rear of the Engine.
        row = faces[ref]
        row["label"] = fp.Reference().IsVisible()
        row["body"] = [
            bbox(g)
            for g in fp.GraphicalItems()
            if g.GetLayer() in (p.F_Fab, p.B_Fab) and isinstance(g, p.PCB_SHAPE)
        ]
        row["holes"] = [
            xy(a.GetPosition()) for a in fp.Pads() if a.GetAttribute() == p.PAD_ATTRIB_NPTH
        ]
