# Bongo Fury / MODUL.ARCORE

**A0 engineering prototype.** A new 8 HP PCB and panel for the three-voice Nonlinearcircuits Bongo Fury circuit. The panel follows the DIN lettering, black mask, ENIG gold and white signal patterns of [Blanks de dingue](../../../blanks/README.md). These two boards form a new mechanical pair; this panel is not dimensioned as a replacement for the original NLC PCB.

[Browser preview](preview/index.html) · [KiCad project](electronics/bongo-fury.kicad_pro) · [Panel board](panel/bongo-fury-panel.kicad_pcb) · [Schematics](output/pdf/schematic.pdf) · [1:1 fit check](output/pdf/panel-fit-check.pdf) · [BOM](bom.csv)

## Design

- 40.30 × 128.50 mm panel, four 5.00 × 3.25 mm NPTH mounting slots on the same rail grid as the blanks.
- 38.90 × 108.50 mm main PCB, offset 0.70 mm right and 10.00 mm down from the panel's upper-left corner, viewed from the front (10.0 mm top and bottom rail clearance).
- Three independent twin-T voices. Each has ENV and FREQ controls, TRIG and CV inputs, an output, and a 5 mm LED that participates in the oscillator.
- Two-layer, 1.6 mm PCB; through-hole controls on the front and 0805, SOD-123 and SOIC components on the rear. 95 component positions, 93 fitted in the default build.
- Alpha RD901F-40-15R1-B100K-00D pots and PJ301M-12 Thonkiconn jacks. Their custom footprints use the linked manufacturer drawings; the pot bracket-slot centres are 9.6 mm apart (11.4 mm is the outside span). A 3 mm NPTH barrel-clearance hole sits below each jack.
- Keyed 10-pin ±12 V Eurorack power. SS14 series reverse-polarity diodes on both rails, two 10 µF bulk capacitors, and a 100 nF bypass for each supply pin of each TL072. Both copper layers have ground fills.

The original resonator values are retained: each voice has three 100 nF timing capacitors, the 75 kΩ feedback resistor and two B100k pots. The output stage retains the 470 kΩ / 100 kΩ gain network and both 1 kΩ output resistors. Two anti-series BZT52B5V1 diodes are fitted on voices 1 and 2. D304 and D305 are **both DNP** on voice 3. The limited output is approximately ±5.8 V, depending on current and diode characteristics; the unclipped voice can approach the op-amp rails. No 1 V/octave tracking is implied.

