"""Run with python3 -m unittest discover -s tools from the repository root."""

import csv
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import gerbers


class Packaging(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.job = base / "demo-set"
        self.layers = self.job / "gerbers"
        archive = base / "UPLOAD-demo-set.zip"
        with ZipFile(archive, "w") as z:
            for ext in ("gtl", "gbl", "gm1", "drl"):
                info = ZipInfo(f"demo.{ext}", (2026, 12, 27, 11, 0, 0))
                info.create_system = 3
                z.writestr(info, ext.encode() + b"\r\n", ZIP_DEFLATED, 9)
        self.original = archive.read_bytes()
        self.upload = gerbers.publish(archive, self.job, level=9)

    def test_from_clean_checkout(self):
        self.upload.unlink()
        (self.job / "BOM.csv").write_text("outside")
        (self.layers / ".DS_Store").write_text("Finder")
        gerbers.build(self.job, check=True)
        self.assertFalse(self.upload.exists())
        self.assertEqual(gerbers.build(self.job).read_bytes(), self.original)
        self.assertEqual(gerbers.build(self.job).read_bytes(), self.original)

    def test_stale_zip(self):
        self.upload.write_bytes(b"stale")
        with self.assertRaises(ValueError):
            gerbers.build(self.job, check=True)
        self.assertEqual(gerbers.build(self.job).read_bytes(), self.original)

    def test_missing_extra_or_corrupt(self):
        (self.layers / "extra.csv").touch()
        with self.assertRaises(ValueError):
            gerbers.build(self.job)
        (self.layers / "extra.csv").unlink()
        layer = self.layers / "demo.gtl"
        layer.unlink()
        with self.assertRaises(ValueError):
            gerbers.build(self.job)
        layer.write_bytes(b"wrong copper")
        with self.assertRaises(ValueError):
            gerbers.build(self.job)
        self.assertEqual(self.upload.read_bytes(), self.original)

    def test_refuse_non_factory_members(self):
        for bad in (
            "../escape.gtl",
            "nested/sub.gtl",
            "README.md",
            "bom.csv",
            "source.zip",
            "DEMO.GTL",
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                gerbers.validate(["demo.gtl", "demo.gbl", "demo.gm1", "demo.drl", bad])


class Repository(unittest.TestCase):
    def test_sets_and_placements(self):
        jobs = gerbers.select([])
        self.assertTrue(jobs)
        for job in jobs:
            with self.subTest(job=job):
                parts = job.relative_to(gerbers.ROOT).parts
                if parts[2] == "sets":
                    self.assertTrue(parts[3].endswith("-set"))
                    self.assertTrue(
                        json.loads((job / "job.json").read_text())[
                            "archive"
                        ].startswith("UPLOAD-" + parts[3])
                    )
                for folder in (job, job / "Standard", job / "Economic"):
                    boms = list(folder.glob("*BOM*.csv"))
                    cpls = list(folder.glob("*CPL.csv"))
                    if not (boms or cpls):
                        continue
                    self.assertTrue(boms)
                    self.assertEqual(len(cpls), 1)
                    with cpls[0].open(encoding="utf-8-sig") as f:
                        placements = Counter(r["Designator"] for r in csv.DictReader(f))
                    self.assertEqual(set(placements.values()), {1})
                    for bom in boms:
                        with bom.open(encoding="utf-8-sig") as f:
                            refs = Counter(
                                ref.strip()
                                for r in csv.DictReader(f)
                                for ref in r["Designator"].split(",")
                            )
                        self.assertEqual(refs, placements, str(bom))


if __name__ == "__main__":
    unittest.main()
