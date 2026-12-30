"""Front artwork and 1:1 mechanical templates. Dimensions are millimetres."""

from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor

from face import FACE, REV, HEIGHT, WIDTH, parts
from verify import check, rear, BODY, PIXELS

PAPER = "#ffffff"
DARK = "#131617"
INK = "#152930"
MUTED = "#4c636b"
SEA = "#006e67"
RUST = "#ba4927"
PALE = "#eff4f4"
GOLD = "#f4bf62"
ORIGIN = (420 - WIDTH) / 2
STEM = "BB64-FP-" + REV


def label(x, y, t, size=2.7, color=INK, bold=False, center=False):
    pdf.saveState()
    pdf.translate(x, y)
    pdf.scale(1, -1)
    pdf.setFillColor(HexColor(color))
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    (pdf.drawCentredString if center else pdf.drawString)(0, 0, t)
    pdf.restoreState()


def stroke(color, w):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(w)


def rect(x, y, w, h, fill=None, r=0, border=None, weight=0.16):
    if fill:
        pdf.setFillColor(HexColor(fill))
    if border:
        stroke(border, weight)
    pdf.roundRect(x, y, w, h, r, fill=int(bool(fill)), stroke=int(bool(border)))


def line(x, y, u, v, color, w=0.18):
    stroke(color, w)
    pdf.line(x, y, u, v)


def cross(x, y, r, col=SEA):
    line(x - r, y, x + r, y, col, 0.12)
    line(x, y - r, x, y + r, col, 0.12)


def polygon(vertices, fill, border=None):
    path = pdf.beginPath()
    for i, (x, y) in enumerate(vertices):
        (path.moveTo if i == 0 else path.lineTo)(x, y)
    path.close()
    if fill:
        pdf.setFillColor(HexColor(fill))
    if border:
        stroke(border, 0.15)
    pdf.drawPath(path, stroke=int(bool(border)), fill=int(bool(fill)), fillMode=0)


def plate(art):
    rect(0, 0, WIDTH, HEIGHT, DARK if art else PAPER, 0, None if art else INK)
    if art:
        for layer, col in [("F_Cu", "#3f3023"), ("F_Mask", GOLD), ("F_Silkscreen", "#fffdf2")]:
            for points in plots[layer]:
                polygon(points, col)
    for x, y in slots:
        rect(x - 2.5, y - 1.625, 5, 3.25, PAPER, 1.625, None if art else INK)
        if not art:
            cross(x, y, 1.2)
    for p in parts.values():
        d, x, y = p["hole"], p["x"], p["y"]
        rect(x - d / 2, y - d / 2, d, d, PAPER, d / 2, None if art else INK)
        if not art:
            cross(x, y, min(1.7, d * 0.28))
    polygon(window.exterior.coords, PAPER, None if art else INK)
    if not art:
        label(41.45, 51, "DISPLAY", 3.1, SEA, True, True)
        label(41.45, 56.2, "71.28 x 53.76 mm   /   R1", 2.9, MUTED, False, True)
        label(41.45, 61.3, "Remove this area", 2.8, MUTED, False, True)


def scale(x):
    for pos in range(11):
        u = x + pos * 10
        line(u, 287, u, 284 if pos % 5 == 0 else 285.5, INK, 0.22)
    line(x, 287, x + 100, 287, INK, 0.22)
    label(x + 104, 288, "100 mm    /    Print at 100% without scaling.", 2.75, INK, True)


def setup():
    pdf.scale(mm, -mm)
    pdf.translate(0, -297)
    pdf.setLineCap(1)


def template(tile=None):
    setup()
    large = tile is None
    x = ORIGIN if large else 16
    width = WIDTH if large else 178
    dx = 0 if large or tile == 0 else WIDTH - width
    text_x = x + 25 if tile == 1 else x
    label(text_x, 10.6, "BAMBAM", 4.4, INK, True)
    label(text_x + 25, 10.6, "64 HP    /    BB64-FP    /    " + REV, 2.95, MUTED, True)
    label(text_x + 83, 10.6, "1:1    FRONT", 2.8, SEA, True)
    if large:
        label(
            x + 234, 10.6, "324.82 x 128.50 mm     /     1.60 mm FR4     /     A3", 2.98, INK, True
        )
    else:
        label(
            text_x + 113,
            10.6,
            "A4    " + ("LEFT   1/2" if tile == 0 else "RIGHT   2/2"),
            2.8,
            INK,
            True,
        )
    for art, top in [(True, 16), (False, 154)]:
        pdf.saveState()
        mask = pdf.beginPath()
        mask.rect(x - 0.15, top - 0.15, width + 0.3, HEIGHT + 0.3)
        pdf.clipPath(mask, fill=0, stroke=0)
        pdf.translate(x - dx, top)
        plate(art)
        pdf.restoreState()
    label(text_x, 150.5, "1:1    CUT TEMPLATE", 2.9, SEA, True)
    if large:
        label(
            x + 43,
            150.5,
            "Front view   /   Centre marks locate the openings. The two drawings share the same origin along the left edge.",
            2.85,
            MUTED,
        )
        label(
            x + 234,
            150.5,
            "99 controls incl. 18 lit keys    /    4 slots    /    1 window",
            2.85,
            INK,
            True,
        )
        label(x + 231, 288, "Check the rule before making a full-width mock-up.", 2.9, MUTED)
    else:
        # Either page may be laid on top. Keep a little paper on both sides of each cross.
        cx = x + WIDTH / 2 - dx
        for y in (12.6, 149.2, 286.1):
            cross(cx, y, 2.35, RUST)
        label(
            text_x + 36,
            150.5,
            "Trim the inner margin. Overlap the pages and align all three red crosses.",
            2.75,
            MUTED,
        )
    scale(text_x)
    pdf.showPage()


