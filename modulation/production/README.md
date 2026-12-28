# Rastouille + J1  /  JLCPCB assembly

**Cost-reduced prototype for two sets.** [S7.8 + J1.2 assembly files](sets/rastouille-with-j-set/eco/README.md) estimate €299.42 for Full or €261.47 for Low-fee including extra parts. Keep the marked S7.8 boards together with J1.2. Earlier joystick and X detectors are incompatible. Use the [S7.8 firmware](../modules/rastouille/firmware/eco/README.md) with its DAC80504. The S7.5 instructions and downloads below use a different converter.

From the repository root, run `python3 tools/gerbers.py modulation` to build the local upload ZIPs. The links below open the job folders. Upload one intact ZIP per job with its matching BOM and CPL for assembly.

**First article for quotation. Batch release is on hold.** Build one complete 28 HP pair and qualify it before committing to a run. Source the DAC first. The matched Core uses **R1 = 68 Ω** and the new Controls use **four orange Thonk low-profile LED buttons**.

[Print the build pack](First-article.pdf) · [Stock and quantities](boards/Sourcing.csv) · [Checked file hashes](boards/verified.json) · [Joystick fit sheet](../modules/rastouille-j/hardware/review/Rastouille-J-build.pdf)

| Set | Yield per carrier |
|---|---|
| [rastouille-set](sets/rastouille-set/) | Core and Controls |
| [rastouille-with-j-set](sets/rastouille-with-j-set/) | Core, Controls and J1, with standard and Full BOMs |
| [rastouille-with-j-set / hybrid](sets/rastouille-with-j-set/hybrid/) | Same boards with reduced paste and 26 extra parts to fit locally |
| [rastouille-with-j-set / low-fee](sets/rastouille-with-j-set/low-fee/) | Same boards with reduced paste and 31 extra parts to fit locally |

See [bare PCBs and faceplates](../JLCPCB.md) for all nine separate jobs. Mini currently has only two mechanical fit jobs.

## Quote one assembled panel first

**[UPLOAD-rastouille-with-j-set.zip — Core + Controls + J1](sets/rastouille-with-j-set/)** · [Lower-cost full BOM](sets/rastouille-with-j-set/BOM-Full.csv) · [CPL](sets/rastouille-with-j-set/CPL.csv) · [Rear view and cut lines](sets/rastouille-with-j-set/Rear.svg)

All S7.5.1 Controls BOMs specify **[TI TLV7034PWR · C3658291](notes/TLV7034PWR/README.md)** for U103–U105. Confirm three per panel, six for two assembled panels, in the JLCPCB match. Keep the 100 kΩ pull-ups.

