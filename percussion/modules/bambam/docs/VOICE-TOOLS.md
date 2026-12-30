# BAMBAM+ · Six voice experiments

[Play the editor](../../../prototypes/bambam-plus.html#demo-2) · [Try the rack](../../../prototypes/bambam-fracas.html#demo-11) · [Hear the actual Teensy](../firmware/measurements/Voices-USB.wav) · [Panel preview](images/voice-tools.png)

The [64 HP instrument](../../../prototypes/bambam-widths.html) keeps five of these experiments and 15 voice settings. Experiment 06 uses [an external delay](../panels/README.md#external-delay) in the rack. The internal delay remains available in BAMBAM+, the earlier two-panel player and the Teensy test rig described below.

In BAMBAM+ the six numbered buttons load examples. **Voice tools** opens the same controls on any of the 80 patches. Changes apply to the current sound and can be combined. Loading a new patch replaces the edit. Reset tools clears the 23 additional controls. The main Reset button also restores the original sources and levels.

## What to play

| Demo | What changes | Try this |
|---|---|---|
| [02 · Talk box](../../../prototypes/bambam-plus.html#demo-2) | A saw feeds two moving bandpasses after the B stack and local drive. Their center frequencies stay independent of pitch. | Raise Formants, move Vowel in across U, O, A, E and I, then change pitch. Keep B Sub on. |
| [04 · Long slide](../../../prototypes/bambam-plus.html#demo-4) | B keeps oscillator phase across two pitch changes. Glide reopens its envelope. Legato holds it open. A and C keep their own timing. | Switch between Glide and Legato with a short B Decay and negative Interval. Reset restores one-shot operation. |
| [06 · Dub tail](../../../prototypes/bambam-plus.html#demo-6) | The extra bell is muted. The original bass stab feeds a filtered, tempo-relative mono delay. | Raise Send C on a drum patch and leave Send B at zero to repeat texture over a clean bass. With Feedback at zero, listen for a single reply. |
| [10 · Pedal shut](../../../prototypes/bambam-plus.html#demo-10) | The Air gap open hat gets a timed close. Both metal and noise follow Choke time. | Set Close at to zero, hit the sound, then tap Choke C. Try the same move on a kick with texture. |
| [11 · Rivet ride](../../../prototypes/bambam-plus.html#demo-11) | Independent metal and noise decays, with irregular impacts on the noise. | Move C Decay to scale both tails. Reduce Metal to leave a chain wash, or turn Rattle to zero for smooth noise. |
| [13 · Backsplash](../../../prototypes/bambam-plus.html#demo-13) | Noise rises for 525 ms before it decays. B is muted and C starts immediately. | Adjust Curve while looping. Add some metal with C Noise to put a strike ahead of the swell. |

The browser examples and unkeyed Teensy hits use a four-beat glide phrase with pitch changes at 1 and 2½ beats from the trigger. Echo time comes from BPM. One-shots and WAV exports include nine repeat slots with a final fade. Loop plays the filtered repeats across the beat. Browser loops approximate the steady state by summing the printed tail into the loop. The Teensy carries the delay line across hits. A texture-only loop waits for the next whole beat after its decay. A combined kick still retriggers C with the other layers.

The browser's live choke crossfades to a render without C until the next pass. It can also cut echoes from C. The Teensy closes C at the source, allowing previously sent echoes to ring. Close at programs the timing for WAV export. A manual tap affects monitoring only.

## Earlier Core + Fracas controls

The fixed pots keep their assignments. **Play and M1–M4 have 66 possible destinations**, including the 23 new parameters. Use the Voice tools tabs or the existing page buttons in Full row mode.

| Gesture | Five encoders |
|---|---|
| Edit B, press Scan twice | Vowel in, Vowel out, Morph, Resonance, Formants |
| Edit B, press Tune twice | Pitch mode, Interval, Glide, B Pitch, B Gap |
| Edit C, press Scan | Metal, Noise tail, Noise attack, Curve, Rattle |
| Edit C, press Scan twice | Close at, Choke, Noise tail, Noise attack, Metal |
| Press Side twice | Send A, Send B, Send C, Return, Feedback |
| Press Side three times | Division, Feedback, Low cut, High cut, Return |

The delay takes the three digital layers after their local processing, independently of the Dry switches. It returns to Mid. It does not sample the analog Fracas returns. The existing Side high-pass remains after the stereo processing. The clean sine follows the gliding center oscillator.

## Teensy 4.1 bench

On the touchscreen, tap the left of the waveform at **Demo** to cycle 02, 04, 06, 10, 11 and 13. Tap the middle at **Page** to cycle Main, Vowel, Pitch, Env C, Choke, Sends and Echo. Tap one of the four fields and turn the encoder. Tap **Choke** on the right of the waveform to close C. Tap the patch name to return the encoder to factory selection. The bottom row still offers Hit, Stop/Loop and Live/Cache. Edits take effect at the next hit. Extended envelopes, glides and echo bypass the one-beat cache. Use Live for manual choking.

The serial commands below are case-sensitive. Load a factory patch with `p 0` through `p 79` to clear the extra settings. `demo 2` through the six listed numbers starts the corresponding example. Use `hit` or `loop` after editing. Send `choke` without a number for an immediate close.

| Area | Parameters and inclusive ranges |
|---|---|
| Formants | `formant`, `vstart`, `vend`, `resonance` 0–100, `vtime` 10–1600 ms |
| B pitch | `slide` 0 Reset, 1 Glide, 2 Legato. `interval` −19 to 24 semitones, `glide` 1–900 ms |
| C envelopes | `metal` and `tail` 5–500% of C Decay, `attack` 0–1500 ms, `curve` 1–4, `rattle` 0–100 |
| C close | `closeat` 0–1800 ms after C starts, zero disables it. `choke 12` sets the fade to 12 ms, range 1–180 ms |
| Delay | `sendA`, `sendB`, `sendC`, `echo` 0–100. `division` 0–3 selects sixteenth, eighth, dotted eighth or quarter. `feedback` 0–90, `highpass` 20–1200 Hz, `lowpass` 180–16000 Hz |

With B in Glide or Legato, USB MIDI Note On uses note 36 as the patch root, clamped to two octaves either way. Later notes retarget the running B oscillator within the four-beat window. After that window a note starts a fresh hit. Note Off remains unused. CC 80 at 64 or higher chokes C. CC 81, 82 and 83 set Formants, Vowel in and Echo return. Reset mode retains the original velocity-triggered behavior.

## Board measurements · 27 December 2026

[USB recording](../firmware/measurements/Voices-USB.wav) · [On-board counters](../firmware/measurements/voice-bench.log) · [Panel firmware](../firmware/README.md#rebuild-and-verify) · [Editable panel sketch](../firmware/README.md#rebuild-and-verify)

The recording contains the six loop excerpts in the table order, with short edge fades and a quarter-second gap between cuts. Capture used the Teensy stereo USB stream at 44.1 kHz. The TFT, ring, bar and LED updates ran during the tests. Each 128-frame block has 2.902 ms. The average measures synthesis and the peak covers the whole audio graph.

| Workload | Synth average | Graph peak | Late / blocks |
|---|---:|---:|---:|
| Talk box | 32.68% | 33.48% | 0 / 1,070 |
| Long slide | 33.08% | 42.02% | 0 / 1,725 |
| Dub tail | 28.15% | 31.80% | 0 / 1,243 |
| Pedal shut | 18.49% | 23.59% | 0 / 1,036 |
| Rivet ride | 34.03% | 40.01% | 0 / 1,449 |
| Backsplash | 22.18% | 25.34% | 0 / 1,208 |
| Reanimated with all six | 40.63% | 44.74% | 0 / 1,380 |
| Stress 27 | 71.48% | 75.29% | 0 / 1,037 |
| Stress 27 with all six | 57.46% | 85.94% | 0 / 1,724 |
| Stress 27 with all six and 1,017 edits in 30 s | 57.87% | 91.51% | 0 / 10,347 |

The first combined stress build ran late on 332 blocks in five seconds. The final build reuses the optimized variable-pitch sine kernel and updates formant coefficients every 16 oversampled frames. Glide extends the phrase to four beats, so A and C play a smaller fraction of the phrase. Compare peak cost for the simultaneous voices. The live-edit peak left about 246 µs. USB stayed enabled during every measured block, PortAudio reported zero capture overflows, and no audio allocations failed. The earlier factory benchmark describes the previous firmware. These results cover the tested patches at the USB rate. The proposed multichannel codec, hardware CV tracking and analog return levels remain untested.

The mono delay uses 105,840 bytes for 600 ms of 44.1 kHz float audio. The panel link report leaves 125,088 bytes in RAM2 for dynamic allocation and 50,880 bytes in RAM1 for local variables. There is no new PCB or dedicated choke socket in this change.

## Reproduce the checks

From the repository root, with Node and Playwright installed for the browser pass, run

```sh
node percussion/modules/bambam/panels/embed.mjs --check
node percussion/modules/bambam/tests/check-voices.cjs --browser
node percussion/modules/bambam/tests/check-plus.mjs
node percussion/modules/bambam/panels/check.cjs
make -C percussion/modules/bambam/firmware check sanitize
```

The two firmware builds use `make -C percussion/modules/bambam/firmware panel firmware`. The [bench notes](../firmware/README.md) describe the rig. The serial settings for the combined runs are included in the log. The 80 factory WAVs in library order were byte-identical to their pre-integration renders. The original [lab](../../../prototypes/bambam-lab.html) remains available for A/B comparisons with the independent studies.
