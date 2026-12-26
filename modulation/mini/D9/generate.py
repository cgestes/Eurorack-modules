"""D9.0. Mini Rastouille, derived from the S7.5 power, analogue and panel circuits.
Generate a pair of KiCad projects into a fresh directory. Uses the shared drawing library.
"""

from pathlib import Path
import sys, json, shutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mixers/shared/tools"))
import schematic as sch
from schematic import Board, Page, DB, reg, pin, rect, poly, circ, diode, libitem


sch.K = "MiniD9"
G, D, V, P, N = "@GND", "@3V3", "@REF3", "@+12A", "@-12A"
X = "@VSYS"
H, A, L = "@V15", "@VA5", "@VIO3"
TI = "https://www.ti.com/lit/ds/symlink/"
CAP1210 = "Capacitor_SMD:C_1210_3225Metric"
TSSOP14 = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
PICO = "https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf"
SO = "Package_SO:SOIC-"
SM = "Package_TO_SOT_SMD:SOT-23"
CAP8 = "Capacitor_SMD:C_0805_2012Metric"
CAP12 = "Capacitor_SMD:C_1206_3216Metric"


PANEL = "MiniD9:"
upper = [
    D,
    G,
    "@LCD_SCK",
    G,
    "@LCD_DIN",
    "@LCD_DC",
    "@LCD_CS_N",
    "@LCD_RST_N",
    "@ENC_A",
    "@ENC_B",
    "@ENC_SW",
    G,
    "@S0",
    "@S1",
    "@S2",
    "@SR_LATCH",
    "@LED1",
    "@LED2",
    "@SR_CLK",
    G,
    "@SR_DATA",
    G,
    "@ADC_A",
    G,
    G,
    V,
]
lower = [
    n for sig in ("TRIG1", "TRIG2", "OUT1", "OUT2", "CV1", "CV2", "CLK_IN", "EOR1", "EOR2") for n in ("@" + sig, G)
]
lower_x = ["@MOD1", G, "@MOD2", "@XD"] + lower
assert len(upper) == 26 and len(lower) == 18


def block(name, pre, foot, left, right, w=10, dy=4, src=""):
    h = (max(len(left), len(right)) - 1) * dy // 2 + 3
    ps = []
    for side, rows in [(-1, left), (1, right)]:
        for j, r in enumerate(rows):
            if r:
                num, label, *kind = r
                ps.append(
                    pin(
                        num,
                        label,
                        side * (w + 3),
                        j * dy - (h - 3),
                        0 if side < 0 else 180,
                        kind[0] if kind else "passive",
                        3,
                    )
                )
    reg(name, pre, [(rect(-w, -h, w, h), ps)], foot, False, True, (0, -h - 4.9), (0, -h - 2.7), src)


IN, OUT, PI, PO, BI = "input", "output", "power_in", "power_out", "bidirectional"
gp = {
    0: "EDGE1_N",
    1: "EDGE2_N",
    2: "GATE0",
    3: "GATE1",
    4: "SHIFT_DRV",
    5: "DRIVE_N",
    6: "SR_LATCH",
    7: "SR_DATA",
    8: "LCD_DC",
    9: "CS_DRV",
    10: "CLK_DRV",
    11: "DIN_DRV",
    12: "ENC_A",
    13: "ENC_B",
    14: "ADC_SEL_N",
    15: "ENC_SW",
    16: "SPI_RX",
    17: "DAC_SEL_N",
    18: "SCK_SRC",
    19: "SDI_SRC",
    20: "S0_DRV",
    21: "S1",
    22: "S2",
    26: "ADC0",
    27: "GATE2",
    28: "LCD_RST_N",
}
gpins = [1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 17, 19, 20, 21, 22, 24, 25, 26, 27, 29, 31, 32, 34]


def gp_kind(k):
    if k in (0, 1, 2, 3, 7, 12, 13, 15, 16, 26, 27):
        return IN
    return OUT


pico = {p: ("GP" + str(k), gp_kind(k), "@" + gp[k]) for k, p in zip(gp, gpins)}
for i in [3, 8, 13, 18, 23, 28, 33, 38]:
    pico[i] = ("AGND" if i == 33 else "GND", PI, G)
pico.update(
    {
        30: ("RUN", IN, None),
        35: ("ADC_VREF", "passive", V),
        36: ("3V3", PO, D),
        37: ("3V3_EN", IN, None),
        39: ("VSYS", PI, X),
        40: ("VBUS", "passive", None),
    }
)


def bank(rows):
    return [(i, *pico[i][:2]) for i in rows]


block("Pico_2", "A", "MiniD9:Pico2_Sockets", bank(range(1, 21)), bank(range(40, 20, -1)), 16, 5, PICO)
block(
    "TEC2",
    "U",
    "Converter_DCDC:Converter_DCDC_TRACO_TEC2-12xxWI_24xxWI_48xxWI_THT",
    [(2, "IN+", PI), (1, "IN-", PI), (3, "REMOTE", IN)],
    [(6, "OUT+", PO), (7, "OUT-"), (5, "NC"), (8, "NC")],
    11,
    6,
    "https://www.tracopower.com/products/tec2wi.pdf",
)
block(
    "TPS7B69",
    "U",
    "Package_TO_SOT_SMD:SOT-223",
    [(1, "IN", PI), (2, "GND", PI)],
    [(3, "OUT", PO), (4, "TAB", PI)],
    9,
    8,
    TI + "tps7b69-q1.pdf",
)
block(
    "TLV803E", "U", SM, [(3, "VDD", PI), (1, "GND", PI)], [(2, "RST_N", "open_collector")], 9, 8, TI + "tlv803e.pdf"
)
block(
    "LVC125",
    "U",
    TSSOP14,
    [
        (2, "1A", IN),
        (5, "2A", IN),
        (9, "3A", IN),
        (12, "4A", IN),
        (1, "1OE_N", IN),
        (4, "2OE_N", IN),
        (10, "3OE_N", IN),
        (13, "4OE_N", IN),
    ],
    [(3, "1Y", OUT), (6, "2Y", OUT), (8, "3Y", OUT), (11, "4Y", OUT), None, (14, "VCC", PI), (7, "GND", PI)],
    10,
    5,
    "https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf",
)
block(
    "LV4T125",
    "U",
    TSSOP14,
    [
        (2, "1A", IN),
        (5, "2A", IN),
        (9, "3A", IN),
        (12, "4A", IN),
        (1, "1OE_N", IN),
        (4, "2OE_N", IN),
        (10, "3OE_N", IN),
        (13, "4OE_N", IN),
    ],
    [(3, "1Y", OUT), (6, "2Y", OUT), (8, "3Y", OUT), (11, "4Y", OUT), None, (14, "VCC", PI), (7, "GND", PI)],
    10,
    5,
    TI + "sn74lv4t125.pdf",
)
block(
    "LVC1G125",
    "U",
    SM + "-5",
    [(2, "A", IN), (1, "OE_N", IN)],
    [(4, "Y", OUT), (5, "VCC", PI), (3, "GND", PI)],
    9,
    6,
    TI + "sn74lvc1g125.pdf",
)
block(
    "HC595",
    "U",
    SO + "16_3.9x9.9mm_P1.27mm",
    [
        (14, "SER", IN),
        (11, "SRCLK", IN),
        (12, "RCLK", IN),
        (10, "SRCLR_N", IN),
        (13, "OE_N", IN),
        (16, "VCC", PI),
        (8, "GND", PI),
    ],
    [
        (15, "QA", OUT),
        (1, "QB", OUT),
        (2, "QC", OUT),
        (3, "QD", OUT),
        (4, "QE", OUT),
        (5, "QF", OUT),
        (6, "QG", OUT),
        (7, "QH", OUT),
        (9, "QHp", OUT),
    ],
    11,
    5,
    "https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf",
)
block(
    "HCS165",
    "U",
    SO + "16_3.9x9.9mm_P1.27mm",
    [
        (11, "D0", IN),
        (12, "D1", IN),
        (13, "D2", IN),
        (14, "D3", IN),
        (3, "D4", IN),
        (4, "D5", IN),
        (5, "D6", IN),
        (6, "D7", IN),
    ],
    [
        (1, "PL_N", IN),
        (2, "CP", IN),
        (15, "CE_N", IN),
        (10, "DS", IN),
        (9, "Q7", OUT),
        (7, "Q7_N", OUT),
        (16, "VCC", PI),
        (8, "GND", PI),
    ],
    11,
    5,
    "https://assets.nexperia.com/documents/data-sheet/74HCS165.pdf",
)
reg(
    "Inductor",
    "L",
    [(rect(-2, -1, 2, 1) + poly((-2, 0), (2, 0)), [pin(1, "~", -4, 0, 0, leng=2), pin(2, "~", 4, 0, 180, leng=2)])],
    "Inductor_SMD:L_Bourns-SRN4018",
    True,
    False,
    (0, -3.3),
    (0, -1.7),
    "https://www.bourns.com/docs/Product-Datasheets/srn4018.pdf",
)
block(
    "ADS8684A",
    "U",
    "Package_SO:TSSOP-38_4.4x9.7mm_P0.5mm",
    [
        (16, "AIN0P", IN),
        (17, "AIN0GND", IN),
        (18, "AIN1P", IN),
        (19, "AIN1GND", IN),
        (21, "AIN2P", IN),
        (20, "AIN2GND", IN),
        (23, "AIN3P", IN),
        (22, "AIN3GND", IN),
        *[(n, "NC") for n in (12, 13, 14, 15, 24, 25, 26, 27)],
        (10, "AUX_IN", IN),
        (11, "AUX_GND", IN),
        (4, "REFSEL", IN),
        (5, "REFIO"),
        (6, "REFGND", PI),
        (7, "REFCAP", OUT),
    ],
    [
        (38, "CS_N", IN),
        (37, "SCLK", IN),
        (1, "SDI", IN),
        (36, "SDO", "tri_state"),
        (2, "RST_PD_N", IN),
        (3, "DAISY", IN),
        (35, "ALARM", OUT),
        (9, "AVDD", PI),
        (8, "AGND", PI),
        (30, "AVDD", PI),
        (31, "AGND", PI),
        (32, "AGND", PI),
        (34, "DVDD", PI),
        (33, "DGND", PI),
        (28, "AGND", PI),
        (29, "AGND", PI),
    ],
    16,
    4,
    TI + "ads8684a.pdf",
)
block(
    "DAC81402",
    "U",
    "Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm",
    [
        (12, "SYNC_N", IN),
        (10, "SCLK", IN),
        (11, "SDIN", IN),
        (9, "SDO", "tri_state"),
        (13, "LDAC_N", IN),
        (16, "CLR_N", IN),
        (32, "RST_N", IN),
        (31, "FAULT_N", "open_collector"),
        (26, "REFIO"),
        (25, "REFGND", PI),
        (28, "AVDD", PI),
        (27, "AVSS", PI),
        (29, "AGND", PI),
        (30, "DVDD", PI),
        (15, "IOVDD", PI),
        (14, "GND", PI),
        (33, "EP", PI),
    ],
    [
        (n, k + letter, t)
        for letter, bank4 in zip("AB", [(8, 6, 5, 7), (17, 19, 20, 18)])
        for n, k, t in zip(bank4, ("OUT", "SENSEP", "SENSEN", "CCOMP"), (OUT, IN, IN, "passive"))
    ]
    + [(n, "NC") for n in (1, 2, 3, 4, 21, 22, 23, 24)],
    16,
    5,
    TI + "dac81402.pdf",
)

