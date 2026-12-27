"""Build the prototype book from the release audit, native layer plots and schematic."""

import re, csv, io, json, subprocess, sys, tempfile
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader, PdfWriter, Transformation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import PRODUCTS, set_job
from values import DISPLAY, REVISIONS, EXPANDER_REV

module = sys.argv[1]
assert module in ("B-CV", "B-SEND")
d = PRODUCTS[module]
parts = json.loads((Path(sys.argv[2]) / (module + "-placement.json")).read_text())
stats = json.loads((d / "Validation.json").read_text())
cv = module == "B-CV"

title = DISPLAY[module]
rev = EXPANDER_REV[module]
w = 39.57 if cv else 70.05
P, H = 1191, 842
navy = "#10293D"
ink = "#153D4C"
muted = "#4D6472"
teal = "#007566"
amber = "#AF461E"
grey = "#D8E6EB"
bg = "#F2F7F9"
manual = "#FFE5D3"
auto = "#CEEDE7"
buf = io.BytesIO()
c = Canvas(buf, pagesize=(P, H))


def rect(x, y, a, b, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H - y - b, a, b, stroke=0, fill=1)


def dot(x, y, r, color):
    c.setFillColor(HexColor(color))
    c.circle(x, H - y, r, stroke=0, fill=1)


def text(x, y, s, size=13, color=navy, bold=False, align="left", width=None):
    font = "Helvetica-Bold" if bold else "Helvetica"
    s = str(s)
    if width and s:
        size = min(size, width / stringWidth(s, font, 1))
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align](
        x, H - y, s
    )


def head(name, note):
    rect(0, 0, P, 5, teal)
    text(46, 45, title + "    /    " + rev, 22, teal, True)
    text(
        1144,
        43,
        REVISIONS[module] + "    /    " + ("8 HP" if cv else "14 HP") + "    /    PROTOTYPE",
        11,
        muted,
        True,
        "right",
    )
    text(45, 91, name, 33, navy, True)
    text(45, 117, note, 13, muted)


def end():
    rect(46, 800, P - 92, 1, grey)
    text(
        46,
        821,
        title
        + f"   /   {rev}       •       KiCad 10       •       All dimensions in mm       •       Verify fit on the first assembled pair.",
        10,
        muted,
    )
    text(1144, 821, "%02d" % c.getPageNumber(), 11, ink, True, "right")
    c.showPage()


def rows(file):
    return list(csv.DictReader((d / file).read_text().splitlines()))


def table(x, y, cols, labels, records, dy=22, sz=11):
    for i, rec in enumerate([labels] + records):
        top = y + i * dy
        rect(x, top, sum(cols), dy, navy if not i else (bg if i % 2 else "#FFFFFF"))
        left = x
        for j, (value, dx) in enumerate(zip(rec, cols)):
            text(
                left + 7,
                top + dy * 0.69,
                value,
                sz,
                "#FFFFFF" if not i else (teal if j == 0 else ink),
                not i or j == 0,
                width=dx - 13,
            )
            left += dx


def overview():
    head(
        "Balance and VCA control" if cv else "Three stereo send buses",
        "01   Build and checks      /      02–03   Placement      /      04   Probe map      /      05–06   Parts      /      07–10   Copper      /      11 onward   Schematic",
    )
    rect(46, 146, 622, 543, bg)
    c.drawImage(
        ImageReader(str(d / "Preview.png")),
        46,
        H - 689,
        622,
        543,
        preserveAspectRatio=True,
        mask="auto",
    )
    text(46, 715, "Top of the assembly panel", 15, teal, True)
    text(
        46,
        737,
        "Face rear on the left. Engine front on the right. Remove the rails and smooth the tabs.",
        12,
        muted,
    )
    text(
        46,
        758,
        "Fit both boards in the same module. The headers supply the mechanical support.",
        12,
        muted,
    )
    x = 700
    text(x, 172, "One top stencil", 21, ink, True)
    text(
        x,
        199,
        f"{stats['panel_mm'][0]:.2f} × {stats['panel_mm'][1]}   /   4 layers   /   1.6 thick   /   Economic",
        14,
        muted,
    )
    body = []
    for n in ("Face", "Engine"):
        r = stats["checks"][n]
        body.append(
            [n, f"{r['track_mm']/1000:.3f}", r["vias"], r["ground_vias"], r["placed"], r["manual"]]
        )
    table(
        x,
        220,
        [75, 69, 55, 90, 78, 78],
        ["Board", "Track m", "Vias", "GND vias", "Machine", "Hand"],
        body,
        26,
        12,
    )
    text(x, 339, "Build sequence", 20, ink, True)
    if cv:
        steps = [
            "Verify six 125 mW 2k2 parts and pin 1 on all 18 diodes.",
            "Fit the sockets, headers and keyed IDC connectors.",
            "Seat six single B10k pots and 12 PJ301M-12 jacks.",
            "Use the panel to align the hardware before soldering.",
        ]
        tests = [
            "Check both biases and all 12 outputs. Keep VCA at 0 to +5 V.",
            "Sweep BAL to -5 V at full left with VCA open, then at 2.5 V.",
            "Check recovery and a left-command shift of at most 5 mV.",
        ]
    else:
        steps = [
            "Solder the six front 0402 LEDs before the controls.",
            "Fit stack and IDC connectors, then six PJ301M-12 jacks.",
            "Align 18 dual A10k pots to the panel before soldering.",
            "Watch the two LED polarities in each window.",
        ]
        tests = [
            "Inject one channel at a time. Check L/R and each bank.",
            "Check bleed with sends down and with the peak LED on.",
            "Repeat at high level and test the SUM and ROW cables.",
        ]
    for i, s in enumerate(steps):
        text(x, 368 + i * 23, str(i + 1) + "    " + s, 13, ink)
    text(x, 485, "First power-up", 20, ink, True)
    for i, s in enumerate(
        [
            "Align the pin 1 squares. Use a current-limited supply.",
            "Check polarity and the rails before attaching Doseur P5.",
        ]
        + tests
    ):
        text(x, 514 + 22 * i, s, 13, ink)
    rect(x, 642, 445, 117, bg)
    text(x + 16, 669, "11 mm between PCB surfaces", 15, teal, True)
    text(x + 16, 693, "Face sockets 8.5 mm   /   Engine headers 2.5 mm", 13, ink)
    text(
        x + 16,
        715,
        "2.54 mm pitch, "
        + ("one 36-way row and one 12-way row." if cv else "two 36-way rows on each board."),
        13,
        ink,
    )
    text(x + 16, 737, "Keep leads under 2 mm. Check the 5.4 mm cans.", 13, ink)
    end()


