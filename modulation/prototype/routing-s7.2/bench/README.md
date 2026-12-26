# Rastouille S7.2 · Pico 2 bench program

[Hardware notes](../README.md) · [Protocol](protocol.h) · [Digital patch scanner](patch.h) · [Screen](panel.h) · [Source](main.cpp) · [Host tests](check.cpp)

Diagnostic bring-up firmware for **Rastouille S7.2** (D1-Compact 18-jack panel, `ADS8688A`, `DAC81404`, `74HC595` LED/EOR expander, `2× 74HC165` digital key/plug scanner, and rear `I2C0` bus probe). **Do not flash on S5.1 or S6.1 hardware.**

All six ADC channels default to ±10.24 V. Nominal correction assumes the two series resistors and the typical 2.25 V bias intercept. Values are in jack millivolts. Clock and reset use a 2.0 V rising threshold and 0.8 V falling threshold. Routing retains the last confirmed plug state until 15 consecutive matching samples confirm a change. Initial settling and arming still require stable contacts.

## Short triggers

The diagnostic polls the [RP2350 GPIO edge flags](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html) on GP0–3. One INTR0 read supplies the level and the latched falling edge per input. The code only acknowledges the observed GP0–3 falling flags. It assumes exclusive ownership of those flags. A pulse that begins and ends between ticks is visible if the tracker was previously low. A sustained high at plug-in is ignored. Closely spaced pulses can merge. Allow an idle sample between them. The 5 ms EOR indications overlap for faster rhythms.

Use TRIG 1 with TRIG 2–4 empty to distribute short pulses. CLK and RST are ADC inputs. Give them at least 0.5 ms high and a return below 0.8 V. See [pulse simulations](../simulation/README.md) for limits. In ClockTest, an armed EOR follows the routed pulse, while each analogue output also requires its key to be held. RST flashes the indicator in the diagnostic.

For bench validation, compare the jack and GPIO traces against EOR for narrow and sustained pulses. Check held insertion and all four channels together. Monitor missed ticks during LCD and I²C activity. The host checks emulate edge flags and do not test physical receivers.

## What it exercises

1. **6-channel `ADS8688A` + 4-channel `DAC81404`:** Initializes `AUTO_SEQ_EN = 0x3F` (`AIN0–3` = `CV 1–4`, `AIN4` = `CLK`, `AIN5` = `RST`) and alternating output ranges (`OUT 1/3` `0–10 V`, `OUT 2/4` `±5 V`).
2. **Digital `2× 74HC165` scan (1 kHz):** Reads all 4 illuminated keys (`KEY 1–4`) and all 10 clamped plug detectors (`CV 1–4`, `TRIG 1–4`, `CLK`, `RST`) via `SR_LATCH` (`GP6`), `S0` (`GP20`), and `SR_DATA` (`GP7`) with zero key-bounce crosstalk onto plug states.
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
