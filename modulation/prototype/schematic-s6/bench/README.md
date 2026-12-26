# Rastouille S6.1 · Pico 2 bench program

[UF2 for a non-wireless Pico 2](../output/bench/rastouille_s61_bench.uf2) · [Hardware notes and test pads](../README.md) · [Protocol](protocol.h) · [Source](main.cpp) · [Host tests](check.cpp)

Use this build on a controlled, unpatched S6.1 bench setup. Disconnect all destinations. The program can command **−5 V to +10 V**. It has no hardware output mute, rail monitoring, persistent calibration or five-mode instrument engine. Keep the earlier S6 and S5 firmware off this panel. The original S6 has a different button circuit.

## First use

1. Check the power rails and cable pinout in the hardware notes. With the rack disconnected, use BOOTSEL on the Pico 2 and copy the UF2 to its USB drive. Disconnect USB and start with rack power alone. Never mate or remove either board while powered.
2. With no keys held, verify **IDLE** and measure zero at the four outputs. The ADC and DAC need rack power. On a failed device check the screen shows **WAITING FOR CONVERTERS** and the program retries. Stop and probe TP1, TP6, both selects, clock and data if this persists. A passing digital check cannot confirm the analogue rails or the DAC range.
3. Turn EDIT in IDLE to select a test. Release all channel keys. Hold EDIT for 0.8 seconds and release it. Once **ARMED**, press any combination of channel keys for at least 15 ms. Only held channels get the selected test. Release them to command zero. Hold EDIT again to disarm. The IDLE and ARMED indicators describe software state only.
4. Check DC with a meter and the two sines with a scope. Channels 1 and 3 have a plus sign. All four outputs share one sine phase. Measure each jack first, then loop it to its corresponding CV input. Compare against an independent instrument. The input display is one instantaneous sample per screen refresh, unsuitable for measuring sine amplitude.
5. After a supply interruption, power down both USB and rack and repeat startup. This program checks converter configuration at startup only. A Pico held alive by USB can continue to clock a reset converter.

| Selection | OUT 1 and 3 | OUT 2 and 4 |
|---|---|---|
| IDLE or channel released | 0 V | 0 V |
| LOW | 0 V | −5 V |
| MID, initial test | +5 V | 0 V |
| HIGH | +9.99985 V | +4.99985 V |
| CLOCK | +5 V pulses | +4.99985 V pulses |
| 110Hz or 1024Hz | Approximately 10 Vpp centred at +5 V | Approximately 10 Vpp centred at 0 V |

These are ideal digital commands. The analogue filter, DAC, load and calibration affect the measured voltages. For the other two ranges on each pair, set `positiveMask` in [protocol.h](protocol.h) to `0xa`, rebuild, and repeat the cold-start checks. Bit 0 selects channel 1, bit 3 selects channel 4. A set bit selects a positive output and a 0–10.24 V input for the loopback test. A cleared bit selects bipolar output and ±5.12 V input. The converters allow independent input and output choices. This build pairs them for testing and never changes ranges live.

## Check all eight sockets in IDLE

[Interactive model](../output/Rastouille-Patch.html) · [Patch scanner](patch.h) · [LCD code](panel.h)