def placement(board):
    head(
        board + " placement",
        "View each populated surface directly. Teal marks machine parts, peach marks hand assembly and red dots mark pin 1. Zoom for 0402 references.",
    )
    for side, xc, name in [("Top", 310, "Front"), ("Bottom", 881, "Rear")]:
        k = 5.61
        top = 164

        def X(x):
            return xc + k * ((w - x if side == "Bottom" else x) - w / 2)

        def Y(y):
            return top + k * y

        text(
            xc, 151, name + ("   /   mirrored" if side == "Bottom" else ""), 14, ink, True, "center"
        )
        rect(xc - w * k / 2 - 1, top - 1, w * k + 2, 110 * k + 2, navy)
        rect(xc - w * k / 2, top, w * k, 110 * k, bg)
        items = [r for r in parts if r["board"] == board]
        for r in items:
            if r["side"] == side or r["smd"]:
                continue
            for num, x, y, *_ in r["pads"]:
                dot(X(x), Y(y), 2.3, "#B2C7CF")
        for r in items:
            if r["side"] != side:
                continue
            a, b, u, v = r["box"]
            x, y = X((a + u) / 2), Y((b + v) / 2)
            dx, dy = (u - a) * k, (v - b) * k
            rect(x - dx / 2, y - dy / 2, dx, dy, teal if r["auto"] else amber)
            rect(
                x - dx / 2 + 0.24,
                y - dy / 2 + 0.24,
                dx - 0.48,
                dy - 0.48,
                auto if r["auto"] else manual,
            )
            c.saveState()
            c.translate(x, H - y)
            if dy > dx * 1.17:
                c.rotate(90)
                dx, dy = dy, dx
            small = dy < 12
            label = r["ref"]
            size = min(
                12,
                dy * 0.74 if small else dy * 0.36,
                (dx - 1) / stringWidth(label, "Helvetica-Bold", 1),
            )
            text(0, H + (size * 0.35 if small else -size * 0.12), label, size, navy, True, "center")
            if not small and dy > 13:
                text(
                    0,
                    H + size * 0.87,
                    r["value"],
                    min(10, size * 0.85),
                    ink,
                    False,
                    "center",
                    width=dx - 2,
                )
            c.restoreState()
            if r["ref"].startswith(("J", "D", "Q", "U", "RV")) or r["foot"].startswith("CP_"):
                for num, px, py, *_ in r["pads"]:
                    if num == "1":
                        dot(X(px), Y(py), min(1.9, dy * 0.12), "#D83925")
        if board == "Engine" and side == "Bottom":
            for r in rows("Core/Test-points.csv"):
                dot(
                    X(float(r["X from left mm"])), Y(float(r["Y from top mm"])), 0.75 * k, "#C58B17"
                )
    end()


def probes():
    head(
        "Rear test points",
        "Face the Engine rear. X starts at the left edge in this rear view. Y starts at the top. All pads are 1.5 mm in diameter with no paste.",
    )
    img = str(d / "Rear.png")
    c.drawImage(img, 46, H - 783, 415, 650, preserveAspectRatio=True, mask="auto")
    data = []
    for r in rows("Core/Test-points.csv"):
        data.append(
            [
                r["Reference"],
                r["Net"].split("/")[-1],
                f"{w-float(r['X from left mm']):.2f}",
                r["Y from top mm"],
                r["Gap mm"],
                r["Nearest"],
            ]
        )
    table(
        502,
        156,
        [84, 131, 75, 75, 114, 106],
        ["Pad", "Signal", "Rear X", "Y", "Edge gap", "Nearest"],
        data,
        26,
        13,
    )
    text(502, 699, "Probe clearance", 17, teal, True)
    text(502, 725, "Gap is measured to the nearest other exposed pad, including plated pins.", 13)
    text(
        502,
        747,
        "The CAD coordinate file uses front-view X. Rear X in this table is the board width minus CAD X.",
        13,
        width=620,
    )
    end()


