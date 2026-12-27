# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.45"]
# ///
"""Rebuild Tapage's inline face drawings. All artwork coordinates are in mm.

Use uv run panel_art.py on macOS, or point DIN_DIR at the two DIN faces
used by blanks/artwork.py. Playing and printing the HTML need neither font.
This is front-panel illustration, with no fabrication or drill layers.
"""
import math
import os
from pathlib import Path
from functools import lru_cache

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
DIN = Path(os.environ.get("DIN_DIR", "/System/Library/Fonts/Supplemental"))
GOLD, WHITE, MASK = "#f2c168", "#f7f5eb", "#101112"
SLOGAN = "DE JOUR COMME DE NUIT"


@lru_cache
def font(alternate):
    name = "DIN Alternate Bold.ttf" if alternate else "DIN Condensed Bold.ttf"
    return TTFont(DIN / name, recalcTimestamp=False)


@lru_cache
def outline(char, alternate):
    face = font(alternate)
    glyphs = face.getGlyphSet()
    glyph = glyphs[face.getBestCmap()[ord(char)]]
    pen, bounds = SVGPathPen(glyphs), BoundsPen(glyphs)
    glyph.draw(pen)
    glyph.draw(bounds)
    return pen.getCommands(), bounds.bounds


def text(word, x, y, height, width, colour=WHITE, gap=.20, space=.62, alternate=False):
    """Centre ink boxes on x and cap height on y, keeping counters and fixed gaps."""
    sy = height / font(alternate)['OS/2'].sCapHeight
    shapes = [outline(ch, alternate) for ch in word if ch != ' ']
    total = sum(b[2] - b[0] for _, b in shapes)
    fixed = (len(shapes)-1)*gap + word.count(' ')*space
    sx = (width-fixed)/total
    left = x-width/2
    pieces = [f'<g aria-label="{word}" fill="{colour}">']
    for ch in word:
        if ch == ' ':
            left += space
            continue
        d, (x0, _, x1, _) = outline(ch, alternate)
        pieces.append(f'<path d="{d}" transform="translate({left-x0*sx:.5f} {y+height/2:.5f}) scale({sx:.9f} {-sy:.9f})"/>')
        left += (x1-x0)*sx + gap
    return ''.join(pieces)+'</g>'


def stroke(d, width=.24, colour=GOLD, cap='round'):
    return f'<path d="{d}" stroke="{colour}" stroke-width="{width}" fill="none" stroke-linecap="{cap}" stroke-linejoin="round"/>'


def dot(x, y, r=.32, colour=GOLD):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}"/>'


def point(x, y):
    return f'{x:.3f} {y:.3f}'


def signature():
    # Blanks de dingue / Toil signature, using the same baseline, strokes and
    # 0.23 mm glyph gaps as CLONK/PanelFab/source/identity.py. Centred as a unit.
    yield '<g id="signature">'
    yield text('MODUL.ARCORE', -.65, 0, 3.55*.712, 19, gap=.23)
    for i in [-1, 0, 1]:
        yield dot(-12.15, 1.15*i, .4)
    yield stroke('M9.65 .70h1.7L12.60 -.55', .26)
    yield '<circle cx="13.05" cy="-.55" r=".43" stroke="#f2c168" stroke-width=".26" fill="none"/>'
    yield '</g>'


def ribbon(x, top, w, h, count, cycles=2):
    """Weave two bands of three parallel lines. Swap foreground every crossing."""
    yield f'<g class="braid" transform="translate({x} {top})">'
    pitch = .56 if count==3 else .61
    swing = (w-(count-1)*pitch)/2
    for j in range(2*cycles):
        y, dy = j*h/(2*cycles), h/(2*cycles)
        for side in (-1, 1):
            # Two cubic halves, with horizontal tangents in the x(t) profile.
            a = side*swing
            def path(offset):
                return (f'M{point(a+offset,y)}C{point(a+offset,y+dy*.39)} '
                        f'{point(-a+offset,y+dy*.61)} {point(-a+offset,y+dy)}')
            if side==1:
                yield stroke(path(0), (count-1)*pitch+.8, MASK,'butt')
            for k in range(count):
                colour = WHITE if side*(-1)**j>0 and k==0 else GOLD
                yield stroke(path((k-(count-1)/2)*pitch), .235, colour)
    yield '</g>'


