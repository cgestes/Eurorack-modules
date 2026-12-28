"""Artwork for conventional black solder mask and ENIG on both sides."""

from klayout import db

from boards import COUPON, JLCPCB, PANELS, RELIEF, coupon, dimensions, study
from sizes import DESIGNS, FRAME, ROOT, STRIPS

from boardkit.artwork import U, lettering, read_study
from boardkit.geometry import clean, offset


def hatch(field):
    """45 degree openings, 0.22 mm wide on a 0.64 mm normal pitch."""
    stripes = db.Region()
    box = field.bbox()
    if field.is_empty():
        return stripes
    x0, x1 = box.left - 10, box.right + 10
    for i in range((x0 + box.bottom) // 905 - 1, (x1 + box.top) // 905 + 1):
        a = i * 905
        stripes.insert(
            db.Polygon(
                [
                    db.Point(x, y - x)
                    for x, y in ((x0, a), (x1, a), (x1, a + 311), (x0, a + 311))
                ]
            )
        )
    return field & stripes


def separate_black(paint, fab=JLCPCB):
    """J1 screens broad copper fills. J3 exposes only the drawn gold."""
    metal, exposed, white = paint
    silk = clean(white, 134, 140, JLCPCB.limits["SilkS"])
    # Find fills wide enough to take a stripe. Retain the artist's solid outlines.
    if fab == RELIEF:
        image = exposed
    else:
        field = offset(offset(metal - exposed, -310), 316) & metal
        image = (metal - field) | exposed | hatch(field)
    for keepout in (210, 240, 280, 320):
        mask = clean(image - offset(silk, keepout), 158, 162, JLCPCB.limits["Mask"])
        if mask.separation_check(silk, JLCPCB.silk_gap + 2).is_empty():
            break
    else:
        raise ValueError("Cannot keep white ink clear of gold")
    # A copper border under black mask protects the printed gold silhouette
    # from small registration shifts and leaves a relief in the shadow areas.
    cu = clean(metal | offset(mask, 110), 160, 160, JLCPCB.limits["Cu"])
    return {"Cu": cu, "Mask": mask, "SilkS": silk}


def _artwork(name, fab):
    if name == COUPON:
        # One shared sample shows both processes side by side on the second swatch.
        front, back = coupon(separate_black, ("MASK", "CU", "AU", "INK"))
        swatch = db.Region(db.Box(11000, 6900, 20000, 14200))
        right = db.Region(db.Box(15650, 6900, 20000, 14200))
        half = clean(front["Mask"] & right, 158, 162, JLCPCB.limits["Mask"])
        front["Mask"] = (front["Mask"] - swatch) | half
        return front, back
    if name in PANELS:
        return [separate_black(study(name, side), fab) for side in ("front", "reverse")]

    # Reuse the approved SVGs, including both sides of each individual strip.
    folder = ROOT / FRAME if name in STRIPS else ROOT / "modules" / name
    width = DESIGNS[name][3]
    dx = round((dimensions(name, JLCPCB)[0] - width) * U / 2)
    result = []
    for side in ("front", "reverse"):
        svg = folder / f"{name}-{side}.svg"
        scale = 0.92 if name == "pulse-1hp" else 0.98 if name in STRIPS else 1
        raw = read_study(svg, width, scale_x=scale)
        if name == "pulse-1hp" and side == "reverse":
            # Retain the thin nested ellipses after fitting the narrower board.
            raw = (offset(raw[0], 12), raw[1], raw[2])
        result.append(separate_black([r.moved(dx, 0) for r in raw], fab))
    return result


def wordmark_site(name, side):
    """Centre, baseline, DIN size and label width, in mm."""
    x = dimensions(name, JLCPCB)[0] / 2
    if name == COUPON:
        return (x, 4.2, 3, 13.4) if side == "F" else None
    if name in DESIGNS and DESIGNS[name][0] < 3:
        return None
    if name == "washer-3hp":
        return x, 121.95, 2.8, 12.1
    y, size = (121.94, 3.55) if name in PANELS else (121.95, 3.45)
    return x, y, size, 16.5 if side == "F" else 13.6


def faces_for(name, fab):
    # Process the signature independently. Reflowing text before the global
    # polygon cleanup can also change distant wave crossings.
    faces = _artwork(name, fab)
    for side, face in zip("FB", faces):
        site = wordmark_site(name, side)
        if not site:
            continue
        x, y, size, width = site
        mark = lettering("MODUL.ARCORE", *site, gap=0.22)
        empty = db.Region()
        ink = (empty, empty, mark) if side == "F" else (mark, empty, empty)
        layers = separate_black(ink, fab)
        zone = db.Region(
            db.Box(
                round((x - width / 2 - 0.25) * U),
                round((y - size * 0.75 - 0.2) * U),
                round((x + width / 2 + 0.25) * U),
                round((y + 0.25) * U),
            )
        )
        for layer, r in layers.items():
            if not r.is_empty():
                face[layer] = face[layer].not_interacting(zone) + r
    return faces
