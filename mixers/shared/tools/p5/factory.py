"""P5 production audit and single-panel Economic export. Run with KiCad Python."""

import csv
import json
import math
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from design import ALIAS, HERE, OUT, P4, ROWS, verify
from projects import CIRCUITS, historical_job, set_job
from layout_checks import check_vca_clearance
from boards5 import X, Y, W, NAMES, p
from panel import LEFT, SHEET, STATIONS, TAB, TOP_TABS
from parity5 import allocation, check

# Share the validated numbered supplier lands, P4 component list, stencil check,
# physical geometry tests and drawing code. P4 files are read-only inputs.
os.environ.update(BMIX_ECONOMIC="P4", BMIX_OUTPUT=str(P4 / "Core"))
sys.path.insert(0, str(HERE.parent / "pcba"))
import drawing
from pricing import has_economic_loading_fee
from order import PARTS as P4_PARTS, M, placement, run, write
from access import face_title_clearance, probes, label_distances
from verify import bounds, bbox, clearance, face_slots, separation, sha, xy
from audio import check_audio
from production import verify_legend
from layout import RAW, RAILS
from boardkit import via_rules

ORDER = set_job(OUT)
CORE = OUT / "Core"
PANEL = OUT / "Panel/Panel.kicad_pcb"


def read(file):
    return list(csv.DictReader(file.read_text().splitlines()))


# The current family shares the rail capacitor. Keep P4 and its cost baseline frozen.
PARTS = P4_PARTS.copy()
for row in read(HERE / "sourcing.csv"):
    assert row["Footprint"] == P4_PARTS[row["Value"]]["Footprint"]
    PARTS[row["Value"]] = row


# Only these P5 positions may use 1% parts. The schematic's nominal values
# also occur in precision networks and on the two expanders.
BASIC_REFS = {
    "10k": {f"R{i}{n}" for i in range(1, 7) for n in (20, 23)},  # switch and level filter
    "20k": {f"R{i}{n}" for i in range(1, 7) for n in (13, 14)} | {"R731", "R739"},  # meters
    "100k": {f"R{i}16" for i in range(1, 7)} | {"R733", "R741"},  # meter dividers
}


def order_parts(auto):
    """Keep schematic values intact and qualify both tolerances in the order."""
    catalog = {row["Value"]: row for row in read(HERE / "basic.csv")}
    assert set(catalog) == {v + " 1%" for v in BASIC_REFS}
    for value, row in PARTS.items():
        label = value + " 0.1%" if value in BASIC_REFS else value
        catalog[label] = {**row, "Value": label}
    selected = []
    for r in auto:
        value = r["value"]
        if value in BASIC_REFS:
            value += " 1%" if r["ref"] in BASIC_REFS[value] else " 0.1%"
        assert catalog[value]["Footprint"] == r["foot"]
        selected.append(dict(r, value=value))
    return selected, catalog


