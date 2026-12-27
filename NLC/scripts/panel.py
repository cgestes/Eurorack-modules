"""Blanks de dingue-derived DIN / black / exposed ENIG panel family."""
from pathlib import Path
import json, math, sys, uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'modules/bongo-fury/scripts'))
import build_panel as base
from artwork import lettering,region,U
from geometry import offset,repair,defects
from klayout import db
from shapely import Point,LineString,box
from shapely.ops import unary_union
import cairosvg
from panel_illustrations import embellish,jack_outline,label_boxes,TITLES,MOTIFS,NATURAL_TAGLINES,tagline,natural_tagline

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

def nlc_mark(width,compact=False):
    """White lettering and three exposed-gold dots in panel coordinates (mm)."""
    text=lettering('MODUL.ARCORE',12.25 if compact else width/2+1,121.35,
                   2.3 if compact else 3.4,12.9 if compact else 18.3,gap=.20)
    dots=db.Region()
    for y in (119.15,120.1,121.05):
        dots+=region(Point(4.9 if compact else width/2-10.35,y).buffer(.25))
    return text,dots

def artwork(d):
    w,h=d['width'],d['height'];gold,white,outlines=db.Region(),db.Region(),db.Region()
    if d['slug']=='valmorification':
        white+=lettering('VALMORI',w/2,8.7,2.7,w-4)
        white+=lettering('FICATION',w/2,11.8,2.7,w-4)
    else:
        if d['slug']=='divide-and-conquer':white+=lettering(d['name'],w/2,9.2,4.2,33.5)
        else:
            white+=lettering(d['name'],w/2,7.6 if d['slug']=='bindubba' else 9.2,
                             4 if d['hp']==4 else 4.8,
                             min(w-4 if d['hp']==4 else w-10,len(d['name'])*2.65))
        subtitle=TITLES[d['slug']][1]
        if subtitle:
            draw=natural_tagline if d['slug'] in NATURAL_TAGLINES else tagline
            gold+=draw(subtitle,w/2,10.2 if d['slug']=='bindubba' else 12.5,w-4)
    for c in d['controls']:
        x,y,k,label=c['x'],c['y'],c['kind'],c['label']
        if k=='pot':
            white+=lettering(label,x+c.get('label_dx',0),y+c.get('label_dy',-(7.8 if d['hp']==4 else 8.3)),1.9 if d['hp']==4 else 2.1,c.get('label_width',min(15,max(3,len(label)*1.12))),gap=c.get('label_gap',.18))
            for a in range(135,406,30):
                t=math.radians(a);r1,r2=(5.65,6.35) if d['hp']==4 else (7,7.7)
                gold+=base.curve([x+r1*math.cos(t),x+r2*math.cos(t)],[y+r1*math.sin(t),y+r2*math.sin(t)],.24)
        elif k=='switch':
            if 'up_label' in c:
                # Spatial legends describe lever position, not terminal position.
                if d['slug']=='choral-generator':
                    white+=lettering(c['up_label'],x+6.6,y-3.1,2.5,2)
                    white+=lettering(c['down_label'],x+6.6,y+3.1,2.5,2)
                else:
                    if label and label not in (c['up_label'],c['down_label']):
                        white+=lettering(label,x,y-8,2.1,min(12,max(5,len(label)*1.1)),gap=.18)
                    white+=lettering(c['up_label'],x+7.1,y-3.1,1.9,4.6,gap=.18)
                    white+=lettering(c['down_label'],x+7.1,y+3.1,1.9,4.6,gap=.18)
            else:white+=lettering(label,x,y-8,2.1,min(12,max(5,len(label)*1.1)),gap=.18)
            gold+=base.curve([x-5,x-5],[y-2,y+2],.24)
            gold+=base.curve([x+5,x+5],[y-2,y+2],.24)
        elif k=='jack':
            ly=y-5.8;lw=min(10,max(2,len(label)*1.1));size=2.1
            if d['slug']=='hypster' and c.get('output'):
                if y==99:ly=86;lw=1.6;size=2.7
                else:
                    white+=lettering('-',x-5.6,y+.8,2.3,1.8);label=''
            if d['slug']=='triple-sloth' and not c.get('output'):label='CV';lw=3.0
            if d['slug']=='choral-generator':
                if label!='OUT ALL':
                    # Row numbers and a single column header keep the 12mm jack pitch readable.
                    label=label.split()[0] if y==88 else ''
                    lw=max(2.5,len(label)*1.1);ly=82.2
                else:ly=70.7;lw=8
            if d['slug']=='lets-splosh':size=1.95;lw=min(9.6,max(2,len(label)*1.18))
            if d['slug']=='bindubba' and c['ref'] in ('J10','J11','J12','J13','J14','J15','J31','J32'):
                # The NLC paired input layout has 10 mm between rows. A
                # shared function header plus row identities clears both nuts.
                if c['ref'] in ('J10','J11','J12','J31'):
                    heading='SLEW CV' if c['ref']=='J31' else label[2:]
                    white+=lettering(heading,x,y-6.2,1.8,len(heading)*.95,gap=.18)
                row='1' if c['ref']=='J31' else '2' if c['ref']=='J32' else label[0]
                white+=lettering(row,x+7.5,y+.7,2,1.4)
                label=''
            lx=x+c.get('label_dx',0);ly=y+c['label_dy'] if 'label_dy' in c else ly
            size=c.get('label_size',size);lw=c.get('label_width',lw)
            if label:white+=lettering(label,lx,ly,size,lw,gap=c.get('label_gap',.18))
            if c.get('output'):
                r=jack_outline(d,c)
                outlines+=region(box(x-r,y-r,x+r,y+r).boundary.buffer(.13))
        elif k=='led':
            # Closely paired divider LEDs need a 0.20 mm ring: its inner
            # edge clears the drill keepout and adjacent rings stay distinct.
            r=c['hole']/2+(.67 if d['slug']=='divide-and-conquer' else .65)
            half=.10 if d['slug']=='divide-and-conquer' else .13
            gold+=region(Point(x,y).buffer(r+half).difference(Point(x,y).buffer(r-half)))
    if d['slug']=='triple-sloth':
        for x,t in ((8,'A'),(20.15,'INERTIA'),(32.3,'T')):gold+=lettering(t,x,49.2,1.8 if len(t)>1 else 2,7.8 if len(t)>1 else 1.3)
    if d['slug']=='beat-freqs':
        for bank in range(4):
            for label,x,y in [('1',24.0,24),('2',14.0,29.5),('3',26.3,29.5),('4',16.3,35)]:
                white+=lettering(label,x,y+22*bank+.65,1.6,1.05,gap=.18)
    if d['slug']=='choral-generator':
        for i,y in enumerate((88,100,112),1):gold+=lettering(str(i),4.5,y+1.1,3.2,2.4)
        for i,y in enumerate((24,44,64),1):gold+=lettering(str(i),4.5,y+1.1,3.2,2.4)
        for x in (13,35,57):
            for ymid in (94,106):
                gold+=base.curve([x,x],[ymid-1.1,ymid+1.0],.26)
                gold+=base.curve([x-.85,x,x+.85],[ymid+.15,ymid+1.1,ymid+.15],.26)
    # A quiet family mark occupies the final free band on every width.
    white+=lettering('NLC',2.5 if d['hp']==4 else 3.5,121.35,1.9 if d['hp']==4 else 2.2,3 if d['hp']==4 else 4)
    mark,dots=nlc_mark(w,d['hp']==4)
    white+=mark
    gold+=dots
    hole_margin=.55
    hole_geo=[LineString([(x-(a-b)/2,y),(x+(a-b)/2,y)]).buffer(b/2+hole_margin,quad_segs=48) for _,x,y,a,b in holes(d)]
    allowed=region(box(.6,.6,w-.6,h-.6).difference(unary_union(hole_geo)))
    white=repair(white&allowed,150)
    # Break jack outlines squarely around a whole label, not around its glyphs.
    # Where a label only shaves the 0.26 mm line, open the line fully there.
    labels=label_boxes(white,360);outlines=(outlines-labels).merged()
    shaved=outlines-outlines.sized(-125,2).sized(125,2)
    gold+=outlines-shaved.interacting(labels)
    gold=repair((gold&allowed)-offset(white,200),150)
    return embellish(d,gold,white,allowed)

