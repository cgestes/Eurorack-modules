# BAMBAM Sound lab

[Play all 14 experiments](../../../prototypes/bambam-lab.html) · [Hear the 32-second A/B reel](compare.wav) · [Get the offline player and 28 WAVs](BAMBAM-Lab.zip) · [See the controls](preview.png)

Each experiment starts with one [LIMIT patch](../../../prototypes/bambam-plus.html#limits). Press **A** to hear the untouched factory sound, then **B** for the proposed behavior. Both buttons trigger audio. Start **Loop** to keep playing as you browse. Edits stay with each prototype until you reload the page. A dot beside an inactive experiment means you changed it.

Drag a knob up or down. Hold Shift for fine adjustment, double-click to reset one knob or use Reset for all five. Click a selector such as Target to cycle through its options. Editing a control selects B. Start with low monitoring volume.

**Wave** shows Mid in amber and Side in green, with a shared vertical scale per render. **Spectrum** shows Mid over time from 40 Hz to 16 kHz. The lower trace shows the driving signal, envelope or effect response at a relative scale. For a pair of traces, the first is green and the second amber. Bit rot zooms just this lower trace into the first 4 ms.

**Save WAV** writes the selected version at 48 kHz, 16-bit PCM. The stereo/mono switch also sets the export format. Listening volume affects playback only. The ZIP includes the default settings, cue times and separate stereo files. The reel plays each factory hit once followed by its prototype. The timestamps below are the start of **A**, in seconds.

## Listening guide

| Time | Factory patch | Test in B |
|---:|---|---|
| 0.000 | [56 · Triplet wob](../../../prototypes/bambam-lab.html#triplet-wob) | Keep 140 BPM and compare three cycles per beat against four. Switch Target between wavetable Scan, fold Motion and resonant Focus. The second beat starts at the dashed line. |
| 1.896 | [60 · Talk box](../../../prototypes/bambam-lab.html#talk-box) | Open Spectrum, change Pitch from 49 to 98 Hz and follow the two bands. Their frequencies follow two separate curves while the harmonic spacing doubles. |
| 4.074 | [68 · Ratio dive](../../../prototypes/bambam-lab.html#ratio-dive) | Turn Index down to hear the steady carrier alone. Raise it and compare an end ratio of 1.5 with 2. The moving ratio drives a running sine phase modulator. |
| 5.913 | [72 · Long slide](../../../prototypes/bambam-lab.html#long-slide) | A four-beat gate holds three detuned saws and a sub. Listen for two legato note changes after 1 and 2½ beats. A negative interval reverses the direction. |
| 9.023 | [76 · Up laser](../../../prototypes/bambam-lab.html#up-laser) | Turn Sync to zero and move Sweep from positive through zero to negative. The fundamental itself changes direction. |
| 10.475 | [52 · Dub tail](../../../prototypes/bambam-lab.html#dub-tail) | The extra bell is muted. A filtered feedback line repeats the actual B stab. Drop Feedback to zero to leave one echo. The preview allows nine repeats with a final fade. |
| 14.835 | [64 · Comb stab](../../../prototypes/bambam-lab.html#comb-stab) | At full Mix, flip Polarity and sweep Spacing to move the notches. A fractional delay and a damped return set their spacing and resonance. |
| 16.799 | [79 · Bit rot](../../../prototypes/bambam-lab.html#bit-rot) | Hold Clock at 48 kHz while dropping Bits. Then restore 16 bits and lower Clock. The lower trace shows the quantized left channel before the tone filter. |
| 18.236 | [80 · Tape stop](../../../prototypes/bambam-lab.html#tape-stop) | One slowing read head moves through both channels of a complete hit. Compare the pitch and texture as Brake curve changes. |
| 20.295 | [24 · Pedal shut](../../../prototypes/bambam-lab.html#pedal-shut) | Press **Open** and then **Close** to choke the ringing hat by hand. Turn Pedal to zero to remove the click. Hit and WAV use the programmed Close at time. |
| 21.682 | [31 · Rivet ride](../../../prototypes/bambam-lab.html#rivet-ride) | Shorten Metal, then extend Chain. The tail consists of separate, irregular impacts with their own envelope. |
| 24.037 | [35 · Big crash](../../../prototypes/bambam-lab.html#big-crash) | Set Strike 2 to zero and listen to one decay. Restore it and shorten Gap. Each strike has its own 42 damped modes, so the first keeps ringing. |
| 29.153 | [36 · Backsplash](../../../prototypes/bambam-lab.html#backsplash) | Set Metal to zero to isolate the rising noise. Attack and Curve produce a reverse-style swell by synthesis. |
| 30.954 | [39 · Two palms](../../../prototypes/bambam-lab.html#two-palms) | Compare two and eight claps. Each burst gets its own filtered noise and pan. The last opens into a longer tail. |

## What this implies for the module

- **Test control timing first.** A repeatable clocked modulation source gives Scan, Motion and Focus a common control. A phase accumulator that survives a note change also supports legato and signed pitch sweeps.
- **Give C an independent noise envelope and a queue of events.** Use the same timing code for a swell, multiple bursts and a choke event. Keep the struck metal and rattles on separate decays. A crash needs more than one live tail.
- **Decide where audio is available.** The delay, comb, crusher and tape stop act on rendered audio here. To affect the complete analog mix after Fracas, a digital implementation would need a stereo input and return. Processing the voice card before the analog stages would sound different. A 600 ms stereo delay needs 230,400 bytes at 48 kHz with 32-bit samples, before any other buffers.
- **Bench the expensive cases.** Test two overlapping modal banks and the swept filters alongside the existing voice load before choosing a processor or setting a polyphony limit.

These are isolated browser experiments. The bass and percussion studies synthesize new B voices to expose the requested behavior. The effects process audio from the original renderer. The player renders finite examples in a worker and crossfades edits. Long slide and Big crash use programmed events. The live hat pads act directly on playing buffers. This is separate from the [Teensy USB bench](../firmware/README.md), the [Core and Fracas panel](../../../prototypes/bambam-fracas.html) and the [analog study](../../../shared/bambam/A0/README.md).

## Verification

Run from the repository root.

```sh
node percussion/modules/bambam/lab/check.mjs
node percussion/modules/bambam/lab/check-browser.cjs --write
node percussion/modules/bambam/lab/check.mjs --write
```

The first command requires only Node. It compares the embedded synth with BAMBAM+, verifies that every LIMIT has exactly one experiment, checks the unmodified Mid and Side on A, exercises all 70 controls, tests both ends of each set of controls together, and checks behavior specific to each sound. The B output uses the factory Side high-pass coefficients after processing. The test samples eight Side frequencies between 31 and 240 Hz and requires each to stay below −95 dBFS at the default settings.

The default trims bring the maximum 50 ms stereo RMS within 0.37 dB across each pair. The trims stay fixed as you edit. This measure does not predict equal perceived loudness or account for differences in length.

The browser test needs Playwright and installed Chrome. It checks a live signal, loop playback, A/B switching, pads, edits, mobile layout and WAV downloads. Its optional flag saves the preview. The final command needs zip and unzip to rebuild and test the bundle. After a deliberate bank update, run `node percussion/modules/bambam/lab/check.mjs --sync` to refresh only the embedded factory renderer, then rerun the checks.
