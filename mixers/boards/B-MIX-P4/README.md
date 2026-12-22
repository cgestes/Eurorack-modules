# B:MIX A2.9 / P4 · Economic assembly

P4 reroutes both boards for the same 10 HP [panel](../B-MIX/B-MIX-P1.svg), [stack pinout](Core/Stack.csv) and A2.9 circuit. It keeps **520 factory placements, 19 manual SMT parts and 37 through-hole parts** per mixer. This is a prototype layout. Channel separation, overload recovery, noise and thermal performance still need measurements on hardware.

## Factory files

Use two separate jobs. Upload the Gerber ZIP in each row with the matching BOM and placement file. The editable KiCad projects include ordinary paste layers on the hand-fitted parts. Use the filtered stencils in the ZIPs.

| Job | Gerbers and drills | Factory side | Placements | BOM | CPL | Assembly drawing |
|---|---|---|---:|---|---|---|
| Two-layer Face | [Face-P4-Gerbers.zip](Orders/Face/Face-P4-Gerbers.zip) | Bottom | 136 | [BOM](Orders/Face/Economic/BOM.csv) | [CPL](Orders/Face/Economic/CPL.csv) | [Face](Face/Face-assembly.svg) |
| Four-layer Engine | [Engine-P4-Gerbers.zip](Orders/Engine/Engine-P4-Gerbers.zip) | Top | 384 | [BOM](Orders/Engine/Economic/BOM.csv) | [CPL](Orders/Engine/Economic/CPL.csv) | [Engine](Engine/Engine-assembly.svg) |

Both carriers measure 81.73 × 110 mm with rails and 49.73 × 110 mm after removal. The intended order uses one design per carrier, 1.6 mm green FR4 and single-sided Economic assembly. The [catalog snapshot](Catalog.csv) and [fee estimate](Cost.csv) use the P3 parts list. Reconfirm stock, pricing, stackup and carrier acceptance with the supplier. No order has been placed.

![Fully fitted P4 boards viewed from the two assembly sides and the rear](Preview.png)

Check the supplier preview against both assembly drawings. The CPL origin is the lower-left carrier corner in top view. Inspect bottom-layer mirroring, rotation offsets, IC pin 1, diode orientation, regulator tab and polarized capacitors. C712 positive goes to +12A and C715 positive to ground. Verify that neither the 16 LEDs nor the three SSI2164s appear in the factory placement or stencil.

## What changed from P3

![Three P4 copper close-ups around U301, U704 and U709](Routing.png)

| KiCad track measurement | P3 | P4 |
|---|---:|---:|
| Face length / vias | 2,577.57 mm / 129 | 2,581.77 mm / 134 |
| Engine length / vias | 6,370.42 mm / 540 | 6,058.21 mm / 480 |
| U301 pin 2 net | 15.01 mm / 3 vias | 5.28 mm / 0 vias |
| U101 pin 13 net | 24.68 mm / 3 vias | 13.29 mm / 0 vias |
| All 24 channel inverting nets | 337.3 mm / 12 vias | 221.62 mm / 0 vias |
| All 12 SSI2164 input nets | 76.4 mm / 0 vias | 36.99 mm / 0 vias |
| All 12 compensation resistor-to-capacitor nets | 247.23 mm / 21 vias | 15.60 mm / 0 vias |
| Longest compensation trace | 37.82 mm | 1.30 mm |

**Channel separation.** R302, R303 and C303 now sit together at U301.2. The former 4 mm run alongside POST2R is gone. The nearest edges of these two nets on the same copper layer are now 2.33 mm apart, including pads and vias. All 24 channel feedback networks stay on F.Cu. The longest local links from the capacitor to the IC or resistor measure 1.92 mm on the output side and 3.43 mm on the inverting side, rounded up. Both main summing nodes remain on F.Cu with zero vias. In1.Cu has one connected ground region.

**VCAs.** The three mirrored channel pairs keep each 20 kΩ input resistor, 220 Ω stability resistor and 1.2 nF capacitor at its SSI2164. No VCA input net exceeds 3.17 mm. The ground check samples the actual filled copper between each pad and a ground via, including all 12 stability capacitors, all 36 bypass capacitors and the three SSI2164 ground pins. The longest of those straight returns is 1.38 mm, rounded up. C519 now has a direct 0.80 mm return.

**Power.** The router starts the headphone supply branches at the filtered rails and the Face feeder at the regulator. Each IC receives its local bypass on the component side, within 2.20 mm. The checker removes every 0.22 mm supply segment on a temporary in-memory copy. All bypass feed points, other loads and stack feeds must remain connected to their sources through 0.50 mm tracks. Only the local IC ends and the regulator output bypass capacitor may depend on the narrow segments. The short C735 to U709.4 link now supplies only the headphone driver.

**Face.** The former 9.5 mm OUT_L / OK_L and 7.1 mm OUT_R / D705 runs have been removed. The check finds zero parallel overlap between the four output meter drives and the audio outputs at edge gaps up to 0.45 mm. This screen compares straight segments on the same layer. It does not model total capacitive coupling or predict measured isolation.

## Assembly and prototype checks

Use the [hand-fit list](Hand-fit.csv) and [placement table](Core/Assembly.csv). Support each board while separating the rails. Fit the SMT parts before the tall controls and headers.

- **Engine** · Fit the three SSI2164s at U701, U704 and U706 with pin 1 at the upper right in front view. The nearest neighbouring pad is 0.59 mm away, down from 0.83 mm on P3. Use a fine tip and inspect for bridges before installing the stack connectors.
- **Face** · Fit the eight green and eight red 0402 LEDs. Each green LED is above its red partner. Pad 1 is the left cathode. Check polarity and light transmission before fitting controls.
- **Stack** · Match J709 to J711 and J710 to J712. Dry-fit C712/C715 opposite RV501/RV601 leads and U712 opposite RV401, including solder height. Check the T18 pots, DW9 toggles, jacks and cables against the panel. The marked −12 V end of J708 faces up.
- **Bench** · Check rails and idle current with a current-limited supply. Drive channel 2 right, terminate channel 3, open it at unity and compare POST2R with U301 pin 1 and POST3L at 1, 10 and 20 kHz. Repeat with clipping. Sweep VCA gain and inspect current-to-voltage amplifier outputs for ringing and oscillation. Check meter transitions with the other channel silent. Use headphone dummy loads to check rail modulation and temperature before listening.

## Verification and rebuild

[Core measurements](Core/Validation.json) · [Carrier checks and order hashes](Validation.json) · [Bypass measurements](Core/Bypass.csv) · [Routing checks](../../tools/stack/audio.py) · [Face PCB](Face/Face.kicad_pcb) · [Engine PCB](Engine/Engine.kicad_pcb)

KiCad 10.0.5 passed ERC and DRC with zone refill, all track errors and split-board schematic parity on both cores and carriers. The independent A2.9 comparison matched 572 components and 1,532 circuit pins, plus 144 stack pins in the local mating order. There are zero opens and zero vias in SMT pads. Minimum hole-edge gaps measure 0.295 mm on Face and 0.280 mm on Engine. Carrier checks cover the board hashes, track and via identity, spacing, tooling, 1,293 machine pad positions, paste apertures, BOM/CPL agreement and ZIP integrity.

Run the following from `mixers/`. The first command checks the saved packages without modifying them. The rebuild uses KiCad 10 Python and a C++17 compiler and replaces the P4 board and order files. The two preview images and catalog are snapshots.

```sh
python3 tools/pcba/check_economic.py
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" tools/pcba/economic.py --revision P4
python3 tools/pcba/check_economic.py
```
