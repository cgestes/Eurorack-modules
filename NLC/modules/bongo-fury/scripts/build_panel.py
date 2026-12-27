"""Manufacturable artwork, holes and browser preview from the same geometry.

Typography and geometry helpers are vendored from the user's Blanks de dingue.
Black solder mask / ENIG accents / white DIN lettering; no printed fake copper.
"""
from pathlib import Path
import json
import math
import sys
import uuid
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
from artwork import lettering, region, U
from geometry import offset, repair, defects
from klayout import db
from shapely import Point, LineString, box
from shapely.ops import unary_union
import cairosvg
from design import *

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from panel_illustrations import embellish, tagline
GOLD='#f2c168';WHITE='#f7f5eb';BLACK='#101112'

def path(r):
    chunks=[]
    for p in r.each_merged():
        for pts in [list(p.each_point_hull())]+[list(p.each_point_hole(i)) for i in range(p.holes())]:
            chunks.append('M'+' L'.join(f'{v.x/U:g},{v.y/U:g}' for v in pts)+' Z')
    return ' '.join(chunks)

def curve(x,y,w=.23): return region(LineString(list(zip(x,y))).buffer(w/2,quad_segs=5))

def artwork():
    gold,white=db.Region(),db.Region()
    white+=lettering('BONGO FURY',WIDTH/2,9.2,4.8,27)
    gold+=tagline('HIT / RING / REPEAT',WIDTH/2,12.5,WIDTH-4)
    for i,(py,jy) in enumerate(zip(POT_Y,JACK_Y),1):
        for label,x in zip(('ENV','FREQ'),POT_X):
            white+=lettering(label,x,py-7.9,2.1,4.0 if label=='ENV' else 5.2,gap=.18)
            # Tick marks outline the performance range without filling the panel.
            for a in range(135,406,30):
                t=math.radians(a)
                r1,r2=6.9,7.6
                gold+=curve([x+r1*math.cos(t),x+r2*math.cos(t)],[py+r1*math.sin(t),py+r2*math.sin(t)],.24)
        gold+=lettering(f'{i:02}',20.15,py+.85,3.8,4.0)
        for label,x in zip(('TRIG','CV','OUT'),JACK_X):
            white+=lettering(label,x,jy-5.8,2.1,5.0 if label=='TRIG' else 3.0 if label=='CV' else 4.1,gap=.18)
        gold+=region(Point(LED_X,jy).buffer(3.35).difference(Point(LED_X,jy).buffer(3.09)))
        # Output jacks carry a gold frame; all input labels remain white.
        gold+=region(box(JACK_X[2]-4.8,jy-4.8,JACK_X[2]+4.8,jy+4.8).boundary.buffer(.13))
    white+=lettering('NLC',3.5,121.35,2.2,4)
    white+=lettering('MODUL.ARCORE',21.0,121.35,3.4,18.3,gap=.20)
    for y in (119.15,120.1,121.05):gold+=region(Point(9.8,y).buffer(.25))
    # Keep every graphic clear of routed panel edges and apertures.
    keep=box(.6,.6,WIDTH-.6,HEIGHT-.6)
    holes_geo=[]
    for _,x,y,w,h in holes():
        holes_geo.append(LineString([(x-(w-h)/2,y),(x+(w-h)/2,y)]).buffer(h/2+.55,quad_segs=48))
    allowed=region(keep.difference(unary_union(holes_geo)))
    white=repair(white & allowed,150)
    gold=repair((gold & allowed)-offset(white,200),150)
    controls=[]
    for i,(py,jy) in enumerate(zip(POT_Y,JACK_Y),1):
        controls += [dict(kind='pot',x=x,y=py,hole=7.5) for x in POT_X]
        controls += [dict(kind='jack',x=x,y=jy,hole=6.4) for x in JACK_X]
        controls += [dict(kind='led',x=LED_X,y=jy,hole=5.2)]
    return embellish(dict(slug='bongo-fury',width=WIDTH,controls=controls),gold,white,allowed)

def hole_svg(fill):
    return ''.join(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}"/>' for _,x,y,w,h in holes())

def hardware_svg():
    out=[]
    for py in POT_Y:
        for x in POT_X:
            out.append(f'<g class="knob" transform="translate({x} {py})"><circle r="6.25" fill="#020303" stroke="#595958" stroke-width=".22"/><circle r="5.4" fill="url(#knob)"/><path d="M0,-4.75 L0,-2.0" stroke="{WHITE}" stroke-width=".43" stroke-linecap="round"/></g>')
    for jy in JACK_Y:
        for x in JACK_X:
            pts=' '.join(f'{x+4.35*math.cos(a*math.pi/3)},{jy+4.35*math.sin(a*math.pi/3)}' for a in range(6))
            out.append(f'<polygon points="{pts}" fill="url(#metal)" stroke="#4a4b4a" stroke-width=".15"/><circle cx="{x}" cy="{jy}" r="2.95" fill="#151818" stroke="#d7d9d4" stroke-width=".45"/><circle cx="{x}" cy="{jy}" r="1.9" fill="#020303"/>')
        out.append(f'<circle cx="{LED_X}" cy="{jy}" r="2.5" fill="#622519" stroke="#dc6b37" stroke-width=".15"/><circle cx="{LED_X-.7}" cy="{jy-.7}" r=".65" fill="#ffb98a" opacity=".55"/>')
    return ''.join(out)

