# A0.1 · Bring-up and acceptance

[Design overview](README.md) · [Header pinout](Headers.csv) · [Simulated traces](output/traces.svg)

These instructions apply to a future assembled test circuit. No boards have been made. The first exercise uses a short external pulse and fixed DC commands. It needs no program, codec or LCD. Use a scope and a current-limited split supply. Start with monitoring turned down. Never move an internal cable or selector with power on.

## 1 · Power, trigger and idle state

- Check the power connector by pin number. J101 and J501 pins 1–2 are −12 V, 3–8 ground, 9–10 +12 V. Confirm FET orientation and negative electrolytic polarity before insertion. Check protected +12, ground and −12 at TP101–103 or TP501–503.
- Provide regulated UI_3V3 on J104 or J503 pins 1 and 3. Pins 2 and 4 are ground. Tie bench returns to local ground. Keep the 2×10 link disconnected initially. Never put rack power, raw gate signals or bipolar CV into a logic header.
- With sources quiet, drive every gain command from a low impedance. Set the unused channels to +3.3 V. Zero volts is unity. Keep controller outputs disconnected when strapping the same pin externally. For ADC inputs the 1k and 1 nF networks are RF filters only. A bipolar front end must handle the ±10 V range. Provide 10k pull-ups on scanned contacts when adding the controller.
- For both comparators the reference is 12 × 20 / 108.7 ≈ 2.208 V. With a 0.1 V low, nominal +12 V and a 3.3 V pull-up, expect external switching around 1.52 V rising and 1.20 V falling. Check slow edges, ±10 V inputs and rail extremes. Confirm the pulse on J120 pin 1 before opening the VCAs. J120 pin 3 carries Clock.

## 2 · Two analog sources

With power off fit two vertical shorting links **on each** of J131 and J132. Connect 1–3 and 2–4. Odd pins are A, even pins B. Never bridge the two columns. For a delayed bass use J131 4–6 instead of 2–4 and deliver a delayed 0–3.3 V, 2 ms pulse to J133 pin 3. To substitute either converter output, move only that channel on J132 to the lower pair.

| Header | First bench state |
|---|---|
| J123 Sources | Ground pins 5, 7 and 9 for silence on C, correction and Side. Pins 1/3 are unused converter inputs with the default selectors |
| J122 Sweeps | Hold pins 1 and 3 at ground until testing the rear link |
| J125 Gain CV | Begin with all odd pins at +3.3 V. To open B move 3 and 9 to 0 V. To add A move 1 and 7 to 0 V. Keep 5, 11, 13 and 15 at +3.3 V |
| J118 Trigger | Apply a 0–5 V positive pulse, 2 ms high, once per second. Inspect J120 and the outputs with high impedance probes |
| J126 / J127 | A and B layer outputs. The dry switches affect the mix independently of these taps |

The D_TRIG output is a comparator level. A long gate will excite both edges and can exceed the nominal amplitude. A future timer should emit a fixed pulse and apply B Gap. Test the default source with the specified width first.

| Measurement | Punch A | Bass B |
|---|---:|---:|
| Test pad before source selection | TP110 | TP111 |
| Two integration resistors, each | 100 kΩ | 324 kΩ |
| Integration capacitors, each | 10 nF | 10 nF |
| Feedback leaks, each | 2.2 MΩ | 10 MΩ |
| Input resistor | 162 kΩ | 200 kΩ |
| Simulated frequency | 159.15 Hz | 49.12 Hz |
| Simulated first positive peak at selected source | 3.180 V | 3.076 V |
| Simulated amplitude time constant | 22.04 ms | 100.04 ms |

For two matched leaky integrators and one inversion, nominal frequency is 1/(2πRC) and amplitude time constant is Rleak × C. Measure DC offsets, repeated hits at 200 BPM, residual phase and retriggers. Initial acceptance targets are within 5% of each frequency and 10% of each decay constant. Characterize the actual trigger high and low levels before adjusting peak gain.

## 3 · Commands, sends and moving folds

