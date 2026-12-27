"""M2 mechanical study. All coordinates in mm, front projection, origin panel top left."""
import csv
from itertools import combinations
from pathlib import Path
from html import escape
root=Path(__file__).parent
ink='#172c33'
light='#d2e1df'
gold='#a86219'
teal='#06796c'
items=[]
out=['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">',
     '<rect width="297" height="210" fill="#ffffff"/>']
def text(x,y,t,size=2.2,color=ink,anchor='middle',bold=500):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Helvetica,Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(t)}</text>')
def line(x,y,x2,y2,c=ink):
    out.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" stroke-width=".2"/>')
def box(x,y,w,h,c=ink,fill='none',dash=False,rad=0):
    st='stroke-dasharray=".8 .65"' if dash else ''
    out.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{rad}" fill="{fill}" stroke="{c}" stroke-width=".17" {st}/>')
def dot(x,y,r,c=ink,fill='white'):
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{c}" stroke-width=".17"/>')
def centre(ref,x,y,w,h,layer,desc):
    items.append((ref,round(x,3),round(y,3),w,h,layer,desc))
def title(x,t):
    text(x,27,t,3.2,ink,'start',700)
    out.append(f'<g transform="translate({x} 32)">')
    box(25.25,64.25,50.5,128.5)
    box(25.25,64.25,49.5,110,teal,'none',True)
    for sx in (7.5,43.06):
        for sy in (3,125.5):dot(sx,sy,1.6)
def end():
    out.append('</g>')
def notes(x,*body):
    for i,t in enumerate(body):text(x,168+i*4.25,t,2.4,ink,'start')
def strip(x,name):
    box(x,61.85,2.54,40.64,teal,'#e1f4ef')
    for n in range(16):
        dot(x,42.8+2.54*n,.53,teal,teal if n==0 else 'white')
    text(x,39.75 if len(name)>2 else 85,name,1.78,teal)
def keep(layer,ref,x,y,w,h):
    assert x-w/2>=.5 and x+w/2<=50 and y-h/2>=9.25 and y+h/2<=119.25,ref
    checks.append((layer,ref,x,y,w,h))
checks=[]
line(12,9,285,9)
text(12,16,'TAPAGE   /   M2.0     +     Mechanical study',5,ink,'start',700)
text(285,16,'10 HP     /     50.50 × 128.50 mm     /     ALL VIEWS FROM THE FRONT',3.1,teal,'end',700)
title(18,'01     User controls')
line(25.25,6,25.25,118,light)
box(25.25,26.65,37.54,30.53,ink,'#f1f5f4',rad=.85)
box(25.25,26.65,35.04,28.03,teal)
text(25.25,25.5,'160 × 128',3.7,teal,'middle',700)
text(25.25,30,'x = 25.25',2.2)
centre('AA',25.25,26.65,35.04,28.03,'Display','Visible pixels')
centre('WINDOW',25.25,26.65,37.54,30.53,'Panel','Bezel envelope only')
keys=[(x,51.5) for x in (6.65,19.05,31.45,43.85)]+[(6.65,64),(6.65,77.5),(43.85,77.5),(43.85,64)]
for i,((x,y),name) in enumerate(zip(keys,'BEAT BAR PTN RAMP RUN OUT − +'.split())):
    ref=f'SW{101+i}'
    dot(x,y,2.75,ink,'#fff2cb')
    text(x,y-4.1,name,1.9)
    centre(ref,x,y,7.5,7.5,'Face','Thonk LP body / '+name)
    keep('Face',ref,x,y,7.5,7.5)
