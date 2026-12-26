# Rastouille S7.3 simulation notes

[Offline comparison](../review/Rastouille-simulation.html) · [Preview](../review/simulation.png) · [Circuit drawings](../review/Rastouille-S7.3.pdf) · [Layout and bench checklist](../README.md)

These are model and host-test results. I would prototype S7.3 with a 50 kΩ load and up to 10 nF as the initial test envelope. The 47 nF and 100 nF loads are deliberate stress cases. The results do not define a guaranteed cable rating.

## Pitch inputs

[DC sweep](../review/simulation/pitch.csv) · [Capture delay](../review/simulation/pitch-capture.csv) · [Summary](../review/pitch-checks.txt) · [Detector margins](../review/operating-points.txt) · [Source](pitch.py)

The ADC model uses 16-bit offset binary, range ±10.24 V, a 1 MΩ input biased to 2.25 V and full-precision nominal correction. Each sweep hits the centres of all 121 chromatic notes in a ten-volt span. A semitone is 1/12 V. The pitch error below is the error **before** snapping to a note. At 1 kΩ source impedance and 5 V, the old error is −30.24 cents. The new value is −2.85 cents.

| Source resistance | S7.2 correct, 0–10 V | S7.3 correct, 0–10 V | S7.3 correct, ±5 V |
|---|---:|---:|---:|
| 0 Ω | 121 | 121 | 121 |
| 1 kΩ | 96 | 121 | 121 |
| 2 kΩ | 51 | 121 | 121 |

The static corner screen uses ±1% return, ±0.1% series resistors, ±15% ADC impedance, ±0.5 mV buffer offset and ±30 nA bias. The last two are assumptions based on the [ADA4096-4 ±15 V table](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf). The actual supply is asymmetric. The worst input error in 34,752 cases was 15.53 cents, with no incorrect note centres. This does not bound errors close to scale transitions. Verify gain, offset, nonlinearity, negative-rail headroom, noise and temperature on hardware.

The capture test integrates the RC sections in 0.125 µs steps. It deliberately limits the simulated follower to 0.2 V/µs and 2 mA as an illustrative sensitivity test. It excludes the converter pipeline, clipping, timebase jitter and the real op amp's overload recovery. For each of 54 source, capacitance and step combinations, the ADC sample age varies from 0 to 187.5 µs. A 0.5 ms delay misses some timings in 26 combinations. At 1 ms, all 376 sample ages pass in every combination. This sets the default in the browser.

The revised detector divider assumes ±100 nA combined sense leakage and ±30 nA buffer bias. Worst separation from TRIP is +170 mV patched and −188 mV open under these assumptions. Measure hot leakage and the time it takes for an empty tip to recover from the last applied voltage. The comparator and contact transients are outside the DC calculation.

## Output compensation

The 1 kΩ protection resistor sits inside the DC feedback path. That corrects load-dependent voltage loss, but a capacitor at the jack delays the feedback. S7.3 gives U11 a second path to sense its own output while the jack charges. All four outputs have the following changes.

| Branch | S7.1 | S7.3 |
|---|---|---|
| Jack to inverting input, R45/48/51/54 | 10 kΩ | 4.7 kΩ |
| Driver to inverting input, C47/49/51/53 | 470 pF | 180 pF C0G |
| Additional parallel branch, R72–75 and C60–63 | Absent | 82 kΩ in series with 2.2 nF C0G |
| Input filter and output protection | 2.21 kΩ / 10 nF and 1 kΩ / 2 W | Unchanged |

The capacitor-only trial used 4.7 nF. It still overshot by 35.1% into 100 nF and increased overshoot into 10 nF to 3.29%. A second trial used 1 kΩ jack feedback with only a series 15 kΩ / 4.7 nF local branch. At 100 pF its peak jack gain relative to U11's non-inverting input reached +10.24 dB above 200 kHz. The corresponding peak with the chosen circuit was +0.58 dB. The input filter can hide this effect in a DAC-to-jack measurement.

