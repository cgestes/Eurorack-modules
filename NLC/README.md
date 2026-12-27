# MODUL.ARCORE / NLC modules

**2026-12-23 output-resistor revision:** all 77 applicable 1k output resistors now use Basic C4410, 1206, 0.25 W. The native footprints/routing and order files are revised; earlier 0.5 W specifications are superseded. See [the decision, checks and current order files](OUTPUT-RESISTORS-1206.md).

**2026-12-22 correction:** all 50 Alpha bracket pairs now have 9.60 mm centres. Native CAD, drill/paste exports and bottom-side JLC assembly files pass the documented checks. These remain unbuilt A0 prototypes. See [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md).

[NLC PCB design notes](PCB-DESIGN.md) record this collection's dimensions and checks. The [shared PCB design guidelines](../PCB-DESIGN.md) apply to all our designs.

**Rhythm layout revision:** Beat Freqs, Bindubba and Divide & Conquer now have **110 mm electronics boards**. Bindubba uses NLC's 22 mm control grid and 12 mm gate pitch at 28 HP, with rerouted copper. All ten panels have individual [illustrations derived from our Blanks de dingue visual language](PANEL-ARTWORK.md). The [review](RHYTHM-DESIGN-REVIEW.md) records the original defects and their disposition. These remain untested A0 prototypes.

Ten NLC-based **A0 engineering prototypes**, with our own native KiCad electronics and matched panels. The family follows [Blanks de dingue](../blanks/README.md): opaque black mask, exposed ENIG gold and white DIN lettering. Each module keeps its original HP width. All ten panels carry a visible **NLC** front credit alongside MODUL.ARCORE.

**[Open the collection preview](preview/index.html)** · [Panel PNG](preview/collection-panels.png) · [Combined BOM](collection-bom.csv) · [Hardware list](collection-hardware.csv) · [Factory jobs](production/README.md)

| Module | Width | Circuit | Native project | Parts |
|---|---:|---|---|---:|
| [Hypster](modules/hypster/README.md) | 12 HP | Ian Fritz voltage-controlled hyperchaos | [KiCad](modules/hypster/electronics/hypster.kicad_pro) | 171 |
| [Triple Sloth](modules/triple-sloth/README.md) | 8 HP | Three rates of slow chaotic modulation | [KiCad](modules/triple-sloth/electronics/triple-sloth.kicad_pro) | 111 |
| [Bongo Fury](modules/bongo-fury/README.md) | 8 HP | Three percussion voices | [KiCad](modules/bongo-fury/electronics/bongo-fury.kicad_pro) | 95, 93 fitted |
| [Let's Splosh](modules/lets-splosh/README.md) | 12 HP | Four inputs, sixteen rectified combinations | [KiCad](modules/lets-splosh/electronics/lets-splosh.kicad_pro) | 161 |
| [Choral Generator](modules/choral-generator/README.md) | 18 HP | Three BBD chorus channels | [KiCad](modules/choral-generator/electronics/choral-generator.kicad_pro) | 252 |
| [Razors](modules/razors/README.md) | 4 HP | Two voltage-controlled harmonic generators | [KiCad](modules/razors/electronics/razors.kicad_pro) | 57 |
| [Valmorification](modules/valmorification/README.md) | 4 HP | Slope, envelope, slew and cycling function generator | [KiCad](modules/valmorification/electronics/valmorification.kicad_pro) | 50 |
| [Beat Freqs](modules/beat-freqs/README.md) | 8 HP | Two-clock counter with sixteen decoded gates | [KiCad](modules/beat-freqs/electronics/beat-freqs.kicad_pro) | 130 |
| [Bindubba](modules/bindubba/README.md) | 28 HP | 4×4 sequencer with two vactrol slew channels | [KiCad](modules/bindubba/electronics/bindubba.kicad_pro) | 244 |
| [Divide & Conquer](modules/divide-and-conquer/README.md) | 8 HP | Binary and odd/fractional clock dividers | [KiCad](modules/divide-and-conquer/electronics/divide-and-conquer.kicad_pro) | 121 |

**110 HP total, 3U, 128.5 mm panel height.** Triple Sloth is the current 8 HP version. These are new PCB/panel pairs; compatibility with original NLC boards is not claimed. The two 4 HP designs use 10 mm maximum knobs on 6 mm T18 spline pots and unshrouded power headers.

Each project includes its saved source build/BOM PDFs, captured schematic, routed two-layer PCB, panel PCB, BOM, control map, schematic PDF, 1:1 fit sheet and Gerbers. Run `python3 tools/gerbers.py NLC` from the repository root. Each module has separate [electronics and faceplate jobs](production/README.md), with the BOM and CPL beside the electronics layers. All ten include front/rear assembly PDFs. The browser preview is self-contained and works offline; links to CAD/PDF files use the repository's relative paths.

All ten saved KiCad reports pass **ERC, PCB DRC, panel DRC and schematic parity**, with **zero unrouted items**. Independent checks cover pad nets, panel alignment and Gerber/Excellon panel exports. Source corrections and deliberate changes are recorded in each module's circuit review, including Valmorification's 100k rise/fall normal-bias resistors per the source PCB/BOM.

**[Rhythm additions](RHYTHM-ADDITIONS.md):** Beat Freqs, Bindubba and Divide & Conquer retain their source widths and NLC front credit. Native-netlist logic checks cover decoder/gate mapping, jack normals and odd-divider ratios. Exact IC packages and source BOM discrepancies are recorded per module. Bindubba's fit sheet uses **A3**, and its NSL-32 lead forming and slew range need prototype verification.

**[Review follow-up — 2026-12-21](REVIEW-FOLLOWUP.md):** the initial review missed four reversed transistor types in Valmorification. Q1/Q3 are now BC857, Q2/Q4 BC847; a targeted DC simulation checks control direction. Supply routing and rear polarity markings are revised, and Hypster/Choral switch legends indicate lever direction. The [earlier layout correction](LAYOUT-REVISION.md) places bypasses at their supply pins, shortens Choral's timing/clock routes and removes vias from Sloth's nine summing nodes. Both 4 HP mounting slots are corrected. CAD checks and the limited simulation do not qualify analogue behaviour.

**Physical fit, current consumption, power-up and audio remain untested.** The ZIPs are prototype exports, not a released production design. No boards have been ordered. Print the fit sheets and dry-fit the exact controls and spacers before ordering or soldering a batch.

Circuit credits: Andrew Fitch / Nonlinearcircuits; Hypster by Ian Fritz. Independent MODUL.ARCORE layouts and artwork, based on the user's Blanks de dingue branding. Every panel retains the NLC front credit and its original HP width.

[Collection scope and sources](COLLECTION.md) · [Reference download records](reference-index.json) · [Machine-readable collection](collection.json) · [Generator instructions](BUILD.md)
