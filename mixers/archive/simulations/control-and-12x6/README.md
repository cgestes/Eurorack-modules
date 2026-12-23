# Doseur A2 · system study 01

This is a pre-layout engineering study. The five-sheet system document shows the intended links, audio flow, CV laws, component allowances and two repeatable analog circuits. Doseur CV stays optional. The model assumes an AC audio path, six stereo channels, a dual level pot per channel and separate SSI2164 cells already used for soft muting. The two DC commands per pair control those same cells. No audio is sent to Doseur CV.

## Reproduce the checks

Use a fresh directory with ngspice and Python 3 installed. These commands regenerate the .txt and .csv results in that directory.

```sh
ngspice -b control.cir
ngspice -b taper.cir
python3 check.py
python3 grid.py
```

- control.cir covers one pair with linear-in-dB control. taper.cir adds a separate two-segment response to each of the common, left and right attenuation requests. Both are readable resistor-level netlists for behavioural debugging. Units for the resistor networks use ngspice conventions. test K is a 0 to 5 V pot wiper. BAL is a signed control, with 0 V when absent. VCA is a unipolar input normally connected to 5 V. A 10 V case checks model limiting only. It does not show that hardware can accept 10 V.
- The basic option uses six op-amp sections per Doseur CV channel. The shaped option uses nine. X7 and X8 on both sheets of model code belong to the mixer. The 10k half-supply divider and 1 µF bypass are shared across six rows. Link pulldowns, switches and output buffers are counted on the mixer side. No real IC macro-models or package pin assignments are used.
- check.py compares 240 basic and 420 shaped DC bias cases against independent calculations. It allows 0.02 dB error relative to the ideal model. Variations in the modelled DC solution are tiny compared with analog tolerance. Do not interpret calculated attenuation as a noise or mute specification.
- grid.py writes grid.cir and runs 24 unit excitations plus one simultaneous 5 V peak equivalent on all channels. It verifies both rows of main and send outputs separately, 700 checks in total. Controlled sources stand in for post-channel sources and buffered patch links. Independent gains are shared across each L/R pair. Rows are numbered from top to bottom. Main and send A–F output voltages are read from row 2. A–C and D–F denote successive banks of identical 3-send modules.
- grid.cir models DC ratios after the coupling stage. It is not a DC path from a front jack. The two models test different blocks and are not an integrated mixer simulation.

## Prototype decisions

1. Test a single L/R pair. Measure centre matching, zero CV, the 0–1 V knee, control feedthrough and release from saturation. Compare the basic and shaped laws with a real envelope. Select the control law before layout. The estimated 220 nF by 6.7 kΩ control pole is around 108 Hz when driven. This is a starting point for envelopes, not a wideband modulation specification.
2. Keep the 5 V command reference and DC returns well defined. Design the jack normals, CV protection, supply, power sequencing, independent L/R selectors, op-amp termination and decoupling. Verify switch transients with and without the expander.
3. Prototype buffered one-way row and column cables with keyed, incompatible headers. Verify stability, ground offset, accumulated noise, crosstalk, overload and absolute polarity. The 80 kΩ / 10 kΩ summer is a ratio demonstration. Choose actual precision networks, stability components, protection and the operating level after testing.
4. The full audio path, LED drivers, headphone amplifier, regulators and actual harness remain to be designed. These files are not a KiCad project, production BOM or fabrication order.
