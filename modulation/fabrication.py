"""Generate or check the individual bare PCB uploads. See JLCPCB.md."""

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import warnings
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "tools"))
import gerbers

BARE = {
    "Mini-Rastouille-X-D9X.1-Face-FIT": "production/faceplates/mini-rastouille-x",
    "Mini-Rastouille-D9X.1-Face-FIT": "production/faceplates/mini-rastouille",
    "Rastouille-J1-Face": "production/faceplates/rastouille-j",
    "Rastouille-J1-PCB": "production/boards/rastouille-j/bare",
    "Rastouille-X-S7.5-Face-FIT": "production/faceplates/rastouille-x",
    "Rastouille-X-S7.5-PCB": "production/boards/rastouille-x/bare",
    "Rastouille-S7.5-Core": "production/boards/rastouille-core/bare",
    "Rastouille-S7.5.1-Controls": "production/boards/rastouille-controls/bare",
    "Rastouille-S7.5.1-Face-FIT": "production/faceplates/rastouille"
}


def bare_upload(stem):
    folder = ROOT / BARE[stem]
    return folder / ("UPLOAD-" + stem + ".zip")


CLI = os.getenv("KICAD_CLI", "kicad-cli")
KP = os.getenv(
    "KP", "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
)
# Explicit allowlist. The D9X.1 electronics are routed prototypes awaiting fabrication review.
# Each job gives the source, upload stem, finished dimensions, layer count and faceplate HP.
JOBS = [
    ("modules/rastouille/hardware/Rastouille-Core", "Rastouille-S7.5-Core", 80.38, 110, 4, 0),
    ("modules/rastouille/hardware/Rastouille-Panel", "Rastouille-S7.5.1-Controls", 80.38, 110, 4, 0),
    ("modules/rastouille/hardware/Rastouille-Face", "Rastouille-S7.5.1-Face-FIT", 80.98, 128.5, 2, 16),
    ("modules/rastouille-x/hardware/Rastouille-X", "Rastouille-X-S7.5-PCB", 19.42, 110, 4, 0),
    ("modules/rastouille-x/hardware/Rastouille-X-Face", "Rastouille-X-S7.5-Face-FIT", 20.02, 128.5, 2, 4),
    ("modules/rastouille-j/hardware/Rastouille-J", "Rastouille-J1-PCB", 58, 32, 2, 0),
    ("modules/rastouille-j/hardware/Rastouille-J-Face", "Rastouille-J1-Face", 60.6, 128.5, 2, 12),
    ("modules/mini-duo/hardware/CAD/Mini-D9X-Face", "Mini-Rastouille-D9X.1-Face-FIT", 40.34, 128.5, 2, 8),
    ("modules/mini-x/hardware/Mini-D9X-XFace", "Mini-Rastouille-X-D9X.1-Face-FIT", 20.02, 128.5, 2, 4),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def board(folder):
    return folder / (folder.name + ".kicad_pcb")


def native(src, work, layers, hp):
    """KiCad Python reads drill locations directly from the saved designs."""
    import pcbnew as p

    sys.path.insert(0, str(ROOT / "modules/rastouille/hardware"))
    import via_rules

    b = p.LoadBoard(str(src))
    assert b.GetCopperLayerCount() == layers
    assert abs(p.ToMM(b.GetDesignSettings().GetBoardThickness()) - 1.6) < 0.001

    def xy(pt):
        return [round(p.ToMM(value), 6) for value in pt]

    holes = {"PTH": [], "NPTH": []}
    rectangles, circles = [], []
    stable_ids = {}
    for obj in list(b.GetDrawings()):
        if obj.GetLayer() != p.Edge_Cuts:
            continue
        if obj.GetShape() == p.SHAPE_T_RECT:
            rectangles.append(xy(obj.GetStart()) + xy(obj.GetEnd()))
        else:
            assert hp and obj.GetShape() == p.SHAPE_T_CIRCLE
            dia = 2 * obj.GetRadius()
            at = obj.GetCenter()
            if p.ToMM(dia) > 10:
                circles.append(xy(at) + [p.ToMM(dia)])
                continue
            # The three older mechanical studies draw round holes as routed circles.
            # Express these as explicit non-plated drills in the export copy only.
            fp = p.FOOTPRINT(b)
            fp.SetPosition(at)
            fp.SetReference("H" + str(len(holes["NPTH"]) + 1))
            fp.Reference().SetVisible(False)
            fp.Value().SetVisible(False)
            pad = p.PAD(fp)
            pad.SetAttribute(p.PAD_ATTRIB_NPTH)
            pad.SetShape(p.PAD_SHAPE_CIRCLE)
            pad.SetSize(p.VECTOR2I(dia, dia))
            pad.SetDrillSize(p.VECTOR2I(dia, dia))
            pad.SetPosition(at)
            pad.SetLayerSet(p.PAD.UnplatedHoleMask())
            # New native footprints otherwise receive random IDs, changing the
            # Gerber aperture numbering every time KiCad sorts them for plotting.
            for item, kind in [(fp, "fp"), (pad, "pad")]:
                key = f"{src.stem}/{kind}/{xy(at)}"
                stable_ids[item.m_Uuid.AsString()] = str(uuid.uuid5(uuid.NAMESPACE_URL, key))
            fp.Add(pad)
            b.Add(fp)
            b.Remove(obj)
            holes["NPTH"].append(xy(at) + [p.ToMM(dia), p.ToMM(dia), 0])
    if holes["NPTH"]:
        assert all(not fp.GetFPIDAsString() for fp in b.GetFootprints())
        copy = work / src.name
        p.SaveBoard(str(copy), b)
        data = copy.read_text()
        for old, new in stable_ids.items():
            assert old in data
            data = data.replace(old, new)
        copy.write_text(data)
        # Re-serialize after assigning the IDs so the order on disk is stable too.
        p.SaveBoard(str(copy), p.LoadBoard(str(copy)))
    else:
        for pad in b.GetPads():
            a, d = xy(pad.GetDrillSize())
            if not a:
                continue
            kind = "NPTH" if pad.GetAttribute() == p.PAD_ATTRIB_NPTH else "PTH"
            angle = ((90 if d > a else 0) - pad.GetOrientationDegrees()) % 180
            holes[kind].append(xy(pad.GetPosition()) + [max(a, d), min(a, d), angle])
    result = dict(holes=holes, rectangles=rectangles, circles=circles)
    if not hp:
        via_rules.require_rule(src.parent, src.stem)
        measure = via_rules.measure(b)
        assert not measure["offenders"] and measure["tightest_hole_to_smd_pad_mm"] >= 0.15
        result.update(vias=measure["vias"], min_gap=measure["tightest_hole_to_smd_pad_mm"])
        for tr in b.GetTracks():
            if isinstance(tr, p.PCB_VIA):
                d = p.ToMM(tr.GetDrillValue())
                holes["PTH"].append(xy(tr.GetPosition()) + [d, d, 0])
    (work / "native.json").write_text(json.dumps(result))


def run(*cmd):
    res = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError(f"{cmd}\n{res.stdout}\n{res.stderr}")


def check_drills(path, expected):
    from gerbonara import ExcellonFile, graphic_objects as go
    from gerbonara.utils import MM

    pending = expected.copy()
    actual = []
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=".*G90 header statement found after end of header.*", category=SyntaxWarning
        )
        data = ExcellonFile.open(path)
    for o in data.objects:
        assert o.unit == MM
        dia = o.aperture.diameter
        if isinstance(o, go.Flash):
            x, y, a, angle = o.x, -o.y, dia, 0
        else:
            assert isinstance(o, go.Line)
            x, y = (o.x1 + o.x2) / 2, -(o.y1 + o.y2) / 2
            a = dia + math.hypot(o.x1 - o.x2, o.y1 - o.y2)
            angle = math.degrees(math.atan2(o.y1 - o.y2, o.x2 - o.x1)) % 180
        match = [
            h
            for h in pending
            if math.dist((x, y), h[:2]) <= 0.00073
            and abs(a - h[2]) < 0.0015
            and abs(dia - h[3]) < 0.00051
            and (a == dia or abs((angle - h[4] + 90) % 180 - 90) < 0.15)
        ]
        assert len(match) == 1, (path, x, y, a, dia, angle, match)
        pending.remove(match[0])
        actual.append((x, y, a, dia))
    assert not pending, (path, pending[:3])
    return actual


