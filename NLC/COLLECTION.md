# MODUL.ARCORE / ten NLC modules

Scope recorded on 2026-12-21: make our own KiCad electronics and panels for **Hypster, Triple Sloth, Bongo Fury, Let's Splosh, Choral Generator, Razors, Valmorification, Beat Freqs, Bindubba and Divide & Conquer**, preserving each module's original HP width. The collection occupies **110 HP**.

## Shared design direction

- 3U Eurorack, nominal panel height 128.5 mm. Preserve the 12 / 8 / 8 / 12 / 18 / 4 / 4 / 8 / 28 / 8 HP widths listed below; compare exact outlines and rail mounting centres with the saved NLC templates before releasing each design.
- MODUL.ARCORE branding from [Blanks de dingue](../blanks/README.md): opaque black mask, exposed ENIG gold accents, white DIN lettering and signal-inspired geometric artwork.
- Continue the Bongo Fury A0 panel material choice: 1.6 mm FR-4. Keep functional labels and control groupings legible when patched.
- Preserve the original circuit functions, controls, inputs, outputs and normalled connections. Record electrical changes explicitly in each module's notes.
- Use separate native KiCad electronics and panel projects, with a shared coordinate definition per module. Choose one PCB or a board stack after reviewing each circuit's density and mechanical clearances.
- Reuse verified control footprints where the selected parts match. Keep each module's specified pot values, switches and LED types; do not standardize these electrically just for appearance.
- Attribute the source circuits: Andrew Fitch / Nonlinearcircuits, and Ian Fritz for Hypster. Source documents retain their original authorship.

Preserving HP width defines the rack envelope. Compatibility with an original NLC circuit board also requires matching every hole and component height; that compatibility has not been established. Bongo Fury A0 already uses its own paired PCB/panel layout.

## Module scope and official references

