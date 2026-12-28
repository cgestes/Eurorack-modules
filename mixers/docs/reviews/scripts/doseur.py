"""Read-only checks on the routed Doseur set. Run with KiCad Python.

Optional argument is the mixers directory of a fresh factory export.
"""

import csv
import hashlib
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import pcbnew as p

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT.parent / "tools"), str(ROOT / "shared/tools")]
import values as v
from projects import set_job, uploads
from boardkit import via_rules
from stress_check import phone_load

assert __debug__
PINS = {
    "OPA1679": (4, 11),
    "TLV9064": (4,),
    "74HC14": (14,),
    "LM2903B": (8,),
    "L78M05CDT": (1, 3),
    "SSI2164": (16, 9),
    "OPA1688": (8, 4),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def normalized(data):
    # KiCad repeats the time in the file attribute and the generator comment.
    return re.sub(rb"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d", b"DATE", data)


def order(folder, hashes):
    uploads.build(set_job(folder))
    for name, sha in hashes.items():
        path = set_job(folder) / name
        assert digest(path) == sha, path
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as a:
                assert a.testzip() is None
                if len(sys.argv) > 1:
                    with zipfile.ZipFile(
                        Path(sys.argv[1]) / path.relative_to(ROOT)
                    ) as b:
                        assert sorted(a.namelist()) == sorted(b.namelist())
                        for layer in a.namelist():
                            assert normalized(a.read(layer)) == normalized(
                                b.read(layer)
                            ), layer
        elif len(sys.argv) > 1:
            assert digest(Path(sys.argv[1]) / path.relative_to(ROOT)) == sha, path
    bom = {}
    for row in table(set_job(folder) / "BOM.csv"):
        for ref in row["Designator"].split(","):
            assert ref not in bom
            bom[ref] = row["JLCPCB Part #"]
    cpl = table(set_job(folder) / "CPL.csv")
    assert all(r["Layer"] == "Top" for r in cpl)
    assert sorted(bom) == sorted(r["Designator"] for r in cpl)
    return bom


def xy(item):
    return p.ToMM(item.GetPosition())


def nets(fp):
    return {
        int(a.GetNumber()): a.GetNetname() for a in fp.Pads() if a.GetNumber().isdigit()
    }


def connectors(face, engine, bom, module):
    cv = module == "doseur-cv"
    count = 0
    for i in (0, 1):
        a, b = face[f"J{709 + i}"], engine[f"J{711 + i}"]
        assert a.IsFlipped() and not b.IsFlipped() and nets(a) == nets(b)
        for k in nets(a):
            assert xy(a.FindPadByNumber(str(k))) == xy(b.FindPadByNumber(str(k)))
            count += 1
    assert count == (48 if cv else 72)
    pairs = [str(i) + s for i in range(1, 7) for s in "LR"]
    idcs = {}
    for f in engine.values():
        if "IDC-Header" in f.GetFPIDAsString():
            assert f.IsFlipped() and f.GetOrientationDegrees() == 180
            net = nets(f)
            idcs[f.GetValue()] = [net[i] for i in range(1, len(net) + 1)]
    expected = {
        "doseur-cv": {"CV OUT", "POWER"},
        "doseur": {"CV IN", "ROW OUT", "MAIN UP", "MAIN DOWN", "POWER"},
        "doseur-send": {"ROW IN", "ROW OUT", "SUM UP", "SUM DOWN", "POWER"},
    }
    assert set(idcs) == expected[module]
    power = idcs.pop("POWER")
    assert power[2:] == ["GND"] * 6 + ["/Supply/RAW_P"] * 2
    if cv:
        assert all(n.startswith("unconnected-") for n in power[:2])
    else:
        assert power[:2] == ["/Supply/RAW_N"] * 2
    for sign, raw, code, fb in [
        ("+", "P", "C141561", "FB701"),
        ("-", "N", "C727384", "FB702"),
    ]:
        if cv and sign == "-":
            continue
        (q,) = [ref for ref in engine if bom.get(ref) == code]
        source, rail = f"Net-({q}-S)", sign + "12A"
        assert nets(engine[q]) == {1: "GND", 2: source, 3: "/Supply/RAW_" + raw}
        assert nets(engine[fb]) == {1: source, 2: rail}
        assert any(
            f.GetValue().startswith("47u")
            and nets(f)[1 if sign == "+" else 2] == rail
            and nets(f)[2 if sign == "+" else 1] == "GND"
            for f in engine.values()
        )
    for name, pins in sorted(idcs.items()):
        role, direction = name.split()
        incoming = direction in ("UP", "IN")
        if role in ("CV", "ROW"):
            prefix = "CV" if role == "CV" else ("IN" if incoming else "THRU")
            signals = [prefix + s for s in pairs] + (["GND"] if role == "CV" else [])
        else:
            assert role in ("MAIN", "SUM")
            signals = [
                ("UP" if incoming else "DN") + c + s
                for c in ("M" if role == "MAIN" else "ABC")
                for s in "LR"
            ]
            signals.append("UP_REF" if incoming else "GND")
        assert pins == [pin for signal in signals for pin in (signal, "GND")], name
    print("Stack contacts", count, "  Keyed signal headers", sorted(idcs), "  Power OK")


def polygon(a):
    s = p.SHAPE_POLY_SET()
    layer = p.B_Cu if a.IsOnLayer(p.B_Cu) else p.F_Cu
    a.TransformShapeToPolygon(s, layer, 0, p.FromMM(0.001), p.ERROR_OUTSIDE)
    assert s.OutlineCount() == 1
    return s


def gap(a, b):
    # Disjoint convex lands. The nearest point of at least one is a vertex.
    x, y = polygon(a), polygon(b)
    if x.Collide(y, 0):
        return 0
    return (
        math.sqrt(
            min(
                t.SquaredDistance(s.Outline(0).CPoint(i))
                for t, s in [(x, y), (y, x)]
                for i in range(s.Outline(0).PointCount())
            )
        )
        / 1e6
    )


def geometry(board, fps):
    edges = [g for g in board.GetDrawings() if g.GetLayer() == p.Edge_Cuts]
    assert len(edges) == 4
    xs, ys = zip(
        *(p.ToMM(point) for g in edges for point in (g.GetStart(), g.GetEnd()))
    )
    width, height = max(xs) - min(xs), max(ys) - min(ys)
    assert math.isclose(height, 110)
    bodies, hand, small, probes = [], [], [], []
    for ref, f in fps.items():
        if ref.startswith("TP"):
            (a,) = f.Pads()
            assert set(a.GetLayerSet().Seq()) == {p.B_Cu, p.B_Mask}
            probes.append(a)
            continue
        fab = [
            g
            for g in f.GraphicalItems()
            if g.GetLayer() in (p.F_Fab, p.B_Fab) and g.GetClass() == "PCB_SHAPE"
        ]
        assert fab, ref
        for g in fab + list(f.Pads()):
            r = g.GetBoundingBox()
            bodies.append(
                min(
                    p.ToMM(r.GetX()) - min(xs),
                    p.ToMM(r.GetY()) - min(ys),
                    max(xs) - p.ToMM(r.GetRight()),
                    max(ys) - p.ToMM(r.GetBottom()),
                )
            )
        for a in f.Pads():
            if a.GetAttribute() == p.PAD_ATTRIB_PTH:
                hand.append((ref, a))
            elif "0402" in f.GetFPIDAsString():
                small.append((ref, a))
    assert min(bodies) >= 0
    visible = [f.Reference() for f in fps.values() if f.Reference().IsVisible()]
    gnd = sum(
        isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND" for t in board.GetTracks()
    )
    print(
        f"  {width:.2f} x {height:g} mm, Fab/pad edge {min(bodies):.3f} mm, "
        f"{100 * gnd / (width * height):.2f} GND vias/cm2, {len(visible)}/{len(fps)} references incl. TP"
    )
    near = sorted(
        (round(gap(a, b), 5), ref, dest, b.GetNumber())
        for ref, a in hand
        for dest, b in small
        if math.dist(xy(a), xy(b)) < 4
    )
    print(
        "  PTH to 0402 (mm, ref, ref, pad)",
        near[:1] if near[0][0] >= 0.5 else [x for x in near if x[0] < 0.5],
    )
    if probes:
        exposed = [a for a in board.GetPads() if a.IsOnLayer(p.B_Mask)]
        closest = min(
            gap(a, b)
            for a in probes
            for b in exposed
            if a != b and math.dist(xy(a), xy(b)) < 5
        )
        assert closest >= 1.5
        print(
            f"  {len(probes)} rear probes, exposed pad gap >= {math.floor(closest * 1000) / 1000:.3f} mm"
        )


def bypass(board, fps):
    grounds = [
        xy(t)
        for t in board.GetTracks()
        if isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND"
    ]
    caps = [
        c for c in fps.values() if c.GetValue() == "100n" and "GND" in nets(c).values()
    ]
    used = set()
    for ref, u in sorted(fps.items()):
        if not ref.startswith("U"):
            continue
        for pin in PINS[u.GetValue()]:
            a = u.FindPadByNumber(str(pin))
            d, cap = min(
                (math.dist(xy(a), xy(k)), c.GetReference())
                for c in caps
                for k in c.Pads()
                if k.GetNetname() == a.GetNetname() and u.GetLayer() == c.GetLayer()
            )
            (g,) = [k for k in fps[cap].Pads() if k.GetNetname() == "GND"]
            via = min(math.dist(xy(g), pt) for pt in grounds)
            assert cap not in used and via <= 1.5
            used.add(cap)
            print(
                f"    {ref}.{pin} {a.GetNetname()} {cap} {d:.3f} mm to pin, {via:.3f} mm to ground via"
            )


def planes(board):
    copper = {
        z.GetNetname(): z.GetFilledPolysList(
            p.In1_Cu if z.GetNetname() == "GND" else p.In2_Cu
        )
        for z in board.Zones()
        if z.GetNetname() in ("+12A", "-12A")
        or z.GetNetname() == "GND"
        and z.IsOnLayer(p.In1_Cu)
    }
    hits = {}
    for track in board.GetTracks():
        net = track.GetNetname()
        if not net.endswith("-IN)"):
            continue
        assert track.GetLayer() == p.F_Cu
        a, b = track.GetStart(), track.GetEnd()
        steps = math.ceil(track.GetLength() / 20000)
        for i in range(steps):
            t = (i + 0.5) / steps
            q = p.VECTOR2I(round(a.x + (b.x - a.x) * t), round(a.y + (b.y - a.y) * t))
            assert copper["GND"].Contains(q), (net, q)
            hits.setdefault(net, set()).update(
                n for n in ("+12A", "-12A") if copper[n].Contains(q)
            )
    assert len(hits) == 12
    assert not any(hits.values()), hits
    print("  All 12 F.Cu VCA inputs over In1 GND. No In2 rail overlap at 20 um sampling.")


def audit(folder):
    report = json.loads((folder / "Validation.json").read_text())
    bom = order(folder, report.get("orders") or report["order"]["files"])
    print(folder.name, len(bom), "top placements")
    boards = {}
    for name in ("Face", "Engine", "Panel"):
        path = folder / name / (name + ".kicad_pcb")
        record = (report.get("boards") or report["checks"])[name]
        sha = digest(path)
        assert sha == record["sha256"]
        assert (
            record["violations"]
            == record["schematic_parity"]
            == record["unconnected_items"]
            == 0
        )
        assert via_rules.BODY in path.with_suffix(".kicad_dru").read_text()
        board = p.LoadBoard(str(path))
        holes = via_rules.measure(board)
        assert holes["offenders"] == [] and holes["vias_in_smd_pads"] == 0
        gap_mm = holes["tightest_hole_to_smd_pad_mm"]
        assert gap_mm == record["hole_to_smd_mm"] and gap_mm >= 0.15
        print(name, sha, f"via hole to SMD >= {gap_mm:.4f} mm")
        if name != "Panel":
            boards[name] = board
            fps = {f.GetReference(): f for f in board.GetFootprints()}
            geometry(board, fps)
            bypass(board, fps)
            if name == "Engine" and folder.name == "doseur":
                planes(board)
    face, engine = [
        {f.GetReference(): f for f in b.GetFootprints()} for b in boards.values()
    ]
    connectors(face, engine, bom, folder.name)
    if folder.name == "doseur-send":
        for i in (4, 5, 6):
            pot, resistor = f"RV20{i}", f"R{i}01"
            tabs = [a for a in face[pot].Pads() if not a.GetNumber()]
            assert len(tabs) == 2
            clearance = min(gap(a, b) for a in tabs for b in face[resistor].Pads())
            assert clearance >= 0.50, (pot, resistor, clearance)
            print(f"  {pot} to {resistor} pad gap >= {math.floor(clearance * 1e4) / 1e4:.4f} mm")
    if folder.name == "doseur-cv":
        for ref in ("R706", "R707"):
            assert bom[ref] == "C23179" and nets(engine[ref]) == {1: "+5C", 2: "GND"}
        for i in range(1, 7):
            for part, pin in [(22, 6), (23, 5)]:
                ref = f"R{i}{part}"
                assert bom[ref] == "C7431048"
                assert nets(engine[ref]) == {1: "+5C", 2: nets(engine[f"U{i}01"])[pin]}
            r, d = f"R{i}02", f"D{i}01"
            assert bom[r] == "C7209894" and bom[d] == "C389351"
            assert nets(face[r]) == {1: f"/Control_{i}/VCA", 2: f"VC{i}"}
            assert nets(face[d]) == {1: "GND", 2: "+5C", 3: f"VC{i}"}


if __name__ == "__main__":
    for module in ("doseur", "doseur-send", "doseur-cv"):
        audit(ROOT / "modules" / module)
    for drop in [0.35, 0.30, 0]:
        power = 1000 * (12 - drop) ** 2 / (0.99 * v.num(v.R_CLAMP))
        print(f"CV -12 V, -1% R, {drop:g} V diode drop, {power:.3f} mW")
    for load in [32, 16]:
        for scale in [1, 1.2]:
            amps, watts, tj = phone_load(v.BUS_CLIP, "square", load, scale)
            print(
                f"Phones {load} ohm stereo, {scale:g}x pot, {amps * 1e3:.1f} mA/ch, {watts:.3f} W, estimated {tj:.1f} C"
            )
    print(
        "ROW IN positive peak at estimated clip (V)",
        round(
            v.BUS_CLIP
            * v.num(v.R_ROWPD)
            / (v.num(v.R_ROWPD) + v.num(v.R_ROW_IN) + v.num(v.R_LINK)),
            3,
        ),
    )
