"""Audit saved Mini copper, adapted from the S7.5 centreline graph checks."""

import hashlib
import heapq
import math
from collections import Counter, defaultdict

import pcbnew as p
from boardkit import via_rules


DESIGNS = {"Core": "MRD-CORE R01", "Panel": "MRD-CTRL R01", "X": "MRD-X R01"}
# IC, power or reference pin, capacitor. Shared by the route planner and audit.
BYPASSES = {
    "Core": [
        (7, 14, 18),
        (8, 5, 19),
        (12, 16, 20),
        (15, 4, 64),
        (15, 11, 65),
        (9, 9, 24),
        (9, 30, 26),
        (9, 34, 28),
        (10, 28, 33),
        (10, 27, 35),
        (10, 30, 37),
        (10, 15, 39),
        (11, 4, 46),
        (11, 11, 48),
        (13, 14, 50),
        (17, 3, 72),
        (6, 3, 17),
        (3, 2, 9),
        (4, 1, 13),
        (4, 3, 14),
        (5, 1, 15),
        (5, 3, 16),
        (1, 1, 5),
        (1, 3, 6),
        (3, 6, 10),
        (9, 5, 30),
        (9, 7, 32),
        (10, 26, 41),
        (10, 13, 39),
        (10, 16, 39),
    ],
    "Panel": [(101, 16, 107), (103, 4, 115), (104, 4, 116), (106, 16, 113)],
    "X": [],
}
supply = set("POS_IN NEG_IN +12A -12A VSYS BOOST REG5 V15 VA5 VIO3 3V3 REF3 J4_PWR".split())

POWER = ["Board", "Rail", "0.50 mm length (mm)", "0.15 mm length (mm)", "Vias", "Longest thin run (mm)"]
LOOPS = [
    "Board",
    "IC pin",
    "Capacitor pin",
    "Net",
    "Pad centres (mm)",
    "Routed length (mm)",
    "Layer changes",
    "GND to via (mm)",
]


# Add directed edges at the 100 um centreline grid points, including corners.
def travel(graph, src, targets):
    queue = [(0, 0, src)]
    seen = set()
    while queue:
        d, hops, at = heapq.heappop(queue)
        if at in targets:
            return round(d, 3), hops
        if at in seen:
            continue
        seen.add(at)
        for nxt, cost, hop in graph[at]:
            if nxt not in seen:
                heapq.heappush(queue, (d + cost, hops + hop, nxt))
    raise RuntimeError(("No trace to pad centre", src, targets if len(targets) < 5 else "GND"))


def point(pt):
    return round(p.ToMM(pt.x) * 10), round(p.ToMM(pt.y) * 10)