def audit(file, board, w):
    name = file.stem
    assert board.GetCopperLayerCount() == 4
    ds = json.loads(file.with_suffix(".kicad_pro").read_text())["board"]["design_settings"]
    assert not ds["drc_exclusions"] and "warning" not in ds["rule_severities"].values()
    assert ds["rule_severities"]["missing_courtyard"] == "error"
    rules = ds["rules"]
    assert rules["min_text_height"] == 1 and rules["min_silk_clearance"] == 0.15
    assert (
        rules["min_hole_clearance"] == 0.2
        and "0.28mm" in file.with_suffix(".kicad_dru").read_text()
    )
    holes = via_rules.measure(board)
    assert not holes["offenders"]
    vias = [t for t in board.GetTracks() if isinstance(t, p.PCB_VIA)]
    grounds = [v.GetPosition() for v in vias if v.GetNetname().endswith("GND")]
    length = sum(t.GetLength() for t in board.GetTracks() if not isinstance(t, p.PCB_VIA)) / 1e6
    result = dict(
        sha256=sha(file),
        layers=4,
        track_mm=round(length, 3),
        vias=len(vias),
        ground_vias=len(grounds),
        hole_to_smd_mm=holes["tightest_hole_to_smd_pad_mm"],
    )
    if name in ("Engine", "Panel"):
        check_vca_clearance(board, panel=name == "Panel")
    if name == "Engine":
        raw = [v for v in vias if v.GetNetname() == "/Supply/RAW_N"]
        assert len(raw) == 2
        a, b = [xy(v.GetPosition()) for v in raw]
        assert math.dist(a, b) < 1.0
        result["raw_negative_vias"] = len(raw)
        pts = [xy(board.FindFootprintByReference(r).GetPosition()) for r in ("TP2", "TP21")]
        gap = math.dist(*pts) - 1.5
        assert gap >= 2.9
        result["TP2_to_TP21_mm"] = round(gap, 3)
    if name == "Face":
        (hole,) = [
            a
            for a in board.FindFootprintByReference("J602").Pads()
            if a.GetAttribute() == p.PAD_ATTRIB_NPTH
        ]
        x, y = xy(hole.GetPosition())

        def clearance_to_hole(t):
            a, b = xy(t.GetStart())
            u, v = xy(t.GetEnd())
            dx, dy = u - a, v - b
            k = max(0, min(1, ((x - a) * dx + (y - b) * dy) / (dx**2 + dy**2)))
            return (
                math.hypot(x - a - k * dx, y - b - k * dy)
                - (hole.GetDrillSize().x + t.GetWidth()) / 2e6
            )

        gap = min(
            clearance_to_hole(t)
            for t in board.GetTracks()
            if t.GetNetname() == "OK_L" and not isinstance(t, p.PCB_VIA)
        )
        assert gap >= 0.3
        result["OK_L_to_J602_mm"] = round(gap, 4)
    if name != "Engine":
        result["slots"] = face_slots(board)
    if name == "Panel":
        return result
    assert all(
        f.Reference().GetTextHeight() >= 1000000
        for f in board.GetFootprints()
        if f.Reference().IsVisible()
    )
    result["legends"] = verify_legend(board, use_printed_extents=True)
    result["references"] = label_distances(board)
    refs = grounds + [
        a.GetPosition()
        for a in board.GetPads()
        if a.GetAttribute() == p.PAD_ATTRIB_PTH and a.GetNetname() == "GND"
    ]

    def nearest(v):
        q = v.GetPosition()
        return min(math.hypot(q.x - g.x, q.y - g.y) for g in refs) / 1e6

    distances = [nearest(v) for v in vias if v.GetNetname() not in (*RAILS, *RAW)]
    assert max(distances) <= 3
    result.update(signal_vias=len(distances), max_return_mm=round(max(distances), 4))
    # Restore the old anonymous names in memory so the P4 checks classify identical roles.
    data = file.read_text()
    for old, new in ALIAS.items():
        data = data.replace('"' + new + '"', '"' + old + '"')
    temp = w / file.name
    temp.write_text(data)
    result["audio"] = check_audio(temp, headphone_probes=False)
    return result


def entries(name, board):
    """Finished-half coordinates, top-left datum. Preserve pads and body extents."""
    for f in sorted(board.GetFootprints(), key=lambda g: g.GetReference()):
        ref = f.GetReference()
        if ref.startswith("TP"):
            continue
        side = "Bottom" if f.IsFlipped() else "Top"
        val = f.GetValue()
        smd = bool(f.GetAttributes() & p.FP_SMD)
        auto = smd and val not in ("SSI2164", "RED", "GREEN")
        foot = str(f.GetFPID().GetLibItemName())
        pins = [(a.GetNumber(), *xy(a.GetPosition()), *bbox(a)) for a in f.Pads()]
        fab = [
            bbox(g)
            for g in f.GraphicalItems()
            if g.GetLayer() in (p.F_Fab, p.B_Fab) and isinstance(g, p.PCB_SHAPE)
        ]
        x, y = xy(f.GetPosition())
        yield dict(
            board=name,
            ref=ref,
            value=val,
            side=side,
            x=x,
            y=y,
            rot=f.GetOrientationDegrees() % 360,
            foot=foot,
            smd=smd,
            auto=auto,
            pads=pins,
            box=bounds([r[3:] for r in pins] + fab),
        )


