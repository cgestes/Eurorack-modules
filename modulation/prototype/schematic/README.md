# Rastouille S5.1 · schematic review

[Open the 12-sheet schematic](output/pdf/Rastouille-S5.1.pdf) · [Core](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [BOM](BOM.csv) · [Stack pinout](Stack.csv) · [O_C and Phazerville](Ornament-and-Crime.md)

This is the four-channel S5 instrument, nominally 16 HP. The S5.1 electrical design uses a non-wireless Raspberry Pi Pico 2, three pots per channel, four channel buttons, one EDIT encoder, a 1.47 inch display and 12 patch jacks. These are native KiCad projects for review. PCB layout, component sourcing, mechanical fit, safety and physical operation remain unverified. No fabrication data is included.

## Reading the drawings

| PDF pages | Project | Contents |
|---|---|---|
| 1–6 | Rastouille-Core | Board interface, protected rack supply and reference, Pico and two DACs, output amplifiers, trigger receivers, bench points |
| 7–12 | Rastouille-Panel | Board interface, pots and ADC muxes, keys and LCD, CV receivers, jack normals, bench points |

Both index sheets link to their five child sheets. Use [KiCad 10](https://www.kicad.org/) with its standard footprint libraries. The project-local symbol tables and the two panel footprints travel with the projects. The schematic BOM counts 166 board parts and lists the display and lead as a separate assembly. The 24 probe pads require exposed copper only. BOM entries describe electrical requirements and candidate packages. Verify actual purchasing codes, ratings, cable lengths and mounting hardware before procurement.

## Board interface

The core faces the rack. The panel PCB carries the user controls, display header and the TLV9064 input amplifiers so conditioned CV stays close to the analogue switches. The core carries the high-voltage rails and all four output drivers.

- **J1 ↔ J101** is a 2 × 13 mezzanine link. It carries 3V3, REF3, LCD and encoder signals, PWM, the mux address and key return, ADC_A and ADC_B. Keep the ADC pair away from SPI and PWM. Use the quiet ground returns beside the ADC and reference pins.
- **J2 ↔ J102** is a 2 × 8 link. Each odd pin is a trigger input or protected CV output. Even pins are ground. J121 normal goes to ground. Each later TRIG normal goes to the preceding raw tip. Inserting a plug interrupts only that part of the chain. All CV normals go to ground. Output normals stay open.
- Put male pin headers on the front of the core and sockets on the rear of the panel. Match pin 1 at each end. The two sizes distinguish the links but cannot prevent reversal or a one-row offset. Verify mating faces on a full-size mockup. Mounting height, USB access, cable egress and clearances between the Pico, display and through-hole parts are open.
- **J3** is the core rack connector. Mark the red stripe and −12 V at pins 1 and 2. Pins 3–8 are ground. Pins 9 and 10 take +12 V. D1 and D2 protect both rails. D3 isolates the 5 V converter from the Pico’s USB-fed VSYS. Inspect diode bands and the negative-rail electrolytic before power.
- **J103** is a board-side 2.54 mm breakout. Build a lead to the [Waveshare 22224 display](https://www.waveshare.com/wiki/1.47inch_LCD_Module) by signal name. J103 pins 1 through 8 are VCC, GND, DIN, CLK, CS, DC, RST and BL. Verify cable and breakout continuity before connecting. The selected display runs at 3.3 V with BL tied high.

## Signal path and sources

| Function | Electrical decision | Reference |
|---|---|---|
| Rack power | SS14 series diodes, R-78E5.0-0.5 converter and a second supply path to VSYS via D3. Leave VBUS open. | [SS14](https://www.vishay.com/docs/88746/ss12.pdf), [RECOM R-78E](https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf), [Pico 2 §5](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) |
| Reference | U2 shunts REF3 to 3.0 V. The additional 330 Ω feed gives margin for twelve tracks and two divider loads. Pin 3 of the DBZ device joins its anode. Check reference ripple and shunt stability. | [LM4040A30](https://www.ti.com/lit/ds/symlink/lm4040.pdf) |
| CV conditioning | U104 uses 100 kΩ input, 27 kΩ feedback and 2.2 nF. The nominal map is 1.50 V − 0.27 × Vin. A 100 Ω resistor isolates each output from the mux. | [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) |
| Scanning | U101 reads RATE then LEVEL. U102 reads SHAPE then CV. U103 reads four active-low keys on addresses 0–3. Tie the other key channels low. All three share GP20–22. | [Nexperia 74HC4051D](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf) |
| Trigger conditioning | 100 kΩ input and base return, reverse 1N4148W clamp, MMBT3904 and 10 kΩ collector pull-up. A positive trigger makes a falling edge. The threshold is device-dependent. | [MMBT3904](https://www.onsemi.com/download/data-sheet/pdf/mmbt3904lt1-d.pdf), [1N4148W](https://www.diodes.com/part/view/1N4148W) |
| Conversion | GP17 selects OUT1/2 and GP16 selects OUT3/4. Both MCP4822s use SPI0, unity gain and LDAC low. They update sequentially. The screen uses SPI1. | [MCP4822](https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf) |
| Output | U5 uses 60.4 kΩ feedback and 10 kΩ input around a 0.8746 V bias. The 1 kΩ fault resistor follows the feedback tap. At 13.2 V across 990 Ω, the ground-short dissipation bound is 0.176 W. Specify at least 0.5 W and check the chosen part’s actual derating. Opposing external outputs require separate fault testing. | [OPA1679](https://www.ti.com/lit/ds/symlink/opa1679.pdf) |
| Controls | 12 Alpha B100k T18 singles, EC11E push encoder, 6 mm momentary keys and PJ301M12 switched jacks. | [EC11E15244B2](https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/), [Thonkiconn](https://www.thonk.co.uk/shop/thonkiconn/) |

## First bench tests

1. **Check the stack unpowered.** Verify normal contacts, the rails and each connector orientation. Check resistance to ground and that there is no bypass across the series diodes. Start with current-limited supplies, no patch cables and no USB. Fit a socket for the Pico if using the staged bring-up on sheet 6.
2. **Check power in stages.** Measure TP2–5 with the Pico and front board absent. Remove power before fitting each board. Check TP6–8 with the Pico present and repeat with the panel attached. Record 3V3 loading, shunt current, ripple, regulator temperature and panel startup. The LCD and LEDs load 3V3, never REF3.
3. **Prove one CV path.** With a common meter return, apply −5, 0 and +5 V to CV1 and measure TP105. Expect 2.85, 1.50 and 0.15 V. Repeat across all channels. Check unpowered patch injection, overload recovery, leakage, channel interaction and ADC headroom at the extremes. This design relies on high series input resistance and the amplifier’s input protection. Its behaviour with real patch faults still needs testing.
4. **Exercise the muxes.** Probe TP109–111 with a scope. Alternate full-scale inputs. Check the first retained ADC sample after the 8 µs delay and dummy conversion. The 100 nF wiper reservoirs introduce up to about 2.5 ms of RC time constant at mid-travel. Check REF3 when multiple controls move. The CV input pole is about 2.68 kHz with 1 kS/s scan rate. Expect aliasing with fast sources. Treat these as modulation inputs.
5. **Check output timing and range.** Force fixed codes in a bench build or use the centre LEVEL position for zero. Measure TP9–12 and the jacks with a high-impedance meter and 100 kΩ loads. Record zero and slope in the firmware calibration array. Scope jack behaviour during plug-in, reset, USB-only operation, power loss and unequal rail startup. There is no hardware mute. Check the unpowered OPA1679 for backfeed before permitting standalone USB use with patches.
6. **Stress the complete module.** Confirm trigger threshold, chatter and minimum pulse width with four normalled receivers, then test encoder direction and contact bounce. Check GPIO edge timing, DAC jitter, dropped display frames, thermal limits, crosstalk and current on both rails with the screen active. Compare against LCD writes disabled. Verify the panel assembly and full finger access with patch cables before routing.

## What was checked

Default KiCad ERC and the independent [pin audit](verify.py) cover both native netlists, including supply polarity, pin numbers, jack normals, feedback connections, local bypass nets, all 42 mating contacts and all 24 test pads. The audit compares assigned footprint pad numbers with the exported symbol pins. It cannot verify the actual manufactured parts, mounting orientation or bypass placement.

[DC-check.txt](DC-check.txt) summarizes a sweep of every ideal DAC code, three CV input points, a generic transistor sweep and a reference-loading sensitivity calculation. These are simulations and calculations. The op-amp models omit device dynamics. The DC model assumes a regulated shunt. It cannot establish startup, protection, stability, reference accuracy or pitch tracking. The output drops by about 1% into 100 kΩ. See [the O_C comparison](Ornament-and-Crime.md) for the alternative of sensing after the protection resistor.

## Reproduce

From the directory containing this file, use KiCad 10 with its symbols and footprint libraries, Python 3 and ngspice. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR if the tools live elsewhere. PDF assembly additionally uses pypdf.

```sh
python3 verify.py
python3 operating_points.py
python3 export_pdf.py
dest=$(mktemp -d)
python3 generate.py "$dest"
```

Open the native projects directly to edit them. The generator writes to a new directory so it cannot overwrite an existing project. It uses the repository’s mixer schematic drawing helpers and shared panel parts. The downloadable archive also includes those dependencies in support/. Review manual KiCad edits before replacing a generated project.