def pulse_pair(x, y, w, beats):
    """Two rows show 3:2, six pulses against four at 50 percent duty."""
    for k, n in enumerate((beats, beats*3//2)):
        unit = w/(2*n)
        d = f'M{x} {y+k*1.27:.2f}'+n*f'v-.7h{unit:.4f}v.7h{unit:.4f}'
        yield stroke(d,.225, GOLD, 'butt')


def balance(cx, cy, r):
    """Sixty watch divisions and six lobes, one for each configurable clock."""
    yield f'<g class="balance" transform="translate({cx} {cy})">'
    radius = r+1.12
    yield f'<circle r="{radius}" fill="none" stroke="{GOLD}" stroke-width=".26"/>'
    for i in range(60):
        length = .65 if i in (0,30) else .97 if i%5==0 else .44
        colour = WHITE if i%15==0 else GOLD
        yield f'<g transform="rotate({i*6})">'+stroke(f'M0 {-radius+.06}v{-length}', .34 if i%5==0 else .20, colour)+'</g>'
    # The contour radius peaks six times per turn. Keep a gap
    # at twelve and six for the two encoder legends.
    for j in range(5):
        for side in (-1,1):
            path = []
            for i in range(-90,91):
                a = math.radians(i)
                rho = r + 2.90 + j*.46 + (.42 + j*.04)*math.cos(6*a)
                x, y = rho*math.cos(a), rho*math.sin(a)
                if x>7.23 or abs(y)<r+1.40:
                    path.append(point(side*x,y))
            yield stroke('M'+'L'.join(path), .225)
    yield '</g>'


def drawing(compact):
    w = 50.5 if compact else 81
    cx = w/2
    hp = 10 if compact else 16
    yield f'<svg class="plate plate{hp}" viewBox="0 0 {w} 128.5" aria-label="Tapage · {SLOGAN.title()}">'
    yield text('TAPAGE', cx, 3.58, 4.86, 20.5, gap=.43)
    yield text(SLOGAN, cx, 8.00, 1.56, 29.3, GOLD, .22, .72, True)
    # Corners and three-point marks used on the Toil family.
    for x, direction in [(0,1),(w,-1)]:
        yield f'<g transform="translate({x} 0) scale({direction} 1)">'
        yield stroke(f'M1.5 9.2V6.9H{cx-17.7}',.27)
        for i in range(3):
            yield dot(3+i*1.03,8.35,.224)
        yield '</g>'
    if compact:
        for x in [3.25,47.25]:
            yield from ribbon(x,11.38,4.0,30.54,3)
        yield stroke('M2 43.84H15 M23.10 43.84H36.1')
        yield text('WHEN',19.05,43.84,1.52,5.25)
        yield text('NUDGE',43.85,70.75,1.72,6.5)
        yield text('TEMPO / OUT',25.25,60.40,1.77,12.25)
        yield text('PUSH TO ARM',25.25,81.10,1.68,12.4)
        yield from balance(25.25,70.75,6)
    else:
        for x in [4.73,76.27]:
            yield from ribbon(x,11.38,6.9,46.94,5)
        yield stroke('M3.7 59.97H15.9 M24.1 59.97H36.3 M28 87H33.25 M41.25 87H47.6',.26)
        yield text('WHEN',20,59.97,1.44,5.5)
        yield text('NUDGE',37.25,87,1.68,6.24)
        yield text('TEMPO / OUT',64.5,62.15,1.74,12.7)
        yield text('PUSH TO ARM',64.5,83.1,1.74,12.65)
        yield from balance(64.5,72.6,6)
        yield stroke('M3.7 74.2H47.7',.23)
    # Output windows track the two staggered rows. Black space above each
    # square is reserved for its white jack legend and signal lamp.
    for i in range(10):
        col = i%5
        x = 5.65+9.8*col if compact else 10.5+15*col
        y = (97.5 if i<5 else 112.5) - (6.5*(col%2) if compact else 0)
        a = 4.42 if compact else 4.85
        yield f'<rect class="output-frame" x="{x-a:.2f}" y="{y-a:.2f}" width="{2*a}" height="{2*a}" fill="none" stroke="{GOLD}" stroke-width=".24"/>'
    yield from pulse_pair(1.45 if compact else 5.65, 118.57, 47.6 if compact else 69.7, 4)
    yield f'<use href="#signature" transform="translate({cx-.5} 121.90)"/>'
    yield '</svg>'


def markup():
    yield '<svg aria-hidden="true" width="0" height="0" style="position:absolute"><defs>'
    yield from signature()
    # Inline symbols keep tiny legends portable even without installed DIN.
    for name, width in [('BEAT',5.38),('BAR',4.05),('PTN',4.01),('RAMP',5.84),('OUT',4.20)]:
        yield f'<symbol id="key-{name}" viewBox="0 0 6.4 2.4">'
        yield text(name,3.2,1.2,2.0,width,'currentColor',gap=.18)
        yield '</symbol>'
    for name in ['CLK '+ch for ch in 'ABCDEF']+['RUN','RESET','BAR','PTN']:
        label_id = name.replace(' ','-')
        yield f'<symbol id="label-{label_id}" viewBox="0 0 6.3 2">'
        yield text(name,3.15,1,1.74,6 if len(name)>3 else 3.85, gap=.21,space=.55)
        yield '</symbol>'
    yield '</defs></svg>'
    yield from drawing(True)
    yield from drawing(False)


def update():
    page = HERE/'Tapage.html'
    begin, end = '<!-- PANEL ART -->', '<!-- END PANEL ART -->'
    content = page.read_text()
    start, rest = content.split(begin)
    _, finish = rest.split(end)
    page.write_text(start+begin+'\n'+'\n'.join(markup())+'\n'+end+finish)


if __name__ == '__main__':
    update()
