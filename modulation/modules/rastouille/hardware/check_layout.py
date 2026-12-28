"""Re-read three routed KiCad boards. Audit via holes, stack, power widths and bypass routes."""

import csv, hashlib, heapq, json, math, os, subprocess, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
from projects import project
import pcbnew as p
here = Path(__file__).resolve()
if len(here.parents) > 4:  # rebuild.sh runs a copy and sets PYTHONPATH.
    sys.path.insert(0, str(here.parents[4] / "tools"))
from boardkit import via_rules

assert __debug__
CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
out = Path("review")
out.mkdir(exist_ok=True)
supply = set("POS_IN NEG_IN +12A -12A VSYS BOOST REG5 V15 VA5 VIO3 3V3 REF3 J4_PWR".split())
decouple = {
    "X": [],
    "Core": [
        (70,16,4), (71,16,11), (72,17,3), (73,18,3),
        (74,19,14), (75,20,14), (76,21,14), (77,22,14), (78,23,16), (79,24,16),
        (5, 1, 1),
        (6, 1, 3),
        (9, 3, 2),
        (10, 3, 6),
        (13, 4, 1),
        (14, 4, 3),
        (15, 5, 1),
        (16, 5, 3),
        (17, 6, 3),
        (18, 7, 14),
        (19, 8, 5),
        (20, 12, 16),
        (21, 14, 8),
        (59, 14, 1),
        (28, 9, 9),
        (30, 9, 30),
        (32, 9, 34),
        (34, 9, 5),
        (36, 9, 7),
        (37, 10, 28),
        (39, 10, 27),
        (41, 10, 30),
        (43, 10, 13),
        (43, 10, 15),
        (43, 10, 16),
        (45, 10, 26),
        (54, 11, 4),
        (56, 11, 11),
        (58, 13, 14),
        (64, 15, 4),
        (65, 15, 11),
    ],
    "Panel": [
        (113, 101, 16),
        (114, 102, 16),
        (123, 106, 16),
        (124, 107, 16),
        (126, 103, 4),
        (127, 104, 4),
        (128, 105, 4), (135,108,14),
    ],
}
eco = os.environ.get("RASTOUILLE_ECO") == "1"
if eco:
    decouple["Panel"] = [(c,u,3 if u in (103,104,105) else pin) for c,u,pin in decouple["Panel"]]
    decouple["Core"] = [row for row in decouple["Core"] if row[1] != 10]
    decouple["Core"].extend([(41, 10, 7), (43, 10, 16), (45, 10, 1)])
