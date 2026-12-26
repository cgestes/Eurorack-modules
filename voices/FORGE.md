# Forge

[Play the standalone module](prototypes/forge.html) · [Hear four sounds](forge-expanded.wav) · [Mixer and controls](forge-expanded.png) · [Full page](forge.png) · [Original six patches](forge-six-patches.wav) · [Chimère](prototypes/chimere.html)

Press **Play loop** to hear **Sidebands · Crosscut** with its matching modulation. Switch on **Follow module selection** for complete patches. Leave it off to keep your current CV connections as you change sounds.

## Try the mixer

Tap the **Osc** trace. Pull **OSC A** and **OSC B** down to zero, leaving **A × B** up. The oscillators still run and multiply. Sweep **C → B**, then **C Ratio** to move the sidebands. Lower **A × B** to zero and the oscillator tap goes silent. C has no direct audio path.

All nine faders have meters and accept CV. Drag vertically, use the arrows for small steps or tap a value to enter a percentage. Right-click a fader or choose **Patch CV** from its value dialog. The dot shows the modulated value. Double-click restores the setting from the loaded module.

| Fader | Signal |
|---|---|
| OSC A, OSC B | Direct oscillator levels. Turning B down preserves its modulation of A. **Mute B** also removes B → A and the product. |
| A × B | The ring product of the two oscillators before their faders. **Ring Mix → Add** sums all three channels independently. **Fade** reduces direct A and B as the product rises. **Osc Bus** scales all three together after the Osc tap. |
| Noise, Strike, Ext In | Three independent signals enter the same path as the oscillator bus. A BAMBAM tap can supply Strike while another sound enters through Ext In. |
| Sub | The clean sine runs alongside the upper path. The kick can duck it. |
| R1, R2 | Two independently adjustable delay returns. **Wet** blends their sum with the dry excitation. With Wet at zero both returns are inaudible. Their feedback memories keep running until they decay or receive Choke. |

**Direct kick** in the rack mixer defaults to 85%. Lowering it to zero leaves the Strike tap, external input, kick CV and sub ducking intact. The direct level stays put when you load a sound. **Level** controls listening volume after the WAV export point.

## Four starting points

The [10.67-second reel](forge-expanded.wav) is a direct render of the Voice monitor with matching modulation, Punch as the backing selection and EXT IN disconnected. Voice leaves out the direct kick. Strike can still excite the delays and the sub can still duck. Each example uses its own two-bar pattern.

| Start | Module | Pattern | Try this |
|---:|---|---|---|
| 0.00 s | Fracture · Alloy | DnB | Hold the note. Sweep Colour and take Length from Gate down to a short burst. Lower R1 and R2 in turn to hear each resonator alone. |
| 2.76 s | Throat · C to B | Brostep | Lower C → B to zero, then try C Ratio at 1.50× and 2.01×. Sweep Self PM gently. |
| 5.96 s | Rivet · Twin steel | Industrial | Hit Choke now between two strikes. Set Choke to Steps for precise gaps, then switch R1 Sign and listen to which pitches survive. |
| 8.75 s | Shear · Reset | Speedcore | Compare Reset with Free. Set the gate jack to sixteenths and move Bend Time from 5 to 300 ms. |

## One shared instrument

One signal path serves all 12 factory sounds. Older 22- and 38-control slots load into the same panel. A starts at full level for these slots. Patches using the old ring crossfade recall Fade. The old resonator balance becomes two complementary fader values with opposite CV depths. You can then change either return freely.

```text
 C sine → phase of B → phase of A ← Self PM from previous upper sample

 A, B, A × B → mixer → gate × Osc Bus ───────┐
 coloured noise → gate × decay × Noise ──────┤
 BAMBAM tap or short noise burst × Strike ───┼→ EXCITATION
 external jack × Ext Level ──────────────────┘

 EXCITATION ┬→ R1 (signed feedback) → R1 fader ─┐
            ├→ R2 (signed feedback) → R2 fader ─┴→ sum ─┐
            └→ dry signal ──────────────────────────────┴→ Wet

 Wet → two EQ bands → Drive → HP → UPPER ─────┐
 pitch → clean sine → gate × Sub → duck → SUB ┴→ MIX

 selected voice paths ─┐
 BAMBAM × Direct kick ─┴→ Rack mixer
```

