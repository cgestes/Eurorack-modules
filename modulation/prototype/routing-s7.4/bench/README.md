# Rastouille S7.4 · Pico 2 bench program

[Hardware notes](../README.md) · [Protocol](protocol.h) · [Digital patch scanner](patch.h) · [Screen](panel.h) · [Source](main.cpp) · [Host tests](check.cpp)

Diagnostic bring-up firmware for **Rastouille S7.4** (D1-Compact 18-jack panel and optional X, `ADS8688A`, `DAC81404`, `74HC595` LED/EOR expander, `2× 74HC165` digital key/plug scanner, and rear `I2C0` bus probe). **Use only on the matching S7.4 Core + Panel pair. Earlier boards ground the X inputs.**

All eight ADC channels default to ±10.24 V. Nominal correction assumes a 2.25 V bias intercept and 1 MΩ ADC impedance. Only the Core 2.21 kΩ carries ADC bias on buffered CV1–6. On X the first 2.21 kΩ precedes the 2.2 MΩ return, so CV5 and CV6 also get a nominal gain correction of 2202210/2200000. CLK and RST still use 4.42 kΩ. The display suppresses readings from unpatched CV jacks. Values are in jack millivolts. Clock and reset use a 2.0 V rising threshold and 0.8 V falling threshold. Routing retains the last confirmed plug state until 15 consecutive matching samples confirm a change. Initial settling and arming still require stable contacts.

## Testing X

The extra status row reads **CV5**, **CV6** and the **four MOD positions** in percent. At 1 kHz, bit 0 of U107 senses CV5 and bit 1 senses CV6. The row shows two dots until the detector settles, dashes for an empty jack, and a signed millivolt reading for an inserted cable. A grounded cable should show near zero. Percent here is raw travel, so centre reads about 50. The player interprets centre as zero modulation.

With rack power off, connect J6 to J201 with all 14 pins mapped straight through. Keep J4 free. After power-up check both empty, CV5 only, CV6 only and both inserted. Repeat with grounded tips, then apply known voltages. Move each control through its travel. Verify that global CLK and RST still work during insertion and watch the LATE counter. Power down, disconnect X and check the absent case on the next boot. Never change the rear cable live.

## Short triggers

The diagnostic polls the [RP2350 GPIO edge flags](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html) on GP0–3. One INTR0 read supplies the level and the latched falling edge per input. The code only acknowledges the observed GP0–3 falling flags. It assumes exclusive ownership of those flags. A pulse that begins and ends between ticks is visible if the tracker was previously low. A sustained high at plug-in is ignored. Closely spaced pulses can merge. Allow an idle sample between them. The 5 ms EOR indications overlap for faster rhythms.

Use TRIG 1 with TRIG 2–4 empty to distribute short pulses. CLK and RST are ADC inputs. Give them at least 0.5 ms high and a return below 0.8 V. The eight-way scan visits each timing jack every 250 µs. Verify pulse detection on the bench. In ClockTest, an armed EOR follows the routed pulse, while each analogue output also requires its key to be held. RST flashes the indicator in the diagnostic.

For bench validation, compare the jack and GPIO traces against EOR for narrow and sustained pulses. Check held insertion and all four channels together. Monitor missed ticks during LCD and I²C activity. The host checks emulate edge flags and do not test physical receivers.

## What it exercises

1. **8-channel `ADS8688A` + 4-channel `DAC81404`:** Initializes `AUTO_SEQ_EN = 0xFF` (`AIN0–3` = `CV 1–4`, `AIN4` = `CLK`, `AIN5` = `RST`, `AIN6–7` = `CV5–6`) and alternating output ranges (`OUT 1/3` `0–10 V`, `OUT 2/4` `±5 V`).
2. **Digital `2× 74HC165` scan (1 kHz):** Reads all 4 illuminated keys (`KEY 1–4`) and all 12 clamped plug detectors (`CV 1–6`, `TRIG 1–4`, `CLK`, `RST`) via `SR_LATCH` (`GP6`), `S0` (`GP20`), and `SR_DATA` (`GP7`) with zero key-bounce crosstalk onto plug states.
3. **`74HC595` output bus (32 kHz):** Drives the 4 illuminated button LEDs (`QA–QD`) and the 4 `0–5 V` `EOR 1–4` gate outputs (`QE–QH`) through `SN74LV4T125PWR`.
4. **Global `CLK` / `RST` routing:** Patched `TRIG` jacks forward down to empty channels; empty channels with no preceding `TRIG` follow the dedicated global `CLK` jack (`CV 1–4` no longer auto-hijack unclocked channels).
5. **Core 1 `I2C0` probe (`GP4/GP5`):** Periodically scans `0x08..0x77` on the rear 4-pin header `J4` without ever blocking Core 0's 32 kHz converter loop, displaying the first responding 7-bit address (e.g., a Bela Trill or custom-firmware Bela Gliss) on the bottom bar.