def preview_svg(cu,gold,white,hardware=True,technical=False):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}mm" height="{HEIGHT}mm" viewBox="0 0 {WIDTH} {HEIGHT}">
    <defs><radialGradient id="knob"><stop stop-color="#363a39"/><stop offset=".8" stop-color="#151818"/><stop offset="1" stop-color="#292e2d"/></radialGradient><linearGradient id="metal" x2="1" y2="1"><stop stop-color="#e1e2db"/><stop offset=".45" stop-color="#777f7b"/><stop offset=".6" stop-color="#e6e8df"/><stop offset="1" stop-color="#888e88"/></linearGradient></defs>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="{BLACK}"/>
    <path d="{path(cu)}" fill="#191b1c" fill-rule="evenodd"/>
    <path d="{path(gold)}" fill="{GOLD}" fill-rule="evenodd"/>
    <path d="{path(white)}" fill="{WHITE}" fill-rule="evenodd"/>
    {hole_svg('#e8e5dc')}
    <g id="hardware">{hardware_svg() if hardware else ''}</g>
    </svg>'''

def kicad(cu,gold,white):
    out=ROOT/'panel';out.mkdir(exist_ok=True)
    def id(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/bongo-fury/panel/'+key))
    s=['''(kicad_pcb (version 20241229) (generator "bongo_fury_panel") (general (thickness 1.6)) (paper "A4")
      (title_block (title "BONGO FURY / MODUL.ARCORE / 8HP") (rev "A0 prototype") (comment 1 "Black mask / ENIG / white legend. Prototype fit not yet verified."))
      (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
      (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")''']
    s.append(f'(gr_rect (start 50 50) (end {50+WIDTH} {50+HEIGHT}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{id("edge")}"))')
    for i,(name,x,y,w,h) in enumerate(holes()):
        shape='circle' if w==h else 'oval';drill=str(w) if w==h else f'oval {w} {h}'
        s.append(f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{id(name+str(i))}") (at {50+x} {50+y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {w} {h}) (drill {drill}) (layers "*.Cu" "*.Mask")))')
    backside=lettering('MODUL.ARCORE / BONGO FURY',20.15,15,2.0,32)
    backside+=lettering('NLC CIRCUIT / A0 PROTOTYPE',20.15,18,1.8,30)
    backside=repair(backside,150).transformed(db.Trans(db.Trans.M90,round(WIDTH*U),0))
    for layer,r in [('F.Cu',cu),('F.Mask',gold),('F.SilkS',white),('B.SilkS',backside)]:
        for n,p in enumerate(r.each_merged()):
            points=' '.join(f'(xy {50+v.x/U:.3f} {50+v.y/U:.3f})' for v in p.to_simple_polygon().each_point())
            s.append(f'(gr_poly (pts {points}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{id(layer+str(n))}"))')
    s.append(')')
    (out/'bongo-fury-panel.kicad_pcb').write_text('\n'.join(s)+'\n')
    pro={'meta':{'filename':'bongo-fury-panel.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.153,'min_copper_edge_clearance':.5,'min_hole_clearance':.5,'min_silk_clearance':.15,'min_track_width':.153,'min_text_thickness':.15},'meta':{'version':2}}}}
    (out/'bongo-fury-panel.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')

def main():
    cu,gold,white=artwork()
    kicad(cu,gold,white)
    for name,hw in [('panel-assembled',True),('panel-bare',False)]:
        svg=preview_svg(cu,gold,white,hw)
        (ROOT/'preview'/f'{name}.svg').write_text(svg)
        cairosvg.svg2png(bytestring=svg.encode(),write_to=str(ROOT/'preview'/f'{name}.png'),output_width=564,output_height=1799)
    check={'size_mm':[WIDTH,HEIGHT],'apertures':[{'name':n,'center_mm':[x,y],'size_mm':[w,h]} for n,x,y,w,h in holes()], 'copper_defects_153um':defects(cu,153).count(),'mask_defects_150um':defects(gold,150).count(),'silk_defects_150um':defects(white,150).count(),'mask_without_copper_area_mm2':(gold-cu).area()/1e6,'silk_mask_clearance_150um':white.separation_check(gold,150).count()}
    check['front_credit']='NLC'
    (ROOT/'validation'/'panel-geometry.json').write_text(json.dumps(check,indent=2)+'\n')
    print({k:v for k,v in check.items() if k!='apertures'})

if __name__=='__main__':main()
