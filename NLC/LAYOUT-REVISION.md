# Layout correction — 2026-12-21

This report describes the layout-only change in `c7a487a` against `a10bcb3`. It did **not** correct the Valmorification transistor error subsequently identified by Claude. See [REVIEW-FOLLOWUP.md](REVIEW-FOLLOWUP.md) for that correction and the later power/legend changes. The boards have been rerouted since, so the distances and route lengths below describe `c7a487a`; see [the subsequent 2026-12-21 snapshot](#2026-12-21-snapshot) for those that changed. Current hashes and exports are recorded by the latest validation reports.

All seven electronics layouts have been revised and rerouted. The 75 IC rail-to-ground 100n capacitors now connect directly beside their assigned supply pads, with short ground tracks to nearby vias. Choral Generator's regulator input/output capacitors also moved beside U90. Triple Sloth's nine summing nets and Choral's timing/clock nets were routed before the general signals and locked during autorouting.

The native schematics, circuit values, panel sizes, front controls and NLC credits are unchanged from baseline commit `a10bcb3`. Both incoming rails remain electrically protected. The [source-circuit review](DESIGN-REVIEW.md) documents the deliberate differences from NLC.

## Bypass placement

The table compares the worst supply-pad-to-nearest-100n pad-centre separation for each module's op-amps, OTAs, CMOS and BBDs. U90's regulator-specific capacitors are listed separately below. These distances describe geometry, not measured inductance or noise.

| Module | Before (mm) | Revised (mm) |
|---|---:|---:|
| hypster | 10.376 | 2.955 |
| triple-sloth | 7.784 | 2.666 |
| bongo-fury | 9.567 | 2.215 |
| lets-splosh | 8.236 | 2.301 |
| choral-generator | 13.647 | 3.183 |
| razors | 9.544 | 2.728 |
| valmorification | 9.544 | 2.728 |

Every assigned bypass uses a 0.30 mm same-side supply trace and a 0.30 mm ground connection to a nearby 0.60/0.30 mm via. Native checks verify the actual copper segments and the filled front ground plane at every return via. Six extra vias connect the Choral CMOS/BBD ground pins locally. The checks cover 77 capacitor supply connections and 83 return vias in total, including the two 10u regulator capacitors. They do not measure return-path impedance.

At U90, the 10u input capacitor is 2.062 mm from its supply pad, the 100n output bypass is 2.451 mm away, and the 10u output capacitor is 4.697 mm away. The latter is a bulk/stability capacitor; the closer 100n provides the local high-frequency output bypass. Confirm the effective MLCC capacitance and regulator stability on the assembled prototype.

## Triple Sloth sensitive nodes

Lengths are the sum of all copper segments on each net, including branches. They are not point-to-point propagation distances.

| First summing net | Before, mm / vias | Revised, mm / vias |
|---|---:|---:|
| I_SUM1 | 41.867 / 3 | 14.664 / 0 |
| A_SUM1 | 60.639 / 5 | 20.621 / 0 |
| T_SUM1 | 38.240 / 4 | 13.274 / 0 |

All nine SUM1/SUM2/SUM3 nets use the rear copper with zero vias and retain the original 0.25 mm track minimum. Clean flux residues using the specified flux/solvent process, rinse where required, and dry thoroughly before testing the 68M/100M sections. Actual capacitor leakage, bias dependence and slow periods remain to qualify; add guarding if measurements justify it.

## Choral Generator timing and clocks

| Net | Before, mm / vias | Revised, mm / vias |
|---|---:|---:|
| CH1_TIMEC | 26.421 / 2 | 2.789 / 0 |
| CH1_CLK1 | 65.614 / 0 | 13.752 / 0 |
| CH1_CLK2 | 97.928 / 4 | 32.309 / 2 |
| CH2_TIMEC | 22.176 / 2 | 2.112 / 0 |
| CH2_CLK1 | 52.136 / 1 | 24.431 / 0 |
| CH2_CLK2 | 79.873 / 3 | 53.243 / 0 |
| CH3_TIMEC | 30.131 / 2 | 2.475 / 0 |
| CH3_CLK1 | 73.099 / 1 | 24.099 / 0 |
| CH3_CLK2 | 77.434 / 5 | 38.041 / 0 |

The CMOS drivers, 22R output resistors and BBD loads are grouped. All fifteen individual driver-to-resistor nets stay on one side without vias; their total lengths range from 2.6 to 9.8 mm. Timing and tank nodes also have no vias. CH1_TANK is a documented compromise: 15.951 → 17.483 mm while bringing the shared package and its bypassing into the revised arrangement. CH2_TANK and CH3_TANK shorten to 8.970 and 6.865 mm. These local returns and shorter routes do not establish clock/audio isolation; crosstalk, ringing and the added 22R values remain bench questions.

## 2026-12-21 snapshot

Historical values before the pot/socket revision, measured from each `validation/design-review/<module>/native-audit.json`, and for U90 from `modules/choral-generator/validation/layout-checks.json`. For current board hashes and measurements, see [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md).

| Measurement | `c7a487a` | 2026-12-21 |
|---|---:|---:|
| Let's Splosh, worst bypass distance | 2.301 mm | 2.319 mm |
| Choral Generator, worst bypass distance | 3.183 mm | 3.087 mm |
| Razors, worst bypass distance | 2.728 mm | 3.087 mm |
| Valmorification, worst bypass distance | 2.728 mm | 3.087 mm |
| Choral U90, 10u input capacitor | 2.062 mm | 2.000 mm |
| Choral U90, 100n output bypass | 2.451 mm | 2.051 mm |
| Choral U90, 10u output capacitor | 4.697 mm | 2.693 mm |
| Triple Sloth I_SUM1 | 14.664 mm / 0 vias | 14.923 mm / 0 vias |
| Triple Sloth A_SUM1 | 20.621 mm / 0 vias | 21.088 mm / 0 vias |
| CH1_TIMEC | 2.789 mm / 0 vias | 2.744 mm / 0 vias |
| CH1_CLK1 | 13.752 mm / 0 vias | 33.514 mm / 0 vias |
| CH1_CLK2 | 32.309 mm / 2 vias | 40.841 mm / 0 vias |
| CH1_TANK | 17.483 mm | 7.824 mm |
| CH2_CLK1 | 24.431 mm / 0 vias | 27.301 mm / 0 vias |
| CH2_CLK2 | 53.243 mm / 0 vias | 44.729 mm / 0 vias |
| CH3_CLK1 | 24.099 mm / 0 vias | 24.147 mm / 0 vias |
| CH3_CLK2 | 38.041 mm / 0 vias | 44.686 mm / 2 vias |

## Verification and delivered files

- Fresh native KiCad ERC, electronics/panel DRC and schematic parity pass on all seven, with zero unrouted items and no new exclusions. Original project design rules are preserved.
- Fresh schematic XML agrees with every native PCB component, value, footprint and pin net. The independent audit confirms both protected raw-power paths and finds no opposite-side through-hole-pad/courtyard intersections. Control/panel alignment and through-hole masks pass.
- The [local-route checker](scripts/check_layout.py) confirms all fixed supply, ground and critical track segments survived the router, verifies return vias against filled ground copper, and measures the final native geometry. Results are in each module's `validation/layout-checks.json`, tied to its PCB hash.
- Isolated rebuilds of Bongo Fury and Triple Sloth from the saved constraints and SES pass DRC/parity, fixed-route and control-alignment checks. These exercise both generator paths and Sloth's stricter 0.25 mm rule; see [rebuild checks](validation/design-review/layout-rebuild-checks.json).
- Native Gerbers, Excellon drills/maps, electronics ZIPs, assembly PDFs, position CSVs and copper previews were regenerated. All fourteen ZIPs match their manifests and native-board hashes. Corrected panel files are preserved.
- The seven native local-route plots and the refreshed copper/browser previews were inspected. Native plots use a front projection of rear parts; unrelated traces and fills are omitted from the local-route plots for readability. Assembly rear PDFs are mirrored for solder-side viewing.

[Before/after measurements](validation/design-review/layout-revision.json) · [Native checks](validation/design-review/native-checks.json) · [Fabrication hashes at that revision](validation/design-review/fabrication-snapshot.json) · [All seven local-route plots](preview/layout-corrections.png) · [Offline collection preview](preview/index.html)

The reviewed positions and fixed tracks are saved in each `layout-constraints.json`, and both PCB generator paths apply them before routing. Recorded DRC cleanup removes redundant router stubs and isolated thermal contacts; the bypass pads retain their ground connections. Small clearance corrections on Hypster and Razors are bound to their specific router-session hashes. See [BUILD.md](BUILD.md) for reproduction and revision commands.

These remain A0 engineering prototypes. Exact timing-capacitor procurement, physical dry fit, current-limited power-up, reverse-polarity tests, thermal checks, calibration and listening/oscilloscope measurements are outstanding. No production release or measured equivalence to NLC hardware is claimed.