def check_outline(path, evidence, w, h):
    from gerbonara import GerberFile, graphic_objects as go
    from gerbonara.utils import MM

    def pt(x, y):
        return round(x, 5), round(y, 5)

    def segment(a, b):
        return tuple(sorted([a, b]))

    wanted, got = Counter(), Counter()
    rects = sorted(evidence["rectangles"], key=lambda a: (a[2] - a[0]) * (a[3] - a[1]), reverse=True)
    left, top, right, bottom = rects[0]
    assert pt(right - left, bottom - top) == (w, h)
    for x, y, r, b in rects:
        corners = [pt(x, y), pt(r, y), pt(r, b), pt(x, b)]
        wanted.update(segment(corners[i - 1], corners[i]) for i in range(4))
    arcs = []
    for obj in GerberFile.open(path).objects:
        assert obj.unit == MM
        a, b = pt(obj.x1, -obj.y1), pt(obj.x2, -obj.y2)
        if isinstance(obj, go.Line):
            got[segment(a, b)] += 1
        else:
            assert isinstance(obj, go.Arc)
            ((cx, cy, d),) = evidence["circles"]
            assert math.dist((obj.x1 + obj.cx, -obj.y1 - obj.cy), (cx, cy)) < 0.0001
            assert abs(math.dist(a, (cx, cy)) * 2 - d) < 0.0001
            arcs.append((a, b))
    assert got == wanted and bool(arcs) == bool(evidence["circles"]), (path, got - wanted, wanted - got)
    if arcs:
        assert Counter(a for a, b in arcs) == Counter(b for a, b in arcs)
    return left, top


