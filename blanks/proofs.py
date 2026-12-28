"""Render actual face-up Gerber geometry in the proposed four-material palette."""

import cairocffi as cairo
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

from boards import AFTER_DARK, COUPON, PANELS, dimensions
from sizes import mount_size, outlines

from boardkit.artwork import BLACK, CU, GOLD, WHITE, U

NAMES = {
    "bruitale-14hp": ("BRU(I)TALE", "Resonance"),
    "compactor-12hp": ("Compactor", "Compression"),
    "jackhammer-8hp": ("Jackhammer", "Impact"),
    COUPON: ("Finish coupon", "Detail samples"),
}
PAPER = "#e6e5df"


def materials(face, fab=AFTER_DARK):
    covered = CU if fab == AFTER_DARK else "#1c1d1e"
    return [
        (covered, face["Cu"]),
        (GOLD, face["Cu"] & face["Mask"]),
        (WHITE, face["SilkS"]),
    ]


def contours(r):
    for p in r.each_merged():
        yield [(v.x / U, v.y / U) for v in p.each_point_hull()]
        for i in range(p.holes()):
            yield [(v.x / U, v.y / U) for v in p.each_point_hole(i)]


def color(ctx, value):
    ctx.set_source_rgb(*(x / 255 for x in bytes.fromhex(value[1:])))


def render_board(ctx, name, face, fab=AFTER_DARK, *, back=False):
    w, h, slots = dimensions(name, fab)
    color(ctx, BLACK)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    for box in outlines(name, w, h):
        ctx.rectangle(*box)
    ctx.fill()
    color(ctx, PAPER)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    mw, mh = mount_size(name)
    d = (mw - mh) / 2
    ctx.set_line_width(mh)
    for x, y in slots:
        if back:
            x = w - x
        ctx.move_to(x - d, y)
        ctx.line_to(x + d, y)
    ctx.stroke()
    for col, r in materials(face, fab):
        color(ctx, col)
        for points in contours(r):
            ctx.move_to(*points[0])
            for xy in points[1:]:
                ctx.line_to(*xy)
            ctx.close_path()
        ctx.fill()


def preview(name, faces, path, scale=12, fab=AFTER_DARK):
    w, h, _ = dimensions(name, fab)
    surface = cairo.ImageSurface(
        cairo.FORMAT_RGB24, round((w * 2 + 10) * scale), round((h + 7) * scale)
    )
    ctx = cairo.Context(surface)
    ctx.scale(scale, scale)
    color(ctx, PAPER)
    ctx.paint()
    ctx.translate(3.5, 3.5)
    for i, face in enumerate(faces):
        render_board(ctx, name, face, fab, back=i == 1)
        ctx.translate(w + 3, 0)
    surface.write_to_png(str(path))


def plate(boards, path):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 1900, 880)
    ctx = cairo.Context(surface)
    color(ctx, PAPER)
    ctx.paint()

    def text(x, y, label, size, bold=False):
        color(ctx, BLACK)
        ctx.select_font_face(
            "Helvetica Neue",
            cairo.FONT_SLANT_NORMAL,
            cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
        )
        ctx.set_font_size(size)
        ctx.move_to(x, y)
        ctx.show_text(label)

    text(46, 57, "Blanks de dingue", 38, True)
    text(391, 55, "3U     /     REV A     /     GERBER PROOF", 17)
    text(1688, 52, "MODUL.ARCORE", 20, True)
    color(ctx, BLACK)
    ctx.rectangle(46, 81, 1808, 1)
    ctx.fill()
    x = 46
    for name in PANELS:
        w, _h, _ = dimensions(name)
        title, rev = NAMES[name]
        text(x, 783, f"{title}   /   {rev}", 20, True)
        text(x + w * 9.8 - 39, 783, f"{PANELS[name]} HP", 17)
        for face in boards[name]:
            ctx.save()
            ctx.translate(x, 111)
            ctx.scale(4.9, 4.9)
            render_board(ctx, name, face)
            ctx.restore()
            x += w * 4.9 + 14
        x += 16
    color(ctx, "#9b9b93")
    ctx.rectangle(46, 809, 1808, 1)
    ctx.fill()
    x = 46
    for col, label in [
        (BLACK, "Black FR-4"),
        (CU, "Copper under clear mask"),
        (GOLD, "ENIG"),
        (WHITE, "White ink"),
    ]:
        color(ctx, col)
        ctx.rectangle(x, 834, 30, 16)
        ctx.fill()
        text(x + 41, 849, label, 18)
        x += ctx.text_extents(label)[4] + 77
    text(1498, 849, "Front + reverse    /    Simulated finishes", 18)
    surface.write_to_png(str(path))


def draw_pdf_board(c, name, face, left, top, page_height=A4[1]):
    """Use physical mm throughout. Reverse faces already read from the outside."""
    w, h, slots = dimensions(name)
    c.saveState()
    c.translate(left * mm, page_height - top * mm)
    c.scale(mm, -mm)
    c.setFillColor(HexColor(BLACK))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setStrokeColor(HexColor("#ffffff"))
    c.setLineCap(1)
    mw, mh = mount_size(name)
    d = (mw - mh) / 2
    c.setLineWidth(mh)
    for x, y in slots:
        if d:
            c.line(x - d, y, x + d, y)
        else:
            c.setFillColor(HexColor("#ffffff"))
            c.circle(x, y, mh / 2, stroke=0, fill=1)
    for col, r in materials(face):
        c.setFillColor(HexColor(col))
        path = c.beginPath()
        for points in contours(r):
            path.moveTo(*points[0])
            for v in points[1:]:
                path.lineTo(*v)
            path.close()
        c.drawPath(path, stroke=0, fill=1, fillMode=0)
    c.restoreState()
