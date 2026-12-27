"""Read the actual preview coordinates. All dimensions in mm, clockwise in front view."""

import json
import re
from itertools import combinations
from math import hypot
from pathlib import Path

base = Path(__file__).resolve().parent
parts = base.parents[2] / "hardware/Panel.pretty"
page = (base / "Mini-Rastouille.html").read_text()
layouts = json.loads(page.split('id="geometry">')[1].split("</script>")[0])
duos = json.loads(page.split('id="duos">')[1].split("</script>")[0])


def courtyard(name):
    data = (parts / (name + ".kicad_mod")).read_text()
    elements = re.split(r"(?=\(fp_)", data)
    edges = [e for e in elements if "F.CrtYd" in e]
    return [tuple(map(float, re.findall(r"\((?:start|end) ([-.\d]+) ([-.\d]+)\)", e)[0])) for e in edges]


# Alpha has a single rectangular courtyard. The jack has a narrower sleeve tongue.
alpha = (parts / "Alpha_T18_single.kicad_mod").read_text()
pot = [
    tuple(
        map(
            float,
            re.search(
                r"\(fp_rect \(start ([-.\d]+) ([-.\d]+)\)\(end ([-.\d]+) ([-.\d]+)\).*F.CrtYd",
                alpha,
            ).groups(),
        )
    )
]
outline = courtyard("PJ301M12")
assert outline == [
    (-4.75, -4.75),
    (-1.6, -4.75),
    (-1.6, -7.8),
    (1.6, -7.8),
    (1.6, -4.75),
    (4.75, -4.75),
    (4.75, 6.25),
    (-4.75, 6.25),
]
jack = [(-4.75, -4.75, 4.75, 6.25), (-1.6, -7.8, 1.6, -4.75)]
# S7 PB61303_LED, Waveshare 22224 carrier, KiCad 10 EC11E H20 relative to shaft.
key = [(-3.75, -3.75, 3.75, 3.75)]
lcd = [(-19.25, -11, 19.25, 11)]
edit = [(-9, -7.1, 8.5, 7.1)]


def box_distance(a, b):
    return hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


# RV09AF-40, terminals down for a fixed white pointer. Preliminary keepout
# reserves the 11.4 mm body (5.5 above the axis), tabs and three terminals
# at y=7 on 2.5 mm pitch with 1.125 mm radial allowance. No pad design implied.
trimmer = [(-6.5, -5.75, 6.5, 6.25), (-3.625, 5.875, 3.625, 8.125)]


