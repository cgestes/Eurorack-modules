"""Check published KiCad sources and export the Economic panel. Use KiCad Python."""

import json, tempfile, math
from pathlib import Path
from collections import Counter
from project import MODULE, REV, NAMES, HERE, OUT, W, CV, PROBES, ROWS, BYPASS
from projects import CIRCUITS, set_job
from panelize import configure, parity, panel
from boards5 import p
from layout_checks import check_send_tabs

configure()
import factory

factory.W = W
import plots
from inspect_board import details, routed
from factory import (
    geometry,
    panel_xy,
    M,
    read,
    write,
    placement,
    run,
    sha,
    entries,
    xy,
    via_rules,
)

PARTS = factory.PARTS.copy()
PARTS.update({r["Value"]: r for r in read(HERE / "parts.csv")})
if CV:
    # Only the six external CV clamps need the high-power 2k2.
    PARTS.update({r["Value"]: r for r in read(HERE / "B-CV-parts.csv")})
ORDER = set_job(OUT)
CORE = OUT / "Core"
SOURCES = {k: OUT / k / (k + ".kicad_pcb") for k in (*NAMES, "Panel")}


def panel_parts(w, boards, parts):
    expected = Counter(r for n in NAMES for r in geometry(boards[n], n))
    actual = Counter(geometry(boards["Panel"], "Panel"))
    assert expected == actual, (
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
        SOURCES["Panel"],
    )
    native = {r["Ref"]: r for r in read(pos) if r["Side"] == "top"}
    expected = {r["ref"] for r in parts if r["auto"]}
    assert native.keys() == expected, native.keys() ^ expected
    lookup = {f.GetReference(): f for f in boards["Panel"].GetFootprints()}

    def local(q):
        x, y = panel_xy(q)
        return x - M, y

    auto = []
    for r in parts:
        if not r["auto"]:
            continue
        ref = r["ref"]
        f = lookup[ref]
        assert not f.IsFlipped()
        assert PARTS[r["value"]]["Footprint"] == r["foot"] == native[ref]["Package"], r
        pins = [(a.GetNumber(), *local(a.GetPosition())) for a in f.Pads() if a.GetNumber()]
        paste = [local(a.GetPosition()) for a in f.Pads() if a.IsOnLayer(p.F_Paste)]
        assert len(paste) == (6 if ref == ("U701" if CV else "U705") else len(pins))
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
    return auto


def audit(name, b, stats):
    file = SOURCES[name]
    assert b.GetCopperLayerCount() == 4
    ds = json.loads(file.with_suffix(".kicad_pro").read_text())["board"]["design_settings"]
    assert not ds["drc_exclusions"] and "warning" not in ds["rule_severities"].values()
    assert (
        ds["rules"]["min_hole_clearance"] == 0.2
        and "0.28mm" in file.with_suffix(".kicad_dru").read_text()
    )
    holes = via_rules.measure(b)
    assert not holes["offenders"], holes
    vias = [t for t in b.GetTracks() if isinstance(t, p.PCB_VIA)]
    g = [xy(t.GetPosition()) for t in vias if t.GetNetname().endswith("GND")]
    lengths = Counter()
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            continue
        lengths[t.GetNetname()] += t.GetLength() / 1e6
    stats.update(
        sha256=sha(file),
        layers=4,
        track_mm=round(sum(lengths.values()), 3),
        vias=len(vias),
        ground_vias=len(g),
        hole_to_smd_mm=holes["tightest_hole_to_smd_pad_mm"],
    )
    if not CV and name in ("Face", "Panel"):
        check_send_tabs(b, panel=name == "Panel")
    if name == "Panel":
        return
    plane = p.In1_Cu if name == "Engine" else p.In2_Cu
    assert not any(t.GetLayer() == plane for t in b.GetTracks() if not isinstance(t, p.PCB_VIA))
    assert {t.GetNetname() for t in b.Zones() if t.GetLayer() == plane} == {"GND"}
    g.extend(
        xy(a.GetPosition())
        for a in b.GetPads()
        if a.GetAttribute() == p.PAD_ATTRIB_PTH and a.GetNetname() == "GND"
    )
    near = lambda a: min(math.dist(xy(a.GetPosition()), v) for v in g)
    distance = max((near(t) for t in vias if t.GetNetname() != "GND"), default=0)
    assert distance <= 3, distance
    stats["max_return_mm"] = round(distance, 3)
    refs = {f.GetReference(): f for f in b.GetFootprints()}
    pairs = []
    for (r, k), cap in BYPASS.items():
        if r not in refs:
            continue
        pin = refs[r].FindPadByNumber(k)
        (plus,) = [a for a in refs[cap].Pads() if a.GetNetname() == pin.GetNetname()]
        (minus,) = [a for a in refs[cap].Pads() if a.GetNetname() == "GND"]
        pairs.append(
            [
                r,
                k,
                cap,
                round(math.dist(xy(pin.GetPosition()), xy(plus.GetPosition())), 3),
                round(near(minus), 3),
                pin.GetNetname(),
                routed(b, pin, plus),
            ]
        )
    if pairs:
        assert max(row[-1] for row in pairs) < 2.5, pairs
        assert max(row[4] for row in pairs) <= 1.5, pairs
        write(
            CORE / (name + "-Bypass.csv"),
            [
                "IC",
                "Pin",
                "Capacitor",
                "Power pad centres mm",
                "Ground pin or via mm",
                "Rail",
                "Same layer path mm",
            ],
            pairs,
        )
        stats["bypass_pairs"] = len(pairs)
        stats["max_bypass_return_mm"] = max(row[4] for row in pairs)
    write(
        CORE / (name + "-Tracks.csv"),
        ["Net", "Total routed mm", "Vias"],
        [
            [k, round(v, 3), sum(t.GetNetname() == k for t in vias)]
            for k, v in sorted(lengths.items())
        ],
    )


