# Schematic, PCB and panel review — 2026-12-21

> Historical review. The 2026-12-22 manufacturing revision supersedes its footprint, assembly-file and layout status. See [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md) for the current disposition; hardware qualification remains open.

**The seven A0 designs are electrically consistent in KiCad, but are not yet qualified hardware. The initial review missed a real Valmorification circuit error.** Q1/Q3 must be BC857 and Q2/Q4 BC847; all four types were reversed in `a10bcb3` and `c7a487a`. The [review follow-up](REVIEW-FOLLOWUP.md) records the correction, a targeted current-steering regression, wider supply routing and connector-side polarity markings. The [earlier layout revision](LAYOUT-REVISION.md) addressed bypass placement and sensitive routes. Do not treat the fabrication ZIPs as production releases.

This review covers Hypster, Triple Sloth, Bongo Fury, Let's Splosh, Choral Generator, Razors and Valmorification. All preserve their source HP widths, all panels credit NLC, and every power input has fitted series reverse-polarity protection on both supply rails.

## Findings and disposition

### 1. Fixed: Razors and Valmorification did not fit the nominal fixed rail grid

The two 4 HP panels had 5.0 × 3.25 mm slots centred at **x = 9.95 mm**. The first fixed-rail screw position is **x = 7.5 mm**, with further positions at 5.08 mm intervals. A nominal 3 mm screw can move only 1 mm horizontally from the centre of this slot; the 2.45 mm offset could not be accommodated. Sliding nuts could conceal the problem.

