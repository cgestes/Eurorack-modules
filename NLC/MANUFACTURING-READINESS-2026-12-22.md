# NLC manufacturing revision — 2026-12-22

**2026-12-23 output-resistor revision:** all 77 applicable 1k output resistors now use Basic C4410, 1206, 0.25 W. The native footprints/routing and order files are revised; earlier 0.5 W specifications are superseded. See [the decision, checks and current order files](OUTPUT-RESISTORS-1206.md).

**The confirmed CAD and assembly-file blockers are corrected. All ten remain unbuilt A0 engineering prototypes, not production-qualified modules.** All ten support bottom-side SMT assembly on a two-layer PCB and have **zero sourcing holds** for a small prototype allowance (`beat-freqs` uses the original Mouser `CD40193BNSR` SO-16-208mil on the rear as a manual-after-reflow SMD part with no stencil paste). No order, vendor DFM review or engineering placement approval has been completed.

[Current JLCPCB jobs](production/README.md) · [Combined component BOM](collection-bom.csv) · [Additional hardware](collection-hardware.csv) · [Offline panel preview](preview/index.html) · [PNG preview](preview/collection-panels.png)

## Single-side JLCPCB assembly

Use **Bottom SMT**, two layers, 1.6 mm FR-4. These dimensions and package pitches fit JLCPCB's published **Economic PCBA** limits: single-sided placement, minimum single-board dimensions 10 × 10 mm, minimum IC pitch 0.4 mm, with no customer-added rails/fiducials required. The smallest pitch here is 0.65 mm. Each electronics board has its own Gerber ZIP, JLC BOM and CPL; panels are separate bare-board orders. This is a match to published capabilities, not a passed vendor DFM inspection. [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)

