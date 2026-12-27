# DIVIDE & CONQUER / MODUL.ARCORE

**8 HP A0 engineering prototype**, based on Andrew Fitch / NLC. Binary /2 through /256 and three independent odd-divider sections provide /1.5, /3, /2.5, /5, /3.5 and /7. The main clock normals to the three other inputs.

[KiCad electronics](electronics/divide-and-conquer.kicad_pro) · [Panel PCB](panel/divide-and-conquer-panel.kicad_pcb) · [Collection preview](../../preview/index.html) · [BOM](bom.csv) · [Control map](control-map.csv) · [Circuit review](circuit-review.md)

The paired panel is 40.3 × 128.5 mm, 1.6 mm FR-4, black mask / ENIG gold / white DIN, with **NLC** front credit. The electronics PCB is 38.90 × 110.00 mm, offset (0.70, 9.25) mm from the panel top-left. All eighteen jacks and eight LEDs retain their functions. Keyed header, series protection on both rails, local bypasses and rear −12V mark.

The version 4 BOM/PCB resolves older drawing discrepancies: two TL072s and 1k/1k output pairs. Our XOR is **CD4070BPWR TSSOP-14**; the counter and flip-flops use narrow SOIC. Connected schematic sheets make the three odd-divider feedback paths reviewable.

[Schematic PDF](output/pdf/divide-and-conquer-schematic.pdf) · [A4 1:1 fit sheet](output/pdf/panel-fit-check.pdf) · [Front assembly](output/pdf/assembly-F.pdf) · [Rear assembly](output/pdf/assembly-B.pdf) · [Electronics and PCBA](../../production/boards/divide-and-conquer) · [Faceplate](../../production/faceplates/divide-and-conquer)

CAD and ideal logic checks are recorded in [the addition review](../../RHYTHM-ADDITIONS.md). Real clock limits, duty cycles, startup phase, output levels, fit and power-up remain untested. Print the fit sheet and dry-fit the exact controls and cable plugs before a batch build.

## Bottom-side prototype PCBA

The [JLCPCB BOM/CPL and manual-assembly instructions](output/pcba/README.md) cover bottom-side SMT on this two-layer board. Controls and other listed through-hole parts are installed by hand after reflow. See [collection manufacturing readiness](../../MANUFACTURING-READINESS-2026-12-22.md) for sourcing holds, fixed review findings and outstanding fit/bench qualification.
