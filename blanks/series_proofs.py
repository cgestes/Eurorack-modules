"""View the exported faces as pairs, and print duplex sets at physical size."""

import math
import re

import cairocffi as cairo
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from boards import COUPON, PANELS, dimensions
from proofs import NAMES, PAPER, color, draw_pdf_board, plate, render_board
from sizes import DESIGNS, LA_VIE, STRIPS
from verify import require

from boardkit.artwork import BLACK, CU, GOLD, WHITE

RUST = "#974320"
MUTED = "#575854"
WIDTH = 2150
PNG_GROUPS = tuple(
    [n for n, (hp, *_) in DESIGNS.items() if lo <= hp <= hi]
    for lo, hi in [(1, 7), (10, 18), (20, 24)]
)


CATALOG = {
    **DESIGNS,
    **{n: (hp, *NAMES[n], dimensions(n)[0], "") for n, hp in PANELS.items()},
    COUPON: (0, *NAMES[COUPON], dimensions(COUPON)[0], ""),
}
GROUPS = [
    PNG_GROUPS[0],
    ["jackhammer-8hp", "incinerator-10hp", "compactor-12hp", "bruitale-14hp"],
    ["wrecking-ball-16hp", "meat-grinder-18hp", COUPON],
    PNG_GROUPS[2],
]
SHEET_TITLES = [
    "1 - 7 HP",
    "8 / 10 / 12 / 14 HP",
    "16 / 18 HP + finish coupon",
    "20 / 24 HP",
]


def feature(boards, folder):
    """Orient the long inscription left to right for viewing on screen."""
    name = LA_VIE
    surface, ctx = sheet(
        "La vie c'est bam bam    /    2 HP",
        "MODUL.ARCORE     /     9.8 × 128.5 mm     /     3U",
        563,
    )
    mag = (WIDTH - 98) / 128.5
    for side, face in enumerate(boards[name]):
        ctx.save()
        ctx.translate(WIDTH - 49, 122 + side * 179)
        ctx.rotate(math.pi / 2)
        ctx.scale(mag, mag)
        render_board(ctx, name, face)
        ctx.restore()
    surface.write_to_png(str(folder / name / "landscape.png"))


def txt(ctx, x, y, text, pt=21, bold=False, col=BLACK, align=0):
    color(ctx, col)
    ctx.select_font_face(
        "Helvetica Neue",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    ctx.set_font_size(pt)
    ctx.move_to(x - align * ctx.text_extents(text)[4], y)
    ctx.show_text(text)


def sheet(title, subheading, h):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, WIDTH, h)
    ctx = cairo.Context(surface)
    color(ctx, PAPER)
    ctx.paint()
    txt(ctx, 49, 66, title, 43, True)
    txt(ctx, WIDTH - 49, 62, subheading, 21, True, RUST, 1)
    color(ctx, BLACK)
    ctx.rectangle(49, 92, WIDTH - 98, 2)
    ctx.fill()
    color(ctx, "#aaa9a1")
    ctx.rectangle(49, h - 77, WIDTH - 98, 1)
    ctx.fill()
    x = 49
    for ink, label in [
        (BLACK, "Black FR-4"),
        (CU, "Copper under clear mask"),
        (GOLD, "ENIG"),
        (WHITE, "White ink"),
    ]:
        color(ctx, ink)
        ctx.rectangle(x, h - 48, 33, 18)
        ctx.fill()
        txt(ctx, x + 45, h - 31, label, 20)
        x += ctx.text_extents(label)[4] + 89
    txt(
        ctx,
        WIDTH - 49,
        h - 31,
        "Front + reverse    /    Gerber geometry, simulated finishes",
        20,
        False,
        MUTED,
        1,
    )
    return surface, ctx


