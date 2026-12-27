"""Cross-check source references after moving modules without replotting boards."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ModuleLayout(unittest.TestCase):
    def test_offline_copies(self):
        for tool in ("catalog.py", "vendor.py"):
            with self.subTest(tool=tool):
                subprocess.run([sys.executable, ROOT / "rack/tools" / tool, "--check"], check=True)

    def test_modulation_sources(self):
        folder = ROOT / "modulation"
        for receipt, field in (("uploads.json", "board_sha256"), ("production/boards/verified.json", "sha256")):
            for name, board in json.loads((folder / receipt).read_text()).items():
                if name == "files":
                    continue
                with self.subTest(job=name):
                    source = folder / board["source"]
                    self.assertTrue(source.is_file(), source)
                    self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), board[field])

    def test_nlc_projects(self):
        folder = ROOT / "NLC"
        for m in json.loads((folder / "collection.json").read_text())["modules"]:
            if m.get("implementation_exists"):
                with self.subTest(module=m["id"]):
                    for key in ("electronics_project", "panel_board", "preview"):
                        self.assertTrue((folder / m[key]).is_file(), m[key])
