# Doseur P5.1 · A2.10 · 10 HP

Run `python3 tools/gerbers.py doseur-main-set` from the repository root to create the electronics ZIP. [Faceplates](../../production/README.md) are separate bare jobs.

[**Factory files**](../../production/sets/doseur-main-set) · [BOM](../../production/sets/doseur-main-set/BOM.csv) · [Top placement](../../production/sets/doseur-main-set/CPL.csv) · [Panel preview](Preview.png) · [Rear probe map](Test-points.svg) · [Rear render](Rear.png)

[Separate front panel files](../../production/faceplates/doseur) · [Front and hardware](../../docs/panels/PREPARATION.md) · [Front checks](FrontPanel/Validation.json)

**Order five copies of the single panel for five mixers. Use the P5.1 Face with the P5 Engine.** P5 changes the stack assignments. Mating it with P4 can ground an output or LED drive. The boards use straight unkeyed connectors, so check pin 1 on all four before applying power.

[Face](Face/Face.kicad_pcb) · [Engine](Engine/Engine.kicad_pcb) · [Order panel](Panel/Panel.kicad_pcb) · [KiCad schematic](Schematic/B-MIX.kicad_pro) · [Schematic PDF](Schematic/B-MIX.pdf) · [Validation](Validation.json)

## P5.1 headphone layout

Pair this Face with the **P5.1 front and P5 Engine**. The six channel knobs stay at X = 44.60 mm. The larger PJ366ST is below them at (44.60, 113.10), 16.55 mm right of its previous position. RV701 moves to (29.80, 113.80), pins upwards. The earlier Face and decorative front have the opposite arrangement. Check for **DOSEUR P5.1** on the Face silkscreen and J703 at the far right. Use the electronics ZIP marked **P5.1** for this front. Use the ZIP and both CSVs from the same revision.

The signal path and parts list are unchanged. U709, C708, C734, C735 and R745–R750 move with the controls. Both output traces stay on the rear copper, 3.10 mm left and 5.33 mm right from the series resistors to J703. Dry-fit a stereo plug, RV701 pointer, washers and the neighbouring Send before soldering.

## P5 changes

The circuit checks use the production schematic directly. Both raw power feeds have parallel vias. TP2 moved onto the existing −12A track and now clears TP21 by 3.20 mm edge to edge. OK_L clears the J602 locating hole by 0.320 mm. All test pads have courtyards and missing courtyards fail DRC. The panel tooling matches the updated expander panels. The order now specifies Basic 1% resistors at 34 switch, filter and meter positions.

On P5 the CV and row ribbons can cover the centre pads. Probe with the signal ribbons unplugged when necessary. The power cable can remain fitted.

## Order and build