def pairs(boards, groups, path, narrow):
    h = 998 if narrow else 1536
    surface, ctx = sheet(
        "Blanks de dingue    /    " + ("1 - 7 HP" if narrow else "10 - 24 HP"),
        "MODUL.ARCORE     /     REV A     /     3U",
        h,
    )
    for row, group in enumerate(groups):
        top = 126 + row * 668
        inner = 11 if narrow else 14
        outer = 36 if narrow else 48
        available = WIDTH - 98 - (len(group) - 1) * outer - len(group) * inner
        mag = available / sum(2 * DESIGNS[n][3] for n in group)
        x = 49
        for n in group:
            hp, title, reverse, w, _ = DESIGNS[n]
            span = 2 * w * mag + inner
            for i, face in enumerate(boards[n]):
                ctx.save()
                ctx.translate(x + i * (w * mag + inner), top)
                ctx.scale(mag, mag)
                render_board(ctx, n, face)
                ctx.restore()
            y = top + 128.5 * mag
            if narrow:
                mid = x + span / 2
                txt(
                    ctx,
                    mid,
                    y + 37,
                    "La vie" if n == LA_VIE else title,
                    20.5,
                    True,
                    BLACK,
                    0.5,
                )
                txt(ctx, mid, y + 65, reverse, 19.5, False, MUTED, 0.5)
                txt(ctx, mid, y + 97, f"{hp} HP", 18.5, True, RUST, 0.5)
            else:
                txt(ctx, x, y + 35, title + "    /    " + reverse, 23, True)
                txt(ctx, x + span, y + 35, f"{hp} HP", 21, True, RUST, 1)
            x += span + outer
    surface.write_to_png(str(path))


def closeup(boards, path):
    surface, ctx = sheet(
        "Three strips    /    1 HP",
        "MODUL.ARCORE     /     5.0 × 128.5 mm     /     3U",
        856,
    )
    mag = (WIDTH - 322) / 128.5
    for j, n in enumerate(STRIPS):
        y = 131 + j * 219
        for i, face in enumerate(boards[n]):
            txt(ctx, 50, y + 48, DESIGNS[n][i + 1], 32, True, BLACK if not i else RUST)
            ctx.save()
            ctx.translate(268, y + 5 * mag)
            ctx.rotate(-math.pi / 2)
            ctx.scale(mag, mag)
            render_board(ctx, n, face)
            ctx.restore()
            y += 85
    surface.write_to_png(str(path))


def positions(group):
    # Equal gaps on each sheet. Reserve space below even a 5 mm strip for its caption.
    gap = (267 - sum(CATALOG[n][3] for n in group)) / (len(group) - 1)
    x = 15
    for n in group:
        w = CATALOG[n][3]
        yield n, x, w
        x += w + gap


