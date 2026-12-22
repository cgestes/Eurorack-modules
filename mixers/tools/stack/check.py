"""Re-read both native boards and compare their union with a new parent netlist."""

import csv
import hashlib
import heapq
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as p

from layout import BASE, EDGE, NAMES, OUT, POS, RAILS, RAW, ROOT, bypass, fixed, read

sys.path.insert(0, str(ROOT.parent / "NLC" / "scripts"))
import via_rules


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def at(pt):
    return (pt.x, pt.y)


def local(pt):
    return [round(x - off, 6) for x, off in zip(p.ToMM(pt), POS)]


def xy(a):
    return at(a.GetPosition())


def length(a, b):
    return math.dist(a, b) / 1e6


def table(file, rows):
    with open(OUT / file, "w", newline="") as dest:
        csv.writer(dest, lineterminator="\n").writerows(rows)


def run(*args):
    subprocess.run(["kicad-cli", *map(str, args)], check=True)


def route_length(path, src, dst):
    # The bypass fanouts are routed directly on the package side. Use only
    # their 220 um tracks and snap each endpoint inside its pad by <= 71 um.
    todo = [(0, t) for t in path if length(t, xy(src)) <= 0.071]
    heapq.heapify(todo)
    seen = set()
    while todo:
        d, node = heapq.heappop(todo)
        if node in seen:
            continue
        if length(node, xy(dst)) <= 0.071:
            return round(d, 4)
        seen.add(node)
        for q in path[node]:
            heapq.heappush(todo, (d + length(node, q), q))
    raise AssertionError(
        (
            "Missing direct bypass",
            src.GetParentFootprint().GetReference(),
            dst.GetParentFootprint().GetReference(),
        )
    )