Use a customer-supplied panel with two different designs and one top-side [JLCPCB Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Choose 115.46 × 110 mm, four layers, 1.6 mm FR-4, standard stackup and green solder mask. The two 49.73 × 110 mm boards share 5 mm outside rails, three 2 mm routed gaps, seven 5 mm bridges, 45 mouse-bite holes, three 2 mm tooling holes and three 1 mm top fiducials 3.85 mm from the edges. Do not nest or mirror this panel again.

* **Left half** is the Face viewed from its rear, with 147 machine parts. **Right half** is the Engine front, with 373 machine parts. Both sets share the same top stencil. The [render](Preview.png) shows fitted hardware too. Only the 520 placements in the CPL go to the factory.
* Check the supplier preview for 520 top placements and no bottom placements. Look at pin 1 on U710, Q703 and Q704 and verify U712 input on +12A, output on +5C and tab on ground. The [catalog](Catalog.csv) lists the actual MPN for each order code. BOM comments distinguish 1% and 0.1% resistors of the same value. Check that the supplier keeps these six lines separate. The seven changes from cd4e2b3 remain in force, including C727384 on Q704, C110543 on U710 and C58069 on U712. Keep C141561 on Q703. Confirm stock and any minimum purchases when quoting.
* Support the boards and cut the bridges before fitting headers. Trim the stubs flush, especially by the IDC sockets and pot hardware. Avoid flex near ceramics. The nearest machine-part envelopes are 7.93 mm from a Face bridge and 2.71 mm from an Engine bridge.
* Use the [hand list](Hand-fit.csv) and [Engine](Engine/Engine-assembly.svg) and [Face](Face/Face-assembly.svg) assembly maps. Solder U701, U704 and U706 first under magnification. Each SSI2164 has at least 1.03 mm to the nearest reflow pad. Inspect the 16 hand-fitted 0402 LEDs before installing the front hardware. Channel cathodes point left. The four output cathodes point up, green to the left of red in each window.
* Fit ordinary straight single-row 1×36, 2.54 mm through-hole connectors. Use **8.5 mm female sockets** at J709/J710 on the Face rear and **2.5 mm male headers** at J711/J712 on the Engine front. Match square posts and receptacles and check insertion length on the actual pair. Fully seated housings give an **11.0 mm nominal PCB gap**. Both rows support the stack without spacers. C712/C715 stand 5.4 mm tall, leaving 5.6 mm nominal opposite. Keep protruding control leads short, aim for 1.5 mm or less, and check clearance over U712, capacitors and rear cable headers.
* Dry-fit the Alpha T18 singles and dual, DW9 ON-OFF-(ON), mono Thonkiconns and stereo headphone jack using the front panel as a jig. Check seating before tacking. All 59 [plated slots](../../../hardware/README.md) remain lengthened, with 45 at 2.10 × 1.00 mm and 14 at 2.30 × 1.10 mm. The minimum nominal ring is 0.25 mm.

## Probing a stacked module

Stand the mixer upright outside the case and look at the **Engine rear** with J708 at the lower left. Use the [bench map](Test-points.svg) or the [coordinates](Core/Test-points.csv). Read **X from rear left mm** and **Y from top mm** from the finished board edges. The other X column is for KiCad's front view. Route the keyed ribbon toward the left edge, clear of TP5 and TP6. The layout reserves the entire strip from that edge to x = 14.03 mm between y = 68.25 and 95.45 mm. Check the actual plug and ribbon bend before applying power.

* Connect the ground clip to TP4 with power off. TP1–TP3 read +12A, −12A and +5C. TP5 and TP6 read RAW_P and RAW_N on the connector side of Q703 and Q704. The two 0.15 mm raw sense branches carry probe current only.
* TP7 and TP8 are the left and right buses. TP11–TP22 are VC1L, VC1R through VC6L, VC6R in channel order. Each pad has its number and signal printed horizontally. All 20 lands are 1.50 mm in diameter, including TP6. The closest exposed copper is at least 1.55 mm away, from TP22 to J712, using conservative pad rectangles.
* Use a stereo breakout at **J703** on the front panel. TP9 is PH_L at the tip, TP10 is PH_R at the ring and the sleeve is ground. Both nets end on Face. Removing the two stubs leaves the headphone paths and all 72 stack contacts intact.
* The rear pads have copper and a mask opening only. No paste, parts, placement or front duplicates. The exported bottom mask was checked against every pad and tooling opening. The CPL matches 5469cda byte for byte. All 1,296 stencil apertures match. Compared with 5469cda, the factory panel removes 20 mask openings on top and two on the bottom and adds 20 on the Engine bottom.

## Resistor tolerances

The [factory generator](../../shared/tools/p5/factory.py) checks each order against P4 R3. It allows only the following [Basic parts](../../shared/tools/p5/basic.csv) on P5. In the table, x is the channel number from 1 to 6.

| 0402 value | Basic 1% | References per mixer | Purpose | Retained 0.1% |
|---|---|---|---|---|
| 10 kΩ | 12 × [C25744](https://jlcpcb.com/partdetail/C25744) | Rx20, Rx23 | Switch pull-ups and knob filters | 53 × C190095 |
| 20 kΩ | 14 × [C25765](https://jlcpcb.com/partdetail/C25765) | Rx13, Rx14, R731, R739 | Meter detector feeds and attack resistors | 27 × C705630 |
| 100 kΩ | 8 × [C25741](https://jlcpcb.com/partdetail/C25741) | Rx16, R733, R741 | Meter dividers | 40 × C852472 |

All 34 are machine-placed. The [56 hand-fitted parts](Hand-fit.csv) per mixer stay the same. The audio sums, VCA stages, knob taper and overload threshold keep their precision parts. Check switch timing and meter response on the prototype. The estimated parts saving is about $3 per five mixers at the December 2026 prices. The three precision reels still incur their loading fees.

The [family sourcing review](../../docs/Sourcing.md) also changed the supplier codes at 38 P5 positions at the same ratings. C713/C716 use Samsung C39232, the twelve Cx01/Cx06 positions use Walsin C301964 and the 24 Rx02/Rx03/Rx08/Rx09 positions use Viking C5266108. For matching quantities of all three modules, use the [six-board order](../../production/sets/doseur-set/README.md).

## Cost for five mixers in USD

| Build | Economic orders | Charged loads | Assembly fees | Estimated bare boards | Fees + bare boards |
|---|---:|---:|---:|---:|---:|
| P4 R3, separate 2- and 4-layer carriers | 2 | 23 | $100.37 | $25–40 | $125.37–140.37 |
| P5, one four-layer panel | 1 | 18 | $83.49 | $35–60 | $118.49–143.49 |

The [rate table](https://jlcpcb.com/help/article/pcb-assembly-price) gives $8.18 setup, $8.18 for a second design on one panel, $1.53 per stencil, $3.07 per Extended load and $0.0016 per SMT joint. Both options have 6,465 joints. The [Preferred waiver](https://jlcpcb.com/help/article/pcb-assembly-faqs) and the shared common-parts BOM explain why these figures differ from Fable's $134.14 and $111.12 comparison using 34 and 27 loads. P5 has 20 Basic, 5 Preferred and 18 Extended order codes.

**P5 saves $16.88 in assembly fees.** It also replaces four Samtec parts per mixer with plain strips. The [cost sheet](Cost.csv) carries forward the independent review's bare-board ranges. Get a quote before ordering. If the panel costs over $16.88 more in bare PCBs, the assembly saving alone no longer covers the difference. Components, excess quantities, hand work, shipping and taxes are excluded.

## Routing and production checks

P5 starts at P4 R3, eb451d7. The [production schematic](Schematic/B-MIX.kicad_pro) and [14-page PDF](Schematic/B-MIX.pdf) include the Stack sheet. The frozen 61a5e44 netlist check covers all 1,532 circuit pins, 20 probe pins and 144 stack pins. TP11–TP22 now carry channel-specific values. The same generator produces all six channel pages. J709–J712 remain the only added symbols. See the [stack table](Core/Stack.csv), [board allocation](Core/Assembly.csv), [probe map](Test-points.svg) and [validation report](Validation.json).

| Board | Layers | Track mm | Vias | GND vias | DRC / opens / parity | Hand parts |
|---|---:|---:|---:|---:|---:|---:|
| P4 R3 Face | 2 | 2698.166 | 269 | 160 | 0 / 0 / 0 | 46 |
| P5 Face at 5469cda | 4 | 2531.535 | 281 | 171 | 0 / 0 / 0 | 46 |
| [P5.1 Face](Face/Face.kicad_pcb) | 4 | 2461.909 | 291 | 181 | 0 / 0 / 0 | 46 |
| P4 R3 Engine | 4 | 5886.112 | 617 | 283 | 0 / 0 / 0 | 10 |
| P5 Engine at 5469cda | 4 | 6038.647 | 642 | 291 | 0 / 0 / 0 | 10 |
| [P5 Engine](Engine/Engine.kicad_pcb) | 4 | 6061.367 | 646 | 291 | 0 / 0 / 0 | 10 |
| P5 panel at 5469cda | 4 | 8570.182 | 923 | 462 | 0 / 0 / 0 | 56 |
| [P5.1 factory panel](Panel/Panel.kicad_pcb) | 4 | 8523.277 | 937 | 472 | 0 / 0 / 0 | 56 |

KiCad 10.0.5 passed ERC and zone-refilled DRC with schematic parity. For each half the check marks the other half off-board in a temporary schematic. For the panel it generates a connectivity-only schematic from the exported design, independently splits the nets by the P4 R3 board allocation minus TP9 and TP10 and re-exports all 1,696 pin assignments before DRC. This models the electrical separation before the headers mate. A separate transform check compares traces, vias, pad centres, drills, sides and zone outlines with the two standalone boards. Face In1 becomes panel In2 when flipped. Only the rail tooling is board-only.

P5.1 moves two hand-fitted controls and ten machine placements relative to the preceding P5. The 576 parts retain their footprints, sides and pad nets. Measured via-hole to SMD land minima are 0.2849 mm on Face and 0.2750 mm on Engine. Every one of the 381 signal vias is within 2.93 mm of a ground via or pin. The order checks cover 1,293 numbered machine pads, 1,296 stencil apertures, all slot centres and sizes, the 20 probe openings and the supplier pad rotations. All 520 rotations and 448 part codes agree with the transformed R3 order. The other 72 comprise 34 Basic resistors and 38 same-grade substitutions listed above. Relative to transformed P4 R3, R110, R310 and R510 also moved, for 13 placements in total.

### Supply copper near the VCAs

On the Engine, the In2 ±12 V pours now step around U701, U704 and U706. The routed feeds, vias and In1 ground shield stay in place. The factory check rejects filled ±12 V copper under any of the three packages, twelve input pads or their full-width tracks, including on the panel. The [field model](../../docs/reviews/out/doseur-vca.csv) gives a maximum of 2.582 fF on the five previously crossed inputs, down from 2.584 fF. The largest value across all twelve is still 5.040 fF at U706D.

The [track check](../../docs/reviews/out/doseur-power.txt) reaches all 29 positive and 26 negative rail pads from the bead outputs with no contribution from pours. It assumes 35 µm outer and 17.5 µm inner copper and 0.5 mΩ per layer change. Concentrating the entire typical idle current on the most resistive path to an IC gives 18.1 mV at +111 mA and 12.3 mV at −77 mA. These estimates exclude protection devices, beads and connectors. Measure droop and feedthrough under load on the prototype.

### Independent findings

| Finding | Disposition and measured result |
|---|---|
| MX-1, MX-16 | Agree. The Stack sheet makes all 144 connector pins visible to parity. Both nets and positions match on all 72 contacts. |
| MX-2 | Agree. Both spacer holes removed on each PCB. No spacer hardware. |
| MX-3 | P5 prints 65 references on Face and 60 on Engine, 1.0 mm tall with 0.15 mm strokes. The two retired probe numbers appear in the bench guide. |
| MX-4 | Agree. A21, A23, A26 and A28 now carry ground. C25/C26 carry OK_R/RED_R and C30/C31 carry OK_L/RED_L. The final same-layer check finds no parallel meter/output segments at edge gaps up to 0.45 mm. |
| MX-5 | Agree. PK_L passes south of the left bus input. Projected rear-to-In2 clearance at the former crossing is 1.45 mm. |
| MX-6 | Agree. POST4L moved from (15.70, 76.00) to (14.845, 74.99) in panel coordinates. It clears R508 pad 1 by at least 1.02 mm. POST3L steps around it. |
| MX-7 | Agree. Rerouted all six N_R approaches and shifted R110, R310 and R510 left 0.15 mm. Minimum front copper gaps to the corresponding inverting nodes are 0.391, 0.718, 0.391, 1.623, 0.391 and 0.245 mm. |
| MX-8, MX-9 | Agree. Both finished boards have a dedicated In1 ground plane. Engine In2 adds −12A, +12A and +5C pours up to y = 99.5 mm, leaving the bus area and all three SSI2164 input regions clear of supply pours. Face In2 adds a +5C pour. These pours supplement the routed feeds. |
| MX-10 | Agree. [Production rules](https://jlcpcb.com/capabilities/pcb-capabilities) use 0.15 mm trace, spacing, silk clearance and plated-pad ring, 0.28 mm plated-hole clearance, 0.20 mm via and NPTH clearance and 0.25 mm hole separation. No exclusions or reduced severities. J705–J707 shift 0.027 mm left to give the pin-1 marks 0.156 mm to the stack pads. |
| MX-11, MX-12 | Agree. One customer panel with two designs, ordinary headers and all factory placements on top. Confirm the final JLCPCB preview. |
| MX-13 | Agree. Side-by-side pairs at y = 106.40 mm, x = 11.12/12.20 and 22.94/24.02 mm, within the two 2.5 mm windows. P5.1 puts J703 at x = 44.60 mm. All 36 panel centres pass. |
| MX-14 | Agree. With R750 relocated, the minimum through-hole pad to SMD pad gaps are 1.128 mm at J702, 0.810 mm at J703 and 0.695 mm at RV701, including its tabs. |
| MX-15 | Already handled by cd4e2b3. See the subsequent [sourcing changes](../../docs/Sourcing.md). |
| MX-17 | Agree. A31/A32/A33 now carry OUT_L, GND and OUT_R. OUT_R is beside BUS_L, so include this pair in stereo separation tests. |

### Reference placement

The production audit compared each text bounding box with same-side footprints that have printed references. It found 33 of 127 closer to another part on 5469cda and **0 of 125** here. The envelopes for D702, D704, D705, D706, U502 and FB701 tie at zero distance. The printed strokes clear all pads and body outlines. For the seven priority labels, the minimum advantage over the next named part is 0.159 mm at FB701, measured from the ink envelope to the actual pad and body rectangles. See the per-reference margins in [Validation.json](Validation.json). FB701 uses a slightly condensed 0.60 mm character width to fit beside J708.

### Audio evidence and first build

Start J703 tests with stereo dummy loads of 32 Ω or higher. At 16 Ω the full-volume square-wave estimate exceeds the driver's junction limit with a high-value pot. See the [thermal assumptions and VCA field checks](../../docs/reviews/Doseur-P5-P1.md).

The [field comparison](Core/Coupling.csv) includes Fable’s P4 baseline at **29586de**, the original P5 at **5469cda** and the saved P5 boards with rear access. The [raw capacitances](Core/Rear-fields.csv) cover 52 Engine and four Face nodes for both P5 versions, keyed by board SHA-256 prefix. The solver uses a 2 mm margin and relative permittivity 4.4. The mesh is 0.05 mm except for the U502D and U602D positive inputs at 0.075 mm, matching the independent study. The gain estimate is 20 log₁₀(2πfRC). The frequency is 20 kHz. A blank pF entry means the solver reported no coupling above 0.00002 pF or the comparison predates that check. The model omits connector bodies, component parasitics and the assembled stack.

| Coupling estimate at 20 kHz | Reviewed P4 | P5 at 5469cda | P5.1 |
|---|---:|---:|---:|
| Worst other-channel or bus signal into 12 VCA inputs | −104.38 dB | −104.39 dB | −104.39 dB |
| Worst coherent supply sum over six I/V nodes per side | −82.41 dB | −82.42 dB | −82.42 dB |
| PK_L to U708B positive input | −73.38 dB | −126.51 dB | −126.51 dB |
| POST4L to U501C inverting input | −79.03 dB | −101.07 dB | −101.07 dB |
| Worst N_R leakage into its own I/V node | −84.82 dB | −94.37 dB | −94.37 dB |
| BUS_L to U708D positive input | — | −88.02 dB | −87.91 dB |
| BUS_R to U708B positive input | — | −91.27 dB | −91.27 dB |
| Worst headphone feed to opposite feed | — | −88.91 dB | −98.39 dB |

The four Face fields were solved again after moving the headphone controls. The 52 Engine fields are retained for the identical Engine file. The two feed-to-feed estimates with 8.5 kΩ are −100.96 and −98.39 dB. They cover board capacitance only.

TP7 taps the lower BUS_L via at the bottom of the Engine. This keeps the pad away from the U708D positive input trace. That path increased by 0.11 dB relative to 5469cda. The −12A right-bus sum changed from −87.07 to −88.70 dB. The +12A left-bus sum changed from −91.61 to −91.63 dB. The +5C left-bus sum still dominates. The largest same-channel mute path is channel 5 left at −85.7 dB. The longest VCA input is 3.566 mm. The SSI2164 feedback branches and bypass returns pass the original checks.

Before first power, verify that the two rows are fully seated, the panel aligns and all leads clear the opposite board. Check resistance to ground and power polarity. Use a current-limited supply, check TP1–TP6 and measure U712 temperature under maximum LED and headphone load. Use dummy headphone loads. Measure stereo separation, mute feedthrough including channel 5 left, LED clicks and U710 threshold under normal and clipped inputs. Exercise the ribbon connectors and inspect the unsupported stack for flex. No supplier acceptance, physical fit, audio measurement or listening test has been completed.

## Reproduce

Run from the mixers directory with KiCad 10 and ngspice on PATH. The engineering changes in shared/tools/p5/Face.json, Engine.json and Rear.json use front-panel millimetres, positive Y down. The board generator consumes the [saved P4 R3 carriers](../../archive/README.md#p4-build-inputs) and asserts that every removed item exists. The panel geometry follows the turnover approach in 0c8162a. To check the saved boards and regenerate only the factory outputs, run the factory.py line.

```sh
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
work=$(mktemp -d)
python3 shared/tools/p5/design.py
"$kp" shared/tools/p5/boards5.py "$work"
"$kp" shared/tools/p5/panel.py "$work"
"$kp" shared/tools/p5/factory.py
"$kp" ../hardware/check_panel_parts.py modules/doseur/Face/Face.kicad_pcb
python3 shared/circuits/Checks/verify.py
python3 shared/circuits/Checks/operating_points.py
checks="$PWD/shared/circuits/Checks"
(cd "$work" && python3 "$checks/linked.py")
kicad-cli pcb render --quality high --width 1800 --height 1720 --zoom 1.06 --background opaque -o modules/doseur/Preview.png modules/doseur/Panel/Panel.kicad_pcb
kicad-cli pcb render --quality high --width 980 --height 1950 --side bottom --zoom 1.01 --background opaque -o modules/doseur/Rear.png modules/doseur/Engine/Engine.kicad_pcb
```

The original probe comparison below refers to the copper at 61a5e44. The optional field study needs Git history through 5469cda. It reuses the node list and mesh spacing in Core/Rear-fields.csv, exports a classification netlist and re-solves both P5 layouts. It checks the original P5 numbers at the published precision and carries the historical P4 columns forward. Run `OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 uv run --python 3.13 --with numpy --with scipy python shared/tools/p5/coupling.py docs/reviews "$kp"` from mixers in a Git checkout. Recalculate after a routing change. KiCad can reorder Gerber operations and vary zone vertices at refill. Use the board hashes in Validation.json to identify the plotted revision.
