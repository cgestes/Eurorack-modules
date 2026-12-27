"""Generate A4 print and assembly pages, with the original A3 circuit at the end."""

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import json, os, math
from pathlib import Path
import pymupdf as fitz
from face import holes, bore

fonts = Path(os.getenv("GUIDE_FONTS", "/System/Library/Fonts/Supplemental"))
for key, file in [
    ("book", "Arial.ttf"),
    ("strong", "Arial Bold.ttf"),
    ("display", "DIN Condensed Bold.ttf"),
]:
    pdfmetrics.registerFont(TTFont(key, str(fonts / file)))
ink = "#15262B"
teal = "#116961"
grey = "#526268"
rust = "#B04E22"
light = "#E8F0EC"
paper = "#F6F5EE"
gold = "#EDB968"
white = "#FFFFFF"
height = 297


def page(file, w, h):
    global height, doc
    height = h
    doc = Canvas(file, pagesize=(mm * w, mm * h))
    doc.setTitle("Rastouille J   /   J1.0   /   Prototype build")


def pt(x, y):
    return (x * mm, (height - y) * mm)


def rect(x, y, w, h, fill=None, stroke=None, r=0, lw=0.2):
    if fill:
        doc.setFillColor(HexColor(fill))
    if stroke:
        doc.setStrokeColor(HexColor(stroke))
    doc.setLineWidth(lw * mm)
    doc.roundRect(
        *pt(x, y + h), w * mm, h * mm, r * mm, stroke=int(bool(stroke)), fill=int(bool(fill))
    )


def line(x, y, x2, y2, color=grey, thick=0.22):
    doc.setStrokeColor(HexColor(color))
    doc.setLineWidth(mm * thick)
    doc.line(*pt(x, y), *pt(x2, y2))


def text(x, y, s, sz=10, color=ink, font="book", align="left", limit=None):
    doc.setFillColor(HexColor(color))
    doc.setFont(font, sz)
    if limit:
        assert pdfmetrics.stringWidth(s, font, sz) < limit * mm, (
            s,
            pdfmetrics.stringWidth(s, font, sz) / mm,
        )
    {"left": doc.drawString, "center": doc.drawCentredString, "right": doc.drawRightString}[align](
        *pt(x, y), s
    )


def para(x, y, s, width=80, sz=10, step=5.1, col=ink):
    words = s.split()
    acc = ""
    for word in words:
        line = (acc + " " + word).strip()
        if pdfmetrics.stringWidth(line, "book", sz) > width * mm:
            text(x, y, acc, sz, col)
            y += step
            acc = word
        else:
            acc = line
    if acc:
        text(x, y, acc, sz, col)
    return y


def art(f, x, y, w, h):
    doc.drawImage("review/" + f + ".png", *pt(x, y + h), mm * w, mm * h, mask="auto")


def head(index, title, sub):
    text(15, 15, "MODUL.ARCORE    /    RASTOUILLE J", 9, teal, "strong")
    text(195, 15, "J1.0     •     12 HP     /     PROTOTYPE", 9, grey, "strong", "right")
    line(15, 19, 195, 19, ink, 0.35)
    text(15, 33, title, 32, ink, "display")
    text(15, 41, sub, 10, grey, limit=180)
    line(15, 279, 195, 279)
    text(
        15,
        285,
        "RASTOUILLE J      /      S7.5 MAIN + CORE R1 68 Ω      /      J6 ONLY",
        8,
        grey,
        "strong",
    )
    text(195, 285, f"{index:02}    /    05", 9, teal, "strong", "right")


def h(x, y, label):
    text(x, y, label, 14, teal, "strong")


def row(y, items, xs, header=False):
    if header:
        rect(15, y - 5.3, 180, 7.8, light)
    else:
        line(15, y + 2.6, 195, y + 2.6, "#D6E0DD", 0.2)
    for i, (x, v) in enumerate(zip(xs, items)):
        text(
            x,
            y,
            v,
            8.65 if header else 9.2,
            teal if header else ink,
            "strong" if header or i == 0 else "book",
            limit=([*xs, 196][i + 1] - x - 0.7),
        )