def audit(g, style, extended=False):
    diameter = {"full": 10, "micro": 7.7, "trim": 6, "edit": 0}[style]
    if not diameter and "encoderLayout" in g:
        g = {**g, **g["encoderLayout"]}
    width = g["hp"] * 5.08 - 0.30
    bodies, caps, plugs, keys = {}, {}, {}, {}

    def place(name, boxes, x, y, angle=0):
        assert angle % 90 == 0
        bodies[name] = []
        for l, t, r, b in boxes:
            for _ in range((angle // 90) % 4):
                l, t, r, b = -b, l, -t, r
            bodies[name].append((x + l, y + t, x + r, y + b))

    place("display", lcd, *g["lcd"])
    place("edit", edit, *g["edit"])
    n = g["n"]
    assert len(g["keys"]) == len(g["potX"]) == n
    dense = "middle" in g
    assert len(g["potY"]) == len(g["potRotation"]) == (2 if dense and not diameter else 3)
    if not dense:
        assert g["sockets"] == ["TRIG", "CV", "OUT"] + (["EOR"] if n == 3 else [])
    for i in range(n):
        k = f"key {i + 1}"
        # D9X.1 uses S7.5.1 Thonk low-profile switches on the routed board.
        place(k, [(-4, -4, 4, 4)] if extended else key, *g["keys"][i])
        a, b = g["keys"][i]
        half = 3.75 if extended else 3.5
        keys[k] = (a - half, b - half, a + half, b + half)
        for row, y in enumerate(g["potY"]):
            x = g["rowX"][row][i] if "rowX" in g else g["potX"][i]
            name = ("Rate", "Shape", "Level")[row] + str(i + 1)
            if row == 2 and not diameter:
                continue
            if row == 2 and style == "trim":
                y = g.get("trimY", y)
                place(name, trimmer, x, y)
            else:
                place(name, pot, x, y, g["potRotation"][row][i])
            caps[name] = (x, y, diameter / 2 if row == 2 else 5)
        for j, label in enumerate(g["sockets"]):
            name = label + str(i + 1)
            r, c = (j, i) if dense or (n == 2 and not diameter) else (i, j)
            u, v = g["jackX"][c], g["jackY"][r][c]
            place(name, jack, u, v, g["jackRotation"][c])
            plugs[name] = (u, v, 4.6)
    if dense:
        for label, x, y, angle in g["middle"]:
            name = label.replace(" ", "")
            place(name, jack, x, y, angle)
            plugs[name] = (x, y, 4.6)
        expected = {role + str(i) for role in ["TRIG", "CV", "EOR", "OUT"] for i in [1, 2]}
        expected.add("CLK")
        if not diameter:
            expected.add("RST")
        assert plugs.keys() == expected and len(plugs) == g["id"]

    # Reserve straight sockets on the back of the panel board. Bounds are
    # centred courtyards, independent of pin 1. Solder tails need a Z check
    # below the separate LCD carrier. Its holes and harness remain unknown.
    def socket(name, x, y, columns, rows, angle=0):
        w, h = [2.54 * count + 1 for count in (columns, rows)]
        place(name, [(-w / 2, -h / 2, w / 2, h / 2)], x, y, angle)

    if n == 2:
        socket("J101", 20.17, g.get("logicY", 16), 2, 13, 90)
        socket(
            "J102",
            20.17,
            g.get("signalY", 70.65) - (2.54 if extended else 0),
            2,
            len(plugs) + (2 if extended else 0),
        )
    else:
        socket("J101", 18.295, 55 if style == "trim" else 62, 2, 13)
        socket("J102", 38.815, 55 if style == "trim" else 62, 2, 12)
    socket("J103", 20.17, 26, 1, 8, 90)
    under_lcd = {"J103", "J101"} if n == 2 and (diameter or dense) else {"J103"}
    for name in under_lcd:
        l, t, r, b = bodies["display"][0]
        u, v, x, y = bodies[name][0]
        assert l < u < x < r and t < v < y < b

    edge = min(
        (min(l - 0.30, width - 0.30 - r, t - 9.25, 119.25 - b), name)
        for name, boxes in bodies.items()
        for l, t, r, b in boxes
    )
    gap = min(
        (box_distance(a, b), i, j)
        for i, j in combinations(bodies, 2)
        if not ("display" in (i, j) and under_lcd.intersection((i, j)))
        for a in bodies[i]
        for b in bodies[j]
    )

    def air(a, b):
        x, y, r = a
        u, v, s = b
        return hypot(x - u, y - v) - r - s

    vertical = min(air(caps[a], caps[b]) for a, b in combinations(caps, 2) if a[-1] == b[-1])
    side = min(air(caps[a], caps[b]) for a, b in combinations(caps, 2) if a[-1] != b[-1])
    grip = min(air(a, b) for a in caps.values() for b in plugs.values())
    patch = min(air(a, b) for a, b in combinations(plugs.values(), 2))
    knob = (*g["edit"][:2], 6)
    finger = min(box_distance((x, y, x, y), k) - r for x, y, r in [*caps.values(), knob] for k in keys.values())
    encoder = min(air(a, knob) for a in caps.values())
    print(f"{style} | {g['hp']} HP | {width:.2f} × 128.50 | {len(caps)} pots, {len(plugs)} jacks")
    print(f"  courtyard gap {gap[0]:.3f} ({gap[1]} ↔ {gap[2]}), margin {edge[0]:.3f} ({edge[1]})")
    print(
        f"  caps across {side:.3f}, within channel {vertical:.3f}, EDIT to pot {encoder:.3f}, key to cap {finger:.3f}"
    )
    print(f"  closest pot to plug {grip:.3f}, plug to plug {patch:.3f}")
    assert edge[0] >= 0.30 and gap[0] >= 0.20
    assert min(vertical, side, encoder) >= 6 and finger >= 1.99
    assert grip >= 3.5 and patch >= 0.99


if __name__ == "__main__":
    assert [g["hp"] for g in layouts] == [8, 12]
    for layout in layouts:
        for variant in ["full", "micro", "trim", "edit"]:
            audit(layout, variant)
    assert [g["hp"] for g in duos] == [8, 8]
    for layout in duos:
        audit(layout, layout["style"])
    print("D9X.1 with the 2 × 11 lower socket")
    audit(duos[0], duos[0]["style"], extended=True)