comparators = []
for inv, pos, out in ((2, 3, 1), (6, 5, 7), (9, 10, 8), (13, 12, 14)):
    drawing, pins = sch.opunit(inv, pos, out)
    comparators.append((drawing, pins[:2] + [pin(out, "OD", 8, 0, 180, "open_collector", 3)]))
reg(
    "TLV7044",
    "U",
    comparators + [sch.powunit(4, 11)],
    TSSOP14,
    False,
    True,
    (0, -8.2),
    (0, -6.6),
    TI + "tlv7044.pdf",
)
reg("OPA4197", "U", sch.quad, TSSOP14, False, True, (0, -8.2), (0, -6.6), TI + "opa4197.pdf")
ypins = [13, 14, 15, 12, 1, 5, 2, 4]
block(
    "HC4051",
    "U",
    SO + "16_3.9x9.9mm_P1.27mm",
    [(n, "Y" + str(i)) for i, n in enumerate(ypins)],
    [
        (16, "VCC", PI),
        (3, "Z"),
        (11, "S0", IN),
        (10, "S1", IN),
        (9, "S2", IN),
        (6, "EN_N", IN),
        (7, "VEE", PI),
        (8, "GND", PI),
    ],
    11,
    5,
    "https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf",
)
block(
    "R78E",
    "U",
    "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
    [(1, "IN", PI), (2, "GND", PI)],
    [(3, "OUT", PO)],
    8,
    6,
    "https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf",
)
block(
    "LCD_cable",
    "J",
    "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
    [(i + 1, x) for i, x in enumerate(("VCC", "GND", "DIN", "CLK", "CS", "DC", "RST", "BL"))],
    [],
    7,
    5,
    "https://www.waveshare.com/wiki/1.47inch_LCD_Module",
)
block(
    "Edit",
    "SW",
    "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
    [("C", "COM"), ("S2", "SW"), ("MP", "CASE")],
    [("A", "A"), ("B", "B"), ("S1", "SW")],
    10,
    8,
    "https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/",
)
# Vertical illuminated tactile button (NO switch pins 1/2 + integrated amber LED pins A/K)
block(
    "KeyLED",
    "SW",
    PANEL + "PB61303_LED",
    [("1", "SW1"), ("A", "LED+")],
    [("2", "SW2"), ("K", "LED-")],
    8,
    6,
    "https://www.thonk.co.uk/shop/illuminated-tact-switches/",
)

for rev in [False, True]:
    t = -1 if rev else 1
    reg(
        "SchottkyR" if rev else "Schottky",
        "D",
        [
            (
                diode(lambda x, y: (x * t, y))
                + poly((t, -1.3), (1.6 * t, -1.3), (1.6 * t, -0.9))
                + poly((t, 1.3), (0.4 * t, 1.3), (0.4 * t, 0.9)),
                [pin(1 if rev else 2, "~", -4, 0, leng=3), pin(2 if rev else 1, "~", 4, 0, 180, leng=3)],
            )
        ],
        "Diode_SMD:D_SMA",
        True,
        False,
        (0, -4),
        (0, -2.3),
        "https://www.vishay.com/docs/88746/ss12.pdf",
    )
reg(
    "Reverse",
    "D",
    [(diode(lambda x, y: (-y, -x)), [pin(1, "K", 0, -4, 270, leng=3), pin(2, "A", 0, 4, 90, leng=3)])],
    "Diode_SMD:D_SOD-123",
    False,
    False,
    (6, -1),
    (6, 1),
    "https://www.diodes.com/part/view/1N4148W",
)
block("LM4040", "U", SM, [(1, "K"), (2, "A")], [None, (3, "AUX")], 7, 8, TI + "lm4040.pdf")
reg(
    "OutJack",
    "J",
    [
        (
            rect(-5, -6, 5, 6),
            [pin("T", "T", -8, -4, 0, leng=3), pin("TN", "TN", -8, 0, 0, leng=3), pin("S", "S", -8, 4, 0, leng=3)],
        )
    ],
    PANEL + "PJ301M12",
    True,
    True,
    (0, -9),
    (0, -7.3),
)
DB["Jack"]["foot"] = PANEL + "PJ301M12"
DB["Pot"]["foot"] = PANEL + "Alpha_T18_single"
DB["MMBT3904"]["src"] = "https://www.onsemi.com/download/data-sheet/pdf/mmbt3904lt1-d.pdf"


for rows, nets_src in [(13, upper), (9, lower), (11, lower_x)]:
    for typ in ["PinHeader", "PinSocket"]:
        pins = []
        dy = 5
        top_y = -(rows - 1) * dy // 2
        for j in range(rows):
            for side in (-1, 1):
                num = 2 * j + (1 if side < 0 else 2)
                net = nets_src[num - 1]
                kind = "passive"
                if typ == "PinSocket":
                    if net == D or net == G:
                        kind = PO if num in [1, 2] and rows == 13 else "passive"
                    elif net in ["@S0", "@S1", "@S2", "@SR_LATCH", "@SR_CLK"]:
                        kind = OUT
                pins.append(pin(num, "~", side * 6, top_y + dy * j, 0 if side < 0 else 180, kind, 3))
        reg(
            typ + str(rows),
            "J",
            [(rect(-3, top_y - 3, 3, top_y + dy * (rows - 1) + 3), pins)],
            f"Connector_{typ}_2.54mm:{typ}_2x{rows:02d}_P2.54mm_Vertical",
            False,
            False,
            (0, top_y - 7.5),
            (0, top_y - 5.3),
        )


