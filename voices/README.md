# Beyond the kick

**[Play Forge](prototypes/forge.html)**, a 54 HP virtual Eurorack voice with independent Shape A and Shape B, variable B → A phase modulation, a nine-fader mixer, live scope, five page encoders and 21 jacks. [See the panel](prototypes/media/forge-panel.png) · [Hear PM Wave](prototypes/media/forge-pm-wave.wav) · [Open the editor](prototypes/forge.html#editor) · [Panel and patch guide](FORGE.md) · [Hear four patches](prototypes/media/forge-expanded.wav) · [Six patches](prototypes/media/forge-six-patches.wav)

**[Play Chimère](prototypes/chimere.html)**, the four-way Eurorack prototype. [Panel and controls](CHIMERE.md) · [Hear all four voices on one held note](prototypes/media/chimere-orbit.wav)

[Play offline](prototypes/index.html) · [One note, four voices](prototypes/media/one-note.wav) · [Seven lines](prototypes/media/seven-lines.wav) · [Preview](prototypes/media/preview.png)

BAMBAM can already turn one trigger into punch, bass and metallic texture. Its Plus study adds unison, moving tables, Fold and Grind. What would let you **hold one note across eight kicks and make it speak**?

Start with **Dubstep → Hold F♯ → Play loop**. Press **1, 2, 3, 4** to switch sounds at the current position. **Upper** isolates what changes. **Voice** includes the sine when enabled. **Kick** isolates BAMBAM. Try **Travel** at zero, then sweep the middle slider by hand. The controls are remembered per voice until you choose another style. Choosing a style loads a fresh starting patch, including low-end routing.

[One note](prototypes/media/one-note.wav) repeats that two-bar F♯1 test at 140 BPM. The BAMBAM punch and ducked sine are identical in all four passes. Only the upper voice changes. Each pass restarts the held note.

| Start | Source | Listen for | Main compromise |
|---:|---|---|---|
| 0.00 s | **Faille** | Two detuned saws and their octaves beat through a moving notch and low-pass. Set Spread to zero to lock them. | The beating rate changes as you transpose. Try a constant Hz offset in the next study. |
| 3.43 s | **Gueule** | A 3× modulator bends the phase of the carrier. Two band-pass peaks move through the harmonics like a mouth. | High notes leave fewer harmonics under each peak. Listen for gaps when sliding up. |
| 6.86 s | **Meute** | Five detuned saws scoop into each attack. A synced oscillator sweeps above the stack. | The pitch scoop needs fresh gates. Listen again on the Frenchcore line. |
| 10.29 s | **Ferraille** | A copy of the short kick strikes two coupled delay lines. Pulse and noise sustain them. Alloy bends the second line. | Delay retuning drags the pitch. Heavy feedback blurs fast notes. |

## Where does the bass live?

- **BAMBAM** keeps its B tail. A fourth-order 125 Hz high-pass keeps much of the new voice out of that range. At 200 BPM the Classic Frenchcore tail enters after 129 ms. Try a long screech across it.
- **Voice** turns B off in the Classic patch. Its A and C layers still trigger. A sine follows the played note, ducks for the punch and comes back over 61 ms. On the DnB line the bass can glide while the kick pitch stays fixed.
- **Both** exposes clashes. The Classic tails stay at their preset pitch while the sine follows the line. An exposed beating or cancelled note here is a reason to split the outputs. The high-pass and ducking do not guarantee separation.

[Seven lines](prototypes/media/seven-lines.wav) plays two bars per scene. These are isolated playing tests with a kick as a reference. There are no break samples or backing tracks. The names describe the playing idea used for each test.

| Start | Style | BPM | Suggested voice | Test |
|---:|---|---:|---|---|
| 0.00 s | DnB | 174 | Faille | Slides through a broken kick pattern |
| 2.76 s | Dubstep | 140 | Faille | Sustained wobble, three short answers |
| 6.19 s | Brostep | 150 | Gueule | Vowel changes on syncopated gates |
| 9.39 s | Industrial | 172 | Ferraille | Each impact excites a pitched machine drone |
| 12.18 s | Frenchcore | 200 | Meute | Hook over BAMBAM’s returning bass |
| 14.58 s | Speedcore | 250 | Gueule | Sustained call against short replies |
| 16.50 s | Terrorcore | 260 | Ferraille | Slow bends over a fast kick roll |

## First instrument to try

Combine **Faille and Gueule** in one hybrid voice. Retain the same pitch, legato and sub while a playable control crosses from beating saws to a ratio-locked phase-modulated pair. Run both oscillator paths continuously, so a change of character never forces a pitch reset. A digital oscillator core could handle the ratios and detuning. Try two analog state-variable filters with voltage-controlled level and resonance. Take a notch from one for the Reese, then blend in both band-pass outputs for vowels. Put saturation and a VCA on that upper path. Keep a second VCA for the sine.

Give **Spread**, **Index** and **Mouth** independent CV inputs. Give pitch, gate and slide their own timing. A separate kick trigger can duck the sine without resetting the upper oscillator. The first bench question is whether a single sweep between the two paths still reads as one held note. The page compares the endpoints. Continuous morphing, the analog path and CV behavior remain proposals.

Patch **SUB** directly to the mixer and **UPPER** to the proposed Fracas **C In**. That replaces the rear C feed to both Fracas sends. BAMBAM can retain its dry texture. Compare Fold alone, Grind alone and a shared send with the kick. This external patch is a proposal from the BAMBAM panel notes and is outside the browser mix.

If the resonator wins, try a separate instrument with an external exciter jack. Start with BAMBAM A Out, then try C Out. Make feedback and damping playable. If the Hoover wins, prioritize octave layering, scoop time, chord intervals and a large sync control.

### Useful hardware references

- [Schlappi Three Body](https://schlappiengineering.com/products/three-body) provides a reference for free-running and ratio relationships with separate phase modulation and index controls.
- [Doepfer A-127](https://doepfer.de/a127.htm) shows how parallel, independently tuned resonant bands can articulate a rich source.
- [Intellijel Rainmaker](https://intellijel.com/shop/eurorack/cylonix-rainmaker/) is a reference for exciting a comb resonator. A tuned pair of short delay lines is enough for this listening test.

## Reproduce

The page is self-contained. The embedded Classic mono renderer comes from the sibling reanimator-bambam checkout, reanimator/index.html, Git blob bbb1d40b7e4f73bd909dbbc4bf88e58e4b7e02650844caf0af02821b5f48fc22. Frenchcore and Industrial use the Classic patch parameters at the scene tempo. In Voice mode B is disabled. Hits are placed at the indicated gates with short fades for early retriggers. The study has its own gain staging, single-channel output and soft peak guard. The Ferraille exciter always uses the A+C tap, including when monitoring the voice alone.

The new sources run at 48 kHz. Nonlinear stages can alias, especially on high notes. The page pre-renders two bars, then crossfades buffers at the current position. Control latency depends on the browser. The spectrum uses a 2,048-sample Hann window. The lower rows mark programmed gates and kick triggers. WAV saves the current monitor before Level. The two-bar patterns are original sound tests.

From this checkout, run these with Node. The optional meter uses FFmpeg. The browser check needs Playwright available to Node and installed Chrome.

```sh
node voices/prototypes/tests/check.mjs
node voices/prototypes/tests/check.mjs --bambam ../reanimator-bambam/reanimator/index.html --meter --write
node voices/prototypes/tests/browser.cjs --write
```

Omit `--write` to leave the audio and preview files alone. The tests measured −22.0 LUFS for the isolated upper part of each of the 28 starting lines using fixed comparison gains. Holding a note or moving a slider can change that level. The highest true peak across 84 starting mixes was −1.5 dBTP. The one-note and seven-line files measured −18.9 and −17.8 LUFS respectively. Chrome checks Web Audio buffers, playback position and signal at a browser analyser with speaker output disabled. Listening on hardware remains open.
