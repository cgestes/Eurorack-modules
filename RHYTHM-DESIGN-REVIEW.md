# Second review: Beat Freqs, Bindubba, Divide & Conquer

Reviewed baseline: **`38e902f`**, 2026-12-21, with the copper follow-up identified by the native board hashes in [acceptance.json](validation/rhythm-via-revision/acceptance.json). This review covers the three new modules. The other seven are undergoing a separate revision and are not newly approved here.

**Fabrication remains on hold.** The baseline solder-pad vias are corrected in the delivered copper and pass independent checks. The shared rebuild, export-refusal and collection guards are not integrated yet. No source-to-capture circuit error was found in this review, and no hardware has been tested.

## Findings and disposition

### P1 — Via holes in SMD solder pads: copper fixed; shared enforcement pending

The parallel Claude review identified this issue; a separate KiCad pad-polygon/drill measurement confirms it. On the baseline boards:

| Module | Via holes touching/intersecting SMD copper | Via annuli touching/intersecting SMD copper | Locked vias among annulus contacts |
| --- | ---: | ---: | ---: |
| Beat Freqs | 58 | 65 | 4 |
| Bindubba | 172 | 193 | 24 |
| Divide & Conquer | 75 | 84 | 10 |

These are unique via counts, using native pad outlines approximated outward to 1 µm and a 1 µm contact tolerance. The counts distinguish an actual drilled hole from its larger copper annulus; small differences from other reviewers' counts depend on the contact/mask criterion. The hole intersections include six locked Bindubba ground vias and two locked Divide & Conquer ground vias. Detailed coordinates and native board hashes are saved in [the baseline evidence](validation/rhythm-review-38e902f/via-pad-contacts.json).

The boards specify tenting but not filling or capping. A pad's mask aperture exposes a via hole that intersects it, so tenting alone does not remove the solder-wicking risk. Some local-return vias were placed too close to the solder pad; the router also enabled via-in-pad based on the input board.

Claude delivered rerouted boards and matching exports. The independent follow-up verifies unchanged component values, footprints, placement, pad nets, markings, schematics, project rules, BOMs and panels. The supply class remains 0.50 mm; the updated power reports list its local narrower branches and escape segments.

| Module | Total vias | Conservative minimum hole-to-pad clearance | Hole/annulus intersections | Fresh DRC / unrouted / parity |
| --- | ---: | ---: | ---: | --- |
| Beat Freqs | 151 | 0.1534 mm | 0 / 0 | 0 / 0 / 0 |
| Bindubba | 347 | 0.1514 mm | 0 / 0 | 0 / 0 / 0 |
| Divide & Conquer | 148 | 0.1602 mm | 0 / 0 | 0 / 0 / 0 |

These minima use native copper-pad polygons approximated **outward** at 0.001 mm, measured without a clearance tolerance and rounded down to 0.0001 mm. Every via meets the 0.15 mm minimum; planned locked ground vias meet the 0.20 mm target. The original delivery report used an inward polygon approximation and slightly overstated two corner gaps. Its saved minima have been replaced with the conservative measurements above. The corrected shared guard remains in Claude's scratch copy pending integration.

All three native `.kicad_dru` files enforce `no_via_in_smd_pad`. As a negative control, applying the identical rule to the old Beat Freqs board produces **65 hole-clearance violations**, including a locked same-net ground via. The isolated control also reports missing footprint-library findings, recorded separately from the rule failures. All six current electronics/panel ZIP hashes and every archived file match their fabrication manifests and exported files. The [acceptance evidence](validation/rhythm-via-revision/acceptance.json) binds these results to the exact boards.

**Remaining closure requirements:** integrate the conservative `via_rules.py` check, autorouter configuration, `check_layout.py`, export refusal and collection validation. Demonstrate rejection of missing, stale and failing clearance evidence, and regenerate the reports through that integrated path. Until then, regeneration can lose the added check even though the delivered boards pass; the fabrication hold remains open.

