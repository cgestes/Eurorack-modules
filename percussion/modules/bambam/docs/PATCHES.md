# BAMBAM · 184 browser patches

[Find a sound by control](../../../prototypes/bambam-widths.html#parameters) · [Stereo FX](../../../prototypes/bambam-widths.html#bank-stereo) · [Texture](../../../prototypes/bambam-widths.html#bank-texture) · [Live](../../../prototypes/bambam-widths.html#bank-live)

In the parameter map, search a control and choose **Load example**. Start Loop, then move the control. Loading replaces your edits. Each discrete choice has its own entry across all 137 controls. Continuous controls have one starting point each. Some sounds demonstrate several controls.

The test recalls the preset, moves one control and measures the difference between the two stereo renders. The difference must reach 1% of the original RMS level. This catches inactive settings, such as a ratio on an audio modulator. It measures a signal change. It cannot predict how obvious the change will be by ear.

## Stereo FX and SAG Link · 165–184

[Open Stereo](../../../prototypes/bambam-widths.html#bank-stereo), choose a sound and press **Loop**. Switch paths mid-loop. The player holds timing, source variation, Width, FX Detune and SAG amount and time steady. Only the preview gain changes to match the stereo RMS of the quietest path.

- **Mono FX** feeds the centre of each voice to the effects. The final output can still be stereo.
- **Link 0%** feeds different left and right signals to Fold and Grind. Each side controls its own SAG gain.
- **Link 72%, 84% or 100%** blends each side’s gain towards a common gain driven by the louder input. At 100% both sides move together. Fold and Grind have separate detectors.

**Load linked** recalls the linked preset at its original level. Turn E1–3 to change how much Side each voice sends into distortion. Turn E4 to sweep Link. Close all three FX Side controls and the three paths agree. [Trace Double piston through Fold](../../../prototypes/bambam-64-flow.html#169/stereoFX/stereo).

| Family | Compare a patch | Listen for |
|---|---|---|
| Frenchcore | [165 Contre jour](../../../prototypes/bambam-widths.html#compare-contre-jour) · [166 Volet](../../../prototypes/bambam-widths.html#compare-volet) · [167 Foudre](../../../prototypes/bambam-widths.html#compare-foudre) · [168 Balancier](../../../prototypes/bambam-widths.html#compare-balancier) | Listen to the bell and the offbeat arriving together in Balancier. |
| Gabber | [169 Double piston](../../../prototypes/bambam-widths.html#compare-double-piston) · [170 Pave](../../../prototypes/bambam-widths.html#compare-pave) · [171 Roulement](../../../prototypes/bambam-widths.html#compare-roulement) · [172 Barrage](../../../prototypes/bambam-widths.html#compare-barrage) | Link softens the first hit in Double piston. In Roulement it brings the front of the hit forward. |
| Brostep | [173 Gorge](../../../prototypes/bambam-widths.html#compare-gorge) · [174 Etau](../../../prototypes/bambam-widths.html#compare-etau) · [175 Radar](../../../prototypes/bambam-widths.html#compare-radar) · [176 Eventail](../../../prototypes/bambam-widths.html#compare-eventail) | Follow the vowel in Gorge, then the high scrape in Radar as the pulse moves into hard sync. |
| Industrial | [177 Laminoir](../../../prototypes/bambam-widths.html#compare-laminoir) · [178 Massue](../../../prototypes/bambam-widths.html#compare-massue) · [179 Treuil](../../../prototypes/bambam-widths.html#compare-treuil) · [180 Tenailles](../../../prototypes/bambam-widths.html#compare-tenailles) | Laminoir uses negative SAG on Grind. In Treuil the spring and the swelling bass compete for Fold. |
| Hats and rides | [181 Laiton](../../../prototypes/bambam-widths.html#compare-laiton) · [182 Loquet](../../../prototypes/bambam-widths.html#compare-loquet) · [183 Verriere](../../../prototypes/bambam-widths.html#compare-verriere) · [184 Ressort libre](../../../prototypes/bambam-widths.html#compare-ressort-libre) | Compare the sudden choke in Loquet with the glassy tail in Verriere. |

The fast SAG times here range from 20 to 400 µs. Linking can change the harmonics within a single cycle. In Double piston the first 37.5 ms drop by 2.7 dB going from independent to linked SAG. In Radar the energy above 3.5 kHz rises by 3.9 dB. Both measurements use the matched previews.

The [bank test](../tests/stereo-bank.cjs) compares the stereo waveforms at equal energy, checks the change in the mono sum and tracks four frequency bands in 15 ms windows. All 20 change when switching from mono to independent processing and again when linking SAG. These measurements describe the same patch with one routing change at a time.

## Live · 161–164

| Patch | First move | Second move |
|---|---|---|
| [161 Decollage](../../../prototypes/bambam-widths.html#decollage) | A ON drops in the kick | B FX folds the offbeat |
| [162 Suspension](../../../prototypes/bambam-widths.html#suspension) | B ON adds the bass | C FX folds the spring |
| [163 Retenue](../../../prototypes/bambam-widths.html#retenue) | C ON brings in the cymbal | A FX distorts the dry punch |
| [164 Pleine charge](../../../prototypes/bambam-widths.html?texture=1#pleine-charge) | Compare all five stages with A/B | Press Side twice on the panel and sweep SAG Link |

## Texture combinations · 141–160

Comb resonators, pitch bends, multi-hit claps/ratchets, sample-rate crush, whole-C filtering, stereo noise, variation and the six C sources (`Twin`, `Bell`, `Plate`, `Spring`, `Square 6`, `Clang FM`) combine across these five pages.

| Page | Listening order | Listen for |
|---|---|---|
| Claps & percussion | [141 Maillons](../../../prototypes/bambam-widths.html?texture=1#maillons) · [142 Beton](../../../prototypes/bambam-widths.html?texture=1#beton) · [143 Charley](../../../prototypes/bambam-widths.html?texture=1#charley) · [144 Eclipse](../../../prototypes/bambam-widths.html?texture=1#eclipse) | Stereo clap-ratchet, bent concrete tom, choked 808 hat and comb notch swell |
| Four beats | [145 Ascenseur](../../../prototypes/bambam-widths.html?texture=1#ascenseur) · [146 Sous sol](../../../prototypes/bambam-widths.html?texture=1#sous-sol) · [147 Portique](../../../prototypes/bambam-widths.html?texture=1#portique) · [148 Tunnel](../../../prototypes/bambam-widths.html?texture=1#tunnel) | Glide retriggers B. Legato holds it through both bends under combs, bends and crush. |
| Wide punches | [149 Enclume](../../../prototypes/bambam-widths.html?texture=1#enclume) · [150 Essaim](../../../prototypes/bambam-widths.html?texture=1#essaim) · [151 Butoir](../../../prototypes/bambam-widths.html?texture=1#butoir) · [152 Arc bleu](../../../prototypes/bambam-widths.html?texture=1#arc-bleu) | Bent anvil knock, notched clap burst, glass-comb rim and crushed 3-octave laser zap |
| Harmonic grit | [153 Grillage](../../../prototypes/bambam-widths.html?texture=1#grillage) · [154 Turbine](../../../prototypes/bambam-widths.html?texture=1#turbine) · [155 Lames](../../../prototypes/bambam-widths.html?texture=1#lames) · [156 Diapason](../../../prototypes/bambam-widths.html?texture=1#diapason) | Crushed stereo comb, upward turbine bend, 808 ratchet and undamped FM comb |
| Claps, pipes & grit | [157 Guillotine double](../../../prototypes/bambam-widths.html?texture=1#guillotine-double) · [158 Marteau](../../../prototypes/bambam-widths.html?texture=1#marteau) · [159 Soufflet](../../../prototypes/bambam-widths.html?texture=1#soufflet) · [160 Broyage](../../../prototypes/bambam-widths.html?texture=1#broyage) | Flammed 808 notch, bent hollow snare, wide offbeat clap and full-chain brostep |

[Trace Broyage through the stereo effects](../../../prototypes/bambam-64-flow.html#160/stereoFX/stereo). The table uses each sound’s own FX Side and SAG Link settings. Switch to Mono FX in the guide to compare the centre.


## Texture studies · 129–140

[Open Texture](../../../prototypes/bambam-widths.html?texture=1#guillotine) or [browse the Texture family](../../../prototypes/bambam-widths.html#bank-texture). The first ten sounds isolate each texture stage. The final two combine all six. Loop a sound, compare A and B, then turn individual stages on or off. The comparison keeps the patch levels, with no loudness matching.

| Feature | First patch | Second patch |
|---|---|---|
| Voice filter | [129 Guillotine](../../../prototypes/bambam-widths.html?texture=1#guillotine) · falling band-pass 808 hat | [130 Vapeur](../../../prototypes/bambam-widths.html?texture=1#vapeur) · opening pink wash |
| Comb resonator | [131 Porcelaine](../../../prototypes/bambam-widths.html?texture=1#porcelaine) · positive glass-steel pipe | [132 Ferraille](../../../prototypes/bambam-widths.html?texture=1#ferraille) · negative hollow tube |
| Bend & burst | [133 Rotor](../../../prototypes/bambam-widths.html?texture=1#rotor) · pitch-snapped FM snare/zap | [134 Torsion](../../../prototypes/bambam-widths.html?texture=1#torsion) · four-hit clap burst |
| Stereo noise | [135 Poussiere](../../../prototypes/bambam-widths.html?texture=1#poussiere) · wide white hat | [136 Embruns](../../../prototypes/bambam-widths.html?texture=1#embruns) · tuned cymbal wash |
| Crush & vary | [137 Cliquet](../../../prototypes/bambam-widths.html?texture=1#cliquet) · 12-bit crushed 808 hit | [138 Braises](../../../prototypes/bambam-widths.html?texture=1#braises) · loose varying shaker |
| All six with Stereo FX | [139 Forge froide](../../../prototypes/bambam-widths.html?texture=1&stereo=1#forge-froide) · Frenchcore | [140 Machinerie](../../../prototypes/bambam-widths.html?texture=1&stereo=1#machinerie) · brostep |

The new studies are browser-only. MIDI programs 0–127, the Teensy bank and the earlier WAV archives retain their original ordering. Slots 1–140 recall Mono FX. The two links above enable Stereo FX for comparison. Later patches can recall stereo sends directly.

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
