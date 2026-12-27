# Choral Generator A0 circuit review

Source: the [current NLC build/BOM](reference/build-and-bom.pdf), including corrections and the page 6 drawing. Use **15k** at the three input-feedback positions formerly marked 33k*, and **82k** for the three bias resistors formerly marked 150k*. The 82k connects -12V to the input amplifier's inverting summing node. All source signal-resistor quantities match the corrected BOM.

The BOM says four regen switches, but its circuit drawing and panel have three. This layout uses **three ON-OFF-ON SPDT switches**, one per channel. It has nine B100k pots, thirteen jacks, three V3207D DIP-8 devices, eight TL072s, three LM13700s, three CD40106Bs and one SO-8 L78L05. Rear Bourns 3296W trimmers replace the source trimmer footprint while retaining 10k balance and 100k DC/gain values. Inter-board headers are omitted.

The regen legend now reads **− at the upper lever end, + at the lower end**. With the normal opposite-throw action, lever up closes pads 2–3 (`REGEN_COM` to `REGEN_NEG`), centre opens both, and lever down closes pads 1–2 (`REGEN_COM` to `REGEN_POS`). The former horizontal `+ / −` legend did not describe this direction. The saved MTS-103 sheet is mechanical only: verify up/centre/down continuity on the purchased switches and feedback sign on the prototype. Copper and panel holes are unchanged.

The CD40106 bank preserves the source's cascaded/parallel clock-driver topology. **Five 22R series resistors per channel** isolate the parallel driver outputs before they join CLK1/CLK2; these fifteen resistors are an explicit addition. Same-input CMOS drivers can be paralleled as in the source; these resistors are our circuit choice, not a required correction to NLC. Check clock levels, transitions and clock feedthrough on hardware; the change is not bench validated.

The [layout correction](../../LAYOUT-REVISION.md) groups the clock drivers with their BBDs, keeps the three 47p timing nets short and without vias; current lengths are recorded in [the native layout checks](validation/layout-checks.json), and gives each IC direct local bypass connections. Clock levels, feedthrough and stability still need bench measurements. The inherited NLC operating range extends beyond the V3207 datasheet's recommended clock range; passing ERC/DRC does not qualify that wider range.

Decoupling is redistributed: seven total 10uF capacitors and 29 × 100nF, versus eight of each in the source BOM. The V3207 pinout is 1 GND, 2 CP1, 3 audio in, 4 VGG, 5 +5V, 6 CP2, 7/8 audio outputs. The MMBFJ309LT1G footprint is 1 drain, 2 source, 3 gate. Verify alternate BBD/FET parts against their own datasheets before substitution.

Input, modulation CV, **and `1V` (`time/2 per 1V`)** jacks all normal through channels 1→2→3, matching NLC's panel. An unpatched second or third input receives the preceding channel's signal, so one audio, CV or 1V/oct source drives all three channels in parallel. Patching a jack breaks its normal. Channel 1 inputs normal to ground. The combined output mixes the three filtered channel signals. Order **3 × low-profile DIP-8 IC sockets** for U15, U25 and U35 (rear mounted; dry-fit clearance to adjacent 0805 parts). Rear silkscreen labels identify `BAL1–3`, `DC1–3`, `GN1–3`, `TP1–3`, `U15/25/35` and `78L05`. Note that at unity gain with the 15k/82k mod, negative regen (`−`, lever up) has ~1.14× max loop gain while positive regen (`+`, lever down) has ~0.82× (raise GAIN trim slightly if positive-feedback self-oscillation is desired); also check `+5V` stability if all three channels clip heavily at very low clock rates (inherited NLC L78L05 non-sinking behaviour).

| Channel | BBD | Balance | DC | Gain | Balance test pad |
|---|---|---|---|---|---|
| 1 | U15 | RV104, 10k | RV105, 100k | RV106, 100k | TP1 |
| 2 | U25 | RV204, 10k | RV205, 100k | RV206, 100k | TP2 |
| 3 | U35 | RV304, 10k | RV305, 100k | RV306, 100k | TP3 |

After confirming the rails and clocks, calibrate each channel separately using the source guide: null DC with no input, set gain using a known 10Vp-p waveform with regen off, then minimise clock residue at TP1/2/3 using balance. Check feedback polarity and self-oscillation after gain adjustment. Use individual outputs during setup; verify the combined output afterwards. No measured distortion, bandwidth, tracking, delay range or noise figure is claimed.

Assembly revision 2026-12-22: all nine Alpha bracket pairs now have 9.60 mm centres. U15/U25/U35 use explicit socket courtyards for **ASSMANN A 08-LC-TT** (maximum body 10.36 x 10.36 mm; see the saved supplier drawing). Rear trimmers remain in their corresponding channel bands and clear the reserved power-ribbon exit. One CH3 clock segment crosses on F.Cu so the U34.5 buffer input can connect; exact lengths and via counts are in the current layout/native audit reports. No arbitrary wide-flange socket may be substituted.

For the upstream calibration step that requests self-oscillation, use **lever UP (minus)** on this panel, rather than blindly following NLC's “down” wording. GAIN trimmers increase gain counterclockwise. Verify actual switch continuity, trim direction, balance/null, clock waveform and regulator temperature on the prototype. The 250 kHz end of the inherited clock range is outside the stated V3207 operating range and remains unqualified.
