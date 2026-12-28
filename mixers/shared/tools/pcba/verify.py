"""Audit the carrier pair against the validated unframed stack before plotting anything."""

import csv
import hashlib
import itertools
import json
import math
import sys
from collections import Counter

import pcbnew as p
from carrier import (
    FIDS,
    HOLES,
    OUT,
    REV,
    SINGLE,
    SOURCE,
    WIDTH,
    H,
    M,
    W,
    X,
    Y,
    bites,
)
from pricing import PARTS
from projects import MIXERS

sys.path.insert(0, str(MIXERS.parent / "tools"))
from boardkit import via_rules


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def at(a):
    return a.x, a.y


def xy(v):
    return (round(v.x / 1e6 - X, 5), round(v.y / 1e6 - Y, 5))


def bbox(a):
    box = a.GetBoundingBox()
    return (*xy(box.GetOrigin()), *xy(box.GetEnd()))


def bounds(boxes):
    l, t, r, d = zip(*boxes)
    return min(l), min(t), max(r), max(d)


def copper(b):
    tracks = []
    for t in b.GetTracks():
        n = t.GetNetname()
        if isinstance(t, p.PCB_VIA):
            tracks.append((n, "via", at(t.GetPosition()), t.GetDrillValue(), t.GetWidth(p.F_Cu)))
        else:
            tracks.append(
                (
                    n,
                    "trace",
                    t.GetLayer(),
                    at(t.GetStart()),
                    at(t.GetEnd()),
                    t.GetWidth(),
                )
            )
    return hashlib.sha256(json.dumps(sorted(tracks)).encode()).hexdigest()


def components(b):
    return {
        f.GetReference(): (
            f.GetValue(),
            str(f.GetFPID().GetLibItemName()),
            at(f.GetPosition()),
            f.IsFlipped(),
            f.GetOrientationDegrees(),
            sorted(
                (
                    a.GetNumber(),
                    a.GetNetname(),
                    at(a.GetPosition()),
                    at(a.GetSize()),
                    at(a.GetDrillSize()),
                    a.GetShape(),
                    str(a.GetLayerSet().FmtHex()),
                )
                for a in f.Pads()
            ),
        )
        for f in b.GetFootprints()
        if f.GetReference() != "MH1"
    }


def face_slots(board):
    """Measure the nominal copper left on both axes of each centred oval."""
    rings = []
    for pad in board.GetPads():
        if pad.GetDrillShape() != p.PAD_DRILL_SHAPE_OBLONG:
            continue
        assert pad.GetAttribute() == p.PAD_ATTRIB_PTH and pad.GetShape() == p.PAD_SHAPE_OVAL
        assert at(pad.GetOffset()) == (0, 0)
        dx, dy = at(pad.GetDrillSize())
        px, py = at(pad.GetSize())
        assert max(dx, dy) >= 2 * min(dx, dy) >= 1_000_000
        rings.append(min(px - dx, py - dy) / 2e6)
    assert len(rings) == 59 and min(rings) >= 0.25
    return {"count": len(rings), "minimum_nominal_ring_mm": min(rings)}


def separation(body, other):
    return math.hypot(
        max(0, body[0] - other[2], other[0] - body[2]),
        max(0, body[1] - other[3], other[1] - body[3]),
    )


def assembly_gaps(name, parts, centres):
    """Conservative bounds include pads and Fab artwork. Measure the whole bridge."""
    from carrier import STATIONS

    checks = {}
    for i, (x, y) in enumerate(centres, 1):
        gap = min(separation((x, y, x, y), obstacle) for r in parts for obstacle in r["obstacles"])
        assert gap >= 2.25, ("M2 hardware", name, i, gap)
        checks[f"mount_{i}_centre_to_part_mm"] = round(gap, 4)
    if name == "Engine":
        chips = [r for r in parts if r["auto"]]
        tabs = [
            (x, y - 2.3, x, y + 2.3)
            for x, stations in zip((0, W), STATIONS[name])
            for y in stations
        ]
        gap = min(separation(tab, r["box"]) for tab in tabs for r in chips)
        assert gap >= 2.5, ("breakaway tab", gap)
        checks["bridge_to_reflow_mm"] = round(gap, 4)
        for r in parts:
            if r["value"] == "SSI2164":
                gap = min(
                    separation(a[3:], b[3:])
                    for a in r["pads"]
                    for chip in chips
                    for b in chip["pads"]
                )
                assert gap >= 1.0, ("hand solder", r["ref"], gap)
                checks[r["ref"] + "_to_reflow_pad_mm"] = round(gap, 4)
    return checks


