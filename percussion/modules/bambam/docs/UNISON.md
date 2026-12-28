# BAMBAM / Stereo Unison

[Play the self-contained instrument](../../../prototypes/bambam-unison.html) · [Listen to the comparison](../audio/unison-comparison.wav) · [See the controls](images/unison.png)

The kick reanimator bends a wave to create harmonics. **Unison** takes one waveform and plays it at several nearby pitches. You can also fold a sine, triangle or saw before stacking it. This is a separate instrument study. The [stereo kick](../../../prototypes/bambam-classic.html) still works as before.

## Try it

1. Press **Play** on Saw stack. Toggle **1 Voice** to hear the source on its own and **Stack** to bring back the six extra voices. The original always stays in the center.
2. Start with **Width** at zero. Set **Detune** to 4 cents for slow beating, then try 16 or 30 cents. Raise Width to move the pairs out to the sides. **Mono** lets you check that the beating still comes through a single speaker.
3. Choose **Sine choir** for five clear tones. With **Folded bass**, lower Fold to zero and listen to Side. The bass stays centered. Bring Fold back up to hear the upper harmonics spread out.
4. Choose **File** to try a recording, including a WAV from the kick instrument. It is decoded on this device. The player takes up to six seconds, averages channels to mono, removes the mean, normalizes the level and loops it at different rates. Long loops get a short edge fade. A sustained VCO or one clean cycle works best. The copies of rhythmic material will drift apart in time.

The comparison WAV plays sine, saw and folded bass. For each, the three 1.3-second sections are one source, unison at zero width, then unison in stereo. Use headphones or two speakers to hear the last change. **Save WAV** renders a fresh four-second take in 48 kHz stereo, 16-bit PCM. The export follows the patch and the 1 Voice switch. Volume and Stereo / Mono / Side only affect monitoring.

## Controls

| Control | Effect |
|---|---|
| 1, 3, 5, 7, 9 | One center plus up to four pairs. Each pair gets opposite pitch offsets. |
| Stack | Fades in the pairs while compensating the overall gain. Zero gives a single source. |
| Detune | Sets the outer offsets from zero to ±50 cents. At 16 cents the outer two voices are 32 cents apart. Inner pairs use smaller, uneven offsets. |
| Width | Scales the pan offsets from zero to full spread. Pair orientation alternates to avoid putting all the sharper voices on one side. |
| Fold | Adds harmonics to the source before copying it. Pulse and File skip this stage. |
| Keyboard | Choose the sustained note by clicking a key or using A W S E D F T G Y H U J. Z and X change octave. File plays at the source rate. |

## Signal and hardware direction

The browser shares a band-limited cycle or a mono recording between independent read heads. Each advances at the base rate multiplied by 2^(offset in cents / 1200). The live AudioWorklet and the export use the same generator. Changes in pitch and gain are smoothed. The fan shows target pan positions before bass filtering.

The center signal M includes **all** the voices. Width scales the signed difference signal S. The processor filters S after mixing and matches its 12.5 ms delay on M. The outputs are M + S and M − S. Changing Width preserves the mono sum. Changing Stack or Detune intentionally changes the sound in mono. The 240 Hz stopband keeps bass centered. A low cluster can still beat in level. For a solid kick fundamental, retain the kick's direct B oscillator and feed only its folded overtones to this processor.

[AJH Wave Swarm](https://ajhsynth.com/WaveSwarm.html) and [Doepfer A-137-2](https://www.doepfer.de/a1372.htm) are useful analog references. AJH uses LFOs to produce beating. Doepfer derives phase-shifted copies from sloping waves. For controllable cent offsets and a pulse input, the first hardware experiment should use an analog direct path and a digital bank for the extra voices. Unlike the kick's Side-only processor, this bank needs both a mono contribution and a stereo difference output. Test delay alignment before mixing with the original.

The browser reads stored audio. It does not test a continuous Eurorack input. For that prototype, try capturing successive periods of a stable VCO, crossfading updates and muting the extra voices on lost input. Compare against a continuously buffered pitch shifter for irregular sources. Check tracking under fast pitch changes, buffer transitions, noise at low input levels and latency on an actual device.

## Verification

Run `node percussion/modules/bambam/tests/check.mjs` from the repository root. Add `--write` to regenerate the audio examples and `--spice` to include the kick folder's DC study. The Unison tests resolve all nine pitch components for an 880 Hz sine at ±40 cents, check opposite stereo placement, verify a three-rate recorded input, and compare the downmix to the zero-width render. In the Folded bass preset the exported difference signal measured 98.9 dB below the center across 0–240 Hz. These are software results.
