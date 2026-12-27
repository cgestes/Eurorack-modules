# Razors A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [build/BOM](reference/build-and-bom.pdf), page 4 schematic dated 9 May 2024. The [original panel template](reference/panel-template.pdf) establishes the 4 HP format. The MODUL.ARCORE board and panel are a new matched pair.

Each channel preserves two TL074 comparator stages and one TL072 summing amplifier. The TL074 stages intentionally have no negative feedback. Antiparallel 1N4148W diodes connect the combined offset/CV node to the first comparator's inverting input through 10k. Its non-inverting input receives audio through 10k. The second comparator compares offset against audio, each through 10k. The two comparator outputs enter the mixer through 47k and 22k respectively; dry audio and mixer feedback each use 10k.

The mixer drives a 1k resistor, a back-to-back 5.1 V Zener limiter and another 1k resistor to the output jack. Use **BZT52B5V1** at D103/D104/D203/D204, and **1N4148W** at D101/D102/D201/D202. These parts share the SOD-123 package but have different functions. As in the source schematic, channel 2's input normal comes from the channel 1 limiter node through its own 1k (R301); its CV normal comes from channel 1's raw CV through another 1k (R302). Patching J20 or J21 breaks the corresponding normal. Channel 1's input and CV normal to ground.

| Source BOM item | A0 quantity | Result |
|---|---:|---|
| 1k / 10k / 22k / 47k | 6 / 18 / 2 / 2 | Matches source |
| 1N4148W / 5.1 V Zener | 4 / 4 | Matches source |
| TL074 / TL072 | 1 / 1 | Matches source |
| B100k pots / mono switched jacks | 4 / 6 | Matches source |
| 10uF rail capacitors | 2 | >=25 V 0805 MLCC (X5R/X7R), per source |
| MBR0540 series protection | 2 | SOD-123, as source |
| 100nF bypass capacitors | 4 | Added, one per IC rail |

The source's inter-board headers are omitted because this layout uses one electronics PCB. An unshrouded 2x5 power header preserves the 4 HP envelope; a boxed IDC header cannot be substituted. Alpha A-4729 pots use 6 mm T18 splines with knobs no larger than 10 mm. PCB pad geometry is checked against the [Alpha series drawing](../../hardware/reference/alpha-rd901f-series.pdf), page 5.

Bench checks still required: confirm ±12 V after protection, quiescent current and DC outputs; apply a sine or triangle to IN 1 and compare both outputs across the Razor and CV controls. Check the channel 1-to-2 input/CV normals and that each is broken independently by its jack. Check operation with positive and negative CV. No frequency-tripling quality, distortion or signal-level measurements are claimed.

The 2026-12-22 revision corrects all four Alpha bracket pairs to 9.60 mm centres and reroutes the board. `U1` is **TI TL074CPWR in TSSOP-14**, retaining the same 14-pin map; `U2` remains SOIC-8 TL072. Pot pitch is 14.2 mm. All eight clipping diodes have distinct rear reference labels, including D201/D202; match 1N4148W versus BZT52B5V1 to the BOM. The later [2026-12-23 revision](../../OUTPUT-RESISTORS-1206.md) changes both output 1k resistors to C4410, 1206, 0.25 W, with revised routing. Physical plug/rail clearance still needs a dry fit.
