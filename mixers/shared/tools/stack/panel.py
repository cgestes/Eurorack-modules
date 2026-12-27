"""Check the A2.9 panel against the archived P1 centres, then redraw it."""

import csv
import sys

from layout import OUT
from projects import ARCHIVE, SHARED

sys.path.insert(0, str(SHARED / "tools" / "panel_source"))
from a2 import A2


panel = A2("A")
panel.check()
centres = {r[0]: (float(r[2]), float(r[3])) for r in panel.locations}
# P5.1 moved the headphone jack and pot, so the current Panel-map.csv no longer describes P1.
saved = (ARCHIVE / "B-MIX/Panel-map-P1.csv").read_text()
for row in csv.DictReader(saved.splitlines()):
    xy = tuple(round(n, 4) for n in centres.pop(row["panel_id"]))
    assert xy == (float(row["x_mm"]), float(row["y_mm"])), row
assert not centres
(OUT / "Panel-map-P1.csv").write_text(saved)
(OUT / "B-MIX-P1.svg").write_text(
    panel.svg.replace("arrangement A2", "A2.9 / P1")
    .replace("A2. Each", "P1. Each")
    .replace("independent signal lights", "independent signal and peak lights")
)
