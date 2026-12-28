# PCB design guidelines

Shared requirements for all our PCB designs.

## PCB design ID and revision

Give each distinct PCB design a permanent, repository-wide ID and a fabrication revision. For example, in `RAS-CORE R02`, `RAS-CORE` identifies the design and `R02` identifies the bare board revision. Record both in the design source and build notes. Keep the ID through product renames and never reassign it. Each board in a stack, expander and PCB faceplate has its own identity. List it in the module's [manifest](REPOSITORY-LAYOUT.md#1-stable-modules-and-versioned-prototypes).

- **Mark the finished board.** Reserve room for the ID and revision before routing. Print both in legible silkscreen on each board, clear of components, mounting hardware and cut lines. Prefer a side visible after assembly and the rear of a faceplate. On reversible panels use a discreet readable location. The mark must survive separation from any production panel. A mark on the rail alone is insufficient.
- **Control revisions.** Once a design has gone to fabrication, advance the revision before changing its copper, mask, legend, holes, outline or layer construction. Concurrent bare-board variants must have distinct markings. A repeat order of the same board keeps its mark. Changes confined to the carrier, tabs outside the finished profile or stencil belong to the production job.
- **Distinguish assembly options.** Keep the bare-board identity for parts-only changes. Record the fitted option in the assembly record and visibly mark it on the assembled board when it affects compatibility. For example, distinguish Rastouille Core `R1 68R` for the joystick from `R1 330R` with a label or marked option box.
- **Verify the upload.** Read the actual plotted legend at 1:1, including the rear view and every instance on a panel. Check it against the source, build drawing and board list for the job. Record the IDs and revisions with the exact files submitted to the fabricator. Preserve the original markings and files of earlier runs.

## JLCPCB assembly parts

