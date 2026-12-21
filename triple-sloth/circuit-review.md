# Triple Sloth A0 circuit review

Use the [current 8 HP guide](reference/build-and-bom.pdf), including its version 22 BOM on page 3. References follow the earlier labelled circuit drawing where useful; this is a new single-board layout, not either original board revision.

R7 is 220k per the guide's Inertia correction. R48 remains the 4M7 series element in the Apathy limiting path. The rectifier diodes follow the guide's correction: D1 anode at the op-amp output/cathode at POS, D2 anode at NEG/cathode at the op-amp output. Output labels identify these two rectifier branches; their response depends on the three weighted inputs.

The version 22 resistor quantities match: 14 × 100k; 1 × 220k; 2 × 470k; 4 × 1M; 2 × 4M7; 1 × 6M8; 4 × 10M; 1 × 68M; 1 × 100M. Its seven 1k output resistors are retained. The source's eleven “4k7 / RL” positions become eight 4k7 resistors plus three 1k LED resistors for the selected red/green LEDs. Nine 1uF and sixteen total 10uF capacitors match the version 22 counts; ten local 100nF bypass capacitors are added.

Torpor uses B10k, Apathy B100k; there is no Inertia pot. Three TL074s and two TL072s provide the original sections and buffers. All thirteen jacks and three two-pin bipolar LEDs are retained.

Clean flux from high-impedance nodes carefully, especially around the 68M/100M resistors. Leakage and MLCC effective capacitance can change the very slow behaviour. Check X/Y/Z and difference outputs, both CV inputs and pot response; allow enough observation time for Inertia. No oscillation-period measurements are claimed yet.

The [layout correction](../LAYOUT-REVISION.md) shortens the first summing nodes to 13.3–20.6 mm and routes all nine summing nets without vias. Bypass capacitors now connect directly at the IC supply pins. Clean and dry the assembled board before measuring leakage and slow periods; capacitor selection and measured rate qualification remain outstanding. Passing CAD checks does not establish the multi-minute periods.
