# VALMORIFICATION / MODUL.ARCORE

**A0 engineering prototype, 4 HP.** Native KiCad electronics and a matched black/gold/white panel with a visible NLC front credit. Physical assembly, power-up and audio are not yet tested.

[Collection preview](../../preview/index.html) · [KiCad project](electronics/valmorification.kicad_pro) · [Panel](panel/valmorification-panel.kicad_pcb) · [Schematic PDF](output/pdf/valmorification-schematic.pdf) · [BOM](bom.csv) · [1:1 fit sheet](output/pdf/panel-fit-check.pdf)

## Design

- Panel: **19.90 × 128.50 mm**, 1.6 mm FR-4, opaque black solder mask, white DIN lettering and exposed ENIG accents. One rail slot at each end, centred 7.50 mm from the left edge when viewed from the front.
- Electronics: **18.50 × 108.50 mm**, two copper layers, 1.6 mm FR-4. Offset from panel top-left: (0.70, 10.00) mm (10.0 mm top and bottom rail clearance). Front controls; rear SMD components and power connector.
- 49 fitted components across five native schematic sheets. The slope core has visible connected wiring; identical named nets connect the other blocks and sheets. The overview links each group. [Control positions](control-map.csv) and [component positions](output/component-positions.csv) are included.
- Four B100k pots and six switched mono jacks. Jacks use two columns at 9.9 mm pitch; pots use 14.1 mm vertical pitch.
- Circuit: Andrew Fitch / Nonlinearcircuits. Unmodified [build/BOM](reference/build-and-bom.pdf) and [panel template](reference/panel-template.pdf) are saved. This is a new PCB/panel pair; compatibility with original NLC boards is not claimed.

## Circuit decisions

- Unpatched GATE cycles; external gate or slew signal breaks normal.
- Rise/fall jacks switch respective pots to CV attenuation.
- R1/R2 = 100k per source PCB/BOM (old schematic: 10k).
- 22n integrator / 22p compensation / 3k3 LED resistor.
- Corrected current-steering pair assignments: Q1/Q3 **BC857**, Q2/Q4 **BC847**. The first A0 capture had all four reversed; use the current BOM and assembly drawings.
- Two 100n bypass capacitors added; unshrouded power header.

The [circuit review](circuit-review.md) records the source reconciliation, electrical changes and module-specific bench checks. The circuit uses one electronics PCB, so the original inter-board headers are omitted. A targeted DC SPICE regression checks the corrected control-current directions; no full oscillator simulation or bench measurements are claimed.

## Parts and assembly

Use **Alpha RD901F-40-15K-B100K / Tayda A-4729** pots, with 6 mm T18 spline shafts. The footprint follows the RD901F-40-00D drawing on page 5 of the [Alpha series datasheet](../../hardware/reference/alpha-rd901f-series.pdf). Use **10 mm maximum knob diameter**; larger knobs cover the labels. Examples within this envelope are [Thonk 9.85 mm Stubby T18](https://www.thonk.co.uk/shop/stubby-knobs-t18/) and [10 mm BASTL-style T18 knobs](https://www.thonk.co.uk/shop/bastl-knobs/). Confirm insertion depth and pointer angle with the purchased parts. The preview illustrates a 10 mm knob envelope.

Jacks use the exact [Thonk PJ301M-12 geometry](../bongo-fury/reference/thonkiconn-jack.pdf). Their nominal seat height is 9 mm versus 10 mm for the pots: start with **1 mm jack spacers**, then verify seating and pin protrusion. Jack bodies stay within the panel width but slightly overhang the narrower circuit-board edges. Print the fit sheet at 100%, measure its 100 mm scale, and dry-fit controls, nuts, knobs, cables and rail screws. Remove a pot locator lug if present. Fit panel nuts before soldering control pins; do not bend the board to force alignment.

The rear power connector is **unshrouded 2x5, 2.54 mm pitch**. A boxed IDC header is too wide and has a different footprint. Cable red stripe goes to **pins 1/2 = -12V**; pins 3-8 are ground and pins 9/10 are +12V. Match the PCB's -12 mark and verify both ribbon ends before powering. Fit MBR0540 SOD-123 protection diodes with their bands matching the assembly drawing. Additional hardware: four knobs, six nominal 1 mm jack spacers, control nuts/washers, two appropriate rack screws and a 10-pin Eurorack power ribbon; these mechanical items are not counted in the electronic BOM.

Fit SMD parts first. Use the [front](output/pdf/assembly-F.pdf) and [rear](output/pdf/assembly-B.pdf) assembly drawings for references and polarity; the rear drawing is mirrored to show the soldering side. Start with current-limited ±12V supplies. Measure rails, current draw and DC outputs before connecting other modules. Follow the circuit review's functional checks. Physical fit, cable clearance and analogue behaviour remain unverified.

## Validation and exports

Saved KiCad reports show **zero ERC, PCB DRC, panel DRC, unrouted and schematic-parity issues**. No violation exclusions are used. [Board checks](validation/board-checks.json) compare pad nets and panel alignment. [Panel plot checks](validation/plotted-panel.json) independently read the Gerber artwork, outline and Excellon holes. These establish CAD consistency, not physical or audio performance.

[Electronics and PCBA](../../production/boards/valmorification) · [Faceplate](../../production/faceplates/valmorification)

The archive holds the electronics and panel Gerber ZIPs, plus the BOM and CPL. Each Gerber ZIP is a separate **prototype** fabrication: two layers, 1 oz copper, 1.6 mm FR-4. Electronics use 0.25 mm main signal tracks, 0.50 mm supply routing with documented clearance necks, 0.30 mm local bypass tracks, at least 0.20 mm pin escapes and clearance, 0.30 mm drill vias and at least 0.30 mm copper-to-edge clearance. Preserve plated control slots and NPTH barrel holes. Panel finish: opaque black mask, white legend, ENIG; retain decorative copper islands and request no added front order markings. Excellon slots use G85; drill-map PDFs are outside the ZIP. No boards have been ordered.

[Generator instructions](../../BUILD.md). Native projects are editable directly; regeneration overwrites manual edits and changed placement invalidates old routing.

The [review follow-up](../../REVIEW-FOLLOWUP.md) records the remaining narrow supply sections and trace-resistance estimates. The rear **1/2:-12V** marking identifies the negative supply pin pair outside the header body; check the real plug before power-up. Dense component references still rely on the current front/rear assembly PDFs.

## Bottom-side prototype PCBA

The [JLCPCB BOM/CPL and manual-assembly instructions](output/pcba/README.md) cover bottom-side SMT on this two-layer board. Controls and other listed through-hole parts are installed by hand after reflow. See [collection manufacturing readiness](../../MANUFACTURING-READINESS-2026-12-22.md) for sourcing holds, fixed review findings and outstanding fit/bench qualification.