def hardware(d):
    out=[]
    for c in d['controls']:
        x,y,k=c['x'],c['y'],c['kind']
        if k=='pot':
            scale=c.get('knob_diameter',12.5)/12.5
            out.append(f'<g transform="translate({x} {y}) scale({scale})"><circle r="6.25" fill="#020303" stroke="#595958" stroke-width=".22"/><circle r="5.4" fill="url(#knob)"/><path d="M0,-4.75 L0,-2" stroke="{base.WHITE}" stroke-width=".43"/></g>')
        elif k=='jack':
            pts=' '.join(f'{x+4.35*math.cos(a*math.pi/3)},{y+4.35*math.sin(a*math.pi/3)}' for a in range(6))
            out.append(f'<polygon points="{pts}" fill="url(#metal)" stroke="#4a4b4a" stroke-width=".15"/><circle cx="{x}" cy="{y}" r="2.95" fill="#151818" stroke="#d7d9d4" stroke-width=".45"/><circle cx="{x}" cy="{y}" r="1.9" fill="#020303"/>')
        elif k=='led':out.append(f'<circle cx="{x}" cy="{y}" r="{c["hole"]/2-.1}" fill="#633726" stroke="#d49248" stroke-width=".15"/>')
        else:out.append(f'<circle cx="{x}" cy="{y}" r="4.2" fill="url(#metal)"/><circle cx="{x}" cy="{y}" r="2.65" fill="#222827"/><path d="M{x},{y} l0,-4.2" stroke="#bec6c4" stroke-width="2.6" stroke-linecap="round"/>')
    return ''.join(out)

