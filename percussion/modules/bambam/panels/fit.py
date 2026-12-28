"""Make one actual-size A4 landscape fit sheet per plate.

Run check.cjs --write first. The faceplate renders come from the same
millimeter coordinates as the playable instrument.
"""
import json
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

here = Path(__file__).resolve().parent
proofs = here.parents[3] / "tmp/pdfs/bambam"
output = here / "output/pdf/BAMBAM-fit.pdf"
output.parent.mkdir(parents=True, exist_ok=True)
panels = json.loads((proofs / "panels.json").read_text())
size = landscape(A4)
pdf = Canvas(str(output), pagesize=size, pageCompression=1)
pdf.setAuthor("MODUL.ARCORE")
pdf.setTitle("BAMBAM Core + Fracas / 1:1 panel fit")
dark, grey, red = "#20241f", "#525750", "#bc4626"

def text(x, y, label, pts=9, face="Helvetica", color=dark, align="left"):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(face, pts)
    method = {"left":pdf.drawString, "center":pdf.drawCentredString, "right":pdf.drawRightString}[align]
    method(x*mm, y*mm, label)

def rule(x, y, x1, y1, width=.6, color=grey):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(width)
    pdf.line(x*mm, y*mm, x1*mm, y1*mm)

checks = {
    "Scope": "Hold Tune encoder 5, release, then tap 4 for M4. Try the page keys with every jack patched. LCD housing fit is open.",
    "Compact": "Turn M1 and M2 together, then keep one hand on M4 while changing pages. Check the labels above the plugs.",
    "Fracas": "Turn B Send on Fold while tapping its switch. Try the same move on Grind without touching either adjacent pot.",
}
for n, card in enumerate(panels):
    plate, name, gap = card["plate"], card["name"], card["stats"]
    text(12, 198, "MODUL.ARCORE    /    BAMBAM CORE + FRACAS    /    78 OR 64 HP", 9, "Courier-Bold", red)
    text(285, 198, f"3U     /     PAPER FIT     /     0{n+1} OF 03", 9, "Courier-Bold", grey, "right")
    rule(12, 195, 285, 195, .65)
    text(12, 185, name.upper(), 21, "Helvetica-Bold")
    text(58, 185, f"{plate['hp']} HP", 14, "Helvetica-Bold")
    w = plate["w"]
    text(93, 185, f"{w:.2f} mm wide    /    128.50 mm tall", 10, "Helvetica", grey)
    hardware = f"{card['pots']} pots    /    {card['encoders']} encoders    /    {gap['b']} keys    /    {gap['j']} jacks"
    text(285, 185, hardware, 10, "Helvetica-Bold", dark, "right")
    x, y = (297-w)/2, 46
    pdf.drawImage(str(proofs / (name+".png")), x*mm, y*mm, width=w*mm, height=128.5*mm, mask='auto')
    for edge_x, dx in ((x,-1),(x+w,1)):
        for edge_y, dy in ((y,-1),(y+128.5,1)):
            rule(edge_x+dx*.9,edge_y,edge_x+dx*3.4,edge_y,.4)
            rule(edge_x,edge_y+dy*.9,edge_x,edge_y+dy*3.4,.4)
    rule(12, 36, 285, 36)
    text(12, 30, "TRY WITH REAL CAPS AND PLUGS", 9, "Courier-Bold", red)
    text(12, 24.7, checks[name], 9.5)
    text(12, 18.5, f"Minimum edge gaps     /     cap to cap  {gap['kk']['d']:.2f} mm     /     cap to plug  {gap['kp']['d']:.2f} mm     /     plug to plug  {gap['pp']['d']:.2f} mm", 9, "Helvetica-Bold")
    caps = {"Scope": "15 mm M caps, 12 mm pots, 10 mm encoders",
            "Compact": "12 mm pot caps, 10 mm encoders",
            "Fracas": "11 mm caps"}[name]
    text(12, 12.5, f"Use {caps} and 10 mm plugs. Core trims are 8 mm. Leave 0.30 mm between plates. For grip tests only.", 8.5, "Helvetica", grey)
    text(260, 30, "PRINT AT 100%", 9, "Courier-Bold", red, "center")
    rule(235, 21, 285, 21, 1, dark)
    for k in range(11):
        rule(235+5*k,21,235+5*k,21+(4 if k%2==0 else 2),.6,dark)
    text(260, 15, "Check 50 mm between end marks", 8.8, "Helvetica", grey, "center")
    pdf.showPage()
pdf.save()
pages=PdfReader(output).pages
assert len(pages)==len(panels)==3
for page,item in zip(pages,panels):
    assert item['name'].upper() in page.extract_text()
    assert abs(page.mediabox.width/mm-297)<.01 and abs(page.mediabox.height/mm-210)<.01
    mats=[v for v,op in page.get_contents().operations if op==b'cm' and v[0]>100]
    assert len(mats)==1
    assert abs(float(mats[0][0])/mm-item["plate"]["w"])<.01 and abs(float(mats[0][3])/mm-128.5)<.01
    print(item['name'], round(float(mats[0][0])/mm,2), "x 128.50 mm")
print(output)
