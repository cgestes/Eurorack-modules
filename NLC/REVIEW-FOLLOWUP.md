# Independent-review corrections — 2026-12-21

> Historical review. The 2026-12-22 manufacturing revision supersedes its footprint, assembly-file and layout status. See [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md) for the current disposition; hardware qualification remains open.

**Claude correctly identified a Valmorification circuit error that the initial review missed.** Q1/Q3 are now BC857 PNP and Q2/Q4 BC847 NPN. The earlier PCB interpretation was wrong; matching BOM totals, ERC, DRC and schematic parity did not establish the correct transistor assignments. All seven designs remain unbuilt A0 engineering prototypes, not production releases.

Claude reviewed `a10bcb3`. The bypass, ground-return and sensitive-route corrections had already landed separately in `c7a487a`; its Valmorification transistor types were still wrong. This follow-up preserves those layout improvements and addresses the remaining circuit, power-routing and marking findings.

## Valmorification

- Corrected Q1/Q3 to **BC857**, Q2/Q4 to **BC847** in the generator, native symbols, PCB values, BOM and assembly/schematic PDFs. Both devices use SOT-23 pins 1 B, 2 E, 3 C, so the transistor correction itself needs no copper or pad-net change. Counts remain two of each type.
- Rechecked the labelled NLC PCB and current-steering function. The [corrected circuit review](modules/valmorification/circuit-review.md) replaces the earlier false PCB mapping and records each source position.
- Added a [DC SPICE regression](scripts/check_valmor_core.py) driven by the exported native transistor values/pin nets. Raising a control base by 20 mV reproduces the original reversed frequency direction and exchanged slope controls. In the corrected version, FREQ raises both slope magnitudes, RISE reduces rising slope magnitude, and FALL reduces falling slope magnitude. See [results and model limits](modules/valmorification/validation/current-steering/results.json).
- Redrew the servo, compensation, four-transistor steering network and integrator as a connected native sheet. Its exported pin-net mapping is identical to the corrected capture and ERC passes. See page 3 of the [schematic PDF](modules/valmorification/output/pdf/valmorification-schematic.pdf).

The simulation uses generic complementary BJTs and fixed servo voltages. It checks **control direction only**: no complete oscillator, TL074 dynamics, timing accuracy, temperature/leakage, noise or hardware performance is qualified. R1/R2 remain 100k following NLC's PCB/BOM rather than the older 10k schematic labels.

## Power distribution and rear markings

**This section records the `daa6d28` layout.** All seven boards have since been rerouted with 0.50 mm supplies from the start, so the widths, necks, resistance estimates and `power-layout.json` plans below do not describe the delivered boards. Current widths and necks are in each `validation/power-layout-checks.json`. The resistance estimates have not been repeated.

All seven now use a preferred **0.50 mm Power net class**, and unlocked supply tracks are widened where clearance permits. Narrow portions are retained only where needed; clear portions of long segments are widened separately. The fixed 0.30 mm bypass supply/return connections, all signal/ground tracks, all vias, footprint positions and pad nets are preserved against `c7a487a`. Native DRC was rerun after widening and refilling both planes. Let's Splosh J1 pad 8 now connects directly to the ground plane because widening left an incomplete thermal relief; this needs adequate heat when soldering the header.

**Not every power trace is 0.50 mm.** Crowded corridors and pad escapes remain at 0.20/0.25 mm, alongside the locked 0.30 mm local bypass tracks. Each module's `power-layout.json` records the actual exceptions and replay geometry. The longest figures below are individual narrow unlocked segments, not total source-to-load narrow lengths.

| Module | Rail-track length at 0.50 mm | Longest narrow segment | Largest estimated IC supply path, before → after |
|---|---:|---:|---:|
| Hypster | 65.9% | 7.03 mm | 0.226 → 0.153 Ω |
| Triple Sloth | 67.1% | 14.15 mm | 0.200 → 0.141 Ω |
| Bongo Fury | 84.8% | 12.53 mm | 0.249 → 0.156 Ω |
| Let's Splosh | 79.4% | 12.55 mm | 0.232 → 0.144 Ω |
| Choral Generator | 68.4% | 9.70 mm | 0.333 → 0.208 Ω |
| Razors | 52.5% | 7.06 mm | 0.112 → 0.095 Ω |
| Valmorification | 69.6% | 11.33 mm | 0.114 → 0.075 Ω |

