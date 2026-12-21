# Valmorification A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [build/BOM](reference/build-and-bom.pdf). Page 4 contains the Rev 2 schematic dated 10 August 2021; page 5 shows the PCB marked TOP 3. The [panel template](reference/panel-template.pdf) establishes the 4 HP format. The MODUL.ARCORE board and panel are a new matched pair.

**Rise/fall normal-bias resistors are 100k.** The schematic labels the two resistors from +12 V to the rise/fall jack normals as 10k. The PCB drawing labels those positions 100k, and the BOM calls for thirteen 100k resistors and only one 10k. This A0 follows the PCB/BOM: R1 and R2 are 100k; R12, the servo-output resistor, is 10k. This choice reconciles every source signal-resistor quantity. The bias value affects the unpatched control range and needs confirmation on the physical prototype.

The four-transistor core uses two BC847 NPNs and two BC857 PNPs with SOT-23 pin order **1 base, 2 emitter, 3 collector**. In the source schematic rotated upright, the upper pair are NPN and the lower pair PNP. All four emitters join DRIVE. Q1/Q2 collectors connect to ground; Q3/Q4 collectors connect to the integrator's summing node. Q1/Q4 bases share RATE_B; Q2 receives RISE_B and Q3 receives FALL_B. The 22nF integrating capacitor and the series 10M/22pF servo compensation network are preserved.

The source's hollow arrowheads were cross-checked against the PCB tracks on page 5, with the power header at the top. The upper-right BC847 corresponds to Q1, upper-left BC857 to Q2, lower-left BC847 to Q3 and lower-right BC857 to Q4. The right-hand pair share the rate base node; the upper pair's collectors join ground and the lower pair's collectors join the integrator input. This independently confirms the captured transistor types and pin connections.

The Schmitt output returns through 1k to the GATE jack's normal contact, enabling free-running operation when GATE is empty. An inserted cable breaks this feedback for external gate/slew operation. Rise/fall CV normals supply the associated pot tops through R1/R2; patching changes each pot to external-CV attenuation. FREQ CV normals to ground. OUT and INV are separately protected by 1k; the red LED is driven from the internal envelope through 3k3.

| Source BOM item | A0 quantity | Result |
|---|---:|---|
| 1k / 1k8 / 3k3 | 3 / 1 / 3 | Includes the 3k3 LED resistor |
| 10k / 100k / 220k / 10M | 1 / 13 / 2 / 1 | Matches PCB/BOM; see R1/R2 above |
| 22pF / 22nF | 1 / 1 | C0G dielectric selected |
| 10uF rail capacitors | 2 | 50 V X7R selected; source requires at least 25 V |
| TL074 / BC847 / BC857 | 1 / 2 / 2 | Matches source |
| B100k pots / switched jacks / red LED | 4 / 6 / 1 | 3 mm LED |
| MBR0540 series protection | 2 | SOD-123, as source |
| 100nF bypass capacitors | 2 | Added, one per IC rail |

The source's inter-board headers are omitted on this one-PCB layout. The rear power header is an unshrouded 2x5; boxed IDC headers do not fit. Alpha A-4729 pots use 6 mm T18 splines and knobs no larger than 10 mm. The panel adds a defined aperture for the 3 mm LED; its source template does not mark one. The new panel is not claimed to fit an original NLC board.

Bench checks still required: rails/current, free-running waveform, rate and slope ranges, external gate response, stepped-input slew, rise/fall CV attenuation, inverse-output polarity and LED indication. No measured timing range, audio behaviour, accuracy or stability is claimed.
