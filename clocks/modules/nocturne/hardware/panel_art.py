# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.45"]
# ///
"""Nocturne artwork. All artwork coordinates are in mm.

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
SLOGAN = "JUSQU’À L’AUBE"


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


from geometry_n import names,jacks,leds,W,H,slots

def star(x,y,r):
    return stroke(f'M{x-r} {y}h{2*r} M{x} {y-r}v{2*r}',.24)

def drawing():
    yield f'<svg viewBox="0 0 {W} {H}" aria-label="NOCTURNE · {SLOGAN}">'
    yield text('NOCTURNE',W/2,3.61,4.35,17.35,gap=.32)
    yield text(SLOGAN,W/2,8.05,1.51,20.2,GOLD,.22,.71,True)
    yield stroke('M1.3 9.2V6.9H8.9 M39 9.2V6.9H31.4',.27)
    for x in (2.9,3.95,5,35.3,36.35,37.4):yield dot(x,8.35,.224)
    # A crescent followed by a trail of clock edges.
    yield f'<path d="M5.35 10.1 C1.1 9.8 .7 16 5 16 C6.66 16 7.61 15 7.84 13.95 C4.95 15.54 3.28 12.35 5.35 10.1Z" fill="{GOLD}"/>'
    yield star(6.6,11.86,.64)
    yield dot(8.67,10.82,.22)
    yield stroke('M9 13.5h3.8 M27.5 13.5h2.5v-1.6h2.3v1.6h2.2v-1.6h2.3v1.6h2',.25)
    yield text('TRIG / GATE',20.15,13.25,1.7,12.4,GOLD,.18)
    for i,((r,(x,y)),n) in enumerate(zip(jacks.items(),names)):
        if i<9:
            yield text(n,x,y-6.92,2.24,[4.38,7.04,4.71,4.54,3.47,3.62,7.45,5.65,6.25][i],gap=.21)
        else:
            yield f'<rect x="{x-5.06}" y="{y-5.06}" width="10.12" height="10.12" fill="none" stroke="{GOLD}" stroke-width=".28"/>'
            ax,ay=leds['D'+str(i+12)]
            yield text(n,x+(1.42 if ax<x else -1.42),ay,2.77,1.69 if n!='I' else .51)
    for a in (1.45,27.75):
        yield stroke(f'M{a} 52.13q1.35 -2.05 2.71 0t2.71 0t2.71 0t2.71 0',.26)
    yield text('CV IN',20.15,52.13,1.65,6.6,GOLD,.21)
    yield stroke('M1.45 72.62h11.65 M27.2 72.62h11.65',.24)
    yield text('CLOCK OUT',20.15,72.62,1.62,11.50,GOLD,.19)
    # Roofline built from nested, quantized pulse trains.
    yield stroke('M1.45 116.9h2v-1.1h1.7v-1.7h2.4v2h2.6v-1h1.9v-1.3h1.6v2h2.1v1.1h1.8v-2.2h1.5v1.2h2.1v-1.8h1.75v2.8h2.45v-1.1h2.05v-.9h1.7v2h2.6v-2.9h1.75v1.7h2.35v1.2h2.7',.25)
    yield stroke('M1.45 117.73H38.85',.22)
    yield star(3,113.95,.49)
    yield star(30.57,114.33,.5)
    yield dot(24.1,114.7,.27)
    yield dot(15.27,113.56,.23)
    yield dot(37.56,114.34,.27)
    yield '<g transform="translate(19.65 120.8)">'+''.join(signature())+'</g>'
    yield '</svg>'

if __name__=='__main__':
    svg=''.join(drawing())
    (HERE/'Artwork.svg').write_text(svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" style="background:#101112" ',1))
