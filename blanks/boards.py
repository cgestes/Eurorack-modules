"""Build deterministic KiCad geometry from the six approved face-on studies."""

import json
import uuid
from dataclasses import dataclass, replace

from klayout import db
from shapely import box

from sizes import ROOT, STUDIES, BIG_KICK, DESIGNS, FRAME, mount_size, outlines, size

from boardkit.artwork import U, lettering, read_study, region
from boardkit.geometry import LIMIT, repair, separate

WIDTH = {14: 70.8, 12: 60.6, 8: 40.3}
PANELS = {"bruitale-14hp": 14, "compactor-12hp": 12, "jackhammer-8hp": 8}
COUPON = "finish-coupon"
LAYER_NAMES = ("Cu", "Mask", "SilkS")


@dataclass(frozen=True)
class Process:
    revision: str
    mask: str
    core: str
    limits: dict
    silk_gap: int
    routing_allowance: float = 0

    def revision_for(self, name):
        # Distinguish the two-hole releases from the original four-hole ZIPs.
        if name == BIG_KICK and self != AFTER_DARK:
            return self.revision + ".1"
        return self.revision


AFTER_DARK = Process("A", "Clear", "Black", LIMIT, 100)
JLCPCB = Process(
    "J1", "Black", "Natural", {"Cu": 153, "Mask": 150, "SilkS": 150}, 150, 0.20
)
RELIEF = replace(JLCPCB, revision="J3")


def dimensions(name, fab=AFTER_DARK):
    if name in DESIGNS or name == FRAME:
        w, h, mounts = size(name)
        if name == BIG_KICK and fab != AFTER_DARK:
            # One M3 hole per rail at the left 2 HP position. Keep Rev A intact.
            mounts = [(2.42, 3), (2.42, 125.5)]
        # Retain the 5.08 mm rail pitch, including when both edges are trimmed.
        if name != FRAME and DESIGNS[name][0] * 5.08 - w < fab.routing_allowance:
            w = round(w - 0.2, 3)
            mounts = [(round(x - 0.1, 3), y) for x, y in mounts]
        return w, h, mounts
    hp = 8 if name == COUPON else PANELS[name]
    height = 43 if name == COUPON else 128.5
    width = WIDTH[hp]
    dx = (width - (hp - 3) * 5.08) / 2
    rows = (3,) if name == COUPON else (3, height - 3)
    return width, height, [(round(x, 3), y) for y in rows for x in (dx, width - dx)]


def study(name, side):
    (path,) = STUDIES.glob(f"{name}-{side}*.svg")
    return read_study(path, WIDTH[PANELS[name]])


def coupon(separator=separate, labels=("FR4", "CU", "AU", "INK")):
    """Two M3 slots on the same pitch as the 8 HP. All dimensions in mm."""
    ink = lettering("MODUL.ARCORE", 20.15, 4.2, 3, 13.4)
    cu, gold = db.Region(), db.Region()

    def patch(x, y, w, h, finish):
        r = region(box(x, y, x + w, y + h))
        if finish in ("CU", "AU"):
            cu.insert(r)
        if finish == "AU":
            gold.insert(r)
        if finish == "INK":
            ink.insert(r)

    for i, label in enumerate(labels):
        x = 2.45 + 9 * i
        patch(x, 7.3, 8.4, 6.6, label)
        ink += lettering(label, x + 4.2, 16.9, 2.7, len(label) * 1.17)
    for j, w in enumerate([0.18, 0.22, 0.28, 0.35, 0.45]):
        y = 20.6 + 4.18 * j
        ink += lettering(f"{w:.2f}", 5.0, y + 0.87, 2.6, 5.08)
    # Left column is a black reference with white keyline.
    ink += region(box(2.45, 7.3, 10.85, 13.9).exterior.buffer(0.12))
    ink += lettering("LINE / GAP     MM", 20.15, 41.45, 2.5, 17)
    front = separator((cu, gold, ink))
    # Calibration bars are exact rectangles, independent of decorative cleanup.
    for j, w in enumerate([0.18, 0.22, 0.28, 0.35, 0.45]):
        for i, keys in enumerate([("Cu",), ("Cu", "Mask"), ("SilkS",)]):
            for bar in range(4):
                x = 11.45 + i * 9
                y = 20.6 + 4.18 * j + (2 * bar - 3.5) * w
                for k in keys:
                    front[k] += region(box(x, y, x + 8.4, y + w))
    # Sample actual critical details at 1:1, including a reverse line field.
    back = {k: db.Region() for k in LAYER_NAMES}
    crops = [
        ("bruitale-14hp", "front", 26, 57, 2, 7, 17.4, 16),
        ("compactor-12hp", "front", 21.6, 63.5, 20.9, 7, 17.4, 16),
        ("bruitale-14hp", "reverse", 9, 45, 2, 24.5, 17.4, 16),
        ("jackhammer-8hp", "reverse", 10, 35, 20.9, 24.5, 17.4, 16),
    ]
    for name, side, x, y, dx, dy, w, h in crops:
        clip = region(box(x, y, x + w, y + h))
        raw = [
            (r & clip).moved(round((dx - x) * U), round((dy - y) * U))
            for r in study(name, side)
        ]
        for k, r in separator(raw).items():
            back[k] += r
    back["SilkS"] += separator(
        (db.Region(), db.Region(), lettering("1 / 1", 20.15, 4.2, 3.4, 7))
    )["SilkS"]
    return front, back