def check_bridges(name, parts, stats):
    """Measure the full tab against pad + Fab envelopes on the finished board."""
    # The Face is flipped for reflow. Both original left edges share the centre gap.
    tabs = [
        (x, y - TAB / 2, x, y + TAB / 2)
        for x, group in [(0, 1), (W, 0 if name == "Face" else 2)]
        for y in STATIONS[group]
    ]
    if name in TOP_TABS:
        x = TOP_TABS[name] - LEFT[name]
        if name == "Face":
            x = W - x
        tabs.append((x - TAB / 2, 0, x + TAB / 2, 0))
    gap, ref = min(
        (separation(tab, r["box"]), r["ref"])
        for r in parts if r["board"] == name and r["auto"]
        for tab in tabs
    )
    assert TAB >= 5 and gap >= 2.5, (name, ref, gap)
    stats.update(bridge_to_reflow_mm=round(gap, 4), nearest_to_bridge=ref, tab_rows=len(tabs))


def check_half(name, board, parts, stats):
    if name == "Face":
        fp = {f.GetReference(): f for f in board.GetFootprints()}
        sites = [r for r in read(CIRCUITS / "Panel-map.csv") if r["module"] == "B-MIX"]
        for site in sites:
            refs = site["symbol_refs"].split()
            points = [xy(fp[r].GetPosition()) for r in refs]
            avg = [sum(k) / len(refs) for k in zip(*points)]
            assert (
                math.dist(avg, [float(site["x_mm"]) - 0.2, float(site["y_mm"]) - 9.25]) <= 0.005
            ), site
        assert len(sites) == 36
        for ref in ["D702", "D704", "D705", "D706"]:
            f = fp[ref]
            assert xy(f.GetPosition())[1] == 97.15
            assert f.FindPadByNumber("1").GetPosition().y < f.GetPosition().y
        # P5.1 puts the large stereo socket under LEVEL. Include both pot tabs
        # and all three jack contacts in the hand-soldering clearance check.
        stats["panel_sites"] = len(sites)
        stats["hand_to_smd_mm"] = {}
        for ref, angle, target in (("J702", 0, 0.80), ("J703", 0, 0.80), ("RV701", 270, 0.65)):
            assert fp[ref].GetOrientationDegrees() % 360 == angle, ref
            gap = min(
                separation(bbox(a), bbox(b))
                for a in fp[ref].Pads() if a.GetAttribute() == p.PAD_ATTRIB_PTH
                for b in board.GetPads() if b.GetAttribute() == p.PAD_ATTRIB_SMD
            )
            assert gap >= target, (ref, gap)
            stats["hand_to_smd_mm"][ref] = round(gap, 4)
    else:
        # Pin-1 arrow vertices on the three mirrored IDCs vs the adjacent
        # round stack lands. 0.06 mm line radius, 0.85 mm pad radius.
        fp = {f.GetReference(): f for f in board.GetFootprints()}
        gaps = []
        for r in ("J705", "J706", "J707"):
            for g in fp[r].GraphicalItems():
                if isinstance(g, p.PCB_SHAPE) and g.GetLayer() == p.B_SilkS:
                    for q in (g.GetStart(), g.GetEnd()):
                        for a in fp["J711"].Pads():
                            if a.GetNumber() != "1":
                                gaps.append(
                                    math.dist(xy(q), xy(a.GetPosition()))
                                    - (g.GetWidth() + a.GetSize().x) / 2e6
                                )
        assert min(gaps) >= 0.15, min(gaps)
        stats["IDC_arrow_to_stack_mm"] = round(min(gaps), 4)
        assert all(
            t.GetWidth() >= 800000
            for t in board.GetTracks()
            if t.GetNetname() in ("/Supply/RAW_P", "Net-(Q703-S)") and t.GetLayer() == p.In2_Cu
        )
    stats["machine"] = sum(r["auto"] for r in parts)
    stats["hand"] = len(parts) - stats["machine"]
    assert (stats["machine"], stats["hand"]) == ((147, 46) if name == "Face" else (373, 10))
    distances = clearance(parts)
    assert all(row["gap_mm"] >= row["target_mm"] for row in distances.values()), distances
    stats["components"] = distances
    check_bridges(name, parts, stats)
    chips = [r for r in parts if r["auto"]]
    for r in parts:
        if r["value"] == "SSI2164":
            gap = min(
                separation(a[3:], b[3:]) for a in r["pads"] for chip in chips for b in chip["pads"]
            )
            assert gap >= 1.0
            stats[r["ref"] + "_hand_gap_mm"] = round(gap, 4)
    drawing.OUT, drawing.REV = OUT, "P5.1" if name == "Face" else "P5"
    drawing.draw(name, parts)