| Project | Width | NLC source | Local build guide | Local panel template | State |
|---|---:|---|---|---|---|
| Hypster | 12 HP | [Ian Fritz Hypster](https://www.nonlinearcircuits.com/modules/p/ian-fritz-hypster) | [Build/BOM](modules/hypster/reference/build-and-bom.pdf) | [Template](modules/hypster/reference/panel-template.pdf) | A0 engineering prototype |
| Triple Sloth | 8 HP | [Triple Sloth](https://www.nonlinearcircuits.com/modules/p/triple-sloth) | [Build/BOM including version 22](modules/triple-sloth/reference/build-and-bom.pdf) | [Template](modules/triple-sloth/reference/panel-template.pdf) | A0 engineering prototype |
| Bongo Fury | 8 HP | [Bongo Fury](https://www.nonlinearcircuits.com/modules/p/bongo-fury) | [Build/BOM](modules/bongo-fury/reference/bongo-fury-build-and-bom.pdf) | [Template](modules/bongo-fury/reference/panel-template.pdf) | [A0 engineering prototype](modules/bongo-fury/README.md) |
| Let's Splosh | 12 HP | [Let's Splosh](https://www.nonlinearcircuits.com/modules/p/lets-splosh) | [Build/BOM](modules/lets-splosh/reference/build-and-bom.pdf) | [Template](modules/lets-splosh/reference/panel-template.pdf) | A0 engineering prototype |
| Choral Generator | 18 HP | [Choral Generator](https://www.nonlinearcircuits.com/modules/p/choralgen) | [Build/BOM](modules/choral-generator/reference/build-and-bom.pdf) | [Template](modules/choral-generator/reference/panel-template.pdf) | A0 engineering prototype |
| Razors | 4 HP | [Razors](https://www.nonlinearcircuits.com/modules/p/razors) | [Build/BOM](modules/razors/reference/build-and-bom.pdf) | [Template](modules/razors/reference/panel-template.pdf) | A0 engineering prototype |
| Valmorification | 4 HP | [Valmorification](https://www.nonlinearcircuits.com/modules/p/valmorification) | [Build/BOM](modules/valmorification/reference/build-and-bom.pdf) | [Template](modules/valmorification/reference/panel-template.pdf) | A0 engineering prototype |
| Beat Freqs | 8 HP | [NLC](https://www.nonlinearcircuits.com/modules/p/beatfreqs) | [Build/BOM](modules/beat-freqs/reference/build-and-bom.pdf) | [Template](modules/beat-freqs/reference/panel-template.pdf) | A0 engineering prototype |
| Bindubba | 28 HP | [NLC](https://www.nonlinearcircuits.com/modules/p/bindubba) | [Build/BOM](modules/bindubba/reference/build-and-bom.pdf) | [Template](modules/bindubba/reference/panel-template.pdf) | A0 engineering prototype |
| Divide & Conquer | 8 HP | [NLC](https://www.nonlinearcircuits.com/modules/p/divide-and-conquer) | [Build/BOM](modules/divide-and-conquer/reference/build-and-bom.pdf) | [Template](modules/divide-and-conquer/reference/panel-template.pdf) | A0 engineering prototype |

The saved PDFs are unmodified references. [reference-index.json](reference-index.json) records the source and resolved URLs, retrieval date, page counts, sizes and SHA-256 file hashes. [collection.json](collection.json) records widths and current project state separately from those source files.

### Hypster

Use the NLC Eurorack implementation of Ian Fritz's circuit. The [author's paper and schematic](modules/hypster/reference/ian-fritz-hypster-paper.pdf) are also saved because the NLC page links them separately. Reconcile this schematic with the NLC BOM and control arrangement before capture. The NLC build guide lists seven B100k pots, two on-on switches, eleven jacks and four bipolar LEDs.

### Triple Sloth

Use the current **8 HP** module with Torpor, Apathy and Inertia. The current guide includes a version 22 single-PCB BOM as well as older revisions; keep those revisions distinct when transcribing the circuit. Preserve the two different pot values (10k and 100k), thirteen jacks and three bipolar LEDs. Carry forward the guide's revised 220k Inertia resistor and verify the difference-rectifier output polarity. High-value resistors and the long Inertia timescale need attention during layout and bench validation.

### Bongo Fury

The existing **8 HP A0** design is the first collection member. Its four-sheet schematic, routed main PCB, panel, BOM, fit sheet, fabrication exports and browser preview are in [bongo-fury/](modules/bongo-fury/README.md). Its saved ERC/DRC reports pass; physical assembly and audio are still untested. Its schematic is retained; the [layout correction](LAYOUT-REVISION.md) improves local bypassing, and its panel includes the NLC front credit.

### Let's Splosh

Preserve all four inputs and sixteen outputs within **12 HP**. Transcribe the eight differential rectifiers and the positive/negative output mapping explicitly; the original food names identify input combinations. The guide specifies twenty jacks and sixteen 3 mm LEDs. Their placement and the output labels will drive the panel layout.

### Choral Generator

Preserve all three BBD channels within **18 HP**, including the individual inputs/outputs, normalled parallel operation and combined output. The current BOM specifies three V3207/MN3207 devices. Keep access to the three trimmers per channel and follow the guide's DC trim, gain and balance adjustment procedure during prototype bring-up. BBD clock routing, power distribution and clock leakage need dedicated layout review.

### Razors

Two Razor channels in **4 HP**, with four pots and six jacks. Preserve OUT 1-to-IN 2 and CV 1-to-CV 2 normal connections. Four 5.1 V Zeners and four 1N4148W diodes have distinct functions. The new one-PCB layout adds local 100n bypassing and uses an unshrouded 2x5 power header.

### Valmorification

Slope/envelope/function generator in **4 HP**, with four pots, six jacks and a 3 mm LED. GATE normals to the cycle feedback; rise/fall CV jacks switch the corresponding pots to external attenuation. R1/R2 normal-bias resistors are 100k, following the source PCB/BOM where the older schematic says 10k. See the [circuit review](modules/valmorification/circuit-review.md).

Both 4 HP designs use Alpha A-4729 pots with 6 mm T18 spline shafts and 10 mm maximum knob diameter. All ten panels now include a visible NLC front credit beside the MODUL.ARCORE footer; the back also credits the source circuit. The earlier seven modules retain their delivered layout revisions.

### Rhythm additions

**Beat Freqs (8 HP)** uses the October 2022 BEAT FREQS circuit, two clock inputs and sixteen decoded outputs. **Bindubba (28 HP)** retains the 4×4 CV/gate matrix, X/Y clock/jump/direction and two vactrol slew channels. **Divide & Conquer (8 HP)** includes all fourteen binary and fractional/odd outputs, with the three odd inputs normalled to the main input. All use their own matched panel and single electronics PCB. See [RHYTHM-ADDITIONS.md](RHYTHM-ADDITIONS.md) and each circuit review for package choices, source discrepancies and validation limits.

## Implementation sequence

All ten A0 drafts are implemented. The following process applies to additions and revisions:

For each module:

1. Reconcile the schematic, BOM, revision notes and panel template; capture the schematic in KiCad.
2. Resolve control spacing and panel/PCB geometry at the original HP width; review a standalone browser preview and a 1:1 fit sheet.
3. Place and route the electronics with the chosen physical parts, then check ERC, DRC, schematic parity, panel alignment and fabrication exports.
4. Build and measure a prototype before marking physical fit or circuit behaviour verified.

All ten now have native KiCad electronics and panel projects, routed boards, prototype fabrication exports, BOMs and printable fit sheets. Saved ERC/DRC/parity reports pass. The [collection preview](preview/index.html) shows all ten together; [BUILD.md](BUILD.md) describes the shared generators. Physical builds and bench verification are pending. No boards have been ordered.
