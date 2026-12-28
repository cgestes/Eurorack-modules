"""Export and read back Doseur front panels. Called by panel_lines.py."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from boardkit import panel
from boardkit.artwork import lettering
from boardkit.geometry import repair
from klayout import db
from verify_plots import verify
from projects import uploads

LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def check_mark(width, plotted):
    """Check all twelve glyphs and the three dots, dogleg and open terminal."""
    band = db.Region(db.Box(0, 118600, round(width * 1000), 122900))
    mark, accent = panel.family_mark(width)
    letters = plotted["gto"] & band
    gold = plotted["gts"] & band
    assert (letters ^ repair(mark, 150)).area() < 1000
    assert (gold ^ repair(accent, 150)).area() < 1000
    assert (gold - plotted["gtl"]).is_empty()
    # The last shape is a continuous trace terminating in an annular pad.
    parts = sorted(gold.each_merged(), key=lambda p: p.bbox().left)
    assert [p.holes() for p in parts] == [0, 0, 0, 1]
    opening = db.Polygon(list(parts[-1].each_point_hole(0))).bbox()
    assert opening.center() == db.Point(round((width / 2 + 12.85) * 1000), 119540)
    assert min(opening.width(), opening.height()) >= 680
    glyphs = sorted(letters.each_merged(), key=lambda p: p.bbox().left)
    assert [g.holes() for g in glyphs] == [int(c in "ODAR") for c in "MODUL.ARCORE"]
    gap = min(b.bbox().left - a.bbox().right for a, b in zip(glyphs, glyphs[1:]))
    assert gap >= 200
    return dict(
        glyphs=len(glyphs),
        gold_dots=len(parts) - 1,
        min_gap_um=gap,
        trace_opening_um=opening.width(),
    )


def check_output_labels(controls, plotted):
    """Read the lettering cut out of the gold above each output."""
    labels = {}
    for control in controls:
        name = control["id"]
        if not name.startswith(("main", "out", "hpjack")):
            continue
        label = "PHONES" if name == "hpjack" else name[-1]
        x = round(control["x"] * 1000)
        half = 4600 if label == "PHONES" else 1700
        # Sample inside the tab to exclude rounding at its outside corners.
        black = db.Region(db.Box(x - half, 104900, x + half, 107200)) - plotted["gts"]
        glyphs = sorted(black.each_merged(), key=lambda p: p.bbox().left)
        assert [p.holes() for p in glyphs] == [int(c in "POR") for c in label], name
        assert all(g.bbox().height() >= 1500 for g in glyphs), name
        assert all(b.bbox().left - a.bbox().right >= 150 for a, b in zip(glyphs, glyphs[1:])), name
        labels[control["ref"]] = label
    return labels


def export(product, d, layers, version):
    """Keep the two-layer front separate from the four-layer assembly order."""
    name = product.name + "-Front-" + version
    folder = product / "FrontPanel"
    folder.mkdir(exist_ok=True)
    w = d["width"]
    rear = lettering("MODUL.ARCORE / " + d["name"], w / 2, 8, 2.3, min(w - 4, 38), gap=0.20)
    rear += lettering("FACE " + version + " / PROTOTYPE", w / 2, 11, 2.1, 25, gap=0.20)
    panel.write_board(d, *layers, rear, folder, revision=version)
    board = folder / (d["slug"] + "-panel.kicad_pcb")
    with TemporaryDirectory() as td:
        temp = Path(td)
        plots = temp / "plots"
        plots.mkdir()

        def run(*args):
            subprocess.run(["kicad-cli", "pcb", *args, board], check=True)

        run(
            "drc",
            "--severity-all",
            "--exit-code-violations",
            "--format",
            "json",
            "-o",
            temp / "drc.json",
        )
        run("export", "gerbers", "-l", LAYERS, "-o", str(plots) + os.sep)
        run(
            "export",
            "drill",
            "--excellon-separate-th",
            "--excellon-oval-format",
            "alternate",
            "-o",
            str(plots) + os.sep,
        )
        archive = temp / (name + "-Gerbers.zip")
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            for ext in (".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", "-NPTH.drl"):
                (file,) = plots.glob("*" + ext)
                z.write(file, file.name)
        with ZipFile(archive) as z:
            z.extractall(temp / "check")
        result, plotted = verify(d, temp / "check", layers)
        face = product / "Face/Face.kicad_pcb"
        report = json.loads((product / "Validation.json").read_text())
        assert digest(face) == (report.get("boards") or report["checks"])["Face"]["sha256"]
        result.update(
            front_revision=version,
            face_sha256=digest(face),
            board_sha256=digest(board),
            gerbers_sha256=digest(archive),
            drc_violations=0,
            size_mm=[w, d["height"]],
            controls=len(d["controls"]),
            wordmark=check_mark(w, plotted),
            output_labels=check_output_labels(d["controls"], plotted),
        )
        job = product.parents[1] / "production/faceplates" / product.name.lower()
        uploads.publish(archive, job, name=f"UPLOAD-{job.name}-faceplate.zip")
        (folder / "Validation.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(name, "verified", result["wordmark"], flush=True)