- **Noise** has independent level, band centre and decay. Length reaches sustained noise at Gate. The existing Strike noise is a separate short burst with a 9 ms decay constant. Noise and a BAMBAM strike can play together.
- **C Ratio** tunes a sine relative to A from 0.25× to 8×. **C → B** sets the phase modulation depth up to 5 radians. Each unison copy has its own C. You can hear its effect through OSC B, PM Index or the A × B product.
- **Self PM** uses the bounded, filtered upper signal from the previous audio sample, before Upper trim. Phase Reset restarts the upper oscillators at gate onsets with a short transition. The sine sub keeps running. Bend Time affects the upper pitch envelope.
- **Ring Tune** sets R1. **R1 Sign** sets the feedback sign while Regen sets its magnitude. R2 is tuned up to ±1,200 cents from R1 with its own signed regeneration. Both use Damp.
- **EQ Link** ties the gains to Bands. In Split, the original knob reads Low Gain and High Gain is independent. Turning High Gain selects Split. The EQ display shows the two filters before level compensation.

## Audio and choke jacks

The direct BAMBAM kick, the Strike tap and EXT IN have separate routes. To process an external signal alone, choose Init with matching modulation, select **Upper**, take Osc Bus to zero, then connect EXT IN. The upper monitor leaves the sub and direct kick out of the mix. Raise Wet for the tuned returns. For a dry kick plus a processed copy, select Punch in the rack mixer and Kick · Punch at EXT IN. Leave Strike at zero to avoid adding a second kick send.

| Jack | Behaviour |
|---|---|
| EXT IN | Select the BAMBAM punch, full kick, a test saw near 110 Hz, a local audio file or live input. The source enters before both resonators, EQ and drive. Ext Level belongs to the module. |
| Load file | Audio is decoded locally to mono at 48 kHz. Short clips repeat. Playback starts from the beginning every two bars. The page keeps up to the first six seconds of audio in memory. |
| Live input | Use headphones to prevent acoustic feedback. Choose Live input, then Connect to request the browser's audio input. Stop or Disconnect releases the stream. Record 2 bars captures the live monitor from the moment you press it. Device access depends on browser permissions. |
| Choke | Choke now clears both delay memories with a 1 ms transition. Trigger from the kick, note gates or an editable lane of 32 steps. Fresh excitation can immediately start another tail. Dry excitation, sub and direct kick continue. |

EXT IN and Choke are shared rack connections. Neither the file nor the live stream is saved in A–D. Choke steps belong to the pattern. Offline WAV renders include programmed chokes and the selected local audio source. Manual taps during playback are transient.

## Sound design controls

| Part | Why it earns space | How to test it |
|---|---|---|
| A and B | A carries the note. B adds a beating tone, bends A’s phase, or does both. B’s audible level and PM amount must be independent. | Load Growl. Set OSC B to zero. Then mute B below the first trace. The second action removes phase modulation too. |
| Unison | One, three or five copies of the same pair add detuned thickness. All share one gate, ratio, pitch envelope and processing path. | Load Hoover. Reduce Unison to 1 and switch Sync off separately. |
| Strike and tuned feedback | This is the second way to excite the same path. A short external signal can leave a pitched tail even with the oscillators silent. | Load Metal. Set Osc Bus to zero. Switch BAMBAM Off, leaving its strike tap connected. Compare Regen at 97% and zero. |
| Two EQ bands | Below zero, Bands cuts two notches. Above zero, the same frequencies emphasize two clusters of harmonics. Focus moves their geometric center and Gap separates them in semitones. | Hold a note and move Bands slowly through zero. The display plots the two filters before compensation. Reduce Upper trim if boost raises the level too much. |
| Separate sine | Preserve the bass note while detuning, bending, ringing and driving the upper path. | Solo Sub, change PM, Sync, Wet and Drive, then go back to Voice. |
| Another full synth voice | Worth adding if the lead and bass must play independent notes or gates, or if two overlapping releases need different filters. | This panel intentionally shares pitch and articulation. It cannot play two independent lines. |

