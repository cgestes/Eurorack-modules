#!/usr/bin/env python3
"""Write rack/functional/doseur-map.js: where every Doseur control sits, and the part values behind its gain laws.

Run it again after Panel-map.csv or values.py change:

    python3 rack/tools/doseur_map.py
"""
import csv
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / "mixers/shared/tools"))
import values as v  # noqa: E402

CSV = REPO / "mixers/shared/circuits/Panel-map.csv"
# Catalogue id, panel width in mm and knob radius, left to right in a rack. The same figures as FAMILY and
# knob() in panel_lines.py, which cannot be imported without the panel drawing environment.
PANELS = {"B-CV": ("doseur-cv", 40.32, 5.0), "B-MIX": ("doseur", 50.48, 4.5), "B-SEND": ("doseur-send", 70.8, 5.0)}
KIND = {"RV": "pot", "SW": "switch", "J": "jack", "D": "led"}
# Gain against the voltage on a VCA input, from "Doseur CV behaviour" in mixers/shared/circuits/README.md.
CV_LAW = [[0, -98.3], [0.5, -24.9], [1, -7.5], [2.5, -4.6], [4, -1.7], [5, 0]]


def main():
    controls = {slug: [] for slug, _, _ in PANELS.values()}
    with CSV.open() as f:
        for r in csv.DictReader(f):
            kind = KIND[r["symbol_refs"].split()[0].rstrip("0123456789")]
            controls[PANELS[r["module"]][0]].append([r["panel_id"], kind, float(r["x_mm"]), float(r["y_mm"])])
    law = {
        # A linear track with a shunt from the wiper to ground, summed into the control input of the VCA.
        "level": {"track": v.num(v.POT_LEVEL), "shunt": v.num(v.R_TAPER), "sum": 2 / 3, "vcc": v.VCC, "voltsPerDb": v.VC_LAW},
        # The send knob is loaded by the resistor into its bus.
        "send": {"pot": v.num(v.POT_AUDIO), "load": v.num(v.R_SEND)},
        "cv": CV_LAW,
        # Where a bus clips, and the corner of the input capacitor.
        "clip": v.BUS_CLIP,
        "inputHz": round(1 / (2 * math.pi * v.num(v.R_IN) * v.num(v.C_AC)), 3),
    }
    lines = ["/* Written by rack/tools/doseur_map.py from mixers/shared/circuits/Panel-map.csv and mixers/shared/tools/values.py.",
             "   Do not edit by hand. Controls are [id, kind, x mm, y mm]. */",
             "window.RACK_DOSEUR = {", "  panels: {"]
    for slug, width, knob in PANELS.values():
        rows = ",\n      ".join(json.dumps(c) for c in controls[slug])
        lines.append(f'    {json.dumps(slug)}: {{ "width": {width}, "knob": {knob}, "controls": [\n      {rows}] }},')
    lines += ["  },", f"  law: {json.dumps(law)},", "};", ""]
    out = REPO / "rack/functional/doseur-map.js"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines))
    print(f"{out.relative_to(REPO)}: {len(PANELS)} panels, {sum(map(len, controls.values()))} controls")


if __name__ == "__main__":
    main()
