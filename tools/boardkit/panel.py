"""What every MODUL.ARCORE front shares: rack mounts, holes, signature and SVG face."""

import json
import uuid

from klayout import db
from shapely import LineString, Point

from .artwork import BLACK, GOLD, U, WHITE, lettering, region
from .geometry import repair


def rack_mounts(hp, width):
    """One screw per rail below 8 HP. Preserve the fixed grid on even widths."""
    if hp < 8:
        # Lower of the two middle grid points on even widths (x = 7.5 at 4 HP).
        columns = (round(2.42 + ((hp - 1) // 2) * 5.08, 2),)
    else:
        columns = (7.45, width - 7.45)
    # A horizontal slot would run off the edge on the narrowest panels.
    a, b = (3.4, 3.4) if hp <= 2 else (5, 3.25)
    return [('rail', x, y, a, b) for y in (3, 125.5) for x in columns]


def holes(d):
    out=rack_mounts(d['hp'],d['width'])
    return out+[(c['ref'],c['x'],c['y'],c['hole'],c['hole']) for c in d['controls']]


def family_mark(width):
    """Full Blanks de dingue front signature, from blanks/signals.py and jlcpcb_fab.py."""
    c=width/2
    text=lettering('MODUL.ARCORE',c,121.95,3.45,16.5,gap=.22)
    accent=db.Region()
    for y in (119.45,120.8,122.15):
        accent+=region(Point(c-10.35,y).buffer(.49))
    x=c+9.55
    pad=Point(x+3.3,119.54)
    trace=LineString([(x,121.1),(x+1.75,121.1),(x+3.3,119.54)]).buffer(.135)
    accent+=region((trace|pad.buffer(.615))-pad.buffer(.345))
    return text,accent


def path(r):
    chunks=[]
    for p in r.each_merged():
        for pts in [list(p.each_point_hull())]+[list(p.each_point_hole(i)) for i in range(p.holes())]:
            chunks.append('M'+' L'.join(f'{v.x/U:g},{v.y/U:g}' for v in pts)+' Z')
    return ' '.join(chunks)


def face_svg(d,cu,gold,white):
    w,h=d['width'],d['height']
    hs=''.join(f'<rect x="{x-a/2}" y="{y-b/2}" width="{a}" height="{b}" rx="{b/2}" fill="#e8e5dc"/>' for _,x,y,a,b in holes(d))
    return f'''<rect width="{w}" height="{h}" fill="{BLACK}"/><path d="{path(cu)}" fill="#191b1c" fill-rule="evenodd"/><path d="{path(gold)}" fill="{GOLD}" fill-rule="evenodd"/><path d="{path(white)}" fill="{WHITE}" fill-rule="evenodd"/>{hs}'''


def write_board(d,cu,gold,white,rear,out,revision='A0 prototype'):
    """Write the KiCad board and project of one front. rear is the back legend, seen from the back."""
    slug=d['slug'];w,h=d['width'],d['height']
    def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/'+slug+'/panel/'+key))
    s=[f'''(kicad_pcb (version 20241229) (generator "modul_arcore") (general (thickness 1.6)) (paper "A4")
    (title_block (title "{d['name']} / MODUL.ARCORE / {d['hp']}HP") (rev "{revision}") (comment 1 "Black mask / ENIG / white legend. Fit not bench verified."))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
    (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")''']
    s.append(f'(gr_rect (start 50 50) (end {50+w} {50+h}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))')
    for i,(name,x,y,a,b) in enumerate(holes(d)):
        shape='circle' if a==b else 'oval';drill=str(a) if a==b else f'oval {a} {b}'
        s.append(f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{uid(name+str(i))}") (at {50+x} {50+y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {a} {b}) (drill {drill}) (layers "*.Cu" "*.Mask")))')
    back=repair(rear,150).transformed(db.Trans(db.Trans.M90,round(w*U),0))
    for layer,r in [('F.Cu',cu),('F.Mask',gold),('F.SilkS',white),('B.SilkS',back)]:
        for n,poly in enumerate(r.each_merged()):
            pts=' '.join(f'(xy {50+q.x/U:.3f} {50+q.y/U:.3f})' for q in poly.to_simple_polygon().each_point())
            s.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uid(layer+str(n))}"))')
    (out/(slug+'-panel.kicad_pcb')).write_text('\n'.join(s)+')\n')
    pro={'meta':{'filename':slug+'-panel.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.153,'min_copper_edge_clearance':.5,'min_hole_clearance':.5,'min_silk_clearance':.15,'min_track_width':.153,'min_text_thickness':.15},'meta':{'version':2}}}}
    (out/(slug+'-panel.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')