Both slots now use **x = 7.50 mm**, y = 3.0 / 125.5 mm, measured from the front top-left. The electronics and control positions did not change. Updated deliverables include both panel PCBs, Gerbers/drills/ZIPs, fit drawings and previews. This follows the [Doepfer mounting drawing](https://www.doepfer.de/a100_man/A100FP.gif) and the front view of the saved NLC panel templates.

The new [rail check](scripts/audit_panel_rails.py) reads exported Gerbers and Excellon holes independently of the panel generator. It reproduced failures in exactly these two panels [before the fix](validation/design-review/panel-rail-grid-before-fix.json); [all seven now pass](validation/design-review/panel-rail-grid.json). It checks nominal M3 fit with at least 0.1 mm radial clearance, not manufacturing tolerances or physical rack fit. Both updated panels also pass KiCad DRC and independent artwork/outline/drill checks.

### 2. Layout corrected: bypass capacitors at the actual supply pins

The original A0 automatic placement near the **IC body** did not consistently place capacitors near the **actual supply pads**. The following measurements describe baseline commit `a10bcb3`, before the layout correction:

| Board | Supply pad → nearest fitted 100n rail-to-ground capacitor | Straight-line pad-centre separation |
|---|---|---:|
| Hypster | U6 pin 6, −12V → C914 | 10.376 mm |
| Triple Sloth | U2 pin 4, −12V → C914 | 7.784 mm |
| Bongo Fury | U101 pin 4, −12V → C107 | 9.567 mm |
| Let's Splosh | U1 pin 8, +12V → C911 | 8.236 mm |
| Choral Generator | U15 / U25 pin 5, +5V → C105 / C205 | 13.647 mm each |
| Choral Generator | U34 pin 14, +5V → C931 | 10.391 mm |
| Razors | U1 pin 11, −12V → C912 | 9.544 mm |
| Valmorification | U1 pin 11, −12V → C912 | 9.544 mm |

These are geometric lower bounds on a routed connection, **not measured loop inductance or proof of oscillation**. The audit considers every available 100n capacitor on that rail, not only the capacitor assigned to that IC. It does not penalise the regulator simply for lacking an adjacent 100n: U90 also has a 10u input capacitor, which requires its own regulator-specific assessment.

The revised boards put the assigned 100n capacitors 1.8–3.2 mm from their IC supply pads, with direct same-side copper and nearby ground vias. Native checks verify these fixed connections survived routing and the return vias contact filled ground copper. Choral's regulator input/output capacitors also moved beside U90. See the [measured revision](LAYOUT-REVISION.md). TI's [TL074 layout guidance, section 9.5](https://www.ti.com/lit/ds/symlink/tl074.pdf) and [CD40106B layout guidance, section 11](https://www.ti.com/lit/ds/symlink/cd40106b.pdf) call for close bypassing and short connections; neither gives an absolute millimetre pass/fail limit for these boards.

### 3. Layout corrected; qualification open: Choral Generator clocks

The original A0 routing had the following geometry. Lengths are the **sum of all track segments belonging to the net**, including branches; they are not source-to-load delay measurements.

| Net | Channel 1 | Channel 2 | Channel 3 |
|---|---:|---:|---:|
| TIMEC, the 47p timing node | 26.421 mm / 2 vias | 22.176 mm / 2 vias | 30.131 mm / 2 vias |
| CLK1 | 65.614 mm / 0 vias | 52.136 mm / 1 via | 73.099 mm / 1 via |
| CLK2 | 97.928 mm / 4 vias | 79.873 mm / 3 vias | 77.434 mm / 5 vias |

The corrected layout groups the CMOS drivers and their 22R resistors near each BBD, and fixes the timing and clock connections before general routing. The three 47p timing nodes are now 2.1–2.8 mm with no vias; CLK1/CLK2 total copper lengths are reduced. The [revision measurements](LAYOUT-REVISION.md) document the remaining geometry tradeoff on CH1_TANK. These changes reduce exposed sensitive copper; measurements must establish actual parasitics, ringing and feedthrough.

Our **15 added 22R clock-output resistors** are a real circuit change. The original connects same-input CMOS inverter outputs in parallel; this is not inherently an error, and TI discusses parallel output drivers in its CD40106B application guidance. Series resistors may help isolate drivers and damp edges, but our values and layout have not been qualified. Check both clock phases at the BBD pins, voltage levels, transitions, ringing and audio feedthrough over the full control range.

The NLC guide describes approximately 400 Hz–250 kHz clock operation. The [Coolaudio V3207 datasheet, reproduced by Aion FX](https://aionfx.com/app/files/datasheets/coolaudio-v3207.pdf) recommends 10–200 kHz. The wider range is inherited from this experimental NLC circuit, not a new layout mistake; do not promise datasheet performance throughout it.

### 4. Layout corrected; qualification open: Triple Sloth summing nodes

The original first summing nodes had **41.867 mm / 3 vias** for `I_SUM1`, **60.639 mm / 5 vias** for `A_SUM1`, and **38.240 mm / 4 vias** for `T_SUM1`. These are total net lengths, including branches. Inertia includes the 68M/100M resistors. Keeping these nodes short and clean matters because surface leakage and unwanted coupling can alter slow behaviour.

The revised layout groups the input resistors and integrating capacitors around their op-amp inputs. All nine summing nets stay on the rear copper with no vias; the first nodes are now 13.3–20.6 mm. For assembly, remove flux residues using the flux manufacturer's specified process, rinse where required and dry thoroughly before high-impedance testing. Inspect for residue and moisture; assess guarding if measured leakage still disturbs the slow behaviour. Select actual capacitor part numbers and check effective capacitance/leakage under operating bias; a generic 10u X7R description does not establish a repeatable multi-minute period. The source also depends on component tolerances, so matching its nominal values is not a guarantee of matching time scales.

## Comparison with NLC, module by module

The sources are the unmodified PDFs in each `reference/` directory, with download records in [reference-index.json](reference-index.json). These are independent captures and layouts, not NLC CAD files. There is no original NLC machine-readable netlist here for a formal equivalence comparison, and we cannot establish equal noise or parasitic behaviour from PDF PCB pictures.

| Module | Source reconciliation and retained circuit | Deliberate differences / review judgement |
|---|---|---|
| **Hypster — 12 HP** | NLC page 8, with Ian Fritz's circuit drawings resolving duplicate resistor references. Six OTA bias connections, four 1n integrators, nonlinear branches, two-switch shape option and inverted outputs checked. | Optional three-diode limiter fitted; four LED resistors selected as 1k; 16 × 100n instead of eight. R64/R80 resolve repeated labels, not different resistor values. Bypass layout corrected; actual chaotic/rate behaviour remains to verify. |
| **Triple Sloth — 8 HP** | Current version 22 BOM; R7 = 220k correction applied. R48 = 4M7 is in series with R22 = 10M in the Apathy limiting path. Corrected rectifier diode orientations retained. Torpor B10k, Apathy B100k, no Inertia pot. | Three optional LED-resistor positions selected as 1k; ten 100n bypasses added. Nine 1u and sixteen total 10u match the v22 counts. Schematic choices are consistent with the guide; high-impedance placement revised, actual periods still require qualification. |
| **Bongo Fury — 8 HP** | Three TL072 twin-T voices, 75k feedback, timing/trigger networks, strapped ENV wipers and LED polarities checked against source page 3. | Own single PCB; six local 100n instead of two shared bypasses; input normal contacts grounded. Voice 3's two optional 5V1 clamps are DNP, following NLC's suggested contrast between voices. No added mixer/VCA. Bypass placement revised; audio testing remains outstanding. |
| **Let's Splosh — 12 HP** | Four TL072s / eight rectifiers / sixteen outputs. All eight input groupings, opposite diode/LED polarities, 60 × 100k mixing/feedback resistors, sixteen 1k output and sixteen 10k LED resistors reconciled with source example and PCB drawing. | Two 10u rail capacitors plus eight 100n replace the source's three 10u arrangement. The guide's “sixteen times” wording counts outputs, not op-amps. No intended transfer-function change; confirm all sixteen mappings and loaded output behaviour on hardware. |
| **Choral Generator — 18 HP** | Current corrections: 15k input feedback and 82k from −12V to the input summing node. Three ON-OFF-ON switches follow circuit/panel despite the BOM's count of four. V3207, J309 and SO-8 regulator pinouts checked. Input/CV normals run 1→2→3 for parallel channels. | Added 15 × 22R clock resistors; Bourns 3296W trimmers with source values/functions; three balance test pads; seven 10u and 29 × 100n instead of eight each. Largest departure and highest qualification risk. Clocks/bypassing revised; calibration and measurements remain outstanding. |
| **Razors — 4 HP** | Both comparator/mixer stages, diode branches, 5V1 clamps and cascaded IN/CV normals match source page 4. All signal resistor values/counts retained. | Four 100n bypasses added; MBR0540 protection retained. New controls/footprints and unshrouded header; mounting-slot defect now fixed. No intended signal-path change. Verify comparator transitions, stage cascading and loaded outputs. |
| **Valmorification — 4 HP** | **Initial capture was wrong:** Q1/Q3 corrected to BC857, Q2/Q4 to BC847. Targeted DC simulation reproduces the old reversed controls and checks the corrected directions; no full oscillator qualification. 22n integrator, 22p/10M compensation and cycling normal retained. | **R1/R2 = 100k follows the source PCB/BOM; the older schematic says 10k.** This affects rise/fall control bias and must be confirmed on hardware. Two 100n bypasses added; MBR0540 retained; LED aperture added; unshrouded header. Mounting-slot defect fixed. |

Shared mechanical changes: our own front-control/rear-component layouts, selected Alpha pots / PJ301M-12 jacks / toggle footprints, different control coordinates and matched 1.6 mm FR-4 panels. Where NLC used stacked boards, the inter-board headers are omitted. These panels are **not replacements for NLC PCBs**, despite retaining the HP widths.

Shared power policy: two fitted series Schottky diodes on every design. Hypster, Sloth, Bongo, Splosh and Choral use SS14; Razors and Valmorification retain MBR0540. This implements the mandatory [polarity-protection rule](../PCB-DESIGN.md). A diode's forward drop reduces the internal rail magnitude compared with a build that bypasses protection, which can slightly affect headroom and rail-derived control ranges. Keyed connectors supplement protection; the two 4 HP designs use unshrouded headers.

## What was verified

- Fresh **native** KiCad 10.0.5 ERC, PCB DRC with schematic parity, panel DRC and native XML netlist exports for all seven: **zero reported issues**. No new exclusions were introduced. See [check summary](validation/design-review/native-checks.json).
- An independent [native-board audit](scripts/audit_native.py) compared fresh schematic XML component sets, values, footprint identifiers and pin nets against PCB pads: **zero mismatches across all seven**. It also checked the raw power nodes, both series-diode orientations and J1's −12V / GND / +12V pin groups. This independently checks capture-to-board consistency, not source-circuit correctness.
- Source circuit pages, written corrections and BOMs were manually compared with the circuit definitions. **The initial polarity review failed for Valmorification:** it misread the PCB traces as well as the ambiguous schematic arrows. The corrected mapping and functional cross-check are recorded in its [circuit review](modules/valmorification/circuit-review.md). ERC, DRC and schematic-to-PCB parity cannot detect a wrong device type consistently copied into both documents. Raster source drawings and ambiguous revisions limit certainty.
- Native copper plots and component geometry were reviewed. The opposite-side through-hole-pad versus component-courtyard check found **no intersections**. This 2D screen does not prove lead clearance under real bodies, sockets, cable plugs or trim adjustments.
- Custom pot, jack and toggle pad/hole geometry was compared with the saved manufacturer drawings. The nominal assembly still needs approximately 1 mm jack spacers and 0.5 mm toggle spacers relative to the 10 mm pot seat; verify the exact purchased variants and lead protrusion. The 4 HP panels use at most 10 mm knobs.
- Exported mounting holes now fit the fixed rail grid on all seven. Updated Razors/Valmorification panel layers and drill slots also match their regenerated artwork. Review evidence is saved in [validation/design-review/](validation/design-review/), including per-board net geometry and bypass distances.
- All fourteen fabrication ZIPs passed integrity/member checks against their export manifests and associated native-board hashes. The [fabrication snapshot](validation/design-review/fabrication-snapshot.json) records the hashes at that revision, including the Valmorification and switch-legend corrections. The boards have since been rerouted; [collection-checks.json](validation/collection-checks.json) and each `validation/fabrication-files.json` hold the current hashes.

## Work needed before treating these as validated designs

1. The layout revision and regenerated exports pass the recorded CAD checks. Preserve the fixed local routes and re-run these checks after edits. Router “zero violations” does not qualify analogue behaviour.
2. Select exact timing-capacitor and hardware variants, then dry-fit printed 1:1 drawings, controls, spacers, washers, threaded rails and the power plug. Check front/rear orientation with physical parts.
3. Build individual prototypes. Check both protected rails, current draw and DC outputs with a current-limited supply before interconnecting them. Confirm protection behaviour under controlled reverse connection and verify regulator heating where applicable.
4. Verify each module's functions: Bongo triggers/decays/pitches/clamps; Hypster controls/inversion/chaotic range; Sloth all rates and CVs over long observations; Splosh all sixteen combinations; Razors thresholds/cascading; Valmor cycling, gates, slew and independent rise/fall. Choral needs clock measurements, DC/gain/balance calibration, regen checks and noise/feedthrough measurements.

No physical assembly, reverse-power experiment, current measurement, oscilloscope test or listening comparison has been performed. The follow-up adds a limited DC SPICE test of Valmorification control direction; no complete module has been simulation-qualified. Source comparison and DRC are necessary evidence, but do not establish that a new PCB behaves like the original NLC hardware.