def inspect(w, boards):
    expected = allocation()
    core = {}
    parts = []
    for name in (*NAMES, "Panel"):
        file = OUT / name / (name + ".kicad_pcb")
        b = boards[name] = p.LoadBoard(str(file))
        stats = core[name] = audit(file, b, w)
        if name in ("Face", "Panel"):
            stats["face_title_lower_bounds"] = face_title_clearance(b, name == "Panel")
        if name != "Panel":
            # KiCad can reassign loose vias on refill. Check the saved ECO too.
            plan = json.loads((HERE / (name + ".json")).read_text())
            actual = {
                (
                    t.GetNetname(),
                    tuple(
                        round(v, 5)
                        for v in (t.GetPosition().x / 1e6 - 100, t.GetPosition().y / 1e6 - 40)
                    ),
                )
                for t in b.GetTracks()
                if isinstance(t, p.PCB_VIA)
            }
            assert all((ALIAS.get(n, n), tuple(q)) in actual for n, q, *_ in plan["vias"]["add"])
        print(name, stats["track_mm"], stats["vias"], stats["ground_vias"], flush=True)
        if name == "Panel":
            continue
        assert {f.GetReference() for f in b.GetFootprints()} == {
            r for r, k in expected.items() if k == name
        }
        rows = list(entries(name, b))
        check_half(name, b, rows, stats)
        parts += rows
    stack = []
    for row, face, engine in [("A", "J709", "J711"), ("C", "J710", "J712")]:
        a = boards["Face"].FindFootprintByReference(face)
        b = boards["Engine"].FindFootprintByReference(engine)
        assert a.IsFlipped() and not b.IsFlipped()
        for i, n in enumerate(ROWS[row], 1):
            u, v = [f.FindPadByNumber(str(i)) for f in (a, b)]
            assert (
                xy(u.GetPosition()) == xy(v.GetPosition()) and u.GetNetname() == v.GetNetname() == n
            )
            stack.append([face, engine, i, n, *xy(u.GetPosition())])
    write(
        CORE / "Stack.csv",
        ["Face", "Engine", "Pin", "Net", "X from left mm", "Y from top mm"],
        stack,
    )
    write(
        CORE / "Assembly.csv",
        [
            "Board",
            "Reference",
            "Value",
            "Side",
            "X from left mm",
            "Y from top mm",
            "KiCad rotation deg",
            "Footprint",
        ],
        [[r[k] for k in ("board", "ref", "value", "side", "x", "y", "rot", "foot")] for r in parts],
    )
    core["Engine"]["access"] = probes(boards)
    return core, parts


def panel_xy(pos):
    return round(pos.x / 1e6 - SHEET[0], 6), round(pos.y / 1e6 - SHEET[1], 6)


