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
    text(14,17,'MODUL.ARCORE    /    TAPAGE    /    10 HP    /    M2.0',10,gold,'cobo',150)
    text(358,17,f'DESIGN REVIEW    0{len(doc)} / 03',9,gray,'cobo')
    text(14,29,title,25,ink,'hebo',169)
    text(187,28,desc,11,gray,limit=218)
    line(34)
    line(279)
    text(14,286,'TAPAGE   /   PROTOTYPE   /   CHECK FIT AND ELECTRICAL BEHAVIOUR ON THE BENCH BEFORE ORDERING',9,gray,'cobo',275)
    text(332,286,'KICAD 10    /    A3    /    REVIEW ONLY',9,gold,'cobo')

def note(x,top,title,body):
    text(x,top,title,10,gold,'cobo')
    for j,s in enumerate(body):
        text(x,top+6+j*5,s,10,ink)

def placement(name,x):
    y=47
    p.draw_rect(rect(x,y,49.5*S,110*S),fill=(.97,.98,.98),color=ink,width=.75)
    for r,d in sorted(maps[name].items(),key=lambda i:i[1]['back']):
        a,b,u,v = d['box']
        left,top,w,h=x+a*S,y+b*S,(u-a)*S,(v-b)*S
        large = r.startswith(('A','U','J','SW'))
        if d['back']:
            # The connectors are on the reverse. Only their pins are on this side.
            for nr,(xx,yy) in d['pads'].items():
                p.draw_circle(pos(x+xx*S,y+yy*S),1.3*mm,fill=gold if nr=='1' else warm,color=gold,width=.45)
            cx=left+w/2
            cy=top+h/2
            p.draw_rect(rect(cx-1.6,cy-5,3.2,10),color=gold,fill=warm,width=.35)
            p.insert_text(pos(cx+1,cy+len(r)*.89),r,fontname='cobo',fontsize=8.5,color=ink,rotate=90)
            continue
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
        if large or r.startswith(('D','Q')):
            for nr,(xx,yy) in d['pads'].items():
                if nr=='1':
                    p.draw_circle(pos(x+xx*S,y+yy*S),min(.68,w*.09,h*.09)*mm,fill=gold,color=None)
                elif large:
                    p.draw_circle(pos(x+xx*S,y+yy*S),.32*mm,fill=teal,color=None)

header('Assembly and orientation','Face looks out at the player. Engine faces the rear. Align the top edges and join the boards back to back.')
for x,title in zip(X,['01   Panel  /  fitted simulation','02   Face  /  component side','03   Engine  /  component side','04   Stack and test points']):
    text(x,42,title,12,ink,'hebo')
p.insert_image(rect(20,47,80.8,205.6),filename='../Tapage-10HP.png')
placement('Face',X[1])
placement('Engine',X[2])
note(14,260,'50.50 x 128.50 mm',['The visible picture is centred at x 25.25 mm.','Use the separate A4 sheet to test fit at 100%.'])
note(113,260,'49.50 x 110.00 mm    /    FRONT',['Install J101 and J102 on the reverse.','Verify J103 pad 12 meets flex contact 1.'])
note(212,260,'49.50 x 110.00 mm    /    REAR',['Install J3 and J4 on the reverse.','Fit A1 with USB toward the top edge.'])
for j,(title,lines) in enumerate([
    ('READING THE MAP',['Outlines show placement envelopes.','Gold dots mark pad 1 where numbered.','Amber strips show the two reverse headers.','Use the BOM and footprints for assembly.']),
    ('BOARD LINKS',['J101 mates with J3. J102 mates with J4.','Pin 1 is at the top of each 16-way strip.','Allow about 11 mm between the PCBs.','Confirm engagement and trim on a sample.']),
    ('FRONT STACK',['Allow 10 mm from Face to the panel underside.','Raise the LCD on an insulated support.','Test the flex fold, key travel and light guides.','Try all ten jacks with cables inserted.']),
    ('REAR CONNECTIONS',['J1 accepts a keyed 10-way Eurorack cable.','Pins 1 and 2 face the -12 V stripe and are isolated.','J2 links to Nocturne via EXP-26. Pin 1 is GND.','Check clearance with both ribbons fitted.']),
    ('PROBES   /   TOP TO BOTTOM',['TP1 VIN       TP2 +5 V      TP3 +3.3 V      TP4 GND','TP5 VSYS     TP6 OE        TP7 LAT         TP8 SCK','Check startup blanking and the latch edges.','Verify access with both boards installed.']),
    ('DISPLAY BRING-UP',['The UF2 cycles through five test screens.','GP17 stays low to keep the outputs disabled.','Check rotation, edge pixels and RGB order.','The browser runs the interactive transport.'])
]):
    note(311,53+j*37,title,lines)

for name in ['Face','Engine']:
    stats=checks[name]
    header(name+'   /   copper layers','All four plots look through the board from its component side. Black is copper. Each board measures 49.50 x 110.00 mm.')
    plots=pdf.open(tmp/(name+'.pdf'))
    assert len(plots)==4
    for i,(x,title) in enumerate(zip(X,['F.Cu   /   components','In1.Cu   /   ground','In2.Cu   /   signals and ground','B.Cu   /   stack connectors'])):
        text(x,42,title,12,ink,'hebo')
        p.show_pdf_page(rect(x-.3*S,47-.3*S,50.1*S,110.6*S),plots,i,clip=rect(59.7,39.7,50.1,110.6))
    note(14,260,'NATIVE KICAD CHECKS',[f"{stats['footprints']} footprints. All SMD parts face outward.",'DRC passed with schematic parity and no open nets.'])
    note(113,260,'GROUND RETURN',[f"{stats['gnd_vias']} ground vias across 54.45 square centimetres.",'Pico library keepout remains below A1.' if name=='Engine' else 'The first inner layer has no signal tracks.'])
    note(212,260,'BYPASS AND POWER',[f"Longest capacitor ground pad to via is {max(stats['cap_ground_pad_to_via_mm'].values()):.3f} mm.",'RAW12, VIN and VSYS use 0.50 mm tracks.' if name=='Engine' else 'Supply branches narrow locally near pads.'])
    note(311,260,'HOLE CLEARANCE',[f"{stats['vias']} vias. Drill 0.30 mm, land 0.60 mm.",f"Minimum via hole to SMD pad is {stats['tightest_hole_to_smd_pad_mm']:.4f} mm."])
doc.set_metadata({'title':'Tapage M2.0 | Assembly and routed PCBs','author':'MODUL.ARCORE'})
doc.save('../output/pdf/Tapage-M2-Boards.pdf',garbage=4,deflate=True)