### Rising 1 V step into 50 kΩ

| Parallel C | S7.1 overshoot | S7.3 overshoot | S7.1 settling | S7.3 settling |
|---|---:|---:|---:|---:|
| 1 nF | <0.01% | <0.01% | 101.7 µs | 103.2 µs |
| 10 nF | <0.01% | 0.061% | 102.2 µs | 99.8 µs |
| 22 nF | 5.22% | 0.20% | 150.2 µs | 96.0 µs |
| 47 nF | 26.15% | 0.56% | 348.5 µs | 94.5 µs |
| 100 nF | 46.22% | 1.71% | 775.2 µs | 226.2 µs |

Settling is the first sample after the last excursion outside ±1% of the commanded step during the 800 µs window. At 100 nF and 50 kΩ the nominal DAC-to-jack AC peak drops from +9.61 dB to +0.082 dB. The worst S7.3 overshoot or undershoot at 100 nF is 3.67% for 0–10 V and 4.01% for ±5 V. Full-scale edges bring the driver close to saturation. For instance, a 0–10 V swing reaches +14.79 V before the resistor. For 47 nF, both full-scale tests stay below 0.6% on either edge. A 32 kHz update interval of 31.25 µs does not imply full settling on each update.

[132 AC and transient cases](../review/simulation/steps.csv) · [Six repeat runs](../review/simulation/repeat.csv) · [8,192 tolerance trials](../review/simulation/tolerances.csv) · [Baseline circuit](../review/simulation/S7.1-OUT1.cir) · [Revised circuit](../review/simulation/S7.3-OUT1.cir)

