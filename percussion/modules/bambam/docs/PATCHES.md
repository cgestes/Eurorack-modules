# BAMBAM · 140 browser patches

## Texture studies · 129–140

[Open Texture](../../../prototypes/bambam-widths.html?texture=1#guillotine) or [browse the Texture family](../../../prototypes/bambam-widths.html#bank-texture). The first ten sounds each use one new feature. The final two combine all five. Loop a sound, compare A and B, then turn individual stages on or off. The comparison keeps the patch levels, with no loudness matching.

| Feature | First patch | Second patch |
|---|---|---|
| Noise filter | [129 Guillotine](../../../prototypes/bambam-widths.html?texture=1#guillotine) · falling band-pass hat | [130 Vapeur](../../../prototypes/bambam-widths.html?texture=1#vapeur) · opening pink wash |
| Material | [131 Porcelaine](../../../prototypes/bambam-widths.html?texture=1#porcelaine) · glass rim | [132 Ferraille](../../../prototypes/bambam-widths.html?texture=1#ferraille) · loose scrap |
| Cross-modulation | [133 Rotor](../../../prototypes/bambam-widths.html?texture=1#rotor) · ring modulation by B | [134 Torsion](../../../prototypes/bambam-widths.html?texture=1#torsion) · FM tracking A |
| Stereo noise | [135 Poussiere](../../../prototypes/bambam-widths.html?texture=1#poussiere) · white hat | [136 Embruns](../../../prototypes/bambam-widths.html?texture=1#embruns) · tuned wash |
| Variation | [137 Cliquet](../../../prototypes/bambam-widths.html?texture=1#cliquet) · metallic ratchet | [138 Braises](../../../prototypes/bambam-widths.html?texture=1#braises) · loose shaker |
| All five with Stereo FX | [139 Forge froide](../../../prototypes/bambam-widths.html?texture=1&stereo=1#forge-froide) · Frenchcore | [140 Machinerie](../../../prototypes/bambam-widths.html?texture=1&stereo=1#machinerie) · brostep |

The new studies are browser-only. MIDI programs 0–127, the Teensy bank and the earlier WAV archives retain their original ordering. Factory recall selects Mono FX. The last two links enable Stereo FX for the comparison.

## Hard bank · 81–128

[Open the library](../../../prototypes/bambam-widths.html#library) · [Download the player and 48 new stereo WAVs](../downloads/BAMBAM-48.zip)

The 64 HP instrument keeps the original 80 slots. The three new groups recall their own circuit positions, voice tools, Sub Level, SAG and stereo settings. Press **Browse**, select a family and tap a sound. Press **Loop** to compare patches at their own speeds. Press **Load patch** to edit the one you hear.

| Bank | Browser numbers | MIDI programs | Start here |
|---|---|---|---|
| [Frenchcore](../../../prototypes/bambam-widths.html#bank-frenchcore) | 81–96 | 80–95 | [Contretemps](../../../prototypes/bambam-widths.html#contretemps) puts B exactly halfway between kicks. [Ressac](../../../prototypes/bambam-widths.html#ressac) scans pitched Brown Noise over a steady sine. Try [Coup de rein](../../../prototypes/bambam-widths.html#coup-de-rein) with the sub down. |
| [Gabber](../../../prototypes/bambam-widths.html#bank-gabber) | 97–112 | 96–111 | [Warehouse 92](../../../prototypes/bambam-widths.html#warehouse-92) overlaps two sines into one clipper. Compare [Gietijzer](../../../prototypes/bambam-widths.html#gietijzer) for a low industrial wash and [Hakblok](../../../prototypes/bambam-widths.html#hakblok) for a gated hit. |
| [Brostep](../../../prototypes/bambam-widths.html#bank-brostep) | 113–128 | 112–127 | [Jawbreaker](../../../prototypes/bambam-widths.html#jawbreaker) uses moving formants. [Black ice](../../../prototypes/bambam-widths.html#black-ice) has a nine-voice tail. [Rim cannon](../../../prototypes/bambam-widths.html#rim-cannon) is a backbeat. The filter also finds the earlier brostep patches. |

Two new sounds carry **LIMIT**. Air quotes can make one vowel transition per trigger. Error rate needs an external trigger pattern for rapid repeats. For a dub response, send C OUT from Afterimage to an external delay.

The previews alternate two hits each of the first and third sounds on every page, retaining the level differences between sounds. The WAVs are 48 kHz, stereo, 16-bit. Run `node percussion/modules/bambam/tests/hard-bank.mjs tmp/bambam-audio` from the repository root to regenerate them and the listening order.

## Earlier 60 one-shots in BAMBAM+

[Browse the editor](../../../prototypes/bambam-plus.html#library) · [Browse Core + Fracas](../../../prototypes/bambam-fracas.html#library) · [Hear the approximations](../../../prototypes/bambam-plus.html#limits)

Tap a patch to preview it. Press **Loop** to keep auditioning as you move through a bank. Close the library to return to your edit. **Load patch** replaces the current settings with the factory sound. On the panel it also reconnects Fracas and selects stereo. In the editor it clears external B audio and selects stereo. The arrows beside Browse step through factory patches directly.

**LIMIT** marks a sound where part of the target is missing. Each marked patch still plays. The label describes the missing behavior even if the approximation works for a particular track. These are sound design studies in the current software instrument. No external samples are required.

## Try these comparisons

- **[Closed and open hats](../../../prototypes/bambam-plus.html#hats).** Start with Pinprick for a short noise tick, then Tin teeth for the pitched plate. Raise Stack on Loose rivet, then return to a single voice. Seed pod uses noise alone, so Widen works where Stack has nothing to spread.
- **[Ride to crash](../../../prototypes/bambam-plus.html#cymbals).** Bell point has a pitched center. Bow tap adds inharmonic partials. Fishscale has a much brighter, noisier attack. Big crash shows where a single short envelope runs out. In Backsplash, turn B down to hear the delayed splash without the imitation swell.
- **[Drums](../../../prototypes/bambam-plus.html#drums).** Compare Half time with Rust snare for a direct body versus a folded one. Compare Half shell and Kiln for the space left after the kick. Chain mill puts A and C through one clipper. Listen for changes to A as C enters.
- **[Dubstep](../../../prototypes/bambam-plus.html#dubstep).** Play Pressure before One wob to establish the fundamental. Compare One wob, Two knocks and Triplet wob. The first is a returning morph. The second uses separate A and B onsets. The third exposes the missing repeat cycle. For a sustained bass texture compare Twin motor and Foghorn.
- **[Brostep](../../../prototypes/bambam-plus.html#brostep).** Try Jaw drop with Focus near 450 Hz and 900 Hz. Shorten Scan Time on Yoi. Turn A down on Gargle to hear its effect on the shared folder. Then compare Scrambler and Bit rot with their moving pitched brown noise. Compare Laser zip and Up laser to distinguish rising brightness from rising pitch.

## Patch map

Numbers match the library, WAV filenames and settings manifest. An asterisk marks a target the current engine only approximates.

| Numbers | Bank | Four variations in playback order |
|---|---|---|
| 21–24 | Closed hats | Pinprick · Tin teeth · Paper cut · Pedal shut* |
| 25–28 | Open hats | Air gap · Rust veil · Seed pod · Loose rivet |
| 29–32 | Rides & bells | Bell point · Bow tap · Rivet ride* · Rail bell |
| 33–36 | Crash & splash | Fishscale · China bite · Big crash* · Backsplash* |
| 37–40 | Snare & clap | Half time · Carbon rim · Two palms* · Rust snare |
| 41–44 | Toms & metal | Floor skin · Log drum · Brake shoe · Springbox |
| 45–48 | Hard kicks | Half shell · Chain mill · Zaag bite · Kiln |
| 49–52 | Deep sub | Pressure · Skank · Low current · Dub tail* |
| 53–56 | Wobbles | One wob · Rubber lip · Two knocks · Triplet wob* |
| 57–60 | Vocal growls | Jaw drop · Yoi · Gargle · Talk box* |
| 61–64 | Riddim stabs | Square jab · Donk · Off grid · Comb stab* |
| 65–68 | FM & robots | Servo · Arc welder · Scrambler · Ratio dive* |
| 69–72 | Reese | Twin motor · Foghorn · Split reed · Long slide* |
| 73–76 | Screeches | Laser zip · Sawblade · Alarm · Up laser* |
| 77–80 | Bass FX | Dust gate · Hydraulic · Bit rot* · Tape stop* |

## What the missing sounds tell us about the module

| Try | What plays | What the original idea would require |
|---|---|---|
| [Pedal shut](../../../prototypes/bambam-plus.html#pedal-shut) | A foot click | A choke relationship between separately triggered open and closed hats |
| [Rivet ride](../../../prototypes/bambam-plus.html#rivet-ride) | Spring and noise with a common tail | Independent decay for the metal and the rattling chain |
| [Big crash](../../../prototypes/bambam-plus.html#big-crash) | A crash attack | Sustained, overlapping modal decays beyond C's 300 ms limit and the end of one beat |
| [Backsplash](../../../prototypes/bambam-plus.html#backsplash) | Rising pitched grit, then a splash | Variable attack or reversal on C noise |
| [Two palms](../../../prototypes/bambam-plus.html#two-palms) | Two close slaps | A sequence of noise bursts within one trigger |
| [Dub tail](../../../prototypes/bambam-plus.html#dub-tail) | A second, quieter timbre | Filtered feedback delay derived from the first hit |
| [Triplet wob](../../../prototypes/bambam-plus.html#triplet-wob) | One opening, then a moving tail | Tempo-locked repeat with adjustable subdivision and phase |
| [Talk box](../../../prototypes/bambam-plus.html#talk-box) | A vowel morph and two static peaks | Independently swept formants that stay put when the note changes |
| [Comb stab](../../../prototypes/bambam-plus.html#comb-stab) | Narrow resonance and a spring | A tunable short delay with feedback for evenly spaced peaks and notches |
| [Ratio dive](../../../prototypes/bambam-plus.html#ratio-dive) | A descending fixed FM waveform | A live operator pair with independent frequency ratio and modulation index |
| [Long slide](../../../prototypes/bambam-plus.html#long-slide) | A pitch fall into a second stack | Continuous oscillator phase and legato pitch changes across triggers |
| [Up laser](../../../prototypes/bambam-plus.html#up-laser) | Rising spectral brightness | A signed pitch envelope for an upward sweep |
| [Bit rot](../../../prototypes/bambam-plus.html#bit-rot) | Folded and clipped grain | Sample-rate reduction and quantization |
| [Tape stop](../../../prototypes/bambam-plus.html#tape-stop) | Pitch and brightness fall together | Variable-speed playback of the entire mixed hit |

**First experiment for a hardware revision.** Give the Scan page a beat-synced Cycle mode with a count, phase reset and one assignable destination. Test B Position first, then Fold Motion and Focus. That would make Triplet wob possible without consuming A as an extra onset. For cymbals, start with a separate C noise envelope and allow its tail to outlive the beat. Choking also needs a second articulation event. These options remain proposals.

## Files and verification

In the downloadable pack, open either HTML file offline. The WAV folder contains the 60 factory hits at their programmed levels, in 48 kHz stereo 16-bit PCM. The audition reel plays each sound twice in order, preserving the initial silence on delayed hits. The settings file contains each full patch and its limitation, if any. The optional meter report measures five repetitions at the patch tempo. Short hats naturally have lower integrated loudness than sustained basses. Start with the monitor turned down.

From the repository root, run the following to verify the shared renderer and regenerate the bundle. The full command uses Node, FFmpeg and zip. Omit both flags on the second command for a dependency-free audio check. The Chrome test requires Playwright.

```sh
node percussion/modules/bambam/panels/embed.mjs --check
node percussion/modules/bambam/tests/check-library.mjs --meter --write
node percussion/modules/bambam/tests/check-plus.mjs
node percussion/modules/bambam/panels/check.cjs
```

The audio check verifies 60 distinct hits, expected layer activity, exact recovery of the quantized Mid from the stereo channels and low-frequency leakage. Its leakage reference is total Mid energy because many hats contain almost no bass. It differs from the bass-only reference used for the earlier kick banks. These measurements do not establish perceptual realism or physical module performance.
