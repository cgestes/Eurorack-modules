"""Rebuild the combined workshop PDF from the three verified PCBA inputs."""

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pymupdf as pdf
from assembly import HERE, NAMES, ROOT

ECO = "--eco" in sys.argv
OUT = ROOT / "production/boards"
if ECO:
    from eco import BOARDS, LABELS

    OUT = ROOT / "production/sets/rastouille-with-j-set/eco"
else:
    from assembly import LABELS

HOST = ROOT / "modules/rastouille/hardware"
MM = 72 / 25.4
ink = (0.06, 0.15, 0.22)
teal = (0, 0.39, 0.39)
rust = (0.73, 0.24, 0.05)
gray = (0.27, 0.36, 0.43)
rule = (0.72, 0.80, 0.81)
pale = (0.94, 0.97, 0.97)
white = (1, 1, 1)
doc = pdf.open()
contents = []


def label(x, y, s, size=10, color=ink, bold=False, center=False):
    font = "hebo" if bold else "helv"
    w = pdf.get_text_length(s, fontname=font, fontsize=size) / MM
    if center:
        x -= w / 2
    assert 0 <= x and x + w < 210 and 0 < y < 297, (x, y, s, w)
    page.insert_text((x * MM, y * MM), s, fontname=font, fontsize=size, color=color)


def box(x, y, w, h, c=rule, fill=None, line=0.5):
    page.draw_rect(
        pdf.Rect(x * MM, y * MM, (x + w) * MM, (y + h) * MM),
        color=c,
        fill=fill,
        width=line,
    )


def line(x, y, a, b, c=rule, width=0.45):
    page.draw_line((x * MM, y * MM), (a * MM, b * MM), color=c, width=width)


def dot(x, y, r, color, fill=None):
    page.draw_circle((x * MM, y * MM), r * MM, color=color, fill=fill, width=0.45)


def new(group, title, sub, level=2):
    global page
    page = doc.new_page(width=210 * MM, height=297 * MM)
    contents.append([level, group + "   /   " + title, len(doc)])
    label(14, 14, "RASTOUILLE    /    " + group.upper(), 9, teal, True)
    label(166, 14, "PROTOTYPE" if ECO else "FIRST ARTICLE", 9, rust, True)
    label(14, 25, title, 21, ink, True)
    label(14, 32, sub, 9, gray)
    line(14, 36, 196, 36, ink)
    line(14, 282, 196, 282, ink)
    label(
        14,
        288,
        "S7.8    /    ECO     +     J1.2     /     DAC80504 firmware only"
        if ECO
        else "S7.5   /   68 ohm Core     +     S7.5.1 Controls     +     J1.0 Joystick",
        8,
        gray,
    )
    label(186, 288, f"{len(doc):02d}", 8, ink, True)