checks = {}
pins = {}
power = [["Board", "Rail", "0.50 mm length (mm)", "0.16 mm length (mm)", "Vias", "Longest thin run (mm)"]]
loops = [
    ["Board", "IC pin", "Capacitor pin", "Net", "Routed length (mm)", "Layer changes", "GND to via (mm)"]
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


def audit(k):
    slug = "Rastouille-" + k
    folder = project(slug)
    board = folder / (slug + ".kicad_pcb")
    via_rules.require_rule(folder, slug)
    with tempfile.TemporaryDirectory() as work:
        report = Path(work) / "drc.json"
        subprocess.run(
            [
                CLI,
                "pcb",
                "drc",
                "--refill-zones",
                "--schematic-parity",
                "--severity-all",
                "--exit-code-violations",
                "--format",
                "json",
                "-o",
                str(report),
                str(board),
            ],
            check=True,
            stderr=subprocess.DEVNULL,
        )
        drc = json.loads(report.read_text())
        for field in ("violations", "unconnected_items", "schematic_parity"):
            assert not drc[field], drc[field][:2]
        drc.pop("date", None)
        (out / (k + "-drc.json")).write_text(json.dumps(drc, indent=2) + "\n")
    b = p.LoadBoard(str(board))
    assert b.GetCopperLayerCount() == 4
    m = via_rules.measure(b)
    assert not m["offenders"] and m["tightest_hole_to_smd_pad_mm"] >= 0.20, m
    print(k, m["vias"], "vias, minimum hole to SMD", m["tightest_hole_to_smd_pad_mm"], "mm")
    count = 0
    fp = list(b.GetFootprints())
    for f in fp:
        for pad in f.Pads():
            pins[f.GetReference() + "." + pad.GetNumber()] = (pad.GetNetname(), pad.GetPosition())
    if k == "J":
        # Passive two-sided routing on the four-layer carrier, no inner planes.
        assert all(z.GetLayer() in (p.F_Cu, p.B_Cu) for z in b.Zones())
        assert all(isinstance(t, p.PCB_VIA) or t.GetLayer() in (p.F_Cu, p.B_Cu) for t in b.GetTracks())
        checks[k] = dict(
            board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
            footprints=len(fp), solder_pad_vias=m,
            drc={field: len(drc[field]) for field in ("violations", "unconnected_items", "schematic_parity")},
        )
        return b
    plane = next(z for z in b.Zones() if z.GetLayer() == p.In1_Cu and z.GetNetname() == "GND")
    copper = plane.GetFilledPolysList(p.In1_Cu)
    assert copper.OutlineCount() == 1, (k, copper.OutlineCount())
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
            if n in supply and widths == 0.16:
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
        power.append([k, n, round(v[0.5], 2), round(v[0.16], 2), v["vias"], round(longest, 2)])
    for c, u, num in decouple[k]:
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
                    [p.B_Cu, p.F_Cu]
                    if key in ["U1.1", "U1.3", "U3.2", "U3.6"]
                    else [p.F_Cu]
                    if key.split(".")[0] in ("C9", "C10")
                    else [p.B_Cu]
                )
                if (i, j, z) in graph[pins[key][0]]
                and math.hypot(i - p.ToMM(pins[key][1].x) * 10, j - p.ToMM(pins[key][1].y) * 10)
                < 0.073 * 10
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
        loops.append([k, src, target, n, d, h, ret])
        assert not h, (src, target, "local bypass changes layer")
        if d > 4.5:
            print("review", src, target, d, h, ret)
    checks[k] = dict(
        board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
        footprints=len(fp),
        tracks=count,
        routed_mm={l: round(x, 2) for l, x in lengths.items()},
        solder_pad_vias=m,
        ground_vias_checked=len(returns) // 2,
        in1_filled_regions=copper.OutlineCount(),
        drc={field: len(drc[field]) for field in ("violations", "unconnected_items", "schematic_parity")},
    )
    return b


expander = "J" if eco else "X"
boards = [audit(k) for k in ("Core", "Panel", expander)]
stack = list(csv.DictReader(open("Stack.csv")))
assert len(stack) == 70
for row in stack:
    for side in ["Core", "Panel"]:
        n, pt = pins[row[side] + "." + row["Pin"]]
        assert n == row["Signal"]
        if side == "Core":
            origin = pt
        else:
            assert origin == pt, (row, origin, pt)
for ref, values in [("D12", ("V15", "GND")), ("D13", ("GND", "-12A"))]:
    for j, value in enumerate(values, 1):
        assert pins[ref + "." + str(j)][0] == value
cable=list(csv.DictReader(open("Harness.csv")))
assert len(cable)==14
for row in cable:
    for side in ["Core",expander]:
        assert pins[row[side]+"."+row["Pin"]][0]==row["Signal"]
checks["harness_contacts"]=len(cable)
print("70 matching contacts at identical coordinates. Both clamps oriented correctly.")
checks["stack_contacts"] = len(stack)
checks["kicad"] = p.Version()
(out / "layout-checks.json").write_text(json.dumps(checks, indent=2) + "\n")
for name, data in [("power-widths", power), ("bypasses", loops)]:
    with (out / (name + ".csv")).open("w", newline="") as f:
        csv.writer(f).writerows(data)
