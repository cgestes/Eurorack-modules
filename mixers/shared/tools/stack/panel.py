"""Check the A2.9 panel against the board map and export the shared P1 centres."""

import csv
import sys

from layout import OUT
from projects import CIRCUITS, SHARED

sys.path.insert(0, str(SHARED / "tools" / "panel_source"))
from a2 import A2


panel = A2("A")
panel.check()
centres = {r[0]: (float(r[2]), float(r[3])) for r in panel.locations}
with (
    open(CIRCUITS / "Panel-map.csv") as old,
    open(OUT / "Panel-map-P1.csv", "w", newline="") as new,
):
    reader = csv.DictReader(old)
    writer = csv.DictWriter(new, reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        if row["module"] != "B-MIX":
            continue
        xy = tuple(round(n, 4) for n in centres.pop(row["panel_id"]))
        assert xy == (float(row["x_mm"]), float(row["y_mm"])), row
        writer.writerow(row)
assert not centres
(OUT / "B-MIX-P1.svg").write_text(
    panel.svg.replace("arrangement A2", "A2.9 / P1")
    .replace("A2. Each", "P1. Each")
    .replace("independent signal lights", "independent signal and peak lights")
)