| Module | Corrected pots | Bottom SMT placements | Manual components | Sourcing status observed 2026-12-22 |
|---|---:|---:|---:|---|
| [Hypster](modules/hypster/output/pcba/README.md) | 7 | 146 | 25 | Prototype allowance covered |
| [Triple Sloth](modules/triple-sloth/output/pcba/README.md) | 2 | 92 | 19 | Prototype allowance covered |
| [Bongo Fury](modules/bongo-fury/output/pcba/README.md) | 6 | 74 | 19 | Prototype allowance covered |
| [Let's Splosh](modules/lets-splosh/output/pcba/README.md) | 0 | 124 | 37 | Prototype allowance covered |
| [Choral Generator](modules/choral-generator/output/pcba/README.md) | 9 | 211 | 38 | Prototype allowance covered |
| [Razors](modules/razors/output/pcba/README.md) | 4 | 46 | 11 | Prototype allowance covered |
| [Valmorification](modules/valmorification/output/pcba/README.md) | 4 | 38 | 12 | Prototype allowance covered |
| [Beat Freqs](modules/beat-freqs/output/pcba/README.md) | 0 | 94 | 36 | Prototype allowance covered (`U3 CD40193BNSR` manual after reflow, no paste) |
| [Bindubba](modules/bindubba/output/pcba/README.md) | 18 | 178 | 66 | Prototype allowance covered |
| [Divide & Conquer](modules/divide-and-conquer/output/pcba/README.md) | 0 | 94 | 27 | Prototype allowance covered |
| **Total** | **50** | **1,097** | **290** | 3 bare test pads, 2 DNP sites and 1 manual SMD (`U3`) excluded |

“Prototype allowance” means two boards plus five spare parts per BOM line. Actual JLC attrition, package handling, availability and stock reservations must be checked at ordering. The manifest locks 70 SMT purchasing choices (**30 JLCPCB Basic, 16 Preferred, 24 other Extended**) with exact MPN/LCSC codes and dated catalogue receipts, maximizing Basic coverage across standard 0805 resistors, 0805 MLCCs (including Basic Murata `GRM21BR61H106KE43L` 10uF 50V, Samsung 1uF/470nF/47pF/22pF and Yageo 100nF), `SS14`, `1N4148W`, `B5819W SL` (drop-in 1A SOD-123 Schottky for 0.5A MBR0540) and `TL072CDT`. Choral uses stocked **TI CD40106BM / C28847**; TI identifies it and BM96 as the same SOIC device in different carriers. [TI packaging equivalence](https://www.ti.com/product/CD40106B/part-details/CD40106BM)

The CPL shares the absolute Gerber origin, with X right/Y up and no bottom-X mirroring. Rotation translation follows JLC's recommended Fabrication Toolkit; native pin-1 positions and nets are included in `placement-audit.json`. Every IC pin 1 and diode cathode still needs checking in the **final engineering placement preview**. Local CSV checks cannot establish the orientation of JLC's particular component-library model. [JLC KiCad export instructions](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad), [final placement review](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)

Pots, jacks, LEDs, toggles, headers, trimmers, DIP sockets/BBDs and vactrols are listed separately for manual assembly. **NSL-32 parts must be fitted after reflow and board cleaning**; they are excluded from factory placement. No MiniMELF parts remain: all signal and Zener diodes are SOD-123. The factory still reviews their actual assembly process.

## Preferred parts, 2026-12-23

JLCPCB charges no loading fee for Basic parts or for Extended parts marked Preferred. Every Extended choice was checked against that list, and these were changed:

| Part | Before | Now | Why it fits |
|---|---|---|---|
| Signal diodes, nine boards | LL4148, MiniMELF | 1N4148W, SOD-123, Basic | Same diode in another package. The new pads lie inside the old ones, so no track moved. |
| Zeners: Hypster, Bongo Fury, Razors | ZMM4V7, ZMM5V1, MiniMELF | BZT52C4V7, BZT52B5V1, SOD-123 | Voltage limits are inside the old ones: 4.47–4.94 V and 5.00–5.20 V. |
| BC847 | Nexperia BC847B | hongjiacheng BC847B | Same gain grade and pins. |
| BC857: Hypster, Choral Generator, Valmorification | Nexperia BC857B | hongjiacheng BC857C | Same pins and voltage, higher gain. Simulated currents move by at most 0.4 % in Hypster and Choral and about 2 % in Valmorification, except 4.5 % at one extreme setting where the B grade itself varies ±3.6 %. |
| 1k8, 18k, 39k, 75k, 82k, 120k, 180k, 270k, 300k, 330k, 2M2 | Yageo | UNI-ROYAL 0805W8F | Same value, 1 %, 0805, 125 mW and 150 V. |

The other 24 Extended choices stay. Most have no Basic or Preferred equivalent in the same package. The Preferred 10M (C26108) had only 75 in stock, and the Basic 78L05 exists only in SOT-89.

## Findings corrected

- **50 pot sites / seven boards:** bracket centres moved from 11.40 to **9.60 mm** and all 100 plated slots lengthened to **2.20 × 1.10 mm** (meeting JLCPCB's ≥2:1 plated-slot ratio) with **2.60 × 1.80 mm** pads (0.20 mm end annular ring, above JLCPCB's 0.18 mm minimum) in both generator paths, local footprint libraries and embedded PCB footprints. Copper was rerouted/nudged and all applicable native and independent clearance checks rerun with zero DRC or cross-side violations. Front control centres were retained.
- **42 further output resistors:** all **77 × 1k** output series resistors now specify Vishay **CRCW08051K00FKEAHP, 0.5 W**. Checks cover all 97 output paths, including Beat's sixteen 2k2 and Sloth's four 4k7 resistors. This bounds rail-to-ground short dissipation; driver temperature, derating and other fault conditions still require qualification.
- **Bongo Fury:** D304/D305 retain copper/mask but have no stencil apertures, no factory placements and explicit DNP instructions. Front -12V marking aligns with pin 1. Front control references, control map, current drill/paste evidence, shared export/BOM/fit handling and combined-BOM grouping are corrected.
- **Choral Generator:** rear socket envelopes are reserved for **ASSMANN A 08-LC-TT**; `BAL1` and the other trimmers are placed outside the power-ribbon exit (`GN2` sits just above Ch2 near `U14`/`U71`, silkscreen-labelled). A reviewed CH3 clock-layer crossing restores the buffer connection. Socket hardware is listed explicitly. Calibration now states **UP (−) for self-oscillation**, DOWN (+) for lower feedback, and CCW for increasing gain trims. The three 47p timing nodes are each 2.374 mm without vias; CH3_CLK2 has three vias. These are geometry measurements, not clock qualification.
- **4 HP boards:** corrected brackets require the narrower **TI TL074CPWR TSSOP-14** at U1 on Razors and Valmorification. Pin nets are unchanged. Valmorification also has an antiparallel **1N4148W D2** protecting the LED from reverse voltage; this is a documented change from upstream and still needs cycling/range measurements.
- **Labels and assembly instructions:** Hypster says GAIN FINE; Sloth says INERTIA; Beat's LEDs now correspond to the same numbered jack positions. Hypster D101–D106 and Razors D201/D202 have explicit service references. All rear headers identify **1/2:-12V**. Splosh instructs cathode-to-pad-1 for all 16 LEDs. Potless modules no longer call for jack-height spacers or unused controls.
- **Deviations and evidence:** Bindubba CW = more slew and Divide & Conquer's swapped output columns are documented. Current power-resistance estimates, transistor evidence, purchasing BOMs and fabrication reports replace stale current-status records; older review evidence is labelled historical.

The upstream PDF refresh found all ten saved build guides identical to the downloaded sources. The circuit comparison is based on the published drawings, errata and targeted native-netlist checks: NLC supplies no upstream CAD/netlist for formal equivalence. The new LED clamp and package/layout changes are described above. No measured equivalence to original NLC hardware is claimed. [Source provenance](validation/production-review-2026-12-22/upstream-source-refresh.json), [current source-correction checks](validation/manufacturing-2026-12-22/source-spotchecks.json)

## Verification completed

All ten have zero native ERC, electronics DRC, panel DRC, unrouted and schematic-parity findings. Independent native net/value/footprint checks, protected-rail checks, opposite-side lead/body checks, conservative via-hole/SMD-pad clearance, fixed bypass/return connections, mechanical envelopes and panel rail-grid checks pass. No rules were weakened to obtain these results.

The ten order archives match their boards and member hashes. Independent Gerber/Excellon readback verifies panel artwork/holes plus actual electronics paste apertures and every plated/nonplated drill feature. All 1,098 factory placements match native references, sides, centres, translated rotations and locked parts. Export and collection gates reject stale evidence, wrong pot spacing, DNP paste and front-side SMT. Seventeen via-guard tests and eight manufacturing/CSV/replay tests pass.

The native-netlist rhythm model passes decoder/gate mapping, jack normals and all 20 odd-divider starting states. Valmorification's DC half-cycle regression passes control-direction checks and verifies the LED clamp's connectivity. These models do not qualify real pulse margins, oscillator behaviour or analogue performance.

Isolated Bongo and Choral generator/SES replays reproduce delivered track/via and footprint/pad geometry and pass native DRC/parity. [Replay receipt](validation/manufacturing-2026-12-22/generator-replay.json) · [Collection receipt](validation/collection-checks.json) · [Rhythm checks](validation/rhythm-logic.json) · [Output ratings](validation/rhythm-output-ratings.json)

Run the reproducible commands in [BUILD.md](BUILD.md#manufacturing-exports-after-the-2026-12-22-correction). Each module's `validation/pcba-readiness.json` records its board hash, file hashes, stock observations and unresolved approval/qualification flags.

## What still prevents production release

1. **Physical stack qualification:** dry-fit real pots, jacks, panel hardware, the selected Choral sockets and the 4 HP ribbon plugs against actual rails. The nominal 1 mm jack spacers leave only 0.9 mm pin protrusion through a 1.6 mm PCB. Qualify those solder joints. Keyed header supplier selection, custom spacers and knob styles remain manual hardware choices; the hardware lists mark them explicitly. Narrow-board jack overhang, tight jack pitch and cable/lead clearances remain physical checks.
2. **Measured function:** current-limited power-up, rail/current/temperature checks, all I/O and normals, control sense/range and loaded outputs on every module. Priorities are Sloth's multi-hour leakage/timing stability and cleaning process; Choral's BBD clock levels/feedthrough, gain/balance setup and L78L05 temperature; Beat's pulse width and falling-edge margin; Bindubba's actual NSL-32 slew range and capacitor choice; Valmorification's closed-loop cycling/range with the added clamp. Audio modules need listening and waveform tests. Record pass/fail limits and results before a batch.
3. **Factory and sourcing release:** recheck all stock/attrition, source `beat-freqs` `U3` (`CD40193BNSR`, Mouser `595-CD40193BNSR`) for manual soldering after reflow, inspect the vendor's actual DFM output and approve final component orientations. No factory order has been submitted.
4. **Finished-unit sale:** Bindubba's CdS NSL-32 requires a product-specific compliance decision. Confirm upstream commercial permissions/attribution and the finished product's applicable obligations before selling units; the front NLC credit alone does not establish a licence or compliance.

A small, controlled A0 build is the next stage. These files remove the known CAD blockers; they do not substitute for the first physical prototype.