def fit():
    new(
        "Mechanical",
        "16 HP     /     Front plate at actual size",
        "Print on A4 at 100%. Disable page fitting. Both rulers must measure 50 mm before using this template.",
        1,
    )
    x, y = 17, 48
    box(x, y, 80.98, 128.5, ink, None, 0.6)
    box(x + 0.30, y + 9.25, 80.38, 110, rule)
    with (HOST / "review/Face-axes.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    assert len(rows) == 40
    for ref, xx, yy, ww, hh, kind in rows:
        a, b, w, h = map(float, (xx, yy, ww, hh))
        a += x
        b += y
        if ref == "LCD":
            assert (w, h) == (35.08, 19.96)
            box(a - 19.25, b - 11, 38.5, 22, rust)
            box(a - 16.175, b - 8.695, 32.35, 17.39, teal)
            box(a - w / 2, b - h / 2, w, h, ink)
            label(a, b + 1, "LCD", 8, gray, True, True)
        elif w != h:
            page.draw_rect(
                pdf.Rect(
                    (a - w / 2) * MM,
                    (b - h / 2) * MM,
                    (a + w / 2) * MM,
                    (b + h / 2) * MM,
                ),
                radius=0.4999,
                color=ink,
                width=0.55,
            )
        else:
            if ref.startswith("SW") and ref != "SW105":
                box(a - 3.75, b - 3.75, 7.5, 7.5, rust)
                assert w == 6.4
            dot(a, b, w / 2, ink)
            label(a, b + 0.7, ref, 5.1, teal, True, True)
    for i in range(51):
        d = 3 if not i % 10 else 1.6 if not i % 5 else 0.7
        line(x + i, 184, x + i, 184 + d, ink)
        line(103, 125 + i, 103 + d, 125 + i, ink)
    line(x, 184, x + 50, 184, ink)
    line(103, 125, 103, 175, ink)
    label(70, 187, "50 mm", 8)
    label(100, 122, "50 mm", 7)
    for y, h, body in [
        (
            49,
            "01   /   Mounting",
            "Align the four rail slots and check the nuts. The grey rectangle is the Controls PCB, inset 0.30 mm on each side and 9.25 mm at the top.",
        ),
        (
            84,
            "02   /   Keys",
            "Use four Thonk low-profile orange buttons. Black circles are 6.40 mm cuts around 5.50 mm actuators. Orange squares show the nominal bodies. Check travel with the nuts tight.",
        ),
        (
            125,
            "03   /   Display",
            "The black cut measures 35.08 by 19.96 mm. Orange shows a centred 38.5 by 22 mm Waveshare 22224. Teal shows its nominal active area. Check the actual offset, retaining method and lead exit before ordering the plate.",
        ),
        (
            166,
            "04   /   Joystick",
            "Use the separate J1 build guide at actual size. Test full tilt, twist, cable bend and grip clearance beside the host.",
        ),
    ]:
        label(113, y, h, 11, teal, True)
        for i, s in enumerate(textwrap.wrap(body, 48)):
            label(113, y + 6 + i * 4.4, s, 9)
    line(14, 200, 196, 200)
    label(14, 211, "Button footprint    /    front view at 6x", 12, ink, True)
    a, b = 43, 244
    box(a - 22.5, b - 22.5, 45, 45, ink)
    for sign in (-1, 1):
        for v in (-1, 1):
            dot(a + sign * 15.24, b + v * 15.24, 3, ink)
        dot(a + sign * 16.2, b, 3, teal)
        label(a + sign * 16.2, b + 1.2, "+" if sign == 1 else "-", 11, teal, True, True)
        dot(a + sign * 7.5, b - 10.5, 3.6, rust)
    page.draw_rect(
        pdf.Rect((a - 7.5) * MM, (b + 9) * MM, (a + 7.5) * MM, (b + 18) * MM),
        radius=0.499,
        color=rust,
        width=0.65,
    )
    for i, s in enumerate(
        [
            "Two round reliefs above, one slot below.",
            "The right LED pin is the anode.",
            "Both top switch pins connect to ground.",
            "Both lower pins connect to the key input.",
            "",
            "Dry-fit a switch before soldering the row.",
            "Check the LCD harness with the stack closed.",
            "Keep the panel clear of exposed conductors.",
        ]
    ):
        label(82, 226 + i * 6, s, 10, teal if i < 2 else ink, i < 2)
    label(
        14,
        277,
        "Sources     KiCad face axes   /   Thonk low-profile LED switch   /   Waveshare 22224 module",
        8,
        gray,
    )


def table(title, sub, cols, rows, level=2):
    y = 300
    for row in rows:
        wrapped = [
            textwrap.wrap(str(s), width, break_on_hyphens=False) or [""]
            for s, (_, _, width) in zip(row, cols)
        ]
        h = 3 + 3.6 * max(map(len, wrapped))
        if y + h > 279:
            new(name, title, sub, level)
            level = 2
            box(14, 40, 182, 8, teal, teal)
            for x, head, _ in cols:
                label(x, 45.4, head, 8, white, True)
            y = 48
        for (x, _, _), lines in zip(cols, wrapped):
            for i, s in enumerate(lines):
                label(x, y + 4.4 + i * 3.6, s, 8, ink, x == 16)
        y += h
        line(14, y, 196, y)


def placement(side):
    w, h = data["size"]
    back = side == "Bottom"
    new(
        name,
        side + " placement",
        "Viewed directly from this side. Orange labels mark local assembly or open links. Red dots identify pad 1 or A.",
    )
    scale = min(176 / w, 229 / h)
    left = (210 - scale * w) / 2
    top = 159 - scale * h / 2

    def transform(pt):
        x, y = pt
        return left + (w - x if back else x) * scale, top + (h - y) * scale

    box(left, top, w * scale, h * scale, ink)
    work = []
    for r, f in sorted(data["parts"].items()):
        if r.startswith(("H", "TP")):
            continue
        for pad in f["pads"]:
            if f["side"] != side and pad["hole"] == [0, 0]:
                continue
            a, b = transform(pad["xy"])
            dot(a, b, 0.41 if pad["hole"] == [0, 0] else 0.72, rule, pale)
        if f["side"] == side:
            work.append((r, f))
    used = []
    for r, f in work:
        x, y = transform(f["xy"])
        text_size = 5.2 if k == "Core" and back else 6.4 if back else 7.3
        w2 = pdf.get_text_length(r, fontname="hebo", fontsize=text_size) / MM / 2 + 0.24
        h2 = text_size * 0.16 + 0.14
        for i in range(20):
            for dx, dy in [
                (0, 1),
                (0, -1),
                (1, 0),
                (-1, 0),
                (1, 1),
                (-1, 1),
                (1, -1),
                (-1, -1),
            ]:
                a = x + dx * i * 0.8
                b = y + dy * i * 0.8
                if a - w2 < 10 or a + w2 > 200 or b - h2 < 39 or b + h2 > 278:
                    continue
                if not any(
                    abs(a - c) < w2 + m and abs(b - d) < h2 + n for c, d, m, n in used
                ):
                    break
            else:
                continue
            break
        else:
            raise ValueError(r)
        used.append((a, b, w2, h2))
        if i:
            line(x, y, a, b, gray)
        label(
            a,
            b + text_size * 0.12,
            r,
            text_size,
            rust if r in manual else ink,
            True,
            True,
        )
    for r, f in work:
        if r in reviewed or r.startswith("SW"):
            q = next(
                (
                    q
                    for q in f["pads"]
                    if q["n"] == ("A" if f["foot"] == "Thonk_LP_LED" else "1")
                ),
                None,
            )
            if q:
                dot(*transform(q["xy"]), 0.31, rust, rust)
    label(
        14,
        279,
        "Reference map    /    schematic locations and pad centres    /    use the supplier preview for every rotation",
        7.4,
        gray,
    )


def probes(rows):
    new(
        name,
        "Bench probes    /    rear view",
        "Locate pads from the rear. Table coordinates are the original top-view X and Y in mm from the lower left.",
    )
    s = 1.27
    w, h = data["size"]
    box(14, 56, s * w, h * s, ink)
    label(14, 49, "BOTTOM    /    MIRRORED", 8, teal, True)
    label(122, 49, "PAD           NET                     X          Y", 8, teal, True)
    for i, r in enumerate(sorted(rows, key=lambda a: int(a["Ref"][2:]))):
        x, y = float(r["X"]), float(r["Y"])
        a, b = 14 + s * (w - x), 56 + s * (h - y)
        dot(a, b, 1.42, teal, teal)
        label(a, b + 0.59, r["Ref"][2:], 4.7, white, True, True)
        y0 = 56 + i * 6.6
        for x0, t in zip((122, 136, 168, 181), (r["Ref"], r["Net"], r["X"], r["Y"])):
            label(x0, y0, t, 7.7)
        line(122, y0 + 2, 196, y0 + 2)
    label(14, 217, "First power-up", 14, teal, True)
    for i, t in enumerate(
        [
            "Start with the rack disconnected. Verify the cable and rail isolation before applying power.",
            "Check the 68 ohm feed and both ground returns. Confirm expected rails on a current-limited supply.",
            "Check the reference with the joystick at its endpoints. Leave the patch disconnected while testing mute.",
            "Probe the analogue inputs while the display refreshes. Repeat with the harness and both CV jacks fitted.",
            "Record loaded output error, gate timing, output resistor temperature and worst-case supply current.",
        ]
    ):
        label(14, 228 + i * 8, t, 9.1)


def read(file):
    if ECO:
        if file in ("Hand-fit", "Probes"):
            with (OUT / f"{k}-{file}.csv").open() as f:
                return list(csv.DictReader(f))
        with (OUT / (file + ".csv")).open() as f:
            entries = list(csv.DictReader(f))
        if file == "Orientation":
            return [r for r in entries if r["Ref"] in data["parts"]]
        assert file == "BOM"
        result = []
        for r in entries:
            refs = [ref for ref in r["Designator"].split(",") if ref in data["parts"]]
            if refs:
                result.append({**r, "Designator": ",".join(refs)})
        return result
    with (OUT / NAMES[k] / (file + ".csv")).open() as f:
        return list(csv.DictReader(f))


def native(src, temp):
    layers = (
        ["F.Cu", "B.Cu"]
        if k == "J" and not ECO
        else ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
    )

    def export(kind, opts, path):
        subprocess.run(
            [
                "kicad-cli",
                kind,
                "export",
                "pdf",
                "-o",
                path,
                *opts,
                src.with_suffix(".kicad_" + kind),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return pdf.open(path)

    for layer in layers:
        with export(
            "pcb",
            [
                "--mode-single",
                "--no-property-popups",
                "--scale",
                "0",
                "-l",
                layer + ",Edge.Cuts",
            ],
            temp / (layer + ".pdf"),
        ) as file:
            new(
                name,
                "Routing    /    " + layer,
                "Top view through the board. The bottom placement drawing is mirrored for bench use.",
            )
            clip = file[0].rect
            bounds = pdf.Rect()
            for item in file[0].get_drawings():
                bounds |= item["rect"]
            assert not bounds.is_empty
            page.show_pdf_page(
                pdf.Rect(15 * MM, 43 * MM, 195 * MM, 275 * MM),
                file,
                0,
                clip=clip & (bounds + (-3, -3, 3, 3)),
            )
    with export("sch", [], temp / "schematic.pdf") as sch:
        contents.append([2, name + "   /   Schematic", len(doc) + 1])
        doc.insert_pdf(sch, links=False, annots=False)


if ECO:
    new(
        "Experimental build",
        "Rastouille + J1    /    Eco",
        "This pack covers Full assembly on RAS-CORE S7.8, RAS-CTRL S7.8 and RAS-J J1.2.",
        1,
    )
    for n, (title, lines) in enumerate(
        [
            (
                "01    /    Identify the build",
                [
                    "Check R1 = 68R, U10 DAC80504, U11/U15/U16 OPA4991, and five TLV9034PW.",
                    "Flash the matching S7.8 diagnostic before connecting any outputs.",
                    "Use J1.2 only. Earlier plug detector resistors can give false readings.",
                ],
            ),
            (
                "02    /    Choose the assembly profile",
                [
                    "Full places 360 parts per set. Low-fee places 339 and leaves 21 for the bench.",
                    "For Low-fee use its own ZIP, BOM, CPL and Extra-hand-fit.csv together.",
                    "Placement maps show the complete board. Fit the nine J1 SMT positions at the factory.",
                ],
            ),
            (
                "03    /    Qualify the first article",
                [
                    "Use a current-limited fixture. Verify both supplies and the 2.5 V DAC reference.",
                    "Scope all four jacks during reset. Check power loss with active patches separately.",
                    "Measure pitch, reference coupling, temperature, shorts and trigger timing before a batch.",
                ],
            ),
        ]
    ):
        y = 60 + 69 * n
        label(14, y, title, 14, teal, True)
        for i, t in enumerate(lines):
            label(14, y + 13 + 9 * i, t, 10)
fit()
manifest = json.loads((OUT / "verified.json").read_text())
for k, name in LABELS.items():
    src = BOARDS[k] if ECO else ROOT / manifest[NAMES[k]]["source"]
    digest = manifest["boards"][name] if ECO else manifest[NAMES[k]]["sha256"]
    assert hashlib.sha256(src.read_bytes()).hexdigest() == digest
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        subprocess.run([os.environ["KP"], HERE / "native.py", src, temp], check=True)
        data = json.loads((temp / "geometry.json").read_text())
        manual = {r["Ref"] for r in read("Hand-fit")}
        reviewed = {r["Ref"] for r in read("Orientation")}
        table(
            "Factory parts",
            "Fit TLV7034PWR (C3658291) at U103-U105 in place of schematic TLV7044. Keep the 100k pull-ups."
            if k == "Panel" and not ECO
            else "Bottom-side assembly. Match the MPN and part number in the quote before accepting placement.",
            [
                (16, "JLCPCB", 12),
                (39, "MPN", 26),
                (91, "QTY", 5),
                (102, "REFERENCES", 51),
            ],
            [
                [
                    r["JLCPCB Part #"],
                    r["Comment"],
                    1 + r["Designator"].count(","),
                    r["Designator"].replace(",", ", "),
                ]
                for r in read("BOM")
            ],
            1,
        )
        table(
            "Local assembly",
            "Fit through-hole parts after reflow. Follow the notes for open jumpers, cable leads and hand-selected parts.",
            [
                (16, "REF", 8),
                (34, "SIDE", 8),
                (51, "VALUE", 20),
                (94, "ASSEMBLY NOTE", 53),
            ],
            [
                [r["Ref"], r["Side"], r["Value"], r["Instructions"]]
                for r in read("Hand-fit")
            ],
        )
        placement("Top")
        placement("Bottom")
        if k != "J":
            probes(read("Probes"))
        native(src, temp)
doc.set_toc(contents)
doc.set_metadata(
    {
        "title": "Rastouille + J1 / Eco S7.8 prototype"
        if ECO
        else "Rastouille / First article - 68 ohm Core, S7.5.1 Controls, J1"
    }
)
doc.save(
    OUT / "Workshop.pdf" if ECO else OUT.parent / "First-article.pdf",
    deflate=True,
    garbage=4,
)
print("Saved", len(doc), "pages")
