# Rastouille S6.1 · Four-channel Pico 2 modulator

[17-sheet schematic](output/pdf/Rastouille-S6.1.pdf) · [Core project](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel project](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [BOM](BOM.csv) · [Stack pinout](Stack.csv) · [Analogue checks](Operating-points.txt) · [Bench program](bench/README.md)

**S6.1 is a schematic revision for engineering review.** It keeps the 16 HP panel concept, twelve pots, four keys, shared EDIT encoder, four trigger inputs and 1.47 inch display. Four CV inputs and four outputs now have dedicated 16-bit converters. PCB layout, mechanical fit, final sourcing, assembled hardware and instrument firmware are still open. Both boards and the Pico program must match S6.1. **Never mix S5.1 and S6.1 boards.**

Pages 1–9 cover the Core, including power, SPI, converters, jack drivers and trigger receivers. Pages 10–17 cover the Panel, including the key scan and jack normals. Click a block on either index to jump to that sheet. The editable archive includes both KiCad projects with local symbols, the panel footprints, calculation scripts and a diagnostic Pico 2 build. No fabrication data is included.

## Automatic cable detection

[Try the patch monitor offline](output/Rastouille-Patch.html) · [Screen preview](output/Rastouille-Patch.png) · [Routing and debounce code](bench/patch.h)

Start with **Silent cable**. TRIG 1 carries a clock. TRIG 2 is empty, so it follows 1. The grounded cable at TRIG 3 stops propagation to channels 3 and 4. Set TRIG 3 to Empty and all four follow 1. CV 2 shows a filled box and a zero voltage at the same time. Choose **CV discovery** to see how one CV clock can serve all four channels. The simulation runs the Pico scanner, routing and LCD drawing code with ideal input samples. The preset warm-up is simulated.

### Signal and contact paths

1. **Eight independent sockets.** Keep the [switched mono PJ301M-12](https://www.thonk.co.uk/wp-content/uploads/2014/02/Thonkiconn_Jack_Datasheet.pdf). T feeds the original signal path, S goes to ground, and each TN has its own detector on the panel. Inserting a plug opens T–TN regardless of tip voltage. No pilot waveform is sent to the converter. The normal contacts no longer connect adjacent trigger tips. The four output sockets have no plug sensing.
2. **Presence threshold.** A [TLV9001IDBVR](https://www.ti.com/lit/ds/symlink/tlv9001.pdf) follower U105 buffers REF3 for the detector network. R136/R137 set TRIP to 1.75 V. A 100 kΩ / 150 kΩ divider holds each inverting comparator input at 1.80 V with a plug. When empty, TN connects the divider via 560 kΩ to the tip return, pulling the sense node below TRIP. U103 reads CV and U104 reads TRIG using [TLV7044PWR](https://www.ti.com/lit/ds/symlink/tlv7044.pdf) open-drain outputs. Each output sinks current only when its input is plugged.
3. **Three bits per channel.** One ladder per KEY combines a switch and two comparator outputs. R101–108 provide 4.99 kΩ up and 49.9 kΩ down. CV, TRIG and the key add 33.2 kΩ, 16.5 kΩ and 8.25 kΩ paths to ground respectively. U102 sends the four resulting voltages to GP27 at addresses 4–7. The existing Pico pins, interconnects and control scan rate are unchanged. The new panel requires S6.1 firmware.
4. **Readout.** The 1 kHz scan accepts ±55 ADC counts around a listed code. Invalid codes suppress the row and display an error. Each bit needs 15 consecutive matching scans. During a contact change the affected input is unavailable. A held key remains detectable with both jacks occupied. A new source must first go low before its first rising event.

| Plugs on a channel | Key up | Key held |
|---|---:|---:|
| Neither | 3723 | 2402 |
| CV | 3275 | 2207 |
| TRIG | 2920 | 2040 |
| Both | 2637 | 1898 |

### Software normalisation and clocks

A physically patched TRIG takes precedence and forwards its edges down the rows until the next patched TRIG. A silent plug also owns its row. With no TRIG at or above a row, firmware can use a detected CV clock from any channel. A detected CV retains its voltage reading. Empty CV inputs are masked in software because their hardware bias is nonzero.

The scanner recognises positive crossings on CV near +2 V and rearms below +0.8 V. Three rising edges with two intervals of 20 ms to 4 s agreeing within 5% establish a clock. The first CV to lock stays selected while valid. Simultaneous candidates favour the lowest index. A mismatched interval, loss of the plug or 2.5 periods without a pulse removes the lock. TRIG edges work immediately without waiting for clock detection. Firmware forwards real edges only. Periodic LFOs can qualify as clocks. Short CV pulses can be lost to filtering and the 125 µs sample spacing. Use a TRIG input for tight timing.

### Electrical tradeoff and limits

The added 120 kΩ CV tip return in parallel with the original input reduces the DC load impedance from about 1 MΩ to **107 kΩ**. A 1 kΩ source therefore loses about 0.92% before the input filters. Calibration of the local divider cannot recover an unknown external source drop. Check high-impedance modulation sources and passive multiples, especially for pitch. Measure the unpatched baseline and decay of the two filter capacitors after removing a high or negative voltage.

[Calculated limits](Operating-points.txt) include an assumed ADC equivalent load, divider tolerances, leakage and comparator error. The smallest modeled separation from TRIP is about 44 mV before a 33 mV offset and hysteresis allowance. Comparator output drop, mux leakage, switch resistance, source impedance and ADC error still need measurement. At a few microamps through an empty TN contact, test contamination, oxidation and partial insertion with the actual jacks. An open or failed contact looks like a plug. Verify that plug transitions do not create false events. Sensing identifies a local plug only, even when its far end is disconnected.

## Output ranges

Each DAC channel has its own output range. It can drive either window with any waveform. The planned instrument defaults are positive for AD and PING and bipolar for LFO. The [bench program](bench/README.md) instead starts with alternating ranges so the two can be compared on the same board.

| Full-level signal | 0–10 V | ±5 V |
|---|---|---|
| AD or PING | 0 V rest, +10 V peak | −5 V rest, +5 V peak |
| LFO | +5 V centre | 0 V centre |
| Digital zero-voltage code | 0 | 32,768 |
| Highest nominal voltage | +9.999847 V | +4.999847 V |

Both windows have a nominal 152.59 µV step. The upper endpoint is one code below the positive limit. A full-level bipolar envelope crosses 0 V halfway up its voltage span, so a VCA that closes at 0 V may pass only the upper part of the contour. The proposed performance menu is separate work. The bench firmware provides LOW, MID, HIGH, two sines and a routed CLOCK test.

## CV and output paths

- **CV 1–4.** Each jack has a 120 kΩ tip return and an independent normal-contact detector. A 2.21 kΩ / 15 nF section on the panel and another on the core feed the [ADS8684A](https://www.ti.com/lit/ds/symlink/ads8684a.pdf). Each of the four channels has an independent range setting. Choose ±5.12 V or 0–10.24 V for the two standard windows. A ±10.24 V option halves voltage resolution. The nominal 1 MΩ input gives 0.99560 DC gain with an ideal source, or about 157 µV per code at the jack in either standard window. With +10 V applied, expect +9.978 V on the stack and +9.956 V at U9. Source resistance increases the loss.
- **Input bandwidth.** The unbuffered RC ladder gives about −1.24 dB at 1,024 Hz and −8.03 dB at 4 kHz with zero source impedance. A 1 kΩ source gives −2.04 dB at 1,024 Hz. Fast external signals can alias at 8 kS/s. Check a swept source before relying on audio-rate external CV. Consider oversampling and digital filtering if this proves audible.
- **OUT 1–4.** The [DAC81404](https://www.ti.com/lit/ds/symlink/dac81404.pdf) stages four straight-binary codes. One software LDAC event updates all four. SENSEP connects to the corresponding DAC pin locally, SENSEN to ground. CCOMP stays open for this local load. A 2.21 kΩ / 10 nF filter feeds each [OPA4197](https://www.ti.com/product/OPA4197) channel. Its 10 kΩ feedback path senses the protected node after the 1 kΩ series resistor. A 220 pF capacitor closes the fast feedback path at the amplifier pin. Both paths remain intact if the panel is removed. Connector and cable drops are outside the feedback loop.
- **Calibration.** Characterise each channel in each range for offset, gain, noise, drift and endpoint margin. Several TI unipolar specifications use AVSS at ground. Verify unipolar accuracy on the shared negative supply with the other channels bipolar. A 16-bit code width alone gives no guarantee of 16 effective bits or 1 V/octave tracking.

### Can it modulate at audio rate?

The design targets **32 kS/s per output** and **8 kS/s per input**. A 1,024 Hz sine has 31.25 output samples per cycle. The ADC scans sequentially, with 31.25 µs between adjacent channels and 93.75 µs from channel 1 to 4. SPI0 needs 12.16 µs of clock time in each 31.25 µs tick at 12.5 MHz. Actual update rate, jitter and four-voice processing headroom need measurement.

[ngspice results](Operating-points.txt) use TI’s [OPAx197 model](https://www.ti.com/lit/zip/sboma34), an ideal DAC source and nominal passives at +14.8 V and −11.65 V. Across five loads from 1 GΩ / 100 pF through 50 kΩ / 10 nF, the output stage lost 0.079–0.087 dB at 1,024 Hz. A 0 to +10 V step took about 203 µs to reach 1 mV accuracy, roughly 6.5 output ticks. Smooth audio-rate modulation is plausible. Sharp edges are rounded and the response at 32 kHz is only 6–13 dB down. Check DAC images, aliasing and ringing on a scope and spectrum analyser. The model omits the physical DAC, sample hold, board parasitics and reference noise.

## Board connections

The Core carries all converters, both high-voltage rails and the output feedback. The Panel carries the controls, two analogue multiplexers, jacks and the first passive input filter. [Stack.csv](Stack.csv) gives all 50 connections. Fit male headers on the front of the Core and sockets on the back of the Panel. Check pin 1, mirrored mating faces, height and lateral offset with physical parts.

| Connection | Allocation |
|---|---|
| J1 ↔ J101, 2 × 13 | Logic power, REF3, LCD, encoder, address, LEDs and pot/key mux returns. Pin 16 now goes to ground. |
| J2 ↔ J102, 2 × 12 | Odd 1–7 raw TRIG, 9–15 protected OUT, 17–23 filtered CV. All even pins are ground. |
| J3, keyed 2 × 5 | Red stripe pins 1–2 −12 V, 3–8 GND, 9–10 +12 V. Mark −12 V / pin 1 outside the installed shroud and cable exit on the connector side. |
| J103, 1 × 8 | VCC, GND, DIN, CLK, CS, DC, RST, BL in order. Make the lead by signal name for [Waveshare 22224](https://www.waveshare.com/wiki/1.47inch_LCD_Module). Both VCC and BL use 3V3. |

| [Pico 2](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) GPIO | S6.1 assignment |
|---|---|
| 0–3, 4–7 | Active-low trigger receivers, then four active-high amber LEDs |
| 8, 9, 10, 11, 28 | SPI1 display DC, CS, SCK, DIN, reset |
| 12, 13, 15 | EDIT A, B and push |
| 14, 17 | SPI0 ADC and DAC selects, both active low |
| 16, 18, 19 | SPI0 RX, SCK, TX in mode 1 |
| 20–22 | Mux S0, S1, S2 with S0 least significant |
| 26, 27 | ADC0 reads RATE then LEVEL. ADC1 reads SHAPE then four independent key and plug ladders. |

U101 and U102 are [74HC4051D](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf) switches. Addresses 0–3 select RATE and SHAPE, 4–7 select LEVEL and keys. The Pico’s 12-bit ADC handles pots and contact ladders. The external ADC handles CV. Each TRIG has a separate MMBT3904 receiver. A positive pulse causes a falling GPIO edge. Only firmware connects channel events. OUT normals remain open.

## Power and placement

- **Rack and USB.** D1 and D2 protect both rack rails. Fit both SS14 parts. D1 has its band toward +12A, D2 toward the incoming negative rail. C4 positive goes to ground. U1 [R-78E5.0-0.5](https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf) supplies REG5. D3 feeds VSYS with its band toward the Pico. Leave VBUS open. U2 [LM4040A30](https://www.ti.com/lit/ds/symlink/lm4040.pdf) and R1 support a separate 3.000 V pot and Pico ADC reference. Both external converters use internal references.
- **Output headroom.** U3 [TEC 2-1213WI](https://www.tracopower.com/products/tec2wi.pdf) generates +15 V from +12A. Tie pins 1 and 7 to the same ground, leave remote and unused pins open. R2 and C11 filter V15 for U10 AVDD and U11 V+. A +10 V output into 50 kΩ needs about +10.2 V at the amplifier. The extra supply provides margin at low rack voltages. The negative analogue rail is −12A.
- **Converter logic.** Cascaded [TPS7B69-Q1](https://www.ti.com/lit/ds/symlink/tps7b69-q1.pdf) regulators supply VA5 and VIO3 from rack power. Tabs and pins 2 are grounded. R3 gives VA5 a 10 kΩ path to ground for U9’s unpowered input protection condition. R4 bleeds VIO3. A [TLV803E](https://www.ti.com/lit/ds/symlink/tlv803e.pdf) holds both converters in reset during VIO3 startup. Its 2.93 V threshold and nominal 200 ms delay monitor only VIO3. Check both analogue rails separately.
- **Partial power.** U7 [74LVC125APW](https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf) sends clock, data and selects into the rack-powered domain. U8 [SN74LVC1G125](https://www.ti.com/product/SN74LVC1G125) returns shared SDO to the Pico. Retain parts with partial-power-down protection. USB alone powers the Pico and panel. Measure backfeed, start order and reset glitches before trusting any live patch. There is no independent output mute.
- **Power budget.** With 250 mA reserved on REG5, 31 mA on VA5 including VIO3, 14 mA on V15 and 50 kΩ loads, the [calculation](Operating-points.txt) estimates 214 mA at +10.8 V and 13.6 mA on the negative rail. Assumed efficiencies are 80% for U1 and 70% for U3. U4 pass loss reaches 0.259 W under the stated high-rail assumptions. Establish real inrush, ripple and thermal limits. An opposing output could dissipate about 0.85 W in a series resistor under the stated voltage assumptions. Use the specified 2 W parts and evaluate derating, driver dissipation and simultaneous faults.

### Bypass placement by supply pin

| Part and pins | Local capacitors |
|---|---|
| D1 and D2 protected sides | C1/C2 positive rail, C3/C4 negative rail |
| U1 pins 1, 3 and A1 pins 39, 36 | C5, C6, C7 after D3, C8 |
| U3 pins 2, 6 and V15 after R2 | C9, C10, C11 |
| U4 pins 1, 3 and U5 pins 1, 3 | C12, C13, C14, C15 |
| U6 pin 3, U7 pin 14, U8 pin 5 | C16, C17, C18 |
| U9 supply/return pairs 9/8, 30/31, 34/33 | C23/C24, C25/C26, C27/C28 |
| U9 REFIO 5/6 and REFCAP 7/6 | C29, C30/C31 |
| U10 pins 28, 27, 30, 15 | C32/C33, C34/C35, C36/C37, C38/C39 |
| U10 REFIO 26/25 | C40 |
| U11 pins 4, 11 | C49/C50, C51/C52 |
| U101 and U102 pin 16, J103 pin 1 | C113, C114, C115/C116 |
| U103 and U104 pin 4, U105 pin 5 | C121, C122, C123 |

Check effective capacitance under bias and temperature against the BOM. Place each bypass close to its pin and return on a continuous ground plane. Keep U3 and display clock returns away from REF3, AIN and feedback nodes. Start with supply trunks at least 0.50 mm wide and document narrow escapes. Ground U10 pad 33. Check the stencil, keep exposed holes out of solderable pads and inspect filled returns after DRC. Dry-fit the Alpha T18 singles, jack barrel clearances, encoder, keys, LCD, cable exit, Pico USB access and converter heights before fixing the stack.

## Bring-up order

1. **Power off.** Inspect polarity, the ground pad, normal contacts and connector faces. Check rails for shorts. Start with no Pico, panel, USB or patch leads. Use current-limited supplies. Reference TP7 and measure TP8/9 protected rails, TP10 REG5, TP11 V15, TP12 VA5, TP13 VIO3 and TP14 VSYS. Scope TP1 reset and TP6 DAC fault. Stop on abnormal current or missing rails.
2. **Controls.** Power down before fitting the Pico or mating the panel. Verify TP101 ground, TP102 3V3 and TP103 REF3. Inspect the cable before fitting the screen. Check TP104 S2, TP109/110 mux returns, TP111 KEY1 and TP112 LCD select. Inspect crosstalk at full backlight and during display transfers.
3. **Known voltages.** Follow the [bench procedure](bench/README.md). Check TP15–18 at the DAC and compare with the four jacks into a meter, 100 kΩ and 50 kΩ. Start in IDLE. Confirm the alternating ranges before any loopback. Apply known CV one input at a time. Compare TP105–108 halfway through the filter against TP2–5 at U9. Measure grounded noise, gain, cross-channel leakage and both ranges on every channel.
4. **Dynamic tests.** Scope 110 Hz and 1,024 Hz sines, a full step and recovery into representative capacitive loads. Check frame timing, ADC channel order, trigger routing and chords. Characterise cold start, rail loss, USB-only operation, unpowered inputs and current-limited fault recovery on a fixture before connecting other modules. Add rail supervision or muting if the output excursion requires it.

## Reproduce

Use KiCad 10 and its standard footprint libraries. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR if needed. The PDF exporter uses Python 3 and pypdf. The optional model check requires ngspice and the original [TI SBOMA34 archive](https://www.ti.com/lit/zip/sboma34), supplied separately by TI. The offline monitor builder uses Clang and wasm-ld. Run these commands from this directory. The packager bundles the checked-in screen preview and UF2. Rebuild the [Pico firmware](bench/README.md#build-and-test) and refresh these artifacts after code changes.

```sh
python3 verify.py
python3 operating_points.py
python3 operating_points.py --ti-model /path/to/sboma34.zip
python3 export_pdf.py
dest=$(mktemp -d)
python3 generate.py "$dest"
python3 bench/preview.py
python3 package.py
```

[generate.py](generate.py) creates fresh project directories and refuses to replace existing ones. [verify.py](verify.py) checks the saved native projects, runs ERC, compares symbol and footprint pad numbers and checks every netlist pin against a separate connection map. It refreshes the BOM and stack table. The reviewed projects have 257 board parts, 40 test pads, one external LCD assembly, 891 checked pins and 50 matched stack contacts. Both projects passed ERC with zero errors and warnings. These checks cover connectivity. Board routing, final part selection and physical tests remain outstanding.
