# Mini Rastouille · 8 HP patch options

[Play the two versions](Mini-Rastouille.html) · [Compare panels](output/images/Mini-Rastouille-8HP.png) · [All jacks patched](output/images/Mini-Rastouille-patched.png)

**Nine jacks preserve direct access to both LEVEL trims.** The tenth jack buys a dedicated RST input and places each EOR directly in its channel column. The S7.5 main module has the same four patch points per channel plus CLK and RST across four channels in 16 HP. Its existing CAD and bench work make it the more developed design. The selected [D9X.1 Duo](../Mini-Rastouille-X/README.md) has captured schematics and unrouted placement. The ten-jack version remains a panel study.

| 8 HP Duo | Original six | Nine | Ten |
| --- | ---: | ---: | ---: |
| Shared inputs | — | CLK | CLK, RST |
| Separate EOR outputs | 0 | 2 | 2 |
| LEVEL | 2 trims | 2 trims | EDIT |
| Jack bodies | £2.28 | £3.42 | £3.80 |
| Priced subset, dual DAC | £53.68 | £54.82 | £53.30 |
| Per channel | £26.84 | £27.41 | £26.65 |

These are arithmetic comparisons using the same 23 Dec 2026 component prices below. The £1.52 reduction from nine to ten only accounts for removing two £0.95 trimmers and adding one £0.38 jack. RST needs input conditioning, detection and two more inter-board contacts. The missing parts could reverse the saving. No complete build cost is available.

## What the extra jacks require

The expanded Duo studies use [S7.5](../Rastouille/hardware/README.md) as a reference. The following trade-offs predate the selected [D9X.1 design](../Mini-Rastouille-X/README.md), which uses direct GPIO edge detection. See its [stack map](hardware/CAD/Stack.csv) for the current contacts.

- Keep two independent EOR bits and two key LEDs on the 74HC595. Use two SN74LV4T125 channels with separate protected outputs as on S7.5. Verify quiet startup, pulse width and fault ratings. This adds two digital signals without requiring another precision DAC.
- With the S7.5 dual-purpose approach, CV 1, CV 2 and CLK occupy three analogue inputs. RST takes the fourth on the ten-jack Duo. The four-channel ADC still fits the channel count. Keeping fast edge capture requires the separate detector and memory path too. The two dedicated TRIG receivers remain independent.
- Sensing insertion on every input takes five or six detection channels, up from four. Budget two quad plug comparators. Two keys bring the panel scan to seven or eight bits, within a single eight-bit shifter. That count excludes the separate edge capture logic. Four or six pots fit one eight-way mux.
- J102 grows from 2×6 to 2×9 or 2×10 with one ground partner per jack. The fit check reserves its outline. Both variants still need a pin map, rear board, measured stack, routing and timing tests.

## Original six-jack Duo and twelve-jack Trio

The remaining comparison covers the original designs under **Study**. Both omit the shared clock and reset jacks. Only the original Duo omits EOR. [Small LEVEL](output/images/Mini-Rastouille-trim.png) · [LEVEL on EDIT](output/images/Mini-Rastouille-edit.png)

## What changes the cost

The numbers below compare one prototype at UK list prices, in GBP before VAT and postage, without volume breaks. Each subtotal includes only the external CV ADC, DAC, pots, caps and jack bodies. They exclude the Pico 2, LCD, encoder, lit buttons, jack nuts, power, protection, op amps, logic, passives, headers, PCBs, assembly and test. Use the differences to choose a direction. A full factory estimate needs a Mini BOM, sourcing check and panelisation.