def designators(refs):
    spans = []
    for ref in sorted(refs):
        prefix, num = re.fullmatch(r"([A-Z]+)([0-9]+)", ref).groups()
        num = int(num)
        if spans and spans[-1][0] == prefix and num == spans[-1][2] + 1:
            spans[-1][2] = num
        else:
            spans.append([prefix, num, num])
    return ", ".join(f"{r}{a}" + (f"-{r}{b}" if b > a else "") for r, a, b in spans)


def bom():
    head(
        "Machine assembly",
        "The BOM and CPL in Order use the combined panel. Check supplier rotations and live inventory before checkout.",
    )
    cat = {r["Value"]: r for r in rows("Catalog.csv")}
    data = []
    for r in rows(set_job(d) / "BOM.csv"):
        a = r["Comment"]
        p = cat[a]
        data.append(
            [
                a,
                len(r["Designator"].split(",")),
                p["Manufacturer"],
                p["MPN"],
                p["JLCPCB Part #"],
                designators(r["Designator"].split(",")),
            ]
        )
    table(
        46,
        145,
        [108, 40, 130, 148, 88, 585],
        ["Value", "Qty", "Manufacturer", "Part number", "JLCPCB", "References"],
        data,
        22,
        10.9,
    )
    end()
    head(
        "Hand assembly",
        "Coordinates and rotation in Hand-fit.csv refer to the separated boards. Use the actual mating sides and match pin 1.",
    )
    groups = {}
    for r in rows("Hand-fit.csv"):
        key = (r["Board"], r["Side"], r["Value"], r["Footprint"], r["Part"])
        groups.setdefault(key, []).append(r["Reference"])
    data = [
        [b, s, val, len(rr), foot, mpn, designators(rr)]
        for (b, s, val, foot, mpn), rr in groups.items()
    ]
    table(
        46,
        149,
        [81, 82, 106, 43, 264, 163, 360],
        ["Board", "Surface", "Value", "Qty", "Footprint", "LED part", "References"],
        data,
        29,
        12,
    )
    text(46, 697, "Mechanical checks", 18, teal, True)
    text(
        46,
        724,
        "Use Alpha 9 mm T18 controls with the indicated gang count and Thonkiconn jacks. Dry-fit the actual parts and panel before soldering.",
        14,
    )
    text(
        46,
        750,
        "Fit the keyed IDC headers to the rear of the Engine. Align the red stripe with power pin 1. Check cable clearance over the test pads.",
        14,
    )
    end()


def create():
    overview()
    placement("Face")
    placement("Engine")
    probes()
    bom()
    layers = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
    for k in layers:
        head(
            "Copper   /   " + k,
            "Front view of the separated boards. The assembly panel reverses the Face. The two dedicated ground layers line up on panel In1.Cu.",
        )
        for j, n in enumerate(("Face", "Engine")):
            text(
                [310, 881][j],
                152,
                n + ("   /   GND" if k == ("In2.Cu", "In1.Cu")[j] else ""),
                14,
                ink,
                True,
                "center",
            )
        end()
    c.save()
    doc = PdfWriter()
    doc.append(PdfReader(io.BytesIO(buf.getvalue())))
    with tempfile.TemporaryDirectory() as work:
        for xc, n in [(310, "Face"), (881, "Engine")]:
            path = Path(work) / (n + ".pdf")
            subprocess.run(
                [
                    "kicad-cli",
                    "pcb",
                    "export",
                    "pdf",
                    "--mode-multipage",
                    "--layers",
                    ",".join(layers),
                    "--common-layers",
                    "Edge.Cuts",
                    "--no-property-popups",
                    "-o",
                    path,
                    d / n / (n + ".kicad_pcb"),
                ],
                check=True,
            )
            plots = PdfReader(path)
            assert len(plots.pages) == 4
            mm = 72 / 25.4
            for i, page in enumerate(plots.pages):
                scale = 5.61 / mm
                x = xc - 5.61 * (100.2 + w / 2)
                y = H - 164 - scale * (float(page.mediabox.height) - 49.25 * mm)
                doc.pages[i + 6].merge_transformed_page(
                    page, Transformation().scale(scale).translate(x, y)
                )
    for n, i in [
        ("Build overview", 0),
        ("Face", 1),
        ("Engine", 2),
        ("Probe map", 3),
        ("Machine parts", 4),
        ("Hand assembly", 5),
        ("Copper layers", 6),
    ]:
        doc.add_outline_item(title=n, page_number=i)
    doc.append(d / "Schematic" / (module + ".pdf"), outline_item="Circuit and stack")
    doc.add_metadata({"/Title": title + f"  /  {rev} prototype guide"})
    doc.write(d / "Build.pdf")
    assert len(PdfReader(d / "Build.pdf").pages) == (20 if cv else 22)


create()
