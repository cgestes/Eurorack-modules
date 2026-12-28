# /// script
# requires-python = ">=3.10"
# dependencies = ["shapely>=2", "fonttools", "klayout", "pyclipper"]
# ///
"""Project the Tapage DIN illustration onto a 10 HP black/ENIG faceplate."""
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
W,H,U=50.5,128.5,1000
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
art(''.join(drawing(True)))
byref={r['Feature']:(float(r['Centre X mm']),float(r['Centre Y mm'])) for r in csv.DictReader(open(here/'Centres.csv'))}
holes=[('rail',x,y,5.,3.25) for x in (7.5,43.06) for y in (3.,125.5)]
for key,(x,y) in byref.items():
    if key.startswith('SW'):diam=9.5 if key=='SW109' else 6.1
    elif key.startswith('D'):diam=1.5
    elif key.startswith('J') and int(key[1:])>=110:diam=6.4
    else:continue
    holes.append((key,x,y,diam,diam))
assert len(holes)==33
for i,(word,width) in enumerate(zip(['BEAT','BAR','PTN','RAMP'],[5.38,4.05,4.01,5.84])):
    x,y=byref[f'SW{101+i}']
    art(text(word,x,y-4.9,2,width,gap=.18))
    art(text('4' if i in (0,3) else '2',x+1.05,y+4.9,2,1.3,GOLD))
    if i<2:
        gold+=region(box(x-1.8,y+4.75,x-.1,y+5.05))
        for dy in (4.11,5.69):gold+=region(Point(x-.95,y+dy).buffer(.215))
    else:art(stroke(f'M{x-1.58} {y+4.25}l1.3 1.3 M{x-1.58} {y+5.55}l1.3 -1.3',.31))
art(text('OUT',6.65,82.35,2,4.2,gap=.18))
white+=region(Polygon([(4.7,57.95),(4.7,60.45),(6.67,59.2)]).union(box(7.13,58.39,8.7,60.01)))
for y in [59.3,82.2]:white+=region(box(42.72,y-.18,44.98,y+.18))
white+=region(box(43.67,58.2,44.03,60.4))
for i,n in enumerate(['CLK A','CLK B','CLK C','RUN','RESET','CLK D','CLK E','CLK F','BAR','PTN']):
    x,y=byref[f'J{110+i}']
    art(text(n,x+1,y-6.8,1.74,6 if len(n)>3 else 3.85,gap=.21,space=.55))
window=box(8.05,12.95,42.45,40.35).buffer(.8,quad_segs=30)
gold+=region(window.buffer(1.05).difference(window.buffer(.78)))
keep=region(window)
for _,x,y,a,b in holes:
    hole=(Point(x,y) if a==b else LineString([(x-(a-b)/2,y),(x+(a-b)/2,y)])).buffer(b/2,quad_segs=40)
    keep+=region(hole)
cu=region(box(.58,.58,W-.58,H-.58))-offset(keep,610)
white=repair((white-offset(keep,350)).merged(),135)
gold=repair(((gold & offset(cu,-60))-offset(white,185)).merged(),115)
assert (white & offset(keep,205)).is_empty()
assert (gold-cu).is_empty()
assert (gold & offset(white,145)).is_empty()
# Preserve existing panel object IDs across the change of name.
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'mesure/M2/panel/'+key))
def emit():
    w,h,slug=W,H,'Panel'
    s=[f'''(kicad_pcb (version 20241229) (generator "modul_arcore") (general (thickness 1.6)) (paper "A4")
    (title_block (title "TAPAGE / MODUL.ARCORE / 10HP") (rev "M2.0") (comment 1 "Black mask / ENIG / white legend. Fit not bench verified."))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
    (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")''']
    s.append(f'(gr_rect (start 50 50) (end {50+w} {50+h}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))')
    for i,(name,x,y,a,b) in enumerate(holes):
        shape='circle' if a==b else 'oval';drill=str(a) if a==b else f'oval {a} {b}'
        s.append(f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{uid(name+str(i))}") (at {50+x} {50+y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {a} {b}) (drill {drill}) (layers "*.Cu" "*.Mask")))')
    ring=list(window.exterior.coords)
    for i,((x,y),(a,b)) in enumerate(zip(ring,ring[1:])):
        s.append(f'(gr_line (start {x+50:.5f} {y+50:.5f})(end {a+50:.5f} {b+50:.5f})(stroke(width .05)(type default))(layer "Edge.Cuts")(uuid "{uid("window"+str(i))}"))')
    for layer,r in [('F.Cu',cu),('F.Mask',gold),('F.SilkS',white)]:
        for n,poly in enumerate(r.each_merged()):
            pts=' '.join(f'(xy {50+q.x/U:.3f} {50+q.y/U:.3f})' for q in poly.to_simple_polygon().each_point())
            s.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uid(layer+str(n))}"))')
    (out/(slug+'.kicad_pcb')).write_text('\n'.join(s)+')\n')
    pro={'meta':{'filename':slug+'.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.153,'min_copper_edge_clearance':.5,'min_hole_clearance':.5,'min_silk_clearance':.15,'min_track_width':.153,'min_text_thickness':.15},'meta':{'version':2}}}}
    (out/(slug+'.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')

emit()