def mechanical(boards, stats):
    fp = {f.GetReference(): f for n in NAMES for f in boards[n].GetFootprints()}
    sites = [r for r in read(CIRCUITS / "Panel-map.csv") if r["module"] == MODULE]
    assert len(sites) == (18 if CV else 27)
    for site in sites:
        refs = site["symbol_refs"].split()
        pts = [xy(fp[r].GetPosition()) for r in refs]
        avg = [sum(k) / len(refs) for k in zip(*pts)]
        assert math.dist(avg, [float(site["x_mm"]) - 0.2, float(site["y_mm"]) - 9.25]) <= 0.005, (
            site,
            avg,
        )
    stats["panel_sites"] = len(sites)
    stack = []
    for j, row in enumerate(ROWS):
        a, b = f"J{709+j}", f"J{711+j}"
        assert fp[a].IsFlipped() and not fp[b].IsFlipped()
        for k, net in enumerate(row, 1):
            u, v = [fp[r].FindPadByNumber(str(k)) for r in (a, b)]
            assert u.GetNetname() == v.GetNetname() == net and xy(u.GetPosition()) == xy(
                v.GetPosition()
            ), (a, b, k)
            stack.append([a, b, k, net, *xy(u.GetPosition())])
    write(
        CORE / "Stack.csv",
        ["Face", "Engine", "Pin", "Net", "X from left mm", "Y from top mm"],
        stack,
    )
    exposed = [a for a in boards["Engine"].GetPads() if a.IsOnLayer(p.B_Mask)]
    rows = []
    for k, n in enumerate(PROBES, 1):
        ref = f"TP{k}"
        a = fp[ref].FindPadByNumber("1")
        assert a.GetNetname() == n and a.IsOnLayer(p.B_Mask) and a.IsOnLayer(p.B_Cu)
        assert not any(a.IsOnLayer(l) for l in (p.F_Cu, p.F_Paste, p.B_Paste))
        assert a.GetSize().x == a.GetSize().y == 1500000 and a.GetShape() == p.PAD_SHAPE_CIRCLE
        x, y = xy(a.GetPosition())

        def gap(other):
            u, v = xy(other.GetPosition())
            if other.GetShape() == p.PAD_SHAPE_CIRCLE:
                d = math.hypot(x - u, y - v) - other.GetSize().x / 2e6
            else:
                r = other.GetBoundingBox()
                l, t = xy(r.GetOrigin())
                h, b = xy(r.GetEnd())
                d = math.hypot(max(l - x, x - h, 0), max(t - y, y - b, 0))
            return d - 0.75

        dist, other = min(
            (gap(o), o.GetParentFootprint().GetReference())
            for o in exposed
            if o.GetParentFootprint().GetReference() != ref
        )
        assert dist >= 1.5, (ref, other, dist)
        rows.append(["Engine", "Bottom", ref, n, x, y, 1.5, round(dist, 3), other])
    stats["min_probe_gap_mm"] = min(r[-2] for r in rows)
    write(
        CORE / "Test-points.csv",
        [
            "Board",
            "Side",
            "Reference",
            "Net",
            "X from left mm",
            "Y from top mm",
            "Diameter mm",
            "Gap mm",
            "Nearest",
        ],
        rows,
    )


