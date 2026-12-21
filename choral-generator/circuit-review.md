# Choral Generator A0 circuit review

Source: the [current NLC build/BOM](reference/build-and-bom.pdf), including corrections and the page 6 drawing. Use **15k** at the three input-feedback positions formerly marked 33k*, and **82k** for the three bias resistors formerly marked 150k*. The 82k connects -12V to the input amplifier's inverting summing node. All source signal-resistor quantities match the corrected BOM.

The BOM says four regen switches, but its circuit drawing and panel have three. This layout uses **three ON-OFF-ON SPDT switches**, one per channel. It has nine B100k pots, thirteen jacks, three V3207D DIP-8 devices, eight TL072s, three LM13700s, three CD40106Bs and one SO-8 L78L05. Rear Bourns 3296W trimmers replace the source trimmer footprint while retaining 10k balance and 100k DC/gain values. Inter-board headers are omitted.

The CD40106 bank preserves the source's cascaded/parallel clock-driver topology. **Five 22R series resistors per channel** isolate the parallel driver outputs before they join CLK1/CLK2; these fifteen resistors are an explicit addition. Same-input CMOS drivers can be paralleled as in the source; these resistors are our circuit choice, not a required correction to NLC. Check clock levels, transitions and clock feedthrough on hardware; the change is not bench validated.

The [2026-12-21 layout review](../DESIGN-REVIEW.md) recommends revision before fabrication: the 47p timing nodes and clock routes are long, and some BBD/CMOS bypass capacitors are far from their supply pins. The NLC operating range also extends beyond the V3207 datasheet's recommended clock range. ERC/DRC passing does not close these issues.

Decoupling is redistributed: seven total 10uF capacitors and 29 × 100nF, versus eight of each in the source BOM. The V3207 pinout is 1 GND, 2 CP1, 3 audio in, 4 VGG, 5 +5V, 6 CP2, 7/8 audio outputs. The MMBFJ309LT1G footprint is 1 drain, 2 source, 3 gate. Verify alternate BBD/FET parts against their own datasheets before substitution.

Input and modulation jacks normal through channels 1→2→3. An unpatched second or third input receives the preceding input signal, so one input runs all three channels in parallel. Patching an input breaks its normal. Each 1V input is grounded when unpatched. The combined output mixes the three filtered channel signals.

| Channel | BBD | Balance | DC | Gain | Balance test pad |
|---|---|---|---|---|---|
| 1 | U15 | RV104, 10k | RV105, 100k | RV106, 100k | TP1 |
| 2 | U25 | RV204, 10k | RV205, 100k | RV206, 100k | TP2 |
| 3 | U35 | RV304, 10k | RV305, 100k | RV306, 100k | TP3 |

After confirming the rails and clocks, calibrate each channel separately using the source guide: null DC with no input, set gain using a known 10Vp-p waveform with regen off, then minimise clock residue at TP1/2/3 using balance. Check feedback polarity and self-oscillation after gain adjustment. Use individual outputs during setup; verify the combined output afterwards. No measured distortion, bandwidth, tracking, delay range or noise figure is claimed.
