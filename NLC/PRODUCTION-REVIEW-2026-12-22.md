# NLC production-readiness review — 2026-12-22

**2026-12-23 output-resistor revision:** all 77 applicable 1k output resistors now use Basic C4410, 1206, 0.25 W. The native footprints/routing and order files are revised; earlier 0.5 W specifications are superseded. See [the decision, checks and current order files](OUTPUT-RESISTORS-1206.md).

> Historical review. The 2026-12-22 manufacturing revision supersedes its footprint, assembly-file and layout status. See [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md) for the current disposition; hardware qualification remains open.

**Do not release this collection for production.** Seven electronics designs have a confirmed potentiometer footprint mismatch affecting 50 controls. All ten remain engineering prototypes without recorded physical or electrical qualification. Let's Splosh, Beat Freqs and Divide & Conquer are the first candidates for a small prototype build, subject to checking their actual jacks, panels and case fit.

Reviewed commit: `fff91e2212ac03fd474b5a561bcb07f9063097971288f79d988b89e716f658c4`. The working tree was clean at the start. Verification ran against an isolated archive of this commit; all 133 reviewed native schematic, board, project and rule files still matched the workspace at completion. This review adds this report and its evidence; it does not revise copper, schematics, BOMs or fabrication packages.

[Evidence manifest](validation/production-review-2026-12-22/manifest.json) · [Fresh native checks](validation/production-review-2026-12-22/native-summary.json) · [Upstream refresh](validation/production-review-2026-12-22/upstream-source-refresh.json) · [Fresh fabrication comparison](validation/production-review-2026-12-22/fabrication-comparison.json)

**1. P1 — Correct the mounting slots before ordering seven electronics boards.**

