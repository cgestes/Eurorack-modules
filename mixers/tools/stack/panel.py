"""Generate the P1 panel study separately from the unchanged A2 design."""

import csv
import sys

from layout import OUT, ROOT, fixed

sys.path.insert(0, str(ROOT / "tools" / "panel_source"))
from a2 import A2


class P1(A2):
    phones_left = -11.15
    jack_x = fixed()["J703"][0]
    meter_y = round((fixed()["D702"][1] + fixed()["D705"][1]) / 2, 2)

    def part(self, key, kind, x, y, name, body, r, visual, more="", hole=3.2):
        # The PJ366ST sleeve is a separate narrow tongue above the main body.
        # KiCad checks its stepped courtyard, including the tongue.
        if key == "hpjack":
            body = (-5.25, -4.75, 10.5, 11.0)
        if key.startswith("vol"):
            body = (-8.65, -6.36, 13.75, 12.72)
        super().part(key, kind, x, y, name, body, r, visual, more, hole)


panel = P1("A")
panel.check()
centres = {r[0]: (float(r[2]), float(r[3])) for r in panel.locations}
with (
    open(ROOT / "kicad" / "Panel-map.csv") as old,
    open(OUT / "Panel-map-P1.csv", "w", newline="") as new,
):
    reader = csv.DictReader(old)
    writer = csv.DictWriter(new, reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        if row["module"] != "B-MIX":
            continue
        row["x_mm"], row["y_mm"] = centres.pop(row["panel_id"])
        writer.writerow(row)
assert not centres
(OUT / "B-MIX-P1.svg").write_text(
    panel.svg.replace("arrangement A2", "A2.8 / P1")
    .replace("A2. Each", "P1. Each")
    .replace("independent signal lights", "independent signal and peak lights")
)
