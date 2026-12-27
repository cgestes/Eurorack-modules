# Divide & Conquer A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [version 4 build/BOM](reference/build-and-bom.pdf), schematic dated 24 August 2017, and [8 HP panel template](reference/panel-template.pdf). Our PCB/panel pair preserves four inputs, fourteen outputs and eight LEDs.

The main input comparator inverts; the three odd-divider input comparators do not. Each retains 10k input resistance, 100k pulldown, 1N4148W output rectification and 100k clock pulldown. Two 100k/10k reference dividers serve the two dual amplifiers. The first jack tip normals to all three odd-section switched contacts; inserting a plug breaks only that section's normal.

CD4024 outputs feed /2, /4, /8, /16, /32, /64 and /128; a CD4013 toggle adds /256. Every active CD4013 has D connected to its own /Q. The odd sections retain the source's XOR feedback topology: each feedback XOR takes the **Q** output of its section's last toggle, the same net as the /3, /5 or /7 output. Connected schematic sheets show /3, /5 and /7 explicitly; their fractional companion outputs are /1.5, /2.5 and /3.5. All fourteen outputs use BC847 emitter followers and 1k/1k dividers. Eight selected outputs retain 10k LED resistors.

**Corrected 2026-12-21:** the first capture fed the /7 XOR (U9 pin 8) from the last toggle's inverted output (U8 pin 2), and this review wrongly described that as the source wiring. NLC's schematic has a junction on U8 pin 1 (Q), and its PCB image agrees. The old wiring still divided by exactly 7 from every starting state, so the ratio-only test passed, but /7 rose on the input clock's **falling** edge, half a clock off the beat. The feedback now comes from Q in the generator, schematic, copper and exports. The companion /3.5 output shares this corrected section: its division ratio remains 3.5, but its edge timing also changes. The other twelve outputs are unaffected.

| Source discrepancy or change | A0 resolution |
|---|---|
| Older schematic annotates three TL072s; four amplifier units are drawn | **Two TL072s**, agreeing with the BOM |
| Output drawing labels 4k7/4k7; version 4 BOM and PCB use 1k | **1k/1k** output pairs |
| Output resistor ratings | The fourteen upper 1k gate series resistors use **UNI-ROYAL 1206W4F1001T5E, 0.25 W, C4410**, with revised footprints and routing; the lower divider resistors retain their existing rating. See the [1206 revision](../../OUTPUT-RESISTORS-1206.md) |
| XOR package | **CD4070BPWR TSSOP-14, 0.65 mm pitch** for our placement; other logic is narrow SOIC |
| Unused CD4013 half | D, clock, reset and set held low; outputs NC |
| Bypassing | Eleven 100n capacitors: seven logic VDD pins and four op-amp supply pins, versus seven in the source BOM |
| Power / construction | Keyed header, two SS14 protection diodes, 10uF 25 V bulk per rail, rear −12V mark; one electronics PCB |
| Panel | All ratios printed, including /64; original 8 HP width retained |

The XOR package sits among the three odd-divider sections. Its four clock-output nets are routed and fixed before general routing to prevent long detours. See the [addition review](../../RHYTHM-ADDITIONS.md) for measured final lengths and via counts.

The ideal event simulation reads the **native KiCad XML**. For /3, /5 and /7 it checks every local flip-flop initial state (4 + 8 + 8 states), both the integer and fractional output counts after settling, that /3, /5 and /7 rise only on a rising input clock, and the explicit toggle wiring. Separate checks cover the binary chain, inactive inputs, jack normals and every captured pin/value. This catches transcription errors but excludes real propagation delays, minimum clock widths, metastability, output loading and analogue thresholds.

Bench checks: all fourteen ratios, edge polarity and duty cycles across the intended clock range; each jack normal and independent override; all LEDs and startup states. Check nearly-threshold and slow clocks for extra transitions. The circuit has no added reset input and no guaranteed phase alignment between independent sections.

Panel deviation: binary outputs occupy the left column and odd/fractional outputs the right, swapped from NLC's panel template. This is intentional and does not change divider ratios or normals. The board has no pots and requires no pot-height jack spacers.