These are **trace-only estimates against `c7a487a`**, not a reproduction of Claude's older `a10bcb3` resistance figures. The estimator assumes 35 µm copper, nominal resistivity, ideal pad/via contacts and shortest resistive paths from a protection-diode output or the +5V regulator to an IC. Pad-contact geometry is approximated by bounding boxes. It excludes shared load currents, return impedance, temperature, diode/regulator drops and high-frequency effects. Choral's +5V maximum estimate falls from 0.284 to 0.192 Ω. For scale, 0.208 Ω would drop about 21 mV at an assumed 100 mA through one path; **100 mA is an illustration, not a measured or qualified module current**. Loaded rail voltages, current capacity and noise still require prototype checks.

Every board now has a mirrored, readable **−12V legend on B.Silkscreen**, outside rear component courtyards, pad openings and connector outlines, next to the negative end. Both unshrouded 4 HP headers have a vertical legend beside their pin-1 end. Both electrical reverse-polarity diodes remain fitted. The [native rear-view inspection](preview/rear-power-markings.png) includes assembly geometry; actual cable/body tolerances still need a dry fit.

The [power-layout checker](scripts/check_power_layout.py) verifies the delivered geometry and records each PCB hash. All seven saved postprocessing plans replay from the prior base copper and match the delivered track/via geometry and ground-pad connection settings: [replay results](validation/design-review/power-replay-checks.json).

## Switch legends and assembly

| Control | Lever up | Centre | Lever down |
|---|---|---|---|
| Hypster SW2 | WILD: pads 2–3, nonlinear branch connected | — | MILD: pads 1–2, branch disconnected |
| Choral SW1–3 | − feedback: pads 2–3 | OFF | + feedback: pads 1–2 |

SW2 was rewired after this follow-up in `d259446`, and an earlier version of this table still listed the old, opposite positions; the table now matches the delivered board, panel and [circuit review](modules/hypster/circuit-review.md). The panel legends follow these physical positions. The MTS-102 drawing shows opposite-throw action; the saved MTS-103 sheet does not specify electrical action. Check the exact purchased switches with a continuity meter before soldering, then verify feedback sign on Choral. Panel sizes, holes, control positions and NLC credits are unchanged.

Dense component reference labels still rely on the front and mirrored rear assembly PDFs. Adding every reference to these crowded boards would require a separate placement/legibility pass; this remains an assembly limitation. The Valmorification core is now connected and readable, but the other capture sheets still use net-labelled grids. A full redraw of all seven schematics has not been performed.

## Verification and release limits

- All seven: fresh native ERC, electronics DRC with refill/save and schematic parity, panel DRC, zero unrouted items and no new exclusions.
- Independent native XML-to-PCB audit: zero component/value/footprint/pin-net mismatches; both protected raw-power paths confirmed; no opposite-side through-hole-pad/courtyard intersections.
- All 77 fixed capacitor supply connections and 83 specified ground-return vias remained intact at that revision, with filled front ground contact. Total GND via counts were 21 / 10 / 8 / 8 / 41 / 6 / 2 in collection order. This is geometry evidence, not an impedance measurement.
- Hypster/Choral exported panel artwork and drilling rechecked; all seven exported mounting-slot pairs still pass the fixed rail-grid check. Native preview and PDF renders inspected.
- Electronics exports for all seven and both changed panel packages regenerated. All fourteen ZIPs, members and native-board hashes checked against the [fabrication snapshot](validation/design-review/fabrication-snapshot.json) of that revision. Current hashes are in [collection-checks.json](validation/collection-checks.json) and each `validation/fabrication-files.json`. The offline browser preview and BOMs are refreshed.

The [design rules](../PCB-DESIGN.md) now require independent polarity/function checks, supply-path review, connector-side markings, lever/contact truth tables and readable critical sections. **No boards have been ordered or bench-tested.** Exact part selection, physical fit, current-limited bring-up, reverse-power behaviour, thermal behaviour, timing, Choral calibration/clock feedthrough and audio comparisons remain open. No measured equivalence to NLC hardware is claimed.
