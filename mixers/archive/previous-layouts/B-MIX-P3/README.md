# Doseur A2.9 / P3 · Economic assembly on both boards

> Archived layout. Use [Doseur P5](../../../modules/doseur/README.md) for new builds. Run historical rebuilds in a separate checkout.

**520 factory placements, 19 hand-fitted SMT parts and 37 through-hole parts per mixer.** P3 keeps the A2.9 circuit, 10 HP [P1 panel](../B-MIX/B-MIX-P1.svg), connector positions and two-board stack. The two-layer Face keeps its P1 routing. Engine has a new four-layer layout with all surface-mount parts on the side facing Face.

## Order as two separate jobs

Upload each Gerber ZIP with the BOM and placement file from its own row. Select **Economic**, a single design per carrier, 1.6 mm green FR4 and the standard stackup. Both carriers are 81.73 × 110 mm with breakaway rails. Each finished PCB is 49.73 × 110 mm. Check the [service limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) and confirm JLCPCB accepts the one-up tooling. No order has been submitted.

| Factory upload | Layers | Factory side | Placements | Parts | Positions | Assembly map |
|---|---:|---|---:|---|---|---|
| [Face Gerbers and drills](../../../production/archive/doseur-p3-face/) | 2 | **Bottom** | 136 | [BOM](../../../production/archive/doseur-p3-face/Economic/BOM.csv) | [CPL](../../../production/archive/doseur-p3-face/Economic/CPL.csv) | [Face](Face/Face-assembly.svg) |
| [Engine Gerbers and drills](../../../production/archive/doseur-p3-engine/) | 4 | **Top** | 384 | [BOM](../../../production/archive/doseur-p3-engine/Economic/BOM.csv) | [CPL](../../../production/archive/doseur-p3-engine/Economic/CPL.csv) | [Engine](Engine/Engine-assembly.svg) |

![Doseur P3 fully populated, showing the two factory sides and rear headers](Preview.png)

