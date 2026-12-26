"""Generate J and derive the host option without modifying the S7.5 source."""

from pathlib import Path
import sys, csv, shutil, tempfile

S = Path("../../Rastouille/hardware").resolve()
sys.path.insert(0, str(S))
import generate as g

g.sch.REV = "J1.0"
G, V = g.G, g.V


class Joy(g.Project):
    def __init__(self):
        self.front = 2
        g.Board.__init__(
            self,
            "Rastouille-J",
            "Rastouille J    /    Passive joystick and two CV inputs",
            "12 HP    /    One accessory on J6    /    Core R1 = 68R, 1%    /    3 x 10k linear and one isolated momentary switch",
        )


b = Joy()
p = b.root
p.heading(15, 32, "01     /     Straight 14-way JST SH")
g.harness(p, 54, 87, "J201")
g.notes(
    p,
    15,
    144,
    "Core S7.5    /    Fit R1 = 68R first",
    "J201 to J6. Match pin 1 to pin 1.",
    "Cold plug only. Remove X.",
    "REF3 is the 3 V control reference.",
    "BIAS_X feeds only the normal sensors.",
    "No connection to rack power or J4.",
)
p.line(95, 29, 95, 186)
p.heading(105, 32, "02     /     JH-D400X-R4    •    Three axes and Hold    /    flying leads")
g.block("Axis", "J", "Rastouille:Wire3", [(1, "HIGH"), (2, "WIPER"), (3, "LOW")], [], w=8, dy=5)
g.block("Cap", "J", "Rastouille:Wire2", [(1, "FEED"), (2, "SENSE")], [], w=8, dy=6)
for i, n in enumerate(["X", "Y", "TWIST"]):
    g.connect(
        p, "Axis", 141 + i * 50, 54, {1: V, 2: g.mods[i], 3: G}, v=n + "  10k", ref=f"J{204 + i}"
    )
g.connect(p, "Cap", 291, 54, {1: "FEED", 2: "@MOD4"}, v="CAP  N.O.", ref="J207")
g.bridge(p, 126, 77, "22k", V, "FEED", ref="R207")
g.bridge(p, 187, 77, "47k", "@MOD4", G, ref="R208")
p.txt(218, 74, "Use the switch OR a resistive pad on J207.", 1.08)
p.txt(218, 79, "MOD4 also sees 4M7 and 100 nF on the Panel.", 1.08)
p.line(104, 87, 315, 87)
for i in range(2):
    x = 122 + 106 * i
    j = 5 + i
    p.heading(x - 15, 95, f"0{i + 3}     /     CV{j}    •    switched jack")
    p.obj("Jack", x, 129, f"CV{j}", ref=f"J{202 + i}")
    p.right(x + 8, 133, G)
    p.wire((x + 8, 125), (x + 17, 125), (x + 17, 112), (x + 35, 112))
    p.R(x + 39, 112, "2k21  0.1%", ref=f"R{201 + i}")
    p.right(x + 43, 112, f"@CV{j}", 13)
    p.wire((x + 8, 129), (x + 35, 129))
    p.R(x + 39, 129, "390k", ref=f"R{203 + i}")
    p.right(x + 43, 129, f"@XD{j}", 15)
    p.R(x + 50, 138, "1M2", True, ref=f"R{205 + i}", rp=(2, -1), vp=(2, 1))
    p.wire((x + 50, 129), (x + 50, 134))
    p.wire((x + 50, 142), (x + 50, 147))
    p.label(x + 50, 147, "@BIAS_X")
g.notes(
    p,
    106,
    160,
    "Host interface    /    1% resistors unless marked",
    "Tip to buffer and ADC on Core. Normal to plug detector through J6 and J5. Sleeve to ground.",
    "Control wipers to U102 on the main Panel. Select J and calibrate axes on the host. There is no accessory ID.",
    "Measure REF3 at the joystick with the switch held and the display active. Check plug detection and trigger capture separately.",
)
D = Path("Rastouille-J")
# Write to a staging directory first. Preserve any extra user library entries.
with tempfile.TemporaryDirectory() as work:
    b.write(Path(work))
    generated = Path(work) / D
    for f in ["PB61303_LED", "Alpha_T18_single"]:
        (generated / "Rastouille.pretty" / (f + ".kicad_mod")).unlink()
    shutil.copytree(generated, D, dirs_exist_ok=True)
