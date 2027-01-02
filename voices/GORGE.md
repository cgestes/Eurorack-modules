# Gorge · From a creaking hinge to neurobass

[Open the player](prototypes/gorge.html) · [Hear the 18-second comparison](prototypes/media/gorge.wav) · [See the controls](prototypes/media/gorge.png)

Start with **Undertow** and **Live wire**. Loop one growl, switch between 1 and 2, and listen for the deep vowel opening into a fast metallic rattle. Both have the same 43.65 Hz sub note. On smaller speakers try switching **Sub** off.

## What we know

Venjent describes starting with videos in [his EDM Cave interview](https://edmcave.com/an-interview-with-venjent/). In [his Vibe-rater notes](https://venjent.bandcamp.com/album/vibe-rater-sample-pack-2) he describes turning the vibrations of a different object into bass each day for 24 days. Those sources establish the starting material. They leave the processing order open.

Gorge tests one explanation for the two timbres. All six patches use original sounds. The hinge is a dry creaking-door effect generated with OpenAI Sound. The browser combines it with a phase-modulated oscillator. No artist recording was used or measured. The comparison tells us what works in this model and leaves the match to your ear.

## What to listen for

| Seconds | Sound | Listen for |
|---|---|---|
| 0 / 1.5 | Undertow / Live wire | Same note, different apparent size and speed. |
| 3 / 4.5 / 6 | Hinge / repitched input / Rust jaw | A normal-speed excerpt, then a slower read from the same start point, then the filters, drive and sub. No synth in the midrange. |
| 7.5 | Bullfrog | The oscillator can articulate a vowel on its own. Switch the drive to **Pre-vowel** to bring out its buzz. |
| 9 / 10.5 | Ratchet / Intake | Both read the rough tail of the same creak. Ratchet uses much more of it. |
| 12 / 15 | Undertow / Live wire | One repeated bass note, seven gates over two bars at 174 BPM. |

The full creak has a strong tone near 675 Hz that falls to about 515 Hz. Three octaves down that becomes 84 to 64 Hz. Repitch also stretches time by eight, so a one-bar note only reads about 172 ms of the original. **Start** sets which part of the bend you hear. Move it from 33% to 43%, then to 66% for the clattering tail. A short file reverses direction at its ends.

## Two starting points

| Control | Undertow | Live wire |
|---|---:|---:|
| Sample mix / start | 32% / 33% | 44% / 39% |
| Sample pitch at MIDI 29 | −36 st | −25 st |
| Synth phase modulation | 31% | 73% |
| Formant offset / travel | −5 st / 77% | +1 st / 95% |
| Nominal flutter | 8 Hz | 24 Hz |
| Comb centre / feedback | 165 Hz / 46% | 387 Hz / 81% |
| Drive after vowels | 13 dB | 18 dB |
| Phase return / sine sub | 36% / 66% | 48% / 55% |

The oscillator has a carrier at twice the sub frequency, a slightly detuned companion and a modulator at three times the sub frequency. The sample and oscillator share a 44 Hz high-pass. **Input** solos this stage and lets you export it. The sample mix is a linear crossfade before saturation.

The main path soft-clips the input and moves through three parallel band-pass filters. Their centre frequencies interpolate between Forge's five vowel targets at Q 7.8. The open *ah* target is 795, 1260 and 2650 Hz before the offset. **Travel** animates the vowel and comb, and **Flutter** adds smaller, irregular changes to pitch, resonances and level. The vowel frequencies stay independent of the sub note.

The movable drive feeds the comb in the default position. A damped, fractional delay gives nominal spacings of 6.06 and 2.58 ms. Its actual delay changes during the note. A second soft clip and a parallel clipped high band add texture. The six-stage phaser operates on the growl. Two 102 Hz high-pass filters make room for a separate, clean sine. The engine runs at 96 kHz and writes 48 kHz mono. It targets 0.15 RMS for the growl before the sub, with a gain cap and a final 0.87 sample-peak ceiling. Monitor volume only affects playback.

## What changes when the drive moves?

Use **One growl**, MIDI 29 and **Sub** off. Change just the drive position. **Off** removes the movable shaper while keeping the input and final saturation. The table shows energy from 2 to 8 kHz in dB relative to total energy. A less negative number means a greater share of high frequencies.

| Patch | Pre-vowel | Post-vowel | Off |
|---|---:|---:|---:|
| Undertow | −17.84 | −16.79 | −17.46 |
| Live wire | −6.36 | −9.41 | −14.05 |
| Bullfrog | −19.45 | −32.18 | −31.61 |

On **Undertow**, moving the drive after the filters adds about 1 dB in that band. Bypassing the vowels has a bigger effect. With the drive after the filters, the power-weighted mean frequency drops from 503 to 254 Hz when the vowels are bypassed. Bypassing just the comb drops it to 387 Hz.

On **Live wire**, the extra drive *before* the filters gives 3.05 dB more high-band energy than the same drive after them. To get a sharper electrical edge, try that change first. For the strongest illustration, listen to **Bullfrog**. Pre-vowel drive gives the synth harmonics for the moving filters to select. The effect depends on what enters the shaper.

The measurements use the entire one-bar render, zero-padded to 131072 samples, with a one-sided FFT and no analysis window. The display uses shorter overlapping Hann windows to show movement through time. Its brightness scale is shared across patches.

## Try it in Bitwig

This is a stock-device starting patch. The browser implements its own filters and shapers. I haven't matched these settings by audition in Bitwig.

1. For the quickest comparison select **Live wire → Input → Export WAV**. Load that WAV into [Sampler](https://www.bitwig.com/sampler/) in Repitch mode and play it at its root. The input already contains the pitch change. For a fresh recording, start with a short section that squeaks steadily, then lower playback by two or three octaves.
2. On the growl layer, add **Sweep** with **Vowels** in A, **Heat** in the middle and **Comb** in B. Set **Routing Blend to 100%** for the serial path. Start with low drive and increase it while compensating output gain. [Bitwig's routing and shaper description](https://downloads.bitwig.com/5.1/Release-Notes-5.1.html) gives the signal order.
3. Set the vowel positions to **u, o, ɑ, ɛ, i** and try the **LP/BP** topology. Sweep Vowel Blend from roughly −90% toward +40% over 120 ms, ease it back over 350 ms, then draw a shorter opening. Add a small, free-running 8 or 24 Hz modulation to the blend. The [Grid module guide](https://www.bitwig.com/userguide/latest/grid_modules/) explains the five positions, pitch offset, feedback and damping.
4. Use the comb frequencies above. Raise feedback gradually and modulate tuning slightly in the opposite direction to the vowel. Add a little phaser and high-pass the result around 100 Hz. Play a clean 43.65 Hz sine on a second layer. Keep it out of the shapers.
5. For a pre-vowel comparison put **Heat → Vowels** in **Filter+**, then use a separate Comb. Match output levels and keep the vowel contour the same. Bounce whichever articulation you like before adding any bus processing.

## Reproduce the study

The page is self-contained. **Load sound** accepts a local audio file, uses up to 12 seconds, folds it to mono and sets the current patch to sample-only excitation. The file stays in the tab. Changes are remembered per patch until reload. Stage switches, drive position, note and duration are shared for comparisons. Export writes one shot or two bars of 24-bit PCM. The sampler above applies individual listening trims and leaves gaps between examples.

Run these from the repository root with Node. The browser check needs Chrome and playwright-core. The first command accepts an optional output directory for the comparison and twelve individual WAVs.

```sh
node voices/prototypes/tests/gorge.cjs tmp/gorge
node voices/prototypes/tests/gorge-browser.cjs voices/prototypes/media/gorge.png
```

The [engine checks](prototypes/tests/gorge.cjs) print the measurements and exercise the extreme settings. The [browser checks](prototypes/tests/gorge-browser.cjs) compare every exported sample with the playback buffer, exercise import and restore, and test the controls offline.