def picpage():
    page("tmp/pdfs/overview.pdf", 240, 162)
    rect(0, 0, 240, 162, paper)
    art("Assembly", 10, 10, 66.9, 141.85)
    text(87, 17, "MODUL.ARCORE     /     PROTOTYPE    J1.0", 10, teal, "strong")
    text(87, 34, "RASTOUILLE J", 42, ink, "display")
    text(87, 44, "12 HP     /     X   Y   TWIST   HOLD     /     CV 5 + CV 6", 12, ink, "strong")
    line(87, 50, 229, 50, teal, 0.5)
    text(87, 59, "01    REAR ASSEMBLY", 9, teal, "strong")
    text(161, 59, "02    BACK COPPER", 9, teal, "strong")
    art("Board-rear", 83.7, 62.2, 74.9, 41.32)
    art("B-Cu", 161, 64, 68, 37.52)
    text(87, 109, "Viewed from the cable side", 8.5, grey)
    text(161, 109, "Viewed through the front", 8.5, grey)
    text(87, 124, "58 × 32 mm    /    2 layers    /    8 ground vias", 14, ink, "strong")
    text(87, 134, "Use Core J6 in place of X. Fit 68 Ω at Core R1.", 11, ink)
    text(87, 150, "Panel hardware illustrated    •    Physical fit pending", 9, grey)
    doc.save()
    with fitz.open("tmp/pdfs/overview.pdf") as pdf:
        pdf[0].get_pixmap(matrix=fitz.Matrix(2.2, 2.2)).save("review/Rastouille-J.png")


picpage()
page("tmp/pdfs/guide.pdf", 210, 297)
head(
    1,
    "12 HP panel fit",
    "Print this page on A4 at 100%. Disable page scaling and check the 50 mm line before using the template.",
)
x, y = 25, 57
text(x, 51, "CUT TEMPLATE    /    FRONT    1:1", 9, teal, "strong")
text(125, 51, "ASSEMBLY STUDY    /    1:1", 9, teal, "strong")
rect(x, y, 60.6, 128.5, None, ink)
art("Assembly", 125, y, 60.6, 128.5)
for name, a, b, u, v in holes + [bore]:
    rect(x + a - u / 2, y + b - v / 2, u, v, None, ink, v / 2, 0.15)
    line(x + a - 0.8, y + b, x + a + 0.8, y + b, grey, 0.1)
    line(x + a, y + b - 0.8, x + a, y + b + 0.8, grey, 0.1)
text(x + 30.3, y + 47, "Ø41.0", 12, ink, "strong", "center")
text(x + 30.3, y + 61, "30.30  ×  54.00", 8, grey, "strong", "center")
text(x + 30.3, y + 83, "Ø2.5  ON  32.5  SQUARE", 8, grey, "strong", "center")
text(x + 30.3, y + 102, "Ø6.4", 9, grey, "strong", "center")
text(x + 30.3, y + 117, "38.00  BETWEEN JACKS", 8, grey, "strong", "center")
line(x + 5.3, 195, x + 55.3, 195, ink, 0.35)
for dx in range(0, 51, 10):
    line(x + 5.3 + dx, 193, x + 5.3 + dx, 197, ink, 0.25)
text(x + 30.3, 202, "50 mm", 9, ink, "strong", "center")
text(155.3, 195, "60.6 × 128.5 × 1.6 mm", 10, ink, "strong", "center")
text(155.3, 201, "Black mask, ENIG, white silk", 9, grey, "book", "center")
h(15, 216, "Check the rear body")
para(
    15,
    224,
    "All coordinates are in mm from the front upper left. Check the actual stick and four fixing holes. The narrowest web beside the bore is 1.23 mm. The side pot may leave only 0.9 mm before its terminals and wires.",
    83,
)
para(
    15,
    254,
    "Use a backing support while fitting. Verify the screw thread, head and engagement on the sample. Avoid countersinking the thin web.",
    83,
    9.5,
)
h(110, 216, "Check full travel")
para(
    110,
    224,
    "Move the actual grip beside patched modules. A 50 mm arm at 25° puts the grip edge about 8.3 mm beyond the panel. Allow extra room for fingers. Test every direction and twist.",
    84,
)
para(
    110,
    254,
    "Reserve 33.5 mm behind the face plus wiring. Confirm the lid clears the handle. The STEP model omits the cable, plug and hand.",
    84,
    9.5,
)
doc.showPage()
head(
    2,
    "Assembly and flying leads",
    "Rear view below. Insert the joystick wires from this side and solder on the jack side. The square pad is pin 1.",
)
art("Board-rear", 17, 45, 176, 97.10)
xs = [18, 51, 82, 121]
row(149, ["WIRE GROUP", "FUNCTION", "PADS 1 / 2 / 3", "REAR VIEW, LEFT TO RIGHT"], xs, True)
for i, r in enumerate(
    [
        ("J204", "X tilt", "REF3 / X / GND", "G   W   +     •     right raises X"),
        ("J205", "Y tilt", "REF3 / Y / GND", "G   W   +     •     up raises Y"),
        ("J206", "Twist", "REF3 / Z / GND", "G   W   +     •     clockwise raises Z"),
        ("J207", "Hold cap", "Feed / MOD4", "4   F     •     isolated, normally open"),
    ]
):
    row(158 + 8 * i, r, xs)