## Separate the module from its inputs

Use the three menus independently by default. Try **Module → Metal**, **Modulation → Growl** and **Sequencer → DnB**. Change only Module to hear how different instrument settings respond to exactly the same inputs.

| Selection | What it changes |
|---|---|
| Module | All 41 panel settings, upper trim and the six mutes or bypasses |
| Modulation | CV sources and signed depths, LFO cycle and the strike input source |
| Sequencer | Notes, gates, slides, tempo, root, upper pitch register, kick hits, choke steps and kick voice for this two-bar pattern |

**Follow module selection** immediately recalls the matching modulation and does the same on subsequent module loads. Selecting a different modulation turns Follow off. Hold, root-only pitch, gate overrides, backing mix and monitor stay shared. **Store** and a letter save the module and modulation in local browser storage when available. Tap the letter for both or select that slot in either menu to recall just one part.

The [input display](forge-inputs.png) plots a fresh pass of the actual input signals. The playhead, gate, pitch and percentages follow the live audio engine while playing. Pitch is the incoming note before Tune, Bend and upper pitch transposition. It holds its last value through a rest. Gate shows which portions sound. Strike shows the source waveform before its level control. Sub duck shows attenuation from the kick. Each connected CV shows its destination, source, signed depth and current offset as a percentage of the control range. Curves are scaled individually. Hold sustains the root, so a note decay can die away after its first pass.

- Tap **1V/OCT** or **Edit notes** to add, move, shorten or delete notes and set glide in milliseconds. There are 32 sixteenths. Adding a note inside an earlier one shortens the earlier note.
- Tap kick steps to toggle BAMBAM hits. Tap a CV lane or the matching modulation row to set a source and type a signed depth. Use **+ CV** for a new destination.
- Pattern edits restart playback at bar one and stay with the pattern while the page is open. **Restore pattern** returns that sequence to its starting values. A–D exclude pattern edits.
- **Inputs first** moves the lanes above the panel on larger displays. Swipe the lanes horizontally on narrow screens.

## Rebuild an exact sound

Start on Reese with its matching modulation. Open [Compare](forge-compare.png), select Growl and choose the module, modulation or both. The target leaves playback alone. Change settings manually or tap a green target value to copy one setting at a time. The difference count updates as you edit.

Matching the knobs alone leaves the following differences.

| Setting | Reese | Growl |
|---|---|---|
| Upper trim | +6.5 dB | −8 dB |
| PM Index CV | Off | Note decay +22% |
| Focus CV | Sine LFO +28% | Sine LFO +18% |
| Gap CV | Triangle LFO −12% | Sine LFO −29% |

A disconnected route can retain a depth for its next connection. Compare includes that stored value. Both examples use a half-bar LFO cycle and Punch as the strike source. Stop and play again to reset oscillator phase and feedback history. WAV export starts a fresh render each time.

## Three experiments without changing patch

For these starting points, enable **Follow module selection**.

1. **Get from a Reese to a growl.** Load Reese and press Hold. Lower Upper trim to −6 dB for headroom. Set Unison to 1, OSC B to zero and B Fine to zero. Set B Ratio to 3×, Shape to 20% and PM Index near 4 radians. Take Bands from a cut to +16 dB, then turn up Q. The previous modulation remains connected to Focus and Gap.
2. **Turn it into a siren.** Leave a little PM, turn OSC B up, choose 3.5×, engage Sync and add a positive Bend. Return to the sequence so each gate scoops into tune. Add unison and Spread separately.
3. **Let the rack play the body.** Set Strike near maximum, Wet to 90%, Regen near 95% and Damp near 25%. Lower Osc Bus. Try Ring Tune at +7 semitones and send a slow triangle to it. Try a noise burst instead of the kick. Noise fires once per gate, so release Hold to get repeated strikes.

## Listening guide

The [16.55-second comparison](forge-six-patches.wav) uses the same original two-bar DnB pattern at 174 BPM, Voice monitor and 64% Sub. The kick is absent from the direct mix. Its tap can still excite the loop and the sine still ducks. Each patch gets a two-bar warm-up. To match the comparison, use the matching modulation for each sound and set Sub to 64% after each load.

