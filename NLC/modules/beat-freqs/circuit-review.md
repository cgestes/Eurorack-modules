# Beat Freqs A0 circuit review

Source: Andrew Fitch / Nonlinearcircuits, [October 2022 BEAT FREQS build/BOM](reference/build-and-bom.pdf), schematic on page 3, and the [8 HP panel template](reference/panel-template.pdf). This is the current **BEAT FREQS**, not the earlier Beat Freq circuit. Our PCB and panel form a new matched pair.

Two TL072 Schmitt comparators retain the 10k input resistors, 100k pulldowns, shared 100k/10k reference and 2M2 positive feedback. 1N4148W diodes translate their outputs to unipolar CMOS clocks. A CD4070 makes the two short low-going pulses with 220 ohm / 220pF C0G delay networks. CD40193 up/down inputs remain on pins 5/4 respectively. No microcontroller replaces this timing-dependent circuit.

The counter bits feed four CD4555 decoder sections. The enable/address triples are (bit0, bit1, bit2), (bit1, bit2, bit3), (bit2, bit3, bit0), and (bit3, bit0, bit1). A low enable activates one of four high outputs. Sixteen BC847 emitter followers retain separate 2k2/2k2 gate dividers and 2k2 LED resistors. A1–D4 legends identify the outputs; each four-LED diamond follows the jack positions: top = top-left (1), left = bottom-left (2), right = top-right (3), bottom = bottom-right (4). Digits beside the LEDs make the association explicit.

| Item | A0 choice / difference |
|---|---|
| Counter | **CD40193BNSR, SO-16-208mil (5.3 mm wide), manual SMD after reflow** matching the original NLC Mouser BOM (`595-CD40193BNSR`); no stencil paste on pads (`Arcore:SOIC-16W_5.3x10.2mm_P1.27mm_NoPaste`) |
| Decoders | **CD4555BM96, narrow SOIC-16** instead of CD4555BNSR; do not buy a wide package for these pads |
| XOR / op amp | CD4070BM96 SOIC-14 / TL072 SOIC-8 |
| Unused preset data | Counter pins 1, 9, 10 and 15 tied to GND; source drawing leaves them unspecified. LOAD stays high and reset low |
| Bypassing | Six 100n capacitors: each of four logic VDD pins and both TL072 supply pins, versus four in the source BOM |
| Power | Keyed 10-pin header; SS14 series protection on both rails, two 10uF 25 V bulk capacitors and rear −12V marking |
| Construction | One electronics PCB, front jacks/LEDs and rear small parts; paired with our front panel; the source Beat Freqs is already a single-board design |

The pin-map check tests all 16 counter words against the decoder enables, addresses and physical transistor bases. It does **not** simulate the analogue input comparators, RC pulse widths, logic propagation delays or simultaneous up/down clocks. Counter startup phase is unspecified, as in the source.

Bench checks: measure both protected rails/current, then each input separately over the intended frequency and amplitude range. Observe COUNT1/COUNT2 pulse width and high level at the counter pins. Apply coincident and nearly coincident inputs; check for missed/double counts and expected irregularity. Verify all sixteen gate/LED identities, output amplitude under load and startup behaviour. Dry-fit jack nuts and plug bodies at the compact spacing before a batch build.