class Project(Board):
    small_passives = True

    def __init__(self, front, expanded=False):
        self.expanded = expanded
        self.front = front
        role = ["Core", "Panel", "X"][front]
        variant = "D9X" if expanded else "D9"
        self.revision = "D9X.1" if expanded else "D9.0"
        description = "4 HP   /   2 knobs, 3 jacks" if front == 2 else "8 HP   /   2 channels, 9 jacks"
        name = "Mini-" + variant + "-" + role
        sch.DISPLAY[name] = "Mini Rastouille " + variant + " / " + role
        sch.REVISIONS[name] = self.revision
        super().__init__(
            name,
            "Mini Rastouille    /    " + role + " board",
            f"{self.revision}   /   {description}   /   Engineering study   /   Review before layout",
        )

    def new(self, p, tile=None):
        self.seq[p] += 1
        return p + str(self.seq[p] + (100 * int(self.front)))

    def write(self, base):
        folder = base / self.name
        folder.mkdir(parents=True)
        for t in self.pages:
            s = (
                t.render([t])
                .replace("Doseur family", "MODUL.ARCORE    /    Mini Rastouille")
                .replace("Sheet index", "Board interface")
            )
            (folder / (t.file + ".kicad_sch")).write_text(s)
        lib = sorted({k for t in self.pages for k in t.lib})
        (folder / "MiniD9.kicad_sym").write_text(
            '(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'
            + "\n".join(libitem(k) for k in lib)
            + ")\n"
        )
        (folder / "sym-lib-table").write_text(
            '(sym_lib_table (version 7) (lib (name "MiniD9")(type "KiCad")(uri "${KIPRJMOD}/MiniD9.kicad_sym")(options "")(descr "Mini Rastouille D9.0")))\n'.replace(
                "D9.0", self.revision
            )
        )
        dest = folder / "MiniD9.pretty"
        dest.mkdir()
        (folder / "fp-lib-table").write_text(
            '(fp_lib_table (version 7) (lib (name "MiniD9")(type "KiCad")(uri "${KIPRJMOD}/MiniD9.pretty")(options "")(descr "D9.0 mechanical parts")))\n'.replace(
                "D9.0", self.revision
            )
        )
        if self.front:
            for f in ("PJ301M12", "Alpha_T18_single"):
                shutil.copyfile(ROOT / "hardware/Panel.pretty" / (f + ".kicad_mod"), dest / (f + ".kicad_mod"))
        for f in (Path(__file__).parent / "parts").glob("*.kicad_mod"):
            if self.front != 2 and (f.stem == "Pico2_Sockets") != self.front:
                shutil.copyfile(f, dest / f.name)
        name = self.name + ".kicad_pro"
        (folder / name).write_text(
            json.dumps(
                {
                    "meta": {"filename": name, "version": 1},
                    "schematic": {"annotate_start_num": 0},
                    "sheets": [[t.u, "Root"] if t.page == 1 else [t.link, t.name] for t in self.pages],
                },
                indent=2,
            )
        )
        for ref, part in self.parts.items():
            pins = [i[0] for _, ps in DB[part["symbol"]]["units"] for i in ps]
            assert sorted(part["pins"]) == sorted(pins), (ref, part)
        print(self.name, len(self.pages), "sheets,", len(self.parts), "symbols including test pads")


def notes(p, x, y, title, *lines):
    p.heading(x, y, title)
    for n, line in enumerate(lines):
        p.txt(x, y + 5 + 4.3 * n, line, 1.04)


def connect(p, k, x, y, nets, **kw):
    ref = p.obj(k, x, y, **kw)
    for no, lab, ox, oy, a, kind, _ in DB[k]["units"][0][1]:
        t = int(no) if no.isdigit() else no
        (p.left if ox < 0 else p.right)(x + ox, y + oy, nets[t])
    return ref


def flag(p, x, y, net):
    p.obj("Feed", x, y)
    p.right(x, y, net)


def cap(p, x, y, v, rail, bottom=G, kind="CV", **kw):
    ref = p.obj(kind, x, y, v, rp=(2.2, -1.15), vp=(2.2, 1.15), **kw)
    p.wire((x, y - 4), (x, y - 7))
    p.label(x, y - 7, rail)
    p.wire((x, y + 4), (x, y + 7))
    p.label(x, y + 7, bottom)
    return ref


def bridge(p, x, y, v, left, right, **kw):
    r = p.R(x, y, v, **kw)
    p.left(x - 4, y, left)
    p.right(x + 4, y, right)
    return r


def probe(p, x, y, net, label):
    p.obj("Probe", x, y, label)
    p.left(x - 4, y, net, 6)


reg(
    "Probe",
    "TP",
    [(circ(0, 0, 1.15), [pin(1, "~", -4, 0, leng=2.85)])],
    "TestPoint:TestPoint_Pad_D1.5mm",
    True,
    False,
    (0, -4),
    (0, 4),
)


def index(b):
    p = b.root
    f = b.front
    p.heading(15, 32, "01     /     Upper link    •    control, shift bus, ADC")
    p.heading(114, 32, "02     /     Lower link    •    nine patch jacks")
    for x, y, nets in [(56, 76, upper), (150, 82, lower_x if b.expanded else lower)]:
        n = len(nets) // 2
        k = ("PinSocket" if f else "PinHeader") + str(n)
        connect(p, k, x, y, dict(enumerate(nets, 1)), v=("Socket" if f else "Header") + f"    2 x {n}")
    p.line(205, 29, 205, 186)
    p.heading(216, 32, "03     /     Schematic sheets")
    for j, page in enumerate(b.pages[1:]):
        p.sheet(page, 216, 37 + j * 12.3, 97)
    notes(
        p,
        15,
        123,
        "Mating view    /    2.54 mm pitch",
        *(
            [
                "J1 to J101 (2x13). J2 to J102 (2x11). Mate D9X.1 boards only.",
                "J2 pins 1-4 carry MOD1, GND, MOD2 and XD. Pins 5-22 retain the D9 jack positions.",
                "J4 on Core connects to J201 on X using a 12-pin, 1 to 1 JST SH harness.",
                "Disconnect rack power before fitting or removing the cable.",
            ]
            if b.expanded
            else [
                "Core J1 (2x13) mates Panel J101. Core J2 (2x9) mates Panel J102.",
                "Pin numbers match across both links. Even pins of J2/J102 are GND.",
                "J2 carries TRIG1-2, OUT1-2, CV1-2, CLK and EOR1-2.",
                "Only pair D9.0 boards. Never mix with S7 or X.",
            ]
        ),
    )
    notes(
        p,
        15,
        152,
        "Two independent channels",
        "CLK feeds unpatched local triggers. The channels have separate EOR jacks.",
        "U9 reads CV1, CV2, CLK and CV X. U17 supplies edges for the first three."
        if b.expanded
        else "U9 reads CV1, CV2 and CLK. U17 supplies fast edges to GP2, GP3 and GP27.",
        "Eight wipers, two keys and six normal contacts with X fitted."
        if b.expanded
        else "One 4051 reads six controls. One 165 reads the keys and five normal contacts.",
        "Load U12 with zeros before taking DRIVE_N low.",
    )
    p.line(15, 181, 192, 181)
    p.txt(
        15,
        187,
        "Mini Rastouille D9X.1    /    8 HP    +    optional 4 HP X"
        if b.expanded
        else "Mini Rastouille D9.0    /    8 HP    /    No reset jack or expansion harness",
        1.18,
        True,
    )


def supply(b):
    p = Page(
        b,
        "Supply",
        "Power and reference",
        "Protect each rack rail independently. The 3.0 V shunt is used only by the Pico ADC and eight pots."
        if b.expanded
        else "Protect each rack rail independently. The 3.0 V shunt is used only by the Pico ADC and six pots.",
    )
    p.heading(15, 33, "01     /     Eurorack power     •     red stripe at J3 pin 1")
    p.obj("IDC5", 41, 60, "RACK  2x5", ref="J3")
    for n, net in enumerate(["@NEG_IN", G, G, G, "@POS_IN"]):
        p.left(35, 52 + 4 * n, net)
        p.right(47, 52 + 4 * n, net)
    for y, rev, start, end in [(46, False, "@POS_IN", P), (75, True, "@NEG_IN", N)]:
        p.left(90, y, start)
        p.obj("SchottkyR" if rev else "Schottky", 94, y, "SS14")
        p.wire((98, y), (150, y))
        p.label(150, y, end)
        p.shunt(111, y, "C", "100n / 50V", fp=CAP8)
        p.obj("CPVN" if rev else "CPV", 134, y + 8, "22u / 25V", rp=(2, -1), vp=(2, 1))
        p.wire((134, y), (134, y + 4))
        p.wire((134, y + 12), (134, y + 15))
        p.label(134, y + 15, G)
    notes(
        p,
        175,
        40,
        "Connector polarity",
        "Pins 1 and 2 go to -12 V. Pins 9 and 10 go to +12 V.",
        "Pins 3 through 8 join the ground plane. Mark pin 1 on rack side.",
        "SS14 cathode faces load on +12 V and header on -12 V.",
        "Negative electrolytic C4 has its positive end at ground.",
    )
    p.heading(175, 72, "Power sources for ERC    /    protected side")
    for j, net in enumerate((G, P, N, X)):
        flag(p, 182 + j * 32, 83, net)
    p.line(14, 96, 315, 96)
    p.heading(15, 104, "02     /     Rack to VSYS     •     leave Pico VBUS open")
    p.left(34, 119, P)
    p.wire((34, 119), (63, 119))
    p.shunt(43, 119, "C", "4u7 / 50V", fp=CAP12)
    p.obj("R78E", 74, 122, "R-78E5.0-0.5")
    p.left(63, 125, G)
    p.wire((85, 119), (123, 119))
    p.wire((94, 119), (94, 113))
    p.label(94, 113, "@REG5", -1)
    p.shunt(103, 119, "C", "10u / 16V", fp=CAP12)
    p.obj("Schottky", 127, 119, "SS14")
    p.wire((131, 119), (163, 119))
    p.shunt(144, 119, "C", "10u / 16V", fp=CAP12)
    p.label(163, 119, X)
    notes(
        p,
        184,
        111,
        "USB and rack power",
        "Pico includes a VBUS diode. D3 isolates the rack converter.",
        "USB runs Pico, LCD, illuminated buttons, 74HCS165 and 74HC595.",
        "U7, U8 and U13 have Ioff partial-power-down isolation.",
        "Budget LCD (~47 mA) + 2 button LEDs (~6 mA) on 3V3.",
    )
    p.line(14, 145, 315, 145)
    p.heading(15, 153, "03     /     ADC reference    •    Pico pin 35")
    p.left(36, 169, D)
    p.R(40, 169, "330R")
    p.wire((44, 169), (85, 169))
    p.wire((57, 169), (57, 163))
    p.label(57, 163, V)
    p.obj("LM4040", 95, 173, "LM4040A30IDBZR")
    p.left(85, 177, G)
    p.right(105, 177, G)
    cap(p, 137, 173, "4u7 / 10V", D, fp=CAP8)
    notes(
        p,
        173,
        158,
        "Reference loading",
        "REF3 now drives eight B100k pots and Pico ADC_VREF."
        if b.expanded
        else "REF3 now drives six B100k pots and Pico ADC_VREF.",
        "Plug detectors run ratiometrically from 3V3 — no REF3 buffer.",
        "Tie auxiliary pin 3 to anode. Return both near Pico AGND.",
        "Check REF3 regulation with all eight wipers connected."
        if b.expanded
        else "Check REF3 regulation with all six wipers connected.",
    )