All 40 distinct machine part numbers showed Economic eligibility in the [JLCPCB catalog snapshot](Catalog.csv). Recheck stock, attrition and feeder tier in the quotation, especially [U710 LM2903BIDGKR](https://jlcpcb.com/partdetail/C2868210), Q703 and Q704. Keep the 0.5 W output resistors and C0G audio feedback parts. See [candidate manufacturer numbers and ratings](../../../shared/tools/pcba/parts.csv).

For five mixers the estimated **assembly service fee is $131.07 in total, or $26.21 per mixer**. The [P2 mixed-tier order](../B-MIX-P2/README.md) with the same hand work came to $34.06–37.35 per mixer. [Estimates by quantity](Cost.csv) use [JLCPCB's published fees](https://jlcpcb.com/help/article/pcb-assembly-price). The five-unit total includes $19.42 for setup and stencils, $101.31 for 33 extended feeder loads and $10.34 for 6,465 machine joints. The estimate charges every Extended feeder. Preferred exemptions may lower the price. Parts, spares, bare PCBs, optional services, packing, shipping, tax and hand work are extra.

## Check the supplier preview

1. Compare the [Face map](Face/Face-assembly.svg) and [Engine map](Engine/Engine-assembly.svg) with the [JLCPCB placement preview](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly). The maps show each fitted side as seen from outside. Both CPLs use the same top-view lower-left carrier origin. Rotations use KiCad angles, normalized to 0–359°. Verify supplier-specific offsets before approval.
2. Check IC pin 1, SOT-23 orientation, BAS70-05 common cathode on pin 3, the regulator tab and polarized capacitors. C712 positive goes to +12A. C715 positive goes to ground.
3. Confirm no paste or machine placement on the front LEDs or U701, U704 and U706. Each ZIP includes only the selected side's stencil. The Engine plot deliberately omits all 48 SSI2164 pads. The editable KiCad footprints retain their normal paste layers, so regenerate the order files with the script below.

## Hand assembly

Use [Hand-fit.csv](Hand-fit.csv) for the complete 56-part list. Support the PCB while removing the rails and trim the bridges flush. Solder the SMT parts first, before fitting the tall controls or headers. The following directions assume a top view with the top edge of the panel up.

- **Face** · Fit eight green and eight red 0402 LEDs. Each pair has green above red. Pad 1, the cathode, is on the left. Check the actual LED polarity and brightness through the panel before fitting the controls.
- **Engine** · Fit three [Thonk SSI2164s](https://www.thonk.co.uk/shop/ssi2164/) at U701, U704 and U706. Pin 1 is at the upper right for each chip. The [manufacturer drawing](https://www.soundsemiconductor.com/downloads/PODPSL16.pdf) matches the narrow SOIC-16 footprint at 1.27 mm pitch. The nearest neighbouring pads are 0.83 mm away, measured between pad bounding boxes. Check bridges before fitting the stack connectors.
- **Through-hole** · Fit 30 parts on Face and seven on Engine. Keep the [P1 hardware and connector orientation](../B-MIX/README.md). Dry-fit the Alpha T18 controls, DW9 toggles and jacks with the panel. Match J709 to J711 and J710 to J712. The marked −12 V end of J708 faces the top.
- **Stack clearance** · C712 and C715 are nominally 5.4 mm tall. Their projected courtyards overlap the RV501 and RV601 lead areas respectively. Check the actual gap against the capacitor height plus trimmed lead and solder height, including tolerances. Also check U712 opposite RV401, the jack tongue, washers, ribbon headers and plug clearance.

## Routing and verification

[Core checks](Core/Validation.json) · [Carrier checks and order hashes](Validation.json) · [Placement table](Core/Assembly.csv) · [Stack pinout](Core/Stack.csv) · [Bypass measurements](Core/Bypass.csv)

KiCad ERC and both board DRCs passed, including refilled zones, all track errors and split-board schematic parity. See the [A2.9 comparison](../B-MIX/A2.9-report.md). The split design matches 1,532 numbered schematic pads and 72 mating contacts. Each carrier has the same components, tracks and vias as its checked core. The independent via check found zero holes in SMT pads. Minimum hole-edge clearance is 0.2849 mm on Face and 0.280 mm on Engine. The export checks also cover component spacing, BOM and CPL agreement, all 1,293 machine pad positions, paste apertures, tooling, Gerber bounds and ZIP integrity.

Engine uses one continuous In1.Cu ground region and 0.50 mm supply trunks. All 36 local 0.22 mm bypass connections across the stack stay on the IC side and measure at most 2.342 mm. Both six-input summing nodes stay on F.Cu without vias at 19.01 and 16.67 mm. All twelve SSI2164 input nets also stay on F.Cu without vias. The denser layout increases Engine via count from 408 to 540 and lengthens some channel feedback routes. The nearest ground return is 0.849 mm from the ground pad of C733 and 0.800 mm from that of C731, measured centre to centre. Verify supply ripple and amplifier stability under load on the first build.

Hardware and audio tests remain open. Check idle current and rails first. Then measure noise, channel separation, mute bleed and meter coupling with one input overdriven and its neighbours silent. Check clipping recovery, simultaneous full-level mixing, high-frequency oscillation and headphone temperature into a dummy load before listening.

## Rebuild

Run `python3 shared/tools/pcba/check_economic.py` from `mixers/` to verify the saved board and order hashes, ZIPs, assembly lists and stencil references without opening KiCad.

The editable [Face PCB](Face/Face.kicad_pcb) and [Engine PCB](Engine/Engine.kicad_pcb) are for KiCad. Use the factory ZIPs above for uploads. From `mixers/`, run the following with KiCad 10 and a C++17 compiler. The script reuses P1 Face, rebuilds Engine from the reviewed placement and the shared schematic, validates both cores, then writes the P3 carriers, assembly files and reports. The preview and catalog are snapshots.

```sh
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" shared/tools/pcba/economic.py
```
