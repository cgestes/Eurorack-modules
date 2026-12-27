# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.24"]
# ///
"""A3 placement and routing review. Takes the temporary exports from boards.sh."""
from pathlib import Path
import json
import sys
import pymupdf as pdf

tmp = Path(sys.argv[1])
maps = json.loads((tmp/'map.json').read_text())
checks = json.loads(Path('checks/layout.json').read_text())
doc = pdf.open()
mm = 72/25.4
ink = (.075,.14,.14)
gold = (.60,.34,.03)
mint = (.81,.93,.89)
teal = (.02,.34,.30)
gray = (.28,.36,.36)
light = (.88,.9,.89)
warm = (1,.87,.61)
white = (1,1,1)
X = [14,113,212,311]
S = 1.86

def pos(x,y):
    return pdf.Point(x*mm,y*mm)

def rect(x,y,w,h):
    return pdf.Rect(pos(x,y),pos(x+w,y+h))

def line(y,w=.6):
    p.draw_line(pos(14,y),pos(406,y),width=w,color=ink)

def text(x,y,s,size=10,color=ink,font='helv',limit=95):
    assert pdf.get_text_length(s,fontname=font,fontsize=size)<mm*limit,s
    p.insert_text(pos(x,y),s,fontname=font,fontsize=size,color=color)

def header(title,desc):
    global p
    p=doc.new_page(width=420*mm,height=297*mm)
    line(10,2.1)
    text(14,17,'MODUL.ARCORE    /    NOCTURNE    /    8 HP    /    N1.0',10,gold,'cobo',150)
    text(358,17,f'DESIGN REVIEW    0{len(doc)} / 02',9,gray,'cobo')
    text(14,29,title,25,ink,'hebo',169)
    text(187,28,desc,11,gray,limit=218)
    line(34)
    line(279)
    text(14,286,'NOCTURNE   /   PROTOTYPE   /   CHECK FIT AND ELECTRICAL BEHAVIOUR ON THE BENCH BEFORE ORDERING',9,gray,'cobo',275)
    text(332,286,'KICAD 10    /    A3    /    REVIEW ONLY',9,gold,'cobo')

def note(x,top,title,body):
    text(x,top,title,10,gold,'cobo')
    for j,s in enumerate(body):
        text(x,top+6+j*5,s,10,ink)


def placement(x,player):
    y=47
    p.draw_rect(rect(x,y,39.3*S,110*S),fill=(.97,.98,.98),color=ink,width=.75)
    for r,d in maps['Nocturne'].items():
        if d['back']!=player:
            if r.startswith('J') or d['back']:
                for nr,(xx,yy) in d['pads'].items():
                    if nr:
                        p.draw_circle(pos(x+(39.3-xx if player else xx)*S,y+yy*S),.8*mm,
                                      fill=gold if nr=='1' else warm,color=gold,width=.3)
            continue
        a,b,u,v = d['box']
        if player:
            a,u = 39.3-u,39.3-a
        left,top,w,h=x+a*S,y+b*S,(u-a)*S,(v-b)*S
        large = r.startswith(('U','J'))
        p.draw_rect(rect(left,top,w,h),color=teal if large else gray,fill=mint if large else light,width=.5)
        vert = h>w*1.25 and min(h,w)<8
        across,along=(w,h) if vert else (h,w)
        size=min(12,mm*across*.78,mm*along/(.6*len(r)+.25))
        dx=.3*len(r)*size/mm
        cx=left+w/2
        cy=top+h/2
        if vert:
            p.insert_text(pos(cx+size*.11,cy+dx),r,fontsize=size,fontname='cobo',rotate=90,color=ink)
        else:
            text(cx-dx,cy+size*.11,r,size,ink,'cobo')
        if not player and (large or r.startswith(('D','Q'))):
            for nr,(xx,yy) in d['pads'].items():
                if nr=='1':
                    p.draw_circle(pos(x+xx*S,y+yy*S),min(.68,w*.09,h*.09)*mm,fill=gold,color=None)
                elif large:
                    p.draw_circle(pos(x+xx*S,y+yy*S),.32*mm,fill=teal,color=None)

