# BINDUBBA / MODUL.ARCORE

**28 HP A0 engineering prototype**, based on Andrew Fitch / NLC. A 4×4 sequencer with independent X/Y clock, jump and direction, sixteen step gates, two CV outputs, an inverted output and two voltage-controlled vactrol slew channels.

[KiCad electronics](electronics/bindubba.kicad_pro) · [Panel PCB](panel/bindubba-panel.kicad_pcb) · [Collection preview](../preview/index.html) · [BOM](bom.csv) · [Control map](control-map.csv) · [Circuit review](circuit-review.md)

The paired panel is 142.0 × 128.5 mm, 1.6 mm FR-4, black mask / ENIG gold / white DIN, with **NLC** front credit. Eighteen B100k pots, twenty-nine jacks and sixteen LEDs mount on the front of one electronics PCB; small parts and two NSL-32 vactrols mount on the rear. The keyed header has series protection on both rails and a rear −12V mark.

Our BOM follows the source schematic where its component counts disagree with the older parts list. Six TL072s cover the twelve amplifier units. The asymmetric counter preset connections are preserved. **NSL-32 lead forming and slew-capacitor selection require a prototype**; start at 470n and follow the review's checks before choosing the final value.

[Schematic PDF](output/pdf/bindubba-schematic.pdf) · [**A3** 1:1 fit sheet](output/pdf/panel-fit-check.pdf) · [Front assembly](output/pdf/assembly-F.pdf) · [Rear assembly](output/pdf/assembly-B.pdf) · [Prototype fabrication files](output/fabrication/)

CAD and static logic checks are recorded in [the addition review](../RHYTHM-ADDITIONS.md). Physical fit, jump timing, CV accuracy, slew range and power-up remain untested. Print the fit sheet on **A3 landscape at 100%**, verify its 100 mm scale, and dry-fit the exact controls, formed vactrol leads, washers and spacers before ordering a batch.
