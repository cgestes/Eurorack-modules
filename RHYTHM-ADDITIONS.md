# Rhythm additions / 2026-12-21

**Second-review correction:** the boards committed in `38e902f` had ordinary via holes in SMD pads despite passing the default DRC. The corrected copper passes the added native rule and independent clearance check. Shared guards now pass in the working tree but remain uncommitted with the separate seven-module revision, so the fabrication hold remains. The three electronics ZIPs now include F.Paste and B.Paste without changing their boards or existing plotted geometry. See [RHYTHM-DESIGN-REVIEW.md](RHYTHM-DESIGN-REVIEW.md) for the evidence and closure requirements. The measurements below describe the revised boards identified in [acceptance.json](validation/rhythm-via-revision/acceptance.json).

**Additional mechanical and panel blockers:** all three electronics boards measure 113 mm high at panel y = 7–120 mm, outside the published 110 mm parallel-PCB fit guidance. Divide & Conquer's `64`, `128` and `256` labels touch or overlap in both the saved preview and a fresh native panel plot. Earlier reviews missed these checks. [Native measurements](validation/rhythm-mechanical-blockers.json) identify the affected footprints. No resize or panel correction has been applied; the resize is paused pending the user decision.

Three new NLC-based A0 engineering prototypes join the existing seven: **Beat Freqs 8 HP, Bindubba 28 HP and Divide & Conquer 8 HP**. The collection is **110 HP**. All three are native KiCad schematic / two-layer electronics / matched FR-4 panel pairs with NLC front credit and the established MODUL.ARCORE black, ENIG gold and white DIN artwork.

This review covers the three additions. [REVIEW-FOLLOWUP.md](REVIEW-FOLLOWUP.md), [LAYOUT-REVISION.md](LAYOUT-REVISION.md) and [DESIGN-REVIEW.md](DESIGN-REVIEW.md) retain the history and measurements of the previous seven modules; their electronics and panel boards are unchanged by this addition.

## Source choices

- [Beat Freqs](beat-freqs/circuit-review.md) follows the October 2022 BEAT FREQS circuit. TSSOP-16 CD40193 and narrow SOIC-16 CD4555 packages fit the single-board arrangement. Unused preset data inputs are tied low. The RC pulse-shaping values and output divider/LED values remain as drawn.
- [Bindubba](bindubba/circuit-review.md) preserves the asymmetric counter preset feedback, 4×4 matrix and two vactrol slew stages. Six TL072s follow the source BOM; resistor/diode counts follow the actual schematic where the BOM disagrees. NSL-32 footprints replace unspecified homemade vactrols, requiring lead forming and a measured slew-capacitor choice. Print its fit sheet on A3 at 100%.
- [Divide & Conquer](divide-and-conquer/circuit-review.md) follows the source feedback topology, with two TL072s and 1k/1k output pairs per the version 4 BOM/PCB. Its CD4070 uses TSSOP-14. All binary and fractional/odd outputs are labelled, and the main clock normals to the three odd-section inputs.

Official build/BOM and panel PDFs are saved unchanged in each module's reference directory; manufacturer logic/vactrol datasheets are in [shared references](reference/datasheets/README.md). [reference-index.json](reference-index.json) records their URLs and hashes. The generated BOMs describe **our** exact packages and quantities; the NLC BOMs cannot be substituted without checking the differences.

## Validation and layout

All three have **zero ERC, electronics DRC, panel DRC, unrouted and schematic-parity findings**, without exclusions or relaxed minimum rules. Independent native-netlist audits report no value, footprint or connected-pin mismatch, confirm both protected rails, and find no opposite-side through-hole lead / component-courtyard intersections. All 123 controls align with the corresponding panel holes. Exported panel artwork, drills and M3 rail slots are independently re-read and verified.

| Module | Parts / sheets | Local 100n bypasses | Longest supply-pin-to-cap pad distance | Ground vias |
| --- | ---: | ---: | ---: | ---: |
| Beat Freqs | 130 / 9 | 6 | 2.301 mm | 11 |
| Bindubba | 244 / 17 | 20 | 2.451 mm | 31 |
| Divide & Conquer | 121 / 10 | 11 | 3.081 mm | 18 |

