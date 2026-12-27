# Let's Splosh A0 circuit review

Source: [NLC build/BOM](reference/build-and-bom.pdf). The circuit has eight dual-polarity rectifiers using four TL072s, producing sixteen outputs from CUSTARD (C), TREACLE (T), NATTO (N) and BATTER (B). The guide's prose saying the example is repeated sixteen times refers to the output count; there are eight op-amps.

The combinations are CT/NB, CN/TB, CB/TN, CTN/B, CTB/N, CNB/T, TNB/C and CTNB. Mixing/feedback networks reconcile to the source's **60 × 100k**: seven per differential section and eleven in the four-input sum. There are exactly sixteen 1k output resistors, sixteen 10k LED resistors, sixteen 1N4148W diodes, twenty jacks and sixteen 3mm LEDs. Positive diode branches conduct from the op-amp to the POS node; negative branches conduct from NEG to the op-amp. Negative indicator LEDs are reversed.

Power decoupling is redistributed for this one-board layout: two 10uF >=25 V rail capacitors and eight local 100nF bypass capacitors, replacing the source board's three 10uF capacitors. SS14 diodes provide series reverse-polarity protection. Use **superbright / high-efficiency 3 mm LEDs**; the source advises retaining at least 10k LED resistance (~0.32 mA at 5 V) to avoid excessive loading.

The slash indicates which inputs feed the op-amp's positive and negative mixing networks. Plus/minus identifies the rectified branch, not an absolute guarantee that every instantaneous voltage stays on one side of zero. At bring-up, inject a known slow bipolar signal into each input separately and confirm the sixteen output mappings and LED polarity before trying audio mixtures.