Relative to the supplied drawing, changes are limited to the mechanical layout, explicit protected power distribution, six local bypass capacitors instead of two shared bypasses, grounded TRIG normal contacts (CV normals are left floating as in NLC so unpatched FREQ retains its full sweep without a 2:1 divider dead zone), and ENV wiper strapped to terminal 3 (`OSC`) so turning ENV clockwise lengthens decay into self-oscillation (reversing NLC V2's backwards pot sense). There is no digital control, mixed output, additional VCA or buffered LED driver.

## What is verified

KiCad 10.0.5 reports **zero ERC violations, zero PCB DRC violations, zero panel DRC violations, zero unrouted items and zero PCB/schematic parity issues**. No exclusions were added to suppress these checks. Existing KiCad default ignored ERC categories are recorded in its report.

The checks additionally compare the 18 control centres to the panel, confirm nine jack barrel holes and 82 through-hole mask openings, inspect the power pinout, LED/diode polarities, strapped ENV wipers and DNP population. The plotted panel Gerbers and drill file are re-read to check all 22 apertures, the perimeter and agreement with the artwork. Decorative copper, mask and white ink pass 0.153 / 0.150 / 0.150 mm feature checks, with at least 0.150 mm between mask artwork and white ink. See [validation](validation).

**Not yet verified:** a physical assembly, rail clearance in your case, part tolerances, panel/PCB spacing, cable clearance, finish appearance, current consumption, power-up behaviour or audio. ERC and DRC do not establish that the module sounds or fits correctly. No SPICE or bench results are claimed.

## Assembly and fit

1. Print the [fit sheet](output/pdf/panel-fit-check.pdf) at 100% and measure its 100 mm scale. Check the actual pots, jacks, nuts, knobs and rack rails. The preview uses 12.5 mm knobs with 20 mm horizontal pot spacing.
2. The Alpha drawing gives a nominal 10 mm PCB-to-body-front height; the Thonk jack body is nominally 9 mm. Start with **1 mm insulating spacers under the jacks**, then check the actual height and remaining solder-pin protrusion. Do not bend the board to force the controls into a common plane. Remove any pot locating lug that would interfere; no anti-rotation hole is provided.
3. Fit the SMD components first. Diode **pad 1 is the cathode**, including the BZT52B5V1 pairs. Align the SOIC pin-1 mark. C1/C2 are nonpolar MLCCs, not electrolytics.
4. Fit the controls loosely through the panel, including the LEDs. Tighten the nuts gently, confirm alignment and clearance, then solder the pins. Route the LED leads with their cathode on the square pad. Verify each LED's own pin polarity before assembly.
5. Pin 1/2 of J1 is −12 V / red stripe; pins 3–8 are ground; pins 9/10 are +12 V. Pin 1 is at panel coordinates (25.23, 16.87) mm in the front projection. Check the cable and keyed header together.
6. With power disconnected, inspect joints and check for rail-to-ground shorts. First power-up should use a current-limited ±12 V supply. Confirm the protected rails at TL072 pins 8 and 4 before connecting other modules. Trigger each voice, sweep ENV/FREQ/CV and compare the limited and unclipped outputs on an oscilloscope.

A hardware shopping list beyond the electronic BOM: six 6.35 mm shaft knobs (12.5 mm maximum as drawn), nine suitable 1 mm jack spacers, the pots' and jacks' nuts/washers, an appropriate 10-to-16-pin Eurorack power ribbon and four rack screws matching your rails. Those items have not been purchased or fit-tested.

## Prototype fabrication exports

[Electronics and PCBA](../../production/boards/bongo-fury) · [Faceplate](../../production/faceplates/bongo-fury)

The archive holds the electronics and panel Gerber ZIPs, plus the BOM and CPL. Each Gerber ZIP is a **separate PCB order**, with front/back copper, masks, white legends, outline and separate plated/non-plated drill files. The panel's PTH file is empty by design. Excellon slots use G85. Drill-map PDFs are outside the ZIPs. These are reviewable prototype exports, not a released production design; no order has been placed.

- **Panel:** two-layer FR-4, 1.6 mm, 1 oz, **opaque black solder mask, white legend, ENIG**. Preserve all isolated decorative copper and mask openings. No copper-coloured ink or transparent mask is required. Request no added order markings on the front. Back artwork contains design attribution.
- **Electronics:** two-layer FR-4, 1.6 mm, 1 oz; 0.25 mm general routing, 0.50 mm supply routing with documented clearance necks, 0.30 mm local bypass connections, 0.20 mm minimum track/clearance and 0.60 / 0.30 mm vias. The 3D image uses KiCad's default green mask; mask colour is an ordering choice. NPTH barrel holes and plated control slots must be retained. Use the BOM and a PCB fabrication-layer view for assembly; dense component references are on fabrication layers rather than all printed on the board.

## Editing and rebuilding

Open the two KiCad projects normally. All library symbols are embedded in the four schematic sheets, and the two custom control footprints are included in `electronics/Bongo.pretty`. Standard footprints use the KiCad 10 libraries. [design.py](scripts/design.py) is the common source for mechanical coordinates.

**The generators overwrite their outputs, including manual KiCad edits. Preserve edits before rebuilding.** Rebuilding the PCB also resets routing; re-import the matching SES only when placement and connectivity have not changed. Otherwise reroute and run all checks.

The checked routing used [Freerouting 2.6.0](https://github.com/freerouting/freerouting/releases/tag/v2.6.0), locally, with 20 maximum passes and two optimizer threads. The source DSN and resulting SES are saved. The jar is not vendored.

On this Mac, KiCad CLI is `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` and its Python is `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`. The panel/preview scripts use a separate Python 3.12 environment with [requirements.txt](requirements.txt). They need the Cairo shared library and the DIN Condensed Bold / DIN Alternate Bold fonts. Set `DIN_DIR` for fonts elsewhere; `KICAD_SHARE` and `KICAD_CLI` can select other installations.

The ordered build steps are documented in [BUILD.md](BUILD.md). Existing native KiCad files can be edited without running the generators.

## Attribution and references

- Circuit: **Andrew Fitch / Nonlinearcircuits**, [Bongo Fury module](https://www.nonlinearcircuits.com/modules/p/bongo-fury), [build guide/BOM](https://static1.squarespace.com/static/5e6e99e8bd2f8a6de8454feb/t/6061dec0741cbf1c805956d3/1617026756309/Bongo+Fury+Build+and+BOM.pdf), page 3. Original files are retained in `reference/`; their authorship is unchanged.
- Control dimensions: [Alpha A-1848 drawing](https://www.taydaelectronics.com/datasheets/files/A-1848alpha.pdf) and [Thonkiconn PJ301M-12 drawing](https://www.thonk.co.uk/wp-content/uploads/2014/02/Thonkiconn_Jack_Datasheet.pdf).
- Panel envelope: [Doepfer A-100 construction dimensions](https://doepfer.de/a100_man/a100m_e.htm).
- Visual direction and vendored geometry/type helpers: [Blanks de dingue](../../../blanks/README.md). Those files were only read. [Vendor notes](scripts/vendor/README.md).

The electronics are a new layout of the credited NLC circuit, not a new claim of circuit authorship. Upstream artwork, documentation and library rights are not relicensed here.

The [layout correction](../../LAYOUT-REVISION.md) moves all six 100n bypasses beside their TL072 supply pads, with direct copper and nearby ground vias. Updated native checks and fabrication exports cover this revision.

The [review follow-up](../../REVIEW-FOLLOWUP.md) records the remaining narrow supply sections and trace-resistance estimates. A rear **1/2:-12V** marking now identifies the negative supply pin pair.

## Bottom-side prototype PCBA

The [JLCPCB BOM/CPL and manual-assembly instructions](output/pcba/README.md) cover bottom-side SMT on this two-layer board. Controls and other listed through-hole parts are installed by hand after reflow. See [collection manufacturing readiness](../../MANUFACTURING-READINESS-2026-12-22.md) for sourcing holds, fixed review findings and outstanding fit/bench qualification.
