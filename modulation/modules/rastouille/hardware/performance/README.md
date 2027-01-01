# Rastouille  /  Pico 2 performance and calibration

**Experimental images for the S7.5 Core with S7.5.1 Controls.** Use the [diagnostic](../bench/README.md) to qualify the hardware first. Back up existing flash, disconnect rack power during programming and use BOOTSEL on a Pico 2. Keep the outputs disconnected from the patch until the levels are verified on a meter or scope.

| Image | Purpose |
|---|---|
| [Performance](Rastouille-performance.uf2) | Four bipolar outputs, nominal ±5 V. Uses the shared five-mode voice, pitch editor and scope. Shipped with identity trims. |
| [Meter](Rastouille-meter.uf2) | Untrimmed input readings and fixed output levels for calibration. No EOR pulses. |
| [J1 looper](../../../rastouille-j/hardware/looper/README.md) | Separate application for joystick centring, cap hold, recording and gesture slots. Use 68 Ω at Core R1. |

## Playing the archived S7.5 images

For current builds, follow the [S7.8 controls](../../firmware/eco/README.md#playing-either-performance-image). The current firmware uses a visual picker and reserves holding a channel and clicking EDIT for per-channel mute.

Power up with EDIT released. Wait for the SPI check. Hold EDIT alone for 0.8 s to arm or mute and release before repeating. The startup check requests zero on all four channels and verifies the bipolar range before enabling the DAC. Mute commands nominal midscale. A high-impedance disconnect requires external equipment.

- Tap a channel to focus it. Tap it again while focused to cycle Wave, Envelope, Random, Ping and CV. The three rows read rate, shape and bipolar level.
- Hold a channel and turn EDIT to choose its shape. Click EDIT to step through parameters and turn to change the value. Holding EDIT alone also controls mute.
- Hold a channel and move a pot to route its CV. Hold a Ping key and click EDIT to tap. Hold a CV key and click EDIT to reach the pitch editor. Press adjacent envelope keys together to change their link.
- CLK feeds the normal chain. A patched TRIG takes over for that lane and the following unpatched lanes. RST restarts all voices. EOR is a 5 ms pulse on a rise peak, a quantized CV note change or the applicable trigger. The dedicated diagnostic has additional trigger-source overrides.
- Optional X uses automatic CV5/6 selection and the four MOD gains. This player has no joystick gesture transport or browser patch library. Flash the J1 application for the stick. The two expanders share J6.

Core 0 targets 32,000 slots/s, one voice and one ADC read per slot. Four DAC writes share one software LDAC, giving 8 kHz per output and 4 kHz per ADC input. A complete pot and switch scan takes 1 ms. Core 1 owns the 320 × 172 display. A missed slot lights the Pico LED and latches LATE. Check SPI chip selects and LDAC on hardware with all voices, LCD and capture active. Timing under load is a release test.

## Calibrate a specific unit

1. Load Meter. Confirm zero, then arm with all keys released. Hold key 1 alone for nominal −4 V on **all four** outputs or key 4 alone for +4 V. Releasing both or holding both requests zero. Meter mode ignores previous trims. Measure each output under the intended load and enter its two actual voltages in a copy of [measurements.csv](measurements.csv).
2. Feed a verified −4.000 V and +4.000 V, measured at the connected jack, into each input. ADC0–3 are CV1–4, ADC4 is CLK, ADC5 is RST and ADC6–7 are CV5–6 on the expander. Wait at least 0.25 s after each change. Each reading averages 256 nominal millivolt conversions. Enter the displayed values **in volts**. Use a straight J harness with the matched 68 Ω host or fit X to exercise all eight inputs.
3. Run the commands below with a new header path. Every channel needs both measurements. The script rejects missing channels, duplicates and measurements farther than 0.25 V from the expected point. It corrects nominal input readings and output requests with the inverse of each fitted line. Keep the readings, header, serial number, load and UF2 together.
4. Flash the resulting performance image. Verify zero and intermediate voltages separately with a meter, including 1 V steps, repeat after cycling power and check drift under load. This workflow stores trim in the compiled player. It leaves the separate diagnostic, J looper and flash slots alone. Mute always requests untrimmed midscale.

## Rebuild and test

Set PICO_SDK_PATH to Pico SDK 2.2.0. Use CMake, Ninja, Arm GNU, picotool and a host C++17 compiler with AddressSanitizer and UndefinedBehaviorSanitizer. From this directory use an external build folder so generated files stay out of the repository.

```sh
sh check.sh
work=$(mktemp -d)
cmake -S . -B "$work/player" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/player"
cmake -S . -B "$work/meter" -G Ninja -DMETER=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/meter"
# Once unit.csv contains the twelve measured pairs
python3 calibrate.py unit.csv "$work/unit.h"
cmake -S . -B "$work/unit" -G Ninja -DTRIMS="$work/unit.h" -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/unit"
picotool info -a "$work/unit/rastouille.uf2"
```

[Host results and image hashes](tests.txt) cover logic and builds. They do not measure analog precision, real-time margins or LCD orientation.