PREAMBLE = """(kicad_pcb (version 20241229) (generator "modul_arcore")
  (general (thickness 1.6))
  (paper "A4")
  (title_block (title "MODUL.ARCORE / {name}") (rev "{revision}")
    (comment 1 "{core} FR4 / {mask_desc} solder mask / ENIG / white legend both faces"))
  (layers (0 "F.Cu" signal) (2 "B.Cu" signal)
    (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen")
    (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user)
    (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
  (setup (stackup
    (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
    (layer "F.Paste" (type "Top Solder Paste"))
    (layer "F.Mask" (type "Top Solder Mask") (color "{mask}") (thickness 0.01))
    (layer "F.Cu" (type "copper") (thickness 0.035))
    (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (color "{core}")
      (epsilon_r 4.5) (loss_tangent 0.02))
    (layer "B.Cu" (type "copper") (thickness 0.035))
    (layer "B.Mask" (type "Bottom Solder Mask") (color "{mask}") (thickness 0.01))
    (layer "B.Paste" (type "Bottom Solder Paste"))
    (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
    (copper_finish "ENIG") (dielectric_constraints no))
    (pad_to_mask_clearance 0))
  (net 0 "")
"""


def make_board(name, folder, faces, fab=AFTER_DARK):
    w, h, slots = dimensions(name, fab)

    def uid(key):
        return uuid.uuid5(uuid.NAMESPACE_URL, f"modul.arcore/{name}/{key}")

    folder.mkdir(parents=True, exist_ok=True)
    file = folder / (name + ".kicad_pcb")
    with file.open("w") as f:
        f.write(
            PREAMBLE.format(
                name=name,
                revision=fab.revision_for(name),
                core=fab.core,
                mask=fab.mask,
                mask_desc=fab.mask.lower(),
            )
        )
        for loop, (x, y, dx, dy) in enumerate(outlines(name, w, h)):
            edge_id = uid("edge" if not loop else f"edge{loop}")
            f.write(
                f"  (gr_rect (start {50 + x:g} {50 + y:g}) (end {50 + x + dx:.3f} {50 + y + dy:.3f}) "
                f'(stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{edge_id}"))\n'
            )
        mw, mh = mount_size(name)
        shape, drill = ("circle", str(mh)) if mw == mh else ("oval", f"oval {mw} {mh}")
        for j, (x, y) in enumerate(slots):
            f.write(f'''  (footprint "MountingSlot" (layer "F.Cu") (uuid "{uid(f"slot{j}")}") (at {50 + x:.3f} {50 + y:.3f})
    (attr board_only exclude_from_pos_files exclude_from_bom)
    (pad "" np_thru_hole {shape} (at 0 0) (size {mw} {mh}) (drill {drill})
      (layers "*.Cu" "*.Mask") (uuid "{uid(f"drill{j}")}")))
''')
        for side, layers in zip("FB", faces):
            for key, points in layers.items():
                layer = side + "." + key
                # Both SVGs are drawn as seen from outside. KiCad uses the top
                # viewpoint for both layers. Flip once about the board centre.
                flip = (
                    db.Trans(db.Trans.M90, round(w * U), 0)
                    if side == "B"
                    else db.Trans()
                )
                points = repair(
                    points.transformed(flip), fab.limits[key], for_plot=True
                )
                layers[key] = points.transformed(flip)
                for j, p in enumerate(points.each_merged()):
                    vertices = list(p.to_simple_polygon().each_point())
                    f.write("  (gr_poly (pts")
                    for i, v in enumerate(vertices):
                        if not i % 6:
                            f.write("\n    ")
                        f.write(f"(xy {50 + v.x / U:.3f} {50 + v.y / U:.3f})")
                    f.write(
                        ")\n    (stroke (width 0) (type default)) (fill solid) "
                        f'(layer "{layer}") (uuid "{uid(f"{layer}/{j}")}"))\n'
                    )
        f.write(")\n")
    pro = file.with_suffix(".kicad_pro")
    rules = {
        "min_clearance": fab.limits["Cu"] / U,
        "min_copper_edge_clearance": 0.5,
        "min_hole_clearance": 0.5,
        "min_silk_clearance": fab.silk_gap / U,
        "min_track_width": fab.limits["Cu"] / U,
        "min_text_thickness": fab.limits["SilkS"] / U,
    }
    data = {
        "board": {"design_settings": {"rules": rules, "meta": {"version": 2}}},
        "meta": {"filename": pro.name, "version": 1},
    }
    pro.write_text(json.dumps(data, indent=2) + "\n")
    return file


def generate(name, directory=ROOT):
    faces = (
        coupon()
        if name == COUPON
        else [separate(study(name, side)) for side in ("front", "reverse")]
    )
    if directory == ROOT and name != COUPON:
        directory = ROOT / "modules"
    return make_board(name, directory / name, faces), faces