lib = D / "Rastouille.pretty"
shutil.copy("lib/PJ301M12.kicad_mod", lib)
for n in (2, 3):
    body = f"""(footprint "Wire{n}" (version 20240108) (generator "pcbnew") (layer "F.Cu")
 (descr "Stranded wire termination, 2.54 mm pitch, rear entry, front solder")
 (attr through_hole)
 (fp_text reference "J**" (at 0 -2.5)(layer "F.SilkS")(effects (font (size 1 1)(thickness 0.15))))
 (fp_text value "Wire{n}" (at 0 2.5)(layer "F.Fab")(effects (font (size 1 1)(thickness 0.15))))
 (fp_rect (start -1.25 -1.25)(end {2.54 * (n - 1) + 1.25} 1.25)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))"""
    for j in range(n):
        body += f'\n (pad "{j + 1}" thru_hole {"circle" if j else "rect"} (at {2.54 * j} 0)(size 1.9 1.9)(drill 1)(layers "*.Cu" "*.Mask"))'
    (lib / f"Wire{n}.kicad_mod").write_text(body + ")\n")
# Keep exact original copper and restrict edits to the one value in both design files.
host = Path("host-68R/Rastouille-Core")
host.mkdir(exist_ok=True, parents=True)
for f in (S / host.name).iterdir():
    if f.name == "sym-lib-table" or f.suffix in {
        ".kicad_sch",
        ".kicad_pro",
        ".kicad_sym",
        ".kicad_pcb",
        ".kicad_dru",
    }:
        data = f.read_bytes()
        if f.name in ["Supply.kicad_sch", "Rastouille-Core.kicad_pcb"]:
            assert data.count(b'"330R"') == 1 and data.count(b'"Reference" "R1"') == 1
            data = data.replace(b'"330R"', b'"68R"').replace(
                b"330R in parallel with Pico 201R maintains shunt current.",
                b"68R for J. Pico has a parallel 201R feed.",
            )
        if f.suffix == ".kicad_sch":
            for old, new in [
                ("16 HP main module + optional 4 HP X", "16 HP main module + optional 12 HP J"),
                (
                    "J5 to J104 links X controls. J6 to J201 connects the 4 HP X.",
                    "J5 to J104 links controls. J6 to J201 connects J or X.",
                ),
                (
                    "One 14-way JST SH cable from J6 to X J201.",
                    "One 14-way JST SH cable from J6 to J201 on J or X.",
                ),
                ("X   /   Rear cable", "J or X   /   Rear cable"),
                ("     X CV", "     J or X CV"),
                ("First 2k21 on X,", "First 2k21 on J or X,"),
                ("when X is absent", "without an accessory"),
                (
                    "The 3.0 V shunt is used only by the Pico ADC and up to sixteen pots.",
                    "The 3.0 V shunt feeds the ADC, controls and J6 reference.",
                ),
                (
                    "REF3 now drives up to sixteen B100k pots and Pico ADC_VREF.",
                    "REF3 feeds 12 pots, Pico and J or X. R1 is 68R here.",
                ),
            ]:
                data = data.replace(old.encode(), new.encode())
        (host / f.name).write_bytes(data)
rows = list(csv.reader((S / "BOM.csv").open()))
with open("host-68R/Core-BOM.csv", "w") as stream:
    w = csv.writer(stream)
    w.writerow(rows[0])
    for row in rows[1:]:
        if row[0] != "Core":
            continue
        if row[1] == "R1":
            assert row[3] == "330R"
            row[3] = "68R"
            row[6] = "1% 0603 for J, replaces 330R"
        w.writerow(row)
Path("Harness.csv").write_text((S / "Harness.csv").read_text().replace("Core,X,", "Core,J,"))