h(15, 198, "Identify each track")
para(
    15,
    206,
    "Measure the two fixed ends for about 10 kΩ. The wiper varies to both ends as you move one axis. Wire G to the low end and + to the high end. Check direction and swap only the fixed ends if reversed.",
    83,
)
para(
    15,
    235,
    "Fit the JST and eight resistors on the rear first. Check for bridges. Use light insulated lacing through the five Ø1.35 holes to anchor the leads. Leave flexible service loops away from the gimbal.",
    83,
    9.6,
)
h(110, 198, "Fit the hardware")
para(
    110,
    206,
    "Verify the two cap leads close only when pressed. Neither lead goes to ground. If a separate resistive sensor is fitted instead, insulate both cap leads. This face has no pressure-pad mount.",
    84,
)
para(
    110,
    235,
    "Seat the stick behind the face. Fit J202 and J203 on the front of the PCB. Align both jacks in the panel, snug their nuts, then solder the six tabs. The jack shoulders set the gap. Check for stress on the board.",
    84,
    9.6,
)
doc.showPage()
head(
    3,
    "Routing and parts",
    "Both views look through the front. Gold shows copper. STEP stick and jack bodies are approximate.",
)
for x, side, title in [
    (15, "F", "FRONT     /     JACKS AND REF3"),
    (108, "B", "BACK     /     SMD AND SIGNALS"),
]:
    text(x, 52, title, 9, teal, "strong")
    art(side + "-Cu", x, 56, 87, 48)
text(
    15,
    114,
    "58 × 32 mm PCB    /    49 connected pads    /    8 ground vias    /    No signal vias",
    10,
    ink,
    "strong",
)
para(
    15,
    122,
    "The PCB starts 1.3 mm from the left edge and 86 mm down in front view. Both jacks align at y = 101 mm. Wire entries sit at y = 90.2 mm. Keep bare terminals clear of the rack rails and adjacent modules.",
    177,
    9.6,
)
xs = [18, 54, 67, 128]
row(141, ["LOCATION", "QTY", "FIT", "NOTES"], xs, True)
parts = [
    ("Panel", "1", "JH-D400X-R4, 3 × 10 kΩ", "Isolated cap switch, check travel"),
    ("J201", "1", "BM14B-SRSS-TB", "JST SH vertical, rear"),
    ("J202, J203", "2", "PJ301M-12 / WQP518MA", "3.5 mm switched mono, 10 mm"),
    ("J204–J207", "11", "28 AWG flexible leads", "3 leads per axis + 2 switch wires"),
    ("R201, R202", "2", "2.21 kΩ, 0.1%", "0603, series tip"),
    ("R203, R204", "2", "390 kΩ, 1%", "0603, switched normal"),
    ("R205, R206", "2", "1.2 MΩ, 1%", "0603, sense pull-up"),
    ("R207, R208", "2", "22 kΩ / 47 kΩ, 1%", "0603, one each in that order"),
    ("J6 to J201", "1", "JST SH 14-way harness", "Pin 1 to 1 through pin 14 to 14"),
    ("Core R1", "1", "68 Ω, 1%", "0603, replace existing 330 Ω"),
]
for i, r in enumerate(parts):
    row(150 + 8 * i, r, xs)