### P2 — Output resistor power specification: fixed in BOM

The generic resistor note allowed 0.125 W parts for 1k output series resistors. Using a conservative **12.6 V rail envelope** and the low end of a 1% 1k resistor gives `12.6² / 990 = 0.1604 W` for a sustained short to ground. Actual driver and protection drops reduce this, but relying on them leaves the purchasing requirement underspecified.

The **21 Bindubba** series resistors (16 gates plus 5 analogue outputs) and **14 Divide & Conquer** gate series resistors now specify **Vishay CRCW08051K00FKEAHP, 0.5 W, 1%, 0805**. Their resistance, native schematic values and footprints remain unchanged. The [manufacturer datasheet](https://www.vishay.com/docs/20043/crcwhpe3.pdf) specifies the higher rating subject to thermal conditions; [a saved copy](validation/rhythm-review-38e902f/references/crcwhpe3.pdf) is included.

The combined BOM now keeps different assembly requirements separate instead of merging every equal resistance/footprint. [The native-netlist check](scripts/check_rhythm_output_ratings.py) traces all 51 output series resistors, checks the 35 upgraded purchasing entries and the combined quantity, and records the calculation in [rhythm-output-ratings.json](validation/rhythm-output-ratings.json). Beat Freqs retains its 2k2 parts: the same conservative bound is 0.0729 W. This calculation covers resistor dissipation for ground shorts, not hardware thermal qualification or every possible patching fault.

### P3 — Source page citation: fixed

Beat Freqs' circuit review cited schematic page 6; the saved NLC schematic is on **PDF page 3**. Page 6 contains assembly photographs. The circuit capture was not changed by this correction.

## Schematic and layout review

The saved NLC diagrams were compared with the native capture: Beat Freqs' Schmitt inputs, pulse shapers, up/down counter and decoder enables; Bindubba's asymmetric presets, row/column matrix, CV summing signs and both slew controls; Divide & Conquer's binary chain, three XOR-feedback dividers and jack normals. No new transcription or transistor-polarity error was identified. Package choices were checked against the saved TI tables, and NSL-32 LED pin 1/anode and pin 2/cathode agree with the symbol and footprint.

Fresh ERC, electronics DRC with schematic parity, and panel DRC report zero findings for each baseline module. Fresh XML exports match both committed XML copies in component values, footprints and every net endpoint. The logic regression passes all 20 local starting states of the odd dividers. All 20 baseline fabrication ZIPs still match their native boards. **These passing results coexist with the via defect above.** Reports and hashes are retained in [the review evidence](validation/rhythm-review-38e902f/manifest.json).

The [addition review](RHYTHM-ADDITIONS.md) now records the rerouted sensitive nets, return-via counts and power-width exceptions. Bypass placement and the fixed analogue/divider routes remain unchanged. Bindubba's X/Y clock traces are longer, with two vias each; their timing remains a hardware check. The saved 35 µm copper resistance estimate in the baseline evidence describes the old routing only and must not be used for the revision. It excludes pad/via, connector, diode, return-plane and temperature effects and is not a loaded power-integrity simulation.

## Remaining prototype checks

- Beat Freqs: actual COUNT pulse widths, coincident inputs, gate/LED identities, output loading and startup behavior.
- Bindubba: asynchronous jump timing, CV range/settling, and actual NSL-32 slew response. Its leads require forming from the nominal 3.30 mm LED pitch to the footprint's 3.81 mm; 470n is a starting value pending measurement.
- Divide & Conquer: ratios, phase, duty cycles and clock limits on the purchased CMOS parts.
- All three: physical control/plug/washer fit, current-limited power-up, reversed-cable protection and output-short thermal measurements. Dense rear assembly requires the mirrored assembly drawing **and BOM**.

The corrected copper and BOM do not close the shared-tooling fabrication hold. No physical assembly, electrical performance or production readiness is claimed.