The embedded Alpha footprints place bracket-slot centres at ±5.70 mm, giving 11.40 mm spacing. In the [specified Alpha A-1848 drawing, page 1](https://www.taydaelectronics.com/datasheets/files/A-1848alpha.pdf), 11.40 mm is the distance between the outside edges of two 1.80 mm slots. Centre spacing is therefore **9.60 mm**, or ±4.80 mm. The [Alpha T18 drawing, page 2](https://www.thonk.co.uk/wp-content/uploads/2017/12/Alpha-9mm-Vertical-T18-RD901F-40-15K-B50K-0057.pdf) and the saved [RD901F family drawing, page 5](hardware/reference/alpha-rd901f-series.pdf) support the same distinction. Each current slot is 0.90 mm too far from the shaft relative to the specified pattern.

Fresh `hardware/check_panel_parts.py --nlc` exits **1**, reporting these sites:

| Module | Affected pots |
|---|---:|
| Bindubba | 18 |
| Choral Generator | 9 |
| Hypster | 7 |
| Bongo Fury | 6 |
| Razors | 4 |
| Valmorification | 4 |
| Triple Sloth | 2 |
| **Total** | **50** |

This is an existing, still-open issue, independently reproduced here. See [native readback](validation/production-review-2026-12-22/pot-fit.stdout.log) and [hardware notes](../hardware/README.md#existing-nlc-fit-risk). The wrong geometry originates in `modules/bongo-fury/scripts/build_pcb.py` and is propagated by `scripts/pcb.py`. Native DRC does not know the purchased part's bracket spacing.

Close it by selecting the exact pot, checking a sample, correcting the generators and local libraries, updating all embedded footprints, resolving copper/drill clearances, and regenerating the electronics exports and fit evidence. Moving a plated slot can intersect a trace; editing only the library is insufficient. Verify the pot/jack seating-height stack, spacers, washers, knobs and cable clearance on an assembled sample. This is a footprint correction, not a recommendation to redesign the control layout.

**2. P1 — Establish hardware qualification before a production batch.**

The collection records physical-fit and bench verification as false. No measured current, functional acceptance results, assembled fit results or comparison to original NLC hardware was found in the reviewed release records. These designs use independent layouts and several deliberate component choices. NLC's working circuit does not qualify the new copper, assembly or substitutions.

The most significant qualification work is Choral's added clock resistors and BBD calibration; Sloth's slow, high-impedance behaviour; Bindubba's chosen vactrol; and the propagation-delay-sensitive rhythm circuits. The limited Valmorification simulation checks control direction only. The ideal divider simulation checks logical ratios and edge polarity, not real chip delays or marginal input pulses.

Before production, define acceptable operating ranges and pass/fail limits, build and measure a small pilot with the intended parts and assembly process, and record a repeatable final test for each module. Include both rails/current, startup, loaded outputs, control/CV range, normals, indicators, relevant timing/audio behaviour, and temperature/short-circuit behaviour appropriate to the intended operating conditions. Measure against original NLC hardware if claiming equivalent performance; this review establishes no such measured equivalence.

**3. P2 — Resolve Valmorification's LED reverse-bias exposure.**

Fresh native XML confirms `ENV → R24 (3k3) → D1 anode`, with D1 cathode grounded and no antiparallel clamp. The BOM specifies only “3 mm diffused red,” without a reverse-voltage requirement. This follows the upstream circuit and is already noted in the [circuit review](modules/valmorification/circuit-review.md); it is not a new transcription error.

ENV is bipolar. The captured Schmitt network implies a nominal cycling threshold of 0.625 times the Schmitt output magnitude: an illustrative −10.5 V Schmitt level gives approximately −6.56 V ENV. This is a circuit calculation, not a measurement. A series resistor limits breakdown current but does not bound the LED's reverse voltage before breakdown. Production needs an exact LED with a justified operating specification, or a reviewed protection change, followed by waveform/indication testing. Do not select any generic red LED solely by size and colour.

**4. P2 — Freeze parts that determine function and fit.**

The BOMs are useful prototype shopping lists, but several critical entries remain generic or offer alternatives. Examples include Sloth's 68M/100M resistors and biased MLCC timing banks, Bongo's nonlinear red LEDs, and the exact controls and spacers. Bindubba does specify NSL-32, but its response and formed leads have not been qualified. Select approved parts and alternates, capture their assembly requirements, and qualify the resulting range and repeatability. This is especially important when comparing a new build with an upstream example made using different LEDs, LDRs or capacitor batches.

**5. P2 — Collection validation is not a production release gate.**

`scripts/check_collection.py` passes while the separate pot-fit check fails. The shared exporter checks CAD reports, artwork and via evidence, but does not reject the known pot mismatch or require hardware qualification. The existing A0 PROTOTYPE names and README warnings are accurate; a green collection check must not be interpreted as permission to manufacture a production batch. Add an explicit release gate that includes fit, exact parts and qualification evidence before introducing a production status.

**Comparison with the current upstream implementation**

The build/BOM PDF linked by each of the ten live NLC product pages was downloaded again. **All ten are byte-identical to the saved references.** The URLs and hashes are in the [refresh record](validation/production-review-2026-12-22/upstream-source-refresh.json). Source drawings, written corrections and selected PCB images were inspected against the captures and existing reconciliation notes. Fresh native-netlist checks independently reconfirmed the specific corrected connections listed below.

There is no original NLC CAD/netlist in this collection for formal, exhaustive electrical equivalence checking. Matching our schematic, generated definition and PCB proves internal consistency; it cannot by itself prove a correct transcription. No new transcription error was identified in the source paths checked in this review. A full new pin-by-pin trace of every source connection is not claimed.

| Module | Upstream correspondence and deliberate differences | Remaining qualification / disposition |
|---|---|---|
| **Hypster, 12 HP** | Four 1n integrators and six OTAs retained. Current native R64 = 100k Z-inverter feedback and R80 = 1k Y-inverter output resolve duplicate source reference labels. Optional limiter fitted; local bypassing expanded. [Source](modules/hypster/reference/build-and-bom.pdf), schematic p. 8; [author's drawings](modules/hypster/reference/ian-fritz-hypster-paper.pdf), pp. 2–3. | **7 pot footprints held.** Verify chaos, rate/gain/damping ranges, switches, inversions and output swing. |
| **Triple Sloth, 8 HP** | Current version-22 BOM and R7 = 220k correction retained; R48 = 4M7 preserved. Native rectifier polarities are corrected and both pot wipers join the CCW terminal. Ten local bypass capacitors added. [Source](modules/triple-sloth/reference/build-and-bom.pdf), pp. 1, 3, 5 and 11. | **2 pot footprints held.** Select timing parts, control cleanliness/leakage and observe the slow sections over sufficiently long runs. Nominal capacitor values do not establish repeatable periods. |
| **Bongo Fury, 8 HP** | Three TL072 twin-T voices preserve the source topology and 75k feedback. Two optional zeners are DNP on voice 3, a source-supported choice. Grounded input normals and six local bypasses on the new single board. [Source](modules/bongo-fury/reference/bongo-fury-build-and-bom.pdf), schematic p. 3. | **6 pot footprints held.** Verify exact nonlinear LEDs, pitch/decay, self-oscillation, CV range and clipped/unclipped outputs. |
| **Let's Splosh, 12 HP** | Eight rectifier sections produce sixteen outputs with the source input groupings, diode directions and 60 × 100k network. Two rail bulk capacitors and eight local bypasses replace the source decoupling arrangement. [Source](modules/lets-splosh/reference/build-and-bom.pdf), schematic/example p. 2. | **Prototype candidate.** Test every input-to-output combination, LED polarity/visibility and loading; dry-fit the twenty jacks. |
| **Choral Generator, 18 HP** | Corrected 15k feedback / 82k negative-rail bias retained. Three regen switches follow the drawing/panel despite the BOM's count of four. Audio, CV and 1V normals chain 1→2→3. **Fifteen 22Ω clock-driver resistors are our addition**; trimmer footprints and bypassing also differ. [Source](modules/choral-generator/reference/build-and-bom.pdf), corrections/setup pp. 3–4, schematic p. 6. | **9 pot footprints held; highest analogue qualification effort.** Measure BBD clocks, +5V under clipping, feedback sign, bias/gain/balance adjustment, noise and feedthrough. The source's approximately 400 Hz–250 kHz clock range exceeds the V3207's specified 10–200 kHz range. |
| **Razors, 4 HP** | Comparator/summing stages, antiparallel diodes, zener limiters and cascading IN/CV normals retained. Four bypasses added; unshrouded header and new control arrangement. [Source](modules/razors/reference/build-and-bom.pdf), schematic p. 4. | **4 pot footprints held.** Check comparator behaviour, harmonic response, both normals, CV polarity and loaded output levels. |
| **Valmorification, 4 HP** | Native Q1/Q3 are BC857 and Q2/Q4 BC847; the earlier reversed types are corrected. R1/R2 = 100k follows the source PCB/BOM rather than the older 10k schematic labels. Cycling normal retained; OUT/INV positions differ. [Source](modules/valmorification/reference/build-and-bom.pdf), pp. 2, 4–5. | **4 pot footprints held; LED specification/protection open.** Verify complete cycling, gate/slew modes, rate/slope range and CV response. The DC steering test passes but does not qualify the full oscillator. |
| **Beat Freqs, 8 HP** | Current two-input/sixteen-output Beat Freqs, not the older Beat Freq. Counter/decoder mapping retained. CD40193 uses TSSOP and CD4555 narrow SOIC; unused preset inputs tied low; bypassing expanded. [Source](modules/beat-freqs/reference/build-and-bom.pdf), schematic p. 3. | **Prototype candidate.** Verify actual pulse widths, thresholds, coincident clocks, startup and loaded gates. Its tightest nominal via-hole-to-SMD-pad gap is 0.1500 mm: passing the rule does not establish a fabricator's tolerance capability. |
| **Bindubba, 28 HP** | Asymmetric preset feedback, row/column selection, gate mapping and CV buffers retained. The two slew-CV switch contacts now remain open. Drawing/BOM count discrepancies are documented. **NSL-32 replaces an unspecified LED/LDR assembly**; 470n slew capacitors and stronger output-resistor specifications are selected. [Source](modules/bindubba/reference/build-and-bom.pdf), schematic p. 3. | **18 pot footprints held.** Qualify lead forming, slew range/variation, jump timing, CV tracking and loaded gates. NSL-32 cannot be assumed to reproduce the original homemade vactrol's response. |
| **Divide & Conquer, 8 HP** | Binary and odd/fractional divider topology retained. The /7 XOR now takes final **Q**, not /Q, matching source; native logic tests check edge polarity as well as ratios. Output pairs use 1k per the v4 BOM/PCB rather than the drawing's 4k7; output series resistors have upgraded ratings. [Source](modules/divide-and-conquer/reference/build-and-bom.pdf), schematic p. 2. | **Prototype candidate.** Verify all fourteen ratios, edge timing, duty cycles, startup, normals and slow/marginal clocks with actual chips. |

For Choral's clock limits, see the [Coolaudio V3207 specification](https://aionfx.com/app/files/datasheets/coolaudio-v3207.pdf). Operation outside that specified range is inherited from the NLC design; it is not proof of a new failure, but cannot carry the datasheet's performance assurances.

All ten preserve source HP widths and credit NLC. These are new matched PCB/panel pairs, generally consolidating stacked upstream boards. They have additional local decoupling and fitted protection on both supply rails. They are not replacement panels for original NLC PCBs. The geometry audits verify protected power connections, local bypass routes and no detected opposite-side lead/courtyard intersections; actual assembly tolerances remain untested.

**Fresh verification and earlier defects**

| Check | Result at the reviewed commit |
|---|---|
| KiCad 10.0.5 ERC, electronics DRC with schematic parity, panel DRC | **30/30 pass**, including all severities/exclusions; zero unrouted items |
| Fresh schematic XML versus checked-in XML | All ten component/value/footprint sets and pin connectivity agree |
| Independent XML versus native PCB audit | **1,391 components**, zero reported value/footprint/pin-net mismatches; both power rails protected |
| Local bypass/return routes, critical routes, supply widths | All ten pass current native checks |
| Conservative via-hole/SMD-pad measurement | All ten pass the 0.15 mm rule with outward polygons and zero acceptance tolerance; no offending vias |
| Native board height / body / pad envelope | All ten pass: seven at 108.5 mm, rhythm three at 110 mm |
| Panel Gerber artwork, outline/drills and fixed rail grid | All ten pass their applicable checkers |
| Fabrication packages versus new native exports | **20/20 ZIPs, 200/200 members** match after excluding creation timestamps only |
| Electronics paste layers | Present in all ten electronics ZIPs; the earlier rhythm omission is closed |
| Rhythm logic | Capture, decoder/gate maps, normals, divider ratios and integer-output edge polarity pass; all 20 local odd-divider starting states exercised |
| Rhythm output-resistor ratings | 51 checked; 35 selected 1k series resistors carry the specified 0.5 W part |
| Valmorification DC steering regression | Corrected control directions pass; intentionally wrong historical assignments reproduce wrong directions |
| Via-guard regression suite | **17 tests pass** |
| Pot bracket fit | **FAIL: 50 sites on seven modules** |
| Hardware qualification | **No qualifying measurements in the reviewed release records** |

The initial combined panel-plot command stopped at Bongo Fury because it uses a separate generator and has no shared `design.json`. The documented nine-module shared checker and Bongo's own checker were then run separately and both passed. The initial tooling error is retained in the logs and is not a PCB defect.

The earlier via-in-pad, excessive rhythm-board height, 4 HP rail-slot, Valmorification transistor-type, Bindubba slew-normal and Divide & Conquer /7-feedback defects are corrected in this revision. The fresh source checks and native reports support that disposition. Historical reports describe older boards and should not be used as current release evidence.

**Concrete next steps**

1. Select and physically inspect the intended Alpha pots. Correct the 50 footprint sites and regenerate affected fabrication files, preserving the reviewed circuitry and control positions.
2. Resolve Valmorification's LED specification/protection and freeze the parts that determine timing, slew and fit. Include this evidence in a release gate that cannot pass with the pot-fit failure.
3. Dry-fit and build a small pilot. Start with Let's Splosh, Beat Freqs and Divide & Conquer; follow with the corrected pot-bearing designs. Give Choral its own clock/audio calibration session and Sloth a long observation run.
4. Record the measurements, final assembly process and acceptance limits against the exact board/BOM revisions. Release a production revision only after the pilot meets those limits.

**Reproducing the checks**

Use the tools and interpreters documented in [BUILD.md](BUILD.md). Most checkers write evidence, so work on an isolated copy when preserving an existing release. This run used `/tmp/nlc-production-review-20261222-fff91e2`, exported with `git archive` from the reviewed commit. It made fresh KiCad XML exports before running native/netlist checks. DRC examined the saved board fills without saving or modifying the boards. Fresh Gerbers and drills were emitted into a separate directory for comparison with the ZIPs; only timestamp lines were ignored.

From the repository root, the directly reproducible failing check is:

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
"$kp" hardware/check_panel_parts.py --nlc
```

After fresh native XML exports, the [targeted source checker](validation/production-review-2026-12-22/source_spotchecks.py) can be run with the project Python. It accepts an optional absolute `NLC` directory to inspect a separate snapshot. Exact native commands are recorded per module in [native-summary.json](validation/production-review-2026-12-22/native-summary.json); other commands and results are in [checks-summary.json](validation/production-review-2026-12-22/checks-summary.json). The [manifest](validation/production-review-2026-12-22/manifest.json) binds these results to native file hashes.
