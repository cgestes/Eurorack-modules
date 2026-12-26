# Rastouille J1 · Gesture looper

[Standalone controller](../../studies/joystick/Rastouille-J.html) · [Play the rack](https://cgestes.github.io/Eurorack-modules/#rastouille-j) · [Hardware](../README.md) · [Pico 2 application](Rastouille-J1-looper.uf2)

**One 128-second take in RAM and 12 persistent slots.** J1 records movement before Vector or Direct mapping, CV scaling and output interpolation. A saved take can be replayed with different routing, speed and direction. Browser and Pico use the same [C++ transport](gesture.h). Browser storage and Pico flash are independent.

![Native LCD frame, 320 × 172](LCD.png)

## Hardware and first use

This is a dedicated four-output joystick application for the **S7.5 Core, S7.5 Panel and passive J1 cap build**. It replaces the running diagnostic when installed. It does not include the browser's five-mode modulation engine. Use the matched 68 Ω Core R1 with the 10 kΩ stick. Fit J to J6 with the power off. The accessory needs no firmware of its own.

This is an experimental image. It has been compiled, inspected and host-tested. Physical startup, flash, timing, input readings and output levels remain unverified. Complete the [S7.5 checks](../../routing-s7.5/bench/README.md) first. Back up the Pico before changing applications, especially if other firmware uses flash above offset 0x1F8000. Load the UF2 via BOOTSEL on Pico 2. Test with outputs disconnected from the patch. The application starts muted. With no keys held, hold EDIT for 0.8 seconds and release to toggle outputs. Verify levels with a meter or scope.

1. With the stick centred and the outputs muted, turn EDIT to **CAL**. Tap, sweep the stick around the perimeter and twist fully in both directions. Tap again to accept. Insufficient travel on any axis rejects the calibration. This calibration lasts until power-off. A 4% dead zone on either side of centre suppresses small offsets. The cap must first be released. It uses hysteresis and 12 consecutive 1 ms samples.
2. Tap **1**, move the stick, then tap **1** again to loop. Tap **1** during playback to stop and retain the take. From Live, **1** replaces the take. Save anything worth keeping first.
3. **2** replays a stopped take. During playback **2** or the cap freezes and resumes the playhead. During live motion or recording the cap latches the hand position. The recorded trace includes the resulting held section.
4. **3** toggles destructive replacement of the axes chosen in DUB, initially twist. While lit, every crossed sample on those axes is rewritten. All other axes keep looping. Tap again to finish. **4** adds live movement to unarmed axes without writing it. A full record pass and a slot load clear both switches.
5. Turn EDIT to choose a field. Tap to edit, turn to change and tap again to leave. Stop recording before editing. The LCD shows the recent trajectory, Z, elapsed position, bar, direction, overdub axes, slot and LATE count.

| Field | Action |
| --- | --- |
| MAP | Vector rotates the XY mix by up to 90° in either direction. Direct sends X, Y, Z and radius. |
| BARS | Free or 1–64 bars of 4/4. Over 128 seconds is rejected at arm time. One bar at 120 BPM takes two seconds. |
| BPM / CLOCK | 30–300 BPM. INT waits one beat after arming. EXT starts on the next CLK rising edge and follows one pulse per quarter. Set an approximate BPM before arming. |
| DIR / SPEED | Forward, reverse, ping-pong. Quarter, half, normal, double or quadruple speed. RST rewinds a playing take. |
| DUB | X, Y, XY, Z, XZ, YZ or XYZ. Press 3 during playback to write the chosen set. |
| SLOT | Choose 1–12. USED and NEW distinguish occupied and available slots. |
| SAVE / LOAD | Stop with 1 and disarm the outputs. Tap the desired command twice within three seconds. LOAD leaves the take stopped. Press 2 to play. |
| CAL | Centre and learn the end points as above. |

Each external take closes after four pulses per bar following its start. Playback follows the measured period and corrects phase on incoming quarters. If clock stops after starting, playback coasts. An unfinished recording reaches the RAM limit and loops. If tempo changes push the take beyond 128 seconds the capped take can lose its bar association. Use a slow clock or divide a higher-PPQN source before CLK. Pulse capture on J1 reads the host parity latch once per millisecond for transport. This is separate from the S7.5 high-speed diagnostic.

All four DAC channels are configured **±5 V**. With both extra CV jacks empty the source is +5 V. A single patched CV scales all four amounts. Two patched CVs split CV5 across 1–2 and CV6 across 3–4. Products saturate at ±5 V. Start with no CV plugs. In Vector, expect about +1.25 V at each output at centre and +5 V on one channel at a corner. In Direct, X, Y and twist are bipolar. The other main inputs, knobs and EOR functions are outside this dedicated application.

## Browser controls

Open **LOOP** in the rack, or use the controls under the scope in the standalone file. Choose Free or a bar length. The standalone page uses the internal clock. In the powered rack choose CLK in to use the main CLK jack. Press REC, then PLAY for free recording. Bar recording ends automatically. Press STOP to retain the take, then Replay to restart. Hold freezes playback. Enable an axis to write over it, or enable Live offset to play over a loop. Close the menu to reach the stick. A normal drag with neither enabled returns to live control. Changing physical variants clears the working take. Mappings can be switched while playing.

Save and Load use IndexedDB on this browser and origin. A dot marks a saved slot. Confirm replacement with a second Save within four seconds. The browser does not include saved recordings in rack share URLs. Clearing site data removes them. Browser storage can be restricted when opening local files or using private mode. Pressure mode is a browser option. Its four continuous axes use ten bits each.

## Capacity and validation

- At 250 Hz each 4 ms frame uses five bytes. Cap mode stores three 12-bit fields plus the Hold flag. The take occupies 160,000 bytes for 32,000 frames. The complete transport is 160,080 bytes in the host build. The Pico targets 32 kHz output with 128 linear DAC steps per control frame. Physical input bandwidth still depends on the stick. The standalone page resamples the last hand input. Browser redraw rate and physical hand events can be slower than 250 Hz.
- Flash offsets 0x1F8000 through 0x3FFFFF reserve 13 blocks of 160 KiB each. Twelve logical slots plus one spare occupy 2,080 KiB. Each has an ownership page, a commit page, then the payload. A save rotates to a free or superseded block, writes and verifies the data and commits the metadata last. Boot chooses the latest intact generation per slot using CRC32 over metadata and data. A foreign block is never selected for erase. A partially erased block can reduce available capacity. Save refuses if no spare is available. Flash operations are explicit, stopped and muted. No write on each frame or automatic save at power loss.
- The [linker report](memory.txt) checks room for the bank and reports RAM after linker reservations. The [sanitizer tests](tests.txt) cover time and tempo bounds, packing, independent overdub, freeze, modulation, full flash capacity, interrupted saves, corrupt data and ramps. The display preview uses the same RGB565 renderer as Core 1. This is host evidence. Check actual GP6 timing, DAC LDAC, cap hysteresis, USB behaviour, flash recovery and LATE on the module. The polling counter cannot distinguish multiple missed wraps.

## Reproduce

Use the Pico SDK 2.2.0, GNU Arm toolchain, CMake, Ninja, picotool, clang++ with wasm-ld, Python with Pillow, Node with playwright-core and installed Chrome. Set PICO_SDK_PATH, WASM_CXX, PYTHON and NODE_PATH for your machine. Run from this directory. The firmware archive includes the relevant S7.5 headers and controller source.

```sh
sh host.sh
sh firmware.sh
sh web.sh
node ../../studies/joystick/check.cjs
node ../../studies/joystick/check-looper.cjs
node ../../studies/joystick/check-realtime.cjs
python3 bundle.py
```

The real-time offline Chrome check took 128.1 seconds to reach automatic playback and reloaded all 32,000 frames from a saved slot. This check also verifies that the early and late X samples differ. The rack keeps its own copy. Update with `python3 rack/tools/vendor.py rastouille-j` from the rack checkout and test with `node rack/tools/check-j-loop.cjs` and `node rack/tools/check-joystick.cjs`.