def face_svg(d,cu,gold,white):
    w,h=d['width'],d['height']
    hs=''.join(f'<rect x="{x-a/2}" y="{y-b/2}" width="{a}" height="{b}" rx="{b/2}" fill="#e8e5dc"/>' for _,x,y,a,b in holes(d))
    return f'''<rect width="{w}" height="{h}" fill="{base.BLACK}"/><path d="{base.path(cu)}" fill="#191b1c" fill-rule="evenodd"/><path d="{base.path(gold)}" fill="{base.GOLD}" fill-rule="evenodd"/><path d="{base.path(white)}" fill="{base.WHITE}" fill-rule="evenodd"/>{hs}'''

def svg(d,cu,gold,white,assembled):
    w,h=d['width'],d['height']
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><defs><radialGradient id="knob"><stop stop-color="#363a39"/><stop offset=".8" stop-color="#151818"/><stop offset="1" stop-color="#292e2d"/></radialGradient><linearGradient id="metal" x2="1" y2="1"><stop stop-color="#e1e2db"/><stop offset=".45" stop-color="#777f7b"/><stop offset=".6" stop-color="#e6e8df"/><stop offset="1" stop-color="#888e88"/></linearGradient></defs>{face_svg(d,cu,gold,white)}<g id="hardware">{hardware(d) if assembled else ''}</g></svg>'''

def rear_credit(d):
    w,slug=d['width'],d['slug']
    back=lettering('MODUL.ARCORE / '+d['name'],w/2,15,2,min(w-8,52))
    back+=lettering('NLC CIRCUIT / A0 PROTOTYPE',w/2,18,1.8,min(w-8,32))
    if slug=='bindubba':
        # Row-one LEDs occupy y=18; keep rear credit clear of their holes.
        back=lettering('MODUL.ARCORE / '+d['name'],w/2,8.5,2,52)
        back+=lettering('NLC CIRCUIT / A0 PROTOTYPE',w/2,11,1.8,32)
    if d['hp']==4:
        back=lettering('MODUL.ARCORE',w/2,8.5,1.8,w-4)
        back+=lettering('NLC / A0',w/2,11,1.8,10)
    if slug=='hypster':back+=lettering('IAN FRITZ DESIGN',w/2,19.8,1.8,20)
    return back

def kicad(d,cu,gold,white,*,directory=None,revision='A0 prototype',rear=None):
    slug=d['slug'];w,h=d['width'],d['height'];out=directory or ROOT/'modules'/slug/'panel'
    def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/'+slug+'/panel/'+key))
    s=[f'''(kicad_pcb (version 20241229) (generator "modul_arcore") (general (thickness 1.6)) (paper "A4")
    (title_block (title "{d['name']} / MODUL.ARCORE / {d['hp']}HP") (rev "{revision}") (comment 1 "Black mask / ENIG / white legend. Fit not bench verified."))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (33 "B.Fab" user) (35 "F.Fab" user))
    (setup (stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints no)) (pad_to_mask_clearance 0)) (net 0 "")''']
    s.append(f'(gr_rect (start 50 50) (end {50+w} {50+h}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))')
    for i,(name,x,y,a,b) in enumerate(holes(d)):
        shape='circle' if a==b else 'oval';drill=str(a) if a==b else f'oval {a} {b}'
        s.append(f'(footprint "PanelAperture" (layer "F.Cu") (uuid "{uid(name+str(i))}") (at {50+x} {50+y}) (attr board_only exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole {shape} (at 0 0) (size {a} {b}) (drill {drill}) (layers "*.Cu" "*.Mask")))')
    back=rear if rear is not None else rear_credit(d)
    back=repair(back,150).transformed(db.Trans(db.Trans.M90,round(w*U),0))
    for layer,r in [('F.Cu',cu),('F.Mask',gold),('F.SilkS',white),('B.SilkS',back)]:
        for n,poly in enumerate(r.each_merged()):
            pts=' '.join(f'(xy {50+q.x/U:.3f} {50+q.y/U:.3f})' for q in poly.to_simple_polygon().each_point())
            s.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uid(layer+str(n))}"))')
    (out/(slug+'-panel.kicad_pcb')).write_text('\n'.join(s)+')\n')
    pro={'meta':{'filename':slug+'-panel.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.153,'min_copper_edge_clearance':.5,'min_hole_clearance':.5,'min_silk_clearance':.15,'min_track_width':.153,'min_text_thickness':.15},'meta':{'version':2}}}}
    (out/(slug+'-panel.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')

def main(slug):
    root=ROOT/'modules'/slug;d=json.loads((root/'design.json').read_text());cu,gold,white=artwork(d);kicad(d,cu,gold,white)
    for name,assembled in [('panel-assembled',True),('panel-bare',False)]:
        s=svg(d,cu,gold,white,assembled);(root/'preview'/(name+'.svg')).write_text(s)
        cairosvg.svg2png(bytestring=s.encode(),write_to=str(root/'preview'/(name+'.png')),output_height=1799)
    report={'size_mm':[d['width'],d['height']],'front_credit':'NLC','illustration':MOTIFS[d['slug']],'apertures':[{'name':n,'center_mm':[x,y],'size_mm':[w,h]} for n,x,y,w,h in holes(d)],'copper_defects_153um':defects(cu,153).count(),'mask_defects_150um':defects(gold,150).count(),'silk_defects_150um':defects(white,150).count(),'mask_without_copper_area_mm2':(gold-cu).area()/1e6,'silk_mask_clearance_150um':white.separation_check(gold,150).count()}
    (root/'validation/panel-geometry.json').write_text(json.dumps(report,indent=2)+'\n');print(slug,{k:v for k,v in report.items() if k!='apertures'},flush=True)

if __name__=='__main__':
    for slug in sys.argv[1:]:main(slug)
