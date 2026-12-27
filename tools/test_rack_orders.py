"""Only fabrication history provides evidence of an order."""
import json
from pathlib import Path
import tempfile
import unittest

from rack.tools.catalog import fabrication_runs


class RackOrders(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def add_run(self, key, status, day, uploads=1):
        folder = self.root / "mixers/production/history/2026" / key
        folder.mkdir(parents=True)
        (folder / "events.md").touch()
        numbers = [f"{i + 1:02d}" for i in range(uploads)]
        (folder / "run.toml").write_text(f"""
id = "{key}"
modules = ["doseur"]
supplier = "Fab"
sent = 2026-12-{day:02d}
sets = 5
status = "{status}"
submissions = {json.dumps(numbers)}
""")
        for number in numbers:
            path = folder / "submissions" / number / "manifest.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(dict(run=key, submission=int(number), job="sets/doseur-set",
                                            boards=[dict(module="doseur Face", revision="P5.1")],
                                            quantity=dict(boards_of_each=5), extra="unpublished")))
        return folder

    def runs(self):
        return fabrication_runs(self.root, {"doseur": {}})

    def test_orders_are_lots_not_jobs_or_uploads(self):
        production = self.root / "mixers/production/sets/doseur-set"
        production.mkdir(parents=True)
        (production / "job.json").write_text("{}")
        self.assertEqual(self.runs(), [])
        self.add_run("F2026-0001", "received", 24, uploads=2)
        self.add_run("F2026-0002", "at the fab", 26)
        self.add_run("F2026-0003", "quoted", 27)
        self.add_run("F2026-0004", "unknown", 23)
        runs = self.runs()
        orders = [r for r in runs if r["ordered"]]
        self.assertEqual([r["id"] for r in orders], ["F2026-0002", "F2026-0001"])
        self.assertEqual(len(runs), 4)
        self.assertEqual(len(orders[1]["uploads"]), 2)
        self.assertEqual(orders[1]["sets"], 5)
        self.assertNotIn("unpublished", json.dumps(runs))

    def test_wrong_snapshot_is_rejected(self):
        folder = self.add_run("F2026-0001", "ordered", 24, uploads=2)
        first = folder / "submissions/01/manifest.json"
        (folder / "submissions/02/manifest.json").write_bytes(first.read_bytes())
        with self.assertRaisesRegex(ValueError, "Wrong run or submission"):
            self.runs()

    def test_missing_module_is_rejected(self):
        self.add_run("F2026-0001", "ordered", 24)
        with self.assertRaisesRegex(ValueError, "Invalid modules"):
            fabrication_runs(self.root, {})