Distances are pad-centre measurements on the delivered copper, not IC-body estimates. All local bypass and critical routes match the reviewed placement manifest, and each required return via reaches filled front ground. The native-board hashes in the layout/power reports and fabrication manifests identify the exact measured revision.

Bindubba's analogue placement was revised after the first routed review: `CV_SUM` is now **13.412 mm**, `CV_REINV` 5.022 mm, and the two slew capacitor nodes 12.321 / 20.888 mm, all without vias. The first candidate had a 99 mm summing trace and is not delivered. After the via-clearance reroute, X/Y clock nets measure 38.792 / 41.445 mm with 2 / 2 vias (previously 32.180 / 37.325 mm with 4 / 2 vias); their timing still needs a hardware check.

Divide & Conquer's XOR IC was moved toward its flip-flop loads and the four feedback-clock routes fixed before general routing. They remain **27.130 / 8.913 / 20.135 / 17.620 mm**, with 0 / 0 / 0 / 2 vias respectively. Its revised fixed ground vias meet at least 0.20 mm hole-to-pad clearance; the old U6 return adjustment is superseded. Beat Freqs' two RC delay nodes now measure 8.778 / 7.213 mm without vias; its two counter-clock nets measure 7.584 / 8.179 mm, both without vias. Native DRC and filled-ground return checks pass on the revised boards.

Main 0.50 mm rail routing now totals 480.993 mm (Beat), 787.489 mm (Bindubba) and 408.690 mm (Divide & Conquer). Fixed local supply branches use 0.30 mm. The reroute has short 0.375 mm supply necks: 3.844 mm total on Beat's RAW_P input, 1.411 mm total on Bindubba's +12V, and 0.305 mm total on Divide & Conquer's +12V. Beat also retains two approximately 0.40 mm escape segments, the longest 1.133 mm. These are documented exceptions to the preferred 0.50 mm width. The power reports retain each segment's coordinates and width; these measurements are not a current-capacity or noise qualification.

Each supply has series polarity protection, bulk capacitance and a local 100n bypass. Logic capacitors target the actual VDD pin; tying a logic input to the same rail does not make that input a valid bypass target. The placement and independent native-netlist audits now distinguish these cases explicitly. Local supply/return tracks are fixed at 0.30 mm, each bypass has a ground return via, and every logic IC has an additional local VSS return via. Main supply routing uses a 0.50 mm preferred width, with measured necks recorded separately. Rear −12V markings are checked against connector bodies and actual copper-pad clearance.

The functional check in [scripts/check_rhythm_logic.py](scripts/check_rhythm_logic.py) reads exported KiCad nets. It checks all captured connected pins/values, actual power pin types, Beat Freqs decoder banks over all 16 counter words, Bindubba one-of-sixteen gate mapping and preset pins, Divide & Conquer normals and binary chain, and the three odd-divider feedback networks. The ideal event model checks all **20 local initial states** across /3, /5 and /7 and both integer/fractional companion outputs. [validation/rhythm-logic.json](validation/rhythm-logic.json) records the inputs and results.

The key pulse, odd-divider and vactrol-slew schematic sheets use connected wires. Remaining groups use named nets. Every redraw is checked against the native netlist so graphical changes cannot silently change connectivity.

## Prototype status

**No boards are built or ordered.** CAD checks and ideal logic tests do not establish physical fit, propagation-delay behaviour, analogue performance, input thresholds, output drive, current consumption or reliable power-up. Beat Freqs needs coincident-clock/pulse-width tests; Divide & Conquer needs all ratios/phase/duty cycles checked on real parts; Bindubba needs jump timing, CV tracking and actual vactrol slew measurements. Exact controls, plug bodies, nuts, spacers, vactrol leads and power cable must be dry-fitted. Fabrication ZIPs are explicitly labelled A0 PROTOTYPE.