DB["RailClamp"] = dict(
    DB["Schottky"],
    name="RailClamp",
    foot="Diode_SMD:D_SOD-128",
    src="https://assets.nexperia.com/documents/data-sheet/PMEG3030EP.pdf",
)


def rails(b):
    p = Page(
        b,
        "Rails",
        "Converter supplies and reset",
        "TEC 2-1213WI + LC pi-filter for 16-bit V15 headroom. VA5 and VIO3 run from rack power only.",
    )
    p.heading(15, 32, "01     /     Output headroom     •     LC pi-filtered +15 V")
    connect(p, "TEC2", 59, 52, {1: G, 2: P, 3: None, 5: None, 6: "@BOOST", 7: G, 8: None}, v="TEC 2-1213WI")
    cap(p, 23, 58, "4u7 / 50V", P, fp=CAP12)
    cap(p, 107, 55, "10u / 35V", "@BOOST", fp=CAP1210)
    p.obj("Inductor", 150, 50, "22uH  SRN4018")
    p.left(146, 50, "@BOOST")
    p.right(154, 50, H)
    cap(p, 182, 55, "47u / 25V", H, kind="CPV")
    cap(p, 206, 55, "100n / 50V", H, fp=CAP8)
    flag(p, 154, 65, H)
    for y, anode, cathode, ref in [(44, G, H, "D12"), (59, N, G, "D13")]:
        p.obj("RailClamp", 269, y, "PMEG3030EP", ref=ref)
        p.left(265, y, anode, 7)
        p.right(273, y, cathode, 7)
    p.txt(225, 33, "D12 / D13    •    place by U10. Scope both rails at startup.", 1.08, True)
    p.txt(225, 69, "Verify reverse excursions below 0.30 V with either rail absent.", 1.02)
    p.line(14, 73, 315, 73)
    p.heading(15, 81, "02     /     Quiet analogue rail and converter logic")
    for i, (net, rail, v) in enumerate([(P, A, "TPS7B6950QDCYRQ1"), (A, L, "TPS7B6933QDCYRQ1")]):
        x = 60 + 149 * i
        connect(p, "TPS7B69", x, 102, {1: net, 2: G, 3: rail, 4: G}, v=v)
        cap(p, x - 37, 105, "4u7 / 50V" if not i else "1u / 16V", net, fp=CAP12 if not i else CAP8)
        cap(p, x + 36, 105, "4u7 / 16V", rail, fp=CAP12)
        bridge(p, x + 65, 103, "10k" if not i else "2k2", rail, G)
    p.txt(
        15,
        120,
        "R2 holds VA5 below 30k to ground with rack off (ADS8684A protection). R3 bleeds VIO3. Both regulator tabs connect to ground.",
        1.08,
    )
    p.line(14, 127, 315, 127)
    p.heading(15, 136, "03     /     Hold converters in reset during VIO3 startup")
    connect(p, "TLV803E", 60, 160, {1: G, 2: "@CONV_RST_N", 3: L}, v="TLV803EA29DBZR")
    cap(p, 23, 161, "100n", L)
    bridge(p, 127, 158, "10k", L, "@CONV_RST_N")
    notes(
        p,
        179,
        145,
        "Reset release",
        "U6 open-drain 2.93 V threshold and 200 ms nominal delay.",
        "Wait for reset release and internal refs before enabling DAC.",
        "U6 watches VIO3 only. Verify V15 and -12A separately on bring-up.",
        "Periodically verify DAC DEVICEID/STATUS in instrument firmware",
        "to detect rack power cycling while USB keeps Pico alive.",
    )
    probe(p, 128, 178, "@CONV_RST_N", "Reset")


def logic(b):
    p = Page(
        b,
        "Control",
        "Pico 2, SPI0 and panel buses",
        "GP4 clocks U106. GP5 disables U12 when high. GP6 loads U106 and latches U12. GP7 reads the panel.",
    )
    p.heading(15, 31, "01     /     Controller")
    connect(p, "Pico_2", 60, 95, {i: r[2] for i, r in pico.items()}, v="Raspberry Pi Pico 2")
    p.line(112, 28, 112, 188)

    # Section 02: SPI0 with Pico-present U7 OE gating and VIO3 CS pull-ups
    p.heading(115, 31, "02     /     SPI0 (mode 1) + Pico-present CS guard")
    connect(
        p,
        "LVC125",
        147,
        56,
        {
            1: "@U7_OE_N",
            2: "@SCK_SRC",
            3: "@CLK_BUF",
            4: "@U7_OE_N",
            5: "@SDI_SRC",
            6: "@TX_BUF",
            7: G,
            8: "@ADC_CS_N",
            9: "@ADC_SEL_N",
            10: "@U7_OE_N",
            11: "@DAC_CS_N",
            12: "@DAC_SEL_N",
            13: "@U7_OE_N",
            14: L,
        },
        v="74LVC125APW",
    )
    cap(p, 183, 68, "100n", L)
    # Q5 senses 3V3 so U7 is Hi-Z when Pico is unpopulated; VIO3 pull-ups keep CS high.
    p.obj("MMBT3904", 222, 66, "MMBT3904", ref="Q5", rp=(4, -1), vp=(4, 1))
    p.R(208, 66, "100k")
    p.left(204, 66, D)
    p.wire((212, 66), (217, 66))
    p.shunt(214, 66, "R", "100k", dist=7)
    p.wire((224, 72), (224, 77))
    p.label(224, 77, G)
    p.R(224, 52, "10k", True, rp=(2, -1), vp=(2, 1))
    p.wire((224, 48), (224, 45))
    p.label(224, 45, L)
    p.wire((224, 56), (224, 60))
    p.right(224, 58, "@U7_OE_N", 5)

    for n, (net, out) in enumerate([("CLK_BUF", "SPI_CLK"), ("TX_BUF", "SPI_TX")]):
        bridge(p, 252, 39 + 9 * n, "33R", "@" + net, "@" + out)
    for n, net in enumerate(["ADC_CS_N", "DAC_CS_N"]):
        bridge(p, 296, 39 + 9 * n, "10k", L, "@" + net)
    for n, net in enumerate(["ADC_SEL_N", "DAC_SEL_N", "SCK_SRC", "SDI_SRC"]):
        bridge(p, 296, 57 + 9 * n, "10k" if n < 2 else "47k", D if n < 2 else G, "@" + net)

    connect(p, "LVC1G125", 147, 94, {1: G, 2: "@RX_BUS", 3: G, 4: "@RX_DRV", 5: D}, v="SN74LVC1G125DBVR")
    cap(p, 180, 94, "100n", D)
    bridge(p, 213, 88, "150R", "@RX_DRV", "@SPI_RX")
    bridge(p, 213, 100, "47k", "@RX_BUS", G)
    for n, net in enumerate(["ADC_DO", "DAC_DO"]):
        bridge(p, 258, 88 + n * 12, "100R", "@" + net, "@RX_BUS")

    p.line(113, 110, 315, 110)

    # Section 03: 74HC595 output shift register (LED1-2 + EOR1-2)
    p.heading(
        115,
        115,
        "03     /     LED, EOR and X gates" if b.expanded else "03     /     Output expander (LED1-2 + EOR1-2)",
    )
    connect(
        p,
        "HC595",
        148,
        147,
        {
            14: "@SDI_SRC",
            11: "@SCK_SRC",
            12: "@SR_LATCH",
            10: D,
            13: "@DRIVE_N",
            16: D,
            8: G,
            15: "@LED1",
            1: "@LED2",
            2: None,
            3: None,
            4: "@EOR_L1",
            5: "@EOR_L2",
            6: "@XLOG1" if b.expanded else None,
            7: "@XLOG2" if b.expanded else None,
            9: None,
        },
        v="74HC595D",
        ref="U12",
    )
    cap(p, 183, 166, "100n", D)
    bridge(p, 183, 124, "10k", D, "@SR_LATCH")

    p.line(201, 112, 201, 188)
    p.heading(206, 115, "04     /     Startup and independent panel clock")
    bridge(p, 228, 127, "4k7", D, "@DRIVE_N")
    for i in [1, 2]:
        bridge(p, 228, 127 + 11 * i, "47k", "@EOR_L" + str(i), G)
    bridge(p, 283, 127, "33R", "@SHIFT_DRV", "@SR_CLK")
    bridge(p, 283, 138, "47k", "@SR_CLK", G)
    notes(
        p,
        206,
        160,
        "SPI0 is shared with the 595",
        "Keep DRIVE_N high until the first zero frame is latched.",
        "After SPI traffic, shift the LED and gate byte last.",
        "Pulse GP6 low then high to latch and snapshot the keys.",
        "Read U106 MSB first. Clock on GP4, independent of the mux.",
    )
    # LCD & ADC series/pull resistors bottom-left under Pico
    for n, (net, out) in enumerate([("CLK_DRV", "LCD_SCK"), ("DIN_DRV", "LCD_DIN"), ("CS_DRV", "LCD_CS_N")]):
        bridge(p, 30, 156 + 8 * n, "33R", "@" + net, "@" + out)
    for n, net in enumerate(["CS_DRV", "LCD_RST_N"]):
        bridge(p, 66, 156 + 8 * n, "10k", D, "@" + net)
    for n, net in enumerate(["S0", "S1", "S2"]):
        bridge(p, 96, 156 + 8 * n, "100k", "@" + net, G)
    bridge(p, 98, 182, "33R", "@S0_DRV", "@S0", ref="R335")

    bridge(p, 30, 182, "100R", "@ADC_A", "@ADC0")