def audit(k, b, board, power, loops):
    pins = {}
    assert b.GetTitleBlock().GetRevision() == DESIGNS[k]
    assert any(
        item.GetLayer() in (p.F_SilkS, p.B_SilkS)
        and isinstance(item, p.PCB_TEXT)
        and item.GetText() == DESIGNS[k]
        for item in b.GetDrawings()
    )
    assert b.GetCopperLayerCount() == 4
    m = via_rules.measure(b)
    assert not m["offenders"] and m["tightest_hole_to_smd_pad_mm"] >= 0.20, m
    print(k, m["vias"], "vias, minimum hole to SMD", m["tightest_hole_to_smd_pad_mm"], "mm")
    plane = next(z for z in b.Zones() if z.GetLayer() == p.In1_Cu and z.GetNetname() == "GND")
    copper = plane.GetFilledPolysList(p.In1_Cu)
    assert copper.OutlineCount() == 1, (k, copper.OutlineCount())
    count = 0
    fp = list(b.GetFootprints())
    for f in fp:
        for pad in f.Pads():
            pins[f.GetReference() + "." + pad.GetNumber()] = (pad.GetNetname(), pad.GetPosition())
    graph = defaultdict(lambda: defaultdict(list))
    returns = set()
    quantities = defaultdict(Counter)
    lengths = Counter()
    narrow = defaultdict(lambda: defaultdict(list))
    for t in b.GetTracks():
        n = t.GetNetname()
        g = graph[n]
        if isinstance(t, p.PCB_VIA):
            assert p.ToMM(t.GetDrillValue()) == 0.3 and p.ToMM(t.GetWidth(p.F_Cu)) == 0.6
            quantities[n]["vias"] += 1
            q = point(t.GetPosition())
            if n == "GND":
                returns.add((*q, p.F_Cu))
                assert copper.Contains(t.GetPosition()), (k, q)
                returns.add((*q, p.B_Cu))
            for z in (p.F_Cu, p.In2_Cu, p.B_Cu):
                for w in (p.F_Cu, p.In2_Cu, p.B_Cu):
                    if z != w:
                        g[(*q, z)].append(((*q, w), 1.6, 1))
            continue
        count += 1
        z = t.GetLayer()
        assert z != p.In1_Cu
        length = p.ToMM(t.GetLength())
        widths = p.ToMM(t.GetWidth())
        quantities[n][widths] += length
        lengths[b.GetLayerName(z)] += length
        x, y = point(t.GetStart())
        u, v = point(t.GetEnd())
        steps = max(abs(u - x), abs(v - y))
        assert steps > 0 and (x == u or y == v or abs(x - u) == abs(y - v))
        dx, dy = (u - x) // steps, (v - y) // steps
        for _ in range(steps):
            a, c = (x, y, z), (x + dx, y + dy, z)
            g[a].append((c, length / steps, 0))
            g[c].append((a, length / steps, 0))
            if n in supply and widths == 0.15:
                narrow[n][a].append((c, length / steps))
                narrow[n][c].append((a, length / steps))
            x, y = x + dx, y + dy
    for n in sorted(supply & set(quantities)):
        v = quantities[n]
        # Bound each contiguous narrow section by summing its branches.
        longest = 0
        todo = set(narrow[n])
        while todo:
            stack = [todo.pop()]
            span = 0
            while stack:
                for nxt, d in narrow[n][stack.pop()]:
                    span += d / 2
                    if nxt in todo:
                        todo.remove(nxt)
                        stack.append(nxt)
            longest = max(longest, span)
        power.append([k, n, round(v[0.5], 2), round(v[0.15], 2), v["vias"], round(longest, 2)])
    for u, num, c in BYPASSES[k]:
        r = "C" + str(c)
        src = f"U{u}.{num}"
        n, ic = pins[src]
        target = r + ".1"
        assert pins[target][0] == n

        def candidates(key):
            x, y = point(pins[key][1])
            return {
                (i, j, z)
                for i in range(x - 1, x + 2)
                for j in range(y - 1, y + 2)
                for z in (
                    [p.B_Cu, p.F_Cu, p.In2_Cu]
                    if key in {"U1.1", "U1.3", "U3.2", "U3.6"}
                    else [p.F_Cu]
                    if key.split(".")[0] in {"C9", "C10"}
                    else [p.B_Cu]
                )
                if (i, j, z) in graph[pins[key][0]]
                and math.hypot(i - p.ToMM(pins[key][1].x) * 10, j - p.ToMM(pins[key][1].y) * 10) < 0.073 * 10
            }

        def node(key):
            opts = candidates(key)
            assert opts, key
            return min(
                opts,
                key=lambda a: (
                    (a[0] - point(pins[key][1])[0]) ** 2 + (a[1] - point(pins[key][1])[1]) ** 2,
                    a,
                ),
            )

        d, h = travel(graph[n], node(target), candidates(src))
        ret = travel(graph["GND"], node(r + ".2"), returns)[0]
        assert pins[r + ".2"][0] == "GND"
        distance = math.dist(*(tuple(p.ToMM(q) for q in (at.x, at.y)) for at in (ic, pins[target][1])))
        loops.append([k, src, target, n, round(distance, 3), d, h, ret])
        assert not h, (src, target, "local bypass changes layer")
    return dict(
        design=DESIGNS[k],
        board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
        footprints=len(fp),
        tracks=count,
        routed_mm={l: round(x, 2) for l, x in lengths.items()},
        solder_pad_vias=m,
        ground_vias_checked=len(returns) // 2,
        in1_filled_regions=copper.OutlineCount(),
    )
