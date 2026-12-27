# Doseur · A2.9 / P1

> Archived layout. Use [Doseur P5](../../../modules/doseur/README.md) for new builds. Run historical rebuilds in a separate checkout.

A 10 HP prototype with two stacked 49.73 × 110 mm boards. Open the layouts in KiCad 10. Both boards use the [archived parent circuit](../../README.md#checking-earlier-boards).

[Face PCB](Face/Face.kicad_pcb) · [Engine PCB](Engine/Engine.kicad_pcb) · [P1 panel](B-MIX-P1.svg) · [P1 centres](Panel-map-P1.csv) · [Stack pinout](Stack.csv) · [Validation](Validation.json) · [A2.9 comparison](A2.9-report.md)

![Front panel and three sides of the Doseur stack](Preview.png)

| Board | Layers | Footprints | Vias | DRC violations / opens |
|---|---:|---:|---:|---:|
| Face | 2 | 182 | 129 | 0 / 0 |
| Engine | 4 | 394 | 408 | 0 / 0 |

## Assembly and panel

- Fit the six Alpha T18 single B100K controls, dual A10K headphones control, DW9 toggles, PJ301M12 mono jacks and PJ366ST stereo jack on Face F.Cu. Face B.Cu faces Engine F.Cu. Both boards have the same top edge in panel coordinates. Engine B.Cu faces the case.
- Face sockets J709 and J710 mate to Engine headers J711 and J712 respectively. Each strip has 36 contacts at 2.54 mm pitch. Both pin 1s are at the top. Match strip numbers and check for a one-pin offset before powering. The four physical strips supplement the 572 schematic parts. [Assembly.csv](Assembly.csv) lists KiCad origins and rotations in the shared front view, with the panel top left at zero. Use it to find parts with hidden silkscreen designators.
- On the rear, J704 takes CV, J705 feeds the send row, J706/J707 connect the rows and J708 is power. The −12 V end of J708 is toward the top, beside the **1 −12V** legend. Check the [rear connector pinout](../../../shared/circuits/Connector-pinout.csv) before attaching cables.
- **Use the A2.9 panel coordinates.** J703 remains at x 28.05 mm and y 112.58 mm, clear of the second row of RV701 contacts. The output windows are centred at y 106.40 mm, x 11.66 and 23.48 mm. The green and red LEDs sit 0.54 mm above and below each centre. The six channel rows stay at 16 mm pitch. The SVG is a fit study. Hole sizes and artwork still need a sample.
- The minimum front gap in the study is 0.48 mm between J702 and J703. The nominal 12 mm pot washer would extend 0.12 mm beyond the panel. Dry-fit smaller washers and two plugs together. Verify the stereo jack tongue, LED visibility, switch orientation, seating heights, header engagement, clipped leads and ribbon-cable depth. Choose final stack spacing with the parts fitted.
- The board runs from y 9.25 to 119.25 mm. All pads fit. The lowest Face fabrication graphic ends at y 118.63 mm. Its courtyard reaches 0.505 mm below the board. The Engine left IDC courtyard extends 0.175 mm past the edge. The drawn bodies fit inside the panel width and rail opening. Physical fit remains unverified.

## Routing choices

The first two-layer Engine trial retained hundreds of congestion conflicts. The final stack keeps the Face at two layers and uses a continuous In1.Cu ground plane on the Engine. F.Cu carries the main audio stages. B.Cu carries the six channel control amplifiers, supplies and rear headers. In2.Cu carries crossovers and ground fill. All four Engine layers and both Face layers have ground pours.

U708's two six-input summing nodes use adjacent resistor banks on F.Cu. Their total routed lengths including feedback are 18.97 mm and 18.27 mm, both without vias. The remaining VCA inputs, CV paths, meter drive and headphone returns need a crosstalk and stability check under load. A connected ground plane alone cannot establish the noise floor.

Rails use 0.50 mm trunks. Each of the 36 [local bypass paths](Bypass.csv) uses a direct 0.22 mm connection on its IC side, at most 2.325 mm. The last column gives distance to the nearest ground via or plated contact, a geometric proxy for the return. Check C419 and C619 in particular. Signal tracks and ground links use 0.15 mm with 0.15 mm minimum spacing. Vias are 0.50/0.25 mm. The minimum measured drill-edge gap to an SMD pad is 0.2849 mm on Face and 0.295 mm on Engine.

As a pessimistic trace-only estimate, assume 1 mΩ per square and put the full idle rail current through every segment on that rail, including branches, protection feeds and bypass necks. The reported copper lengths then give about 64 mV at 111 mA on +12 V and 36 mV at 77 mA on −12 V. This calculation excludes connectors, vias, protection devices, ferrites and added LED and headphone load. Measure both rails at the farthest row during a simultaneous full-level test. Check the [headphone thermal and overload cases](../../../shared/circuits/README.md) with the actual enclosure before release.

## Check or rebuild

The [checker](../../../shared/tools/stack/check.py) runs schematic ERC and both native DRCs with zone refill, all track errors and native schematic parity against each board’s subset of the circuit. It reads a fresh XML export, compares the assembled pair to the schematic by reference, value, footprint and all 1,532 numbered pads, then compares the net and XY of all 72 mating contacts. Each project carries a physical hole-clearance rule. An independent pad-polygon check includes same-net vias. The report records both native file and track/via hashes.

Run from `mixers/` with KiCad 10 and a C++17 compiler. The first command refreshes the report and tables from the saved PCBs. The last command builds another pair in a new directory from the placement table. KiCad generates new UUIDs for that copy. The optional `--place` switch experiments with a fresh placement.

```sh
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" shared/tools/stack/check.py
python3 shared/tools/stack/panel.py
"$kp" shared/tools/stack/build.py /tmp/bmix-p1-review
```

The two board projects share one logical schematic. Updating either board directly from the full Doseur schematic would import the other board's parts. Use the split generator for circuit changes and review [layout.py](../../../shared/tools/stack/layout.py) when adding parts or crossing signals. Recheck after any board edit. For fabrication files see [P2](../B-MIX-P2/README.md) and [P3](../B-MIX-P3/README.md). Hardware measurements and audio tests are still outstanding.