def export(w):
    CORE.mkdir(exist_ok=True)
    stats = {"module": MODULE, "revision": REV, "panel_mm": panel.SIZE, "checks": parity(w)}
    boards = {n: p.LoadBoard(str(f)) for n, f in SOURCES.items()}
    for n, b in boards.items():
        audit(n, b, stats["checks"][n])
    mechanical(boards, stats)
    parts = [r for n in NAMES for r in entries(n, boards[n])]
    for n in NAMES:
        factory.check_bridges(n, parts, stats["checks"][n])
        details(boards[n], n, parts, write)
    auto = panel_parts(w, boards, parts)
    fields = [
        "Board",
        "Reference",
        "Value",
        "Footprint",
        "Side",
        "Rotation",
        "X from left mm",
        "Y from top mm",
        "Part",
    ]
    manual = []
    for r in parts:
        if r["auto"]:
            continue
        sku = PARTS[r["value"]]["MPN"] if r["smd"] else ""
        manual.append(
            dict(
                zip(
                    fields,
                    [r[k] for k in ("board", "ref", "value", "foot", "side", "rot", "x", "y")]
                    + [sku],
                )
            )
        )
    write(OUT / "Hand-fit.csv", fields, [list(r.values()) for r in manual])
    for n in NAMES:
        stats["checks"][n].update(
            placed=sum(r["board"] == n for r in auto), manual=sum(r["Board"] == n for r in manual)
        )
    assert (len(auto), len(manual)) == ((211, 24) if CV else (238, 39)), (len(auto), len(manual))
    if CV:
        # The default 0402 at this value has only half the power rating.
        clamps = {r["ref"] for r in auto if r["value"] == "2k2"}
        assert clamps == {f"R{i}02" for i in range(1, 7)}, clamps
        part = PARTS["2k2"]
        if (part["JLCPCB Part #"], part["MPN"]) != ("C7209894", "AC0402FR-7W2K2L"):
            raise ValueError("Doseur CV P2 requires the qualified 125 mW 2k2 at all six VCA jacks")
    rail_caps = {r["ref"] for r in auto if r["value"] == "10u/25V"}
    assert rail_caps == ({"C704"} if CV else {"C706", "C709"})
    assert PARTS["10u/25V"]["JLCPCB Part #"] == "C39232"
    stats["assembly"] = placement(ORDER, auto, PARTS)
    cat = [PARTS[k] for k in sorted({r["value"] for r in parts if r["smd"]})]
    write(OUT / "Catalog.csv", cat[0].keys(), [r.values() for r in cat])
    flashes = sum(r["joints"] for r in auto) + 3  # Four apertures share the DPAK tab.
    plots.plot(w, auto, manual, stats, MODULE + "-" + REV + "-Tabs5mm", len(PROBES), 48 if CV else 54, flashes)
    import sys

    if len(sys.argv) > 2:
        (Path(sys.argv[2]) / (MODULE + "-placement.json")).write_text(json.dumps(parts))
    stats["orders"] = {
        f.name: sha(f) for f in ORDER.iterdir() if f.is_file() and f.suffix in (".csv", ".zip")
    }
    (OUT / "Validation.json").write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n")
    print(
        MODULE,
        stats["assembly"]["placements"],
        "placements,",
        len(manual),
        "by hand,",
        flashes,
        "paste apertures",
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        export(Path(d))
