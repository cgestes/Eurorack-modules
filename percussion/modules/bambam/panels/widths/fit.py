"""Render 1:1 A4 grip tests from the same seven panels as the player."""
import json
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

here = Path(__file__).resolve().parent
proofs = here.parents[4] / "tmp/pdfs/core-widths"
out = here.parent / "output"
target = out / "pdf/BAMBAM-widths.pdf"
target.parent.mkdir(parents=True, exist_ok=True)
panels = json.loads((proofs / "measurements.json").read_text())
for name, source in [("BAMBAM-widths", "compare"), ("BAMBAM-64HP", "pair"),
                     ("BAMBAM-layouts", "layouts"), ("BAMBAM-blocks", "pair-blocks")]:
    (out / f"{name}.png").write_bytes((proofs / f"{source}.png").read_bytes())

pdf = Canvas(str(target), pagesize=landscape(A4), pageCompression=1, invariant=1)
pdf.setAuthor("MODUL.ARCORE")
pdf.setTitle("BAMBAM Core / Widths and voice layouts")
dark, grey, red, green = "#152825", "#495e58", "#b54426", "#046758"


def text(x, y, label, size=9, face="Helvetica", color=dark, align="left"):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(face, size)
    fn = {"left":pdf.drawString, "center":pdf.drawCentredString, "right":pdf.drawRightString}[align]
    fn(x * mm, y * mm, label)


def line(x, y, xx, yy, color=grey, weight=0.55):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.line(x * mm, y * mm, xx * mm, yy * mm)


for n, panel in enumerate(panels, 1):
    w, hp, gap = panel["w"], panel["hp"], panel["gaps"]
    heading = "PROPOSAL" if panel.get("outer") else "REFERENCE"
    text(12, 198, f"MODUL.ARCORE    /    BAMBAM CORE    /    {heading}    /    0{n}", 9, "Courier-Bold", green)
    text(285, 198, "18 fixed pots    /    4 performance pots    /    5 encoders    /    15 keys    /    16 jacks", 9, "Helvetica-Bold", grey, "right")
    line(12, 195, 285, 195)
    text(12, 185, f"{hp} HP   /   {panel['title']}", 18, "Helvetica-Bold")
    size = panel["size"].replace("″", " in")
    text(122, 185.5, f"{w:.2f} x 128.50 mm     /     {size} display", 10, "Helvetica", grey)
    text(285, 185.5, f"{hp+22} HP with 22 HP Fracas", 11, "Helvetica-Bold", green, "right")
    x, y = (297 - w) / 2, 46
    image = panel.get("flow", hp)
    pdf.drawImage(str(proofs / f"{image}.png"), x*mm, y*mm, width=w*mm, height=128.5*mm, mask="auto")
    for a, dx in ((x,-1),(x+w,1)):
        for b, dy in ((y,-1),(y+128.5,1)):
            line(a+dx*.75,b,a+dx*3.4,b)
            line(a,b+dy*.75,a,b+dy*3.4)
    line(12, 36, 285, 36)
    text(12, 30, "TRY WITH REAL PARTS", 9, "Courier-Bold", red)
    text(12, 24.5, panel["test"], 10)
    text(12, 18.5, f"Minimum edge gaps     /     pots  {gap['pot']} mm     /     encoders  {gap['encoder']} mm     /     plugs  {gap['jack']} mm", 9.5, "Helvetica-Bold")
    main = {48:11,42:11,36:10,54:12,40:12}[hp]
    macro = panel["macro"]
    text(12, 12.5, f"Try {main} mm caps on all 18 fixed pots, {macro} mm M caps, 10 mm encoders and 10 mm plugs. Leave 0.30 mm between fronts. Grip study only.", 9, "Helvetica", grey)
    text(260, 30, "PRINT AT 100%", 9, "Courier-Bold", red, "center")
    line(235, 21, 285, 21, dark, 1)
    for k in range(11):
        line(235+5*k,21,235+5*k,21+(4 if k%2==0 else 2),dark)
    text(260, 15, "50 mm between end marks", 9, "Helvetica", grey, "center")
    pdf.showPage()
pdf.save()

pages = PdfReader(target).pages
assert len(pages) == len(panels) == 7
for page, item in zip(pages, panels):
    assert item["title"] in page.extract_text()
    assert abs(page.mediabox.width/mm-297)<.01 and abs(page.mediabox.height/mm-210)<.01
    mats = [v for v, op in page.get_contents().operations if op==b"cm" and v[0]>100]
    assert len(mats)==1
    assert abs(float(mats[0][0])/mm-item["w"])<.01 and abs(float(mats[0][3])/mm-128.5)<.01
print("Verified all seven A4 drawings to within 0.01 mm in the PDF.")
