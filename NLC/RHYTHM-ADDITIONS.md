# Rhythm additions / 2026-12-21

**Current revision:** the three electronics boards are now 110 mm tall, and Bindubba uses NLC's control layout at 28 HP. Via guards and the seven revised modules are committed in `d259446`. Divider labels are spaced, and all ten panels have new artwork. See [RHYTHM-DESIGN-REVIEW.md](RHYTHM-DESIGN-REVIEW.md) for current evidence and the earlier defects. Hardware remains untested.

Three new NLC-based A0 engineering prototypes join the existing seven: **Beat Freqs 8 HP, Bindubba 28 HP and Divide & Conquer 8 HP**. The collection is **110 HP**. All three are native KiCad schematic / two-layer electronics / matched FR-4 panel pairs with NLC front credit and the established MODUL.ARCORE black, ENIG gold and white DIN artwork.

This review covers the three additions. [REVIEW-FOLLOWUP.md](REVIEW-FOLLOWUP.md), [LAYOUT-REVISION.md](LAYOUT-REVISION.md) and [DESIGN-REVIEW.md](DESIGN-REVIEW.md) retain the history and measurements of the previous seven modules; their electronics are unchanged by this later rhythm revision; all panel artwork is refreshed.

## Source choices

- [Beat Freqs](modules/beat-freqs/circuit-review.md) follows the October 2022 BEAT FREQS circuit. Since 2026-12-23 its CD40193 is the wide SO-16 CD40193BNSR, hand-soldered on the rear after reflow; the CD4555s are narrow SOIC-16. Unused preset data inputs are tied low. The RC pulse-shaping values and output divider/LED values remain as drawn.
- [Bindubba](modules/bindubba/circuit-review.md) preserves the asymmetric counter preset feedback, 4×4 matrix and two vactrol slew stages. Six TL072s follow the source BOM; resistor/diode counts follow the actual schematic where the BOM disagrees. NSL-32 footprints replace unspecified homemade vactrols, requiring lead forming and a measured slew-capacitor choice. Print its fit sheet on A3 at 100%.
- [Divide & Conquer](modules/divide-and-conquer/circuit-review.md) follows the source feedback topology, with two TL072s and 1k/1k output pairs per the version 4 BOM/PCB. Its CD4070 uses TSSOP-14. All binary and fractional/odd outputs are labelled, and the main clock normals to the three odd-section inputs.

Official build/BOM and panel PDFs are saved unchanged in each module's reference directory; manufacturer logic/vactrol datasheets are in [shared references](reference/datasheets/README.md). [reference-index.json](reference-index.json) records their URLs and hashes. The generated BOMs describe **our** exact packages and quantities; the NLC BOMs cannot be substituted without checking the differences.

## Validation and layout

All three have **zero ERC, electronics DRC, panel DRC, unrouted and schematic-parity findings**, without exclusions or relaxed minimum rules. Independent native-netlist audits report no value, footprint or connected-pin mismatch, confirm both protected rails, and find no opposite-side through-hole lead / component-courtyard intersections. All 123 controls align with the corresponding panel holes. Exported panel artwork, drills and M3 rail slots are independently re-read and verified.

| Module | Parts / sheets | Local 100n bypasses | Longest supply-pin-to-cap pad distance | Ground vias |
| --- | ---: | ---: | ---: | ---: |
| Beat Freqs | 130 / 9 | 6 | 2.201 mm | 14 |
| Bindubba | 244 / 17 | 20 | 2.774 mm | 36 |
| Divide & Conquer | 121 / 10 | 11 | 3.081 mm | 18 |

Distances are pad-centre measurements on the delivered copper, not IC-body estimates. All local bypass and critical routes match the reviewed placement manifest, and each required return via reaches filled front ground. The native-board hashes in the layout/power reports and fabrication manifests identify the exact measured revision.

Bindubba now fixes all six sensitive paths before general routing: `CV_SUM` 13.790 mm, `CV_REINV` 6.874 mm, slew capacitor nodes 9.407 / 16.813 mm, and X/Y clock nets 11.614 / 19.273 mm. All have zero vias. The initial 99 mm summing trace and earlier 38.8 / 41.4 mm clock routes are historical candidates, not this delivery.

Divide & Conquer feedback-clock routes are 27.225 / 8.863 / 20.267 / 17.599 mm, with 0 / 0 / 0 / 2 vias. Beat Freqs delay nodes are 6.880 / 10.299 mm, without vias. The 2026-12-23 counter change lengthened its counter-clock nets `COUNT1` / `COUNT2` from 7.632 / 8.047 mm without vias to 31.777 / 31.004 mm with 4 / 2 vias. `check_layout.py` records these lengths but sets no limit for this board, so include both nets in the pulse-width tests. Final native checks and filled-ground return checks pass.

The 0.50 mm rail routing totals 457.240 mm (Beat), 808.745 mm (Bindubba) and 350.710 mm (Divide & Conquer). Fixed local branches use 0.30 mm. Divide has 1.510 mm of 0.25 mm and 0.352 mm of 0.375 mm escapes. Beat and Bindubba have no unlocked narrow supply segments. Per-segment coordinates and widths remain in each power report. These are geometric measurements, not current-capacity or noise qualification.

Each supply has series polarity protection, bulk capacitance and a local 100n bypass. Logic capacitors target the actual VDD pin; tying a logic input to the same rail does not make that input a valid bypass target. The placement and independent native-netlist audits now distinguish these cases explicitly. Local supply/return tracks are fixed at 0.30 mm, each bypass has a ground return via, and every logic IC has an additional local VSS return via. Main supply routing uses a 0.50 mm preferred width, with measured necks recorded separately. Rear −12V markings are checked against connector bodies and actual copper-pad clearance.

The functional check in [scripts/check_rhythm_logic.py](scripts/check_rhythm_logic.py) reads exported KiCad nets. It checks all captured connected pins/values, actual power pin types, Beat Freqs decoder banks over all 16 counter words, Bindubba one-of-sixteen gate mapping and preset pins, Divide & Conquer normals and binary chain, and the three odd-divider feedback networks. The ideal event model checks all **20 local initial states** across /3, /5 and /7 and both integer/fractional companion outputs, and requires the three integer outputs to rise with their input clock. [validation/rhythm-logic.json](validation/rhythm-logic.json) records the inputs and results.

The key pulse, odd-divider and vactrol-slew schematic sheets use connected wires. Remaining groups use named nets. Every redraw is checked against the native netlist so graphical changes cannot silently change connectivity.

## Prototype status

**No boards are built or ordered.** CAD checks and ideal logic tests do not establish physical fit, propagation-delay behaviour, analogue performance, input thresholds, output drive, current consumption or reliable power-up. Beat Freqs needs coincident-clock/pulse-width tests; Divide & Conquer needs all ratios/phase/duty cycles checked on real parts; Bindubba needs jump timing, CV tracking and actual vactrol slew measurements. Exact controls, plug bodies, nuts, spacers, vactrol leads and power cable must be dry-fitted. Fabrication ZIPs are explicitly labelled A0 PROTOTYPE.
