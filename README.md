# MODUL.ARCORE / Eurorack modules

[PCB design guidelines](PCB-DESIGN.md) define the requirements for all our designs.

Seven NLC-based **A0 engineering prototypes**, with our own native KiCad electronics and matched panels. The family follows `bambam.eng.branding/blanks-de-dingue`: opaque black mask, exposed ENIG gold and white DIN lettering. Each module keeps its original HP width. All seven panels carry a visible **NLC** front credit alongside MODUL.ARCORE.

**[Open the collection preview](preview/index.html)** · [Panel PNG](preview/collection-panels.png) · [Combined BOM](collection-bom.csv)

| Module | Width | Circuit | Native project | Parts |
|---|---:|---|---|---:|
| [Hypster](hypster/README.md) | 12 HP | Ian Fritz voltage-controlled hyperchaos | [KiCad](hypster/electronics/hypster.kicad_pro) | 171 |
| [Triple Sloth](triple-sloth/README.md) | 8 HP | Three rates of slow chaotic modulation | [KiCad](triple-sloth/electronics/triple-sloth.kicad_pro) | 111 |
| [Bongo Fury](bongo-fury/README.md) | 8 HP | Three percussion voices | [KiCad](bongo-fury/electronics/bongo-fury.kicad_pro) | 95, 93 fitted |
| [Let's Splosh](lets-splosh/README.md) | 12 HP | Four inputs, sixteen rectified combinations | [KiCad](lets-splosh/electronics/lets-splosh.kicad_pro) | 161 |
| [Choral Generator](choral-generator/README.md) | 18 HP | Three BBD chorus channels | [KiCad](choral-generator/electronics/choral-generator.kicad_pro) | 252 |
| [Razors](razors/README.md) | 4 HP | Two voltage-controlled harmonic generators | [KiCad](razors/electronics/razors.kicad_pro) | 57 |
| [Valmorification](valmorification/README.md) | 4 HP | Slope, envelope, slew and cycling function generator | [KiCad](valmorification/electronics/valmorification.kicad_pro) | 49 |

**66 HP total, 3U, 128.5 mm panel height.** Triple Sloth is the current 8 HP version. These are new PCB/panel pairs; compatibility with original NLC boards is not claimed. The two 4 HP designs use 10 mm maximum knobs on 6 mm T18 spline pots and unshrouded power headers.

Each project includes its saved source build/BOM PDFs, captured schematic, routed two-layer PCB, panel PCB, BOM, control map, schematic PDF, 1:1 fit sheet and separate electronics/panel fabrication ZIPs. The six additions also include front/rear assembly PDFs. The browser preview is self-contained and works offline; links to CAD/PDF files use the repository's relative paths.

All seven saved KiCad reports pass **ERC, PCB DRC, panel DRC and schematic parity**, with **zero unrouted items**. Independent checks cover pad nets, panel alignment and Gerber/Excellon panel exports. Source corrections and deliberate changes are recorded in each module's circuit review, including Valmorification's 100k rise/fall normal-bias resistors per the source PCB/BOM.

**[Design review — 2026-12-21](DESIGN-REVIEW.md):** no definite core-circuit transcription error found; the two 4 HP mounting-slot errors are fixed. Electronics placement still needs revision, especially Choral Generator's clocks/bypassing and Triple Sloth's high-impedance nodes. Bypass capacitors need a pin-specific placement pass across the collection. CAD checks do not qualify analogue behaviour.

**Physical fit, current consumption, power-up and audio remain untested.** The ZIPs are prototype exports, not a released production design. No boards have been ordered. Print the fit sheets and dry-fit the exact controls and spacers before ordering or soldering a batch.

Circuit credits: Andrew Fitch / Nonlinearcircuits; Hypster by Ian Fritz. Independent MODUL.ARCORE layouts and artwork, based on the user's Blanks de dingue branding. The original five electronics layouts are retained; their panels and fabrication exports now include the NLC front credit.

[Collection scope and sources](COLLECTION.md) · [Reference download records](reference-index.json) · [Machine-readable collection](collection.json) · [Generator instructions](BUILD.md)
