"""Production vector version of the 12 HP cap study. All dimensions in mm."""

import sys, math, json, uuid
from pathlib import Path

sys.path.insert(0, "lib")
from artwork import lettering, region, U
from geometry import offset, repair, defects, clean
from klayout import db
from shapely import Point, LineString, box
from shapely.ops import unary_union
import cairosvg

w, h = 60.6, 128.5
c = w / 2
name = "Rastouille-J-Face"
out = Path(name)
rails = [("rail", x, y, 5, 3.25) for y in (3, 125.5) for x in (7.5, 53.22)]
fixings = [("mount", x, y, 2.5, 2.5) for y in (37.75, 70.25) for x in (14.05, 46.55)]
jacks = [("jack", x, 101, 6.4, 6.4) for x in (11.3, 49.3)]
holes = rails + fixings + jacks
bore = ("stick", c, 54, 41, 41)


# The standard family signature and panel stack are shared with NLC/scripts/panel.py.
def family_mark(width):
    """Full Blanks de dingue front signature, from blanks/signals.py and jlcpcb_fab.py."""
    c = width / 2
    text = lettering("MODUL.ARCORE", c, 121.95, 3.45, 16.5, gap=0.22)
    accent = db.Region()
    for y in (119.45, 120.8, 122.15):
        accent += region(Point(c - 10.35, y).buffer(0.49))
    x = c + 9.55
    pad = Point(x + 3.3, 119.54)
    trace = LineString([(x, 121.1), (x + 1.75, 121.1), (x + 3.3, 119.54)]).buffer(0.135)
    accent += region((trace | pad.buffer(0.615)) - pad.buffer(0.345))
    return text, accent


def path(r):
    chunks = []
    for p in r.each_merged():
        for pts in [list(p.each_point_hull())] + [
            list(p.each_point_hole(i)) for i in range(p.holes())
        ]:
            chunks.append("M" + " L".join(f"{v.x / U:g},{v.y / U:g}" for v in pts) + " Z")
    return " ".join(chunks)


def layers():
    white, gold = family_mark(w)
    white += lettering("RASTOUILLE J", c, 9.2, 4.8, 25.2, gap=0.32)
    gold += lettering("PASSIVE / J6", c, 12.7, 2.65, 14.2, gap=0.2)
    for i, (_, x, y, _, _) in enumerate(jacks):
        white += lettering("CV " + str(5 + i), x, 112.2, 3.25, 5.9, gap=0.20)
        gold += region(Point(x, y).buffer(6.32, quad_segs=60).boundary.buffer(0.14))
    for label, x, y in [("X-", 2.85, 55), ("X+", w - 2.85, 55), ("Y+", c, 22), ("Y-", c, 88)]:
        gold += lettering(label, x, y, 2.65, 2.85, gap=0.24)
    for j in range(13):
        d = 26 + j * 0.60
        for ix in [-1, 1]:
            for iy in [-1, 1]:

                def point(t):
                    a, b, e = (1 - t) ** 2, 2 * t * (1 - t), t * t
                    return (
                        c + ix * (a * 3.4 + b * (d - 7) + e * (c - 3.1)),
                        54 + iy * (a * d + b * (d + 1.5) + e * (9 + j * 1.22)),
                    )

                gold += region(
                    LineString([point(i / 80) for i in range(81)]).buffer(0.12, quad_segs=6)
                )
    # Ten distinct, intersecting ellipses. Resolve the narrow etched wedges
    # at their crossings before adding the frame clearance.
    rose = db.Region()
    for k in range(10):
        a = k * math.pi / 10

        def xy(i):
            t = i * math.pi / 100
            x, y = 10 * math.cos(t), 3 * math.sin(t)
            return c + math.cos(a) * x - math.sin(a) * y, 101 + math.sin(a) * x + math.cos(a) * y

        rose += region(LineString([xy(i) for i in range(201)]).buffer(0.125, quad_segs=8))
    gold += clean(rose, 165, 180, 150)
    white = repair(white, 150, True)
    gold = repair(gold, 150, True)
    # Continuous backing behind nearby parallel mask windows. Inset from all edges.
    copper = clean(offset(gold, 155), 190, 200, 160)
    copper = repair(copper, 156, True)
    assert (gold - copper).is_empty()
    assert (offset(white, 180) & gold).is_empty()
    rear = lettering("RASTOUILLE J", c, 9.2, 3, 18, gap=0.24)
    rear += lettering("J1.0 / 12 HP", c, 13, 2.7, 15, gap=0.24)
    rear += lettering("CORE R1 = 68R", c, 17, 2.5, 15, gap=0.22)
    rear = repair(rear, 150, True)
    forbidden = unary_union(
        [
            LineString([(x - (a - b) / 2, y), (x + (a - b) / 2, y)]).buffer(
                b / 2 + 0.5, quad_segs=96
            )
            for _, x, y, a, b in holes + [bore]
        ]
    )
    ok = region(box(0.5, 0.5, w - 0.5, h - 0.5) - forbidden)
    for film in (white, gold, copper, rear):
        assert (film - ok).is_empty(), (film - ok).bbox()
    return copper, gold, white, rear