- [TI OPAx197 PSpice model SBOMA34D](https://www.ti.com/product/OPA4197) v1.3, ngspice 47 in PSpice compatibility mode. Nominal 27 °C, ideal +15 V and −11.5 V supplies, ideal 100 ns DAC edges. AC sweep from 10 Hz to 100 MHz. The high-frequency column is peak jack gain relative to the filtered input from 200 kHz upward. This is a closed-loop test. Loop phase margin and real board stability remain unmeasured. See [TI guidance on capacitive loads](https://www.ti.com/lit/ds/symlink/opa4197.pdf).
- Single-channel macromodel with lumped loads. No DAC settling or glitches, supply interaction between channels, PCB parasitics, cable inductance or measured noise. Some operating points needed ngspice's alternative convergence strategy. The script checks analysis completion and repeats 47 and 100 nF nominal cases with the transient step halved from 250 to 125 ns. Peak differences were below 0.001 percentage point and settling differences below 0.14 µs.
- Additional 1 V loads of 10 kΩ, 100 kΩ and 1 GΩ. The 48 seeded S7.3 stress cases use endpoint choices for passives, rail voltages and requested simulation temperature. Their worst edge was 4.46% and longest settling 269.7 µs rounded up. Temperature coverage is limited to effects represented in the macromodel.
- Independent, uniformly distributed ±0.1% input resistor, ±1% other resistors and ±5% capacitors in the linear tolerance screen. This separate ideal-amplifier calculation ignores clipping, part correlation and op-amp process spread. The largest S7.3 sampled AC peak was +0.100 dB. No yield prediction is implied.

### Audio-rate modulation

[32 stepped sine tests](../review/simulation/tones.csv) use 16-bit codes at 32 kS/s for 10 V peak-to-peak sines, offset by 0 or +5 V. Fundamental gain is relative to 5 V peak. H2_H3 combines the second and third harmonics relative to the fundamental. Image columns measure the first pair around 32 kHz. Values are from the last millisecond of a 5 ms run.

- At 1 kHz and 50 kΩ in parallel with 10 nF the bipolar gain changes from −0.081 to −0.085 dB. At 4 kHz it changes from −1.14 to −1.34 dB. At 1 kHz the nearest lower image rises from −41.8 to −40.0 dBc.
- At 4 kHz and 100 nF the second and third harmonics together reach 2.19% for ±5 V and 6.06% for 0–10 V. Avoid treating this extreme load as a clean full-scale audio output. Check both polarities with real long cables and simultaneous channels.

## Clock and reset

[576 pulse conditions](../review/simulation/clock.csv) × 375 phases = 216,000 single-pulse tests. The simulator solves the unbuffered two-section input ladder, including the 220 kΩ tip return and nominal 1 MΩ ADC bias path. It quantizes the result and runs the same [patch logic](../bench/patch.h) and millivolt conversion as the diagnostic. Each jack is already patched. The sweep uses 0, 1 and 2 kΩ sources, both capacitors at −5%, nominal or +5%, and a 0.5 µs phase increment. There is no model of noise, processor stalls or repeated-pulse recovery.

With a 1 kΩ source and nominal capacitors, CLK and RST detect a 5 V, 100 µs pulse in 165 of 375 phases. At 3.3 V, a 100 µs pulse never reaches the threshold and a 250 µs pulse registers in 371 phases. All 0.5 and 1 ms pulses at 3.3, 5 and 10 V are detected in this sweep. All 1 V pulses are rejected. Give CLK and RST at least 0.5 ms high and time to fall below 0.8 V. For narrow pulses use TRIG 1 to drive the empty channels.

The [host test](../bench/check.cpp) separately exercises raw digital pulse capture. The 5 µs pulse is specified at GP0–3. The model excludes the transistor, the RP2350 synchronizer, hardware latch timing and register access latency. Check the actual minimum pulse at the jack, along with missed updates and pulse pairs.

## DAC rail sensitivity

[24 cases](../review/simulation/rails.csv) · [V15 delayed](../review/simulation/delayed_V15.cir) · [−12A absent](../review/simulation/absent_neg12.cir)

The [DAC81404 ratings](https://www.ti.com/lit/ds/symlink/dac81404.pdf) require AVDD ≥ −0.30 V, AVSS ≤ +0.30 V and AVDD − AVSS ≥ −0.30 V. The [converter datasheet](https://www.tracopower.com/products/tec2wi.pdf) motivates a 20 ms exposure. Each case holds the other supply on and forces 1, 5 or 14 mA between rails. Nominal capacitors total 77.4 µF on BOOST plus V15 and 42.4 µF on −12A. L1 has an assumed 0.2 Ω winding resistance. The open case is a counterfactual without clamps.

At 5 mA for 20 ms the open model reaches −1.29 V on V15 or +2.36 V on −12A. With an illustrative 0.25 V knee and 1 Ω slope, the excursion is 255 mV and the margin is 45 mV. A 0.32 V knee exceeds the limit by 25 mV. These are imposed currents and hypothetical diode curves. Real [PMEG3030EP](https://assets.nexperia.com/documents/data-sheet/PMEG3030EP.pdf) clamping at the actual current and temperature remains unknown. The simulation covers the floating interval only. Check both rails simultaneously at the DAC through power-up, shutdown, USB-only and either missing supply, including LC ringing and cold startup. Do this before accepting the protection.

## Reproduce from the S7.3 project root

Use Python 3, ngspice, a C++17 compiler and an unmodified TI model. The script checks the model SHA-256. The downloaded library stays outside the project. Individual OUT1 decks need the model beside them as ti.lib and a local .spiceinit containing the line “set ngbehavior=ps”.

```sh
set -e
work=$(mktemp -d)
curl -fLsS https://www.ti.com/lit/zip/sboma34 -o "$work/ti.zip"
unzip -p "$work/ti.zip" OPAx197.LIB > "$work/ti.lib"
python3 simulation/outputs.py "$work/ti.lib"
python3 simulation/rails.py
python3 simulation/pitch.py
clang++ -O2 -Wall -Wextra -std=c++17 -fsanitize=address,undefined simulation/clock.cpp -o "$work/clock"
"$work/clock" > "$work/clock.csv"
cp "$work/clock.csv" review/simulation/clock.csv
python3 simulation/report.py
```
