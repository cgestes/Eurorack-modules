# Rastouille · 16-bit CV feasibility study

[Try the four-channel voltage and rate study](Rastouille-ranges.html) · [PNG preview](Rastouille-ranges.png) · [Bela references](../Bela.md)

**Implemented in the [S6.1 schematic revision](../schematic-s6/README.md).** S6 adds a regulated positive rail and a separate OPA4197 jack driver. The DAC senses its own output locally. The driver takes feedback after the protection resistor on the core board. This page preserves the original study and browser experiment.

Put four CV inputs and four outputs on external 16-bit converters. Keep the Pico 2, 12 pots, four digital trigger inputs, EDIT encoder and screen. The front panel can stay the same. Both circuit boards and the converter drivers would change. The [S5.1 drawings](../schematic/README.md) and [bench firmware](../main.cpp) still use 12-bit conversion.

| At the patch jack | S5.1 | S6 design target |
|---|---|---|
| CV 1–4 | Pico ADC through U102, 12 bits, 1 kS/s each | [ADS8684A](https://www.ti.com/product/ADS8684A), 16 bits, target 8 kS/s each |
| Nominal input step | 2.713 mV | 0.156 mV |
| OUT 1–4 | Two [MCP4822s](https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf), 12 bits, 8 kS/s each | One [DAC81404](https://www.ti.com/product/DAC81404), 16 bits, target 32 kS/s each |
| Nominal output step | 3.020 mV | 0.153 mV |
| Output timing | Four sequential writes | Four staged writes and one shared update |

## Two 10 V spans

Choose **OUT** independently on each channel. Start AD and PING at **0–10 V** and LFO at **±5 V**. Either setting is available to either family. Both cover 10 V peak-to-peak. A 16-bit DAC gives 65,536 nominal levels across either window. For comparison, a 10-second full bipolar ramp in S5.1 crosses roughly 3,311 output steps.

| Mode at full clockwise LEVEL | 0–10 V | ±5 V |
|---|---|---|
| AD or PING | Rest at 0 V, peak at +10 V | Rest at −5 V, peak at +5 V |
| LFO | Swing around +5 V | Swing around 0 V |

LEVEL scales the whole contour toward zero. At half positive depth a unipolar envelope runs 0–5 V. Turning left inverts a bipolar shape or reverses a positive shape within its window. At the centre the output is 0 V. Preserve the S5 envelope option of a negative-only lobe separately if needed. On hardware, changing range needs a controlled transition. Mute or ramp down, update the range and its zero code together under mute, then ramp up. A live midscale code means 0 V in one setting and +5 V in the other.

## Audio-rate modulation

The current [free oscillator](../voice.h) runs from 1/64 Hz to 16 Hz. The separate browser study adds **Audio** from 16 to 1,024 Hz to the LFO and to a repeating AD. Slow covers 1/64–16 Hz for LFO and 1/8–16 Hz for looping AD. It uses [Rastouille’s shape functions](../shapes.h) plus a sine. The AD repeats immediately here so you can hear it like an oscillator. The timing, PING and link controls on the [S5 panel](../Rastouille.html) remain unchanged.

Press **3**, then **Play 4 s**. A 110 Hz sine modulates a 220 Hz carrier. In **Amplitude**, bipolar CV multiplies the carrier by a signed gain, giving ring modulation. Switching to 0–10 V restores a carrier component. **FM** applies 40 Hz per volt, so a positive offset also shifts the centre pitch. Press **4** for Fold. Push the rate up and switch between 8 and 32 kHz. Esc stops playback. Sound begins only on request.

At 1,024 Hz the 8 kHz engine can draw only 7.8 samples per period. At 32 kHz it has 31.25. Complex shapes still need anti-aliasing. Steps, folds and short ratchets can introduce harmonics beyond the Nyquist limit or lose entire sub-peaks. The study deliberately exposes this. Use a smooth sine as the baseline and evaluate band-limiting or oversampling before shipping. The 8 kS/s per input target also requires analogue anti-alias filtering. Full-band external audio processing is outside this timing budget.

Each plot spans two cycles. Slow plots use up to 4,096 drawing samples. Playback uses the selected update rate and interpolates the quantized CV at the browser audio rate. The four settings are independent. Playback renders only the selected channel. No DC voltage is sent to the computer audio output as a control signal.

## Conversion and measurement

The steps include the analogue scaling and headroom. The Pico input step is `3 V / 4096 / 0.27`. In S5.1 the 16-bit SPI word contains four command bits and twelve DAC data bits. Raspberry Pi [lists 9.2 effective bits for the RP2350 ADC](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html#hardware_adc). Actual DC noise and accuracy at a patched jack need measuring on either design.

## What carries over from Ornament & Crime

The [O_C T4.1 preliminary BOM](https://github.com/PaulStoffregen/O_C_T41/blob/main/bom.txt) lists a [16-bit MCP33131D-05](https://www.microchip.com/en-us/product/mcp33131d-05) with an external 4051 mux for CV input and a [16-bit DAC8568](https://www.ti.com/product/DAC8568) for eight CV outputs. The same separation between controls and CV conversion makes sense here. Four channels let us use a bipolar ADC with an integrated mux and a quad DAC. The [original O_C output circuit](https://ornament-and-cri.me/hardware-basics/) also shows how to sense the voltage after the output resistor. See the [other O_C variants](../schematic/Ornament-and-Crime.md).

## Circuit changes to prototype

1. **CV inputs.** Route the four grounded-normal CV tips to the core on four new signal/ground pairs, for example by enlarging J2/J102 from 2 × 8 to 2 × 12. Replace U104 and its scaling network with the ADS8684A. Select ±5.12 V or 0–10.24 V per input, independently of OUT. Both give 10.24 V / 65,536 per code. A wide ±10.24 V setting can accept either polarity without a menu change at 0.313 mV per count. The nominal 1 MΩ input changes the load seen by the source. Design the jack protection and anti-alias filters for this input. Provide quiet 5 V analogue power and 3.3 V digital I/O. Test rail sequencing and unpowered patches.
2. **Controls.** Keep U101 on GP26. Keep SHAPE on U102 addresses 0–3 and put the four switches on its vacated addresses 4–7. Read through GP27 with separate press and release thresholds. Each switch can pull a divider to ground, with 10 kΩ to 3V3 and 22 kΩ to ground giving about 2.27 V open. This leaves REF3 for the pots. Drop U103 and free GP14. Check settling when alternating a pressed key and a full-scale pot. Confirm chords and the 1 kHz key scan.
3. **CV outputs.** Use the [DAC81404](https://www.ti.com/lit/ds/symlink/dac81404.pdf) with 5 V DVDD, 3.3 V IOVDD and bipolar analogue rails. Its DACRANGE register assigns a four-bit field to each output. Use 0x1 for 0–10 V or 0x5 for ±5 V. A straight-binary code of 65,535 falls one nominal step short of the positive endpoint. Check offset, mixed-range operation on a shared negative rail and calibration margin. TI specifies several unipolar measurements with AVSS at ground. Verify startup, deliberate range changes and external fault behaviour before layout.
4. **Jack feedback and supply.** The DAC has per-channel sense pins. Test compensation, ESD and fault resistance as a system, including an unplugged panel that breaks the sense path. TI specifies 1.25 V headroom at loads up to 10 mA. With an illustrative 1 kΩ resistor and two 100 kΩ destinations, 10 V at the jack needs about 10.2 V at the driver and at least 11.45 V at AVDD before ripple, tolerances and sense loading. A nominal +12 V rack rail behind a Schottky may fall short. Budget a regulated positive rail with margin if measurements require it. Keep the output muted during sequencing and prove that the digital supplies cannot backfeed an unpowered converter.

## Pico 2 timing and firmware

Use SPI0 in mode 1 with GP18 clock, GP19 TX, GP16 RX, GP14 ADC select and GP17 DAC select. Keep SPI1 for the LCD. Pull both selects high. This allocation reuses the second MCP4822 select as RX and the former key return as ADC select.

- Prime the [ADS8684A scan](https://www.ti.com/lit/ds/symlink/ads8684a.pdf) and verify channel order. Each frame samples the channel selected in the preceding frame. Take one 32-clock conversion per 32 kHz tick. A four-channel pass takes 125 µs and the first and fourth samples are 93.75 µs apart. This skew matters for fast CV capture. Timestamp each input. A simultaneous-sampling ADC would be preferable if phase alignment between external channels becomes essential.
- Enable synchronous DAC channels. Use four 24-clock data writes and one 24-clock software LDAC command to update all channels together. The DAC needs no extra GPIO for this.
- At 12.5 MHz, the original 8 kHz plan takes 19.84 µs of wire time per 125 µs frame. At **32 kHz out and 8 kHz in**, `(32 + 5 × 24) / 12.5 = 12.16 µs` per 31.25 µs frame. That leaves 19.09 µs before overhead. Move converter traffic to timed DMA, overlap pot settling with rendering and keep the 1 kHz controls and 50 Hz display on their own schedules. Simply changing the existing sample-rate constant would break timing. Measure all four voices, display redraws and worst-case interrupt latency on a Pico 2 before accepting 32 kHz.
- Replace S5.1’s ±30 mV input deadband with calibrated zero correction. Keep any knob-centre detent separate from the CV path. Revisit the 1 kHz smoothing coefficient for 8 kHz, update the 4095 DAC clamp and preserve the engine’s floating-point internal routing. Store per-channel trims and verify intermediate voltages.

## Reproduce the checks

Run from this directory with Clang, wasm-ld, Python 3 and ngspice.

```sh
python3 build.py
testdir=$(mktemp -d)
clang++ -std=c++17 -Wall -Wextra -fsanitize=undefined,address check_ranges.cpp -o "$testdir/check_ranges"
"$testdir/check_ranges"
python3 check.py
```

[The renderer test](check_ranges.cpp) exercises 1,040 one-second traces, checks sine frequency and verifies every code in both windows. Offline Chrome rendered the default 110 Hz ring-modulation test with peaks at 110 and 330 Hz and a suppressed 220 Hz carrier. This tests browser samples only. It cannot establish real-time performance, noise or tracking on the Pico.

[The electrical check](check.py) calculates SPI time, ideal steps and supply headroom. It also retains a comparison with the earlier fixed bipolar option. A [DAC80504](https://www.ti.com/product/DAC80504) and an external inverting driver with gain −4.42 give 0.169 mV per step. With feedback from the jack, an idealized ngspice model gives about +4.99992 V into high impedance, 100 kΩ and 50 kΩ at code 3114. The [S5.1 model](../schematic/DC-check.txt) gives +5.00074 V unloaded and +4.95123 V into 100 kΩ. The fixed bipolar option cannot reach +10 V. The DAC81404 needs its own physical tests.

Bench one channel first. Measure noise at a grounded input, small steps through zero, gain and offset over temperature, cable ringing, short recovery and startup. Repeat with the display and LEDs active. A 16-bit code width alone cannot establish 16-bit accuracy or 1 V/oct tracking.
