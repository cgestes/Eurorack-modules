"""Generate A4 fit sheets from panel.cjs outputs. Dimensions are millimetres."""
import csv
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

root = Path(__file__).resolve().parent
pdf = root / 'output/pdf/Forge-fit.pdf'
pdf.parent.mkdir(parents=True, exist_ok=True)
with (root/'control-map.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 75
width, height = 274.02, 128.5
x0, y0 = (297-width)/2, 52
c = Canvas(str(pdf), pagesize=landscape(A4), invariant=1, pageCompression=1)
c.setTitle('Forge   /   54 HP   /   Mechanical fit study')
ink, grey, ochre, teal = '#151D21', '#51626C', '#956113', '#006859'

def text(x, y, words, size=9, colour=ink, bold=False, align='left'):
    c.setFillColor(HexColor(colour))
    c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
    fn = {'left': c.drawString, 'centre': c.drawCentredString, 'right': c.drawRightString}[align]
    fn(x*mm, y*mm, words)

def line(x1, y1, x2, y2, colour=ink, weight=.2):
    c.setStrokeColor(HexColor(colour))
    c.setLineWidth(weight*mm)
    c.line(x1*mm, y1*mm, x2*mm, y2*mm)

def rect(x, y, w, h, colour=ink, radius=0, fill=None):
    c.setStrokeColor(HexColor(colour))
    c.setLineWidth(.16*mm)
    if fill:
        c.setFillColor(HexColor(fill))
    c.roundRect((x-w/2)*mm, (y-h/2)*mm, w*mm, h*mm, radius*mm, stroke=1, fill=bool(fill))

def diagram(rear):
    rect(148.5, y0+height/2, width, height)
    if rear:
        rect(148.5, y0+height/2, width-1, 110, grey, fill='#F6F8F9')
        rect(x0+35.5, y0+height-4, 31, 4, grey)
        text(x0+35.5, y0+height-4.9, 'ID + REV  /  REAR', 6.7, grey, True, 'centre')
    for row in rows:
        kind, name = row['type'], row['title']
        x, y, cw, ch, rw, rh, dx, dy = [float(row[k]) for k in ('x','y','cw','ch','rw','rh','dx','dy')]
        x, y = x+x0, y0+height-y
        if rear and rw:
            colour = ochre if kind in ('encoder','display','route') else teal
            rect(x+dx, y-dy, rw, rh, colour, fill='#FCF4E4' if colour == ochre else '#E4F2EF')
        if cw == ch:
            c.setStrokeColor(HexColor(grey if rear else ink))
            c.setLineWidth(.14*mm)
            c.circle(x*mm, y*mm, cw/2*mm, stroke=1)
        else:
            radius = {'mount':ch/2, 'fader':.45, 'display':.75}[kind]
            rect(x, y, cw, ch, grey if rear else ink, radius)
        line(x-1,y,x+1,y,grey,.1)
        line(x,y-1,x,y+1,grey,.1)
        if kind == 'mount':
            continue
        if kind == 'display':
            text(x, y+7, '95.04 x 53.86 mm   /   LCD', 11, ink, True, 'centre')
            text(x, y-8, '105.50 x 67.20 mm housing' if rear else 'Active area at X 171.05, Y 13.93', 9, grey, False, 'centre')
        else:
            if kind == 'encoder':
                name = 'E'+name[-1]
            lift = dict(pot=5.1, key=4.5, route=5, fader=15.3, jack=4.65, encoder=5.35)[kind]
            if rear and kind == 'key':
                # Keep the 1.45 mm gap to the encoder row visible.
                continue
            if rear and kind == 'pot':
                lift = 4.65
                # Both legends share one shaft. Fit the label inside the component reserve.
                name = name.replace(' / ', '/')
            size = 6.15
            if rear and kind == 'pot':
                size = min(size, (rw-1.0)*mm / c.stringWidth(name, 'Helvetica-Bold', 1))
            text(x, y+lift, name, size, ink, True, 'centre')
    text(148.5, y0+3.1, 'FORGE    /    54 HP    /    FRONT VIEW', 8, grey, True, 'centre')

def page(number, name, notes):
    text(x0, 196, 'FORGE', 18, ink, True)
    text(x0+31, 196, name, 15, ochre, True)
    text(297-x0, 196, f'54 HP    /    3U      ·      1 : 1      ·      {number} / 3', 10, grey, True, 'right')
    text(x0, 187.4, '274.02 x 128.50 mm     /     Front view     /     A4 landscape at 100%     /     Check the ruler before using this sheet', 9.5, grey)
    if number == 1:
        c.drawImage(str(root/'panel-assembled.png'),x0*mm,y0*mm,width*mm,height*mm)
    else:
        diagram(number == 3)
    for j,(label,body) in enumerate(notes):
        text(x0, 43-6.1*j, label, 9.2, teal, True)
        text(x0+33, 43-6.1*j, body, 9.2)
        assert c.stringWidth(body,'Helvetica',9.2) < 240*mm
    line(x0, 23, 297-x0, 23, grey, .13)
    line(x0, 14, x0+50, 14)
    for n in range(11):
        line(x0+n*5, 14, x0+n*5, 14+(3 if n%2==0 else 1.5))
    text(x0+54, 13.5, '50 mm', 9, ink, True)
    text(297-x0,13.5,'MODUL.ARCORE    /    FIT STUDY ONLY    /    DO NOT FABRICATE',8.4,grey,True,'right')
    c.showPage()

page(1,'Assembled panel',[
    ('Faders', 'Alpha 20 mm faders on 12 mm centres. Align three Sifam soft caps at halfway and move only the middle one. The bands have a 4.6 mm gap.'),
    ('Grip', 'Try the 9.85 mm knobs on the 23.2 x 20.1 mm grid. Press all four encoders with both rows full of 10 mm plugs.'),
    ('Rack', 'Cut to the panel edge. Fit between two patched modules and check all four screws on fixed rails.')])
page(2,'Proposed openings',[
    ('Diameters', 'Pots 7.2    /    Encoders 9.5    /    Toggles 5.2    /    Keys 6.1    /    Jacks 6.4 mm. Try a keyed opening for the DW2 before finalising.'),
    ('Slots', 'Faders 2.8 x 27.6 mm with R0.45 corners, 96 mm from first to last centre. Rail slots 5 x 3.25 mm at X 7.50 and 266.58, Y 3 and 125.5.'),
    ('Check', 'Try a sample of each part on a coupon. Verify washers, shaft indexing, anti-rotation, lever direction and display margins.')])
page(3,'Rear clearances seen from the front',[
    ('Bounds', 'Tinted outlines reserve parts and leads on a centred 110 mm card. The 10 mm fader reserves have 2 mm between them. Check the flex separately.'),
    ('Closest fit', 'Jack rows 0.60 mm apart behind the panel. Display to encoder reserves 0.95 mm. Display to top edge 0.50 mm. Check tolerances.'),
    ('Stack', 'Test a 10 mm controls board gap and a 1.6 mm faceplate. Check full button and encoder travel before committing to the stack.')])
c.save()
pages = PdfReader(pdf).pages
assert len(pages) == 3
for n, p in enumerate(pages):
    assert abs(float(p.mediabox.width)/mm-297)<.01 and abs(float(p.mediabox.height)/mm-210)<.01
    assert '50 mm' in p.extract_text()
    # Read the actual PDF path and image transform after writing the file.
    commands = p.get_contents().operations
    points = [[round(float(v)/mm, 3) for v in args] for args, op in commands if op in (b'm', b'l')]
    assert any(a == [11.49, 14] and b == [61.49, 14] for a, b in zip(points, points[1:]))
    if n == 0:
        assert any(abs(float(args[0])/mm-274.02)<.001 and abs(float(args[3])/mm-128.5)<.001
                   for args, op in commands if op == b'cm')
    else:
        for x in (11.49, 285.51):
            for y in (52, 180.5):
                assert [x, y] in points
print(pdf)