For the first two sets, [compare costs and review the substitutions](sets/rastouille-with-j-set/README.md). The [standard BOM](sets/rastouille-with-j-set/BOM.csv) and lower-cost Full BOM use the same ZIP and CPL for all 372 placements. Full changes U2, U9 and U11. Use its [pin 1 sheet](sets/rastouille-with-j-set/Orientation-Full.csv). **Hybrid and Low-fee each have their own ZIP, BOM and CPL.** Each moves the two SOIC shift registers to the bench along with other parts. For [Low-fee](sets/rastouille-with-j-set/README.md#low-fee), use the [factory files](sets/rastouille-with-j-set/low-fee/), [BOM](sets/rastouille-with-j-set/low-fee/BOM.csv), [CPL](sets/rastouille-with-j-set/low-fee/CPL.csv) and [31-part hand-fit list](sets/rastouille-with-j-set/low-fee/Extra-hand-fit.csv) together.

One **210.76 × 110 mm** panel yields one matched pair of modules. Select **Panel by Customer**, **3 different designs**, 4 layers, 1.6 mm FR4, standard stack, green mask, white legend and **Economic PCBA on Bottom only**. Keep the existing rails and routed tabs. Request confirmation of the process edges and support during reflow. The [assembly limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) allow 250 × 250 mm mouse-bite panels and start at two assembled pieces. Qualify one set before building out the rest.

Upload the unopened ZIP, then the matching BOM and CPL separately. The plate drawings, KiCad projects, inspection CSVs and workshop PDF stay out of the upload. Check the [panel verification report](sets/verified.json) and [pin 1 sheet](sets/rastouille-with-j-set/Orientation.csv).

| Board | Bottom placements | Paste openings | Local assembly |
|---|---:|---:|---|
| Core S7.5, 68 Ω | 235 | 757 | Pico 2, converters, headers, C9/C10 and power |
| Controls S7.5.1 | 128 | 372 | Controls, headers, jacks and wired display |
| Joystick J1 | 9 | 32 | Two jacks and the stick including twist and cap switch |
| **One panel** | **372** | **1,161** | **Fit both faceplates separately** |

J1 shares the four-layer stack. Its outer copper is unchanged. The two inner layers under J1 contain only 25 plated-hole annuli each. The 14-way JST SH connector J201 and R201–R208 go through reflow. J1 is turned 90° clockwise in the top view. Use the supplied CPL unchanged. In the combined file J201 is at X 181.82249, Y 81.00000 mm with Bottom rotation 90°. Its **REF3 pin 1** is at X 183.085, Y 87.500 mm. J6 is at 180°. Confirm both in the supplier preview.

### Compare total quotes at equal quantities

For a two-layer joystick, quote the **[Core + Controls files](sets/rastouille-set/)** · [BOM](sets/rastouille-set/BOM.csv) · [CPL](sets/rastouille-set/CPL.csv) · [Rear view](sets/rastouille-set/Rear.svg) · [Pin 1 sheet](sets/rastouille-set/Orientation.csv). This is a 176.76 × 110 mm panel with **2 different designs**, 363 placements and 1,129 paste openings. Add the separate J1 job below. Choose only one manufacturing route.

| Route for complete sets | Chargeable codes across jobs | Stencils | Estimated fee saving per batch if all are charged |
|---|---:|---:|---:|
| Three individual jobs | 52 | 3 | Baseline |
| Core + Controls panel and separate J1 | 48 | 2 | $13.81 |
| Core + Controls + J1 panel | 45 | 1 | $24.55 |

The [published Economic fees](https://jlcpcb.com/help/article/pcb-assembly-price) include $8.18 for setup and the same amount per additional design, so the setup total stays the same. The estimate counts $3.07 per duplicate Extended load and $1.53 per avoided stencil. The [28 December tier check](../pcba/fees-2026-12-28.csv) excludes [Preferred codes](https://jlcpcb.com/help/article/pcb-assembly-faqs) from the chargeable counts. J1 shares all three of its chargeable codes with the host. Adding it saves an estimated **$10.74 per batch** in these fees, or **$2.15 per set for five**. Prefer the three-design panel when the extra costs compared with the two-job option stay below that saving. Compare actual totals including [PCB design surcharges](https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra), four-layer area, order minimums, parts and attrition, current tiers, promotions, shipping and taxes. These figures are estimates only.

### Separate the boards before fitting hardware

Use the rear view above. Check the [5 mm rails, tooling and fiducials](https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes). The full panel has 12 bridges across 2 mm routed channels, 85 [mouse-bite holes](https://jlcpcb.com/blog/mouse-bite-panelization-guide) and three Ø2 mm tooling holes. The open space below J1 is sacrificial. The nearest SMT footprint box is R24, 2.425 mm from a tab. Support both sides of each cut, use a tab cutter, then trim the remaining material flush with the straight board edge. Allow up to 0.7 mm for the perforated stub. Avoid flexing the boards near ceramic capacitors. Clean and inspect the edges and check the stack before fitting the controls and joystick.

## Individual jobs for separate manufacture

For separate production, submit each required row as its own bottom-side Economic PCBA job. Keep the ZIP, BOM and CPL on the same row together. Use the individual coordinates only for individual boards.

| Job | PCB upload | Parts | Positions | Bottom placements | Paste openings |
|---|---|---|---|---:|---:|
| 4-layer Core, 80.38 × 110 mm | [68 Ω Core files](boards/rastouille-core/) | [BOM](boards/rastouille-core/BOM.csv) | [CPL](boards/rastouille-core/CPL.csv) | 235 | 757 |
| 4-layer Controls, 80.38 × 110 mm | [S7.5.1 Controls files](boards/rastouille-controls/) | [BOM](boards/rastouille-controls/BOM.csv) | [CPL](boards/rastouille-controls/CPL.csv) | 128 | 372 |
| 2-layer joystick, 58 × 32 mm | [J1 files](boards/rastouille-j/) | [BOM](boards/rastouille-j/BOM.csv) | [CPL](boards/rastouille-j/CPL.csv) | 9 | 32 |

The two **bare faceplates** have no assembly step. Order [16 HP S7.5.1 FIT](faceplates/rastouille/) and [12 HP J1](faceplates/rastouille-j/) separately after verifying fit. Select 1.6 mm FR4, two layers, black solder mask, white legend, ENIG and no visible factory marks on the face.

For electronics use 1.6 mm FR4, green solder mask and white legend. Check the stack, copper weights, finish and actual panel handling with the vendor. The four-layer order is GTL, G1, G2, GBL. The single-board jobs preserve the checked profiles and existing 0603 placements. The separate J1 job uses two layers. See [JLCPCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities).

## Stop points before payment

1. **Check supply in the actual quote.** [Sourcing.csv](boards/Sourcing.csv) covers 74 distinct factory codes for one, two and five pairs. Presale and overseas counts come from JLCPCB public listings on 26 December 2026, with C3658291 checked on 27 December. Neither is a reservation. The columns overlap and must not be added. Buy quantities, attrition, feeder charges and approval for a customer-supplied reel depend on the quote. Include the two local MLCCs and all hardware below in purchasing.
2. **Inspect the PCB viewer.** Confirm 80 plated slots on Controls, comprising 54 jack slots at 2.10 × 1.00 mm, 24 pot slots at 2.30 × 1.10 mm and two encoder anchors at 3.10 × 1.50 mm. The three body reliefs on each switch are unplated. J has six plated 2.10 × 1.00 mm slots. Check four Ø6.40 mm button holes, the LCD aperture and the 41 mm joystick bore. Reject missing plating or merged holes.
3. **Inspect every part in the placement preview.** The plots and CPLs share a lower-left datum in mm, seen from above. Load the CPL without manual mirroring. The PDF bottom maps show the rear as seen by a technician. [Core](boards/rastouille-core/Orientation.csv), [Controls](boards/rastouille-controls/Orientation.csv) and [J](boards/rastouille-j/Orientation.csv) list reference pad positions and suggested rotations. Local comparisons used numbered EasyEDA lands and pad axes. Their centre differences are geometric checks, not placement tolerances or vendor confirmation. Pay special attention to U2, the U4/U5 tabs, U9, U10 pin 1 and exposed pad, D1–D13, L1, all electrolytics, U103–U107 and the positions of J6 and J201. The individual jobs show the JST connectors at 180° and 0° respectively. Use the panel pin sheet for any combined job. C2 positive is +12A, C4 positive is ground, C11 positive is V15. The paired JST pin 1 net is REF3.
4. **Review the markings and the fit sheets.** The electronics use sparse silk. Some references and test nets are only identified on the PDF maps. This remains an exception to the [project checklist](../../DESIGN-CHECKLIST.md). Get an independent layout and assembly review before series production. Confirm rail clearance, panel rigidity, cable exit, exact control seating and the LCD retention method on a real stack.

### Parts to secure first

| JLCPCB | Exact part | Location | Per pair |
|---|---|---|---:|
| [C5215493](https://jlcpcb.com/partdetail/C5215493) | DAC81404RHBT | Core U10 | 1 |
| [C7279911](https://jlcpcb.com/partdetail/C7279911) | BM14B-SRSS-TB(LF)(SN) | Core J6, J J201 | 2 |
| [C2075482](https://jlcpcb.com/partdetail/C2075482) | CRGP2512F1K0 | Core R46, R49, R52, R55 | 4 |
| [C2864745](https://jlcpcb.com/partdetail/C2864745) | SN74HCS165DR | Controls U106–107 | 2 |

On 28 December the JLCPCB catalog showed zero C2864745 and two C5215493. Both reduced-paste panel options allow local sourcing of C2864745. Confirm the DAC allocation in the quote.

U10 uses the RHBT orderable version of the [TI DAC81404](https://www.ti.com/product/DAC81404) in the same RHB package as RHBR. Keep this exposed-pad QFN in reflow. If the quote cannot cover U10, check [JLCPCB Global Sourcing](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) for DAC81404RHBT and wait for warehouse receipt before assigning it. The [DigiKey listing](https://www.digikey.com/en/products/detail/texas-instruments/DAC81404RHBT/13562978) identifies the same device. Confirm any consignment option with the assembler first. Also confirm the [Bourns SRN4018TA-220M](https://www.bourns.com/docs/product-datasheets/srn4018ta.pdf) inductor and its purchase minimum. Do not accept generic HC165 substitutions for the Schmitt devices, or substitute a 1 W output resistor.

If the three remaining lines cannot be sourced through assembly, generate the optional reduced-paste set below. It assigns **8 additional parts to local assembly**. This fallback is available as three individual jobs only, with 230, 126 and 8 factory placements. Never use a reduced BOM with a full-paste panel. Keep each alternate ZIP together with its own BOM, CPL and Hand-fit sheet. The DAC remains in the Core BOM. Use the standard set above when all parts are available.

## Assembly at the bench

- **[Core local parts](boards/rastouille-core/Hand-fit.csv)**. Fit C9 and C10 on top before stacking. Check the two converters, Pico 2, IDC polarity and three mated header heights. Keep the optional bus jumpers open. Verify the 68 Ω marking or measure R1 in isolation. [Matched host parts](../modules/rastouille-j/hardware/host-68R/Core-BOM.csv) and [70-contact stack](../modules/rastouille/hardware/Stack.csv).
- **[Controls local parts](boards/rastouille-controls/Hand-fit.csv)**. Align 18 switched jacks, 12 Alpha T18 single B100K pots, four [orange Thonk switches](https://www.thonk.co.uk/shop/low-profile-led-buttons/) and the EC11E15244B2 before soldering. The two round switch reliefs are above the actuator, the LED anode on the right in front view. Check against the [switch drawing](https://www.thonk.co.uk/wp-content/uploads/2021/12/LowProfileButton.pdf). Use the 9.60 mm pot bracket pitch. Check finger clearance with knobs fitted.
- **Display**. Plan for a [Waveshare 22224](https://www.waveshare.com/1.47inch-LCD-Module.htm) and eight insulated leads. J103 positions 1–8 are 3V3, ground, DIN, SCK, active-low CS, DC, active-low RESET and 3V3 for BL. Confirm wire functions at the display. Direct-solder the board end. Page 1 of the build pack assumes a centred carrier. Check the real active area, cable, depth and mounting before fixing it in place.
- **[J local parts](boards/rastouille-j/Hand-fit.csv)** and [mechanical BOM](../modules/rastouille-j/hardware/BOM.csv). Use JH-D400X-R4 with three 10 kΩ tracks, isolated cap contact, two 10 mm switched jacks, lacing and a straight [14-way JST SH cable](../modules/rastouille-j/hardware/Harness.csv). Fit J or X on J6, never both. Check all conductors unpowered. The 1.23 mm mounting web and nominal 0.9 mm side clearance need a dry fit. Full tilt can put the grip about 8.3 mm beyond the side of the panel. Keep adjacent controls clear.

## First article acceptance

- Inspect for solder bridges and correct polarity. Confirm U10 thermal-pad wetting with the assembler. Test isolation, both rail sequences, reset and loss of either rail on a current-limited fixture. Verify unclipped reference voltage with all controls and the stick connected. The [J model](../modules/rastouille-j/hardware/review/sim.txt) bounds 68 Ω shunt current at 0.460–8.470 mA within its assumptions. The 330 Ω option loses regulation at the low corner.
- [Core probes](boards/rastouille-core/Probes.csv) and [Controls probes](boards/rastouille-controls/Probes.csv) are exposed on the bottom without paste. Minimum centre pitch is 2.70 mm on both. J has no dedicated probe pads. Test its cable nodes directly before stacking.
- [Detector and tolerance sweep](../modules/rastouille/hardware/review/x-tests.txt) includes 1% factory R77/R78 with 0.1% series resistors. Maximum gain variation from these parts is 15.73 ppm at a fixed 1 kΩ source. Recheck actual source loading and pitch after calibration.
- [Field results](Coupling.csv) cover 15 victim nets including both converter references, eight ADC inputs, the two panel mux buses and three stick axes. The 3D finite-volume model includes supply nets, pads, tracks, filled planes and vias. It uses a 2 mm margin and 0.10–0.125 mm mesh with nominal dielectric, omitting component bodies, harness, solder mask and board-to-board fields. The [four-layer J1 screen](Panel-J1-Coupling.csv) models the separated joystick board on the panel stack. Estimated MOD2 to MOD1 coupling is 0.0769 pF versus 0.0776 pF for two layers. This difference is too small to infer an improvement from the model. Measure OUT2 feedthrough to ADC_REF, LEVEL4 to ADC_A, MOD2 to MOD1 and reference ripple with active LCD and clocks. Verify assembled noise, rail loads and temperature.
- Measure CV accuracy unloaded and at 50 kΩ. Check shorts on a controlled fixture and verify R46/R49/R52/R55 and R56–59 temperatures against their derating curves. At 1 kΩ minus 1%, 15 V across a part gives 0.227 W and 27 V gives 0.736 W. These are resistor estimates for the 2 W analogue parts. Verify the separate 0.75 W EOR parts under actual gate fault conditions.
- Run the [electrical diagnostic](../modules/rastouille/hardware/bench/README.md), [meter and performance image](../modules/rastouille/hardware/performance/README.md) and [J gesture test](../modules/rastouille-j/hardware/looper/README.md) separately. Record the board serial, rail currents, temperatures, timing, input and output errors, trace captures and supplier corrections. Stop on any missed slot, unsafe power condition, unstable contact or range mismatch.

## Reproduce from the repository root

Use KiCad 10.0.5 with kicad-cli on PATH and KP set to KiCad's pcbnew Python. The [catalogue](../pcba/parts.csv) and [numbered land templates](../pcba/lands.json) are snapshots. Refresh procurement separately.

```sh
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/fabrication.py
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/build.py
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/panel.py
python3 modulation/pcba/tlv7034.py
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/optimize.py
uv run --python 3.12 --no-project --with scipy python modulation/pcba/fields.py
uv run --python 3.12 --no-project --with scipy python modulation/pcba/fields.py --panel-j
uv run --python 3.12 --no-project --with pymupdf python modulation/pcba/booklet.py
# Optional alternate assembly set in a new directory
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/build.py --hand-shortages tmp/rastouille-local-parts
```

The Gerber verification commands compare the shipped outputs by default. After a reviewed change use their respective `--write` switches in order. The assembly builder reruns ERC, refill DRC, schematic parity, via clearance, drill, paste, copper and BOM/CPL checks before publishing all three sets. The panel builder checks input hashes, both saved and refilled DRC, all projected drills and slots, routed outlines, all four copper films, masks and bottom paste against the sources, then refits numbered lands for both placement lists. A passing local verification cannot authorize a production batch.