## Build and test

```sh
work=$(mktemp -d)
clang++ -std=c++17 -Wall -Wextra -fsanitize=address,undefined -I../support/screen check.cpp -o "$work/s7_check"
"$work/s7_check"
cmake -S . -B "$work/pico" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/pico" --parallel 4
picotool info -a "$work/pico/rastouille_s7_bench.uf2"
```

## Pitch calibration

### What the current diagnostic can check

After the [power and protection checks](../README.md#checks-before-fabrication-release), allow the module and meter to reach a stable temperature. Disconnect the outputs from the synth. Connect a DC voltmeter between the **OUT jack tip and sleeve** with a breakout cable. The DAC test pads are upstream of the output driver. For a one-cent target, choose a meter with total DC uncertainty comfortably below 0.833 mV at the voltage being tested. Check the accuracy specification as well as the display resolution.

While IDLE, turn EDIT to LOW, MID or HIGH. Release all channel keys. Hold EDIT for 0.8 seconds and release when ARMED. Hold the channel key to output the selected voltage and record the reading. Release the key and hold EDIT again to disarm before changing the test. The channel returns to its nominal zero code when the key is released.

| Current test | DAC code | OUT 1 and 3 | OUT 2 and 4 |
|---|---:|---:|---:|
| LOW | 0 | 0 V | −5 V |
| MID | 32768 | +5 V | 0 V |
| HIGH | 65535 | approximately +10 V | approximately +5 V |

These are coarse checks. To check inputs, connect one output to a CV jack and use a passive multiple or a breakout to measure the actual applied voltage at the same time. Compare it with the displayed millivolts. At zero, use a grounded tip or a measured zero source. Unplugged jacks carry detection bias and suppress the reading. Repeat on CV1–6. This UF2 does not store measured corrections or expose averaged raw counts.

### Proposed calibration routine for performance firmware

1. **Calibrate outputs first.** For each output in each supported range, hold two interior codes and enter the actual jack voltages from the meter. Use codes 6554 and 58982, approximately −4 and +4 V in bipolar mode or +1 and +9 V in unipolar mode. Fit the inverse conversion below. Reject a reversed, clipped or implausible span. Retest zero and 1 V steps with a representative 50 kΩ load. Flag any unreachable endpoints.
2. **Use one verified output to calibrate the inputs.** Patch it to each CV jack in turn, or feed all six through a passive multiple. Measure the actual connected voltage at −4 and +4 V. For each point, wait for the plug state and voltage to settle, discard initial conversions and average at least 256 raw codes per channel. Fit directly from raw counts to volts. This includes the buffer and the ADC bias, so skip the nominal correction. Verify a separate grounded point, +1 V and +9 V. Use a metered negative source below −5 V to check the rest of the bipolar ADC span if needed. Repeat for each ADC range enabled.
3. **Verify and save.** Check the independently measured output errors at octave and semitone intervals. For pitch, cents of electrical error equal 1200 times the voltage error in volts. Check the quantizer's input transitions in chromatic mode with glide, transposition, hysteresis and interval shifts zeroed. Save the validated coefficients per channel, range and hardware revision while playback is stopped. Check them again after a power cycle.

For two observed pairs of code and voltage, the [two-point ADC method](https://e2e.ti.com/cfs-file/__key/CommunityServer-Discussions-Components-Files/156/3364.General-ADC-calibration.pdf) and its inverse are

```text
ADC volts = V1 + (raw − C1) × (V2 − V1) / (C2 − C1)
DAC code  = clamp(round(C1 + (target − V1) × (C2 − C1) / (V2 − V1)), 0, 65535)
```

A loopback alone cannot separate input gain error from output gain error. The meter provides the independent voltage reference. Two points remove offset and linear gain error. They cannot correct nonlinearity, temperature drift or the output impedance of an arbitrary external pitch source.
