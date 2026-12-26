# Rastouille + J1  /  JLCPCB assembly

**First article for quotation. Batch release is on hold.** Build one complete 28 HP pair and qualify it before committing to a run. Source the DAC first. The matched Core uses **R1 = 68 Ω** and the new Controls use **four orange Thonk low-profile LED buttons**.

[Print the build pack](First-article.pdf) · [Stock and quantities](Sourcing.csv) · [Checked file hashes](verified.json) · [Joystick fit sheet](../Rastouille-J/hardware/review/Rastouille-J-build.pdf)

## Factory uploads

Submit each row as a separate bottom-side Economic PCBA job. Start with the **unopened ZIP**, then give the assembly service the **two separate CSVs on the same row**. Do not mix in editable project archives, bare-board ZIPs or a different revision's CSV files.

| Job | PCB upload | Parts | Positions | Bottom placements | Paste openings |
|---|---|---|---|---:|---:|
| 4-layer Core, 80.38 × 110 mm | [68 Ω Core ZIP](Core-S7.5-68R/UPLOAD-Core-S7.5-68R.zip) | [BOM](Core-S7.5-68R/BOM.csv) | [CPL](Core-S7.5-68R/CPL.csv) | 235 | 757 |
| 4-layer Controls, 80.38 × 110 mm | [S7.5.1 Controls ZIP](Controls-S7.5.1/UPLOAD-Controls-S7.5.1.zip) | [BOM](Controls-S7.5.1/BOM.csv) | [CPL](Controls-S7.5.1/CPL.csv) | 128 | 372 |
| 2-layer joystick, 58 × 32 mm | [J1 ZIP](Joystick-J1/UPLOAD-Joystick-J1.zip) | [BOM](Joystick-J1/BOM.csv) | [CPL](Joystick-J1/CPL.csv) | 9 | 32 |

The two **bare faceplates** have no assembly step. Order [16 HP S7.5.1 FIT](../Rastouille/JLCPCB_UPLOAD/UPLOAD-Rastouille-S7.5.1-Face-FIT.zip) and [12 HP J1](../Rastouille-J/JLCPCB_UPLOAD/UPLOAD-Rastouille-J1-Face.zip) separately after verifying fit. Select 1.6 mm FR4, two layers, black solder mask, white legend, ENIG and no visible factory marks on the face.

For electronics use 1.6 mm FR4, green solder mask and white legend. Check the stack, copper weights, finish and actual panel handling with the vendor. The four-layer order is GTL, G1, G2, GBL. The single-board jobs preserve the checked profiles and existing 0603 placements. J uses a different layer count. Separate setup charges are possible. A combined tabbed carrier would need a new edge, clearance, drill and placement review. See [JLCPCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities).

## Stop points before payment

1. **Check supply in the actual quote.** [Sourcing.csv](Sourcing.csv) covers 74 distinct factory codes for one, two and five pairs. The 26 December 2026 JLCPCB public listings provided presale and overseas counts. Neither is a reservation. The columns overlap and must not be added. Buy quantities, attrition, feeder charges and approval for a customer-supplied reel depend on the quote. Include the two local MLCCs and all hardware below in purchasing.
2. **Inspect the PCB viewer.** Confirm 80 plated slots on Controls, comprising 54 jack slots at 2.10 × 1.00 mm, 24 pot slots at 2.30 × 1.10 mm and two encoder anchors at 3.10 × 1.50 mm. The three body reliefs on each switch are unplated. J has six plated 2.10 × 1.00 mm slots. Check four Ø6.40 mm button holes, the LCD aperture and the 41 mm joystick bore. Reject missing plating or merged holes.
3. **Inspect every part in the placement preview.** The plots and CPLs share a lower-left datum in mm, seen from above. Load the CPL without manual mirroring. The PDF bottom maps show the rear as seen by a technician. [Core](Core-S7.5-68R/Orientation.csv), [Controls](Controls-S7.5.1/Orientation.csv) and [J](Joystick-J1/Orientation.csv) list reference pad positions and suggested rotations. Local comparisons used numbered EasyEDA lands and pad axes. Their centre differences are geometric checks, not placement tolerances or vendor confirmation. Pay special attention to U2, the U4/U5 tabs, U9, U10 pin 1 and exposed pad, D1–D13, L1, all electrolytics, U103–U107 and the opposite orientations of J6 and J201. C2 positive is +12A, C4 positive is ground, C11 positive is V15. The paired JST pin 1 net is REF3.
4. **Review the markings and the fit sheets.** The electronics use sparse silk. Some references and test nets are only identified on the PDF maps. This remains an exception to the [project checklist](../../DESIGN-CHECKLIST.md). Get an independent layout and assembly review before series production. Confirm rail clearance, panel rigidity, cable exit, exact control seating and the LCD retention method on a real stack.

