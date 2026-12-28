"""Original machine illustrations and parametric reverse faces for the second series.
Coordinates are in mm. Horizontal origin is the centre of each blank.
"""

from contextlib import contextmanager
from math import cos, exp, pi, sin

from shapely import Polygon, box

from sizes import BIG_KICK, DESIGNS, LA_VIE, mount_size, size

from boardkit.artwork import BLACK as K
from boardkit.artwork import CU as C
from boardkit.artwork import GOLD as G
from boardkit.artwork import WHITE as W


def lerp(a, b, t):
    return a + (b - a) * t


def sample(n, fn):
    return [fn(j / n) for j in range(n + 1)]


def polar(x, y, r, a):
    return x + r * cos(a), y + r * sin(a)


def mix(j):
    return (G, C, C, C, W, W, W, W, W, C, C)[j % 11]


class Pen:
    def __init__(self, name, side):
        self.name = name
        self.hp, title, _rev, self.w, motto = DESIGNS[name]
        self.side = side
        self.items = []
        self.labels = []
        self.half = self.w / 2
        if self.hp >= 3:
            if side == 0:
                if self.hp == 3:
                    self.text("PRESSURE", 10.9, 3.8, 11.8, W)
                    self.text("WASHER", 14.6, 4.6, 11.9, G)
                else:
                    self.text(
                        title.upper(),
                        12.95,
                        min(7.85, 4 + 0.43 * self.hp),
                        min(self.w - 3, len(title) * 3.94),
                        W,
                    )
                    self.text(
                        motto,
                        17.1,
                        2.4 if self.hp >= 6 else 2.2,
                        min(len(motto) * 1.3, self.w - 3.1),
                        G,
                        "small",
                    )
            length = min(self.w - 2.8, 16.5 if not side else 13.6)
            self.text(
                "MODUL.ARCORE",
                121.95,
                3.45 if self.hp > 3 else 2.8,
                length,
                C if side else W,
            )
            if self.hp >= 6:
                for i in range(-1, 2):
                    self.dot(-length / 2 - 2.1, 120.8 + 1.35 * i, 0.49, G)
                x = length / 2 + 1.3
                self.path(f"M{x} 121.1h1.75l1.45 -1.45", G, 0.27)
                self.ring(x + 3.3, 119.54, 0.48, G, 0.27)
            else:
                for i in (-1, 0, 1):
                    self.dot(i * 1.35, 117.7, 0.37, G)

    def text(self, t, y, sz, width, ink=W, font="din", x=0):
        self.labels.append(
            f'<text x="{self.half + x}" y="{y}" class="{font}" font-size="{sz}" text-anchor="middle" fill="{ink}" textLength="{width}" lengthAdjust="spacingAndGlyphs">{t}</text>'
        )

    def shape(self, what, ink, pen, fill):
        self.items.append(
            f'<{what} stroke="{ink if pen else "none"}" stroke-width="{pen}" fill="{fill or "none"}"/>'
        )

    def path(self, d, ink=G, pen=0.36, fill=None):
        self.shape(f'path d="{d}"', ink, pen, fill)

    def line(self, x, y, x2, y2, ink=G, pen=0.36):
        self.path(f"M{x:.3f} {y:.3f}L{x2:.3f} {y2:.3f}", ink, pen)

    def poly(self, pts, ink=G, pen=0.36, fill=None, closed=False):
        self.path(
            "M"
            + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts)
            + ("Z" if closed or fill else ""),
            ink,
            pen,
            fill,
        )

    def arc(self, x, y, r, start, end, ink=G, pen=0.36, ry=None):
        self.poly(
            sample(
                max(12, round(abs(end - start) * max(6, r) * 1.55)),
                lambda a: (
                    x + r * cos(lerp(start, end, a)),
                    y + (ry or r) * sin(lerp(start, end, a)),
                ),
            ),
            ink,
            pen,
        )

    def rect(self, x, y, w, h, fill=K, ink=G, pen=0.35, r=0):
        self.shape(
            f'rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"', ink, pen, fill
        )

    def oval(self, x, y, a, b, fill=K, ink=G, pen=0.35):
        self.shape(f'ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}"', ink, pen, fill)

    def ring(self, x, y, r, ink=G, pen=0.35, fill=None):
        self.oval(x, y, r, r, fill, ink, pen)

    def dot(self, x, y, r, fill=G):
        self.oval(x, y, r, r, fill, fill, 0)

    def bolt(self, x, y, r=1.1):
        self.ring(x, y, r, G, 0.3, K)
        self.line(x - 0.5 * r, y + 0.5 * r, x + 0.5 * r, y - 0.5 * r, G, 0.29)

    @contextmanager
    def at(self, x=0, y=0, angle=0):
        self.items.append(
            f'<g transform="translate({x} {y})"><g transform="rotate({angle} 0 0)">'
        )
        yield
        self.items.append("</g></g>")

    def star(self, x, y, r, ink=G):
        for i in range(4):
            a = pi * i / 4
            d = r if i % 2 == 0 else r * 0.51
            self.poly(
                [
                    polar(x, y, d, a),
                    polar(x, y, 0.27, a + pi / 2),
                    polar(x, y, d, a + pi),
                    polar(x, y, 0.27, a - pi / 2),
                ],
                ink,
                0,
                ink,
            )

    def svg(self):
        mw, mh = mount_size(self.name)
        mounting = "".join(
            f'<rect x="{x - mw / 2}" y="{y - mh / 2}" width="{mw}" height="{mh}" rx="{mh / 2}" fill="black"/>'
            for x, y in size(self.name)[2]
        )
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="128.5mm" viewBox="0 0 {self.w} 128.5">
<title>{DESIGNS[self.name][self.side + 1]} / {self.hp} HP</title>
<style>.din{{font-family:"DIN Condensed",sans-serif;font-weight:bold}}.small{{font-family:"DIN Alternate",sans-serif;font-weight:bold;letter-spacing:.025em}}</style>
<defs><mask id="rail"><rect width="100%" height="100%" fill="white"/>{mounting}</mask></defs>
<g mask="url(#rail)" stroke-linecap="round" stroke-linejoin="round"><rect width="100%" height="100%" fill="{K}"/>
<g transform="translate({self.half} 0)">
{chr(10).join(self.items)}
</g>
{chr(10).join(self.labels)}
</g></svg>
'''


def tips(p):
    for y in (7.5, 121):
        p.dot(-1.12, y, 0.3, C)
        p.dot(0, y, 0.38, G)
        p.dot(1.12, y, 0.3, W)


def strip(p):
    tips(p)
    if p.name == "arc-1hp":
        for y, angle in [(9.7, 0), (118.8, 180)]:
            with p.at(0, y, angle):
                for i in range(3):
                    x = -1.24 + i * 1.24
                    p.line(x, 0, x, 14 - 2 * i, [W, G, C][i], 0.28)
                    p.line(x, 14 - 2 * i, 0, 16 - i, [W, G, C][i], 0.28)
                p.line(0, 15, 0, 35, C, 0.8)
                for i in range(9):
                    w = 1.48 - 0.055 * i
                    p.rect(-w, 19 + 1.36 * i, 2 * w, 0.72, C, G, 0.22, 0.22)
                p.rect(-0.94, 31, 1.88, 2.55, K, W, 0.27, 0.25)
                p.poly([(-0.86, 34.4), (0.86, 34.4), (0, 40)], G, 0.22, G)
        p.poly(
            [
                (0, 50.6),
                (-1.56, 55.6),
                (0.6, 54.1),
                (-1.62, 63.4),
                (0.91, 60),
                (-1.1, 71.5),
                (1.6, 68),
                (0, 78),
                (0.48, 70.73),
                (-1.67, 74.77),
                (-0.06, 62.76),
                (-1.43, 65.8),
                (-0.55, 56.2),
                (-1.68, 57.46),
            ],
            G,
            0.22,
            G,
        )
        for i in range(7):
            x = (-1) ** i * 1.48
            p.line(x, 58.4 + i * 2.52, x, 59.15 + i * 2.52, W, 0.23)
    elif p.name == "chain-1hp":
        for i in range(13):
            y = 9.5 + 8.23 * i
            p.rect(-1.43, y, 2.86, 10.36, K, G if i % 3 == 0 else C, 0.61, 1.38)
            p.line(-1.45, y + 2, -1.45, y + 5.25, W, 0.24)
        for i in range(12):
            y = 16.48 + i * 8.23
            p.rect(-0.54, y, 1.08, 4.48, K, W if i % 3 else G, 0.29, 0.45)
            p.line(0, y + 0.61, 0, y + 3.85, C, 0.36)
    else:
        for i in range(151):
            t = i / 150
            a = 0.21 + 1.48 * pow(
                0.5 + 0.5 * cos(31.42 * t + 1.5 * sin(12.56 * t)), 2
            ) * (0.43 + 0.57 * abs(sin(t * 96)))
            y = 10 + t * 108.5
            p.line(
                -a,
                y,
                a,
                y,
                G if i % 25 == 0 else W if a < 0.55 else C if a < 1.17 else G,
                0.29 if i % 5 else 0.46,
            )


def thin_back(p):
    tips(p)
    kind = p.name.split("-")[0]
    if kind == "arc":
        for i in range(31):
            t = i / 30
            h = 1.1 + 4.08 * sin(pi * t) ** 2
            y = 11 + 106 * t
            p.oval(0, y, 1.52, h, None, [C, G, W, W, C][i % 5], 0.26)
    elif kind == "chain":
        for i in range(6):
            p.poly(
                sample(
                    360,
                    lambda t, i=i: (1.59 * sin(9 * pi * t + i * 0.52), 10 + 108.5 * t),
                ),
                [W, W, G, C, C, G][i],
                0.29,
            )
    else:
        for i in range(3):
            for j in range(4):
                a = 1.62 - j * 0.47
                h = 16.85 - j * 3.82
                y = 27.8 + 36.44 * i
                p.oval(0, y, a, h, None, [C, G, W, C, G, W][j], 0.195)
            p.dot(0, y, 0.52, W)


def bambam(p):
    for i, c in enumerate("BAMBAM"):
        y = 41.4 + 10.85 * i
        p.text(c, y, 12.65, 7.53, G if i % 3 == 1 else W)
    for y, a in ((7, 0), (121.5, 180)):
        with p.at(0, y, a):
            for i in range(-3, 4):
                x = i * 1.08
                d = 11.8 + 5.1 * sin(i * 1.67)
                u = (i + 1) * 0.84 if i < 0 else (i - 1) * 0.84
                col = [C, G, W][i % 3]
                p.line(x, 0.5, x, d, col, 0.31)
                p.line(x, d, u, d + abs(x - u), col, 0.31)
                p.line(u, d + abs(x - u), u, 20 + 1.15 * (i % 3), col, 0.31)
                p.ring(u, 20.56 + 1.15 * (i % 3), 0.45, G, 0.26, K)
            p.rect(-3.9, 24, 7.8, 0.54, G, G, 0)


def la_vie(p):
    """A pair of accents, read from the foot of the rack towards the top."""
    with p.at(0, 128.5, -90):
        # Two separate gold words preserve the space between the two beats.
        for word, x, length, sz, ink in (
            ("LA VIE C'EST", 48.25, 32.7, 7.34, W),
            ("BAM", 73.55, 14.5, 8.84, G),
            ("BAM", 89.65, 14.5, 8.84, G),
        ):
            p.items.append(
                f'<text x="{x}" y="{sz * 0.356}" font-size="{sz}" class="din" '
                f'text-anchor="middle" fill="{ink}" textLength="{length}" '
                f'lengthAdjust="spacingAndGlyphs">{word}</text>'
            )
        # Long traces end in annular pads, like the earlier trace blank.
        for end, angle in ((0, 0), (128.5, 180)):
            with p.at(end, 0, angle):
                for j, (run, ink) in enumerate(
                    (
                        (21.5, C),
                        (24.3, G),
                        (26.1, W),
                        (28.5, G),
                        (24.9, W),
                        (22.5, C),
                        (19.9, G),
                    )
                ):
                    y = (j - 3) * 1.13
                    x = 7.6 + 1.025 * (j % 3)
                    bend = 18.9 - abs(j - 3) * 1.37
                    delta = (3 - j) * 0.24
                    p.poly(
                        [
                            (x, y),
                            (bend, y),
                            (bend + abs(delta), y + delta),
                            (run, y + delta),
                        ],
                        ink,
                        0.29,
                    )
                    p.ring(x, y, 0.4, G if j % 2 == 0 else C, 0.265, K)
                    p.ring(run, y + delta, 0.48, ink, 0.29, K)
        for sign in (-1, 1):
            y = sign * 3.65
            p.line(30.75, y, 63.85, y, C, 0.28)
            p.dot(30.6, y, 0.39, G)
            p.dot(64, y, 0.39, G)
            for x in (67.0, 83.1):
                p.line(x, y, x + 12.96, y, C, 0.24)


def double_beat(p):
    """Two bunches of travelling waves fan out from a tight central waist."""
    tips(p)
    with p.at(0, 128.5, -90):
        for j in range(11):
            q = (j - 5) / 5

            def ripple(t, q=q):
                a = 4 * pi * t
                k = sin(a / 2) ** 4
                x = 10.1 + 108.3 * t + q * 0.53 * cos(a)
                y = (
                    (2.58 - 1.46 * k) * q
                    + 2.55 * k * sin(8 * a - 1.41 * q)
                    + 0.19 * sin(q * 2.7 + a * 2)
                )
                return x, y

            p.poly(sample(416, ripple), [G, C, C, W, W, G, W, W, C, C, G][j], 0.301)


def word_down(p, text, x, y, sz, length, ink):
    """A word centred on x, y that reads down the panel."""
    with p.at(x, y, 90):
        p.items.append(
            f'<text x="0" y="{sz * 0.356:.4f}" font-size="{sz}" class="din" '
            f'text-anchor="middle" fill="{ink}" textLength="{length}" '
            f'lengthAdjust="spacingAndGlyphs">{text}</text>'
        )


def big_kick(p):
    """The slogan as its own waveform. Three quiet words, then two clipped kicks."""
    tips(p)
    # Copper grows 0.11 mm past the gold and must stay 0.5 mm inside the board.
    edge, first, period, body = 4.26, 34.3, 42.9, 22.4
    p.line(0, 9.7, 0, first - 2, G, 0.34)
    y = 11.4
    for bars, level, *texts in (
        # L and A are set apart. Their feet would fuse at this size.
        (5, 0.95, ("L", -0.83, 1.12), ("A", 0.62, 1.42)),
        (7, 1.3, ("VIE", 0, 4)),
        (9, 1.62, ("C'EST", 0, 6.9)),
    ):
        for i in range(bars):
            swell = sin(pi * (i + 0.5) / bars) ** 0.8
            a = level * swell * (0.62 + 0.38 * abs(sin(2.1 * i + bars)))
            p.line(-a, y + 0.68 * i, a, y + 0.68 * i, G, 0.34)
        for text, shift, length in texts:
            word_down(p, text, 3.24, y + 0.34 * (bars - 1) + shift, 2.8, length, W)
        y += 0.68 * bars + 1.9

    for top in (first, first + period):
        # The click, then the attack. It is driven so hard that it clips flat
        # against both sides of the panel, with BAM punched out of the gold.
        p.line(0.15 - edge, top - 0.95, edge - 0.15, top - 0.95, W, 0.3)
        p.rect(-edge, top, 2 * edge, body, G, G, 0)
        tail, end = top + body, top + period - 1.5
        p.line(0, tail, 0, end - 0.4, G, 0.34)

        def swing(t):
            # Three cycles of falling pitch, still clipped where they start.
            phase = 6 * pi * (1 - exp(-2.2 * t)) / (1 - exp(-2.2))
            x = 5.4 * (1 - t) ** 1.15 * sin(phase)
            return max(-edge, min(edge, x)), lerp(tail, end, t)

        halves, half = [], [(0, tail)]
        for x, y in sample(900, swing)[1:]:
            if half[-1][0] * x < 0:
                halves.append([*half, (0, y)])
                half = [(0, y)]
            half.append((x, y))
        for half in (*halves, half):
            half = [*half[:: max(1, len(half) // 44)], (0, half[-1][1])]
            # The opposite swing in copper closes the envelope of the sound. Its
            # tips are rounded, because the hatching leaves gold specks in sharp ones.
            ghost = Polygon([(-x, y) for x, y in half])
            root = box(-0.7, half[0][1], 0.7, half[-1][1])
            ghost &= (ghost | root).buffer(-0.32).buffer(0.32)
            ghost = max(getattr(ghost, "geoms", [ghost]), key=lambda g: g.area)
            p.poly(ghost.exterior.coords[:-1], C, 0, C)
            p.poly(half, G, 0, G)
        word_down(p, "BAM", 0, top + body / 2, 10.7, body - 1.35, K)


def shockwave(p):
    """The same kick as pressure fronts, fatter and further apart as it drops."""
    tips(p)
    edge, top, end, count, growth = 4.26, 9.6, 118.6, 26, 1.108
    scale = (end - top) / sum(growth**i for i in range(count))
    y = top
    for i in range(count):
        t = (y - top) / (end - top)
        step = scale * growth**i
        thick = step * (0.47 + 0.15 * t)
        sag = 2.1 * (1 - 0.72 * t)
        # Copper needs some width before a hatched edition can shade it, and round
        # corners, because the hatching leaves gold blobs in sharp ones.
        ink = (G, W, G, C if thick > 1.1 else W)[i % 4]
        r = 0.32 if ink == C else 0
        front = [
            (x, y + sag * (1 - (x / edge) ** 2))
            for x in sample(36, lambda u: lerp(r - edge, edge - r, u))
        ]
        p.poly(
            [
                *((x, v + r) for x, v in front),
                *((x, v + thick - r) for x, v in reversed(front)),
            ],
            ink,
            2 * r,
            ink,
            closed=True,
        )
        y += step


def washer(p):
    # Coupling and knurled lance, with a fan breaking into a field of droplets.
    p.rect(-1.62, 18, 3.24, 30, C, G, 0.4)
    p.line(-0.76, 19, -0.76, 46, W, 0.41)
    p.rect(-4.3, 19, 8.6, 14.4, K, G, 0.4, 1.4)
    for i in range(10):
        y = 20.24 + 1.2 * i
        p.line(-3.27, y + 0.7, 3.27, y, C, 0.59)
    for y in (18.7, 32.36, 44.5, 48.5, 57.8):
        p.rect(-3.72, y, 7.44, 1.9, C, G, 0.34, 0.3)
    p.poly([(-3.3, 50), (3.3, 50), (2.15, 57.65), (-2.15, 57.65)], G, 0.43, K)
    for x in (-2.25, 0, 2.25):
        p.line(x, 51, x * 0.72, 56.5, C, 0.66)
    p.rect(-1.72, 59.9, 3.44, 3.15, C, W, 0.39, 0.45)
    for i in range(17):
        q = (i - 8) / 8
        y = 88 + 7 * sin(i * 27)
        p.line(q * 1.45, 64.4, q * 5.87, y, [W, G, C, W][i % 4], 0.24)
        for j in range(3):
            yj = y + 1.71 + 3.75 * j
            p.line(q * 6, yj, q * 6.28, yj + 0.97, W if j % 2 else G, 0.28)
    for i in range(12):
        p.poly(
            sample(
                85,
                lambda t, i=i: (
                    (t - 0.5) * 12.6,
                    102.2 + i * 0.96 + sin(19 * t + i * 0.21) * (2.55 - 0.17 * i),
                ),
            ),
            mix(i),
            0.29,
        )


def grinder(p):
    # A ribbed body, side vents and a shield around the cutting wheel.
    p.rect(-4.7, 22, 9.4, 34, C, G, 0.47, 1.99)
    p.rect(-3.17, 20, 6.34, 3.7, K, W, 0.38, 0.73)
    for i in range(13):
        y = 26 + 1.62 * i
        p.line(-4.35, y, 3.4, y - 1.6, K, 0.8)
    p.rect(-5.3, 47, 10.6, 10.2, K, G, 0.49, 1.1)
    for x in (-3.5, 3.5):
        p.bolt(x, 49.5, 0.87)
    p.ring(0, 63, 8, G, 0.46, K)
    p.arc(0, 63, 8.9, pi * 0.96, pi * 2.04, W, 0.62)
    for j in range(12):
        p.arc(0, 63, 3.25 + j * 0.34, j * 0.6, j * 0.6 + 3.36, C if j % 5 else G, 0.215)
    for a in range(8):
        p.dot(*polar(0, 63, 2.2, a * pi / 4), 0.33, W)
    p.ring(0, 63, 1.24, G, 0.64, K)
    for i in range(27):
        t = i / 26
        x = 16.35 * (t - 0.5)
        y = 84 + 27 * (0.5 + 0.5 * sin(i * 4.85))
        p.line((t - 0.5) * 2, 71.8 + 3.6 * (i % 3), x, y, mix(i), 0.27)
        p.line(x, y + 1.25, x * 1.02, y + 2.32, C if i % 3 else G, 0.27)
    for x, y, r in [(-6, 82, 2.4), (5.7, 94, 2.42), (-2, 109, 3.42)]:
        p.star(x, y, r, W if x > 0 else G)


def shredder(p):
    p.poly([(-10.5, 22), (10.5, 22), (6.1, 40), (-6.1, 40)], G, 0.48, K)
    for i in range(-5, 6):
        x = i * 1.61
        p.line(x, 23.5, x * 0.55, 37.5, C if i % 3 else W, 0.38)
    p.rect(-11, 21, 22, 2.3, C, G, 0.38, 0.36)
    p.rect(-11.1, 38, 22.2, 19.5, K, G, 0.49, 1)
    for x in (-9.25, 9.25):
        for y in (40, 55.4):
            p.bolt(x, y, 0.89)
    for x in (-4.74, 4.74):
        with p.at(x, 47.5):
            p.poly(
                [
                    polar(0, 0, [4.96, 4.96, 3.91, 3.91][j % 4], j * pi / 20)
                    for j in range(40)
                ],
                G,
                0.29,
                C,
            )
            p.ring(0, 0, 2.96, W, 0.27, K)
            p.bolt(0, 0, 1.66)
    p.rect(-8, 56.41, 16, 2.6, C, G, 0.38, 0.38)
    for j in range(10):
        x = (j - 4.5) * 1.7
        u = 68 + 16 * (sin(j * 3.51) + 1) / 2
        p.line(x, 60, x, u, mix(j), 0.64)
        for k in range(5):
            y = u + 2.31 + k * 5.21
            dx = 1.13 * sin(j + k * 1.85)
            p.line(x + dx, y, x + dx * 1.41, y + 1.91, (G, C, W)[(k + j) % 3], 0.53)
        p.dot(x + sin(j), 108 + 4.9 * cos(j * 2.14), 0.52, G)


def hazmat(p):
    for i in range(7):
        p.oval(
            0,
            104.7 + i * 0.95,
            12.8 - 0.57 * i,
            3.8 - 0.27 * i,
            None,
            C if i % 3 else G,
            0.29,
        )
    p.rect(-10.8, 29, 21.6, 72.8, K, G, 0.5, 1.8)
    for x in (-9.38, -8.22, 8.22, 9.38):
        p.line(x, 31.7, x, 99.55, C, 0.49)
    for y in (30, 50, 82, 100):
        p.path(f"M-11.65 {y}q11.65 3.91 23.3 0v3q-11.65 3.91 -23.3 0Z", G, 0.42, C)
    p.oval(0, 29.8, 11.65, 4.35, K, G, 0.52)
    p.oval(0, 29.8, 10.43, 3.5, None, C, 0.35)
    p.oval(4.5, 29.46, 2, 1.03, C, W, 0.24)
    p.path(
        "M-8 32Q-7 32 -6 33Q-5 41 -4.5 34Q-3.1 33 -2 35L-2 44Q-.87 46 -.32 43L.12 35Q2 33 4 35L5 38L6 34Q8 33 9 32",
        W,
        0.43,
    )
    p.dot(-1.3, 47.6, 0.68, W)
    p.ring(0, 67, 10.45, W, 0.41, K)
    for i in range(3):
        a = pi / 6 + 2 * pi * i / 3
        p.poly(
            sample(32, lambda t, a=a: polar(0, 67, 8.82, a + t * pi / 3))
            + sample(20, lambda t, a=a: polar(0, 67, 3, a + (1 - t) * pi / 3)),
            G,
            0.29,
            G,
        )
    p.dot(0, 67, 1.86, C)
    for j in range(7):
        p.line(-6.34, 88 + j * 1.35, 6.34, 88 + j * 1.35, G if j == 3 else C, 0.46)


def magnet(p):
    for sign in (-1, 1):
        for j in range(6):
            q = 4.78 + j * 1.23
            p.poly(
                sample(
                    90,
                    lambda t, sign=sign, q=q, j=j: (
                        sign * (q + (5.22 - 0.57 * j) * sin(t * pi)),
                        71.5 - 16 * cos(pi * t),
                    ),
                ),
                mix(j),
                0.36,
            )
    p.path(
        "M-13 67V37Q-13 23 0 23Q13 23 13 37V67H5V37Q5 31 0 31Q-5 31 -5 37V67Z",
        G,
        0.54,
        C,
    )
    p.path("M-11 60V37Q-11 25 0 25Q11 25 11 37V60", K, 0.71)
    p.path("M-7 60V37Q-7 29 0 29Q7 29 7 37V60", G, 0.35)
    for j in (-1, 1):
        x = j * 9
        p.rect(x - 4.58, 57.5, 9.16, 10.4, K, W, 0.46, 0.54)
        for i in range(4):
            p.line(x - 3.2, 62.9 + i * 1.07, x + 3.2, 62.9 + i * 1.07, C, 0.39)
        p.line(x - 1.6, 60.27, x + 1.6, 60.27, G, 0.52)
        if j < 0:
            p.line(x, 58.74, x, 61.8, G, 0.52)
    for j in range(26):
        t = j / 25
        p.poly(
            sample(
                91,
                lambda a, t=t: (
                    (a - 0.5) * 29,
                    80
                    + 32 * t
                    - 10 * cos(a * 3 * pi) ** 4 * exp(-3 * t)
                    + sin(14 * a - 5 * t) * (2.38 - t),
                ),
            ),
            mix(j),
            0.32,
        )


def flame(p, x, y, w, h, ink=G, bend=0):
    with p.at(x, y, bend):

        def xy(t):
            r = sin(pi * t) ** 0.68
            return 0.126 * w * sin(8 * t) * (1 - t * 0.54) + w * 0.5 * r * (
                0.24 + t
            ), h * (t - 1)

        rhs = [xy(i / 44) for i in range(45)]
        lhs = [
            (x - w * sin(pi * i / 44) ** 0.65 * (0.34 + 0.87 * i / 44), y)
            for i, (x, y) in enumerate(rhs)
        ]
        p.poly(rhs + lhs[-2:0:-1], ink, 0.29, ink)
        p.poly([(x * 0.56, y * 0.72) for x, y in rhs + lhs[-2:0:-1]], K, 0.21, K)
        p.poly(
            [(x * 0.35, y * 0.51) for x, y in rhs + lhs[-2:0:-1]],
            W if ink == G else G,
            0.21,
            W if ink == G else G,
        )


def incinerator(p):
    for x in (-13, 13):
        p.rect(x - 3.4, 102, 6.8, 9.2, K, G, 0.54, 0.67)
    p.rect(-6, 24, 12, 23, K, G, 0.49)
    for j in range(6):
        p.rect(-6.35, 27 + j * 2.35, 12.7, 0.88, C, C, 0)
    p.rect(-8, 22, 16, 3.35, C, G, 0.44, 0.49)
    p.path("M-20 106V60Q-20 39 0 39Q20 39 20 60V106Z", G, 0.65, K)
    p.path("M-18 104V60Q-18 41 0 41Q18 41 18 60V104Z", C, 0.54)
    for x in (-19.9, 19.9):
        for y in (60, 78, 97):
            p.rect(x - 2.1, y - 2.54, 4.2, 5.08, C, G, 0.39, 0.45)
            p.bolt(x, y, 1.12)
    for r, col, z in [
        (17.22, G, 0.45),
        (16.41, C, 0.83),
        (13.66, W, 0.32),
        (12.66, G, 0.73),
    ]:
        p.ring(0, 68, r, col, z, K)
    for i in range(12):
        p.bolt(*polar(0, 68, 15.1, i * pi / 6), 0.84)
    flame(p, -5.7, 76.45, 7.23, 13.2, C, -15)
    flame(p, 6.35, 76.6, 6.85, 15.07, C, 14)
    flame(p, 0, 79.7, 10.95, 21.94, G, 2)
    for j in range(9):
        x = (j - 4) * 3.27
        p.rect(x - 0.89, 90, 1.78, 10.79, K, G, 0.34, 0.77)
        p.line(
            x,
            99,
            x,
            98.4 - (0.5 + 0.5 * cos(j * 1.66)) * 6.94,
            W if j % 3 == 0 else C,
            0.68,
        )
    p.line(-21, 112.3, 21, 112.3, G, 0.33)
    for j in range(3):
        p.line(-14 + j * 3, 113.36 + j, 14 - j * 3, 113.36 + j, C, 0.26)


def wreck(p):
    # A triangulated jib with a hanging ball and a spray of shards.
    p.line(-32, 53, 24, 22.4, G, 0.33)
    p.line(-32, 53, -35, 96, C, 0.61)
    p.line(-32, 53, -24, 96, G, 0.34)
    p.line(-32, 53, 23, 26.24, C, 0.38)
    p.poly([(-34, 88), (-32, 71), (22, 24), (25.5, 27.8), (-22, 88)], G, 0.71, K)
    for i in range(8):
        t = i / 8
        a = (-32 + 54 * t, 71 - 47 * t)
        b = (-22 + 47 * (t + 0.5 / 8), 88 - 60.2 * (t + 0.5 / 8))
        c = (a[0] + 54 / 8, a[1] - 47 / 8)
        p.poly([a, b, c], C, 0.72)
        p.dot(*b, 0.85, G)
    p.rect(-36, 86, 17.4, 12.5, K, G, 0.61, 0.8)
    for i in range(5):
        p.line(-33, 88.1 + i * 2, -21.5, 88.1 + i * 2, C, 0.65)
    for x, y in [(-32, 53), (23, 26)]:
        p.ring(x, y, 3.33, G, 0.56, K)
        p.bolt(x, y, 1.7)
    for i in range(9):
        with p.at(23 - i * 0.97, 30 + i * 3.54, 15):
            p.rect(-1.18, 0, 2.36, 5.46, K, C if i % 2 else G, 0.5, 1.05)
            p.line(0, -1.2, 0, 1.39, W, 0.33)
    p.ring(14.9, 63.85, 3.42, G, 0.71, K)
    p.ring(12, 84, 19.3, G, 0.7, K)
    p.ring(12, 84, 17.82, C, 0.44)
    for i in range(19):
        p.arc(
            12,
            84,
            16.9 - i * 0.48,
            0.18 + i * 0.033,
            2.62 - 0.062 * i,
            G if i % 4 == 0 else C,
            0.24,
        )
    p.arc(12, 84, 16.47, 3.46, 4.5, W, 1.3)
    p.arc(12, 84, 14.7, 3.69, 4.6, W, 0.47)
    p.poly(
        sample(
            240,
            lambda t: (
                -3.6 + 31.2 * t,
                83 + (sin(64 * t) + 0.64 * cos(119 * t)) * sin(pi * t) * 5.4,
            ),
        ),
        W,
        0.82,
    )
    for i in range(27):
        t = i / 26
        x = -34 + 68 * t
        y = (
            109.5
            - 5.7 * (1.12 - abs(sin(t * pi))) * (0.5 + 0.5 * cos(i * 4.77))
            - 3.75 * cos(14 * t) ** 4
        )
        with p.at(x, y, i * 49):
            a = 1.18 + 0.48 * cos(23 * t)
            p.poly(
                [(-a, 0), (0.1, -a * 1.73), (a, -a), (a * 0.65, a)],
                G,
                0.29,
                C if i % 3 else K,
            )
    for j in range(4):
        p.line(-33 + j * 5.7, 111.91 + j, 33 - j * 5.7, 111.91 + j, C if j else G, 0.33)


def mincer(p):
    # The die sits in front of the hopper, barrel and crank.
    p.poly(
        [
            (-14, 65),
            (-7, 100),
            (-16, 103),
            (-16, 107),
            (22, 107),
            (22, 103),
            (13, 100),
            (11, 67),
        ],
        G,
        0.55,
        K,
    )
    for i in range(11):
        p.line(-5 + i * 1.6, 81, -3 + i * 1.6, 100, C, 0.44)
    p.rect(23, 60, 8.5, 5.5, C, G, 0.43)
    p.path("M29 60H33L37 91H33Z", G, 0.51, K)
    p.rect(29.5, 89, 12, 5.65, C, G, 0.51, 2)
    p.bolt(34, 92, 1.1)
    p.oval(16, 63, 8.35, 15.7, C, G, 0.56)
    p.path("M-22 60L15 47.4Q26 57 16 78.9L-22 90Z", G, 0.57, K)
    for i in range(12):
        p.line(-10, 65 + i * 1.77, 15, 56.5 + i * 1.72, C if i % 5 else G, 0.41)
    p.path("M-20 28H20L8 44V56L-7 61V45Z", G, 0.58, K)
    for j in range(9):
        x = -12 + 3 * j
        p.line(x, 34, x * 0.53, 44, C, 0.39)
    p.oval(0, 29.6, 21, 6.4, K, G, 0.63)
    p.oval(0, 29.6, 19.7, 5.25, None, C, 0.39)
    p.poly(
        sample(
            168,
            lambda t: (
                (t - 0.5) * 35,
                29 + sin(pi * t) * (sin(t * 57) * 3.3 + cos(84 * t) * 1.6),
            ),
        ),
        W,
        0.55,
    )
    p.ring(-21, 75, 17.64, G, 0.73, K)
    p.ring(-21, 75, 16.4, C, 1.05)
    p.ring(-21, 75, 14.86, W, 0.36)
    for r, n, sz in [(5.5, 6, 1.19), (11, 11, 1.76)]:
        for i in range(n):
            x, y = polar(-21, 75, r, i * 2 * pi / n + 0.18)
            p.ring(x, y, sz, G, 0.48, C if y < 75 else K)
            if y > 76:
                for j in range(3):
                    a = x + 0.6 * (j - 1)
                    h = 17 + 4.25 * sin(i + j * 3.5)
                    p.poly(
                        sample(
                            63,
                            lambda t, a=a, i=i, y=y, h=h: (
                                a + 1.64 * sin(t * 7.7 + i) * t,
                                y + h * t,
                            ),
                        ),
                        [C, W, G][j],
                        0.34,
                    )
                p.dot(x + 1.17, y + h + 2.25, 0.44, G)
    p.bolt(-21, 75, 2.9)
    for j in range(4):
        p.line(-36 + j * 3, 111.64 + j, 36 - j * 3, 111.64 + j, C if j else G, 0.31)


def dumpster(p):
    for x in (-24, 24):
        p.ring(x, 105.5, 6.7, G, 0.46, K)
        p.ring(x, 105.5, 5.1, C, 0.84)
        p.dot(x, 105.5, 1.7, G)
        p.poly([(x - 3, 99), (x + 3, 99), (x + 1, 105), (x - 1, 105)], G, 0.41, K)
    for i in range(13):
        x = (i - 6) * 5.2
        flame(
            p,
            x,
            61,
            9 + 4.6 * cos(i * 0.62) ** 2,
            19 + 17 * sin(i * 1.82) ** 2,
            C if i % 2 else G,
            x * 0.35 + 4.85 * cos(i),
        )
    for j in range(5):
        flame(
            p,
            -22 + j * 11,
            63,
            15.8,
            15.84 + 13 * cos(j * 2.53) ** 2,
            G if j % 2 else C,
            j * 5 - 10,
        )
    for x in (-36, -25, -14, 9, 24, 36):
        y = 27.35 + 6 * sin(x)
        p.line(x, y, x + 1.2, y - 2.65, G, 0.61)
    p.poly([(-37, 60), (37, 60), (32, 100), (-32, 100)], G, 0.65, K)
    for i in range(-4, 5):
        x = 7.65 * i
        p.poly(
            [(x - 2.5, 64), (x + 2.5, 64), (x * 0.9 + 2.3, 96), (x * 0.9 - 2.3, 96)],
            C,
            0.51,
        )
        p.line(x - 1.33, 65, x * 0.9 - 1.33, 95, G, 0.28)
    for j in (-1, 1):
        with p.at(j * 37, 71):
            p.rect(-3.9, -4, 7.8, 8, K, G, 0.52, 0.65)
            p.rect(-2.8, -1.6, 5.6, 3.2, C, W, 0.34)
    for y, w, h in [(59, 78, 4.2), (98, 66.38, 2.84)]:
        p.rect(-w / 2, y, w, h, C, G, 0.57, 0.45)
        for x in [-w / 2 + 2.25, w / 2 - 2.25]:
            p.bolt(x, y + h / 2, 0.84)
    p.poly([(-15, 94), (0, 66), (15, 94)], G, 0.64, K)
    p.poly([(-12.05, 92.35), (0, 69.65), (12.05, 92.35)], G, 0.36, G)
    p.poly(
        [
            (-1, 76),
            (-4.3, 84.2),
            (-0.84, 84.2),
            (-2.31, 90),
            (4.13, 81.29),
            (0.9, 81.29),
            (2.3, 76),
        ],
        K,
        0.27,
        K,
    )
    for j in range(3):
        p.line(-36 + j * 8, 113 + j, 36 - j * 8, 113 + j, C, 0.32)


def sorter(p):
    p.rect(-54, 86, 108, 18, K, G, 0.56, 8.75)
    p.rect(-52.5, 87.6, 105, 14.8, K, C, 0.51, 7.28)
    for i in range(7):
        x = -44 + 14.67 * i
        p.ring(x, 95, 5.45, G, 0.48)
        p.ring(x, 95, 4.23, C, 0.67)
        p.bolt(x, 95, 1.46)
        for j in range(6):
            a = j * pi / 3
            p.line(*polar(x, 95, 2.6, a), *polar(x, 95, 3.48, a), W, 0.35)
    for j in range(4):
        x = -39 + 26 * j
        with p.at(x, 0):
            if j == 0:
                p.poly([(-7, 31), (-2.5, 36), (6.1, 24.5)], W, 1.68)
                p.poly([(-7, 33.5), (-2.5, 38.5), (7.7, 25.9)], G, 0.39)
            if j == 1:
                p.poly([(-5, 26), (-4, 38), (4, 38), (5, 26)], G, 0.57, K)
                p.rect(-6, 24.54, 12, 1.84, C, G, 0.34)
                for k in (-1, 0, 1):
                    p.line(k * 2.33, 28, k * 1.75, 36, W, 0.53)
                p.rect(-2.28, 22.5, 4.56, 1.87, K, G, 0.35)
            if j == 2:
                for k in (0, 180):
                    with p.at(0, 31, k):
                        p.arc(0, 0, 6.5, 0.48, 2.95, W, 0.91)
                        p.poly([(-8, -0.4), (-4, 1.2), (-7.3, 3.5)], G, 0.52, G)
            if j == 3:
                flame(p, 0, 39, 12, 17, G, 5)
            p.line(0, 42, 0, 48.5, C, 0.55)
            p.poly([(-2.35, 46.6), (0, 49.12), (2.35, 46.6)], G, 0.45)
            p.poly([(-10.3, 54), (10.3, 54), (8, 83), (-8, 83)], G, 0.53, K)
            p.rect(-11.2, 53, 22.4, 3.34, C, G, 0.46, 0.48)
            for k in range(4):
                p.line(-8.81 + k * 0.58, 59, -7 + k * 0.59, 81, C, 0.27)
                p.line(8.81 - k * 0.58, 59, 7 - k * 0.59, 81, C, 0.27)
            for i in range(29):
                t = i / 28
                a = [
                    0.6 + abs(sin(i * 0.67)) * 3.6,
                    4.68 * exp(-3 * t) + 0.34,
                    2.41 + 1.97 * cos(t * 4 * pi),
                    0.58 + 4.33 * t**2,
                ][j]
                p.line(-a, 58.65 + t * 22, a, 58.65 + t * 22, mix(i + j * 3), 0.31)
        p.text(["KEEP", "TRASH", "REPEAT", "BURN"][j], 112.2, 4.75, 12.6, W, x=x)


MACHINES = {
    1: strip,
    2: bambam,
    3: washer,
    4: grinder,
    5: shredder,
    6: hazmat,
    7: magnet,
    10: incinerator,
    16: wreck,
    18: mincer,
    20: dumpster,
    24: sorter,
}


PAIRS = {LA_VIE: (la_vie, double_beat), BIG_KICK: (big_kick, shockwave)}


def draw(name, side):
    p = Pen(name, side)
    if name in PAIRS:
        PAIRS[name][side](p)
    elif side == 0:
        MACHINES[p.hp](p)
    elif p.hp == 1:
        thin_back(p)
    else:
        field(p)
    return p.svg()


def field(p):
    hp = p.hp
    if hp == 2:
        tips(p)
        for i in range(90):
            t = i / 89
            y = 11.2 + 103.4 * t
            a = 3.12 * sin(12.56 * t)
            p.poly(
                [
                    (-3.74, y - a),
                    (-0.86, y + 1.91 * cos(15 * t)),
                    (0.86, y - 1.91 * cos(15 * t)),
                    (3.74, y + a),
                ],
                mix(i),
                0.33,
            )
    if hp == 3:
        for i in range(14):
            a = (i / 13 - 0.5) * 2
            p.poly(
                sample(
                    260,
                    lambda t, a=a: (
                        3.53 * sin(12 * t - 1.31 * a) + 2.57 * a * cos(15 * t),
                        10.5 + 102 * t + 2 * a,
                    ),
                ),
                mix(i),
                0.33,
            )
    if hp == 4:
        for i in range(44):
            t = i / 43
            with p.at(0, 16.75 + 90 * t, 42 * sin(t * pi * 4)):
                p.oval(
                    0, 0, 8.05, 3.8 + 2.55 * sin(t * 3 * pi) ** 2, None, mix(i), 0.28
                )
    if hp == 5:
        for i in range(27):
            q = 2 * i / 26 - 1

            def thread(t, q=q):
                k = sin(pi * t) ** 2
                return 10 * q * (1 - 0.74 * k) + 7.76 * k * sin(
                    14 * t + 1.89 * q
                ), 10.5 + 102 * t + 2 * cos(5.5 * q)

            p.poly(sample(244, thread), mix(i), 0.31)
    if hp == 6:
        for i in range(42):
            t = i / 41

            def orbit(v, t=t):
                a = v * 2 * pi
                r = 2.14 + 8 * t + (1.2 + 1.13 * t) * sin(3 * a + 5.23 * t)
                return r * cos(a) + 1.4 * sin(6.28 * t), 62 + 4.1 * r * sin(a)

            p.poly(sample(182, orbit), [C, C, C, G, W, W, G][i % 7], 0.28, closed=True)
    if hp == 7:
        for sign in (-1, 1):
            for i in range(18):
                t = i / 17

                def lobe(v, sign=sign, t=t):
                    a = v * pi * 2
                    return sign * (
                        0.81 + 7.61 * t + (1.2 + 5.58 * t) * cos(a) + 1.13 * sin(2 * a)
                    ), 62 + (17.6 + 33 * t) * sin(a) + 4.82 * sin(2 * a + t)

                p.poly(sample(210, lobe), mix(i + 4), 0.33, closed=True)
    if hp == 10:
        for i in range(46):
            a = i / 45

            def trace(t, a=a):
                q = a * 2 - 1
                return 13.42 * q + 6.6 * sin(10 * t + q * 2.7) + 2.2 * sin(
                    17 * t - q
                ), 112 - 98 * t + 3.46 * cos(9 * a + 2 * t)

            p.poly(sample(242, trace), mix(i), 0.36)
    if hp == 16:
        # Project an oscillating, slowly turning pendulum onto a vertical plane.
        for i in range(44):
            q = i / 43

            def pendulum(v, q=q):
                a = 2 * pi * v
                return 32 * sin(2 * a + q * 2.42) * (0.55 + 0.44 * q) + 2.58 * cos(
                    a
                ), 62 + 48.3 * cos(a + 0.62 * q) + 3.6 * sin(3 * a + q * 3)

            p.poly(sample(256, pendulum), mix(i), 0.32, closed=True)
    if hp == 18:
        for i in range(53):
            q = i / 52
            with p.at(0, 26.44 + 71.65 * q, 18 * cos(q * pi * 4)):
                p.oval(
                    0,
                    0,
                    38.44,
                    6.45 + 12.43 * sin(2 * pi * q) ** 2,
                    None,
                    mix(i + 6),
                    0.35,
                )
    if hp == 20:
        for i in range(62):
            q = i / 61

            def plume(v, q=q):
                a = v * 2 * pi
                r = (
                    5.1
                    + q * 31.9
                    + (2.2 + q * 5.45) * sin(5 * a + 4 * q)
                    + 2.61 * sin(3 * a - 2.6 * q)
                )
                return r * cos(a) + 1.7 * cos(2 * a + 5 * q), 62 + 1.12 * r * sin(
                    a
                ) + 1.7 * sin(6 * a - 5 * q)

            p.poly(sample(240, plume), mix(i), 0.34, closed=True)
    if hp == 24:
        for i in range(85):
            t = i / 84

            def audio(v, t=t):
                x = (v - 0.5) * 110
                y = 12 + 100 * t
                g = sin(pi * t) * sin(pi * v) ** 0.36
                return x + 3.41 * g * sin(21 * v + 11 * t), y + g * (
                    10.42 * sin(v * 8 * pi + 4.7 * t)
                    + 4.14 * cos(34 * v - 9.78 * t)
                    + 4.1 * sin(v * 11 + 19 * t)
                )

            p.poly(sample(252, audio), mix(i), 0.38)
