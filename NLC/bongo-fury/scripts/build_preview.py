"""Offline HTML design review and true-size mechanical PDF."""
from pathlib import Path
import base64
import csv
import html
import json
from collections import defaultdict
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.utils import ImageReader
from design import *
ROOT=Path(__file__).resolve().parents[1]

def data(name): return 'data:image/svg+xml;base64,'+base64.b64encode((ROOT/'preview'/name).read_bytes()).decode()

def bom():
    parts=json.loads((ROOT/'components.json').read_text())
    groups=defaultdict(list)
    for ref,p in parts.items():groups[(p['value'],p['footprint'],p['dnp'])].append(ref)
    with (ROOT/'bom.csv').open('w') as f:
        out=csv.writer(f);out.writerow(['References','Quantity','Value','Footprint','Fit A0','Notes'])
        for (value,fp,dnp),refs in sorted(groups.items()):
            note=''
            if fp.startswith('Resistor'):note='1%, 0805, >=0.125 W'
            if value=='100n':note='>=25 V; timing caps in groups of three per voice'
            if value=='10n':note='C0G preferred, >=25 V'
            if value.startswith('10u'):note='Nonpolar 10uF >=25 V X5R/X7R MLCC in 0805; check effective capacitance at 12 V'
            if value.startswith('B100k'):note='Alpha RD901F-40-15R1-B100K-00D; Tayda A-1848; 6.35 mm shaft'
            if fp.startswith('Bongo:Thonk'):note='PJ301M-12; fit panel first; nominal 1 mm spacer to match 10 mm pot height'
            if value=='5mm RED':note='Diffused red LED; nonlinear element, forward characteristic affects tuning'
            if value=='SS14':note='40 V / 1 A Schottky, SMA / DO-214AC'
            if dnp:note='Leave BOTH clipping diodes unpopulated on voice 3; optional later'
            out.writerow([','.join(sorted(refs)),len(refs),value,fp,'NO' if dnp else 'YES',note])
    return parts

def pdf():
    c=canvas.Canvas(str(ROOT/'output/pdf/panel-fit-check.pdf'),pagesize=landscape(A4))
    c.setTitle('Bongo Fury / MODUL.ARCORE / 1:1 panel fit check')
    c.setFont('Helvetica-Bold',18);c.drawString(18*mm,192*mm,'BONGO FURY / 8 HP')
    c.setFont('Helvetica',10);c.drawString(18*mm,184*mm,'A0 prototype / Print at 100%, no fit-to-page. Measure the 100 mm scale before checking parts.')
    bx,by=20,38
    c.setLineWidth(.2*mm);c.rect(bx*mm,by*mm,WIDTH*mm,HEIGHT*mm)
    for name,x,y,w,h in holes():
        c.roundRect((bx+x-w/2)*mm,(by+HEIGHT-y-h/2)*mm,w*mm,h*mm,min(w,h)/2*mm)
        c.line((bx+x-1)*mm,(by+HEIGHT-y)*mm,(bx+x+1)*mm,(by+HEIGHT-y)*mm)
        c.line((bx+x)*mm,(by+HEIGHT-y-1)*mm,(bx+x)*mm,(by+HEIGHT-y+1)*mm)
    c.setFont('Helvetica',8);c.drawString(20*mm,33*mm,'40.30 x 128.50 mm / 1.60 mm FR-4')
    c.drawImage(ImageReader(str(ROOT/'preview/panel-bare.png')),82*mm,by*mm,width=WIDTH*mm,height=HEIGHT*mm)
    c.drawString(82*mm,33*mm,'Artwork / illustrative finish')
    c.setFont('Helvetica-Bold',10);c.drawString(141*mm,164*mm,'Hole centres / front, upper-left origin / mm')
    c.setFont('Helvetica',9)
    rows=[('Rail slots','7.45 / 32.85','3.00 / 125.50','5.00 x 3.25'),('ENV shafts','10.15','24 / 58 / 92','7.50 dia'),('FREQ shafts','30.15','24 / 58 / 92','7.50 dia'),('TRIG jacks','5.50','41 / 75 / 109','6.40 dia'),('CV jacks','15.20','41 / 75 / 109','6.40 dia'),('LEDs','25.10','41 / 75 / 109','5.20 dia'),('OUT jacks','34.80','41 / 75 / 109','6.40 dia')]
    for j,row in enumerate([('Aperture','X','Y','Size')]+rows):
        for x,t in zip((141,174,208,250),row):c.drawString(x*mm,(154-j*7)*mm,t)
    notes=['PCB: 38.90 x 108.50 mm; starts at panel (0.70, 10.00).',
           'Pot pitch: 20 mm. Preview assumes 12.5 mm knobs.',
           'Pot body/shaft-seat height: nominal 10 mm above PCB.',
           'Thonkiconn jack body: nominal 9 mm above PCB.',
           'Provide 1 mm jack spacers; verify seating with real parts.',
           'Mount all controls to panel before soldering their pins.',
           'No anti-rotation lug is provided: remove pot locator if present.',
           'Dry fit, pin lengths, nut tools and rail fit remain unverified.']
    for j,t in enumerate(notes):c.drawString(141*mm,(88-j*5)*mm,t)
    c.setLineWidth(.25*mm);c.line(141*mm,27*mm,241*mm,27*mm)
    for x in range(141,242,10):c.line(x*mm,25*mm,x*mm,29*mm)
    c.drawString(174*mm,21*mm,'100 mm scale')
    c.setFont('Helvetica',8);c.drawString(18*mm,13*mm,'Circuit: Andrew Fitch / Nonlinearcircuits. Panel and layout: MODUL.ARCORE. Physical prototype not yet tested.')
    c.save()

def main():
    parts=bom();pdf()
    template=(ROOT/'scripts/preview.template.html').read_text()
    mapping={'ASSEMBLED':data('panel-assembled.svg'),'BARE':data('panel-bare.svg'),'COPPER':data('pcb-copper.svg')}
    mapping['HOLES']=json.dumps([{'label':n,'x':x,'y':y,'w':w,'h':h} for n,x,y,w,h in holes()])
    mapping['DRC']=json.dumps({name:json.loads((ROOT/'validation'/f'{name}.json').read_text()) for name in ('erc','pcb-drc','panel-drc')})
    for key,value in mapping.items():template=template.replace('@@'+key+'@@',value)
    (ROOT/'preview/index.html').write_text(template)
    print('Wrote offline browser preview, BOM and 1:1 fit-check PDF.')

if __name__=='__main__':main()
