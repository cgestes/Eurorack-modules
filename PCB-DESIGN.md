# PCB design guidelines

Shared requirements for all our PCB designs.

## Power polarity protection

**Always include electrical reverse-polarity protection at the power input.** This applies to every new design and revision, including designs adapted from existing circuits.

- Protect every incoming supply rail. For Eurorack designs, this includes both +12 V and -12 V.
- Include the protection components in the schematic, PCB layout and BOM.
- Keyed connectors and clear polarity markings supplement electrical protection; they do not replace it.
- Check connector pin numbering, diode orientation and the actual PCB power paths. Protection parts must be fitted, with no unintended bypass around them.

## IC supply bypassing

**Place bypass capacitors as close as practicable to the actual IC supply pins.** Proximity to the package centre does not establish correct placement.

- Check every IC supply rail against its datasheet, including both positive and negative rails on bipolar ICs. Use the specified capacitor values, types and connections; regulator input/output capacitors also have device-specific requirements.
- Place the IC and its bypass capacitors together before routing signals. Prefer the same PCB side and a direct, short connection between the capacitor's supply pad and the IC supply pad.
- Inspect the complete high-frequency current loop, including the capacitor's ground connection and the IC's return path. Keep it short and compact; minimise detours and unnecessary layer changes, and avoid routing the return across gaps in the ground plane.
- Verify the final routed connection, not just component-centre or pad-centre distance. A nearby capacitor connected through a long route is not effective local placement. Bulk rail capacitors do not replace local high-frequency bypassing.
- Record the IC reference, supply pin/rail and corresponding capacitor during review. Use the datasheet's layout guidance for any numeric target; a universal distance limit is not a substitute for checking the loop. Document any placement exception and its justification.
- Repeat this check after automatic placement, autorouting or manual edits. ERC and DRC do not establish adequate bypass placement.

## Timing, clock and high-impedance nodes

- Identify sensitive nets before placement. Group timing/feedback components around their associated IC pins; minimise critical trace lengths, branches, exposed node area and vias.
- Keep clock drivers, damping components and loads together. Review return paths and separation from audio and high-impedance inputs to limit coupling.
- Treat very high-value resistor nodes as leakage-sensitive. Specify cleaning, assess whether guarding is needed, and keep unrelated signals away.
- Select actual timing-capacitor part numbers. Check effective capacitance under DC bias, leakage, tolerance and temperature behaviour where they determine timing or stability.
- Document changes such as added clock-output resistors. Plan measurements at the receiving IC pins for clock levels, transitions, ringing and audio feedthrough over the intended operating range.

## Panel mounting

- Check the exported drill files against the fixed Eurorack rail grid, independently of the panel generator: nominal M3 screw centres at x = 7.5 + n × 5.08 mm from the left edge, y = 3.0 and 125.5 mm on a 128.5 mm panel. See the [Doepfer mechanical drawing](https://www.doepfer.de/a100_man/A100FP.gif).
- A single mounting-slot column on a 4 HP panel belongs at x = 7.5 mm; do not centre it on the panel width.
- Check screw diameter, washer clearance and manufacturing tolerances, then dry-fit the panel on threaded rails. Sliding nuts alone do not verify compatibility with the fixed grid.

## Footprints and assembly

- Verify symbol-to-pad pin mapping, polarity and dimensions against the exact purchased part's drawing, including jack normals, transistor pinouts and potentiometer wipers.
- Check through-hole lead clearance beneath components on the opposite side, plus sockets, cable plugs and trimmer access. A 2D courtyard check alone does not establish assembled clearance.
- Dry-fit the intended controls, spacers, nuts, knobs and panel/PCB stack. Check seat heights, lead protrusion, board edges and neighbouring-module clearance.

## Layout review before fabrication

- [ ] Source circuit, BOM corrections, optional/DNP parts and deliberate deviations are reconciled and documented.
- [ ] Both supply protections, every IC's bypass placement/return loop, and sensitive analogue/clock routes have been manually reviewed on the final layout.
- [ ] Exact footprints, assembly clearances and exported panel mounting holes have been checked.
- [ ] Fresh native ERC, PCB/panel DRC and schematic parity pass; PCB pads agree with the captured schematic. Investigate reported issues rather than suppressing them to obtain a pass.
- [ ] Fabrication files, assembly drawings and BOM match the reviewed revision. Regenerate affected exports after changes.
- [ ] Open risks and required prototype measurements are recorded. Distinguish CAD checks from measured physical fit, protection behaviour, current draw, stability and audio performance; unresolved prototypes remain labelled as such.

The [collection design review](DESIGN-REVIEW.md) records the findings that motivated these checks. Apply them to every new design and revision; previous passing reports do not cover a changed layout.