def paper(boards, path):
    page = landscape(A4)
    c = Canvas(str(path), pagesize=page, pageCompression=1, invariant=1)
    c.setTitle("Blanks de dingue  /  Full collection  /  1:1 print proof")
    c.setAuthor("MODUL.ARCORE")
    c.setViewerPreference("PrintScaling", "None")

    def label(x, y, s, pt, bold=False, ink=BLACK, align=0):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", pt)
        c.setFillColor(HexColor(ink))
        c.drawString(x * mm - c.stringWidth(s) * align, page[1] - y * mm, s)

    def line(x, y, dx, dy, z=0.16, col=BLACK):
        c.setLineWidth(z * mm)
        c.setStrokeColor(HexColor(col))
        c.line(x * mm, page[1] - y * mm, (x + dx) * mm, page[1] - (y + dy) * mm)

    for row, group in enumerate(GROUPS):
        for side in range(2):
            label(15, 15, "Blanks de dingue", 20, True)
            label(83, 14.4, "MODUL.ARCORE    /    REV A    /    3U", 8.4, True, MUTED)
            label(
                282,
                15,
                ["Fronts", "Reverses"][side] + f"     /     {row * 2 + side + 1} of 8",
                12,
                True,
                RUST,
                1,
            )
            line(15, 20, 267, 0, 0.24)
            label(
                15,
                26.5,
                "Print A4 landscape at 100% actual size. For duplex, flip on the short edge. Check the 100 mm scale before cutting.",
                8.8,
                False,
                MUTED,
            )
            label(
                282,
                26.5,
                SHEET_TITLES[row],
                9,
                True,
                BLACK,
                1,
            )
            for name, left, w in positions(group):
                x = 297 - left - w if side else left
                draw_pdf_board(c, name, boards[name][side], x, 33, page_height=page[1])
                mid = x + w / 2
                hp = CATALOG[name][0]
                title = CATALOG[name][side + 1]
                if name == COUPON:
                    label(mid, 84, title, 10, True, BLACK, 0.5)
                    label(mid, 90, "40.3 x 43.0 mm", 8.5, True, RUST, 0.5)
                    notes = (
                        [
                            "Black FR-4, copper, gold, ink.",
                            "Look for four separate lines",
                            "in each group. Each gap is",
                            "as wide as its labelled line.",
                        ],
                        [
                            "Top row",
                            "BRU(I)TALE and Compactor",
                            "Bottom row",
                            "Resonance and Impact",
                        ],
                    )[side]
                    for j, note in enumerate(notes):
                        label(mid, 101 + 5 * j, note, 8.2, False, MUTED, 0.5)
                    continue
                if title == "Pressure Washer":
                    title = "Washer"
                if name == LA_VIE and not side:
                    title = "La vie"
                label(mid, 168.3, title, 9 if not row else 11, True, BLACK, 0.5)
                label(mid, 173.7, f"{hp} HP", 8.6, True, RUST, 0.5)
                label(mid, 178.5, f"{w:.1f} mm", 8, False, MUTED, 0.5)
            line(15, 184, 267, 0, 0.13, "#989892")
            line(15, 197.5, 100, 0, 0.2)
            for i in range(101):
                length = 4 if not i % 10 else 2.5 if not i % 5 else 1.3
                line(15 + i, 197.5, 0, -length, 0.15 if not i % 5 else 0.09)
            label(15, 191.3, "100 mm scale", 8.7, True)
            label(
                282,
                191.2,
                "All blanks are 128.5 mm tall. Mounting rows are 122.5 mm apart.",
                9,
                True,
                BLACK,
                1,
            )
            note = (
                "1 HP strips shown after removal from their frame. Check screw head clearance."
                if row == 0
                else "Viewed from outside. Paper colours simulate the four PCB finishes."
            )
            label(282, 197.2, note, 8.7, False, MUTED, 1)
            c.showPage()
    c.save()
    check_paper(path)


def check_paper(path):
    doc = PdfReader(path)
    require(len(doc.pages) == 8, "Expected four sheet pairs")
    pattern = rb"([.\d]+) 0 0 (-[.\d]+) ([.\d]+) ([.\d]+) cm\s+[.\d ]+rg\s+n 0 0 ([.\d]+) ([.\d]+) re "
    for i, pg in enumerate(doc.pages):
        require(
            abs(float(pg.mediabox.width) / mm - 297) < 0.001
            and abs(float(pg.mediabox.height) / mm - 210) < 0.001,
            "Page size",
        )
        rects = re.findall(pattern, pg.get_contents().get_data())
        group = GROUPS[i // 2]
        require(len(rects) == len(group), "Missing panel")
        for (name, left, width), rect in zip(positions(group), rects):
            sx, sy, x, y, w, h = map(float, rect)
            require(
                abs(sx / mm - 1) < 0.00001
                and abs(sy / mm + 1) < 0.00001
                and (w, h) == (width, dimensions(name)[1]),
                name + " scale",
            )
            require(
                abs(x / mm - (297 - left - w if i % 2 else left)) < 0.001
                and abs(y / mm - 177) < 0.001,
                name + " alignment",
            )


def proofs(boards, folder):
    pairs(boards, PNG_GROUPS[:1], folder / "narrow.png", True)
    pairs(boards, PNG_GROUPS[1:], folder / "wide.png", False)
    closeup(boards, folder / "one-hp.png")
    feature(boards, folder)
    plate(boards, folder / "gerber-proof.png")
    out = folder / "output/pdf"
    out.mkdir(exist_ok=True, parents=True)
    paper(boards, out / "blanks-de-dingue-1to1.pdf")
