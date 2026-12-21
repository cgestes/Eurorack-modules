# Second review: Beat Freqs, Bindubba, Divide & Conquer

Reviewed baseline: **`38e902f`**, 2026-12-21. This review covers the three new modules. The other seven are undergoing a separate revision and are not newly approved here.

**Do not order the three baseline boards yet.** No source-to-capture circuit error was found in this pass, but the assembly review found ordinary via holes inside SMD pads. The default ERC/DRC/parity checks passing did not cover that defect.

## Findings and disposition

### P1 — Via holes in SMD solder pads: open, reroute in progress

The parallel Claude review identified this issue; a separate KiCad pad-polygon/drill measurement confirms it. On the baseline boards:

| Module | Via holes touching/intersecting SMD copper | Via annuli touching/intersecting SMD copper | Locked vias among annulus contacts |
| --- | ---: | ---: | ---: |
| Beat Freqs | 58 | 65 | 4 |
| Bindubba | 172 | 193 | 24 |
| Divide & Conquer | 75 | 84 | 10 |

These are unique via counts, using native pad outlines approximated outward to 1 µm and a 1 µm contact tolerance. The counts distinguish an actual drilled hole from its larger copper annulus; small differences from other reviewers' counts depend on the contact/mask criterion. The hole intersections include six locked Bindubba ground vias and two locked Divide & Conquer ground vias. Detailed coordinates and native board hashes are saved in [the baseline evidence](validation/rhythm-review-38e902f/via-pad-contacts.json).

The boards specify tenting but not filling or capping. A pad's mask aperture exposes a via hole that intersects it, so tenting alone does not remove the solder-wicking risk. Some local-return vias were placed too close to the solder pad; the router also enabled via-in-pad based on the input board.

Claude is revising copper in a separate checkout while preserving parts, positions, nets, 0.50 mm supply routing and rear markings. Closure requires **at least 0.15 mm hole-edge to SMD-pad-edge clearance**, with 0.20 mm targeted for fixed returns. A native custom rule and an independent geometry check must both pass on the final board. The export path must reject missing, stale or failing evidence. This finding stays open until the revised native boards, reports and matching fabrication ZIPs are delivered and checked.

### P2 — Output resistor power specification: fixed in BOM

The generic resistor note allowed 0.125 W parts for 1k output series resistors. Using a conservative **12.6 V rail envelope** and the low end of a 1% 1k resistor gives `12.6² / 990 = 0.1604 W` for a sustained short to ground. Actual driver and protection drops reduce this, but relying on them leaves the purchasing requirement underspecified.

The **21 Bindubba** series resistors (16 gates plus 5 analogue outputs) and **14 Divide & Conquer** gate series resistors now specify **Vishay CRCW08051K00FKEAHP, 0.5 W, 1%, 0805**. Their resistance, native schematic values and footprints remain unchanged. The [manufacturer datasheet](https://www.vishay.com/docs/20043/crcwhpe3.pdf) specifies the higher rating subject to thermal conditions; [a saved copy](validation/rhythm-review-38e902f/references/crcwhpe3.pdf) is included.

The combined BOM now keeps different assembly requirements separate instead of merging every equal resistance/footprint. [The native-netlist check](scripts/check_rhythm_output_ratings.py) traces all 51 output series resistors, checks the 35 upgraded purchasing entries and the combined quantity, and records the calculation in [rhythm-output-ratings.json](validation/rhythm-output-ratings.json). Beat Freqs retains its 2k2 parts: the same conservative bound is 0.0729 W. This calculation covers resistor dissipation for ground shorts, not hardware thermal qualification or every possible patching fault.

### P3 — Source page citation: fixed

Beat Freqs' circuit review cited schematic page 6; the saved NLC schematic is on **PDF page 3**. Page 6 contains assembly photographs. The circuit capture was not changed by this correction.

## Schematic and layout review

The saved NLC diagrams were compared with the native capture: Beat Freqs' Schmitt inputs, pulse shapers, up/down counter and decoder enables; Bindubba's asymmetric presets, row/column matrix, CV summing signs and both slew controls; Divide & Conquer's binary chain, three XOR-feedback dividers and jack normals. No new transcription or transistor-polarity error was identified. Package choices were checked against the saved TI tables, and NSL-32 LED pin 1/anode and pin 2/cathode agree with the symbol and footprint.

Fresh ERC, electronics DRC with schematic parity, and panel DRC report zero findings for each baseline module. Fresh XML exports match both committed XML copies in component values, footprints and every net endpoint. The logic regression passes all 20 local starting states of the odd dividers. All 20 baseline fabrication ZIPs still match their native boards. **These passing results coexist with the via defect above.** Reports and hashes are retained in [the review evidence](validation/rhythm-review-38e902f/manifest.json).

The local bypass geometry and sensitive routes remain as measured in the [addition review](RHYTHM-ADDITIONS.md). Those measurements need refreshing after the reroute. A 35 µm copper, trace-only resistance estimate is also saved; it excludes pad/via, connector, diode, return-plane and temperature effects and is not a loaded power-integrity simulation.

## Remaining prototype checks

- Beat Freqs: actual COUNT pulse widths, coincident inputs, gate/LED identities, output loading and startup behavior.
- Bindubba: asynchronous jump timing, CV range/settling, and actual NSL-32 slew response. Its leads require forming from the nominal 3.30 mm LED pitch to the footprint's 3.81 mm; 470n is a starting value pending measurement.
- Divide & Conquer: ratios, phase, duty cycles and clock limits on the purchased CMOS parts.
- All three: physical control/plug/washer fit, current-limited power-up, reversed-cable protection and output-short thermal measurements. Dense rear assembly requires the mirrored assembly drawing **and BOM**.

The corrected BOM does not release the current copper for fabrication. No physical assembly, electrical performance or production readiness is claimed.
