# Valmorification A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [build/BOM](reference/build-and-bom.pdf). Page 4 contains the Rev 2 schematic dated 10 August 2021; page 5 shows the PCB marked TOP 3. The [panel template](reference/panel-template.pdf) establishes the 4 HP format. The MODUL.ARCORE board and panel are a new matched pair.

**Rise/fall normal-bias resistors are 100k.** The schematic labels the two resistors from +12 V to the rise/fall jack normals as 10k. The PCB drawing labels those positions 100k, and the BOM calls for thirteen 100k resistors and only one 10k. This A0 follows the PCB/BOM: R1 and R2 are 100k; R12, the servo-output resistor, is 10k. This choice reconciles every source signal-resistor quantity. The bias value affects the unpatched control range and needs confirmation on the physical prototype.

**Correction to the initial review:** commits `a10bcb3` and `c7a487a` had all four transistor types reversed. The previous claim that PCB tracing confirmed those types was wrong. The source schematic's hollow arrowheads are ambiguous; the labelled PCB on page 5 and the current-steering function establish the assignments below. BC847 is NPN and BC857 is PNP; both use SOT-23 **1 base, 2 emitter, 3 collector**. No pad or net changes are required.

| Our reference | Correct type | Base | Collector | NLC page 5 position, header at top |
|---|---|---|---|---|
| Q1 | **BC857 / PNP** | RATE_B | GND | Lower right |
| Q2 | **BC847 / NPN** | RISE_B | GND | Lower left |
| Q3 | **BC857 / PNP** | FALL_B | INT_SUM | Upper left |
| Q4 | **BC847 / NPN** | RATE_B | INT_SUM | Upper right |

All emitters join DRIVE. For a rising envelope, Q4 sinks integrator current and Q2 diverts it to ground. Raising RATE_B increases the slope; raising RISE_B reduces it and lengthens the rise. For a falling envelope, Q3 sources integrator current and Q1 diverts it to ground. Raising RATE_B reduces diversion and speeds the fall; raising FALL_B reduces integrator current and lengthens the fall. The 22nF integrating capacitor and series 10M/22pF servo compensation network are preserved.

The [DC current-steering regression](../../scripts/check_valmor_core.py) reads transistor types and pin nets from fresh native KiCad XML and exercises both assignments with generic complementary BJT models. The [saved results](validation/current-steering/results.json) reproduce the old reversed frequency direction and exchanged rise/fall effects, then check the corrected directions. This is a fixed-servo half-cycle test, **not a full oscillator simulation**, calibrated timing prediction or hardware qualification. The schematic, PCB values, BOM and assembly drawings must all use the corrected reference assignments; the total remains two of each transistor type.

The Schmitt output returns through 1k to the GATE jack's normal contact, enabling free-running operation when GATE is empty. An inserted cable breaks this feedback for external gate/slew operation. Rise/fall CV normals supply the associated pot tops through R1/R2; patching changes each pot to external-CV attenuation. FREQ CV normals to ground. OUT and INV are separately protected by 1k; the red LED is driven from the internal envelope through 3k3.

| Source BOM item | A0 quantity | Result |
|---|---:|---|
| 1k / 1k8 / 3k3 | 3 / 1 / 3 | Includes the 3k3 LED resistor |
| 10k / 100k / 220k / 10M | 1 / 13 / 2 / 1 | Matches PCB/BOM; see R1/R2 above |
| 22pF / 22nF | 1 / 1 | C0G dielectric selected |
| 10uF rail capacitors | 2 | >=25 V 0805 MLCC (X5R/X7R), per source |
| TL074 / BC847 / BC857 | 1 / 2 / 2 | Matches source |
| B100k pots / switched jacks / red LED | 4 / 6 / 1 | 3 mm LED |
| MBR0540 series protection | 2 | SOD-123, as source |
| 100nF bypass capacitors | 2 | Added, one per IC rail |

The source's inter-board headers are omitted on this one-PCB layout. The rear power header is an unshrouded 2x5; boxed IDC headers do not fit. Alpha A-4729 pots use 6 mm T18 splines and knobs no larger than 10 mm. The panel places `OUT` on the bottom-left and `INV` on the bottom-right (reversed left-to-right relative to NLC's panel) and adds a defined 3.2 mm aperture for the red LED `D1` centred at `(3.5, 18.0)` mm (clear of `RV1` and the top power header). The 2026-12-22 revision adds `D2` (Diodes Inc. 1N4148W-7-F, SOD-123) antiparallel across the red LED: cathode to `LED`, anode to `GND`. This limits reverse LED voltage to a silicon forward drop during the negative envelope excursion. It is an explicit protection addition to NLC; verify its behaviour on the prototype. Rear silkscreen labels identify `Q1:857`, `Q2:847`, `Q3:857`, `Q4:847`, `U1`, `D901` and `D902`. The new panel is not claimed to fit an original NLC board.

Bench checks still required: rails/current, free-running waveform, rate and slope ranges, external gate response, stepped-input slew, rise/fall CV attenuation, inverse-output polarity and LED indication. No measured timing range, audio behaviour, accuracy or stability is claimed.

The corrected 9.60 mm Alpha bracket spacing required a new rear placement. `U1` is now **TI TL074CPWR in TSSOP-14**, with the original 14-pin map; a SOIC part will not fit. Rear `D2` is identified on the assembly drawing. Pot pitch is 14.1 mm. Dry-fit the unshrouded power plug, LED leads and actual rack rails before a batch.