reg(
    "ADA4096",
    "U",
    sch.quad,
    TSSOP14,
    False,
    True,
    (0, -8.2),
    (0, -6.6),
    "https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf",
)


def park(p, k, ref, value, unit, x, y):
    # A quiet, unity-gain spare amplifier.
    p.obj(k, x, y, value, ref=ref, u=unit)
    p.left(x - 8, y + 3, G)
    p.wire((x - 8, y - 3), (x - 14, y - 3), (x - 14, y - 12), (x + 14, y - 12), (x + 14, y), (x + 8, y))


def buffers(b):
    p = Page(
        b,
        "Buffers",
        "High impedance pitch inputs",
        "U15A and B buffer CV1 and CV2. U15C buffers CLK. Branch to U17 before the slower converter filter.",
    )
    for i, src in enumerate(["CV1", "CV2", "CLK_IN"]):
        x = 72 + 152 * (i % 2)
        y = 54 + 46 * (i // 2)
        p.heading(x - 54, y - 21, f"0{i + 1}     /     {src}     to     ADC filter {i + 1}")
        p.obj("ADA4096", x, y, "ADA4096-4ARUZ", ref="U15", u=i + 1)
        p.left(x - 8, y + 3, "@" + src, 22)
        p.wire((x - 8, y - 3), (x - 16, y - 3), (x - 16, y - 14), (x + 18, y - 14), (x + 18, y))
        p.right(x + 8, y, f"@BUF{i + 1}", 25)
        p.txt(x - 54, y + 12, "Panel 2k21 / 2.2 nF  >  U15  >  Core 2k21 / 22 nF  >  U9", 1.06)
    if b.expanded:
        notes(
            p,
            170,
            79,
            "04     /     CV X",
            "See Expansion for U15D and both input filters.",
            "No fast comparator on this input.",
        )
    else:
        park(p, "ADA4096", "U15", "ADA4096-4ARUZ", 4, 224, 100)
        p.heading(170, 79, "04     /     Quiet spare")
    p.line(14, 122, 315, 122)
    p.heading(15, 129, "05     /     U15 supplies")
    p.obj("ADA4096", 42, 155, "ADA4096-4ARUZ", ref="U15", u=5, rp=(0, -9), vp=(0, -7))
    p.left(35, 152, H)
    p.left(35, 158, N)
    cap(p, 77, 155, "100n / 50V", H, fp=CAP8, ref="C64")
    cap(p, 111, 155, "100n / 50V", N, fp=CAP8, ref="C65")
    notes(
        p,
        153,
        132,
        "Pitch calibration",
        "Measure each patched jack at zero and a reference voltage.",
        "Only the Core 2k21 carries the converter bias current.",
        "Ignore unpatched CV. TN detection biases an empty input.",
        "Verify rail sequencing with active sources before enabling outputs.",
        "Check negative full scale at low line and with the rack off.",
    )


def adc(b):
    p = Page(
        b,
        "ADC",
        "16-bit CV and clock acquisition",
        "ADS8684A scans CV1, CV2, CLK and CV X. AUX is grounded."
        if b.expanded
        else "ADS8684A scans CV1, CV2 and CLK. AIN3 and AUX are grounded.",
    )
    p.heading(15, 32, "01     /     U9     •     ADS8684A (TSSOP-38)")
    nets = {
        1: "@SPI_TX",
        2: "@CONV_RST_N",
        3: G,
        4: G,
        5: "@ADC_REF",
        6: G,
        7: "@REFCAP",
        8: G,
        9: A,
        10: G,
        11: G,
        12: G,
        13: G,
        14: G,
        15: G,
        16: "@AIN1",
        17: G,
        18: "@AIN2",
        19: G,
        20: G,
        21: "@AIN3",
        22: G,
        23: "@AIN4" if b.expanded else G,
        24: G,
        25: G,
        26: G,
        27: G,
        28: G,
        29: G,
        30: A,
        31: G,
        32: G,
        33: G,
        34: L,
        35: None,
        36: "@ADC_DO",
        37: "@SPI_CLK",
        38: "@ADC_CS_N",
    }
    connect(p, "ADS8684A", 60, 90, {i: nets[i] for i in range(1, 39)}, v="ADS8684AIDBT")
    notes(
        p,
        15,
        155,
        "Channel map",
        "AIN0 = CV1. AIN1 = CV2. AIN2 = CLK.",
        "NC pads 12-15 and 24-27 tied to ground per pin table.",
        "AIN3 = CV X via U15D. See Expansion."
        if b.expanded
        else "Three channels per scan. Check throughput on hardware.",
        "REFSEL low enables internal 4.096 V reference.",
        "Range 0 (+/-10.24 V). Calibrate per channel and range.",
    )
    p.line(112, 29, 112, 187)
    p.heading(122, 32, "02     /     Second RC section (CV1, CV2, CLK)")
    for i, lbl in enumerate(("CV1", "CV2", "CLK")):
        dst = f"@AIN{i + 1}"
        x = 144 + 98 * (i % 2)
        y = 43 + 24 * (i // 2)
        p.left(x - 4, y, f"@BUF{i + 1}", 8)
        p.R(x, y, "2k21  0.1%")
        p.wire((x + 4, y), (x + 30, y))
        p.shunt(x + 14, y, "C", "22n C0G", fp=CAP12, dist=7)
        p.label(x + 30, y, dst)
        probe(p, x + 44, y + 10, dst, lbl)
    p.line(121, 116, 315, 116)
    p.heading(122, 122, "03     /     Pin-local bypass and reference capacitors")
    for x, net, pair in [(131, A, "9 / 8"), (197, A, "30 / 31"), (263, L, "34 / 33")]:
        p.txt(x, 129, "Supply pair " + pair, 1.02, True)
        cap(p, x, 141, "1u / 16V", net, fp=CAP8)
        cap(p, x + 26, 141, "22u / 16V", net, fp=CAP1210)
    cap(p, 131, 170, "22u / 16V", "@ADC_REF", fp=CAP1210)
    cap(p, 175, 170, "22u / 16V", "@REFCAP", fp=CAP1210)
    cap(p, 210, 170, "1u / 16V", "@REFCAP", fp=CAP8)
    notes(
        p,
        239,
        161,
        "Pins 5 & 7 to pin 6",
        "Keep returns short.",
        ">=10 uF effective @ bias.",
        "No external REF load.",
    )


def dac(b):
    p = Page(
        b,
        "DAC",
        "16-bit programmable outputs",
        "DAC81402 in RHB0032E. Local SENSEP at each pin. U11 handles patch faults and senses protected outputs.",
    )
    p.heading(15, 32, "01     /     U10     •     synchronous update")
    nets = {
        9: "@DAC_DO",
        10: "@SPI_CLK",
        11: "@SPI_TX",
        12: "@DAC_CS_N",
        13: L,
        14: G,
        15: L,
        16: L,
        25: G,
        26: "@DAC_REF",
        27: N,
        28: H,
        29: G,
        30: A,
        31: "@FAULT_N",
        32: "@CONV_RST_N",
        33: G,
    }
    for i, (out, sense, ground, comp) in enumerate([(8, 6, 5, 7), (17, 19, 20, 18)]):
        nets.update({out: f"@DAC{i + 1}", sense: f"@DAC{i + 1}", ground: G, comp: None})
    nets.update({n: None for n in (1, 2, 3, 4, 21, 22, 23, 24)})
    connect(p, "DAC81402", 61, 90, nets, v="DAC81402RHBR")
    bridge(p, 43, 151, "10k", L, "@FAULT_N")
    probe(p, 91, 151, "@FAULT_N", "Fault")
    notes(
        p,
        15,
        166,
        "Thermal pad 33",
        "Connect to ground plane (4-layer Core recommended).",
        "Keep exposed holes out of solderable pads.",
    )
    p.line(114, 29, 114, 186)
    p.heading(125, 32, "02     /     Decoupling     •     one pair per supply")
    for j, (net, pair) in enumerate([(H, "28 / 29"), (N, "27 / 29"), (A, "30 / 14"), (L, "15 / 14")]):
        x = 141 + 96 * (j % 2)
        y = 54 + 36 * (j // 2)
        p.txt(x, y - 12, "Supply pair " + pair, 1.08, True)
        cap(p, x, y, "100n / 50V", net, fp=CAP8)
        cap(p, x + 35, y, "10u / 35V" if j < 2 else "4u7 / 16V", net, fp=CAP1210 if j < 2 else CAP12)
    cap(p, 142, 121, "220n / 25V", "@DAC_REF", fp=CAP8)
    p.txt(178, 117, "REFIO to REFGND. Keep at least 150 nF effective at 2.5 V.", 1.08)
    p.txt(178, 124, "CCOMP floats. Keep each DAC pin load under 2 nF.", 1.08)
    p.line(123, 135, 315, 135)
    notes(
        p,
        125,
        144,
        "03     /     Start muted     •     never change a live range",
        "Keep each channel powered down while setting DACRANGE.",
        "Range 1 = 0..10 V, Range 5 = -5..+5 V. Write matching zero code.",
        "Commit with SOFT-LDAC before releasing power-down.",
        "Check mixed ranges, reset glitches and V15 ripple on bench.",
    )


def outputs(b):
    p = Page(
        b,
        "Outputs",
        "Protected CV and EOR jack drivers",
        "U11 senses the jack after 1k. Local 180 pF and series 82k / 2n2 feedback damp capacitive loads. U13 drives EOR1-2.",
    )
    for i in range(2):
        x = 79 + 156 * (i % 2)
        y = 55 + 50 * (i // 2)
        p.heading(x - 63, y - 25, f"0{i + 1}     /     OUT {i + 1}")
        p.obj("OPA4197", x, y, ref="U11", u=i + 1, rp=(0, -7.5), vp=(0, -5.9))
        p.R(x - 38, y + 3, "2k21  0.1%")
        p.left(x - 42, y + 3, f"@DAC{i + 1}", 6)
        p.wire((x - 34, y + 3), (x - 8, y + 3))
        p.shunt(x - 24, y + 3, "C", "10n C0G", fp=CAP12, dist=7)
        p.wire((x - 8, y - 3), (x - 14, y - 3), (x - 14, y - 20), (x + 9, y - 20))
        p.R(x + 13, y - 20, "4k7")
        p.wire((x + 17, y - 20), (x + 41, y - 20), (x + 41, y))
        p.C(x + 6, y - 9, "180p C0G")
        p.wire((x - 14, y - 9), (x + 2, y - 9))
        p.wire((x + 10, y - 9), (x + 13, y - 9), (x + 13, y))
        p.R(x - 7, y - 15, "82k", ref=f"R{72 + i}")
        p.C(x + 6, y - 15, "2n2 C0G", fp="Capacitor_SMD:C_0603_1608Metric", ref=f"C{60 + i}")
        p.wire((x - 14, y - 15), (x - 11, y - 15))
        p.wire((x - 3, y - 15), (x + 2, y - 15))
        p.wire((x + 10, y - 15), (x + 13, y - 15), (x + 13, y - 9))
        p.wire((x + 8, y), (x + 24, y))
        p.R(x + 28, y, "1k  2W", fp="Resistor_SMD:R_2512_6332Metric")
        p.wire((x + 32, y), (x + 49, y))
        p.label(x + 49, y, f"@OUT{i + 1}")
    for i in [0, 1]:
        park(p, "OPA4197", "U11", "OPA4197", 3 + i, 79 + 156 * i, 103)
        p.heading(16 + 156 * i, 83, f"0{3 + i}     /     Quiet spare")
    p.line(14, 122, 315, 122)
    p.heading(15, 128, "05     /     U11 bypass")
    p.obj("OPA4197", 38, 150, ref="U11", u=5, rp=(0, -9), vp=(0, -7))
    p.left(31, 147, H)
    p.left(31, 153, N)
    for i, net in enumerate((H, N)):
        cap(p, 58 + 42 * i, 150, "100n / 50V", net, fp=CAP8)
        cap(p, 77 + 42 * i, 150, "10u / 35V", net, fp=CAP1210)
    p.line(130, 124, 130, 188)
    p.heading(138, 128, "06     /     EOR1-2 gate outputs (0 to 5 V, Ioff-safe)")
    connect(
        p,
        "LV4T125",
        166,
        158,
        {
            1: G,
            2: "@EOR_L1",
            3: "@EOR_D1",
            4: G,
            5: "@EOR_L2",
            6: "@EOR_D2",
            7: G,
            8: "@XDRV1" if b.expanded else None,
            9: "@XLOG1" if b.expanded else G,
            10: G if b.expanded else A,
            11: "@XDRV2" if b.expanded else None,
            12: "@XLOG2" if b.expanded else G,
            13: G if b.expanded else A,
            14: A,
        },
        v="SN74LV4T125PWR",
        ref="U13",
    )
    cap(p, 199, 173, "100n", A)
    for i in range(2):
        y = 137 + 13 * i
        drv = f"@EOR_D{i + 1}"
        p.left(224, y, drv)
        p.wire((224, y), (266, y))
        p.R(270, y, "1k  0.5W", fp="Resistor_SMD:R_1206_3216Metric")
        p.right(274, y, f"@EOR{i + 1}", 8)
        p.obj("Clamp", 242, y + 5, "BAS70-04")
        p.wire((242, y), (242, y + 1))
        p.left(236, y + 5, G, 3)
        p.right(248, y + 5, A, 3)


def triggers(b):
    p = Page(
        b,
        "Triggers",
        "Trigger receivers",
        "Positive pulses at J2 turn on an NPN. Firmware detects falling edges on GP0-1.",
    )
    for i in range(2):
        x = 104 + 154 * i
        y = 78
        p.heading(x - 87, y - 35, f"0{i + 1}     /     TRIG {i + 1}     to     GP{i}")
        p.obj("MMBT3904", x, y, "MMBT3904", rp=(5, -1), vp=(5, 1))
        p.R(x - 56, y, "100k")
        p.left(x - 60, y, f"@TRIG{i + 1}")
        p.wire((x - 52, y), (x - 5, y))
        p.shunt(x - 40, y, "R", "100k")
        p.obj("Reverse", x - 20, y + 8, "1N4148W")
        p.wire((x - 20, y), (x - 20, y + 4))
        p.wire((x - 20, y + 12), (x - 20, y + 15))
        p.label(x - 20, y + 15, G)
        p.wire((x + 2, y + 6), (x + 2, y + 15))
        p.label(x + 2, y + 15, G)
        p.R(x + 2, y - 20, "10k", True, rp=(2, -1), vp=(2, 1))
        p.wire((x + 2, y - 24), (x + 2, y - 28))
        p.label(x + 2, y - 28, D)
        p.wire((x + 2, y - 16), (x + 2, y - 6))
        p.right(x + 2, y - 10, f"@EDGE{i + 1}_N", 12)
    p.line(15, 162, 315, 162)
    notes(
        p,
        15,
        169,
        "Normal chain",
        "Each TRIG has its own receiver and digital TN plug sensor on Panel.",
        "CLK uses U15C to drive U17C and ADS8684A AIN2.",
    )
    notes(
        p,
        176,
        169,
        "Timing",
        "Use GPIO IRQ edge latching in instrument firmware for sub-tick pulses.",
        "Empty-jack TN bias keeps Q1-2 base < 0.30 V in the resistor model.",
    )


def mux(p, x, y, i, signals, dest):
    nets = dict(zip(ypins, signals))
    nets.update({16: D, 3: dest, 11: "@S0", 10: "@S1", 9: "@S2", 6: G, 7: G, 8: G})
    connect(p, "HC4051", x, y, nets, v="74HC4051D", ref="U" + str(101 + i))
    cap(p, x + 54, y - 8, "100n", D)


def controls(b):
    p = Page(
        b,
        "Scan",
        "Eight controls on a shared reference" if b.expanded else "Six controls on a shared reference",
        "U101 reads two sets of RATE, SHAPE and LEVEL. Dedicated address pins keep the mux steady during plug scans.",
    )
    for j, k in enumerate(["RATE", "SHAPE", "LEVEL"]):
        x = 34 + 60 * j
        p.heading(x - 15, 33, "0" + str(j + 1) + "     /     " + k)
        for i in range(2):
            y = 55 + 37 * i
            p.obj(
                "Pot",
                x,
                y,
                "B100k detent" if j == 2 else "B100k",
                ref=f"RV{101 + 4 * j + i}",
                fp=PANEL + "Alpha_RV09AF_40" if j == 2 else None,
            )
            p.wire((x, y - 6), (x, y - 10))
            p.label(x, y - 10, V)
            p.wire((x, y + 6), (x, y + 10))
            p.label(x, y + 10, G)
            p.wire((x + 7, y), (x + 18, y))
            p.label(x + 18, y, "@" + k + str(i + 1))
            p.shunt(x + 12, y, "C", "100n", dist=7, rp=(2, -1), vp=(2, 1))
    p.line(193, 29, 193, 187)

    p.heading(205, 32, "04     /     GP26 ADC0")
    mux(
        p,
        247,
        62,
        0,
        ["@RATE1", "@RATE2", "@SHAPE1", "@SHAPE2", "@LEVEL1", "@LEVEL2"]
        + (["@MOD1", "@MOD2"] if b.expanded else [G, G]),
        "@ADC_A",
    )
    notes(
        p,
        15,
        134,
        "LEVEL trim",
        "RV109 and RV110 use a fixed pointer. Front view, pins down, 1 CCW at left.",
        "Record both end stops and the centre code per channel during calibration.",
        "Map centre to zero and the two half ranges independently.",
    )
    notes(
        p,
        205,
        127,
        "ADC readout",
        "Slots 6 and 7 read MOD 1 and 2 on X. See Expansion."
        if b.expanded
        else "Six wipers, 100 nF each. Unused slots read ground.",
        "Check mux settling and discard the first sample if needed.",
        "Use REF3 for these pots only. The LCD uses 3V3.",
    )


def interface(b):
    p = Page(
        b,
        "Interface",
        "Illuminated buttons, encoder and display",
        "Two independent switches, one push encoder and the display ribbon.",
    )
    p.heading(15, 32, "01     /     Illuminated channel keys (active-low switch + PWM LED)")
    for i in range(2):
        y = 49 + 24 * i
        connect(
            p,
            "KeyLED",
            52,
            y,
            {1: G, 2: f"@KEY{i + 1}_N", "A": f"@LED_A{i + 1}", "K": G},
            v=f"KEY {i + 1} LED",
            ref=f"SW{101 + i}",
        )
        bridge(p, 106, y - 3, "10k", D, f"@KEY{i + 1}_N")
        bridge(p, 106, y + 5, "470R", f"@LED{i + 1}", f"@LED_A{i + 1}")
    p.line(156, 29, 156, 145)
    p.heading(168, 32, "02     /     EDIT    •    push encoder")
    connect(
        p,
        "Edit",
        196,
        64,
        {"A": "@ENC_A", "B": "@ENC_B", "C": G, "S1": "@ENC_SW", "S2": G, "MP": G},
        v="EC11E15244B2",
        ref="SW105",
    )
    for i, net in enumerate(["@ENC_A", "@ENC_B", "@ENC_SW"]):
        bridge(p, 262, 56 + 15 * i, "2k2", D, net)
    p.line(156, 102, 315, 102)
    p.heading(168, 111, "03     /     SPI1     •     1.47 inch LCD")
    connect(
        p,
        "LCD_cable",
        198,
        146,
        dict(enumerate([D, G, "@LCD_DIN", "@LCD_SCK", "@LCD_CS_N", "@LCD_DC", "@LCD_RST_N", D], 1)),
        v="LCD harness",
        ref="J103",
    )
    cap(p, 228, 134, "100n", D)
    cap(p, 244, 134, "10u / 10V", D, fp=CAP8)
    notes(
        p,
        226,
        151,
        "Waveshare 22224",
        "Wire J103 directly by signal name. Check stack gap.",
        "BL stays on 3V3.",
        "LED1 and LED2 are driven by Core U12.",
        "470R gives ~2.8 mA amber glow per keycap.",
    )
    notes(
        p,
        15,
        152,
        "Button footprint",
        "MiniD9:PB61303_LED (7x7 mm vertical illuminated tact).",
        "Check key travel with a finger on EDIT.",
        "Verify plunger/cap height against Alpha 9 mm bushing.",
    )


def inputs(b):
    p = Page(
        b,
        "CV",
        "CV1, CV2 and CLK",
        "Two buffered 2.2 Mohm CV inputs and one buffered 220 kOhm clock. Independent normal contacts detect inserted cables.",
    )
    items = [
        ("CV IN 1", "J111", "CV1", "TN_CV1", "9"),
        ("CV IN 2", "J112", "CV2", "TN_CV2", "11"),
        ("CLK IN", "J115", "CLK_IN", "TN_CLK", "13"),
    ]
    for i, (title, jref, sig, tn, jpin) in enumerate(items):
        x = 38 + 152 * (i % 2)
        y = 47 + 42 * (i // 2)
        if b.expanded:
            jpin = str(int(jpin) + 4)
        p.heading(x - 22, y - 18, f"0{i + 1}     /     {title}   to   J102 pin {jpin}")
        p.obj("Jack", x, y + 4, title, ref=jref)
        p.right(x + 8, y + 4, "@" + tn)
        p.right(x + 8, y + 8, G)
        p.wire((x + 8, y), (x + 36, y))
        p.shunt(x + 26, y, "R", "2M2" if i < 2 else "220k", dist=7, rp=(2, -1), vp=(2, 1))
        p.R(x + 40, y, "2k21  0.1%")
        p.wire((x + 44, y), (x + 80, y))
        p.shunt(x + 58, y, "C", "2n2 C0G", fp=CAP12, dist=7)
        p.label(x + 80, y, "@" + sig)
    p.line(14, 162, 315, 162)

    notes(
        p,
        164,
        82,
        "Routing",
        "The CLK jack feeds both a Schmitt detector and a precision ADC channel.",
        "Use local TRIG when patched. Otherwise follow CLK when present.",
        "Ignore all three analogue input values when their jacks are empty.",
    )


def patch(b):
    p = Page(
        b,
        "Patch",
        "TRIG1-2, OUT1-2 and EOR1-2 jacks",
        "TRIG has TN sensing. Outputs leave TN open. See CV for the shared CLK and local CV jacks.",
    )
    p.heading(15, 31, "01     /     TRIG 1-2     •     independent TN sensing, software normalisation")
    for i in range(2):
        x = 32 + 140 * i
        p.obj("Jack", x, 51, "TRIG " + str(i + 1), ref=f"J{121 + i}")
        p.right(x + 8, 55, G)
        p.right(x + 8, 47, f"@TRIG{i + 1}", 20)
        p.right(x + 8, 51, f"@TN_TR{i + 1}", 10)
    p.line(14, 68, 315, 68)
    p.heading(15, 74, "02     /     OUT 1-2     •     16-bit programmable (0-10 V or +/-5 V)")
    for i in range(2):
        x = 56 + 140 * i
        p.obj("OutJack", x, 95, "OUT " + str(i + 1), ref=f"J{131 + i}")
        p.left(x - 8, 91, f"@OUT{i + 1}", 14)
        p.nc(x - 8, 95)
        p.left(x - 8, 99, G)
    p.line(14, 114, 315, 114)
    p.heading(15, 120, "03     /     EOR 1-2     •     0-5 V digital gate outputs (1k protected on Core)")
    for i in range(2):
        x = 56 + 140 * i
        p.obj("OutJack", x, 141, "EOR " + str(i + 1), ref=f"J{141 + i}")
        p.left(x - 8, 137, f"@EOR{i + 1}", 14)
        p.nc(x - 8, 141)
        p.left(x - 8, 145, G)
    p.line(14, 162, 315, 162)

    notes(
        p,
        15,
        168,
        "Three columns",
        "TRIG, CV and OUT follow the channel columns. The centre column holds CLK above EOR 1 and EOR 2.",
    )


def detection(b):
    p = Page(
        b,
        "Detect",
        "Five plug detectors",
        "BAS70-04 clamps protect each sense node during +/-13.2 V contact overlap.",
    )
    specs = [
        ("CV1", "TN_CV1", "U103", 1),
        ("CV2", "TN_CV2", "U103", 2),
        ("TR1", "TN_TR1", "U103", 3),
        ("TR2", "TN_TR2", "U103", 4),
        ("CLK", "TN_CLK", "U104", 1),
    ]
    for idx, (sig, tn, uref, unit) in enumerate(specs):
        col = idx // 3
        row = idx % 3
        x = 15 + 154 * col
        y = 43 + 29 * row
        p.R(x + 22, y, "390k")
        p.left(x + 18, y, "@" + tn, 5)
        p.wire((x + 26, y), (x + 86, y))
        # High-impedance dividers on CV only
        p.R(x + 40, y - 7, "1M2" if idx < 2 else "390k", True, rp=(2, -1), vp=(2, 1))
        p.wire((x + 40, y - 3), (x + 40, y))
        p.wire((x + 40, y - 11), (x + 40, y - 13))
        p.label(x + 40, y - 13, D)
        p.shunt(x + 40, y, "R", "3M3" if idx < 2 else "1M", dist=7, rp=(2, -1), vp=(2, 1))
        # BAS70-04 clamp (Pin 1 GND, Pin 2 3V3, Pin 3 sense)
        p.obj("Clamp", x + 62, y + 5, "BAS70-04")
        p.wire((x + 62, y), (x + 62, y + 1))
        p.left(x + 56, y + 5, G, 3)
        p.right(x + 68, y + 5, D, 3)
        p.obj("TLV7044", x + 94, y + 3, "TLV7044", ref=uref, u=unit)
        p.left(x + 86, y + 6, "@TRIP", 5)
        p.right(x + 102, y + 3, f"@{sig}_N", 6)
        p.wire((x + 76, y), (x + 76, y - 7))
        p.obj("Probe", x + 80, y - 7, sig, rp=(0, -4.5), vp=(0, -2.8))
    p.line(163, 29, 163, 124)
    p.txt(
        15,
        186,
        "TRIP = 2.12 V nominal. Check leakage on the 1M2 / 3M3 CV detectors, including contact overlap, unplugging and hot operation.",
        1.04,
        True,
    )

    for i in range(1 if b.expanded else 0, 3):
        x = 51 + i * 100
        p.obj("TLV7044", x, 158, "TLV7044", ref="U104", u=i + 2)
        p.left(x - 8, 155, "@TRIP")
        p.left(x - 8, 161, G)
        p.nc(x + 8, 158)


def digital(b):
    p = Page(
        b,
        "Digital",
        "Keys and plug detection",
        "GP6 loads U106 while low. Sample Q7 on GP7 before shifting with GP4. All inputs are active low.",
    )
    p.heading(15, 31, "01     /     One byte per scan")
    connect(
        p,
        "HCS165",
        62,
        65,
        {
            11: "@TR1_N",
            12: "@TR2_N",
            13: "@CV1_N",
            14: "@CV2_N",
            3: "@CLK_N",
            4: "@KEY1_N",
            5: "@KEY2_N",
            6: "@CVX_N" if b.expanded else D,
            1: "@SR_LATCH",
            2: "@SR_CLK",
            15: G,
            10: G,
            9: "@SR_DATA",
            7: None,
            16: D,
            8: G,
        },
        v="74HCS165D",
        ref="U106",
    )
    cap(p, 104, 76, "100n", D)
    notes(
        p,
        130,
        38,
        "Bit order from Q7",
        "Bit 7 reads CV X. Bits 6 and 5 are key 2 and key 1."
        if b.expanded
        else "Bit 7 reads high. Bits 6 and 5 are key 2 and key 1.",
        "Bits 4..0 indicate CLK, CV2, CV1, TRIG2 and TRIG1.",
        "A plugged cable opens TN, taking the comparator output low.",
        "Debounce before accepting new clocks and CV routes.",
    )
    p.heading(240, 31, "02     /     OD pull-ups (100k)")
    od_nets = ["TR1_N", "TR2_N", "CV1_N", "CV2_N", "CLK_N"]
    for i, net in enumerate(od_nets):
        x = 256 + 38 * (i // 5)
        y = 44 + 13 * (i % 5)
        bridge(p, x, y, "100k", D, "@" + net)

    p.line(14, 112, 315, 112)
    p.heading(15, 119, "03     /     Ratiometric TRIP threshold + 100 nF bypass")
    p.R(44, 136, "150k", True, rp=(2, -1), vp=(2, 1))
    p.wire((44, 132), (44, 128))
    p.label(44, 128, D)
    p.wire((44, 140), (44, 146))
    p.shunt(44, 146, "R", "270k", dist=7, rp=(2, -1), vp=(2, 1))
    p.wire((44, 146), (86, 146))
    p.shunt(66, 146, "C", "100n", dist=7)
    p.right(86, 146, "@TRIP", 6)
    probe(p, 98, 134, "@TRIP", "2.12 V")

    p.line(122, 115, 122, 186)
    p.heading(130, 119, "04     /     Comparator supplies")
    for i in range(2):
        y = 135 + 20 * i
        p.obj("TLV7044", 154, y, "TLV7044", ref=f"U{103 + i}", u=5, rp=(0, -8), vp=(0, -6.4))

        p.left(147, y - 3, D)
        p.left(147, y + 3, G)
        cap(p, 182, y, "100n", D)

    notes(
        p,
        212,
        137,
        "Power and bias",
        "U103 and U104 detect normal contacts only.",
        "The Core uses a separate fast threshold for gate events.",
        "Check the empty and inserted voltages at each test pad.",
    )


# PW14 pin numbers follow TI table 4-4, NOT the op-amp or X2QFN pinout.
reg(
    "TLV9034",
    "U",
    [sch.opunit(*pins) for pins in [(4, 5, 2), (6, 7, 1), (8, 9, 14), (10, 11, 13)]] + [sch.powunit(3, 12)],
    TSSOP14,
    False,
    True,
    (0, -8),
    (0, -6.4),
    TI + "tlv9034.pdf",
)


def schmitt(b):
    p = Page(
        b,
        "Schmitt",
        "CV and clock edge detectors",
        "Same order as U9. Each gate branches from a protected follower, before the 22 nF ADC filter. The TN contact detectors stay separate.",
    )
    for i, src in enumerate(["BUF1", "BUF2", "BUF3"]):
        x, y = 120, 46 + 34 * i
        n = 301 + i * 4
        p.obj("TLV9034", x, y, "TLV9034PWR", ref="U17", u=i + 1)
        p.left(x - 8, y - 3, "@FAST_REF", 6)
        p.R(x - 69, y + 3, "100k  0.1%", ref=f"R{n}")
        p.left(x - 73, y + 3, "@" + src, 6)
        p.wire((x - 65, y + 3), (x - 8, y + 3))
        p.R(x - 54, y - 4, "20k  0.1%", True, ref=f"R{n + 1}", rp=(2, -1), vp=(2, 1))
        p.wire((x - 54, y - 8), (x - 54, y - 11))
        p.label(x - 54, y - 11, D)
        p.wire((x - 54, y), (x - 54, y + 3))
        p.shunt(x - 33, y + 3, "R", "20k  0.1%", dist=6, ref=f"R{n + 2}", rp=(2, -1), vp=(2, 1))
        p.wire((x - 18, y + 3), (x - 18, y + 14), (x - 4, y + 14))
        p.R(x, y + 14, "274k  0.1%", ref=f"R{n + 3}")
        p.wire((x + 4, y + 14), (x + 13, y + 14), (x + 13, y))
        p.right(x + 8, y, f"@GATE{i}", 11)
    p.obj("TLV9034", 225, 137, "TLV9034PWR", ref="U17", u=4)
    p.left(217, 134, "@FAST_REF")
    p.left(217, 140, G)
    p.nc(233, 137)
    notes(
        p,
        173,
        45,
        "Pico 2 direct inputs",
        "GATE0 is CV1 on GP2. GATE1 is CV2 on GP3.",
        "GATE2 is CLK on GP27. Use GPIO mode on this pin.",
        "Arm rising edges only after plug detection has settled.",
        "The dedicated TRIG receivers invert on GP0 and GP1.",
        "Measure minimum pulse width under full display and SPI load.",
    )
    p.line(15, 167, 314, 167)
    bridge(p, 37, 181, "10k  0.1%", D, "@FAST_REF", ref="R333")
    bridge(p, 93, 181, "9k76  0.1%", "@FAST_REF", G, ref="R334")
    cap(p, 118, 180, "100n", "@FAST_REF", ref="C80")
    p.obj("TLV9034", 175, 181, "TLV9034PWR", ref="U17", u=5)
    p.left(168, 178, D)
    p.left(168, 184, G)
    cap(p, 199, 181, "100n", D, ref="C72")


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    for front, sheets in [
        (False, [supply, rails, logic, buffers, adc, dac, outputs, triggers, schmitt]),
        (True, [controls, interface, inputs, patch, detection, digital]),
    ]:
        b = Project(front)
        for draw in sheets:
            draw(b)
        index(b)
        b.write(dest)
