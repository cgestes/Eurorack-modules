# Triple Sloth A0 circuit review

Use the [current 8 HP guide](reference/build-and-bom.pdf), including its version 22 BOM on page 3. References follow the earlier labelled circuit drawing where useful; this is a new single-board layout, not either original board revision.

R7 is 220k per the guide's Inertia correction. R48 remains the 4M7 series element in the Apathy limiting path. The rectifier diodes follow the guide's correction: D1 anode at the op-amp output/cathode at POS, D2 anode at NEG/cathode at the op-amp output. Output labels identify these two rectifier branches; their response depends on the three weighted inputs.

The version 22 resistor quantities match: 14 × 100k; 1 × 220k; 2 × 470k; 4 × 1M; 2 × 4M7; 1 × 6M8; 4 × 10M; 1 × 68M; 1 × 100M. Use 5% or 10% high-ohm 0805 resistors for 68M/100M (standard 1% 0805 thick-film stops at 10M). Its seven 1k output resistors are retained. The source's eleven “4k7 / RL” positions become eight 4k7 resistors plus three 1k LED resistors for the selected red/green LEDs. Nine 1uF 25V and sixteen total 10uF 25V capacitors match the version 22 counts (4/5/5 in Inertia/Apathy/Torpor plus two power bulk caps); ten local 100nF bypass capacitors are added.

Panel columns match NLC's layout: **APATHY (left, B100k)**, **INERTIA (centre, no pot)**, **TORPOR (right, B10k)**, with each pot and CV jack directly above its own column and `−` (left) / `+` (right) difference outputs below. Each pot's wiper joins its CCW pin, as on NLC's version 22 board, so clockwise lowers the resistance; an earlier version of this board turned the other way. CV jack normals are grounded when unpatched. Three TL074s and two TL072s provide the original sections and buffers. All thirteen jacks and three two-pin bipolar LEDs are retained.

Clean flux from high-impedance nodes carefully, especially around the 68M/100M resistors. Leakage and MLCC effective capacitance can change the very slow behaviour. Check X/Y/Z and difference outputs, both CV inputs and pot response; allow enough observation time for Inertia. No oscillation-period measurements are claimed yet.

The [layout correction](../LAYOUT-REVISION.md) shortens the first summing nodes to 13.3–20.6 mm and routes all nine summing nets without vias. Bypass capacitors now connect directly at the IC supply pins. Clean and dry the assembled board before measuring leakage and slow periods; capacitor selection and measured rate qualification remain outstanding. Passing CAD checks does not establish the multi-minute periods.
