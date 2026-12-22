# Hypster A0 circuit review

Source: [NLC build/BOM](reference/build-and-bom.pdf), schematic on page 8, checked against [Ian Fritz's paper](reference/ian-fritz-hypster-paper.pdf), circuit drawings on pages 2–3. The paper resolves duplicated R61/R65 labels in the NLC drawing: R64 (100k) is the Z inverter feedback resistor and R80 (1k) is the Y inverter output resistor (Y's feedback resistor is R79, 100k).

The functional resistor quantities match the NLC BOM: 12 × 220R; 12 × 1k plus four LED resistors chosen as 1k; 1 × 2k; 4 × 2k2; 2 × 4k7; 6 × 10k; 2 × 18k; 2 × 33k; 1 × 39k; 2 × 47k; 2 × 68k; 6 × 82k; 18 × 100k; 3 × 120k; 2 × 180k; 7 × 220k; 3 × 270k; 2 × 330k; 1 × 470k; 1 × 560k; 2 × 1M. Nine LL4148 diodes and six 4.7V Zeners are fitted, including the optional three-diode limiter.

The six OTA current-setting resistors feed LM13700 bias pins, as clarified in the author's drawing. Five TL074s implement the control stages, nonlinear functions, integrators and output buffers; three LM13700s provide six OTAs. Unused Darlington buffer inputs are grounded and outputs left open. The four integrators use 1nF C0G capacitors. Each IC receives 100nF bypassing on both rails: 16 capacitors versus eight in the source BOM, plus two 10uF >=25 V power bulk capacitors. The four LED unity-gain buffers tap the non-inverted resonator nodes (`p_RAW`), as in the author's drawing, and CV input jack normals are grounded when unpatched.

Seven linear B100k pots, two ON-ON switches, eleven jacks and four two-pin bipolar LEDs retain the source functions. SHAPE uses the two-switch option from the NLC drawing. The output columns are U, Z, Y and X; the lower row is their inversion. The panel omits repeated letters on that row and marks each with a minus sign. The D106 Zener footprint retains standard MiniMELF copper but omits its crowded silkscreen outline; use the rear assembly drawing and cathode mark on the part.

Both toggle switches match NLC's physical lever directions with opposite-throw MTS-102 switches (lever up closes pads 2–3, lever down closes pads 1–2): **SW1 (`SHAPE`)** is **SQUIR** (Squirrely, `SHAPE_A`) up and **CURLY** (`SHAPE_B`) down; **SW2 (`WILD`)** is **WILD** up and **MILD** (disconnected) down. Confirm contact action on the purchased switches before soldering; pin 1 is the upper PCB terminal in the front view.

At bring-up, check bipolar output swings and inversion first. Exercise gain, damping, rate, their CV controls and both switches. Compare slow and audio-rate behaviour with the source design. Clipping, cycle range and chaos characteristics have not been measured on this layout.

Assembly revision 2026-12-22: seven corrected Alpha footprints (9.60 mm bracket centres), rerouted copper, 0.5 W output 1k resistors and rear diode labels D101-D106 matching the BOM. RV27 is explicitly labelled **GAIN FINE** above the RATE column; its electrical function remains fine gain control.
