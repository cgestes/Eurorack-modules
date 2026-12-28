# BAMBAM+ · Fonderie and Split Grind

**[SAG](SAG.md)** works with all four processor versions. Examples 27–33 use independent envelope followers on the two buses. [Demo 33](../../../prototypes/bambam-fracas.html#sag-bite) opens the three-position F switch on Bite only. The USB recording and hardware timing table below are from the earlier build.

[Play Reanimated](../../../prototypes/bambam-plus.html#fonderie) · [Play Zaag teeth](../../../prototypes/bambam-plus.html#split-grind) · [Try both in the rack](../../../prototypes/bambam-fracas.html#twin-bus) · [Listen to the board](../audio/Circuits-USB.wav) · [Preview](images/circuits.png)

Choose a sound in **Try a sound…**, then press **Loop**. Switch either processor back to **Classic** while it plays. The switches leave the pots where you set them. Turn a knob in either mode and the other circuit follows. A switch on its own leaves the other bus, sends, levels, bypasses, SAG and the Fonderie profile and Cut alone. The 80 factory patches open with both Classic circuits.

The top and bottom rows below follow the panel from left to right. Matching scales keep the same number. Other controls keep the exact angle and show the corresponding value on the new scale. For example, Drive at 50% becomes Heat at 18 dB.

| Position | Classic | Fonderie or Split |
|---|---|---|
| Fold top | Fold, Motion, Focus | Fold, Slope, Motion |
| Fold bottom | Bias, Drive, Level | Bite, Heat, Level |
| Grind top | Push, Rectify, Peak | Push, Split, Body |
| Grind bottom | Res, Tone, Level | Teeth, Tone, Level |

Try [Talk box](../../../prototypes/bambam-fracas.html#twin-bus) with both returns active. Switch Grind to Classic, turn Push down, then flip back to Split. Push stays down. Switching twice without touching a pot preserves the original sound even when one readout has fewer steps.

If the switch makes no audible difference, enable a Fold or Grind send on an active layer and check the return level. In the rack, also check that Fracas is linked. The original Frenchcore patch has a B Fold send and no Grind sends.

## Listen

This earlier recording used separate settings for the two circuits. The 20.59-second stereo recording comes from the Teensy 4.1 over USB at 44.1 kHz. Each row starts with four Classic hits followed by four processed hits. The reel matches stereo RMS and leaves short gaps between groups. The instrument keeps the actual output levels. The three Fonderie examples measured 2.3–2.7 dB quieter than Classic in the raw USB recording.

| Classic | New | Demo | Try this |
|---:|---:|---|---|
| 0.00 s | 1.36 s | [21 · Reanimated](../../../prototypes/bambam-plus.html#fonderie) | Keep Heat at 2 dB and Fold at 80. Move Slope from 3 to 30. Watch the mint ramp catch the grey input. |
| 3.03 s | 4.39 s | [22 · Hot iron](../../../prototypes/bambam-plus.html#hot-iron) | Same Frenchcore patch. Fold is zero. Sweep Bite, then raise Heat from 10 to 20 dB to hear the second clipper. |
| 6.06 s | 7.62 s | [23 · Industrial](../../../prototypes/bambam-plus.html#furnace) | All three layers feed the narrow emphasis band. Compare Cut at −8 and 0 dB. |
| 9.48 s | 11.14 s | [24 · Zaag teeth](../../../prototypes/bambam-plus.html#split-grind) | Move Split from 470 Hz toward 2 kHz while increasing Teeth. Listen for which harmonics start to fold. |
| 13.11 s | 14.67 s | [25 · Steel press](../../../prototypes/bambam-plus.html#split-steel) | A and C feed Grind. Turn Teeth down and bring up Body to emphasize the strike. |
| 16.53 s | 18.41 s | [26 · Talk box](../../../prototypes/bambam-plus.html#twin-bus) | Both effects receive B in parallel. Compare all four switch combinations. |

## Signal path

**Fonderie** ports the playground's four moving thresholds, pitch-tracking ramp and A drive. Fold blends in the ramp over the first 8% and increases the initial threshold crossings up to 100%. Slope controls ramp speed relative to pitch. Motion moves neighboring thresholds in opposite directions. The scope shows 24 ms of actual input and ramp before drive. On the rack, press View three times from Mix.

Bite selects a band. Heat brings in the profile's boost over the first 6 dB, drives a soft clipper, then fades in a second clipper from 12 to 18 dB. Cut reduces the chosen band between clippers. The nine source profiles set the boost, bandwidth and final low-pass. Fold at zero leaves the entire drive circuit active.

The source is the Fonderie playground associated with the percussion workspace. Its engine.js SHA-256 starts with 1cf03daff591201c. BAMBAM uses a live sum of post-envelope sends. The loudest routed envelope supplies pitch and progress, including B glide and delayed C. There is no lookahead normalization. External B audio uses the B envelope and pitch. The examples keep BAMBAM's oscillators and envelopes, so they differ from Fonderie's complete kits.

**Split Grind** is a new design. The original Grind rectifies the whole signal, emphasizes a resonant band and clips it. Split separates the signal after a 52 Hz high-pass. The low band gets asymmetric saturation controlled by Body. The complementary high band goes through a soft limiter and a variable sine fold controlled by Teeth. Push drives both. Tone filters the sum. Both paths run at 4×.

The two returns retain BAMBAM's 120 Hz and 145 Hz high-pass pairs. The clean B fundamental stays on the direct path when B Sub is enabled. The stereo path retains the 240 Hz low-frequency rejection. The selectable panels are DSP prototypes. The A0.1 analog schematics have not changed.

## Teensy bench

Tap **FX** in the top bar. Tap **Reanim** or **Grind** to toggle, then tap **Page** in the waveform to visit SAG, Ramp, Drive, Split, G Bus and F Bus. Tap a value and turn the encoder. The Ring and MIDI CC 74 follow the selected Fold. Edits take effect at the next hit. Tap **Demo** to cycle from the six voice examples into 21–33. Load any factory patch to restore Classic.

Serial accepts one command per line. Start with `demo 21`, `loop`, `reanim 0`, `reanim 1`. For Grind try `demo 24`, `grind 0`, `grind 1`. The two independent switches accept 0 or 1.

| Group | Parameters |
|---|---|
| Ramp | fold 0–100, slope 2–60, motion 0–100 |
| Drive | bite 60–12000 Hz, heat 0–36 dB, cut −18–0 dB, profile 0–8 in menu order |
| Split | push 0–100, split 120–3500 Hz, body 0–100, teeth 0–100, tone 800–14000 Hz |
| MIDI | CC 84 and 85 toggle Fonderie and Split at 64. CC 86–91 control Slope, Motion, Bite, Heat, Body and Teeth in order. |

### Measured on the panel build

600 MHz Teensy 4.1, live synthesis, USB stereo, 128 frames per callback. The percent columns are shares of the callback time budget. [Serial log](../firmware/measurements/circuit-bench.log)

| Load | Mean | p99 bucket | Peak |
|---|---:|---:|---:|
| 21 · Reanimated | 20.18% | 25% | 24.75% |
| 22 · Hot iron | 21.23% | 26% | 25.85% |
| 23 · Industrial | 27.58% | 32% | 31.72% |
| 24 · Zaag teeth | 42.10% | 53% | 52.69% |
| 25 · Steel press | 45.29% | 52% | 51.89% |
| 26 · Talk box | 38.83% | 40% | 39.99% |
| 27 stacked voices, Classic | 71.62% | 76% | 75.98% |
| 27 stacked voices, both new | 80.01% | 85% | 85.08% |
| 27 voices plus glide, formant, texture, choke and delay, Classic | 57.00% | 86% | 85.88% |
| Same settings, both new | 65.07% | 95% | 94.59% |

All 15,122 measured blocks completed on time with zero allocation failures, USB interruptions or limiter events. The last row has little spare time. Glide extends the phrase to four beats, reducing the average load between attacks. These were short runs. Touch and encoder actions were exercised in the host panel simulator. The board measurements used serial control.

For the last two rows, start with patch 80 and set slide 2, formant 88, tail 370, rattle 65, attack 100, closeat 250, sendA 11, sendB 46, sendC 93 and feedback 69. Both new stress runs use reanim 1, heat 20, cut −12 and grind 1. Start Loop, wait 250 ms, reset statistics, then read stats after 4–6 seconds.

### Verification

Run from `percussion/modules/bambam`. The browser check needs Playwright and local Chrome. Supply the original playground's engine.js with the optional `--reference` flag to compare the isolated ramp and drive at 192 kHz. The 36 checked combinations differed by at most 1.2 × 10⁻⁷ per sample with identical input, pitch and envelope.

```sh
node panels/embed.mjs --check
node tests/check-circuits.cjs --browser
node tests/check-plus.mjs
node tests/check-voices.cjs --browser
node panels/check.cjs
make -C firmware check sanitize
make -C firmware panel firmware
```