| Item | Duo, 8 HP | Trio, 12 HP |
| --- | ---: | ---: |
| [ADS8684AIDBT](https://www.digikey.co.uk/en/products/detail/texas-instruments/ADS8684AIDBT/5417854) | £15.98 | £15.98 |
| [DAC81402 / DAC81404](https://www.mouser.co.uk/en/c/semiconductors/data-converter-ics/digital-to-analog-converters-dac/?interface+type=SPI&number+of+channels=4+Channel&resolution=16+bit) | £24.24 | £35.31 |
| RATE and SHAPE, £2.32 per control | £9.28 | £13.92 |
| LEVEL, [bare B100K centre detent](https://www.thonk.co.uk/shop/alpha-tall-trimmers/) at £0.95 | £1.90 | £2.85 |
| [WQP518MA](https://www.thonk.co.uk/shop/thonkiconn/) at £0.38, 6 or 12 jacks | £2.28 | £4.56 |
| **Priced subset** | **£53.68** | **£72.62** |
| Per channel for that subset | £26.84 | £24.21 |

The £18.94 difference splits into £11.07 for the DAC, £5.59 for a third set of controls and £2.28 for six additional jacks. Half the additional jacks are EOR. A Trio with the same three jacks per channel as the Duo would save £1.14 in jack bodies plus the unpriced gate driver, its three clamp and resistor pairs and six inter-board contacts. Keeping the quad DAC on both changes the Duo subtotal to £64.75 and the gap to £7.87. The DAC saving at Mouser's ten-piece break was £9.53 each (£28.91 vs £19.38).

## LEVEL trade-offs

| Per-channel approach | Cost per LEVEL | Duo subtotal | Trio subtotal | Nearest pot to 9.2 mm plug, Duo / Trio |
| --- | ---: | ---: | ---: | ---: |
| Standard T18 with cap | £2.32 | £56.42 | £76.73 | 4.14 / 3.65 mm |
| Same pot with Micro cap | £2.44 | £56.66 | £77.09 | 5.29 / 4.80 mm |
| Bare 6 mm centre-detent shaft | £0.95 | £53.68 | £72.62 | 7.38 / 6.95 mm |
| Existing EDIT encoder | £0.00 | £51.78 | £69.77 | 11.75 / 13.38 mm to SHAPE |

- **Standard and Micro.** [Alpha B100K](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) costs £1.69. The [9.85 mm Stubby](https://www.thonk.co.uk/shop/stubby-knobs-t18/) costs £0.63 and is modelled conservatively at 10 mm. The [7.7 mm Micro](https://www.thonk.co.uk/shop/micro-knobs/) costs £0.75. Swapping the cap adds 1.15 mm clearance at the same centres. Both use the same T18 PCB and panel geometry.
- **Bare trimmer.** Use the marked 6 mm plastic shaft as the knob. This is a proposed exception to the standard T18 parts to preserve direct access and lower cost. The [RV09AF-40 drawing](https://www.thonk.co.uk/wp-content/uploads/2026/05/Alpha-Thonk-SP26010054-RV09AF-40-25K-B100K-0C85.pdf#page=2) shows 280° travel, a fixed pointer, a 7 mm terminal offset and different tabs. It needs its own footprint, panel hole and stack check. The specified 1.8 × 2.1 mm rectangular mounting holes need a fabrication solution before layout. Check solderability and the board's mechanical support without threaded LEVEL bushings. Calibrate centre per unit. The specified linear midpoint spans 40–60% of travel electrically, so the existing narrow zero zone alone cannot guarantee silence at the click.
- **EDIT.** The preview uses a selected-channel turn for signed level. Push once for the usual shape parameter. Keep levels visible on the LCD. Define recall and startup behaviour before firmware implementation. This saves only £1.90 / £2.85 over the trimmers. Its main benefit is board area.

The trimmers move up by 1.25 mm on the Duo and 1.30 mm on the Trio for terminal clearance. The Trio socket centres also move up from 62 to 55 mm. The smallest jack-to-jack clearance on the Trio stays **1.00 mm** with physical LEVEL knobs. With LEVEL on EDIT, the Trio jack pitch grows to 13.45 mm, leaving 4.25 mm. On the Duo, EDIT allows two aligned channel strips and moves J101 clear of the LCD to y = 83.5 mm. Check bending of the stack with both connectors now near each other. These are nominal 2D results from [check_panel.py](check_panel.py), before physical grip, height and component checks.

## Schematic choices

The original Duo and Trio estimates below used the four-channel S7.1 BOM, stack and bench code. These were panel concepts. For current hardware, see the [D9X.1 Duo](../Mini-Rastouille-X/README.md) and [four-channel S7.5](../Rastouille/hardware/README.md).

| Block | Duo | Trio |
| --- | --- | --- |
| CV inputs | 2 channels | 3 channels |
| TRIG receivers | 2 | 3 |
| Plug detection, CV plus TRIG | 4 comparators in one TLV7044 | 6 comparators in two TLV7044s |
| Plug bits plus keys | 6 bits, one 74HC165 | 9 bits, two 74HC165s or one plus GP3 |
| Control scan with LEVEL | 6 pots, one 74HC4051 | 9 pots, one 74HC4051 plus one direct ADC input or retain the S7 pair |
| Control scan without LEVEL | 4 pots, one 74HC4051 | 6 pots, one 74HC4051 |
| External EOR | Internal links only | 74HC595 for lights and gates, SN74LV4T125 plus three protected 5 V outputs |
| Signal header with ground partners | 2 × 6 | 2 × 12 |
| Available area per 110 mm PCB | 39.74 × 110 mm | 60.06 × 110 mm |

**The dedicated CV ADC does not scan knobs.** S7.1 uses the Pico's GP26/27 ADC pins for pot scan, with a 100 nF wiper capacitor per pot. Both proposed Minis omit the global CLK and RST inputs, so the [four-channel ADS8684A](https://www.ti.com/product/ADS8684A) can handle either. Keep the 16-bit signal paths, protected outputs, supply margins and bipolar power protection. Verify the changed ADC sequence and programmed ranges.

**Duo.** U12 currently drives LEDs as well as EOR. With triggers 3 and 4 gone, GP2 and GP3 can be evaluated for the two key LEDs, retaining current limiting and checking drive and startup behaviour. That would retire the 74HC595 along with the external EOR circuitry. Retain the 74HC165 load pulse and clock even if the output shift disappears. S7.1 shares the latch and clocks the input shifter via mux address S0. Recheck settling and scan timing. Removing two LEVEL pots saves two wiper capacitors and ten through-hole joints on the original T18 layout. One mux is still sufficient either way.

**Trio.** GP3 can read a ninth digital input through a spare control-header position. GP27 can read the ninth pot directly while GP26 scans eight. Recheck settling, headroom and noise on that direct path. Two identical S7 muxes and cascaded 74HC165s remain a lower-change option. The Trio has about 51% more PCB area per board. Its extra channel includes an input filter, trigger receiver, output feedback network and calibration. The 8 HP Duo can still be harder to route.

**Converter change.** The [dual DAC pin table](https://www.ti.com/lit/ds/symlink/dac81402.pdf#page=3) places A/B at 8/17, where the [quad DAC](https://www.ti.com/lit/ds/symlink/dac81404.pdf#page=3) places B/C. Pins 1–4 and 21–24 are NC on the dual. Map the active sense and compensation pins correctly and review the register masks, power-down, ranges, zero codes and simultaneous update. The dual retains the 32-pin package and the power circuitry still needs space. There is no assumption of a drop-in firmware swap.