def export(job, tmp):
    from gerbonara import GerberFile

    source, stem, w, h, count, hp = job
    folder = ROOT / source
    src = board(folder)
    target = bare_upload(stem)
    work = tmp / stem
    work.mkdir()
    run(KP, Path(__file__).resolve(), "--native", src, work, count, hp)
    native_data = json.loads((work / "native.json").read_text())
    opts = ["--severity-all", "--exit-code-violations"]
    if not hp:
        run(CLI, "sch", "erc", *opts, "-o", work / "erc", src.with_suffix(".kicad_sch"))

    def drc(pcb, tag):
        args = [] if hp else ["--schematic-parity", "--refill-zones"]
        report = work / tag
        try:
            run(CLI, "pcb", "drc", *opts, *args, "-o", report, pcb)
        except RuntimeError as err:
            if report.exists():
                print(report.read_text()[:1000], file=sys.stderr)
            raise err

    drc(src, "drc")
    if (work / src.name).exists():
        shutil.copyfile(src.with_suffix(".kicad_pro"), work / src.with_suffix(".kicad_pro").name)
        src = work / src.name
        drc(src, "drill-copy-drc")
    plots = work / "plots"
    plots.mkdir()
    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    extensions = {"gtl", "gbl", "gts", "gbs", "gto", "gbo", "gm1"}
    if count == 4:
        layers += ",In1.Cu,In2.Cu"
        extensions.update(["g1", "g2"])
    run(CLI, "pcb", "export", "gerbers", "-l", layers, "--subtract-soldermask", "-o", str(plots) + "/", src)
    run(
        CLI,
        "pcb",
        "export",
        "drill",
        "--excellon-separate-th",
        "--excellon-oval-format",
        "route",
        "-o",
        str(plots) + "/",
        src,
    )
    films = {f.suffix[1:]: f for f in plots.iterdir() if f.suffix[1:] in extensions}
    assert set(films) == extensions, list(plots.iterdir())
    x, y = check_outline(films["gm1"], native_data, w, h)
    for ext in ["gto"] if hp else ["gtl", "gbl", "gts", "gbs"]:
        assert GerberFile.open(films[ext]).objects, (stem, ext)
    if count == 4:
        for ext in ("g1", "g2"):
            assert GerberFile.open(films[ext]).objects
    files = list(films.values())
    info = dict(
        source=str(board(folder).relative_to(ROOT)),
        board_sha256=sha(board(folder)),
        layers=count,
        mm=[w, h],
        windows=len(native_data["rectangles"]) - 1 + len(native_data["circles"]),
    )
    if not hp:
        info.update(vias=native_data["vias"], min_via_hole_to_smd_mm=native_data["min_gap"])
    for kind, expected in native_data["holes"].items():
        drill = plots / (src.stem + "-" + kind + ".drl")
        actual = check_drills(drill, expected)
        if kind == "PTH" and source.split("/")[1] in ("rastouille", "rastouille-j"):
            slots = [(a,d) for _,_,a,d in actual if a != d]
            assert all(d >= 0.5 and a >= 2*d for a,d in slots), (stem, slots)
            expected_slots = {
                "Rastouille-S7.5.1-Controls": [(2.1,1)]*54 + [(2.3,1.1)]*24 + [(3.1,1.5)]*2,
                "Rastouille-J1-PCB": [(2.1,1)]*6,
            }.get(stem, [])
            assert Counter((round(a,2),d) for a,d in slots) == Counter(expected_slots)
        if actual:
            files.append(drill)
        info[kind] = len(actual)
        if hp and kind == "NPTH":
            rail = [
                (round(px - x, 3), round(py - y, 3))
                for px, py, a, d in actual
                if py - y < 6 or py - y > 122
            ]
            cols = [7.5] if hp < 8 else [7.5, round(7.5 + (hp - 3) * 5.08, 2)]
            assert sorted(rail) == sorted((xx, yy) for xx in cols for yy in (3, 125.5)), (stem, rail)
    assert info["NPTH"] if hp else info["PTH"]
    payload = {f.name: f.read_bytes() for f in files}
    return target, info, payload