The [SSI2164 data sheet, page 4](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf#page=4) gives a nominal −33 mV/dB gain law. Use VC = −0.66 log10(g) volts for 0 < g ≤ 1 and park a muted command at +3.3 V. Each input has 100 Ω and 10 nF locally. Nominal 10 kΩ control impedance gives a first compensation factor of 1.01 for a single cell, 1.02 for each shared filter pair. Limit the external drive to 0–3.3 V and calibrate at temperature. Ramp gates over a few milliseconds. Measure clicks and CV feedthrough.

- For the programmable sources combine envelope and Level on ENVA/B/C. Suggested open dry gains are 0.93, 0.84 and 0.52 times the respective dry trims, following the [software reference](../../../modules/bambam/docs/PLUS.md). Use the same B gain on the correction. Set zero for the dry gain when a route is closed.
- For the first Fracas test keep the rear ribbon off. Inject a centered 1 V peak, 100 Hz triangle into J517 B In. Start with return levels down. Drive J514 odd pins high. Set J515 before opening any send. Increase B Fold and set J514 pin 3 to 0 V to open its gate. Watch TP504 and TP510. Start the F post-drive at J514 pin 13 around +0.66 V. Raise F Level and check F Out. Repeat on Grind with pins 9 and 15 in place of 3 and 13.
- The six A10k sends remain in circuit with a route muted. A mid-travel wiper sees a 20k load. Measure taper under load. Open F gain is (0.5 + 0.075 × Fold percent) / 8 before the 12k / 20k sum. Open G gain is unity before the 2k / 20k sum. Three coincident 4 V peaks give a nominal upper input of 7.2 V on F and 1.2 V on G, before jack losses.
- J515 pins 1 and 3 tune Focus and Peak. Set both to about 0.40 V for a first sweep near 1 kHz. Pin 13 and pin 15 are unused. Use a scope to check VCA input and output swing at high resonance.

| J515 | Desired **at the analog node**, in volts | Drive at the header for m = 0 |
|---|---|---:|
| 5 · D_NT1 | −0.30 − 0.096 m | −0.303 V |
| 7 · D_NT2 | −0.90 + 0.180 m | −0.909 V |
| 9 · D_NT3 | −1.50 − 0.210 m | −1.515 V |
| 11 · D_BIAS | −0.150 to +0.150 | 0 V |

Drive all four from low-impedance outputs. Each threshold feeds two 20k branches through 100 Ω, so use 1.010 × the desired value. Bias feeds one, so use 1.005 ×. Verify NT1 at TP506. Let m = Motion × (2 × progress − 1) with Motion normalized to ±1. The two rear sweep signals carry **progress** as 0–3.3 V ramps. A follows the A/C window, B starts after Gap. Use B when B Fold is enabled, otherwise A. A0 cannot read the six audio pot positions, so an enabled B send at zero can select the wrong ramp relative to software. Test a zero-detection option or accept switch-only selection.

TP504 is x = F_SUM. TP505 is x + bias. TP507 and TP508 are the first positive and negative steering outputs. Each cell emits the negative excess beyond its knee. TP509 carries the scaled partial sum. TP510 should give x + 2(P1 − N1 − P2 + N2 + P3 − N3). A slow triangle should change slope at six points. Check the quiet null, then repeat at high frequency to expose diode recovery and stability problems.

The filters use two SSI2164 integrators each. Nominal f₀ ≈ 3979 × g Hz with 20k / 2 nF. The 20 MΩ leaks contribute about 3.98 Hz. Test 120–3800 Hz. Check oscillation and output swing before taking Grind Res toward maximum. Ideal damping gives Q around 1 for Focus and up to 7.7 for Grind. Grind blends the signed and full-wave signals before a 79.6 Hz DC cut. F clips in feedback, G into a diode clamp through 2k2. Both returns use two buffered single-pole cuts, each about 120 Hz on F and 145 Hz on G. Their slopes, the F tone network, filter Q and saturation differ from software. Measure the 49 Hz fundamental with both returns, then decide whether to add two more poles.

## 4 · Rear link and stereo

Power down, fit the straight-through 20-pin link, then check every A/B/C normal and each independent output. Sweep the five bipolar Fracas controls only with an attached external ADC. Check disconnection, crosstalk, ground differences, one-end power loss and switching transients.

The matrix adds A, B, C, correction and both returns, each with net gain 10/40.2 before output loading. TP105 is Mid, TP106 inverted Wet and TP107 inverted Side. The raw legs are Mid ± 0.5 × positive Side. Six simultaneous 4 V peaks imply 5.97 V Mid and another 2 V per leg with full Side. Check the internal ±8 V wet sum independently. These bounds depend on enforcing source and return amplitudes.

1. With both jacks loaded by 100k, inject a 1 kHz sine into J123 pin 9 and open Width on J125 pin 15. Check for equal and opposite difference signals. With Width muted the outputs should coincide.
2. Remove R. The R normal completes a matched 101k / 101k average before the L/M buffer. Compare TP108 to Mid. TP109 is R before the series resistor. Check twice, with a real plug and with a shorted output under controlled conditions.
3. For the future digital source, test simultaneous 49 Hz and 1 kHz signals. First target at the output is a 49 Hz difference at least 50 dB below its Mid component across Width positions. Do not feed unfiltered Side when evaluating bass protection. Test side-only leakage and mono null separately.

## What was run

KiCad 10.0.5 reported **zero ERC errors and warnings on each project**. The readback checks numbered pads against the footprint files, supply pin polarity, bypass counts, VCA endpoints, panel controls, jack normals, ribbon pins and controller coverage. ERC uses KiCad's default exclusions. It cannot certify board fit or analog performance.

ngspice 47 used netlists extracted from the KiCad XML. The amplifiers use a static gain of 100,000 and soft limits at ±9 V. Diodes use a generic exponential model. The strike test starts at an ideal D_TRIG and includes jumper contacts and approximate 20k input loads. The transfer test drives the actual command resistors. The matrix test starts at its dry, wet and Side sources.

| Test | Result |
|---|---|
| 300 ms resonator transient | Values in section 2. All four state peaks under 5 V |
| F_SUM −7.2 to +7.2 V in 5 mV steps, three motion settings × three biases | 25,929 DC solutions. Worst error 3.016 mV, partial sum peak 5.104 V |
| Side −4 to +4 V, 161 points per jack state, 100k loads | Maximum error after correcting the 1k output divider was 0.183 mV stereo and 0.122 mV mono |

The tests omit real amplifier bandwidth, recovery, noise, offsets, component spread, power sequencing, filter and VCA behavior, ADC/DAC delay and the full end-to-end audio path. Verify these on a coupon before committing the full module.

### Reproduce

From the repository root, with Python 3, KiCad libraries and ngspice installed, run the following. On non-macOS systems set KICAD_SHARE to the directory containing footprints and put kicad-cli on PATH or set KICAD_CLI.

```sh
python3 percussion/shared/bambam/A0/verify.py
```

This re-exports XML, ERC, schematic PDFs, the BOM, controller allocation and the [trace plot](output/traces.svg). Logs, numeric data and SPICE decks sit in tmp/bambam-a0. The catalog snapshot and PNG preview are static. To regenerate both projects and pin maps from Python, first save any manual edits separately. **The following replaces the generated KiCad files.**

```sh
python3 percussion/shared/bambam/A0/generate.py
python3 percussion/shared/bambam/A0/verify.py
```