def geometry(b, name):
    """Multiset comparison through the actual two-sided transform, down to 1 nm."""
    mirror = name == "Face"

    def point(q):
        if name == "Panel":
            return panel_xy(q)
        x, y = q.x / 1e6 - X, q.y / 1e6 - Y
        return round(LEFT[name] + (W - x if mirror else x), 6), round(y, 6)

    def layer(t):
        k = t.GetLayer()
        return (
            {p.F_Cu: p.B_Cu, p.B_Cu: p.F_Cu, p.In1_Cu: p.In2_Cu, p.In2_Cu: p.In1_Cu}[k]
            if mirror
            else k
        )

    def net(t):
        n = t.GetNetname()
        return n if not n or name == "Panel" else name[0] + "_" + n.replace("/", "__")

    for f in b.GetFootprints():
        if f.GetReference() == "MH1":
            continue
        yield "part", f.GetReference(), layer(f), point(f.GetPosition()), f.GetValue()
        for a in f.Pads():
            yield "pad", f.GetReference(), a.GetNumber(), net(a), point(a.GetPosition()), tuple(
                a.GetSize()
            ), tuple(a.GetDrillSize())
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            yield "via", net(t), point(t.GetPosition()), t.GetWidth(0), t.GetDrillValue()
        else:
            yield "trace", net(t), layer(t), point(t.GetStart()), point(t.GetEnd()), t.GetWidth()
    for z in b.Zones():
        assert z.GetFilledPolysList(z.GetLayer()).OutlineCount() > 0
        line = z.Outline().Outline(0)
        yield "zone", net(z), layer(z), tuple(
            sorted(point(line.CPoint(i)) for i in range(line.PointCount()))
        )


def top(w, boards, parts):
    expected = Counter(e for n in NAMES for e in geometry(boards[n], n))
    panel = boards["Panel"]
    actual = Counter(geometry(panel, "Panel"))
    assert actual == expected, (
        list((expected - actual).items())[:3],
        list((actual - expected).items())[:3],
    )
    pos = w / "native.csv"
    run(
        "export",
        "pos",
        "--format",
        "csv",
        "--units",
        "mm",
        "--smd-only",
        "--use-drill-file-origin",
        "-o",
        pos,
        PANEL,
    )
    native = {r["Ref"]: r for r in read(pos)}
    assert len(native) == 520 and native.keys() == {r["ref"] for r in parts if r["auto"]}
    lookup = {f.GetReference(): f for f in panel.GetFootprints()}

    # In the shared supplier fitter local x=0 is 7 mm from the drill origin.
    def local(q):
        x, y = panel_xy(q)
        return x - M, y

    auto = []
    for r in parts:
        if not r["auto"]:
            continue
        ref = r["ref"]
        f = lookup[ref]
        assert not f.IsFlipped() and native[ref]["Side"] == "top"
        assert PARTS[r["value"]]["Footprint"] == r["foot"] == native[ref]["Package"]
        pins = [(a.GetNumber(), *local(a.GetPosition())) for a in f.Pads() if a.GetNumber()]
        paste = [local(a.GetPosition()) for a in f.Pads() if a.IsOnLayer(p.F_Paste)]
        auto.append(
            dict(
                r,
                side="Top",
                pads=pins,
                paste=paste,
                rot=f.GetOrientationDegrees() % 360,
                joints=len(pins),
            )
        )
    selected, catalog = order_parts(auto)
    stats = placement(ORDER, selected, catalog)
    cost(stats, auto, selected, catalog)
    original = {}
    for name in NAMES:
        for site in read(historical_job("P4", name) / "Economic/CPL.csv"):
            x = float(site["Mid X"]) - M
            original[site["Designator"]] = (
                round(LEFT[name] + (W - x if name == "Face" else x), 5),
                float(site["Mid Y"]),
                int(site["Rotation"]),
            )
    changed = []
    for row in read(ORDER / "CPL.csv"):
        key = row["Designator"]
        assert row["Layer"] == "Top"
        loc = (float(row["Mid X"]), float(row["Mid Y"]), int(row["Rotation"]))
        if loc != original[key]:
            changed.append(key)
            assert loc[-1] == original[key][-1], (key, loc, original[key])
    assert sorted(changed) == [
        "C708", "C734", "C735", "R110", "R310", "R510",
        "R745", "R746", "R747", "R748", "R749", "R750", "U709",
    ], changed
    stats["moved_vs_transformed_P4"] = sorted(changed)
    return auto, stats


