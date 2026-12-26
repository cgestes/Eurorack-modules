# Mini Rastouille D9.0

**8 HP, two channels, nine jacks.** The electrical projects have schematics and first placements. Both are entirely unrouted. The third project is a trial face. These are engineering files for review. Do not send them to a factory.

| KiCad 10 project | Scope |
| --- | --- |
| [Core](CAD/Mini-D9-Core/Mini-D9-Core.kicad_pro) | Pico 2, power, converters, fast edge detection and protected outputs |
| [Panel](CAD/Mini-D9-Panel/Mini-D9-Panel.kicad_pro) | Six pots, two lit keys, encoder, LCD harness, patch bay and plug detection |
| [Face](CAD/Mini-D9-Face/Mini-D9-Face.kicad_pro) | [Trial cutouts and lettering](CAD/Face.svg) and [axes](CAD/Axes.csv) in mm from the top left |

[Checks](CAD/Checks.txt) · [Component list](CAD/BOM.csv) · [Interconnect](CAD/Stack.csv) · [Supply pin distances](CAD/Bypasses.csv)

The CAD uses the selected geometry in the [playable study](../Mini-Rastouille.html). The core circuits derive from Rastouille S7.5. The drawing generator uses the repository's shared schematic tools. A D9 board cannot mate with the full-sized Rastouille or its expanders.

## Signal paths

