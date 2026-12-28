"""Check the bare-board plots against the released uploads and write their checksums."""

from pathlib import Path
import hashlib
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
receipts.extend([Path("review/Rastouille-J-build.pdf"), Path("review/Rastouille-J1-fit.step")])
Path("SHA256SUMS.txt").write_text("".join(f"{digest(f)}  {f}\n" for f in receipts))