def clearance(parts):
    # JLCPCB spacing table, chip to chip and chip to IC. For larger packages
    # without a row, apply a 0.5 mm screening value. Include lands and bodies.
    results = {}
    for a, b in itertools.combinations(parts, 2):
        if not (a["smd"] and b["smd"]) or a["side"] != b["side"]:
            continue
        gap = separation(a["box"], b["box"])

        def group(n):
            fp = n["foot"]
            if "SOT-23" in fp:
                return "sot"
            if fp.startswith(("SOIC", "TSSOP", "VSSOP")):
                return "so"
            if fp.startswith(("CP_", "TO-")):
                return "large"
            if "1206" in fp or "1210" in fp:
                return "1206"
            return "chip"

        groups = sorted([group(a), group(b)])
        if "large" in groups or groups == ["so", "so"]:
            min_gap = 0.5
        elif "so" in groups or groups == ["sot", "sot"]:
            min_gap = 0.4
        elif "sot" in groups:
            min_gap = 0.2
        elif groups == ["1206", "1206"]:
            min_gap = 0.35
        elif "1206" in groups:
            min_gap = 0.25
        else:
            min_gap = 0.18
        key = "-".join(groups)
        if key not in results or gap < results[key]["gap_mm"]:
            results[key] = {
                "gap_mm": round(gap, 5),
                "pair": [a["ref"], b["ref"]],
                "target_mm": min_gap,
            }
    return results