1. Probe TP121 SCAN3 near 3.000 V and TP122 TRIP near 1.750 V. Check TP113–116 for CV and TP117–120 for TRIG with a high-impedance instrument. A 1 MΩ probe would materially alter the reading. With 10 MΩ, expect roughly 11 mV of loading at 1.80 V. Prefer 100 MΩ or higher for margin measurements. Confirm all eight detector inputs below TRIP when empty.
2. Test each input with a grounded plug, an open cable and a steady positive voltage. The appropriate square should fill in each case and the corresponding detector should rise to about 1.80 V. Remove each plug and confirm the square clears. A red bar and CHECK KEY ADC indicate a reading outside the code windows. Inspect TP111 KEY1 and TP110 ADC_B at each corresponding address.
3. Record all eight codes per row from the [truth table](../README.md#signal-and-contact-paths) with both keys up and held, then try chords. Confirm stable readings across full-scale SHAPE changes, LCD traffic, power limits and cable bounce. A cold start with a high gate should produce no event until it goes low then high again.
4. Send 0–5 V, 10 ms pulses at 2 Hz to TRIG 1. Expect T1 on every row. A grounded cable in TRIG 3 should change sources to T1, T1, T3, T3, with activity on the first two only. Remove both plugs, send the same clock to CV 2 and expect C2 on all rows after three rising edges. Repeat on each CV. Confirm lock loss after silence and test a second clock without disturbing the first lock.
5. For a scope test, disconnect all other destinations and select CLOCK. Arm the outputs and hold the required keys. Each routed rising event requests a 5 ms, approximately +5 V pulse starting on the next output tick. Events within 5 ms extend the pulse. Measure the timing and repeat at the source, ADC and output. A physical cable can make contact before the detector has settled. Characterise insertion glitches before driving downstream gear.


## What to watch

- **CH** shows the channel number. A yellow underline and amber LED indicate a held key. A plus sign marks the unipolar test pair.
- **CV / TR** show physical plugs. Filled green and blue squares mean plugged. Hollow squares are empty. A dash means the state is settling or invalid. A white underline marks an edge, K a detected clock.
- **SRC** shows the actual event source after normalisation. T1 means TRIG 1. C2 means CV 2. Two dashes mean no source, dots mean pending. The source flashes white on a routed event. A physically present silent cable remains visible even at 0 mV.
- **mV** shows two dashes for an empty input or the signed ADC reading in millivolts after nominal correction for the 4.42 kΩ / 1 MΩ input network. RATE, SHP and LVL are the three pot readings as percentages. The keys share the SHAPE mux on separate addresses. Check a pressed key next to a full-scale pot.
- **LATE** counts observed extra PWM wraps while processing a frame. Any nonzero value also lights the Pico LED. Multiple missed wraps can coalesce. A zero count cannot establish jitter. Use a logic analyser to measure intervals between the last DAC select edges of successive frames, including during LCD updates.

## Timing and checks

The bench loop uses a 150 MHz system clock and polls PWM slice 7 with divisor 1.25 and TOP 3749. No PWM signal is routed to either select or EDIT. Core 1 refreshes the 320 × 172 display over SPI1 at a target 20 frames/s. Core 0 runs the converter transactions, updates one mux address every four ticks and scans each pot and key at 1 kHz.

SPI0 uses mode 1, MSB first. At 3.125 MHz the startup code requests DAC power-down, checks device ID and status, enables the internal reference and synchronous update, selects ranges and verifies ADC register echoes. It writes and latches each channel’s zero before enabling the outputs. DACRANGE is write-only. Measure the result. A full 32-clock AUTO_RST primes the ADC so the next conversion is channel 1.

The streaming target is 12.5 MHz SPI0. Every 31.25 µs, four 24-bit writes precede a shared software LDAC command and one 32-bit ADC frame. Capture both selects, clock, SDI and SDO. Check the return through U8 at GP16 and confirm no contention at select transitions. The 12.16 µs shift time excludes software, select gaps, pot sampling and processing. The loop uses blocking transfers and a sine table. The eventual four-voice engine needs its own timing measurements.

## Build and test

Use C++17 for the host checks. Use the Pico SDK with an ARM bare-metal compiler, CMake, Ninja and picotool for the device. Run from this directory with PICO_SDK_PATH set to the SDK root. The supplied UF2 was built with SDK 2.2.0.

```sh
work=$(mktemp -d)
c++ -std=c++17 -Wall -Wextra -fsanitize=address,undefined check.cpp -o "$work/check"
"$work/check"
cmake -S . -B "$work/pico" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/pico" --parallel 4
picotool info -a "$work/pico/rastouille_s61_bench.uf2"
```

The host tests use a simulated SPI transport. They exercise range coding, straight-binary conversion, output gating, startup order, six failure scenarios and the long-press interlock. They cannot verify pin timing or analogue behaviour.

The patch tests cover all 256 cable masks crossed with all 16 key combinations, debounce, grounded and initially high plugs, gate propagation, CV discovery, hysteresis, clock loss, timer wrap and the pulse output. The browser model uses ideal contacts and fixed pot values. To rebuild it from this directory run `python3 preview.py`.