dot(25.25,70.75,6,ink,'#f1f5f4')
text(25.25,71.45,'Ø12',2.15)
centre('SW109',25.25,70.75,16.5,14.4,'Face','Shaft axis. Pad A at x minus 7.5 and y minus 2.5. Includes lead space')
keep('Face','SW109',25.25,70.75,16.5,14.4)
jacks=[]
for i,name in enumerate('A B C RUN RST D E F BAR PTN'.split()):
    x,y=5.65+9.8*(i%5),97.5+15*(i//5)-6.5*((i%5)%2)
    jacks.append((x,y))
    dot(x,y,4.1)
    dot(x-3.4,y-6.8,.75,gold,'#ffe7b0')
    text(x,y+.65,name,2)
    j=f'J{110+i}'
    d=f'D{101+i}'
    centre(j,x,y,9,10.5,'Face','Jack axis / '+name+' / sleeve toward top rail')
    centre(d,x-3.4,y-6.8,1.46,2.96,'Face','0603 indicator courtyard. Long axis vertical')
    keep('Face',j,x,y+.75,9.5,11)
    keep('Face',j+' sleeve',x,y-6.275,3.2,3.05)
    keep('Face',d,x-3.4,y-6.8,1.46,2.96)
end()
notes(14,'The dial and active pixels share x = 25.25.','The actuator is Ø5.5. Jacks use 9.80 pitch','with alternating columns 6.50 higher.','Print at 100% to check reach.')
title(115,'02     Face board')
glass=(26.74,26.645,42.5,33)
centre('LCD1',*glass,'Display','Glass outline above PCB. Flex exits right')
keep('LCD','LCD1',*glass)
box(*glass,gold,'#fff6e3')
box(25.25,26.65,35.04,28.03,teal,'none',True)
box(41.8,19.395,14.4,6.5,gold,'#fde1ae')
box(32.5,19.395,6.2,10.5)
text(24.4,20,'J103',2)
text(25.25,33,'ER-TFT018-3',2.6,gold)
text(25.25,36.8,'42.50 × 33.00',2,gold)
centre('J103',32.5,19.395,6.2,10.5,'Face','Provisional fold. Mouth right. Flex pin 1 uppermost mates pad 12')
keep('Face','J103',32.5,19.395,6.2,11.1)
for i,x in enumerate((13.15,37.35)):
    strip(x,'J'+str(101+i))
    for board,n in [('Face',101),('Engine',3)]:
        centre('J'+str(n+i),x,61.85,2.54,40.64,board,'Strip centre. Pin 1 y 42.8')
        keep(board,'strip'+str(i),x,61.85,2.54,40.64)
for i,(x,y) in enumerate(keys):
    box(x,y,7.5,7.5)
    text(x,y+.6,str(i+101),1.9)
box(25.25,70.75,16.5,14.4,ink,'#f1f5f4')
dot(25.25,70.75,4.5)
text(25.25,71.3,'109',2)
for i,(x,y) in enumerate(jacks):
    box(x,y+.75,9.5,11,ink)
    box(x,y-6.275,3.2,3.05,ink)
    box(x-3.4,y-6.8,1.46,2.96,gold,'#ffe7b0')
    text(x,y+.65,'J'+str(110+i),1.8)
end()
notes(107,'The glass is raised above J103 and the headers.','Amber at the right shows a provisional fold.','The green strips are on the reverse side.','Verify the flex radius and the light guides.')
title(211,'03     Engine board')
for i,x in enumerate((13.15,37.35)):strip(x,'J'+str(3+i))
for ref,y,w,h,desc in [('A1',36.5,21,51,'Pico 2'),('U1',74,12,10,'5 V'),('J1',93,20.36,9.1,'12 V'),('J2',110,40.68,9.1,'EXP-26')]:
    centre(ref,25.25,y,w,h,'Engine','Rear / '+desc+' / check mated depth')
    keep('Engine',ref,25.25,y,w,h)
    box(25.25,y,w,h,ink,'#f1f5f4')
    text(25.25,y+.75,ref+'   '+desc,2.15,ink,'middle',700)
text(25.25,15,'USB',2.3,teal)
for i in range(20):
    for x in (16.36,34.14):dot(x,12.37+2.54*i,.45,teal)
text(25.25,57,'SWD',2,teal)
end()
notes(203,'The dashed board outline is 49.50 × 110.00.','Both IDC sockets mate from the rear.','Allow room for the ribbon exits and USB plug.','Reserve space for ICs, passives and probes.')
text(12,197,'MODUL.ARCORE     /     Concept dimensions only. No drill or placement data. Origin at upper left, positive Y down.',2.75,teal,'start',700)
line(235,196,285,196)
for x in (235,285):line(x,195,x,197)
text(260,194,'50 mm',2.45)
out.append('</svg>')
for a,b in combinations(checks,2):
    if a[0]!=b[0]:continue
    gap=max(abs(a[i]-b[i])-(a[i+2]+b[i+2])/2 for i in [2,3])
    assert gap>=-1e-6,(a,b,gap)
with (root/'Centres.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['Feature','Centre X mm','Centre Y mm','Width mm','Height mm','Layer','Notes'])
    w.writerows(items)
(root/'Fit.svg').write_text('\n'.join(out)+'\n')
print(f'{len(items)} nominal centres, checked {len(checks)} selected clearance envelopes')