- TRIG 1 and 2 have independent inverting transistor receivers. A local patched TRIG takes priority over CLK. With CLK empty, use TRIG 1 as the source for an empty TRIG 2. Internal rise and fall links are available to the voice engine. The priority rules still need target firmware.
- CV 1, CV 2 and CLK each have a normal-contact detector, an input filter and an ADA4096-4 follower. The follower feeds both a TLV9034 fast detector and a separate ADC filter. Ignore all three when their respective jacks are empty. Baseline the digital state after plug detection settles.
- The [ADS8684A](https://www.ti.com/lit/ds/symlink/ads8684a.pdf) uses channels 0, 1 and 2 for CV 1, CV 2 and CLK. Channel 3 and AUX are grounded. The schematic's AIN1 through AIN3 net labels count from one. The [DAC81402](https://www.ti.com/lit/ds/symlink/dac81402.pdf) outputs are pins 8 and 17 with local positive sense at 6 and 19. The OPA4197 stages sense after their respective series resistors. Keep the two 1 kΩ 2 W analogue parts separate from the 1 kΩ 0.5 W EOR parts in the BOM. Both ratings carry over from S7.5 pending fault and thermal tests.
- J2 pairs one ground with each signal. Two separate 74HC595 bits feed protected SN74LV4T125 gate channels. The two unused buffer channels are disabled. EOR should pulse when the associated rise finishes, including inverted envelopes. No dedicated reset jack, I²C expansion or X harness is fitted.
- The [BOM](CAD/BOM.csv) groups schematic value, board, footprint and references. It excludes test points, external mechanical items, the display assembly, cable, additional socket hardware and labour. No sourcing sign-off or complete price is implied.

## Firmware interface to implement

| Pico 2 GP | Role |
| --- | --- |
| 0, 1 | TRIG 1, 2 falling edges |
| 2, 3, 27 | CV 1, CV 2 and CLK rising edges. Use digital mode for GP27 |
| 4, 5 | U106 shift clock and active-low U12 output enable |
| 6, 7 | Common load/latch and panel serial data |
| 8–11, 28 | LCD D/C, CS, clock, data and reset |
| 12, 13, 15 | EDIT A, B and press |
| 14, 17 | ADC and DAC chip selects |
| 16, 18, 19 | SPI0 RX, clock and TX |
| 20–22, 26 | Multiplexer address and ADC0 |

Drive GP5 high while starting. Keep both converter selects high for a 595 update. Shift the LED and gate byte last, MSB first, with data stable before each rising edge. Pulse GP6 low then high, and only enable the outputs after latching zeros. Bits 0 and 1 drive LEDs, bits 4 and 5 drive EOR. Never latch converter traffic into the outputs. Read U106 bit 7 before the first GP4 rising edge. Bits 0–6 read TRIG 1, TRIG 2, CV 1, CV 2, CLK, KEY 1, KEY 2, all active low. Bit 7 is high. Scan RATE 1–2, SHAPE 1–2 and LEVEL 1–2 in slots 0–5, followed by two grounded slots. Calibrate each LEVEL detent separately.

D9 saves the S7.5 input shift chain and toggle latches by using dedicated GPIO interrupts. Validate simultaneous edges, timing jitter and minimum pulse widths during display refresh. No S7.5 timing figures are assumed for D9. The offline voice preview has a shared simulated pulse and no insertion sensing.

## Mechanical checks before routing

1. Print the [D9 fit sheet](../output/pdf/Mini-Rastouille-D9-fit.pdf) at 100%. The face measures 40.34 × 128.50 mm. The 39.74 × 110 mm boards sit 0.30 mm inboard and 9.25 mm down. Try 9.2 mm and 10 mm plugs in the outer columns with a module on each side. Verify the four rail positions against threaded rails.
2. Trial-fit the [Alpha RV09AF-40](https://www.thonk.co.uk/wp-content/uploads/2026/05/Alpha-Thonk-SP26010054-RV09AF-40-25K-B100K-0C85.pdf#page=2) with terminals down. Its 10.6 mm bracket spacing differs from the four T18 pots. The two trial routed windows per trim are 1.90 × 2.20 mm. Verify tool radius, retained edge material, spring-tab engagement and assembly strength on a coupon. Check all cutout sizes, the encoder travel and the keycap variant.
3. J101 and J103 project below the display. Mock up insulation, trimmed solder tails, the LCD carrier mounting and a low-profile cable exit. Confirm connector seating height and orientation on the two straight 2.54 mm stack links.
4. Use **non-wireless Pico 2** on a pair of raised 1×20 sockets with the USB end down. Install and trim J2 before fitting the Pico. The two socket courtyards cover the rows. The larger drawing outline covers the module over low components, including U9. Verify underside height over U9 and J2, USB access and rack ribbon exit. The bare layout does not establish Z clearance or case depth.

## Placement results

KiCad 10.0.5 reported zero errors and warnings on the two schematics and zero geometry or parity violations on the first placements. All 439 Core and 233 Panel airwires remain. The Face has no DRC findings. The reported distances from U9 pins 9, 30 and 34 to the corresponding small capacitors are 1.99, 1.99 and 2.01 mm. Rework U1 and U3 first, where C6 and C9 are 7.28 and 7.11 mm from their pins. Confirm the full supply and ground loops after routing.

## Layout and release status

- [x] Captured dual-rail protection, the two connector pairs and all nine patch paths. Checked exported netlists, including every stack contact and its PCB position. Checked placement with full KiCad DRC reports and schematic parity. The unconnected lists are intentionally retained in the build output.
- [x] Planned one-sided SMD placement on the rear of each board with hand-fit through-hole hardware. Small passives default to 0402. Larger parts retain value, dielectric, voltage or power headroom. The proposed order is one combined panel for the electrical boards.
- [ ] Select orderable parts, verify stock, connector heights, coupon fit, ADC reference regulation and accessible test points on the assembled stack. Panel probes are for separated-board checkout. Recheck the jack ratings, output enable sequence, hot-plug transitions and all power combinations on the bench.
- [ ] Optimise bypass groups and output feedback before routing. The [bypass table](CAD/Bypasses.csv) measures selected matching pad centres. It excludes trace length, ground-via distance, loop area and bulk capacitors. Review the placement, freeze one schematic revision, then route with continuous return paths. Apply the repository's via rules and independent checks.
- [ ] Run the complete [design checklist](../../../DESIGN-CHECKLIST.md) and [PCB rules](../../../PCB-DESIGN.md), including final ERC, routed DRC, parity, mechanical and independent electrical review, real measurements and sourcing. No manufacturing outputs have been prepared.

## Rebuild

From this directory, run `./build.sh /tmp/mini-d9-new` with a fresh destination. The script requires KiCad 10 and its Python bindings. Set `KICAD_CLI`, `KP` and `KICAD10_FOOTPRINT_DIR` if the installation is outside the standard macOS bundle. The repository provides `mixers/shared/tools`, `hardware/Panel.pretty` and `NLC/scripts/via_rules.py`. The output contains three projects, the CSVs, the face plot and the check summary. Inspect `work` for the raw ERC, DRC, XML and placement reports. The script refuses an existing output directory.