def envelopes(detail=False):
    rect(0, 0, WIDTH, HEIGHT, PAPER, 0, INK)
    for y in [0, 119.25]:
        rect(0, y, WIDTH, 9.25, PALE)
    line(0, 9.25, WIDTH, 9.25, MUTED)
    line(0, 119.25, WIDTH, 119.25, MUTED)
    for x, y in slots:
        rect(x - 2.5, y - 1.625, 5, 3.25, PAPER, 1.625, INK)
    for ref, shape in rear().items():
        if ref == "LCD":
            polygon(shape.exterior.coords, "#d7e8e5", SEA)
            x, y, r, b = BODY
            rect(x, y, r - x, b - y, None, 0, MUTED, 0.12)
            polygon(window.exterior.coords, PAPER, SEA)
            x, y, r, b = PIXELS
            rect(x, y, r - x, b - y, PALE, 0, MUTED, 0.1)
            if not detail:
                label(41.45, 51, "3.5 in    /    DISPLAY", 3.4, SEA, True, True)
                label(41.45, 56.4, "Housing 76.9 x 63.9 mm", 3, INK, False, True)
                label(41.45, 61.4, "Active area 70.08 x 52.56 mm", 3, INK, False, True)
                label(41.45, 87, "Check ribbon exit", 2.55, SEA, True, True)
            continue
        p = parts[ref]
        x, y, k, d = p["x"], p["y"], p["type"], p["hole"]
        color = {
            "key": "#f6dfcf",
            "encoder": "#c3deda",
            "pot": "#d4e4e6",
            "jack": "#e9edf0",
            "switch": "#e0e3e3",
        }[k]
        polygon(shape.exterior.coords, color, MUTED)
        rect(x - d / 2, y - d / 2, d, d, PAPER, d / 2, INK, 0.12)
        if detail and p["cap"] and p["type"] != "key":
            r = p["cap"] / 2
            rect(x - r, y - r, 2 * r, 2 * r, None, r, SEA, 0.12)
        if k == "key":
            # The integral actuator sits inside the translucent keycap.
            rect(x - 2.75, y - 2.75, 5.5, 5.5, "#ffda8b", 2.75, RUST, 0.10)
        label(x, y + 0.65, ref, 1.72, INK, True, True)


def study():
    setup()
    x = ORIGIN
    label(x, 11, "BAMBAM", 4.4, INK, True)
    label(x + 25, 11, "64 HP    /    BB64-FP    /    " + REV, 2.95, MUTED, True)
    label(x + 91, 11, "1:1    MECHANICAL FIT", 2.9, SEA, True)
    label(
        x + 192, 11, "Rear envelopes seen through the front. Keep the display on the left.", 3, INK
    )
    pdf.saveState()
    pdf.translate(x, 16)
    envelopes()
    pdf.restoreState()
    label(
        x,
        151,
        "Grey bands mark the rails. Tinted shapes reserve space behind the panel. Gold centres show the LEDs inside the keys.",
        3.1,
        MUTED,
    )
    label(
        x,
        157,
        "All dimensions are nominal. Check the real parts and case before ordering a plate.",
        3.1,
        INK,
        True,
    )
    panels = [
        (
            "01   /   Illuminated keys",
            20,
            106,
            [
                "Test Shift and Play while turning encoder 1.",
                "Each of the 18 keys contains its own LED.",
                "Check the 5.5 mm actuator under a translucent",
                "cap for free travel, height and uniform light.",
            ],
        ),
        (
            "02   /   Display edge",
            79.1,
            83.5,
            [
                "Newhaven NHD-3.5-320240JF-ASXP. The",
                "nominal margin is 0.60 mm on each straight edge.",
                "Check the viewing angle, retainer, ribbon bend",
                "and access to View and encoder 4.",
            ],
        ),
        (
            "03   /   Mono key",
            310.8,
            85.3,
            [
                "Centre the 10 mm illuminated cap in the",
                "10.5 mm opening. Press it off centre and",
                "check the light from a playing angle with",
                "the PEAK and R sockets both patched.",
            ],
        ),
    ]
    for i, (title, cx, cy, notes) in enumerate(panels):
        left = x + 110 * i
        line(left, 164, left + 104, 164, SEA, 0.4)
        label(left, 171, title, 3.8, INK, True)
        label(left + 94, 171, "3x", 3, SEA, True)
        pdf.saveState()
        clip = pdf.beginPath()
        clip.rect(left, 175, 104, 68)
        pdf.clipPath(clip, stroke=0)
        pdf.translate(left + 52, 209)
        pdf.scale(3, 3)
        pdf.translate(-cx, -cy)
        envelopes(True)
        pdf.restoreState()
        rect(left, 175, 104, 68, None, 0, MUTED)
        for j, t in enumerate(notes):
            label(left, 250 + 5 * j, t, 3.42, INK)
    label(x, 276, "Nominal rim gaps with 10 mm knobs and plugs", 3.2, SEA, True)
    label(
        x + 94,
        276,
        "Voice knobs   9.10 mm       /       Key to plug   5.06 mm       /       Plug to plug   4.73 mm",
        3.2,
        INK,
    )
    scale(x)
    pdf.showPage()


if __name__ == "__main__":
    window, slots, plots = check()
    for size, width in [("A3", 420), ("A4", 210)]:
        pdf = canvas.Canvas(
            str(FACE / f"{STEM}-{size}.pdf"), pagesize=(width * mm, 297 * mm), invariant=True
        )
        pdf.setTitle("BAMBAM 64 HP / " + REV + " / " + size + " actual size")
        if size == "A3":
            template()
            study()
        else:
            template(0)
            template(1)
        pdf.save()