### Parts to secure first

| JLCPCB | Exact part | Location | Per pair |
|---|---|---|---:|
| [C5215493](https://jlcpcb.com/partdetail/C5215493) | DAC81404RHBT | Core U10 | 1 |
| [C7279911](https://jlcpcb.com/partdetail/C7279911) | BM14B-SRSS-TB(LF)(SN) | Core J6, J J201 | 2 |
| [C2075482](https://jlcpcb.com/partdetail/C2075482) | CRGP2512F1K0 | Core R46, R49, R52, R55 | 4 |
| [C3658877](https://jlcpcb.com/partdetail/C3658877) | TLV7044PWR | Controls U103–105 | 3 |
| [C2864745](https://jlcpcb.com/partdetail/C2864745) | SN74HCS165DR | Controls U106–107 | 2 |

U10 uses the RHBT orderable version of the [TI DAC81404](https://www.ti.com/product/DAC81404) in the same RHB package as RHBR. Keep this exposed-pad QFN in reflow. If the quote cannot cover U10, check [JLCPCB Global Sourcing](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) for DAC81404RHBT and wait for warehouse receipt before assigning it. The [DigiKey listing](https://www.digikey.com/en/products/detail/texas-instruments/DAC81404RHBT/13562978) identifies the same device. Confirm any consignment option with the assembler first. Also confirm the [Bourns SRN4018TA-220M](https://www.bourns.com/docs/product-datasheets/srn4018ta.pdf) inductor and its purchase minimum. Do not accept generic HC165 substitutions for the Schmitt devices, or substitute a 1 W output resistor.

If the four remaining lines cannot be sourced through assembly, generate the optional reduced-paste set below. It assigns **11 additional parts to local assembly**. The resulting jobs have 230, 123 and 8 factory placements. Keep each alternate ZIP together with its own BOM, CPL and Hand-fit sheet. The DAC remains in the Core BOM. Use the standard set above when all parts are available.

## Assembly at the bench

- **[Core local parts](Core-S7.5-68R/Hand-fit.csv)**. Fit C9 and C10 on top before stacking. Check the two converters, Pico 2, IDC polarity and three mated header heights. Keep the optional bus jumpers open. Verify the 68 Ω marking or measure R1 in isolation. [Matched host parts](../Rastouille-J/hardware/host-68R/Core-BOM.csv) and [70-contact stack](../Rastouille/hardware/Stack.csv).
- **[Controls local parts](Controls-S7.5.1/Hand-fit.csv)**. Align 18 switched jacks, 12 Alpha T18 single B100K pots, four [orange Thonk switches](https://www.thonk.co.uk/shop/low-profile-led-buttons/) and the EC11E15244B2 before soldering. The two round switch reliefs are above the actuator, the LED anode on the right in front view. Check against the [switch drawing](https://www.thonk.co.uk/wp-content/uploads/2021/12/LowProfileButton.pdf). Use the 9.60 mm pot bracket pitch. Check finger clearance with knobs fitted.
- **Display**. Plan for a [Waveshare 22224](https://www.waveshare.com/1.47inch-LCD-Module.htm) and eight insulated leads. J103 positions 1–8 are 3V3, ground, DIN, SCK, active-low CS, DC, active-low RESET and 3V3 for BL. Confirm wire functions at the display. Direct-solder the board end. Page 1 of the build pack assumes a centred carrier. Check the real active area, cable, depth and mounting before fixing it in place.
- **[J local parts](Joystick-J1/Hand-fit.csv)** and [mechanical BOM](../Rastouille-J/hardware/BOM.csv). Use JH-D400X-R4 with three 10 kΩ tracks, isolated cap contact, two 10 mm switched jacks, lacing and a straight [14-way JST SH cable](../Rastouille-J/hardware/Harness.csv). Fit J or X on J6, never both. Check all conductors unpowered. The 1.23 mm mounting web and nominal 0.9 mm side clearance need a dry fit. Full tilt can put the grip about 8.3 mm beyond the side of the panel. Keep adjacent controls clear.

## First article acceptance

- Inspect for solder bridges and correct polarity. Confirm U10 thermal-pad wetting with the assembler. Test isolation, both rail sequences, reset and loss of either rail on a current-limited fixture. Verify unclipped reference voltage with all controls and the stick connected. The [J model](../Rastouille-J/hardware/review/sim.txt) bounds 68 Ω shunt current at 0.460–8.470 mA within its assumptions. The 330 Ω option loses regulation at the low corner.
- [Core probes](Core-S7.5-68R/Probes.csv) and [Controls probes](Controls-S7.5.1/Probes.csv) are exposed on the bottom without paste. Minimum centre pitch is 2.70 mm on both. J has no dedicated probe pads. Test its cable nodes directly before stacking.
- [Detector and tolerance sweep](../Rastouille/hardware/review/x-tests.txt) includes 1% factory R77/R78 with 0.1% series resistors. Maximum gain variation from these parts is 15.73 ppm at a fixed 1 kΩ source. Recheck actual source loading and pitch after calibration.
- [Field results](Coupling.csv) cover 15 victim nets including both converter references, eight ADC inputs, the two panel mux buses and three stick axes. The 3D finite-volume model includes supply nets, pads, tracks, filled planes and vias. It uses a 2 mm margin and 0.10–0.125 mm mesh with nominal dielectric, omitting component bodies, harness, solder mask and board-to-board fields. Mutual capacitance is a screening estimate. Measure OUT2 feedthrough to ADC_REF, LEVEL4 to ADC_A, MOD2 to MOD1 and reference ripple with active LCD and clocks. Verify assembled noise, rail loads and temperature.
- Measure CV accuracy unloaded and at 50 kΩ. Check shorts on a controlled fixture and verify R46/R49/R52/R55 and R56–59 temperatures against their derating curves. At 1 kΩ minus 1%, 15 V across a part gives 0.227 W and 27 V gives 0.736 W. These are resistor estimates for the 2 W analogue parts. Verify the separate 0.75 W EOR parts under actual gate fault conditions.
- Run the [electrical diagnostic](../Rastouille/hardware/bench/README.md), [meter and performance image](../Rastouille/hardware/performance/README.md) and [J gesture test](../Rastouille-J/hardware/looper/README.md) separately. Record the board serial, rail currents, temperatures, timing, input and output errors, trace captures and supplier corrections. Stop on any missed slot, unsafe power condition, unstable contact or range mismatch.

## Reproduce from the repository root

Use KiCad 10.0.5 with kicad-cli on PATH and KP set to KiCad's pcbnew Python. The [catalogue](../pcba/parts.csv) and [numbered land templates](../pcba/lands.json) are snapshots. Refresh procurement separately.

```sh
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/fabrication.py
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/build.py
uv run --python 3.12 --no-project --with scipy python modulation/pcba/fields.py
uv run --python 3.12 --no-project --with pymupdf python modulation/pcba/booklet.py
# Optional alternate assembly set in a new directory
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/build.py --hand-shortages tmp/rastouille-local-parts
```

The two verification commands compare the shipped outputs by default. After a reviewed change use their respective `--write` switches in order. The assembly builder reruns ERC, refill DRC, schematic parity, via clearance, drill, paste, copper and BOM/CPL checks before publishing all three sets. A passing local verification cannot authorize a production batch.