For Economic assembly, prefer **Basic** and **Extended (Preferred)** equally. JLCPCB waives the [feeder loading fee](https://jlcpcb.com/help/article/pcb-assembly-faqs) for both. Compare unit cost and available stock among parts that meet the required value, tolerance, rating, footprint and performance. Allow for the loading fee when an ordinary Extended part is needed. Verify the tier and availability in the live quote.

## Standard panel parts

For all modules, favour [Thonk and Tayda panel parts](hardware/README.md) with the following specifications.

- Choose vertical 9 mm T18 spline pots. Prefer B10K or B100K for linear controls and A10K or A100K for audio taper. Use Thonk Alpha single or dual gang, or Tayda A-5622 and A-5623 for matching single linear controls. Preserve the circuit's resistance, taper and gang count.
- Check **bracket centres** separately from the outside span. Alpha single uses 9.60 mm centres. Alpha dual and Tayda RV9312NO use 9.50 mm with different slot widths. Run the [footprint check](hardware/README.md#read-only-checks) before fabrication and dry-fit the exact ordered variant.
- Use Thonkiconn mono jacks with a normalled tip and green stereo Thonkiconns for TRS. Keep clearance under the barrel.
- Use Dailywell DW9 where SPDT ON–OFF–(ON) is required. Verify mechanical fit, maintained end, open centre and momentary return.

Use the [4ms KiCad library](https://github.com/4ms/4ms-kicad-lib) as an independent Eurorack reference. The [footprint comparison](hardware/README.md#eurorack-footprint-references) shows which Alpha and Thonkiconn dimensions carry over to our boards.

## Power polarity protection

**Always include electrical reverse-polarity protection at the power input.** This applies to every new design and revision, including designs adapted from existing circuits.

- Protect every incoming supply rail. For Eurorack designs, this includes both +12 V and -12 V.
- Include the protection components in the schematic, PCB layout and BOM.
- Keyed connectors and clear polarity markings supplement electrical protection; they do not replace it.
- Check connector pin numbering, diode orientation and the actual PCB power paths. Protection parts must be fitted, with no unintended bypass around them.
- Put a readable **-12V / pin-1 marking on the connector side**, outside the installed connector body and cable exit. Check the mirrored rear artwork, real pin groups and visibility with the selected header. A front-only mark is insufficient for a rear connector, especially an unshrouded one.

## Circuit transcription and readability

- Reconcile device **type and polarity**, not only pin numbers and BOM totals. A pair of NPN/PNP swaps can retain the correct total quantities and pass every connectivity check while changing the circuit function.
- Cross-check ambiguous source symbols against the labelled PCB, manufacturer pinout and expected circuit action. Record which source transistor maps to each new reference; do not treat an arrow interpretation or a second copy of the same capture as independent evidence.
- Check control direction, normalled inputs, feedback signs and limiting behaviour. Use a focused simulation or calculation where it distinguishes competing interpretations, and state its models and limits. It does not replace prototype testing.
- Draw critical feedback and current-steering sections with visible connections and signal flow. Global labels are useful between blocks but an all-label grid makes functional review harder. Preserve a clear source-to-capture mapping and verify the netlist after any presentation-only redraw.
- When a review was wrong, correct its claims and affected outputs explicitly. ERC/DRC/parity verify internal consistency, not fidelity to an external source or intended function.

## Supply distribution and ground returns

- Plan rail trunks for expected shared current and allowable voltage drop; default to **at least 0.50 mm** for these small two-layer Eurorack designs. Check the longest loaded paths, copper thickness and protection/regulator drop. Trace resistance alone does not establish supply quality.
- Use short, documented necks where fine-pitch pads or clearance require them; widen the clear part of the route. Record residual narrow sections and their effect instead of silently routing the whole supply like a signal. Keep local bypass connections short even when a wider trunk would require a detour.
- Provide local ground-layer connections at bypass capacitors and IC returns, plus stitching where it helps continuity. Inspect the **filled copper** after final routing: a via near a capacitor is ineffective if it lands in an isolated island or across a return-path slot.
- Refill zones and repeat DRC, fixed-route and return checks after widening rails. Wider supply tracks can cut ground pours or starve thermal reliefs. Do not waive these effects to meet a width target.

## IC supply bypassing

**Place bypass capacitors as close as practicable to the actual IC supply pins.** Proximity to the package centre does not establish correct placement.

- Identify supply pins by the device datasheet and native symbol pin type. CMOS inputs tied high, preset enables and analogue-switch common pins may share the supply net; they are **not** substitute bypass targets. Placement manifests must record the actual VDD/VCC pin number, and an independent netlist check must verify it.

- Check every IC supply rail against its datasheet, including both positive and negative rails on bipolar ICs. Use the specified capacitor values, types and connections; regulator input/output capacitors also have device-specific requirements.
- Place the IC and its bypass capacitors together before routing signals. Prefer the same PCB side and a direct, short connection between the capacitor's supply pad and the IC supply pad.
- Inspect the complete high-frequency current loop, including the capacitor's ground connection and the IC's return path. Keep it short and compact; minimise detours and unnecessary layer changes, and avoid routing the return across gaps in the ground plane.
- Verify the final routed connection, not just component-centre or pad-centre distance. A nearby capacitor connected through a long route is not effective local placement. Bulk rail capacitors do not replace local high-frequency bypassing.
- Record the IC reference, supply pin/rail and corresponding capacitor during review. Use the datasheet's layout guidance for any numeric target; a universal distance limit is not a substitute for checking the loop. Document any placement exception and its justification.
- Repeat this check after automatic placement, autorouting or manual edits. ERC and DRC do not establish adequate bypass placement.

## Timing, clock and high-impedance nodes

- Check the exact CMOS family and ordering suffix against supply voltage, pinout and physical package. Narrow SOIC, wide SOIC and TSSOP are not interchangeable footprints; 74HC is not a substitute for 4000B logic on a 12 V rail. Hold every unused CMOS input at a defined level.
- For counters and dividers, verify feedback pin maps, all output ratios, edge polarity, preset/reset behaviour and jack normals. Ideal logic simulation should include initial states; real propagation delays, slow input edges and coincident clocks still require bench measurements. Keep those claims separate.

- Identify sensitive nets before placement. Group timing/feedback components around their associated IC pins; minimise critical trace lengths, branches, exposed node area and vias.
- Keep clock drivers, damping components and loads together. Review return paths and separation from audio and high-impedance inputs to limit coupling.
- Treat very high-value resistor nodes as leakage-sensitive. Specify cleaning, assess whether guarding is needed, and keep unrelated signals away.
- Select actual timing-capacitor part numbers. Check effective capacitance under DC bias, leakage, tolerance and temperature behaviour where they determine timing or stability.
- Document changes such as added clock-output resistors. Plan measurements at the receiving IC pins for clock levels, transitions, ringing and audio feedthrough over the intended operating range.

## Panel mounting

- **Below 8 HP**, use exactly two rack mounting holes or slots, one at the top and one at the bottom. **At 8 HP and above**, use four, two per rail. Use nominal HP for this decision. An 8 HP panel trimmed to 40.32 mm still takes four screws.
- Check the exported drills against the fixed Eurorack rail grid independently of the panel generator. Nominal M3 screw centres lie at x = 7.5 + n × 5.08 mm from the left edge, y = 3.0 and 125.5 mm on a 128.5 mm panel. See the [Doepfer mechanical drawing](https://www.doepfer.de/a100_man/A100FP.gif).
- For a single column choose the middle grid position, taking the left one on even widths. The module generator uses x = 2.42 mm for 1–2 HP, 7.50 mm for 3–4 HP, 12.58 mm for 5–6 HP and 17.66 mm for 7 HP. It uses round holes on 1–2 HP to leave material at the edge.
- Check screw diameter, washer clearance and manufacturing tolerances, then dry-fit the panel on threaded rails. Sliding nuts alone do not verify compatibility with the fixed grid.

## Output series resistors

Default to **1206, 1%, 0.25 W, JLCPCB Basic** for 1 kΩ jack output series resistors. This is the owner's 2026-12-23 decision and an exception to the 0402 ordinary-passive default. Reserve the larger footprint before routing. The current choice is [UNI-ROYAL 1206W4F1001T5E, C4410](https://jlcpcb.com/partdetail/C4410); recheck its library class and stock when ordering.

Calculate sustained ground-short dissipation using the highest intended rail and lowest resistance. For a ±12 V system with a ±5% rail envelope and a 1% 1 kΩ resistor, `12.6² / 990 = 0.1604 W`; the nominal 12 V calculation is only 0.144 W. Ordinary 0805 0.125 W parts do not cover this fault. The selected 1206 part is rated 0.25 W through 70°C ambient, then derates linearly to zero at 155°C ([manufacturer datasheet, section 8](https://datasheet.lcsc.com/datasheet/pdf/f42da6c80a0747bae77c2f98f4e46d1d.pdf?productCode=C4410)). At 85°C its permitted power is 0.2059 W. That temperature is a calculation envelope, not a measured enclosure temperature; check the actual board, driver and resistor temperatures on the prototype.

This default covers these 1 kΩ outputs shorted to ground. Recalculate for other resistor values, supply voltages, continuous loads or output-to-output/opposite-rail faults; choose a higher rating or a different protection circuit when needed. Package size alone does not establish a power rating. Keep distinct values, footprints and ratings separate in the BOM and shopping list.

Changing 0805 to 1206 requires native schematic and PCB footprint updates, local clearance/route review, renewed ERC/DRC/parity and assembly checks, and regenerated BOM/CPL/Gerbers. Do not select a 1206 part for existing 0805 pads.

## Footprints and assembly

- Keep ordinary via holes out of SMD solder pads. Tenting does not fill a hole, and the pad's solder-mask opening can expose a nominally tented via. Require at least **0.15 mm drilled-hole-edge to SMD-pad-edge clearance**, including same-net and locked vias; target 0.20 mm for planned local returns. With a 0.60/0.30 mm via, the 0.15 mm minimum also prevents its copper annulus overlapping the pad. Filled/capped via-in-pad requires an explicitly specified fabrication process.
- Enforce this in a native custom DRC rule and an independent pad-polygon/via-hole check on the **final** board. [via_rules.py](tools/boardkit/via_rules.py) has both. Bind the report to the board hash and refuse fabrication export if the report is missing, stale or failing. Recheck after importing an autorouter session; pre-existing fixed vias can cause a router to allow via-in-pad globally.
- Approximate curved pad edges **outward**, with a stated error bound (0.001 mm in our review), so a rounded corner cannot make a gap appear larger. Apply the clearance minimum without an acceptance tolerance and round reported minima down. Validate with known rounded-corner gaps on both sides of the limit and an old failing board, including locked and same-net vias.
- At export, require every measurement-method field to match the reviewed method, an explicitly empty offender list, and a finite minimum consistent with the required clearance. Reject missing fields, a looser error/tolerance setting, or a passing count contradicted by a failing minimum. A null minimum is valid only when there are no vias or no surface-mount pads.
- Check output-series resistor dissipation for a sustained short to ground, using the intended rail envelope and resistor tolerance. Record an appropriate power rating and thermal derating in the BOM; keep different ratings separate in the combined shopping list even when resistance and footprint match.
- Verify symbol-to-pad pin mapping, polarity and dimensions against the exact purchased part's drawing, including jack normals, transistor pinouts and potentiometer wipers.
- Record a toggle's **lever-position/contact truth table**. Lever direction usually opposes the closed terminal pair; label the physical up/down states spatially and check the actual purchased switch with a meter before soldering. Confirm centre-off action separately.
- Provide legible component references on the assembly side wherever space allows. If dense placement requires references in assembly drawings instead, supply current mirrored rear and front drawings with unambiguous orientation, values and pin-1/polarity marks; record that assembly depends on those drawings.
- Check through-hole lead clearance beneath components on the opposite side, plus sockets, cable plugs and trimmer access. A 2D courtyard check alone does not establish assembled clearance.
- Dry-fit the intended controls, spacers, nuts, knobs and panel/PCB stack. Check seat heights, lead protrusion, board edges and neighbouring-module clearance.
- Check the electronics PCB against the case's rail opening and insertion path before placement. Record the allowed panel-relative X/Y envelope and assembly depth; check the board outline, courtyards, pad copper, bodies and connector/cable envelope. [Elby's published parallel-PCB guidance](https://www.elby-designs.com/webtek/documents/eurosynth/mechanical_specification.htm) limits height to 110 mm. A larger board needs a documented case-specific fit assessment. Panel height and rail mounting-hole alignment are not PCB-fit checks.
- Inspect the actual plotted panel glyphs at readable magnification and on a 1:1 print, including adjacent multi-digit labels. Require distinct characters and spacing after width fitting. Minimum copper/silk feature checks do not detect semantic label collisions.
- After the last board save, measure native Edge.Cuts independently of the declared dimensions; keep pads inside the PCB, fitted bodies inside its rail-height envelope and the module's panel width. Record assembly courtyards separately from physical bodies: a small courtyard margin overhang is not itself a protruding part. Project validation must reject stale mechanical evidence.
- Keep panel illustration clear of control bodies, lettering and apertures. Feature-repair operations can grow a polygon into a drill keepout; recheck the final native panel with DRC, then independently read its plotted Gerbers. Passing geometry alone does not establish label legibility or real finish appearance.

## Layout review before fabrication

- [ ] Source circuit, BOM corrections, optional/DNP parts and deliberate deviations are reconciled and documented.
- [ ] Transistor types, feedback/control directions and toggle contact states have an independent functional/source check; ambiguous evidence and simulation limits are recorded.
- [ ] Both supply protections, every IC's bypass placement/return loop, and sensitive analogue/clock routes have been manually reviewed on the final layout.
- [ ] Supply widths, narrow-section exceptions and estimated loaded voltage drops are reviewed; rear power markings are visible with the connector installed.
- [ ] Exact footprints, assembly clearances and exported panel mounting holes have been checked.
- [ ] Fresh native ERC, PCB/panel DRC and schematic parity pass; PCB pads agree with the captured schematic. Investigate reported issues rather than suppressing them to obtain a pass.
- [ ] Fabrication files, assembly drawings and BOM match the reviewed revision. Regenerate affected exports after changes.
- [ ] Rail/case envelope, insertion path and complete panel/PCB stack checked; actual plotted labels readable with distinct glyphs.
- [ ] Open risks and required prototype measurements are recorded. Distinguish CAD checks from measured physical fit, protection behaviour, current draw, stability and audio performance; unresolved prototypes remain labelled as such.

Keep project-specific dimensions, validation commands and review findings with each design or collection. Apply these requirements to every new design and revision; previous passing reports do not cover a changed layout.
