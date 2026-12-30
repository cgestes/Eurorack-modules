# BAMBAM+ · Teensy 4.1 USB and panel bench

**New bank.** Programs 80–95 are Frenchcore, 96–111 gabber and 112–127 brostep. Browser numbers are one higher. The previous 0–79 stay in order. The 27-voice stress test is outside the MIDI bank. Use `stress` for it. Earlier USB recordings and timing results predate these additions.

Sub Level has its own gain in Mid, even with no B dry feed. The decay of the vowel bands continues past the oscillator envelope. C ignores silent metal or noise sources when calculating duration and drive. Repeat caching is disabled when the cycle and single-hit lengths differ or the hit exceeds the cache. Browser and firmware use separate stereo implementations.

**[SAG](../docs/SAG.md)** adds demos 27–33. Tap FX then Page for amount, time, position and Fold level. Tap Position to cycle Pre, Post and Bite or Focus. The encoder steps between positions. MIDI CC 94 selects Pre at 0–42, Post at 43–85 and the band at 86–127. The hardware measurements below predate this change.

**[Fonderie and Split Grind](../docs/CIRCUITS.md)** add two independent switches and demos 21–26. Tap FX in the header to compare each processor with Classic. Panel, serial and MIDI edits use the same pot positions in both switch settings. [Board recording](../audio/Circuits-USB.wav) · [Measurements](measurements/circuit-bench.log)

