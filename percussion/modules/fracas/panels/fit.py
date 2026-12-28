"""Build six A4 grip tests from the Chrome renders produced by check.cjs."""
from pathlib import Path
import json
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader
here=Path(__file__).resolve().parent
base=here.parents[3]/'tmp/pdfs/fracas'
out=here/'output'
(out/'pdf').mkdir(parents=True,exist_ok=True)
file=out/'pdf/Fracas-widths.pdf'
(out/'Fracas-widths.png').write_bytes((base/'widths.png').read_bytes())
cards=json.loads((base/'measurements.json').read_text())
c=Canvas(str(file),pagesize=A4,pageCompression=1,invariant=1)
c.setTitle('Fracas / 24, 22 and 18 HP with the 28 HP reference')
c.setAuthor('MODUL.ARCORE')
ink,green,soft,accent='#162724','#076b57','#485953','#bc5124'
def text(x,y,s,pt=10,font='Helvetica',col=ink,anchor='left'):
    c.setFillColor(HexColor(col))
    c.setFont(font,pt)
    w=c.stringWidth(s,font,pt)/mm
    assert (anchor!='left' or x+w<=202) and (anchor!='right' or x-w>=8),s
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[anchor](x*mm,(297-y)*mm,s)
def line(x,y,x1,y1,color=soft,weight=.6):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(weight)
    c.line(x*mm,(297-y)*mm,x1*mm,(297-y1)*mm)
details={
    24:('Six sends at their original diameter. All ten sockets stay in one row.','11 mm caps throughout. Test the narrow spaces between plug bodies.'),
    22:('Three switches move up with SAG and Time. Six full-size sends stay together.','13 mm SAG and Time, 11 mm effect and send caps. Check the keys above the CV cables.'),
    18:('Fold and Grind each use two columns. The three centre switches share a small space.','11 mm main caps, 8 mm sends. Check that the labels stay visible with a hand on the switches.'),
    28:('Compare the existing positions with each of the narrower panels.','11 mm caps throughout. Use both outer sockets and try the same moves beside another module.')
}
cards += [dict(m, paired=True, title='Voice sends', test='Turn B Fold and B Grind together. Tap the two keys below to compare the returns.')
          for m in cards if m['hp'] in (22,18)]
for i,m in enumerate(cards,1):
    hp=m['hp']
    text(15,16,'MODUL.ARCORE    /    FRACAS    /    PAPER FIT',9,'Courier-Bold',green)
    text(195,16,f'3U    /    1:1    /    0{i} OF 06',9,'Courier-Bold',soft,'right')
    line(15,20,195,20)
    text(15,32,f"{hp} HP   /   {m['title']}",21,'Helvetica-Bold')
    text(195,31,f"{hp+54} HP with Scope    /    {hp+40} HP with Compact",10,'Helvetica-Bold',green,'right')
    paired=m.get('paired',False)
    text(15,40,'Pair the Fold and Grind sends for each voice. F and G switch the sends independently.' if paired else details[hp][0],10.75)
    w=m['w']
    x,y=(210-w)/2,52
    image=f'{hp}-pairs.png' if paired else f'{hp}.png'
    c.drawImage(str(base/image),x*mm,(297-y-128.5)*mm,width=w*mm,height=128.5*mm,mask='auto')
    for u,dx in [(x,-1),(x+w,1)]:
        for v,dy in [(y,-1),(y+128.5,1)]:
            line(u+dx*.75,v,u+dx*4,v)
            line(u,v+dy*.75,u,v+dy*4)
    text(105,188,f"{w:.2f} x 128.50 mm     /     20 pots     /     6 route keys     /     3 switches     /     10 jacks",9,'Courier-Bold',soft,'center')
    line(15,194,195,194)
    text(15,202,'MINIMUM EDGE GAPS',9,'Courier-Bold',green)
    text(195,202,'10 mm plugs    /    8.5 mm switch envelopes',9,'Helvetica',soft,'right')
    for j,(k,title) in enumerate([('caps','Cap to cap'),('plugs','Plug to plug'),('lever','Switch to cap'),('keys','Key to plug')]):
        a=15+46*j
        text(a,211,title,9.5,'Helvetica',soft)
        text(a,218,m[k]+' mm',13.5,'Helvetica-Bold')
    line(15,224,195,224)
    text(15,232,'TRY IT WITH REAL PARTS',9,'Courier-Bold',accent)
    text(15,240,m['test'],10.25)
    text(15,247,details[hp][1],9.5,'Helvetica',soft)
    text(15,260,'Print at 100% and check the scale before cutting.',10,'Helvetica-Bold')
    text(15,267,'Place the plates 0.30 mm apart. Front-panel study only.',9.5,'Helvetica',soft)
    text(15,274,'Confirm grip, switch travel and rear clearance before choosing a width.',9.5,'Helvetica',soft)
    line(145,268,195,268,ink,1)
    for n in range(11):line(145+5*n,268,145+5*n,268-(2 if n%2 else 4),ink,.75)
    text(170,274,'50 mm between end marks',9,'Helvetica-Bold',green,'center')
    c.showPage()
c.save()
pages=PdfReader(file).pages
assert len(pages)==len(cards)==6
for m,page in zip(cards,pages):
    assert f"{m['hp']} HP" in page.extract_text()
    assert abs(page.mediabox.width/mm-210)<.01 and abs(page.mediabox.height/mm-297)<.01
    mats=[v for v,op in page.get_contents().operations if op==b'cm' and v[0]>100]
    assert len(mats)==1 and abs(float(mats[0][0])/mm-m['w'])<.01 and abs(float(mats[0][3])/mm-128.5)<.01
print('All six panel heights and widths match the 1:1 design to 0.01 mm.')
