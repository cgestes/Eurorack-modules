# Bindubba A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [Bindubba build/BOM](reference/build-and-bom.pdf) and [28 HP Eurorack panel template](reference/panel-template.pdf). This is the 4×4 sequencer with sixteen step gates, independent X/Y clock, jump and direction inputs, two positive CV outputs, one inverted CV output and two voltage-controlled slew outputs. Our panel is not interchangeable with NLC board revisions.

The later mechanical revision adopts the NLC 22 mm pot grid, 12 mm gate pitch and control grouping on a 110 mm board. The 0.95 mm inward offset of the left grid clears our Alpha bracket pads. This revision changes placement, routing and artwork; it preserves every component value, footprint and connected pin. Native reports and [the revision review](../../RHYTHM-DESIGN-REVIEW.md) identify the delivered board.

Six TL072 duals implement the twelve amplifiers in the drawing; its older mixed TL074/TL072 annotations and repeated unit labels are repartitioned by function, agreeing with the six-TL072 BOM. Clock/jump comparators are non-inverting and direction comparators invert, so unpatched direction inputs count upward. Each input keeps the source 10k/100k network and 1N4148W/100k CMOS interface.

The CD4029 preset wiring is copied from the schematic's actual wires, including its asymmetry. Source U3 is our U10 (X), source U6 is our U11 (Y). With Q1…Q4 denoting bits 0…3:

| Counter preset | J1 pin 4 | J2 pin 12 | J3 pin 13 | J4 pin 3 |
|---|---|---|---|---|
| X / U10 | X Q3 | X Q4 | Y Q1 | Y Q2 |
| Y / U11 | Y Q4 | Y Q3 | X Q1 | X Q2 |

Both counters run in binary mode with carry-in low. Jump drives preset enable; direction drives up/down. Do not simplify the cross-feedback based on the guide's brief prose: Y's upper-bit order is deliberately retained. Hardware testing must cover sustained and clock-adjacent jump pulses because the preset network feeds back into the counters.

The Y CD4052 powers a row of four B100k pots; the X CD4052 selects a column of wiper sums through sixteen 100k resistors. Their second halves provide row/column gate selects. Four CD4081s form sixteen AND combinations, then BC847/1k/1k gate buffers and 10k LED resistors. The CV sum is inverted and reinverted with 100k resistors; each output has 1k series resistance. Row-major panel numbers 1–16 map to their matching LED, pot and gate.

Two independent **NSL-32** vactrols retain the source slew mechanism: buffered CV through 1k and the LDR into 470n to ground, followed by another buffer and 1k output. Their LED current sinks retain BC847, 47k pot feed, 22k CV feed and 4k7 base/emitter resistors. Clockwise SLEW reduces LED current and increases slew; positive CV does the reverse. Each pot bottom has its own 1N4148W clamp. The switch contacts of the two **slew CV jacks (J31, J32) stay open**, as on NLC's PCB: the CV feeds the transistor base through 22k, so grounding an unpatched jack would take base current away. An earlier version of this board grounded them. In simulation that cut the unpatched LED current at the fastest setting from about 105 to 70 µA.

| Source discrepancy or change | A0 resolution |
|---|---|
| Source BOM: 40×100k, 7×10k (excluding LED resistors) | Drawing requires **41×100k, 8×10k**, including both reference dividers and all six input networks |
| Source BOM: seven signal diodes | Drawing has six input diodes plus two separate slew clamps: **eight 1N4148W** |
| Vactrol | Specified NSL-32 instead of an unspecified homemade LED/LDR. Form leads to the KiCad Luna_NSL-32 footprint; LED lead pitch is 3.81 mm versus datasheet nominal 3.30 mm. Pad 1 anode, 2 cathode, 3/4 LDR |
| Slew capacitor | Start with 470n; NLC suggests 100n when the actual LDR makes slew excessive. No slew range is guaranteed before measurement |
| Bypassing | Twenty 100n capacitors: eight logic VDD pins and twelve TL072 supply pins, versus twelve in the source BOM |
| Output resistor ratings | The sixteen 1k gate and five 1k analogue output series resistors use **UNI-ROYAL 1206W4F1001T5E, 0.25 W, C4410**. Values are unchanged; footprints and routing were revised on 2026-12-23. See the [1206 revision](../../OUTPUT-RESISTORS-1206.md) for the short-to-ground and derating checks |
| Power / construction | Keyed header, SS14 series protection on both rails, 10uF 25 V bulk per rail and rear −12V label; one electronics PCB |

TI CMOS datasheets and the NSL-32 mechanical drawing are saved in [shared references](../../reference/datasheets/README.md). NSL-32 off-resistance, speed and part variation differ from the guide's hand-built vactrol; this is a deliberate prototype choice, not a claim of identical slew response.

The CV summing amplifier is placed beside its column multiplexer. The CV sum/reinversion and both slew-capacitor nets are routed before other signals and kept on one copper layer with no vias. Final lengths and ground-return checks are recorded in the [addition review](../../RHYTHM-ADDITIONS.md).

Static checks read the native XML and verify all sixteen selected row/column states produce exactly the corresponding step gate, plus the complete preset pin map. Bench checks still required: both directions and wraparound, jump behaviour at varied timing, all sixteen CV/gate/LED identities, positive/inverted output tracking, loading, pot range, and both slew controls/CV polarities. Print the **A3 1:1 fit sheet** and dry-fit the exact controls, formed vactrol leads, washers and spacers before ordering a batch.

Assembly revision 2026-12-22: the 18 Alpha bracket pairs now have 9.60 mm centre spacing. **SLEW 1/2 increase slew time clockwise** (slower), deliberately opposite to the NLC vers5 PCB direction. NSL-32 parts must be hand-soldered after reflow and board cleaning, with the manufacturer's lead-temperature limit (260 C / 3 s); never send them through the SMT oven. The CdS material requires a separate commercial compliance review. Start with the specified 470n slew capacitors and measure the useful range at the actual low LED current; reduce to 100n only after that measurement. No slew range or commercial qualification is claimed.