def stable(data):
    # Ignore only the plotter timestamp fields when comparing consecutive runs.
    return re.sub(
        rb"(?m)^(?:%TF.CreationDate,|; #@! TF.CreationDate,|G04 Created by KiCad|; DRILL file).*?$",
        b"",
        data,
    )


def main(write):
    staged = []
    with tempfile.TemporaryDirectory() as td:
        for job in JOBS:
            print("Checking", job[1], flush=True)
            out, info, files = export(job, Path(td))
            if (out.parent / "job.json").exists():
                gerbers.build(out.parent)
            if out.exists():
                with zipfile.ZipFile(out) as z:
                    assert z.testzip() is None
                    if sorted(z.namelist()) == sorted(files) and all(
                        stable(z.read(k)) == stable(v) for k, v in files.items()
                    ):
                        files = None
            if files and not write:
                raise RuntimeError(f"Missing or changed plots for {out}")
            staged.append((out, info, files))
    manifest = {}
    for out, info, files in staged:
        if files:
            out.parent.mkdir(exist_ok=True, parents=True)
            with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
                for name, data in sorted(files.items()):
                    z.writestr(name, data)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and all(Path(name).name == name for name in z.namelist())
            if files:
                assert all(z.read(k) == v for k, v in files.items())
        if write:
            gerbers.publish(out, out.parent)
        info["zip_sha256"] = sha(out)
        manifest[out.relative_to(ROOT).as_posix()] = info
    report = ROOT / "uploads.json"
    if write:
        report.write_text(json.dumps(manifest, indent=2) + "\n")
    else:
        assert json.loads(report.read_text()) == manifest
    print(len(manifest), "verified bare-board jobs")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with assertions enabled")
    if sys.argv[1:2] == ["--native"]:
        native(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    elif sys.argv[1:] in ([], ["--write"]):
        main("--write" in sys.argv)
    else:
        sys.exit("Usage: python3 modulation/fabrication.py [--write]")
