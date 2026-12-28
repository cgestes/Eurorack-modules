# /// script
# requires-python = ">=3.10"
# dependencies = ["shapely>=2", "fonttools", "klayout", "pyclipper"]
# ///
"""Project the Nocturne DIN illustration onto an 8 HP black/ENIG faceplate."""
import math,re,csv,sys,uuid,json
from pathlib import Path
import xml.etree.ElementTree as ET
from fontTools.misc.transform import Transform
from fontTools.svgLib.path import parse_path
from shapely import Point,box,LineString,Polygon
from klayout import db
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent),str(here.parents[3]/'tools')]
from boardkit.artwork import Flatten,region,transform
from boardkit.geometry import offset,repair,defects
from panel_art import drawing,signature,text,stroke,GOLD,WHITE,MASK
from math import radians
from geometry_n import jacks,leds,slots,W,H
U=1000
out=here/'Panel'
out.mkdir(exist_ok=True)
gold,white=db.Region(),db.Region()
class Pen(Flatten):
    def _curveToOne(self,b,c,d):
        a=self.rings[-1][-1]
        for j in range(1,49):
            t=j/48
            self._lineTo(tuple((1-t)**3*A+3*t*(1-t)**2*B+3*t*t*(1-t)*C+t**3*D for A,B,C,D in zip(a,b,c,d)))
def draw(e,m=Transform(),fill=None):
    global gold,white
    for op in re.findall('[a-z]+[(][^)]*[)]',e.get('transform','')):
        if op.startswith('rotate'):m=m.rotate(radians(float(op[7:-1])))
        else:m=transform(m,op)
    fill=e.get('fill',fill)
    if e.tag in ('g','svg'):
        for child in e:draw(child,m,fill)
        return
    if e.tag=='use':
        assert e.get('href')=='#signature'
        return draw(ET.fromstring(''.join(signature())),m)
    color=e.get('stroke') or fill
    a=lambda key:float(e.get(key,0))
    r=db.Region()
    if e.tag=='path':
        pen=Pen(tolerance=.35 if fill and fill!='none' else .003)
        parse_path(e.get('d'),pen)
        lines=[list(map(m.transformPoint,points)) for points in pen.rings]
    elif e.tag=='circle':
        lines=[Point(*m.transformPoint((a('cx'),a('cy')))).buffer(a('r'),quad_segs=48).exterior.coords]
    elif e.tag=='rect':
        lines=[box(a('x'),a('y'),a('x')+a('width'),a('y')+a('height')).exterior.coords]
    else: raise ValueError(e.tag)
    for points in lines:
        if e.get('stroke'):
            shape=LineString(points).buffer(a('stroke-width')/2,quad_segs=6,cap_style='flat' if e.get('stroke-linecap')=='butt' else 'round')
            r+=region(shape)
        elif len(points)>=3:
            r^=region(Polygon(points).buffer(0))
    if color==MASK:
        gold-=r;white-=r
    elif color==GOLD:gold+=r
    elif color==WHITE:white+=r
    else:raise ValueError(color)
def art(s):draw(ET.fromstring(s))
art(''.join(drawing()))
holes=[('rail',x,y,5.,3.25) for x,y in slots]
holes.extend((r,x,y,6.4,6.4) for r,(x,y) in jacks.items())
holes.extend((r,x,y,3.3,3.3) for r,(x,y) in leds.items())
keep=db.Region()
for _,x,y,a,b in holes:
    hole=(Point(x,y) if a==b else LineString([(x-(a-b)/2,y),(x+(a-b)/2,y)])).buffer(b/2,quad_segs=40)
    keep+=region(hole)
cu=region(box(.58,.58,W-.58,H-.58))-offset(keep,610)
white=repair((white-offset(keep,350)).merged(),135)
gold=repair(((gold & offset(cu,-60))-offset(white,185)).merged(),115)
assert (white & offset(keep,205)).is_empty()
assert (gold-cu).is_empty()
assert (gold & offset(white,145)).is_empty()
# Use stable IDs for the panel apertures.
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'nocturne/N1/panel/'+key))
def emit():
    w,h,slug=W,H,'Panel'
    s=[f'''(kicad_pcb (version 20241229) (generator "modul_arcore") (general (thickness 1.6)) (paper "A4")
    (title_block (title "NOCTURNE / MODUL.ARCORE / 8HP") (rev "N1.0") (comment 1 "Black mask / ENIG / white legend. Fit not bench verified."))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
    (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")''']
    s.append(f'(gr_rect (start 50 50) (end {50+w} {50+h}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))')
    for i,(name,x,y,a,b) in enumerate(holes):
        shape='circle' if a==b else 'oval';drill=str(a) if a==b else f'oval {a} {b}'
        s.append(f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{uid(name+str(i))}") (at {50+x} {50+y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {a} {b}) (drill {drill}) (layers "*.Cu" "*.Mask")))')
    for layer,r in [('F.Cu',cu),('F.Mask',gold),('F.SilkS',white)]:
        for n,poly in enumerate(r.each_merged()):
            pts=' '.join(f'(xy {50+q.x/U:.3f} {50+q.y/U:.3f})' for q in poly.to_simple_polygon().each_point())
            s.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uid(layer+str(n))}"))')
    (out/(slug+'.kicad_pcb')).write_text('\n'.join(s)+')\n')
    pro={'meta':{'filename':slug+'.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.153,'min_copper_edge_clearance':.5,'min_hole_clearance':.5,'min_silk_clearance':.15,'min_track_width':.153,'min_text_thickness':.15},'meta':{'version':2}}}}
    (out/(slug+'.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')

emit()