def verify(name, pos, drc):
    file = OUT / name / (name + ".kicad_pcb")
    parent = SOURCE / name / file.name
    core = json.loads((SOURCE / "Validation.json").read_text())["boards"][name]
    assert core["board_sha256"] == sha(parent)
    old = p.LoadBoard(str(parent))
    b = p.LoadBoard(str(file))
    assert components(old) == components(b)
    assert len(b.GetFootprints()) == core["footprints"] + 1
    assert b.GetCopperLayerCount() == core["layers"]
    assert copper(b) == core["tracks_vias_sha256"]
    assert not drc["violations"] and not drc["unconnected_items"]
    via_rules.require_rule(OUT / name, name)
    assert sha(OUT / name / (name + ".kicad_dru")) == sha(SOURCE / name / (name + ".kicad_dru"))
    evidence = via_rules.measure(b)
    assert evidence["vias_in_smd_pads"] == 0 and evidence["tightest_hole_to_smd_pad_mm"] >= 0.15
    assert xy(b.GetDesignSettings().GetAuxOrigin()) == (-M, H)
    edges = [g for g in b.GetDrawings() if g.GetLayer() == p.Edge_Cuts]
    if REV == "P4":
        from layout import MOUNTS, POS

        mount_holes = [g for g in edges if g.GetShape() == p.SHAPE_T_CIRCLE]
        assert sorted((xy(g.GetCenter()), g.GetRadius()) for g in mount_holes) == [
            ((round(x + POS[0] - X, 5), round(y + POS[1] - Y, 5)), 1100000) for x, y in MOUNTS
        ]
        edges = [g for g in edges if g.GetShape() != p.SHAPE_T_CIRCLE]
    assert len(edges) == 36
    points = Counter(xy(q) for g in edges for q in (g.GetStart(), g.GetEnd()))
    assert set(points.values()) == {2}, points
    assert bounds([q + q for q in points]) == (-M, 0, round(W + M, 5), H)
    if name == "Engine":
        plane = [z for z in b.Zones() if z.GetLayer() == p.In1_Cu and z.GetNetname() == "GND"]
        assert len(plane) == 1 and plane[0].GetFilledPolysList(p.In1_Cu).OutlineCount() == 1
    tooling = list(b.FindFootprintByReference("MH1").Pads())
    assert len(tooling) == 39
    for side in [p.F_Cu, p.B_Cu]:
        fids = [a for a in tooling if a.GetAttribute() == p.PAD_ATTRIB_SMD and a.IsOnLayer(side)]
        assert sorted(xy(a.GetPosition()) for a in fids) == sorted(
            (round(x, 5), y) for x, y in FIDS
        )
        for a in fids:
            assert (
                a.GetSize().x == a.GetSize().y == 1000000 and a.GetLocalSolderMaskMargin() == 500000
            )
            assert not a.IsOnLayer(p.F_Paste) and not a.IsOnLayer(p.B_Paste)
    for d, centres in [(0.6, bites(name)), (1.152, HOLES)]:
        holes = [
            a
            for a in tooling
            if a.GetAttribute() == p.PAD_ATTRIB_NPTH and a.GetDrillSize().x == p.FromMM(d)
        ]
        assert sorted(xy(a.GetPosition()) for a in holes) == sorted(
            (round(x, 5), round(y, 5)) for x, y in centres
        )
    raw = list(csv.DictReader(pos.read_text().splitlines()))
    index = {r["Ref"]: r for r in raw}
    assert len(raw) == len(index)
    parts = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = f.GetReference()
        if ref == "MH1":
            continue
        if ref.startswith("TP"):
            assert REV == "P4" and ref not in index
            continue
        val = f.GetValue()
        side = "Bottom" if f.IsFlipped() else "Top"
        origin = xy(f.GetPosition())
        rot = f.GetOrientationDegrees() % 360
        smd = bool(f.GetAttributes() & p.FP_SMD)
        auto = smd and val != "SSI2164" and not (SINGLE and val in ("GREEN", "RED"))
        foot = str(f.GetFPID().GetLibItemName())
        assert (ref in index) == auto, ref
        x = round(origin[0] + M, 5)
        y = round(H - origin[1], 5)
        if auto:
            row = index[ref]
            assert PARTS[val]["Footprint"] == row["Package"] == foot and row["Val"] == val
            assert (float(row["PosX"]), float(row["PosY"])) == (x, y)
            assert row["Side"].title() == side and float(row["Rot"]) % 360 == rot
        pins = [a for a in f.Pads() if a.GetNumber()]
        assert pins
        pads = [
            (a.GetNumber(), *xy(a.GetPosition()), *bbox(a))
            for a in f.Pads()
            if a.GetNumber() or a.GetAttribute() == p.PAD_ATTRIB_NPTH
        ]
        fab = [
            bbox(g)
            for g in f.GraphicalItems()
            if g.GetLayer() in (p.F_Fab, p.B_Fab) and isinstance(g, p.PCB_SHAPE)
        ]
        box = bounds([r[3:] for r in pads] + fab)
        parts.append(
            {
                "ref": ref,
                "side": side,
                "x": x,
                "y": y,
                "rot": rot,
                "foot": foot,
                "value": val,
                "smd": smd,
                "auto": auto,
                "joints": len(pins),
                "pads": pads,
                "paste": [
                    xy(a.GetPosition())
                    for a in f.Pads()
                    if a.IsOnLayer(p.B_Paste if f.IsFlipped() else p.F_Paste)
                ],
                "box": box,
                "obstacles": [a[3:] for a in pads] + ([bounds(fab)] if fab else []),
            }
        )
    if REV == "P4":
        assert len(index) == (147 if name == "Face" else 373)
    else:
        assert len(index) == ((136 if SINGLE else 152) if name == "Face" else 384)
    if SINGLE:
        assert {r["side"] for r in parts if r["auto"]} == (
            {"Bottom"} if name == "Face" else {"Top"}
        )
        assert Counter(r["value"] for r in parts if r["smd"] and not r["auto"]) == (
            Counter(GREEN=8, RED=8) if name == "Face" else Counter(SSI2164=3)
        )
    checks = clearance(parts)
    print(
        name,
        len(index),
        "placements",
        sum(s["joints"] for s in parts if s["auto"]),
        "joints",
    )
    report = {
        "board_sha256": sha(file),
        "parent_sha256": sha(parent),
        "tracks_vias_sha256": copper(b),
        ("core_footprints_and_copper_match" if SINGLE else "p1_footprints_and_copper_match"): True,
        "unconnected": 0,
        "drc_violations": 0,
        "via_check": evidence,
        "clearances": checks,
        "tooling_holes": 3,
        "fiducials_per_side": 3,
        "breakaway_holes": 30,
        "carrier_mm": [WIDTH, H],
        "finished_mm": [W, H],
        "kicad": drc["kicad_version"],
        "placements": dict(Counter(s["side"] for s in parts if s["auto"])),
        "manual": sum(not s["auto"] for s in parts),
    }
    if REV == "P4":
        from audio import check_audio
        from production import verify_production

        if name == "Face":
            report["plated_slots"] = face_slots(b)
        report["assembly_gaps"] = assembly_gaps(
            name, parts, [xy(g.GetCenter()) for g in mount_holes]
        )
        report["audio_checks"] = check_audio(file)
        report["production"] = verify_production(b, name)
        assert report["production"] == core["production"]
        assert report["audio_checks"] == core["audio_checks"]
    return parts, report
