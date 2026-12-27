"""Publish the two flat factory jobs per module after validating CAD and assembly."""

import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from check_collection import main as check_collection
from production_files import ROOT, gerbers, job


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    check_collection(archives=False)
    with tempfile.TemporaryDirectory() as tmp:
        for module in json.loads((ROOT / "collection.json").read_text())["modules"]:
            slug = module["id"]
            record = json.loads((ROOT/'modules'/slug / "validation/fabrication-files.json").read_text())
            for kind, label in (("electronics", "electronics"), ("panel", "faceplate")):
                dest = job(slug, kind)
                path = Path(tmp) / f"UPLOAD-{slug}-{label}-A0-PROTOTYPE.zip"
                with ZipFile(path, "w") as archive:
                    for name in sorted(record[kind]["files"]):
                        info = ZipInfo(name)
                        info.external_attr = 0o644 << 16
                        archive.writestr(info, (dest / "gerbers" / name).read_bytes(), ZIP_DEFLATED)
                gerbers.publish(path, dest)
    check_collection()


if __name__ == "__main__":
    main()