def main(work):
    src = BASE / "B-MIX.kicad_sch"
    run("sch", "erc", "--exit-code-violations", "--format", "json", "-o", work / "erc.json", src)
    run("sch", "export", "netlist", "--format", "kicadxml", "-o", work / "mix.xml", src)
    parts, pins, groups = read(work / "mix.xml")
    summary = {
        "schematic": "B-MIX A2.8",
        "erc_violations": 0,
        "schematic_footprints": len(parts) - 4,
        "schematic_netlist_sha256": hashlib.sha256(
            json.dumps([parts, pins], sort_keys=True).encode()
        ).hexdigest(),
        "boards": {},
    }
    bypasses = [
        [
            "Board",
            "IC",
            "Pin",
            "Supply",
            "Capacitor",
            "Direct copper mm",
            "Layer",
            "Closest GND via or PTH centre from capacitor GND pad mm",
        ]
    ]
    assembly = [
        [
            "Board",
            "Reference",
            "Value",
            "Side",
            "Origin X mm",
            "Origin Y mm",
            "KiCad rotation deg",
            "Footprint",
        ]
    ]
    stack = [["Face", "Engine", "Pin", "Net", "X mm", "Y mm"]]
    locked = fixed()
    connectors = {}
    sources = 0
    seen = set()
    for i, name in enumerate(NAMES):
        folder = OUT / name
        via_rules.require_rule(folder, name)
        file = folder / (name + ".kicad_pcb")
        report = work / (name + ".json")
        run(
            "pcb",
            "drc",
            "--refill-zones",
            "--all-track-errors",
            "--exit-code-violations",
            "--format",
            "json",
            "-o",
            report,
            file,
        )
        drc = json.loads(report.read_text())
        assert not drc["violations"] and not drc["unconnected_items"]
        b = p.LoadBoard(str(file))
        assert b.GetCopperLayerCount() == (4 if i else 2)
        assert b.GetDesignSettings().m_MinClearance >= 150000
        smd = via_rules.measure(b)
        assert smd["vias_in_smd_pads"] == 0 and smd["tightest_hole_to_smd_pad_mm"] >= 0.15
        x, y, X, Y = EDGE
        corners = {(x, y), (X, y), (X, Y), (x, Y)}
        edges = [g for g in b.GetDrawings() if g.GetLayer() == p.Edge_Cuts]
        assert len(edges) == 4
        assert (
            {tuple(local(g.GetStart())) for g in edges}
            == corners
            == {tuple(local(g.GetEnd())) for g in edges}
        )
        for g in edges:
            assert g.GetStart().x == g.GetEnd().x or g.GetStart().y == g.GetEnd().y
        shapes = {}
        ground = []
        for zone in b.Zones():
            l = zone.GetLayer()
            assert zone.GetNetname() == "GND"
            poly = zone.GetFilledPolysList(l)
            shapes[b.GetLayerName(l)] = {
                "regions": poly.OutlineCount(),
                "mm2": round(poly.Area() / 1e12, 2),
            }
        if i:
            assert shapes["In1.Cu"]["regions"] == 1
        fps = {f.GetReference(): f for f in b.GetFootprints()}
        assert (
            len(b.GetFootprints()) == len(fps)
            and set(fps) == groups[i]
            and not seen.intersection(fps)
        )
        seen.update(fps)
        envelopes = {}
        for role, ids in [("fab", (p.F_Fab, p.B_Fab)), ("courtyard", (p.F_CrtYd, p.B_CrtYd))]:
            boxes = [
                g.GetBoundingBox()
                for f in fps.values()
                for g in f.GraphicalItems()
                if g.GetLayer() in ids and isinstance(g, p.PCB_SHAPE)
            ]
            left, top = zip(*(local(bb.GetOrigin()) for bb in boxes))
            right, bottom = zip(*(local(bb.GetEnd()) for bb in boxes))
            limits = [min(left), min(top), max(right), max(bottom)]
            if role == "fab":
                assert (
                    limits[0] >= 0 and limits[1] >= y and limits[2] <= 50.48 and limits[3] <= Y
                ), limits
            envelopes[role] = limits
        pads = {}
        for r in sorted(fps):
            f = fps[r]
            lib = f.GetFPID()
            foot = str(lib.GetLibNickname()) + ":" + str(lib.GetLibItemName())
            assert (f.GetValue(), foot) == parts[r], (r, parts[r], f.GetValue(), foot)
            if r in locked:
                assert bool(f.IsFlipped()) == bool(locked[r][3]), r
            if r in locked and len(locked[r]) == 4:
                assert math.dist(local(f.GetPosition()), locked[r][:2]) < 0.001, r
            assembly.append(
                [
                    name,
                    r,
                    f.GetValue(),
                    "B" if f.IsFlipped() else "F",
                    *local(f.GetPosition()),
                    f.GetOrientationDegrees(),
                    foot,
                ]
            )
            actual = {}
            for a in f.Pads():
                q = a.GetBoundingBox()
                u, v = local(q.GetOrigin())
                U, V = local(q.GetEnd())
                assert u >= x and v >= y and U <= X and V <= Y, (r, u, v, U, V)
                n = a.GetNetname()
                k = a.GetNumber()
                if not k:
                    assert not n
                    continue
                assert n == pins[r][k], (r, k, n, pins[r][k])
                pads[r, k] = a
                actual[k] = n
                if n == "GND" and a.GetAttribute() != p.PAD_ATTRIB_SMD:
                    ground.append(xy(a))
                if r in ("J709", "J710", "J711", "J712"):
                    connectors[r, k] = (n, local(a.GetPosition()))
                else:
                    sources += 1
            assert actual == pins[r], (r, actual, pins[r])
        paths = defaultdict(lambda: defaultdict(set))
        rails = defaultdict(Counter)
        layers = Counter()
        summing = Counter()
        sums = ("Net-(U708A-−)", "Net-(U708C-−)")
        copper = []
        for t in b.GetTracks():
            n = t.GetNetname()
            if isinstance(t, p.PCB_VIA):
                copper.append((n, "via", xy(t), t.GetDrillValue(), t.GetWidth(p.F_Cu)))
                assert n not in sums
                if n == "GND":
                    ground.append(xy(t))
                continue
            l = t.GetLayer()
            w = t.GetWidth()
            a = at(t.GetStart())
            c = at(t.GetEnd())
            assert l != p.In1_Cu
            copper.append((n, "trace", l, a, c, w))
            layers[b.GetLayerName(l)] += length(a, c)
            if n in sums:
                assert l == p.F_Cu
                summing[n] += length(a, c)
            if n in RAILS[1:] + RAW:
                assert w in (220000, 500000)
                rails[n][str(w // 1000) + "um_mm"] += length(a, c)
                if w == 220000:
                    paths[n, l][a].add(c)
                    paths[n, l][c].add(a)
        for (u, pin), c in bypass().items():
            if u not in fps:
                continue
            src = pads[u, pin]
            cap = pads[c, "1"]
            g = pads[c, "2"]
            n = src.GetNetname()
            side = p.B_Cu if src.IsOnLayer(p.B_Cu) else p.F_Cu
            assert n == cap.GetNetname() and cap.IsOnLayer(side) and g.GetNetname() == "GND"
            d = route_length(paths[n, side], src, cap)
            ret = min(length(t, xy(g)) for t in ground)
            bypasses.append([name, u, pin, n, c, d, b.GetLayerName(side), round(ret, 4)])
        if i:
            assert set(summing) == set(sums)
            assert (
                pads["J708", "1"].GetNetname() == pads["J708", "2"].GetNetname() == "/Supply/RAW_N"
            )
            assert xy(pads["J708", "1"])[1] < xy(pads["J708", "10"])[1]
        summary["boards"][name] = {
            "board_sha256": sha(file),
            "tracks_vias_sha256": hashlib.sha256(json.dumps(sorted(copper)).encode()).hexdigest(),
            "graphic_bounds_mm": envelopes,
            "kicad": drc["kicad_version"],
            "drc_violations": 0,
            "unconnected": 0,
            "footprints": len(fps),
            "numbered_pads": len(pads),
            "layers": b.GetCopperLayerCount(),
            "outline_mm": [round(X - x, 3), round(Y - y, 3)],
            "ground_fills": shapes,
            "solder_pad_vias": smd,
            "trace_length_mm": {k: round(v, 3) for k, v in sorted(layers.items())},
            "supply_copper": {
                n: {k: round(v, 3) for k, v in row.items()} for n, row in sorted(rails.items())
            },
            "main_inverting_nodes_mm": {n: round(v, 3) for n, v in summing.items()},
        }
    assert seen == set(parts)
    for a, b in [("J709", "J711"), ("J710", "J712")]:
        for k in range(1, 37):
            n, pt = connectors[a, str(k)]
            assert connectors[b, str(k)] == (n, pt)
            stack.append([a, b, k, n, *pt])
    assert len(bypasses) - 1 == len(bypass())
    summary.update(
        schematic_pads=sources,
        matching_stack_contacts=len(stack) - 1,
        direct_bypasses=len(bypasses) - 1,
        max_direct_bypass_mm=max(row[5] for row in bypasses[1:]),
    )
    table("Bypass.csv", bypasses)
    table("Stack.csv", stack)
    table("Assembly.csv", assembly)
    (OUT / "Validation.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    )
    print("Checked", sources, "parent pads and", len(stack) - 1, "stack contacts")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        main(Path(work))
