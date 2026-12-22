# BEAT FREQS / MODUL.ARCORE

**8 HP A0 engineering prototype**, based on Andrew Fitch's October 2022 NLC BEAT FREQS. Two clocks feed an up/down counter and four interleaved decoder banks, producing sixteen gate outputs with sixteen LEDs.

[KiCad electronics](electronics/beat-freqs.kicad_pro) · [Panel PCB](panel/beat-freqs-panel.kicad_pcb) · [Collection preview](../preview/index.html) · [BOM](bom.csv) · [Control map](control-map.csv) · [Circuit review](circuit-review.md)

The paired panel is 40.3 × 128.5 mm, 1.6 mm FR-4, black mask / ENIG gold / white DIN, with **NLC** front credit. The electronics PCB is 38.90 × 110.00 mm, offset (0.70, 9.25) mm from the panel top-left. Front PJ301M-12 jacks and 3 mm LEDs; small parts on the rear. Keyed power header, series protection on both rails, local bypasses and visible rear −12V mark.

Use **CD40193BPWR TSSOP-16** and **CD4555BM96 narrow SOIC-16** exactly as listed; the original wide-package BOM is not a shopping list for our board. The 220pF pulse capacitors are C0G. All source discrepancies and changes are documented in the circuit review.

[Schematic PDF](output/pdf/beat-freqs-schematic.pdf) · [A4 1:1 fit sheet](output/pdf/panel-fit-check.pdf) · [Front assembly](output/pdf/assembly-F.pdf) · [Rear assembly](output/pdf/assembly-B.pdf) · [Prototype fabrication files](output/fabrication/)

CAD and logic validation are recorded in [the addition review](../RHYTHM-ADDITIONS.md). Physical fit, power-up, pulse timing, coincident-input behaviour and output loading remain untested. No production release or NLC replacement-panel compatibility is claimed.

## Bottom-side prototype PCBA

The [JLCPCB BOM/CPL and manual-assembly instructions](output/pcba/README.md) cover bottom-side SMT on this two-layer board. Controls and other listed through-hole parts are installed by hand after reflow. See [collection manufacturing readiness](../MANUFACTURING-READINESS-2026-12-22.md) for sourcing holds, fixed review findings and outstanding fit/bench qualification.
