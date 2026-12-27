"""Check individual bare-board plots and a separate, tested CAD handover."""

from pathlib import Path
import tempfile, hashlib, subprocess
from zipfile import ZipFile, ZIP_DEFLATED
import sys
import os

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fabrication import bare_upload, gerbers, stable


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


receipts = []
for label, board, plated in [("Face", "Rastouille-J-Face", False), ("PCB", "Rastouille-J", True)]:
    plots = Path("tmp/plots") / board
    files = [
        next(plots.glob("*." + ext)) for ext in ("gtl", "gbl", "gts", "gbs", "gto", "gbo", "gm1")
    ]
    files.append(plots / (board + "-NPTH.drl"))
    if plated:
        files.append(plots / (board + "-PTH.drl"))
    archive = bare_upload(f"Rastouille-J1-{label}")
    gerbers.build(archive.parent)
    # The shared exporter owns uploads.json. Preserve a matching ZIP when
    # only KiCad timestamps changed, so the manifest remains valid.
    same = False
    if archive.exists():
        with ZipFile(archive) as z:
            same = sorted(z.namelist()) == sorted(f.name for f in files) and all(
                stable(z.read(f.name)) == stable(f.read_bytes()) for f in files
            )
    if not same:
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)
        gerbers.publish(archive, archive.parent)
        print("Plots changed. Refresh uploads.json with modulation/fabrication.py --write")
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for f in files:
            assert stable(z.read(f.name)) == stable(f.read_bytes())
    receipts.append(Path(os.path.relpath(archive)))
# The archive has exactly one Core variant. No superseded PCB or host BOM
# is present, and neither of the bare-board plot sets is mixed into it.
archive = Path("Rastouille-J1-editable.zip")
prefix = "Rastouille-J1"
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for folder in ("Rastouille-J", "Rastouille-J-Face", "host-68R", "lib", "review"):
        for f in sorted(Path(folder).rglob("*")):
            if not f.is_file() or f.name.startswith((".", "~")):
                continue
            if f.suffix not in (
                ".kicad_sym",
                ".kicad_sch",
                ".kicad_pcb",
                ".kicad_mod",
                ".kicad_pro",
                ".kicad_dru",
                ".json",
                ".pdf",
                ".step",
                ".png",
                ".svg",
                ".txt",
                ".csv",
                ".py",
            ) and f.name not in ("sym-lib-table", "fp-lib-table"):
                continue
            z.write(f, prefix + "/" + str(f))
    for f in sorted(Path(".").glob("*")):
        if f.is_file() and f.suffix in (".sh", ".py", ".csv", ".txt", ".md"):
            if f.name == "SHA256SUMS.txt":
                continue
            z.write(f, prefix + "/" + str(f))
    z.writestr(
        prefix + "/OPEN-FIRST.txt",
        "Rastouille J1.0, 12 HP passive prototype for S7.5.\n"
        "Read review/Rastouille-J-build.pdf and README.md. Fit 68 ohms at Core R1.\n"
        "Open Rastouille-J/Rastouille-J.kicad_pro for the circuit and board.\n"
        "Open Rastouille-J-Face/Rastouille-J-Face.kicad_pro for the panel.\n"
        "The matched Core is inside host-68R. Use S7.5.1 Controls for a new build.\n"
        "This is editable CAD only. Order plots are distributed separately.\n"
        "Generator and simulation scripts use neighbouring source folders in the repository.\n",
    )
# Verify the delivered archive in a clean location with no adjacent repository.
with tempfile.TemporaryDirectory() as td, ZipFile(archive) as z:
    assert z.testzip() is None
    z.extractall(td)
    root = Path(td) / prefix
    with open("tmp/reopen.log", "w") as log:
        for stem in (
            "Rastouille-J/Rastouille-J",
            "Rastouille-J-Face/Rastouille-J-Face",
            "host-68R/Rastouille-Core/Rastouille-Core",
        ):
            assert (root / (stem + ".kicad_pro")).exists()
            parity = [] if "Face" in stem else ["--schematic-parity"]
            for kind, mode, extra, ext in [
                ("pcb", "drc", parity + ["--refill-zones"], ".kicad_pcb"),
                ("sch", "erc", [], ".kicad_sch"),
            ]:
                if kind == "sch" and not parity:
                    continue
                subprocess.run(
                    [
                        "kicad-cli",
                        kind,
                        mode,
                        *extra,
                        "--severity-all",
                        "--exit-code-violations",
                        "-o",
                        Path(td) / (Path(stem).name + "-" + mode + ".txt"),
                        stem + ext,
                    ],
                    cwd=root,
                    stdout=log,
                    stderr=log,
                    check=True,
                )
            print("Extracted archive validated:", stem, flush=True)
receipts.extend(
    [archive, Path("review/Rastouille-J-build.pdf"), Path("review/Rastouille-J1-fit.step")]
)
Path("SHA256SUMS.txt").write_text("".join(f"{digest(f)}  {f}\n" for f in receipts))
