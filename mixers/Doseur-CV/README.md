# Doseur CV P1 · 8 HP balance and VCA controller

[Factory Gerber ZIP](Order/B-CV-P1-Gerbers.zip) · [Machine BOM](Order/BOM.csv) · [Top placement](Order/CPL.csv) · [Build guide and schematic](Build.pdf) · [Hand assembly](Hand-fit.csv)

[Face](Face/Face.kicad_pcb) · [Engine](Engine/Engine.kicad_pcb) · [Order panel](Panel/Panel.kicad_pcb) · [KiCad schematic](Schematic/B-CV.kicad_pro) · [Rear view](Rear.png) · [Validation](Validation.json)

Prototype for Doseur P5. The A2.9 circuit at 50dff7c supplies 218 parts and 578 pins. P1 adds four stack connectors and 18 test pads. 158 passives use the smaller P5 footprints. The original component values, circuit connections and cable pin numbers are unchanged.

**Before ordering**, review the [VCA resistor and BAL limits](../docs/reviews/Doseur-P5-P1.md). Keep the VCA input at 0 to +5 V for bring-up. The six 0402 input resistors have almost no power margin at sustained −12 V.

![Top of the Economic assembly panel](Preview.png)

## Build

One 95.14 × 110 mm panel holds two 39.57 × 110 mm four-layer boards. Specify two designs, 1.6 mm FR4, tented vias and top-only Economic assembly. The left half is Face rear and the right half is Engine front. Tooling uses three 2 mm holes, three 1 mm fiducials 3.85 mm from the edge and nine breakaway tabs. Check the preview before paying. Upload the ZIP, BOM and CPL together. The front metal panel is separate.

| Half | Track | Vias | GND vias | Placed | Hand |
|---|---:|---:|---:|---:|---:|
| Face | 495 mm | 213 | 201 | 18 | 20 |
| Engine | 2,343 mm | 331 | 217 | 180 | 4 |

Fit plain 2.54 mm 36-way and 12-way rows. J710 and J712 run across the bottom. Fit 8.5 mm sockets J709 and J710 on Face rear, 2.5 mm male headers J711 and J712 on Engine front. Match square pads at both ends using the [pin map](Core/Stack.csv). No spacers. The nominal 11 mm gap leaves 3.6 mm above a 5.4 mm capacitor opposite a pin trimmed to 2 mm. Dry-fit headers and cables before soldering.

Fit six Thonk Alpha 9 mm T18 single B10k pots and twelve Thonkiconn PJ301M-12 jacks. J701 goes to Doseur J704 over a straight 26-way ribbon. J702 takes Eurorack power. The negative rail is unused. The two clamp types have different pin functions. D101 and its repeats are series pairs. D102 and D103 and their repeats are common-anode pairs. Power pin 1 is the red stripe. Mount all IDC bodies on the rear.

## Routing and checks

The Face clamps the external signals close to the jacks. Each Engine channel keeps one TLV9064 with its feedback networks. All 30 sensitive amplifier input nets stay on one surface with zero vias. TP1–TP6 cover the supplies, ground, VMID and VKNEE. TP7–TP18 expose the twelve commands.

In2 on Face and In1 on Engine carry only ground. Non-ground vias have a ground return within 2.8 mm. [Rail widths](Core/Engine-Rails.csv) include the sub-0.5 mm local connections. Raw positive input tracks are 0.8 mm. Every [Engine bypass](Core/Engine-Bypass.csv) has a direct component-side connection under 2.28 mm and a ground return within 0.81 mm.

- [x] KiCad ERC, filled-zone DRC, parity on each half and panel, every stack pin and 18 front-panel sites. No open nets.
- [x] Independent exposed-pad drill check, panel-to-half geometry, 48 plated slots, top paste flashes and rear openings. [Probe coordinates](Core/Test-points.csv) use the front-view datum. Minimum gap to exposed copper is 1.65 mm.
- [x] [Field model](Core/Coupling.csv) with supplies included, 2 mm margin and 75 µm lateral mesh. The model omits components, cables and solder mask. Values are simulated capacitances. See [reproduction](../shared/tools/expand/README.md).
- [x] [Supplier listings](Core/Stock.csv) checked on 22 December 2026. All [catalog entries](Catalog.csv) showed stock then. Part numbers in BOM govern where schematic family names differ.
- [ ] Recheck stock, preview pin 1 and polarity at JLCPCB, and confirm the panel and slot interpretation. Use the placement pages for small passives and other ambiguous silkscreen references.
- [ ] Independently review and physically verify the gap, ribbon exits and rear probe access. Sweep BAL to −5 V at full left with VCA open, then at 2.5 V. The model predicts −0.61 V at GR for the extreme input. Verify the left command recovers within 5 mV.
