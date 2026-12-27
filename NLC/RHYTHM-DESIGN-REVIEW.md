# Rhythm design review / 110 mm revision

The three rhythm boards now use the approved **110 mm** electronics height. Bindubba is rerouted around the NLC control arrangement at **28 HP**. Beat Freqs and Divide & Conquer remain **8 HP**. The seven-module circuit/layout corrections and shared via guards are committed in `d259446`; their electronics are unchanged by this artwork revision.

The earlier rail-height, via-in-pad and divider-label defects are corrected in CAD. **These are A0 prototypes, with no hardware qualification.** The 110 mm revision's boards, reports and export hashes are recorded in [its revision evidence](validation/rhythm-nlc-layout-review.json). That file predates the Divide & Conquer /7, Bindubba slew CV and capacitor-value corrections below and the later panel re-exports; current hashes are in each module's `validation/fabrication-files.json` and in [collection-checks.json](validation/collection-checks.json). The [earlier review](RHYTHM-DESIGN-REVIEW-HISTORY.md) retains the original findings, measurements, source comparisons and negative-control evidence.

## Findings and disposition

| Finding | Current disposition |
| --- | --- |
| 113 mm boards exceed the general rail-fit envelope | All three native outlines are 110.0 mm at panel y = 9.25–119.25 mm. Pads fit the boards and fitted bodies fit their height/panel-width envelopes. Native measurements are hash-bound in each `validation/mechanical-envelope.json`. Actual case insertion, cables and assembly depth still require dry fitting. |
| Vias in SMD solder pads | No failing vias on the final boards. The native custom rule and independent outward pad-polygon measurement retain a 0.15 mm minimum hole-edge-to-pad clearance. Shared export/collection guards reject stale or failing evidence. |
| Shared guard and seven-board delivery | Delivered together in `d259446`. The guards remain active during the current reroute and exports. |
| Divide & Conquer `64`, `128`, `256` glyph collisions | Legends use explicit character gaps on the inner side of the jack columns. Native/plot and preview inspection cover the final artwork. Closely paired LED rings retain drill clearance. A real 1:1 print and assembly fit remain prototype checks. |
| Output resistor rating too low | The 35 affected Bindubba/Divide & Conquer series resistors now use C4410, 1206, 0.25 W, with revised footprints and routing. Values are unchanged. The [1206 revision](OUTPUT-RESISTORS-1206.md) checks ground-short power and thermal derating; the native-netlist/BOM check now covers all 97 collection outputs. |
| Divide & Conquer /7 feedback taken from /Q instead of Q | Found after the 110 mm revision, and missed by both earlier reviews. The ratio was correct but /7 rose half a clock late. U9 pin 8 now connects to U8 pin 1, as on NLC's schematic and PCB. Only the DIV7 and SEVEN_NB copper changed: one via moved, and the via count stays at 160. `check_rhythm_logic.py` now also requires /3, /5 and /7 to rise with the input clock, and rejects the old netlist. See the [circuit review](modules/divide-and-conquer/circuit-review.md). |
| Bindubba slew CV switch contacts grounded | Found after the 110 mm revision, and missed by the earlier reviews. NLC leaves the J31/J32 switch contacts open; ours were grounded, which weakened the unpatched slew control. Both contacts are now open and the local ground tracks go to the jack sleeves instead. Three track segments fewer, no via moved. `check_rhythm_logic.py` now rejects a grounded contact. See the [circuit review](modules/bindubba/circuit-review.md). |
| Bulk capacitor value | C901/C902 on all three boards read 10u 50V, while the BOM note and example part are 25 V. They now read 10u 25V, like the other seven modules. Footprints are unchanged. |
| Missing paste exports | All current electronics ZIPs include F.Paste and B.Paste. |

## Circuit preservation and Bindubba routing

The 110 mm Bindubba change preserved all **244 references, values, footprints and connected pins**; the slew CV contacts and capacitor values above changed later. Native XML/PCB audit reports no mismatch and no opposite-side lead/body intersection. The six TL072s, asymmetric CD4029 presets, row/column selectors, output dividers and NSL-32 slew circuits remain as documented in its [circuit review](modules/bindubba/circuit-review.md). Both power rails retain their series protection and visible rear −12V marking.

Controls use NLC's 22 mm square pot grid, gate columns at x = 97 / 115 mm on 12 mm pitch, paired X/Y inputs below and the separate right-hand slew/CV strip. The left grid is shifted 0.95 mm inward from rounded NLC coordinates to clear the selected Alpha bracket lands. This remains a new matched PCB/panel pair, not a drop-in panel for an NLC board.

| Bindubba sensitive net | Final length | Vias |
| --- | ---: | ---: |
| CV_SUM | 13.376 mm | 0 |
| CV_REINV | 6.874 mm | 0 |
| SLEW1_CAP | 9.407 mm | 0 |
| SLEW2_CAP | 16.813 mm | 0 |
| X_CLOCK_LOGIC | 11.614 mm | 0 |
| Y_CLOCK_LOGIC | 9.503 mm | 0 |

All six paths are fixed before general routing and verified on the final copper. Twenty local bypass connections remain direct on the rear; the largest supply-pin-to-capacitor pad distance is **2.7735 mm**. All 28 planned local return vias reach filled front ground. There are 36 ground vias in total. Supply tracks are 0.50 mm except the short fixed 0.30 mm local connections; there are no unlocked narrow supply segments on this Bindubba revision.

| Module | Total vias | Conservative minimum hole-to-SMD-pad gap | Longest local bypass pad distance |
| --- | ---: | ---: | ---: |
| Beat Freqs | 156 | 0.1500 mm | 2.3005 mm |
| Bindubba | 340 | 0.1515 mm | 2.7735 mm |
| Divide & Conquer | 160 | 0.1538 mm | 3.0810 mm |

The via measurement uses ERROR_OUTSIDE polygons at 0.001 mm, zero comparison tolerance and downward-rounded reporting. Beat's 0.1500 mm minimum passes the geometric rule but has little nominal margin; it is not a manufacturing-tolerance qualification. Native ERC, electronics DRC, schematic parity and panel DRC are zero, with zero unrouted items. Rhythm logic and resistor-rating checks remain part of the final collection validation.

## Panel artwork and remaining checks

All ten panels use individual mechanical/signal illustrations from our [Blanks de dingue-derived family](PANEL-ARTWORK.md). Nine retain their earlier control centres; Bindubba adopts the NLC arrangement. NLC credit, HP widths and rail slots remain. Panel feature, native clearance, plotted Gerber/drill and fixed-rail checks accompany the new exports.

No board has been powered or assembled. Before a batch: dry-fit exact controls, formed NSL-32 leads, washers, spacers, cables and chosen rails; use current-limited power-up; measure reverse-cable protection, output-short heating and rail current. Beat Freqs needs coincident-clock/pulse-width tests; Bindubba needs jump timing, CV settling and real vactrol slew measurements; Divide & Conquer needs ratios, phase, duty cycles and clock limits on the purchased CMOS parts. Passing CAD and ideal logic checks do not establish those behaviours.