A bare Teensy 4.1 and a USB data cable are enough. The board synthesizes all 128 patches from the [64 HP instrument](../../../prototypes/bambam-widths.html#library) plus a 27-voice stress patch. It sends a stereo stream **to the computer**. No codec, PSRAM, SD card, audio shield or connections to the Eurorack power supply are needed.

**[Voice tools · 27 December](../docs/VOICE-TOOLS.md)** adds six demos, 23 parameters, a filtered mono delay and four-beat glide phrases. Tap Demo, Page or Choke on the waveform. [Board audio](measurements/Voices-USB.wav) · [Benchmark](measurements/voice-bench.log). The USB build supports the same serial and MIDI controls.

## Connected test rig

The [panel firmware](#rebuild-and-verify) uses the existing modul.arcore wiring. This is a temporary control surface. The production board remains a separate design. The [USB-only firmware](#rebuild-and-verify) leaves the panel pins alone.

![Native panel renderer, 320 × 240](measurements/BAMBAM-panel.png)

| Control | Action |
|---|---|
| Turn the encoder | Cycle through factory patches 0–127. Tap the patch name to return to patch selection. The arrows step directly. |
| Press the encoder | Stop or restart the loop. |
| Tap Fold, Gap, Width or BPM | Assign the encoder to the highlighted parameter. A patch change loads its saved defaults. |
| Trill Ring | Turn relative to the current Fold value. A full revolution spans 100 units. |
| Trill Bar | Set Gap from 0 to 65 percent of a beat. The yellow marker and orange preview follow the edit. The sound changes on the next hit. |
| Hit, Stop/Loop, Live/Cache | Trigger once, toggle looping or toggle reuse of a completed hit. |
| LED strip | Mint tracks playback. Orange marks the requested B onset. |

The plotted envelope follows the stereo PCM sent to USB. During a Gap edit the post-onset part of the old trace shifts as an approximation. As the new hit plays, each recorded column replaces the preview. The display targets 40 Hz, skips busy DMA transfers and never draws in the audio callback. Each Trill is polled at up to 100 Hz. Its strongest touch must reach size 100 for three readings. Keep fingers off the sensors while powering up so the baseline can settle.

| Device | Teensy 4.1 connections |
|---|---|
| ILI9341 at 10 MHz | CS 9, DC 10, reset 6, SCK 13, MOSI 11, MISO 12 |
| XPT2046 touch | CS 4, IRQ 3, shared SPI |
| Push encoder | 17, 16, push 5 with pull-up, 10 counts per step |
| 24 addressable LEDs | GRB, 800 kHz on pin 2 |
| Trill Ring and Bar | SDA 18, SCL 19, 400 kHz, Ring 0x38 and Bar 0x20 in centroid mode |

The [Bela Trill reference](https://learn.bela.io/using-trill/trill-and-arduino/) describes the touch data. The serial command `panel` prints initialization, read failures, accepted touches, encoder activity, display and LED update counts. The counters cannot verify light output or physical touch calibration.

### Listen on macOS

Run `make monitor` in this directory with Homebrew PortAudio and pkg-config installed. It takes the single Teensy stereo input and sends it to the current Mac output at −12 dB without changing the system volume. Use Ctrl-C or `make monitor-stop` to close it. Stop monitoring before reflashing, then start it again after USB reconnects. A DAW can also monitor the USB input. Use one monitor at a time to avoid hearing the signal twice.

## First sound with the USB-only build

1. Turn monitoring down. Open `build/BAMBAM-41-USB.hex` in [Teensy Loader](https://www.pjrc.com/teensy/loader_mac.html). Flashing replaces the sketch on the board. With the correct file selected, enable Auto and briefly press the board's Program button. Allow the loader to finish and reboot.
2. In your DAW, choose **Teensy MIDI/Audio** as the input and your usual speakers or interface as the output. Use a stereo track on inputs 1–2, 44.1 kHz, with input monitoring enabled. The board starts looping **16 · Reanimated** at 200 BPM without waiting for Serial.
3. Open the board's serial monitor at 115200 with newline or CRLF. Send `bench`. It runs for about 13 seconds. Keep monitoring or recording throughout. The three lines of measurements are the first useful results to save. Send `stop` to cancel.
4. Try `p 0` for Frenchcore, `p 14` for Undertow, `p 17` for Iron shell, or `p 70` for Split reed. If you stopped the loop, send `loop` or `hit`.

[Reference WAV](measurements/BAMBAM-USB-preview.wav) plays four hits each of 16, 0, 14, 17, 7, 70 and Stress 27 (formerly 80, now 128). The desktop C++ player rendered the WAV using the same sample rate and fixed pad as the firmware. It is not a recording from USB.

## On-board profiling

`bench` runs Reanimated live for four seconds, Stress 27 live for four seconds, allows a second for cache fill, then measures cached Stress 27 for four seconds. It restores the prior selection, edits and loop mode. During a run, only stop commands are honored. The stress patch lines up all three attacks, nine voices each, with pre-fold, saturation, panning, widening, Fold and Grind active. Try `p 14` separately to test the flash-resident Brown Noise table.

Each 128-frame callback has **2.902 ms** at 44.1 kHz, about **1.74 million cycles** at 600 MHz. Read the percentages as shares of that time budget. For a USB test, check `usb_off=0` first. Then look for `late=0`, `alloc_fail=0`, `limited=0` and `graph_peak` well below 100%. Listen for gaps and record a few bars even when counters look good.

| Field | What it measures |
|---|---|
| avg, p99_bucket, peak | Cycle counter around the synth callback, including block allocation and any preemption. The 99th percentile uses one-percentage-point buckets capped at 100. |
| graph_peak | Teensy AudioStream peak including the USB output object's update. This excludes host buffering and cannot detect every USB dropout. |
| late, alloc_fail | Synth callbacks consuming at least a full block period, and failed allocations from the fixed audio pool. |
| usb_off | Blocks where the host had not enabled the USB recording stream. If nonzero, start monitoring the Teensy input and repeat the run. Zero alone cannot confirm successful recording. |
| hits, cached | Starts and how many reused an identical completed hit. The live stress pass should have zero cached hits. |
| limited, pool | Frames where Side needed extra attenuation and the peak Teensy audio block count. |

### Stress 27 on the connected panel · 26 December baseline

With USB recording and panel updates active, the 600 MHz Teensy 4.1 rendered all 27 voices live at 4× oversampling. The unchanged patch aligns all three attacks at 200 BPM. Each edit test sent serial commands for Gap (0–3), Fold (50–64), Width (95–100) and BPM (195–206). Each hit uses the latest settings at its onset. Repeat caching stayed off.

| Test | Synth mean | Synth p99 bucket | Graph peak | Late blocks |
|---|---:|---:|---:|---:|
| Original, 4 s | 130.03% | ≥100% | 143.96% | 1,059 / 1,134 |
| Previous build, 24 s | 84.64% | ≤90% | 93.98% | 0 / 8,272 |
| Previous build, 368 commands over 13 s | 84.85% | ≤95% | 95.37% | 0 / 4,486 |
| Current, 24 s | 70.45% | ≤75% | 77.87% | 0 / 8,272 |
| Current, second 24 s | 70.45% | ≤75% | 77.70% | 0 / 8,270 |
| Current, 449 commands over 13 s | 70.66% | ≤79% | 78.92% | 0 / 4,490 |
| Current, 472 commands over 13 s | 70.69% | ≤79% | 79.18% | 0 / 4,484 |
| Current, 2,128 commands over 60 s | 70.62% | ≤79% | 78.90% | 0 / 20,677 |

The highest measured peak left **20.82% (604 µs)** of the 2.90 ms block. No audio allocations failed and no samples needed Side limiting. Other edits or additional interrupts can change that margin. The panel build leaves 91,904 bytes of RAM1 for local variables and 230,912 bytes in RAM2 for dynamic allocation. The longest synth call chain uses about 28 KB of stack according to ARM GCC's static stack estimates.

[Direct USB recording](measurements/Stress-27-optimized.wav) · [First measurements](measurements/peak80.log) · [Steady retest](measurements/stress.log) · [Edit retest](measurements/edits.log) · [One-minute run](measurements/edits60.log) · [Factory sweep](measurements/HEADROOM.md)

Against the previous desktop build, the new desktop render differed by at most one 16-bit step per sample across the factory bank and two on Stress 27 (99.1 dB signal-to-error ratio). USB capture introduces a separate timing difference. Across 75 aligned Stress 27 hits the median signal-to-error ratio against the previous desktop waveform was 77.0 dB. Five hits showed a one-frame slip. The USB and board clocks are independent. See the [alignment measurements](measurements/alignment80.log).

## Playing

Serial commands are case-sensitive, one per line. The extra send commands use capital A, B and C. Changes to sound and cache mode take effect at the next hit. The internal loop wraps at the sample boundary, even partway through a USB block. External events start at the next synth block. The USB output queues the preceding block first, adding one 2.90 ms block to monitoring latency. The MIDI poll checks the queue before reading because an empty read in Teensy 1.59 can mask the USB interrupt across a synth callback. The latest trigger or stop in that block wins. A retrigger cancels pending B and C onsets and splices over 32 frames.

| Command | Action |
|---|---|
| `list`, `p 0` … `p 127` | List or load a factory patch and its tempo. Stress 27 has moved to index 128. |
| `hit`, `loop`, `stop` | One hit, restart the loop, silence. |
| `bpm 200`, `gap 43` | Tempo 100–260. B onset 0–65 percent of a beat. |
| `demo 33`, `sagRoute 0`, `sagRoute 1`, `sagRoute 2` | Load Industrial with Bite-only SAG, or select Pre Fold, Post Fold or the Bite/Focus boost. Grind has its own detector. |
| `sub 75` | Clean mono sine level, 0–100. The first 80 sounds follow the original dry gain until edited. |
| `fold 91`, `width 72` | Fold input gain and stereo width, each 0–100. Width zero gives identical channels. |
| `live`, `cache` | Synthesize every hit (default) or reuse the last complete identical hit. An edit invalidates reuse. Repeating an unchanged parameter value preserves the cached sound. |
| `stress`, `reset`, `stats` | Start the separate stress patch live and reset counters, clear counters only, print current counters. |
| `bench` | Run the three timed tests. |

USB MIDI is omnichannel. A nonzero Note On plays a velocity-scaled one-shot and stops auto-looping. With pitch mode Reset every key triggers the selected patch. Glide and Legato retarget B within a four-beat window. Note Off is ignored. Program Change uses zero-based patch numbers. CC 1 controls Width, CC 74 Fold, CC 75 Gap, CC 95 Sub Level. CC 120 or 123 stops the instrument. Tempo comes from the patch or the serial command. MIDI clock sync and persistent edits are outside this build.

## DSP decisions

- The stock Teensy 1.59 USB audio interface uses 44.1 kHz, stereo 16-bit. The voices, nonlinearities and filters run at 176.4 kHz before decimation. The portable engine also builds at 48 kHz for comparison with the proposed codec.
- Oscillator phase wraps in 32-bit integers. Transcendentals for detuning, envelopes and filter tuning run in the foreground. The inner loop uses mixed fixed-point and float32 arithmetic, interpolated tables, exponential recurrences and TPT filters. The large Brown Noise bank is signed 16-bit with six bandwidth levels in flash. Shorter tables and DSP state live in fast RAM.
- The engine processes up to 128 frames per batch. It splits at each hit, clips each layer to its active interval and advances the noise source through the texture delay. Each stacked oscillator keeps its phase across the inner loop. This adds no lookahead. The same renderer handles shorter blocks and mid-block retriggers.
- Stacked sine voices and stacked metallic partials interpolate a 2,048-entry sine table with slopes. The M7 uses signed high-word multiply-adds, folds each voice in fixed point and accumulates its Mid and Side contributions before returning to float. The signed saturation table stores a slope and offset per interval to avoid recalculating the interpolation weights for every sample. It uses 16 KiB more fast RAM. Each layer selects the drive curve once per batch for Mid and the two panned signals.
- The board streams the first hit. Optional repeat caching takes 105,840 bytes in RAM2 and only becomes valid at the last frame. The player scales and fades Mid and Side before forming left and right, keeping mono independent of Width at every velocity. The synth loop uses no heap allocation, serial calls or locks.
- The moving folder and Grind run digitally for this test. The browser has the whole beat for stereo lookahead. Here all Side sources, including unison pan, pass through a causal high-pass with about 12.5 ms delay. Only the 400 Hz low-pass component is convolved every 16 frames, then interpolated and subtracted from the delayed full-band signal. Mid has no added Side delay. The live matrix uses a fixed 0.6 pad with a final Side guard. The editor uses a whole-hit trim. Stereo and rate-dependent noise will differ from the editor.
- This USB build implements sound and performance testing. The A0.1 analog PCB, CV, external audio replacement and PCM3168A/TDM drivers are separate work.

## Measure all factory patches

The original [80-patch factory bank](measurements/HEADROOM.md) averaged 26.14% synth time across 34,368 callbacks. Split Reed had the highest graph peak at 59.26%. Iron Shell peaked at 52.85%. Every factory patch finished with zero late blocks. [Listen to all 80 patches over USB](measurements/Teensy-80-live.wav).

Keep the USB monitor connected and leave the controls untouched. Run `python3 test/sweep.py /dev/cu.usbmodem179797901` with pyserial, substituting the current serial port. This plays every factory patch live for three beats plus 45 ms, also exercising the next attack. It restores the prior patch, BPM, Gap, Width, Fold, cache and transport. Other unsaved edits are discarded. Append `--stress` for 24 seconds of steady playback ([stress.csv](measurements/stress.csv)) or `--edits` for 13 seconds of live parameter commands ([edits.csv](measurements/edits.csv)). Both use Stress 27. The edits row reports the final tempo. All three tests fail at a graph peak of 80% or higher, a missed deadline, inactive USB, a failed allocation, Side limiting, an incomplete run or a cached hit.

The sweep writes `build/factory.csv`. The archived [factory.csv](measurements/factory.csv) covers the earlier 80-patch build. The synth average and p99 measure the kick callback, and graph peak includes USB output. Peak headroom is 100 minus the graph peak, expressed as a percentage of one 128-frame deadline. It is an observed timing margin for these settings. Firmware work outside the callback, other parameter combinations and clock drift need separate checks. Inspect a recording as well as the counters.

## Rebuild and verify

In this directory with Node.js, a C++17 compiler, make, zip, arduino-cli and the installed Teensy core (tested with 1.59.0), run

```sh
make firmware
make check
make sanitize
make bench
```

For the panel rig, run the following in `percussion/modules/bambam/firmware/`. The first command uses Git and Arduino CLI to install the [bench revision of ILI9341_T4](https://github.com/vindar/ILI9341_T4/tree/d8c41a1660503894fa37c2ce598af8c5cf22c4ed) and Trill 1.1.7 under `build/arduino/libraries/`. It leaves your global sketchbook alone. The bench display driver reports version 1.6.2 but its source differs from the Arduino 1.6.2 package.

```sh
make panel-libs
make panel
```

Skip `panel-libs` if Arduino CLI already has both libraries. To reuse an existing driver directory such as the modul.arcore PlatformIO installation, run `make panel PANEL_LIBS=/path/to/libdeps/teensy41`. This directory must contain the `ILI9341_T4` and `Trill` folders.

`make panel` stages the sketch in `build/panel-src` and produces `build/BAMBAM-41-Panel.hex` and `build/BAMBAM-41-Panel-sketch.zip`. Neither build target flashes the board. `make preview` uses ffmpeg to export a native-resolution PNG from the same C++ renderer.

`make firmware` builds the `build/BAMBAM-41-USB.hex` and `build/BAMBAM-41-sketch.zip` without launching Teensy Loader. To build in Arduino IDE, generate the header with `node bank.mjs` first, or unpack the sketch ZIP which already contains it. Open `Bambam/Bambam.ino`, select Teensy 4.1, 600 MHz, Fastest, Serial + MIDI + Audio. The repository generator reads the local editor and emits patch data and lookup tables, never rendered hits.

`make check` compares the C++ Mid before the output pad against the editor at the same sample rate, checks PCM stereo and measures 0–240 Hz Side energy relative to total Mid energy. It verifies that all three stress layers have nine active stacked voices and checks both channels against the float oscillator path within four 16-bit steps per sample. It also requires bit-identical output with 13-frame and 128-frame batches. It checks repeat identity, interrupted cache fills, retriggers, velocity, silence and extreme tempo/gap settings. A host test runs the sketch's MIDI and serial controls, including benchmark completion and cancellation, using simulated Teensy calls. Results go to `build/measurements.json` and the preview WAV.

`make sanitize` runs the host probe with address and undefined-behavior checks. `make bench` measures matching live and cached 128-frame workloads on the computer. Use the serial `bench` command for M7 timings.
