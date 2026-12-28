"""Verify the offline parts inventory and the production order it is based on."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rack.tools import parts


class Parts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules, cls.items = parts.build()

    def test_december_batch(self):
        per_module = Counter()
        for row in self.items.values():
            if row["scope"] == "Board":
                per_module.update(row["per"])
        self.assertEqual({k: per_module[k] for k in parts.TOIL},
                         {"gargler": 170, "clonk": 132, "wavefolder": 82, "wavefreaker": 159, "rat": 84})
        self.assertEqual(self.items["Ceramic0.022uF"]["per"]["rat"], 4)
        self.assertEqual(self.items["R10K"]["per"]["rat"], 6)
        batch = {*parts.TOIL, "doseur", "doseur-send", "doseur-cv"}
        counts = {key: 5 * sum(n for mid, n in row["per"].items() if mid in batch)
                  for key, row in self.items.items()}
        totals = Counter()
        for key, n in counts.items():
            totals[self.items[key]["scope"]] += n
        self.assertEqual((totals["Board"], totals["Build"], totals["Factory"]), (3730, 65, 4845))
        self.assertEqual((counts["mixA10K"], counts["PJ301M12"], counts["knob"]), (95, 295, 310))

    def test_doseur_panel_matches_individual_factory_parts(self):
        panel = Counter()
        for r in parts.rows("mixers/production/sets/doseur-set/BOM.csv"):
            panel["factory-" + r["JLCPCB Part #"]] += len(r["Designator"].split(","))
        individual = {key: sum(row["per"].get(mid, 0) for mid in ("doseur", "doseur-send", "doseur-cv"))
                      for key, row in self.items.items() if row["scope"] == "Factory"}
        self.assertEqual(panel, Counter(individual))

    def test_purchase_validation(self):
        for key, item in [("not-in-catalogue", {}), ("factory-C25076", {"stock": 1}),
                          ("mixA10K", {"stock": -1}), ("mixA10K", {"ordered": True}),
                          ("mixA10K", {"include": 1}), ("mixA10K", {"note": "n" * 241})]:
            with self.subTest(key=key, item=item), self.assertRaises(ValueError):
                parts.validate(dict(version=1, modules={}, parts={key: item}), self.modules, self.items)

    def test_exported_plan_can_be_adopted_without_changing_boms(self):
        plan = dict(version=1, modules={"doseur": 2}, parts={"mixA10K": {"ordered": 3, "note": "test"}})
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            exported = base / "export.json"
            exported.write_text(json.dumps(plan))
            with patch.object(parts, "PLAN", base / "plan.json"), patch.object(parts, "OUTPUT", base / "data.js"):
                with patch("sys.argv", ["parts.py", "--save", str(exported)]):
                    parts.main()
                self.assertEqual(json.loads(parts.PLAN.read_text()), plan)
                self.assertIn(json.dumps(plan), parts.OUTPUT.read_text())
                with patch("sys.argv", ["parts.py", "--check"]):
                    parts.main()