| Start | Patch | Distinguishing settings |
|---:|---|---|
| 0.00 s | Reese · Split teeth | Near-unison saws, 16 cents apart, three pairs, moving cuts |
| 2.76 s | Growl · Open throat | One pair, 3× B ratio, strong PM, moving boosts |
| 5.52 s | Hoover · Siren | Five pairs, 3.5× B ratio, sync, +8 semitone attack |
| 8.28 s | Metal · Rail yard | Quiet oscillator, loud strike, +8 semitone ring, long feedback |
| 11.03 s | Hybrid · Grinding teeth | Near-unison beating, PM, resonator and moving peaks together |
| 13.79 s | Hybrid · Hollow reed | Synced 1.5× pair, rising attack, tuned delay and moving cuts |

The first five traces follow the upper path in order. Sub runs in parallel. Each trace samples a 21 ms window from its signal at a reduced display rate. These are listening aids. The taps have different fixed monitor gains. Bypass Drive leaves the final high-pass in place. Bypass Ring removes the return while the feedback memory continues to run.

**Patch CV** by tapping an input jack or right-clicking a knob or fader. Choose a clocked waveform, a note decay or the kick envelope, then set signed depth. Dots show moving values. B Ratio has discrete intervals and a separate fine offset. Shift-drag for precision. Double-click restores that control’s patch value. Each Reload restores the settings from its menu. Module Reload also restores modulation when Follow is on. Store followed by A–D saves a sound in browser storage when available.

**Rack** includes the selected BAMBAM backing. Punch leaves bass to Forge. Full lets BAMBAM carry the bass and removes Forge’s sine from Rack only. Voice is the complete instrument. Upper and Sub isolate the module outputs. WAV prints the selected monitor for two bars at 48 kHz mono before Level. A manual movement is captured at its current setting.

## Hardware direction to test

Keep phase, ratio, the unison copies and the pitch-tracked delay digital. Prototype the two boost/cut sections, analog drive and the final VCA mix on the bench. Send the sine separately from the upper signal. Give the strike input a switchable normal and independent level. The browser only simulates these connections.

The first hardware decision is whether the inharmonic PM and unison survive the filter and drive musically. Compare the dry pair, delay return and driven output at matched levels. Then test the highest pitch with maximum PM and sync for aliasing, rapid delay tuning for transients, and feedback headroom with a real kick at the strike input. No MCU load, converter path, circuit or physical fit is qualified here.

This browser layout has no assigned physical width. Try an actual-size panel with cables and check finger clearance before choosing the width. The scopes, snapshots and simulated CV sources are audition tools. A physical control and recall scheme remains open.

## Verification

Run from the repository root with Node, FFmpeg and Playwright with Chrome available.

```sh
node voices/forge-check.mjs --meter --write
node voices/forge-browser.cjs --write
node voices/forge-repro.cjs --write
node voices/forge-inputs.cjs --write
node voices/forge-expanded.cjs --write
```

Omit `--write` to preserve the comparison WAVs and screenshots.

- **Sound recall.** Chrome rebuilt each of the 12 factory sounds starting from every other sound. All 132 comparisons matched the WAV bytes from a direct load on DnB in Voice. A separate test rebuilds Growl from Reese with panel and modulation controls alone. The tests also load slots from both earlier panel versions.
- **Mixer and routing.** Checks cover independent oscillator and delay levels, modulation through C with no direct output, direct kick isolation, the six bypasses, sub independence, noise envelopes, repeated attacks and both feedback tails.
- **Inputs.** Tests cover independent recalls, edited notes, slides, kick timing, live pitch, gate, touch, local WAV playback, a synthetic MediaStream through the worklet and two-bar capture.
- **Levels.** The 12 patches across seven patterns produced 84 initial rack mixes. The highest true peak was −0.9 dBTP. Upper trims gave −22.3 to −21.3 LUFS on the initial DnB pass. Detuning, feedback and edits can change levels over time.

Chrome tested the audio graph with speaker output disabled. Physical audio hardware, converter levels and aliasing at extreme phase modulation are unverified.