h(15, 239, "J6 cable continuity")
text(
    15,
    248,
    "01   REF3       02   MOD1       03   MOD2       04   MOD3       05   MOD4       06   GND       07   XD5",
    9.4,
    ink,
    "strong",
)
text(
    15,
    255,
    "08   BIAS_X    09   XD6          10   GND          11   CV5          12   GND          13   CV6       14   GND",
    9.4,
    ink,
    "strong",
)
para(
    15,
    266,
    "Disconnect both ends and meter all 14 conductors for continuity and shorts. Check the pin 1 marks on both boards. J replaces X. Connect or remove only with rack and USB power off. Leave J4 free.",
    180,
    9.5,
)
doc.showPage()
head(
    4,
    "Core rework and first power",
    "For an S7.5 Core and Panel together. Keep the outputs and rear cable disconnected during initial checks.",
)
rect(15, 49, 180, 30, light)
text(20, 59, "01    /    Replace Core R1 with 68 Ω, 1%, 0603", 14, teal, "strong")
para(
    20,
    67,
    "Find R1 on the rear just below U2. Its centre is 27.08 mm from the left in rear view and 29.10 mm from the top. KiCad coordinates are X 113.30, Y 69.10. Replace the existing part once.",
    170,
    9.6,
)
h(15, 92, "Verify the reference")
para(
    15,
    100,
    "On an existing Core, inspect the replacement and check for shorts before powering. On a new build, complete the S7.5 rail and protection checks first. Start with current limiting and no accessory.",
    83,
)
para(
    15,
    130,
    "Power down. Connect J6 to J201. Scope REF3 at the + pad against G on J204 at start-up and while moving every axis with the display active. Stop if regulation drops or ripple disturbs adjacent controls.",
    83,
    9.8,
)
h(110, 92, "Check the raw readings")
para(
    110,
    100,
    "Use the S7.5 diagnostic in IDLE. The four MOD percentages are X, Y, twist and cap. Record both endpoints and the returned centre of each axis. Check for monotonic travel and repeatable release.",
    84,
)
para(
    110,
    130,
    "The cap should read near 0% open and 68% pressed. The 32-corner model predicts 2.00–2.07 V closed with a stable reference. Allow for contact bounce. The test image reports position only.",
    84,
    9.8,
)
line(15, 160, 195, 160)
h(15, 172, "Check both CV inputs")
para(
    15,
    180,
    "Try no plugs, each jack by itself and both together, including grounded tips. Verify that plug indicators settle and that a patched 0 V appears near zero. Move the stick throughout the test.",
    178,
)
para(
    15,
    196,
    "In CLOCK, assign C5 and C6 to two lanes. Begin low and apply counted 0–5 V pulses after presence settles. Compare RISES to the source count and check LATE stays at zero. Repeat at 100 µs high and low.",
    178,
)
rect(15, 212, 180, 41, paper)
text(20, 222, "Calculated reference margin", 13, ink, "strong")
para(
    20,
    230,
    "At the low supply corner the stock 330 Ω feed falls short by 0.89 mA. With 68 Ω the steady shunt budget is 0.46–8.47 mA with J, up to 9.26 mA without an accessory. Verify noise, start-up and the real load before a production run.",
    168,
    9.6,
)
para(
    15,
    264,
    "J is passive. The separate J1 looper runs on the main Pico after diagnostic checks. Verify timing and output levels on the bench. The next sheet is the native circuit drawing.",
    178,
    9.6,
)
doc.save()
with fitz.open("tmp/pdfs/guide.pdf") as pdf, fitz.open("review/Schematic.pdf") as sch:
    assert len(pdf) == 4 and len(sch) == 1
    pdf.insert_pdf(sch)
    pdf.set_toc(
        [
            [1, t, n + 1]
            for n, t in enumerate(
                ["Print 1:1", "Joystick wiring", "Routing and BOM", "Core R1 and test", "Schematic"]
            )
        ]
    )
    pdf.save("review/Rastouille-J-build.pdf", deflate=True, garbage=4)
with fitz.open("review/Rastouille-J-build.pdf") as pdf:
    for i, words in enumerate(["50 mm", "J207", "R201", "27.08", "J201"]):
        assert words in pdf[i].get_text(), words
    frames = [
        f
        for f in pdf[0].get_drawings()
        if abs(f["rect"].width / mm - 60.6) < 0.005 and abs(f["rect"].height / mm - 128.5) < 0.005
    ]
    assert len(frames) == 1
