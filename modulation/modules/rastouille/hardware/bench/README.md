# Rastouille S7.5 · Pico 2 bench program

[Hardware notes](../README.md) · [Offline CLOCK demo](../review/Rastouille-capture.html) · [Matching UF2](Rastouille-S7.5-diagnostic.uf2) · [Digital patch scanner](patch.h) · [Screen](panel.h) · [Source](main.cpp) · [Host tests](check.cpp)

**Use only with the S7.5 Core and Panel together.** The passive X is optional. This image exercises and measures the electronics. Use the separate [performance image](../performance/README.md) for all five modes on Pico 2.

## Clock and trigger check

1. After verifying supplies, use the encoder in **IDLE** to select **CLOCK**. Leave outputs disconnected. Patch a low signal and wait for contact settling. A high level already present on insertion is suppressed until the signal goes low.
2. Hold one or more channel keys and turn EDIT. Each selected lane cycles through **Auto → C1–C6 → CK → RS → Auto**. C5 and C6 use X. CK is the global clock and RS is reset. An amber underline marks an override. The LCD shows the actual source for Auto. An empty override stays silent. There is no automatic takeover by a CV input.
3. Auto follows the nearest patched TRIG at or above the channel, falling back to CLK. An override affects only the selected lane. RST has its own indicator and can drive any test lane through RS. No musical transport runs in this diagnostic.
4. Send a counted burst of 100 µs highs with 100 µs lows, starting with 0–5 V. Compare the increase in **RISES** to the source count. A source change clears that lane’s count. The count wraps at 100 million. HI and LO show instantaneous sampled state. A short pulse can register with LO and a low mV value still displayed. Check unplugging and replugging at 0 V and high, then repeat at 3.3 V and 10 V. Exercise all eight inputs together and include key activity.
5. For output checks, release the keys and hold EDIT for 0.8 seconds to arm. In CLOCK the selected edges cause 5 ms EOR indications. Each analogue output additionally requires its key held. Use slow repetition for scope checks because 5 ms indications merge during bursts. Hold EDIT again to disarm before changing the test.
6. In armed CLOCK, **MAX** is the largest observed PWM counter value converted to microseconds before the wrap check, rounded up to 0.1 µs. Compare with 31.25 µs per tick. The counter wraps, so also require **LATE 0**. LATE records loops ending with another tick pending. It cannot count multiple wraps during a stall. Check GP6 on the scope with LCD, I²C and converter traffic active.

### Capture and read order

GP6 low loads the four shift registers. Its rising edge freezes the data, latches the LED/EOR outputs and clocks GP20 into U108. GP20 then clocks the shift chain without changing the pot address. Read GP7 before the first rising clock. After the first bit, 15 pulses read a short frame and 31 read a long one. The firmware runs from SRAM after boot.

| Order | Register | Bit 7 down to bit 0 | Update target |
|---|---|---|---|
| 1 | U23 | CV6, CV5, RST, CLK, CV4, CV3, CV2, CV1 edge parity | 32 kHz |
| 2 | U24 | Same order, instantaneous gate levels | 32 kHz |
| 3 | U106 | KEY4–1 and TRIG4–1 presence | 1 kHz |
| 4 | U107 | CV4–1 presence, CLK, RST, CV6, CV5 presence | 1 kHz |

The last two bytes are active low. Each contact commits after 15 matching reads. Parity is the only edge source on dual inputs. This avoids duplicate triggers when the gate and the toggle arrive on opposite sides of a snapshot. Two rising edges inside a single interval can be lost. Check asynchronous crossings and signal integrity on real hardware. TRIG1–4 separately use [RP2350 GPIO edge flags](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html) on GP0–3 with active-low receivers. Allow a low gate sample between pulses there.

All eight ADC channels stay at ±10.24 V. U15 and U16 isolate the input filter from ADC bias. The nominal correction uses 2.25 V and 1 MΩ with just 2.21 kΩ of series resistance per channel. X gets a further 2202210/2200000 gain correction for its on-strip resistor. Use the independent plug states to mask biased empty sockets. Comparator transitions are independent of ADC readings and calibration.

## Testing X

The extra status row reads **CV5**, **CV6** and the **four MOD positions** in percent. At 1 kHz, bit 0 of U107 senses CV5 and bit 1 senses CV6. The row shows two dots until the detector settles, dashes for an empty jack, and a signed millivolt reading for an inserted cable. A grounded cable should show near zero. Percent here is raw travel, so centre reads about 50. The player interprets centre as zero modulation.

With rack power off, connect J6 to J201 with all 14 pins mapped straight through. Keep J4 free. After power-up check both empty, CV5 only, CV6 only and both inserted. Repeat with grounded tips, then apply known voltages. Move each control through its travel. Verify that global CLK and RST still work during insertion and watch the LATE counter. Power down, disconnect X and check the absent case on the next boot. Never change the rear cable live.

## Other diagnostic functions

- The ADS8688A scans all eight analogue inputs. DAC81404 uses 0–10 V on OUT 1 and 3, ±5 V on 2 and 4.
- The 74HC595 drives four LED keys and four 0–5 V EOR signals through the SN74LV4T125PWR output buffer.
- Core 1 probes I²C0 on GP4 and GP5 with the display task. The first responding address appears in decimal at the bottom of the LCD.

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

### Calibration

The [meter image and build procedure](../performance/README.md) implement two-point calibration at ±4 V, averaged nominal input readings and per-unit compiled coefficients. The following notes describe an extended raw-code and multi-range qualification procedure.

1. **Calibrate outputs first.** For each output in each supported range, hold two interior codes and enter the actual jack voltages from the meter. Use codes 6554 and 58982, approximately −4 and +4 V in bipolar mode or +1 and +9 V in unipolar mode. Fit the inverse conversion below. Reject a reversed, clipped or implausible span. Retest zero and 1 V steps with a representative 50 kΩ load. Flag any unreachable endpoints.
2. **Use one verified output to calibrate the inputs.** Patch it to each CV jack in turn, or feed all six through a passive multiple. Measure the actual connected voltage at −4 and +4 V. For each point, wait for the plug state and voltage to settle, discard initial conversions and average at least 256 raw codes per channel. Fit directly from raw counts to volts. This includes the buffer and the ADC bias, so skip the nominal correction. Verify a separate grounded point, +1 V and +9 V. Use a metered negative source below −5 V to check the rest of the bipolar ADC span if needed. Repeat for each ADC range enabled.
3. **Verify and save.** Check the independently measured output errors at octave and semitone intervals. For pitch, cents of electrical error equal 1200 times the voltage error in volts. Check the quantizer's input transitions in chromatic mode with glide, transposition, hysteresis and interval shifts zeroed. Save the validated coefficients per channel, range and hardware revision while playback is stopped. Check them again after a power cycle.

For two observed pairs of code and voltage, the [two-point ADC method](https://e2e.ti.com/cfs-file/__key/CommunityServer-Discussions-Components-Files/156/3364.General-ADC-calibration.pdf) and its inverse are

```text
ADC volts = V1 + (raw − C1) × (V2 − V1) / (C2 − C1)
DAC code  = clamp(round(C1 + (target − V1) × (C2 − C1) / (V2 − V1)), 0, 65535)
```

A loopback alone cannot separate input gain error from output gain error. The meter provides the independent voltage reference. Two points remove offset and linear gain error. They cannot correct nonlinearity, temperature drift or the output impedance of an arbitrary external pitch source.
