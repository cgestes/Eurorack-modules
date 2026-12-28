"""Re-read both native boards and compare their union with a new parent netlist."""

import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import parity
from production import verify_production
import pcbnew as p
from audio import check_audio, route_length
from layout import (
    EDGE,
    MOUNTS,
    NAMES,
    OUT,
    P4,
    POS,
    RAILS,
    RAW,
    TEST_NETS,
    bypass,
    fixed,
    legacy_project,
    read,
)

from projects import ARCHIVE, MIXERS

sys.path.insert(0, str(MIXERS.parent / "tools"))
from boardkit import via_rules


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


def main(work):
    src = legacy_project(work) / "B-MIX.kicad_sch"
    run("sch", "erc", "--exit-code-violations", "--format", "json", "-o", work / "erc.json", src)
    run("sch", "export", "netlist", "--format", "kicadxml", "-o", work / "mix.xml", src)
    parts, pins, groups = read(work / "mix.xml")
    if P4:
        # Compare with P1 without the A2.10 probes and with P1's connector rows.
        original_pins = {r: v for r, v in pins.items() if r not in TEST_NETS}
        original_parts = {r: parts[r] for r in original_pins}
        with (ARCHIVE / "B-MIX/Stack.csv").open() as stream:
            for row in csv.DictReader(stream):
                for side in NAMES:
                    original_pins[row[side]] = {**original_pins[row[side]], row["Pin"]: row["Net"]}
    summary = {
        "schematic": "B-MIX A2.10" if P4 else "B-MIX A2.9",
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
    if P4:
        summary["p1_stack_normalized_sha256"] = hashlib.sha256(
            json.dumps([original_parts, original_pins], sort_keys=True).encode()
        ).hexdigest()
    stack = [["Face", "Engine", "Pin", "Net", "X mm", "Y mm"]]
    locked = fixed()
    connectors = {}
    sources = 0
    seen = set()
    for i, name in enumerate(NAMES):
        folder = OUT / name
        via_rules.require_rule(folder, name)
        file = folder / (name + ".kicad_pcb")
        drc, parity_report = parity.check(file, work / "mix.xml")
        b = p.LoadBoard(str(file))
        assert b.GetCopperLayerCount() == (4 if i else 2)
        assert b.GetDesignSettings().m_MinClearance >= 150000
        smd = via_rules.measure(b)
        assert smd["vias_in_smd_pads"] == 0 and smd["tightest_hole_to_smd_pad_mm"] >= 0.15
        x, y, X, Y = EDGE
        corners = {(x, y), (X, y), (X, Y), (x, Y)}
        edges = [g for g in b.GetDrawings() if g.GetLayer() == p.Edge_Cuts]
        holes = [g for g in edges if g.GetShape() == p.SHAPE_T_CIRCLE]
        assert sorted((tuple(local(g.GetCenter())), g.GetRadius()) for g in holes) == [
            (pt, 1100000) for pt in MOUNTS
        ]
        edges = [g for g in edges if g.GetShape() != p.SHAPE_T_CIRCLE]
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
                if P4 and n in (RAW[0], RAW[2]) and l == p.In2_Cu:
                    assert w == 800000
                else:
                    assert w in (220000, 500000)
                rails[n][str(w // 1000) + "um_mm"] += length(a, c)
                # P4 keeps only the wider conductor where a trunk and
                # a local bypass coincide on the way into a pad.
                if P4 or w == 220000:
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
            if P4:
                assert d <= 2.35, (name, u, c, d)
            ret = min(length(t, xy(g)) for t in ground)
            bypasses.append([name, u, pin, n, c, d, b.GetLayerName(side), round(ret, 4)])
        if i:
            assert set(summing) == set(sums)
            assert (
                pads["J708", "1"].GetNetname() == pads["J708", "2"].GetNetname() == "/Supply/RAW_N"
            )
            assert xy(pads["J708", "1"])[1] < xy(pads["J708", "10"])[1]
        summary["boards"][name] = {
            **parity_report,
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
        if P4:
            summary["boards"][name]["production"] = verify_production(b, name)
            summary["boards"][name]["audio_checks"] = check_audio(file)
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
    table("Assembly.csv", [row for row in assembly if row[1] not in TEST_NETS])
    if P4:
        probes = {row[1]: row for row in assembly if row[1] in TEST_NETS}
        table("Test-points.csv", [
            ["Reference", "Net", "Board", "Side", "Diameter mm", "X from left mm", "Y from top mm"],
            *[[r, net, probes[r][0], "Top", 1.0 if r == "TP6" else 1.5,
               round(probes[r][4] - EDGE[0], 3), round(probes[r][5] - EDGE[1], 3)]
              for r, net in TEST_NETS.items()],
        ])
    (OUT / "Validation.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    )
    print("Checked", sources, "parent pads and", len(stack) - 1, "stack contacts")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        main(Path(work))
