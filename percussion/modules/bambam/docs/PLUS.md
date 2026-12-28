# BAMBAM+ · One trigger, three layers, two effects

**[SAG](SAG.md)** adds Amount and Time to the two wet paths. [Industrial](../../../prototypes/bambam-plus.html#sag-bite) opens with the three-way switch on Bite only. Pre Fold and Post Fold affect the full F signal. [Compare the kick](../../../prototypes/bambam-plus.html#sag) or [try a choked cymbal](../../../prototypes/bambam-plus.html#sag-choke).

**[Fonderie and Split Grind](CIRCUITS.md)** are selectable independently. [Try both](../../../prototypes/bambam-plus.html#twin-bus) or [compare the two versions by ear](../audio/Circuits-USB.wav). The original effect descriptions below apply to Classic.

**[Voice tools](VOICE-TOOLS.md)** adds two moving formants, glide and legato, a filtered delay, timed and manual choke, split C decays and a noise swell. Try the numbered buttons in the [editor](../../../prototypes/bambam-plus.html#demo-6) or [panel](../../../prototypes/bambam-fracas.html#demo-11). The one-beat timing below describes the factory sounds.

[Play the offline prototype](../../../prototypes/bambam-plus.html) · [Held and moving tables](../audio/motion-comparison.wav) · [Classic and Plus](../audio/plus-comparison.wav) · [Noise colors and Waves](../audio/waves-comparison.wav) · [See the panel](images/plus.png) · [Original instrument](../../../prototypes/bambam-classic.html)

**[Browse 80 patches](../../../prototypes/bambam-plus.html#library)** · [Brostep](../../../prototypes/bambam-plus.html#brostep) · [Dubstep](../../../prototypes/bambam-plus.html#dubstep) · [Hats](../../../prototypes/bambam-plus.html#hats) · [Cymbals](../../../prototypes/bambam-plus.html#cymbals) · [Drums](../../../prototypes/bambam-plus.html#drums) · [14 approximations](../../../prototypes/bambam-plus.html#limits) · [Sound design notes](PATCHES.md) · [Offline players and 60 stereo WAVs](../downloads/BAMBAM-60.zip)

Select a sound to preview it without changing your edit. **Limits only** lists the targets the engine approximates. **Load patch** applies the sound and clears external audio. For patches 21–80, Original compares your edit with the same factory patch at the current tempo. The first 20 keep their paired Classic comparisons. [See the library](images/library.png).

On A, **Sweep** sets how far the pitch drops and **Pitch Decay** sets how quickly it settles. **Decay** controls how long each layer stays audible. On B, that time includes **Attack**. **Legato** holds B open across the phrase.

## Side bank

Loop [Reanimated](../../../prototypes/bambam-plus.html#reanimated) at 200 BPM. Switch between **Original** for the Classic Frenchcore kick and **Stereo** for the edit. Use **Bypass Widen** to remove only the three new widening paths. **Side** in the monitor row lets you hear the entire stereo difference, including unison and the effects. The monitor choice leaves WAV export alone. Bypass Widen is part of the sound and affects export.

On each layer, set **Widen** to choose how much of its phase-shifted copy reaches Side. **Side Drive** saturates that copy before Widen. Try B Widen at 25%, then 100%, with Side Drive high. The tone of the added signal stays the same. **Spread** in the stack drawer still pans detuned voices. Widen works with one voice and with noise. It needs Direct, a nonzero dry level and Master Width. A low sine alone produces very little Side, so try B Pre-fold before raising Widen further.

| Patch | BPM | A · B · C Widen | A · B · C Side Drive | What to listen for |
|---|---:|---|---|---|
| Reanimated | 200 | 12 / 78 / 46% | 18 / 48 / 12% | A folded sine tail starts 129 ms after the punch. B Pre-fold is 92%, Fold 91%, Motion +86% and the return Drive just 3%. |
| Iron shell | 172 | 34 / 26 / 73% | 64 / 76 / 9% | The saw and punch break up while the plate keeps its own soft stereo edge. |
| Ghost tail | 190 | 0 / 82 / 28% | 0 / 52 / 32% | The punch stays centered as pitched Brown Noise swells and returns. |
| Shrapnel | 148 | 19 / 0 / 80% | 27 / 0 / 77% | A spring strike and white noise spread out behind the hit. |

[Download a Reanimated hit](../audio/reanimated.wav) or [compare the bank](../audio/side-comparison.wav). The reel starts with four Classic Frenchcore hits. Each row then plays four hits with Widen bypassed and four with it active. In each pair the exported mono sum is identical. The older sixteen patches start with Widen at zero.

### Signal path

Each Direct signal feeds a separate fourth-order 150 Hz high-pass followed by four first-order all-pass sections at 250, 700, 2,000 and 5,600 Hz, using the corner frequencies from Eurozic’s SideMaker. At 4× sample rate each copy has its own soft saturator. The drive control blends from the clean copy to a driven tanh curve. Widen and the layer’s dry trim follow that stage. Only then are the three copies mixed. There is no shared Side clipper. Reanimator and Grind retain their parallel sends.

The resulting signal joins the detuned effects and unison at the final Side filter. Master Width scales the result. The model uses a common peak trim for headroom, so at extreme settings the whole stereo difference can be attenuated. The original center remains untouched.

## Classic and Plus

Open **Plus → Wide tail**, press **Loop**, then switch between **Original** and **Stereo**. Original plays the matching unedited Classic kick at the current BPM. Stereo brings your edit back. Changes to sound controls take you out of Original automatically. Choosing a preset or bank loads a fresh patch, so use the monitor buttons to compare without losing work.

The comparison WAV plays four Classic hits followed by four Plus hits in each row. Each pair uses the same tempo and output gain. There is no loudness matching.

| Classic | Plus | BPM | Try this |
|---|---|---:|---|
| Frenchcore | Wide tail | 200 | Solo B. Change seven saws to one and back. Switch off Fold to hear the clean low end under the stack. |
| Industrial | Steel press | 172 | A and C share Grind. Toggle C’s Grind send to hear the plate change the way the punch clips. B has Fold to itself. |
| Reverse bass | Aftershock | 190 | Solo B. Alternate Fold and Grind, then use both. Listen for the moving fold against the fixed peak of the rectifier circuit. |
| Steel drum | Scrap yard | 148 | Solo C. Reduce the nine spring strikes to three. Turn down Rectify to bring more of the lower ring back. B starts at zero level. |

## Pitched Brown Noise and wavetable movement

Choose **Motion → Brown tail → Loop**. Solo **B** and change **Sweep** to **Hold**. Drag **Start** to find a texture, then choose **Sweep** to hear how it changes over the tail. **Original** plays the matching Classic kick. For a comparison that changes only the scan, use **Hold**.

On **A** and **B**, Brown Noise is a pitched oscillator. Each frame repeats at the played frequency, follows pitch changes and can be stacked and detuned. On **C**, Brown is an independent noise burst. Both can play together. With Clean sub enabled on B, the direct sine holds the bottom while the moving Brown Noise feeds its upper harmonics and both effects.

Open **Scan** on either pitched layer. Selecting Brown Noise opens it automatically.

| Setting | Operation |
|---|---|
| Hold | Stay at Start. Drag it to scrub by hand. |
| Sweep | Travel from Start to End once and stay there. Set End below Start for reverse motion. |
| Return | Go to End and back to Start over the selected total time. |
| Time | Measured from the trigger on A and from the end of Gap on B. In Reset mode, the sound stops when Decay ends or the next beat starts, even if the scan is longer. |

For Brown Noise, Start and End address frames 0 through 64 with linear interpolation. On other sources, choose **Morph to** and use 0–100% to blend the source into the target at the same oscillator phase. A Brown Noise target uses its first frame. Select it as the source for access to all 65 frames. Each unison voice follows the same position curve at its own pitch. The small waveform shows the current cycle before folding and drive.

The [Motion comparison](../audio/motion-comparison.wav) plays four hits on Hold followed by four moving hits for each row. The levels and the other controls are unchanged.

| Patch | Movement |
|---|---|
| Brown tail | B sweeps frames 3 → 23 in 146 ms after Gap. |
| Brown hit | A sweeps frames 52 → 43 in 48 ms into Grind. |
| Undertow | Five detuned B voices sweep 11 → 31 → 11 over 202 ms. |
| Switchback | A morphs from sine to hard sync. B moves from octave to vowel and back. |

The browser reconstructs Tabasseur's built-in Brown Noise from the phase seeds and 1/k harmonic amplitudes in Eurozic’s `src/tabasseur/tabasseur_wavetable.cpp`. At full resolution each cycle has 511 harmonics and 2,048 samples, with the bank normalized to 0.25 RMS. The browser reduces harmonic count during high pitch sweeps. The reference comparison covers the unprocessed table. BAMBAM+ supplies the playback, pitch modulation, processing and stereo mix.

## Waves and noise

Start with **Waves → Rumble → Loop**. Solo C, choose a noise color next to the metallic source, then release Solo to hear it against the rest of the kick. **Noise** blends between the metallic strike at 0% and noise alone at 100%. **Delay** sets when the burst starts. **Decay** sets how quickly it fades. **Tuned** follows Ring and preserves the original sound. **White** gives a sharp attack, **Pink** a softer hiss and **Brown** a low wash. Brown runs through a 38 Hz high-pass to keep very slow drift out of the mix.

The [Waves comparison](../audio/waves-comparison.wav) plays four hits per setting. The first three groups keep Rumble fixed and change only C from White to Pink to Brown. The next groups play Sync press, Talkback and Arc flash. Original compares each Waves patch with the corresponding Classic preset at the same BPM.

Use the arrows beside A or B to step through the source shapes while looping. The miniature display shows one cycle before detuning, pre-fold and drive.

| New cycle | Sound | First experiment |
|---|---|---|
| Square | Odd harmonics with a 50% duty cycle | Solo B in Sync press. Compare with the narrower Pulse. |
| Octave | Sine plus the second, fourth and eighth harmonics | Solo A in Rumble and compare with Sine. |
| Hard sync | A higher tone that resets every 3½ cycles | Change A's Sweep in Sync press. |
| FM growl | Sine carrier with a modulator three times its frequency | Compare one and three voices on B in Rumble. |
| Vowel | Two clusters of harmonics that track pitch | Move B's Tune in Talkback. |

These five shapes each use one 2,048-sample cycle. The oscillator reads them at the note frequency with linear interpolation. Use Scan to morph between them.

C generates noise separately from the cycle tables. The same seed restarts on every render. White uses a band-limited random signal, Pink sums octave-spaced leaky integrators and Brown uses one leaky integrator. Only the pitched parts of C get separate unison voices. C can still send the noise to either effect.

## Shape a layer

The five main knobs on each layer still control the original kick. The button next to the voice count opens its drive, stack and three level controls. Choosing multiple voices opens the controls too. A layer reset restores just its patch settings and routes.

| Layer | Sources | Starting distortion | What stays intact |
|---|---|---|---|
| A · Punch | Sine, triangle, saw, pulse and six table shapes | Clip, a hard limit for a sharper attack | All voices track the pitch drop and snap together. |
| B · Bass | Same ten shapes as A | Diode, an asymmetric curve for even harmonics | Gap and Attack time the tail. Clean sub keeps a single sine underneath Direct. |
| C · Texture | Twin, bell, plate, spring and four noise colors | Fuzz, a gated curve for a torn edge | Delay sets the strike time. Voices multiply the resonances. The noise source is shared. |

Choose any saturator on any layer, including **Warm** for a rounder edge. At **Drive 0** the extra distortion disappears. A and C retain their original rounding. **Pre-fold** bends each oscillator before the voices are mixed. The shared Reanimator can then act on the combination.

Use 1, 3, 5, 7 or 9 voices. **Stack** blends in the pairs. At zero you hear the center source alone. **Detune** sets the outer pair from 0 to ±50 cents. **Spread** pans the additional voices on Direct. It does not change the mono sum. Stack and Detune change the sound in mono too.

## Pick the destinations

Each layer can feed any subset of the three paths. The buttons switch paths independently and remember their levels. Turn off Direct for an effects-only layer. Set a send lower to drive its shared circuit less. Turn down a return to lower that circuit in the mix while preserving its distortion.

| Path | Processing |
|---|---|
| Direct | Local sound after saturation and the amplitude envelope. B can keep its clean sub here. |
| Fold | Sum the selected inputs, then move the fold thresholds, emphasize Focus, saturate and cut lows. This is the original Reanimator. |
| Grind | Sum the selected inputs, blend toward full-wave rectification, reject DC, emphasize a resonant band, hard clip, filter the top and cut lows. Full rectification of a sine brings out the octave. |

The two effects run in parallel. Layers sharing one effect interact before it clips. For a stable kick with a rough tail, leave A on Direct, send B to Direct and Fold, and send C to Grind. Add a little A to Grind to make the attack and metal break up together.

**Load audio** replaces only B's Fold input, preserving the original file workflow. B's oscillator still feeds Direct and Grind. The file stays local until cleared or reset. **Save WAV** writes the edited stereo hit at 48 kHz, 16-bit. Solo is included. Volume and monitor mode are listening controls only.

## Two different bass protections

- **Clean sub** is local to B Direct. The original sine is added to the difference between processed B and the sine, high-passed twice at 155 Hz. This keeps the low fundamental steady while higher harmonics can beat. Turning off B Direct removes this sine. Clean sub leaves the two effect inputs alone.
- **Bass mono** applies to the whole stereo mix, even with Clean sub off. The three widening signals and the difference between the panned voices join the delayed, detuned difference of the two combined returns. FX Detune sets only the return copies to ±0–20 cents. Master Width scales the combined Side after filtering. The stopband extends through 240 Hz and the transition ends around 560 Hz. Master Width at zero gives dual mono.

The unison contribution fades in over 2.5 ms starting 12.5 ms into the beat. Layer widening and the effects use the full 12.5 ms filter delay to preserve even short noise bursts. The model renders one hit in advance. Each repetition is identical.

## Hardware direction

Keep the original analog voices, their dynamics, the direct mix and the moving folder. Prototype a second shared analog path with a precision full-wave rectifier, a dry/rectified crossfade, a resonant filter and a hard clipper. Try one dedicated drive stage per layer first. A switchable bank of four physical clippers on every layer adds considerable routing. The browser lets us audition all four before choosing parts.

Use DSP for the extra detuned voices and the stereo difference. A first bench test should mix an analog center oscillator with digitally generated companions and compare the attack and summed mono signal across repeated triggers. Check phase reset, conversion delay, filter leakage and headroom with all sends active. The live design still needs a replacement for the model's whole-hit stereo trim. No panel size, circuit values or board design are settled.

## Reproduce the checks

Run from the repository root.

```sh
node percussion/modules/bambam/tests/check-plus.mjs
node percussion/modules/bambam/tests/check-plus.mjs --write
node percussion/modules/bambam/tests/check.mjs --spice
```

The first command compares the Classic and Plus renderers, including the B file input, and checks the tables, noise spectra, switches, stacks, saturation, independent Side paths, stereo PCM and bass. The second regenerates all four comparison WAVs and the Reanimated hit. The third checks the existing kick, Unison study and original folder DC model. It does not simulate Grind.

With a local Eurozic checkout and a C++20 compiler, run `node percussion/modules/bambam/tests/check-plus.mjs --eurozic /path/to/eurozic/poc-main` to build its reference generator in a temporary directory. At Eurozic revision `d2d40c47ae` the maximum absolute difference over 133,120 frame samples was 2.39 × 10⁻⁷ or less.

The four Classic WAVs matched the original page byte for byte. Across 90 direct B settings at 49 Hz with all ten shapes, Clean sub enabled and both returns silent, the measured fundamental changed by −0.148 to +0.081 dB from the stock sine. The largest measured 0–240 Hz Side/Mid ratio was −97.65 dB across Plus, Waves, Motion and Side patches, full-width variants and two 27-voice stress tests. Reanimated measured −99.92 dB at its factory settings. Estimated source slopes before the envelope and distortion were −0.03, −3.09 and −5.92 dB/octave for White, Pink and Brown. These are software results. The circuit proposal still needs a prototype.
