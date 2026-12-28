"""DIN lettering and planar artwork from face-on SVG drawings, in millimetres."""

import math
import os
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from klayout import db
from shapely import LineString, Point, Polygon, box
from shapely.affinity import affine_transform, scale

# Design colours in the source files, in order of physical meaning.
BLACK, CU, GOLD, WHITE = "#101112", "#b7663e", "#f2c168", "#f7f5eb"
U = 1000  # integer geometry, 1 micrometre per database unit


def region(geometry):
    """Import a GEOS object, retaining all counters, apertures and disconnected islands."""
    out = db.Region()

    def points(ring):
        return [db.Point(round(x * U), round(y * U)) for x, y in ring.coords[:-1]]

    if geometry.is_empty:
        return out
    if isinstance(geometry, Polygon):
        poly = db.Polygon(points(geometry.exterior))
        for ring in geometry.interiors:
            poly.insert_hole(points(ring))
        out.insert(poly)
    elif hasattr(geometry, "geoms"):
        for g in geometry.geoms:
            out += region(g)
    return out


class Flatten(BasePen):
    """Piecewise lines for the quadratic contours of the two DIN faces and the drawings."""

    def __init__(self, glyphs=None, tolerance=0.003):
        super().__init__(glyphs)
        self.rings = []
        self.tol = tolerance

    def _moveTo(self, p):
        self.rings.append([p])

    def _lineTo(self, p):
        self.rings[-1].append(p)

    def _qCurveToOne(self, p1, p2):
        a, b, c = [complex(*v) for v in (self.rings[-1][-1], p1, p2)]
        n = max(1, math.ceil(math.sqrt(abs(a - 2 * b + c) / (4 * self.tol))))
        for j in range(1, n + 1):
            t = j / n
            p = (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
            self._lineTo((p.real, p.imag))

    def _curveToOne(self, *args):
        raise ValueError("Unexpected cubic path in source")

    def _closePath(self):
        if self.rings[-1][0] != self.rings[-1][-1]:
            self._lineTo(self.rings[-1][0])


@lru_cache(None)
def font(face):
    directory = Path(os.environ.get("DIN_DIR", "/System/Library/Fonts/Supplemental"))
    name = "DIN Condensed Bold.ttf" if face == "din" else "DIN Alternate Bold.ttf"
    return TTFont(directory / name, recalcTimestamp=False)


def lettering(text, x, y, size, width, face="din", *, gap=0):
    f = font(face)
    glyphs = f.getGlyphSet()
    names = [f.getBestCmap()[ord(c)] for c in text]
    em = f["head"].unitsPerEm
    tracking = 0.025 * em if face == "small" else 0
    advance = sum(glyphs[n].width + tracking for n in names)
    unit = width / advance
    if gap:
        # Tiny production marks need a physical gap between the outlines.
        # Font side bearings around the dot are too narrow after etch cleanup.
        bounds = [f["glyf"][n] for n in names]
        # A space has no outline. Give it its own advance width.
        spans = [
            (g.xMin, g.xMax) if hasattr(g, "xMin") else (0, glyphs[n].width)
            for g, n in zip(bounds, names)
        ]
        unit = (width - (len(names) - 1) * gap) / sum(hi - lo for lo, hi in spans)
    start = x - width / 2
    outlines = db.Region()
    for i, name in enumerate(names):
        if gap:
            start -= spans[i][0] * unit
        pen = Flatten(glyphs, 0.002 * em / size)
        glyphs[name].draw(pen)
        glyph = db.Region()
        for points in pen.rings:
            contour = Polygon(
                [(start + a * unit, y - b * size / em) for a, b in points]
            )
            glyph ^= region(contour.buffer(0))
        outlines += glyph
        if gap:
            start += spans[i][1] * unit + gap
        else:
            start += (glyphs[name].width + tracking) * unit
    return outlines.merged()


def transform(parent, op):
    if not op:
        return parent
    kind, args = op[:-1].split("(")
    nums = [float(t) for t in args.split()]
    if kind == "translate":
        return parent.translate(*nums)
    if kind == "scale":
        return parent.scale(*nums)
    if kind == "rotate":
        a, x, y = nums
        return parent.translate(x, y).rotate(math.radians(a)).translate(-x, -y)
    raise ValueError(op)


def primitive(el):
    """Only the round-cap drawing primitives used by art.js are accepted."""
    tag = el.tag.split("}")[-1]

    def attrs(keys):
        return [float(el.get(k)) for k in keys.split()]

    if tag == "rect":
        x, y, w, h = attrs("x y width height")
        r = float(el.get("rx", 0))
        shape = box(x + r, y + r, x + w - r, y + h - r)
        if r:
            shape = shape.buffer(r, quad_segs=12)
        return shape, shape.exterior
    if tag == "ellipse":
        x, y, a, b = attrs("cx cy rx ry")
        shape = scale(
            Point(x, y).buffer(
                1, quad_segs=max(10, math.ceil(11 * math.sqrt(max(a, b))))
            ),
            a,
            b,
        )
        return shape, shape.exterior
    if tag == "path":
        pen = Flatten()
        parse_path(el.get("d"), pen)
        (points,) = pen.rings
        fill = Polygon(points).buffer(0) if el.get("fill", "none") != "none" else None
        return fill, LineString(points)
    raise ValueError(f"Unsupported drawing element {tag}")


def read_study(path, width, scale_x=1):
    root = ET.parse(path).getroot()
    assert root.get("viewBox") == f"0 0 {width} 128.5"
    clips = {e.get("id"): e[0] for e in root.findall(".//{*}clipPath")}
    paint = []

    def walk(el, tr, clip=None):
        tag = el.tag.split("}")[-1]
        tr = transform(tr, el.get("transform"))
        a, b, c, d, e, f = tr

        def world(geom):
            return affine_transform(geom, (a, c, b, d, e, f))

        if tag == "g":
            if "clip-path" in el.attrib:
                shape = clips[el.get("clip-path")[5:-1]]
                clip = world(Polygon(primitive(shape)[1]))
            for child in el:
                walk(child, tr, clip)
            return
        if tag == "text":
            values = [float(el.get(k)) for k in ["x", "y", "font-size", "textLength"]]
            outlines = lettering(el.text, *values, el.get("class"))
            if tr != Transform():
                # Inscriptions along the rail read from bottom to top on La vie,
                # and downwards on Big Kick, where time runs down the panel.
                for turn, quarter in (
                    (db.Trans.R270, (0, -1, 1, 0)),
                    (db.Trans.R90, (0, 1, -1, 0)),
                ):
                    if all(abs(v - w) <= 1e-8 for v, w in zip(tr[:4], quarter)):
                        break
                else:
                    raise ValueError(f"Unsupported text transform {tr}")
                outlines.transform(db.Trans(turn, round(e * U), round(f * U)))
            paint.append((el.get("fill"), outlines))
            return
        if tag == "rect" and el.get("width") == "100%":
            return
        face, line = primitive(el)
        for key in ["fill", "stroke"]:
            color = el.get(key, "none")
            if color == "none":
                continue
            assert color in (BLACK, CU, GOLD, WHITE)
            if key == "fill":
                geom = face
            else:
                pen = float(el.get("stroke-width"))
                # The dense signals were drawn as screen lines. Keep their exact
                # paths but give tight bends more negative space at physical size.
                if tag == "path" and len(line.coords) > 140:
                    pen = max(0.165 if color == WHITE else 0.195, pen * 0.77)
                geom = line.buffer(pen / 2, quad_segs=8)
            geom = world(geom)
            if clip is not None:
                geom = geom.intersection(clip)
            paint.append((color, region(geom)))

    walk(
        root.find("{*}g"),
        Transform().translate(width * (1 - scale_x) / 2, 0).scale(scale_x, 1),
    )
    # White ink can run over covered copper. Keep its long fine curves unbroken
    # at metal crossings. Later black fills punch through all three layers.
    clear = db.Region()
    metal = db.Region()
    exposed = db.Region()
    ink = db.Region()
    covered = db.Region()
    for color, shape in reversed(paint):
        if color == BLACK:
            clear += shape
        elif color == WHITE:
            ink += shape - clear
        else:
            visible = shape - clear
            metal += visible
            if color == GOLD:
                exposed += visible - covered
            else:
                covered += visible
    return metal.merged(), exposed.merged(), ink.merged()