def hands(parts):
    manual = []
    for r in parts:
        if r["auto"]:
            continue
        ref = r["ref"]
        notes = ""
        if ref in ("J709", "J710"):
            notes = "Straight 1x36 female socket 2.54 mm, 8.5 mm body"
        if ref in ("J711", "J712"):
            notes = "Straight 1x36 male header 2.54 mm, 2.5 mm body"
        if r["value"] == "SSI2164":
            notes = "Fit first, before headers"
        if r["value"] in ("RED", "GREEN"):
            notes = "Cathode up" if ref in ("D702", "D704", "D705", "D706") else "Cathode left"
        manual.append(
            [
                r["board"],
                ref,
                r["value"],
                r["foot"],
                r["side"],
                r["x"],
                r["y"],
                r["rot"],
                PARTS.get(r["value"], {}).get("JLCPCB Part #", ""),
                notes,
            ]
        )
    dest = OUT / "Hand-fit.csv"
    write(
        dest,
        [
            "Board",
            "Reference",
            "Value",
            "Footprint",
            "Side",
            "X from left mm",
            "Y from top mm",
            "Rotation",
            "JLCPCB Part #",
            "Assembly note",
        ],
        manual,
    )
    return read(dest)


def cost(stats, auto, selected, catalog):
    result = []
    assert stats["joints"] == 1293 and stats["unique_parts"] == 43
    for name, count, low, high, parts, source in [
        ("P4 R3", 2, 25, 40, auto, P4_PARTS),
        ("P5", 1, 35, 60, selected, catalog),
    ]:
        loads = {(r["board"] if count == 2 else "", r["value"]) for r in parts}
        charged = sum(has_economic_loading_fee(source[value]["Tier"]) for _, value in loads)
        fees = round(8.18 * 2 + 1.53 * count + charged * 3.07 + stats["joints"] * 5 * 0.0016, 2)
        result.append(
            [name, 5, count, charged, fees, low, high, round(fees + low, 2), round(fees + high, 2)]
        )
    write(
        OUT / "Cost.csv",
        [
            "Build",
            "Sets",
            "Orders",
            "Extended loads",
            "Economic fees USD",
            "Bare low USD",
            "Bare high USD",
            "Fees + boards low USD",
            "Fees + boards high USD",
        ],
        result,
    )
    values = sorted({r["value"] for r in selected})
    write(OUT / "Catalog.csv", list(catalog[values[0]]), [list(catalog[v].values()) for v in values])


def check_order(auto):
    bom = read(ORDER / "BOM.csv")
    old = {
        ref: row["JLCPCB Part #"]
        for name in NAMES
        for row in read(historical_job("P4", name) / "Economic/BOM.csv")
        for ref in row["Designator"].split(",")
    }
    actual = {ref: row["JLCPCB Part #"] for row in bom for ref in row["Designator"].split(",")}
    assert old.keys() == actual.keys() == {r["ref"] for r in auto}
    changes = {ref: (old[ref], code) for ref, code in actual.items() if old[ref] != code}
    allowed = {
        "10k": ("C190095", "C25744"),
        "20k": ("C705630", "C25765"),
        "100k": ("C852472", "C25741"),
    }
    expected = {ref: allowed[v] for v, refs in BASIC_REFS.items() for ref in refs}
    assert len(expected) == 34
    expected.update(dict.fromkeys(("C713", "C716"), ("C700527", "C39232")))
    for channel in range(1, 7):
        for n in ("01", "06"):
            expected[f"C{channel}{n}"] = ("C106998", "C301964")
        for n in ("02", "03", "08", "09"):
            expected[f"R{channel}{n}"] = ("C852889", "C5266108")
    assert len(changes) == 72 and changes == expected


def main():
    CORE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        original = verify(w)
        checks = {n: check(n, w, *original) for n in (*NAMES, "Panel")}
        boards = {}
        core, parts = inspect(w, boards)
        for n in checks:
            core[n].update(checks[n])
        manual = hands(parts)
        auto, stats = top(w, boards, parts)
        check_order(auto)
        from plots import plot

        plot(w, auto, manual, stats)
        for n in checks:
            assert sha(OUT / n / (n + ".kicad_pcb")) == core[n]["sha256"]
        stats["files"] = {f.name: sha(f) for f in ORDER.iterdir() if f.is_file() and f.suffix in (".csv", ".zip")}
        (OUT / "Validation.json").write_text(
            json.dumps(dict(boards=core, order=stats, ERC=0), indent=2, sort_keys=True) + "\n"
        )
        print("PASS", stats["files"], flush=True)


if __name__ == "__main__":
    main()