def kicad(cu, gold, white, rear, *, out=out, w=w, holes=holes, windows=None,
          title="Rastouille J", hp=12, revision="J1.0"):
    """Write the family panel. J has a circular bore, S7.5 has rectangular windows."""
    out.mkdir(exist_ok=True)
    d = dict(name=title, hp=hp)
    slug = out.name

    def uid(key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "modul.arcore/" + slug + "/panel/" + key))

    s = [
        f'''(kicad_pcb (version 20241229) (generator "modul_arcore") (general (thickness 1.6)) (paper "A4")
    (title_block (title "{d["name"]} / MODUL.ARCORE / {d["hp"]}HP") (rev "{revision}") (comment 1 "Black mask / ENIG / white legend. Fit not bench verified."))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
    (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")'''
    ]
    s.append(
        f'(gr_rect (start 50 50) (end {50 + w} {50 + h}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))'
    )
    if windows is None:
        s.append(
            f'(gr_circle (center 80.3 104) (end 100.8 104) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("bore")}"))'
        )
    else:
        for ref, x, y, a, b in windows:
            s.append(
                f'(gr_rect (start {50+x-a/2:.4f} {50+y-b/2:.4f}) (end {50+x+a/2:.4f} {50+y+b/2:.4f}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid(ref)}"))'
            )
    for i, (name, x, y, a, b) in enumerate(holes):
        shape = "circle" if a == b else "oval"
        drill = str(a) if a == b else f"oval {a} {b}"
        s.append(
            f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{uid(name + str(i))}") (at {50 + x} {50 + y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {a} {b}) (drill {drill}) (layers "*.Cu" "*.Mask")))'
        )
    back = rear
    back = repair(back, 150).transformed(db.Trans(db.Trans.M90, round(w * U), 0))
    for layer, r in [("F.Cu", cu), ("F.Mask", gold), ("F.SilkS", white), ("B.SilkS", back)]:
        for n, poly in enumerate(r.each_merged()):
            pts = " ".join(
                f"(xy {50 + q.x / U:.3f} {50 + q.y / U:.3f})"
                for q in poly.to_simple_polygon().each_point()
            )
            s.append(
                f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uid(layer + str(n))}"))'
            )
    (out / (slug + ".kicad_pcb")).write_text("\n".join(s) + ")\n")
    pro = {
        "meta": {"filename": slug + ".kicad_pro", "version": 1},
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.153,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.5,
                    "min_silk_clearance": 0.15,
                    "min_track_width": 0.153,
                    "min_text_thickness": 0.15,
                },
                "meta": {"version": 2},
            }
        },
    }
    (out / (slug + ".kicad_pro")).write_text(json.dumps(pro, indent=2) + "\n")


def plot(cu, gold, white, rear):
    hs = "".join(
        f'<rect x="{x - a / 2}" y="{y - b / 2}" width="{a}" height="{b}" rx="{b / 2}" fill="#e8e5dc"/>'
        for _, x, y, a, b in holes + [bore]
    )
    raw = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#101112"/><path d="{path(cu)}" fill="#191b1c" fill-rule="evenodd"/><path d="{path(gold)}" fill="#f2c168" fill-rule="evenodd"/><path d="{path(white)}" fill="#f7f5eb" fill-rule="evenodd"/>{hs}</svg>'''
    Path("review/Face.svg").write_text(raw)
    cairosvg.svg2png(bytestring=raw.encode(), output_width=462, write_to="review/Face.png")


if __name__ == "__main__":
    films = layers()
    kicad(*films)
    plot(*films)
