# RAS-CORE S7.8 · Raspberry Pi Pico 2

Pair S7.8 Controls with J1.2. The resistor changes affect physical detection. Both S7.8 performance images below use the visual mode and shape picker. Older images use different gestures.

**Use these images only with U10 DAC80504RTET.** Keep output cables unplugged for installation and first power-up. Archived S7.5 binaries write 0xFFFF to register 9, which addresses a live output on this DAC. Flash the matching diagnostic first and scope all four jacks before patching. A Pico reboot alone does not reset a separately powered converter.

| Image | Purpose |
|---|---|
| [Diagnostic](Rastouille-S7.8-diagnostic.uf2) | Check inputs, controls and outputs. OUT1/3 use 0 to +10 V and OUT2/4 use ±5 V. |
| [Meter](Rastouille-S7.8-meter.uf2) | Untrimmed ±4 V calibration points on all four jacks. |
| **[ENV10 performance](Rastouille-S7.8-env10.uf2)** | Recommended for AD and PING at 0–10 V alongside LFO, Random and CV at ±5 V on any jack. LFO and Random can also use ±10 V. Nominal coefficients. |
| [Bipolar performance](Rastouille-S7.8-performance.uf2) | Four bipolar lanes with signed envelope LEVEL, nominal coefficients. |
| [J1 looper](Rastouille-S7.8-J1-looper.uf2) | Joystick control and recording, four bipolar outputs. Flash this on the Core. J1 is passive. |

Choose one UF2 at a time. Use the Pico 2 BOOTSEL drive. Leave the external circuit unpowered and disconnected when flashing a loose Pico. For board-specific calibration, use the [meter procedure](../../hardware/performance/README.md) with the images above. Add `-DRASTOUILLE_ECO=ON` to **every** CMake configuration for this board. Use a new build tree and the measured trims for that Core. Never substitute the S7.5 binaries linked in older guides.

The shared [driver](../../hardware/bench/protocol.h) identifies the converter before configuration. The S7.8 build verifies resolution, channels, midscale strap, gain, reference status, startup codes and synchronous mode. It updates all four outputs together. Register checks cannot verify physical reset transients or the analog rails.

## Playing either performance image

- Hold EDIT alone from the overview for 0.8 s to arm or mute all outputs. On a selected channel or in a menu the same hold goes home. Release EDIT before arming.
- Tap a number for the [waveform view](../../README.md#reading-the-waveform). It stays open while you adjust the pots and EDIT settings. The graph shows the shape at full level. Random and CV show examples. Read the actual output command in the corner or on the four overview traces.
- Press EDIT for the [channel menu](../../README.md#channel-menu). Turn to highlight a tile. Press to edit, turn to adjust and press to return. Tap another channel to compare settings on the same page.
- Quantizer is one detent clockwise from Mode + Shape. Press to open it, then press to toggle ON or OFF. Set the scale and root even while bypassed.
- Tap the selected number again to open the [visual picker](../../README.md#choosing-a-mode-and-shape). Turn EDIT to switch modes live; push EDIT to step to the Shape / Loop / Capture row (or tap the same number to toggle rows), turn to choose live, and push EDIT again when done. There is no auto-cancel timeout; hold EDIT to return to the overview. The live shortcut is to hold the number and turn EDIT.
- **Hold a number and click EDIT** to mute or restore just that lane. This requests 0 V at OUT and on its internal CV feed and silences EOR. Timing and links keep running.
- Hold a number alone for half a second and release for the quantizer (the display signals **RELEASE FOR QUANTIZER** once ready). Turn left to bypass, or push / turn right to restore the scale and edit scale and root.
- In PING select TAP TEMPO in the channel menu. Tap EDIT twice and turn to return to the menu. Hold a number and move a pot for CV routing. Press adjacent envelope keys together to change the link.

Presets belong to the browser. The module starts globally muted with no individual mutes or saved edits.

## Playing ENV10

Each lane selects its own range. OUT1 through OUT4 can all be envelopes at the same time. The odd/even jack assignment applies only in Diagnostic.

- AD and PING have a unipolar LEVEL control. With pitch processing and LEVEL modulation off, the left stop gives zero, centre gives a +5 V peak and full clockwise gives +10 V. The display shows the requested peak when the control moves. A PING needs two clock edges to learn its period. Inactive envelopes stay at zero even with pitch transpose.
- LFO, Random and CV keep the signed LEVEL control, with centre off. The separate joystick looper stays bipolar. EOR pulses keep their original 0–5 V range.
- **Optional ±10 V modulation** is available per lane on unquantized LFO and Random. Select a lane, press EDIT and choose RANGE. Turn clockwise for ±10 V or anticlockwise for ±5 V. Press to return to the menu. Changing mode or rebooting resets that lane to ±5 V. CV processing, quantized pitches and the J1 looper stay at ±5 V. No doubling of pitch or change in DAC step size occurs.
- For ±10 V, use a combined input impedance of at least 50 kΩ and check the destination accepts that range. Two 100 kΩ inputs in parallel present 50 kΩ. The [simulation](../../hardware/review/eco/output.txt) showed clipping near −9.74 V with 10 kΩ on the low negative supply. Verify both extremes with a scope before patching.
- **Changing mode or range can change the output immediately.** At centre, switching from a muted LFO to AD sets a +5 V peak. Mute before changing modes if that would affect a patch. The scope spans 0 to +10 V for envelopes and the selected bipolar range for modulation. Values are software commands.

For a calibrated ENV10 image use the S7.8 Meter above. Follow [the measurement procedure](../../hardware/performance/README.md#calibrate-a-specific-unit) and pass both `-DRASTOUILLE_ECO=ON -DRASTOUILLE_ENV10=ON` with `-DTRIMS=/absolute/path/to/unit.h` to the performance CMake project. Leave METER off. Check the resulting `rastouille-env10-S7.8.uf2` at −10, −5, 0, +5 and +10 V on **every** jack under load. A two-point fit at ±4 V cannot confirm the +10 V endpoint.

[Range, cost and power study](../../studies/input-cost/options.md) · [Mixed-mode test](../../tests/env10.cpp) · [Synthetic calibration test](../../tests/env10_trim.cpp)

## Rebuild and test

From the repository root, set `PICO_SDK_PATH` to the absolute path of a Pico SDK 2.2.0 checkout. Use CMake, Ninja, GNU Arm Embedded and picotool. The script requires a fresh destination and checks the flash and static RAM limits. The builds are uncalibrated. No hardware run has been recorded.

```sh
sh modulation/modules/rastouille/tests/check-eco.sh
sh modulation/modules/rastouille/firmware/build-eco.sh /tmp/rastouille-uf2
```

[Assembly files](../../../../production/sets/rastouille-with-j-set/eco/README.md) · [Checks and first power-up](../../hardware/review/eco/README.md)
