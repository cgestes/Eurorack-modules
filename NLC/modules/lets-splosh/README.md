# LET'S SPLOSH / MODUL.ARCORE

**A0 engineering prototype, 12 HP.** Own KiCad electronics and a matched black/gold/white panel based on the saved NLC circuit. Physical assembly, power-up and audio are not yet tested. This is not a replacement panel for the original NLC PCB.

[Collection preview](../../preview/index.html) · [KiCad project](electronics/lets-splosh.kicad_pro) · [Panel](panel/lets-splosh-panel.kicad_pcb) · [Schematic PDF](output/pdf/lets-splosh-schematic.pdf) · [BOM](bom.csv) · [1:1 fit sheet](output/pdf/panel-fit-check.pdf)

## Design

- Panel: **60.60 × 128.50 mm**, 1.6 mm FR-4, black opaque solder mask, white lettering and exposed ENIG accents.
- Electronics: 59.20 × 108.50 mm, two layers, 1.6 mm FR-4. Front-view offset from panel top-left: (0.70, 10.00) mm (10.0 mm top and bottom rail clearance). Front controls; rear SMD components and power connector.
- 161 component positions across 11 schematic sheets. Identical named nets connect across sheets; the overview links each circuit group. [Control positions](control-map.csv) and [placed component positions](output/component-positions.csv) are included.
- Source circuit: **Andrew Fitch / Nonlinearcircuits**. Original [build guide/BOM](reference/build-and-bom.pdf) and [panel template](reference/panel-template.pdf) are retained unchanged. These independent layouts do not imply NLC endorsement.

## Source reconciliation and changes

- Eight differential rectifiers, sixteen outputs.
- 60 x 100k mixing / feedback resistors as source BOM.
- Local 100n IC bypass capacitors added.

All resistor quantities were reconciled against the source BOM; source-dependent corrections and differences are detailed in [circuit-review.md](circuit-review.md). Shared changes are series SS14 reverse-polarity diodes, one matched control/electronics board, local IC bypassing, and selected physical control footprints. Inter-board headers are unnecessary in this layout.

## Assembly and bring-up

Use the [front](output/pdf/assembly-F.pdf) and [rear](output/pdf/assembly-B.pdf) assembly drawings for references and polarity; every reference is also printed on the board. Rear drawings are mirrored to show the soldering side. The position CSV uses KiCad board coordinates and must be checked by an assembler before automated placement.

Print the fit sheet at 100% and verify its scale. This board has jacks and LEDs only. Seat the Thonk PJ301M-12 jacks directly on the PCB (9 mm body height); no pot-height spacers or toggle hardware are used. Fit the panel nuts before soldering, and set LED height against the panel. Dry-fit rail screws and patch plugs.

Fit SMD parts first. Confirm diode bands, IC pin 1, power-header orientation using the assembly drawings. Power-header pins 1/2 are -12V, 3–8 GND and 9/10 +12V. First power-up should use current-limited ±12V supplies. Measure rails, current draw and DC outputs before connecting other modules. Follow the source guide's module-specific setup; no bench current or performance measurements are claimed here.

Additional hardware: jack nuts/washers, four rack screws/washers matching the rails, and a keyed Eurorack power ribbon. All 16 LEDs install with the cathode on pad 1; copper routing sets the negative-indicator polarity. Cable clearance and actual fit still require a physical prototype.

## Checks and exports

Saved KiCad 10.0.5 reports show **zero ERC violations, PCB DRC violations, panel DRC violations, unrouted items and schematic-parity issues**. No violation exclusions were added. [Board checks](validation/board-checks.json) compare every captured pad net and panel aperture; [plotted panel checks](validation/plotted-panel.json) independently read the Gerber artwork, outline and Excellon holes. These checks do not prove analogue performance, stability or mechanical fit; no SPICE or bench results are claimed.

[Electronics and PCBA](../../production/boards/lets-splosh) · [Faceplate](../../production/faceplates/lets-splosh)

The archive holds the electronics and panel Gerber ZIPs, plus the BOM and CPL. Each Gerber ZIP is a separate **prototype** fabrication order: two copper layers, 1 oz, 1.6 mm FR-4. Electronics use 0.25 mm main signal tracks, 0.50 mm supply routing with documented clearance necks, 0.30 mm local bypass tracks, at least 0.25 mm pin escapes, 0.20 mm minimum clearance, 0.30 mm drill vias and at least 0.30 mm copper-to-edge clearance. Preserve plated control slots and NPTH barrel holes. Panel finish: opaque black mask, white legend, ENIG; retain decorative copper islands and request no added front order markings. Excellon slots use G85; drill-map PDFs are outside the ZIP. No order has been placed.

Native files can be opened and edited directly. The shared [generator instructions](../../BUILD.md) describe regeneration; generators overwrite manual CAD edits, and replacing placement invalidates old routing.

The [review follow-up](../../REVIEW-FOLLOWUP.md) records the remaining narrow supply sections and trace-resistance estimates. The rear **1/2:-12V** marking identifies the negative supply pin pair outside the header body; check the real plug before power-up. Dense component references still rely on the current front/rear assembly PDFs.

## Bottom-side prototype PCBA

The [JLCPCB BOM/CPL and manual-assembly instructions](output/pcba/README.md) cover bottom-side SMT on this two-layer board. Controls and other listed through-hole parts are installed by hand after reflow. See [collection manufacturing readiness](../../MANUFACTURING-READINESS-2026-12-22.md) for sourcing holds, fixed review findings and outstanding fit/bench qualification.