header('Assembly and orientation','Fit surface parts first. Leave the lamps loose until the panel sits on the jacks.')
for x,title in zip(X,['01   Fitted panel','02   Player side  /  B.Cu','03   Rear side  /  F.Cu','04   Connections and probes']):
    text(x,42,title,12,ink,'hebo')
p.insert_image(rect(22,47,64.48,205.6),filename='../Nocturne-8HP.png')
placement(121,True)
placement(220,False)
note(14,260,'40.30 x 128.50 mm    /    8 HP',['Illustration at 1.6x. Use the A4 sheet for fit.','Allow 12.90 mm minimum horizontal jack pitch.'])
note(113,260,'39.30 x 110.00 mm    /    PLAYER',['J2 to J16 are PJ301M-12 jacks.','D21 to D26 face out. Cathodes are on the left.'])
note(212,260,'39.30 x 110.00 mm    /    REAR',['Light dots mark leads from the other side.','Gold dots mark pad 1 on ICs, diodes, Qs and J1.'])
for j,(title,lines) in enumerate([
    ('EXP-26    /    POWER OFF TO CONNECT',['J1 to Tapage J2. Straight 26-way IDC, 100 mm max.','Stripe at pin 1, ground at both ends.','Leave J1 pins 5 and 14 open on this PCB.','Check the quarter turn with both modules mounted.']),
    ('FRONT    /    JACKS BY ROW',['J2 to J4     Clock, reset, run','J5 to J7     Tap, minus one, plus one','J8 to J10   Tempo, length, ramp CV','J11 to J13   G, H, I      /      J14 to J16   J, K, L']),
    ('REAR    /    ACTIVE DEVICES',['U1    3 V Schmitt inputs after Q1 to Q6','U2    First inverter and lamp sink','U3    Second inverter and jack driver','U4    Three CV followers and one grounded spare']),
    ('REAR    /    PROBES FROM LEFT TO RIGHT',['TP1    Ground reference','TP2    V5 after D1       /      TP3    V3 after D2','TP4    IO0 clock input after conditioning','TP5    ADC0 tempo CV      /      TP6    X0 clock G']),
    ('FIRST POWER    /    CURRENT LIMITED',['Check connector orientation and rail isolation.','Check both local supplies before arming Tapage.','Scope the boot state with the cable fitted.','Test each input, lamp and loaded clock output.'])
]):
    note(311,53+j*43,title,lines)
name='Nocturne'
stats=checks[name]
header('Four-layer routing','View from the rear. In1 is the ground plane. In2 also carries signals.')
plots=pdf.open(tmp/(name+'.pdf'))
assert len(plots)==4
for i,(x,title) in enumerate(zip(X,['01   F.Cu   /   Rear and SMD','02   In1.Cu   /   Ground','03   In2.Cu   /   Ground and routing','04   B.Cu   /   Player side'])):
    text(x,42,title,12,ink,'hebo')
    p.show_pdf_page(rect(x+8-.3*S,47-.3*S,39.9*S,110.6*S),plots,i,clip=rect(59.7,39.7,39.9,110.6))
note(14,260,'N1.0    /    SINGLE BOARD',['117 footprints including six test pads.','Schematic parity and continuity passed.'])
note(113,260,'GROUND RETURN',[f"{stats['gnd_vias']} ground vias across 43.23 square centimetres.",'No signal tracks on In1.Cu.'])
note(212,260,'BYPASS AND POWER',[f"Longest ground pad to via gap is {max(stats['cap_ground_pad_to_via_mm'].values()):.3f} mm.",'Supply entries use 0.50 mm tracks.'])
note(311,260,'HOLE CLEARANCE',[f"{stats['vias']} vias. Drill 0.30 mm, land 0.60 mm.",f"Minimum via hole to SMD pad is {stats['tightest_hole_to_smd_pad_mm']:.4f} mm."])
doc.set_metadata({'title':'Nocturne N1.0 | Assembly and routed PCB','author':'MODUL.ARCORE'})
doc.save('../output/pdf/Nocturne-N1-Boards.pdf',garbage=4,deflate=True)
