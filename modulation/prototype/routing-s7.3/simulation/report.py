"""Pack local results for a fully offline comparison."""
from pathlib import Path
import csv
import json

root = Path(__file__).resolve().parents[1]
src = root / "review" / "simulation"
payload = {"wave": json.loads((src / "traces.json").read_text())}
for name, count in (("steps", 132), ("clock", 576), ("rails", 24), ("tones", 32)):
    with (src / (name + ".csv")).open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == count
    if name == "steps":
        rows = [
            r for r in rows if r["design"] in ("S7.1", "S7.3") and r["ohms"] == "50000"
        ]
        for row in rows:
            key = "_".join(row[k] for k in ("design", "lo", "hi", "load_nF"))
            assert payload["wave"][key][-1][0] > 798
        assert len(rows) == len(payload["wave"]) == 36
    payload[name] = rows
template = Path(__file__).with_name("report.in.html").read_text()
assert template.count("__DATA__") == 1
data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
(src.parent / "Rastouille-simulation.html").write_text(template.replace("__DATA__", data))
