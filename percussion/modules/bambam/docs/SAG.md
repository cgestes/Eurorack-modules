# BAMBAM+ · SAG

[Play the kick](../../../prototypes/bambam-plus.html#sag) · [Try the rack](../../../prototypes/bambam-fracas.html#sag) · [A/B recording](../audio/SAG-AB.wav) · [Control layout](images/sag.png)

Start with **27 · Sag kick** and press **Loop**. Tap **SAG on** to compare the same hit at zero, then tap **SAG off** to restore the previous amount. Raise Time from 3.2 ms to 120 ms and listen to how the distortion falls away. The button changes Amount between zero and its last setting. There are two parameters.

- **Amount** goes from −300% to +300%. Positive values keep the tail driving the clipper as the hit decays. Negative values choke the tail once its envelope falls below a quarter of its own peak. Zero bypasses both followers.
- **Time** sets how quickly the envelope follows a falling level, from 20 µs to 2 s on a logarithmic scale. Short times give fast sustain or a tight choke. Near the bottom the follower tracks individual cycles. Double-click Time to return to 120 ms, or Amount to return to zero.

On the rack, press **Play twice**. The first two encoders control SAG and Time. The remaining three keep the A, B and C dry trims in reach. Hold a silver encoder, release it and press 1–4 to assign its parameter to a performance pot. The 24 HP comparison opens this page for SAG examples. The 28 HP rack has dedicated pots.

## Listening guide

Each pair in the 48 kHz stereo WAV plays four hits at zero and four with the indicated setting. The louder group in each pair was trimmed to match stereo RMS. The live players keep the original gain.

| Demo | SAG | Time | Off → on | Listen for |
|---|---:|---:|---:|---|
| [27 · Sag kick](../../../prototypes/bambam-plus.html#sag) | +160% | 3.2 ms | 0.00 → 1.35 s | More sustained harmonics over the clean 49 Hz bass on the Fonderie path. |
| [28 · Sag iron](../../../prototypes/bambam-plus.html#sag-iron) | +300% | 46.1 ms | 3.00 → 4.55 s | A slower rise on Industrial. Amount and Time come from the Djembe Frenchcore preset in Tabasseur. |
| [29 · Sag scrap](../../../prototypes/bambam-plus.html#sag-scrap) | +160% | 14 ms | 6.39 → 8.16 s | Both Classic processors sustain the metal decay. |
| [30 · Sag zaag](../../../prototypes/bambam-plus.html#sag-zaag) | +110% | 4 ms | 10.23 → 11.88 s | The upper band of Split Grind keeps folding as B falls away. |
| [31 · Sag choke](../../../prototypes/bambam-plus.html#sag-choke) | −100% | 13 ms | 13.83 → 15.63 s | Split Grind closes on the cymbal tail. The dry cymbal continues. |
| [32 · Sag chain](../../../prototypes/bambam-plus.html#sag-chain) | +160% | 10 ms | 17.72 → 19.27 s | Fonderie and Split Grind follow different layer combinations. |

## Default route

    A / B / C  ┬─ direct and B sub ────────────────────┐
               ├─ fold or ramp → SAG F → drive → HP ──┼─ mix
               └─ Grind send   → SAG G → Grind → HP ──┘

One pair of settings drives two independent detectors. A peak in F cannot pump G. Within each bus, its own sends interact. With both sends off, SAG has nothing to process. Bypassing the returns leaves the dry signal and its stereo image unchanged. The existing mono bass protection stays in place. SAG can sustain a fading signal for as long as it exists. It cannot extend the trigger window or bring back a silent input.

This follows Eurozic revision d2d40c47ae, in src/base/sag.hpp, src/drive/drive.hpp and src/fx/params.hpp. Each detector tracks the current absolute amplitude and a held peak. New peaks update both immediately, keeping gain at unity on a fresh loud attack. The peak stands for the default 2 seconds and then releases over 2 seconds. Positive SAG uses the bounded peak-to-envelope ratio. Negative SAG uses Tabasseur's squared gate. Ghost and Weight stay out of the path.

## Fracas switches and pots

[Play demo 33](../../../prototypes/bambam-fracas.html#sag-bite) · [See the plate](../panels/sag-pots.png) · [Hear all three positions](../audio/SAG-three-way.wav)

Open **33 · Industrial · Bite only** and press **Loop**. Tap any of the three labels next to the bottom lever. Click the lever or press Space to cycle. Use the up and down arrow keys to step through adjacent positions.

| SAG position | Fonderie | Classic |
|---|---|---|
| Up · Pre Fold | SAG changes the signal crossing the ramp thresholds. | SAG changes which fold points the input crosses. |
| Center · Post Fold | The entire ramp passes through SAG before Bite and Heat. | The entire folded signal passes through SAG before Focus and Drive. |
| Down · Band | Only the Bite boost passes through SAG. Turn Heat up to hear it. | Only the Focus boost passes through SAG. |

Center preserves the previous default. In the bottom position the folded body retains its natural decay. The emphasized band rejoins it before clipping. On a physical plate the bottom label can read **BAND**. The browser spells out **Bite only** or **Focus only** for the selected circuit.

The [stereo comparison](../audio/SAG-three-way.wav) plays four hits at each setting, matched for RMS. Both circuits use the same physical pot positions. Fonderie starts at 0.00, 1.60 and 3.19 seconds. Classic starts at 5.09, 6.68 and 8.28 seconds. Both go from up to center to down.

For both returns together, select **32 · Sag chain**. B goes to Fold, A and C go to Grind. The top switch selects Classic or Fonderie. The middle switch selects Classic or Split Grind. Both switches keep every pot at its current angle. [See the paired controls](CIRCUITS.md). The SAG lever moves the detector on F only. G keeps its own SAG ahead of Grind in every position. Dry layers and the clean B sub bypass both detectors.

The upper **SAG** pot has a center detent at zero. Turn left to shorten the tail or right to keep the drive working longer. **Time** below it sets the response from 20 µs to 2 s. Double-click either pot to reset it. The two settings follow you across encoder pages. Press **Fracas · 28 HP** to compare the original 24 HP plate. Its three switches appear in the browser controls above the rack.

I’d put SAG **after Fold and before Bite and Heat**. Fold, Slope and Motion still respond to the natural attack and decay. SAG then sets how hard that changing waveform hits the drive. The alternative raises or gates the signal crossing the fold thresholds, so it also changes the pattern of folds. On G, keep SAG **before** the rectifier or band split. Both bands follow the same envelope. Give each return its own detector so a hot kick on one cannot hold the other up.

The live rack keeps the real gain difference. The [placement recording](../audio/SAG-placement.wav) plays four hits per position with the effect returns isolated and matched for RMS. Each pair starts in the proposed position.

| Sound | After Fold | Before Fold | Change in untrimmed wet RMS when moved before Fold |
|---|---:|---:|---:|
| 27 · Sag kick | 0.00 s | 1.43 s | −8.27 dB |
| 28 · Sag iron | 3.16 s | 4.79 s | −3.31 dB |
| 29 · Sag scrap | 6.71 s | 8.56 s | −1.64 dB |

The 28 HP Fracas adds 20.32 mm down the middle. Its two 11 mm caps have 9.67 mm of horizontal edge clearance and 11 mm between them vertically. The rack totals 82 HP with Scope or 68 HP with Compact. Use **Print 1:1** in this view to check grip with real caps and cables. The published 24 HP fit sheet remains unchanged.

For a hybrid build, prototype two separate gain cells in the analog paths with audio-rate envelope detection. A 10 kHz control scan has a 100 µs interval, too slow for the 20 µs setting. The [A0 control plan](../../../shared/bambam/A0/Controller.csv) uses seven of Fracas’s eight MCP3208 inputs. Scanning both pots brings that to nine, so reserve another ADC input. For the routing control, a maintained center-off toggle could send two logic inputs to the controller. Neither contact closed would select Post Fold. This is a proposal for hardware. The A0 schematics are unchanged.

## SAG on Bite alone

The regular **Post Fold** position already sends the whole folded signal through SAG before Bite and Heat. The [Bite listening test](../audio/SAG-Bite.wav) moves that detector onto just the bandpass signal feeding the pre-clip boost. The main folded signal keeps its original decay. The two paths still meet at the same clipper, so the change can affect frequencies outside the selected band. At zero Heat the boost disappears and this version of SAG does nothing.

Each pair plays four hits of each version, matched for RMS. Only the F return is audible. All three use +160% SAG, with 3.2 ms on Sag kick and 10 ms on the others.

| Sound | Entire signal | Bite only | Bite and Heat | Change in band level relative to lows |
|---|---:|---:|---|---:|
| Sag kick | 0.00 s | 1.40 s | 770 Hz, 2 dB | −2.11 dB |
| Industrial | 3.10 s | 4.70 s | 900 Hz, 18 dB | +4.03 dB |
| Talk box | 6.59 s | 8.50 s | 590 Hz, 14 dB | +0.69 dB |

Demo 33 recalls the Industrial setting from this recording. The editor and the rack use the same DSP. From `percussion/modules/bambam`, run `node tests/check-bite.cjs --write` to recreate both the stereo and isolated comparisons. The measurement compares RMS through a Q=2 bandpass centered at Bite with RMS through two cascaded 300 Hz low-pass filters.

## Does it match Tabasseur?

**The SAG calculation agrees closely on a fresh hit. The full sound differs.** The [comparison recording](../audio/SAG-review.wav) uses the same BAMBAM source for both processors. It isolates the effect return at 48 kHz. These are software renders, without the rest of the kit or the hardware.

| Test | BAMBAM | Eurozic comparison | What changes |
|---|---:|---:|---|
| Peak memory · 27 | 0.00 s | 2.93 s | The same three-hit excerpt repeats three times. Listen to the quieter third hit. Both paths use the same Bite and Heat after SAG. Levels match on hit one. |
| Drive · 28 | 6.16 s | 8.13 s | Five hits each, RMS matched. Compare Fonderie with the Fuzz Face settings of the Djembe Frenchcore fill. |

- **History.** BAMBAM resets at a new trigger. Tabasseur’s enabled drive retains its detector state. At 200 BPM, applying a quarter-level third input to SAG after two full hits made the third processed return **10.23 dB louder** with the continuous detector. The equal-level second hit changed by 0.25 dB. The measurement uses the same 2 s hold and 192 kHz detector rate for both. Keeping the reset preserves BAMBAM’s quiet accents.
- **Rate.** Tabasseur runs the detector at its engine rate, before the drive’s internal oversampling. The VCV engine defaults to 1× and can run at 2× or 4×. BAMBAM runs the followers at 4×. At matched 192 kHz, the signal-to-error ratio at the output of SAG exceeded 117 dB for all eight active sends across demos 27–32. Sampling every fourth input for a 48 kHz detector gave 28–66 dB at common sample instants. This tests the detector only.
- **Drive.** Demo 28 borrows +300% and 46.091 ms. The fill uses a 7.377 s hold and Fuzz Face at +3.50 dB with −0.523 bias. BAMBAM uses a 2 s hold and Fonderie with 2 dB Heat. The hold difference has no effect on a fresh hit shorter than two seconds. The drive comparison runs both at the same input rate and omits the kit’s later effects.

From `percussion/modules/bambam`, run `node tests/review-sag.cjs /path/to/eurozic --write` with a C++20 compiler. The test instruments a temporary copy of Eurozic’s drive header, taps the input to the shaper in `zic::drivePair` and reads the Djembe Frenchcore preset from the supplied checkout. It writes the two comparison WAVs to `audio/`.

## Teensy bench and checks

Tap **FX**, then **Page** once for SAG. Tap **Position** to cycle Pre, Post and Bite or Focus. The encoder steps through positions. Both return levels are on FX. MIDI CC 92 sets the percentage with 64 at zero. CC 93 sweeps Time. CC 94 selects Pre at 0–42, Post at 43–85 or the band at 86–127. Serial commands include `demo 33`, `loop`, `sagRoute 0` (Pre), `sagRoute 1` (Post), `sagRoute 2` (band), `sag 160`, `sagUs 3200`, `sagms 120` and `sag 0`. Use one command per line. Edits take effect at the next hit.

The panel and USB builds compiled. Host checks covered 80 patches, the stress patch, 13 circuit examples and 12 switch combinations at 44.1 and 48 kHz. A separate comparison ran the isolated follower against Eurozic at matched rates over 120 cases. The lowest signal-to-error ratio was 89.7 dB. The 80 factory WAVs and the first six circuit examples were byte-identical with SAG at zero. The reel comes from the editor. The board was disconnected, so this build still needs a hardware timing run.

From `percussion/modules/bambam`, run `node tests/check-circuits.cjs --browser --write` for the DSP checks, Chrome controls, screenshot and reel. Run `make -C firmware check sanitize panel firmware` for native checks and builds.
