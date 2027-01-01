# Forge parameter map

[Find a setting in the player](../../../prototypes/forge.html#guide) · [Play Forge](../../../prototypes/forge.html) · [Panel and parts](../README.md) · [Signal flow and patches](../../../FORGE.md)

The front panel maps **66 settings**. The tables below also cover the envelope, LFO and CV pages.

## The nine keys

The five sound pages give each of the 37 digital settings one position. Hold **SHIFT** for the gold row or tap to latch. Changing pages releases SHIFT. The nine faders, fourteen pots and six levers stay on the panel.

| Page | Encoders 1–4 | SHIFT + 1–4 |
|---|---|---|
| VOICE | Unison, Spread, Tune, B Fine | Chord, Voicing, Inversion, Stretch |
| WAVE | Bank A, Bank B, Bank C, Shape C | PD A, PD B, C range, Phase reset |
| WAVE ×2 · XMOD | MOD 1 type, MOD 2 type, Mod Wave, AB Fold | Bend, Bend time, Sync, AB mix |
| BODY | Body, R2 tune, R2 Regen / Pressure, Damp / Shape | EQ Q, EQ link, High gain, Drive bypass |
| PATH | Noise colour, Noise length, Osc bus, Upper trim | 1 · B on/off |
| ENV | A, B, AB, Sub VCA sources | LFO 1 wave and rate, LFO 2 wave and rate |
| ENV ×2 or ×3 | Attack, Decay, Sustain, Release | Trigger, Contour, Amp source, Curve |
| CV | CV 1–4 signed depths | CV 1–4 destinations |
| CV ×2 | Slot, source, destination, signed depth | SHIFT + press 4 clears the selected slot |

**VOICE** opens tuning. Tap SHIFT while on VOICE for the chord row. Press the Chord encoder for Harmony and custom intervals. A chord replaces unison until you turn Chord to Off. To recall a digital preset, hold SHIFT first and press VOICE. Press VOICE to return.

**WAVE** puts A, B and C in order. Press any bank encoder for the waveform picker. Use the Shape A and B pots and turn encoder 4 for Shape C. Press 4 to switch C between pitch tracking and LFO. The C Ratio pot sets the speed in both ranges.

Press **WAVE** again for **XMOD**. Choose PM, Scan, PD, TZFM, AM or Fold independently on encoders 1 and 2. Encoder 3 blends the sine and shaped B sources. Encoder 4 sets the separate AB folder. On the enlarged screen, tap the gold XMOD or BANKS shortcut to switch between pages.

**BODY** selects the model for R1 and R2 together. Turn 1 for Comb +, Comb −, Pressure, Throat, Skin or Crush. The two comb positions preserve the original feedback polarities. For the other models, Regen controls intensity, negative R2 pressure inverts its return and encoder 4 changes spread, vowel, brightness or drive tilt respectively. Raise Wet and at least one return fader to hear the result.

**PATH** puts noise and levels on the main row. Hold **SHIFT** and press **1** to mute or restore B audio, B → A modulation and AB together. Raw B stays live. Use the **Strike** and **Sub** faders and the **Wet** knob for the other levels. Their CV inputs stay active at zero. The three audition buttons in Editor and Graph are temporary and reset when you return to Rack.

**Init** in the toolbar (More in fullscreen) resets digital sound values, B mute, Drive bypass, harmony, envelopes, LFOs, modulation slots and VCA assignments. It preserves the four CV destinations and depths, panel positions, input connections, source voltages, the sequence and the editor’s separate tone audition bypass. Full-panel presets and **Reset simulation** are audition tools in the browser.

Press ENV to assign Gate, ENV 1, ENV 2 or On to each VCA. Press ENV again to edit ENV 1, then ENV 2. Press a contour encoder for trigger and shape. Sustain and release apply to gate ADSR. Kick triggers use AD. Amp source controls all voices until a VCA is assigned separately, then it controls noise. On CV, turn to adjust signed depth or hold SHIFT and turn to change the destination. Press an encoder to restore its printed destination and keep the depth. Tap a jack or the corresponding screen row to patch its source. VIEW cycles all seven displays, including Levels. CHOKE clears both delay memories.

## Shift + Voice

[Digital Recall](../README.md#digital-recall) has four controls. Select a scope on 1, browse or hold to audition on 2, set timing and protections on 3, and compare or save on 4. Press 2 to load. Press VOICE to exit. Loading a block preserves the other blocks and the live panel.

**Motion** recalls the two LFOs, envelopes, VCA settings and all eight modulation slots. Press **CV** twice to inspect or edit them. A Motion recall replaces the previous slots. Static and Split VCA clear all eight. Other blocks preserve them. CV 1–4 retain their independent assignments and depths.

Turn 1 to select a slot, 2 to choose its source, 3 for destination and 4 for signed depth. Press 1 to open the full matrix. In the enlarged view, tap a row to select it or drag to set its depth. SHIFT + press 4 clears that slot. Several slots may share a source or a destination. For continuous controls the slot amounts add first. Forge limits that result to the control range, adds the four jack contributions, then limits it again. Chord, Inversion, Stretch and B interval combine all contributions before applying their own ranges.

| Motion starter | Source | Destinations |
|---|---|---|
| Pluck | ENV 1 | PD A +32% |
| Wobble | LFO 1 | Focus +29%, MOD 1 +22% |
| Growl | LFO 1 and LFO 2 respectively | Shape A +36%, PD B +23% |
| Kick duck | Kick follower | Osc Bus −56% |
| Rise | LFO 1 | Tune +32%, MOD 1 +26%, PD A +24% |
| Fall | LFO 1 | Tune −50%, Osc Bus −27%, Sub +24%, PD A −26% |

Rise and Fall start with an eight-beat rising ramp. Fall uses four slots for the movements in Power cut. It runs freely until you choose Pattern restart. Tune and Levels protect base values during recall. Modulation can still move them.

## What changes with a patch

- **Module** recalls the 66 panel settings and custom harmony values. The simulated controls follow the loaded sound. Enable **Pickup** to test a panel with passive controls. Move a fader or pot through its recalled value to take over. A changed lever takes over at the next detent. A star on Routes marks a mismatch.
- **Modulation** recalls eight slots with a source, destination and signed depth each plus both envelope and LFO configurations, the amplitude source and Strike source. Follow links this recall to the module selection. Loading a modulation separately turns Follow off.
- **CV 1–4** belong to player configuration. The printed targets are PD A, PD B, Fold and Drive at +35%. The browser remembers edited targets and depths independently of sounds. Ordinary recall, Compare and Init leave the four jacks alone.
- **Store A–D** saves module and modulation together. Tap a slot to recall both. Choose a slot in just one menu to recall that part independently with Follow off.
- **Sequencer, connections and monitoring** stay separate. Matching the sound alone can still produce a different performance when those inputs differ.

## Harmony and CV

Tap [Harmony & CV](../../../prototypes/forge.html#harmony) below the panel, press the Chord encoder on the shifted VOICE row or tap **CV 1–4**. In the editor use the link under Modulation. **Playing** shows the effective chord after CV, semitones above the incoming note and the current B/A ratio. The selectors show the unchanged base values.

| Module setting | Range | Action |
|---|---|---|
| B Ratio scale | Harmonic or Musical | Switching picks the closest pitch on the other scale. The knob and precise menu follow the selection. B Fine adds ±100 cents on either scale. |
| Chord | Off, Power, Minor, Major, Sus2, Diminished, Tritone, Minor 7, Minor 9, Cluster, Custom | Off restores the saved Unison count. The other choices assign one A/B pair per interval. Both tuning scales work with any stack. |
| Inversion | Root through fourth | Rotate the lower pairs up an octave, stopping at the last available pair. |
| Voicing | Close, Open, Wide | Close keeps the rotated pitches. Open raises pairs 2 and 4 by an octave. Wide raises pairs 3 and 4 by one octave and pair 5 by two. |
| Stretch | 0–200% | Scales semitone offsets after voicing. Zero brings all A pitches together. Spread still adds detune. |
| Custom | 2–5 pairs, −24 to +36 st each | Offsets are relative to the incoming pitch. Pair order is editable. The clean sub and delay tracking keep their root. |

| Modulation setting | Range | Action |
|---|---|---|
| CV 1–4 source | Off, ENV 1/2, LFO 1/2, Test voltage or any Rastouille OUT 1–4 | Each jack can listen to the same source. Test voltage covers −5 to +5 V in 50 mV steps. |
| Destination | 39 continuous controls plus Chord, Inversion, Stretch and B interval | Add each signed contribution to the control alongside the internal slots. Chord and inversion step with a small hysteresis. |
| Depth | −100% to +100% per jack | At full positive depth +5 V adds a full knob range, 10 chord indices, four inversions, 200 percentage points of stretch or 24 st on B. Negative voltages reverse direction. |
| Common amplitude | Gate, ENV 1 or ENV 2 | Shapes the oscillator bank, noise and sub together until the first separate VCA assignment. It then shapes noise only. Link restores the common assignment. |
| A, B, AB and Sub | Gate, ENV 1, ENV 2 or On per bus | Controls audible amplitude. PM, the raw outputs and the input to AB are pre-VCA. |
| ENV 1 and 2 | Gate AD, gate ADSR or kick AD | Attack 0–4000 ms, decay 1–8000 ms, sustain 0–100%, release 1–8000 ms. Kick always completes the AD contour. Curve −100 to +100 changes the shape from fast-start to slow-start. |
| LFO 1 and 2 | Sine, triangle, rise, fall, pulse or sample and hold | Free 0.01–40 Hz or ⅛–16 beats per cycle including triplets. Choose Free, Gate, Kick or Pattern for restart. Pattern locks phase to the start of each two-bar loop. Phase 0–359°, skew 1–99%. |
| External patch | Patch Rastouille 1–4, Edit Rastouille, Chord targets, Reset CV 1–4, Unplug all | OUT 1–4 feed CV 1–4 in order. Chord targets sets Chord, Inversion, Spread and B interval. Reset CV 1–4 restores printed targets and +35% depths. Unplug all keeps assignments and depths. Rastouille runs its own patch and clock outside the saved Forge sound. |

## Modulation, inputs and monitoring

| Setting | Range or choices | What it controls |
|---|---|---|
| Source per slot | Unpatched, LFO 1/2, ENV 1/2, note decay or kick envelope | The LFOs are bipolar. The envelopes are unipolar. |
| Depth per slot | −100% to +100% | Scales the source by the control's range before clamping. An unplugged route remembers its depth. |
| Destination per slot | 39 continuous controls, Chord, Inversion, Stretch or B interval | Every slot fed by an LFO uses its one selected waveform, rate and restart. |
| Strike input | Punch, noise burst, full kick | Selects the signal heard through the Strike fader. |
| Pattern | Two bars of 32 sixteenth notes | Selects the notes, gates, kick and choke steps. Edits last for the session. |
| Tempo, root, upper register | 80–320 BPM, C1–C2, +1 or +2 octaves | Upper register offsets A and its dependent voices above the sub. |
| Note | Start 1–32, −12 to +24 semitones, length in 0.1 steps up to the next onset, glide 0–1000 ms | Sets note pitch, duration and transition from the preceding pitch. |
| Kick | Frenchcore or Industrial, hits on steps 1–32 | Supplies the backing, kick envelope and kick-triggered events. |
| 1V/OCT, Gate, Hold | Pattern or root only, pattern or eighths or sixteenths, Hold off/on | Hold sustains the root and overrides the incoming gate. |
| EXT IN | Off, kick punch, full kick, 110 Hz saw, local file, live input | Feeds the external level fader before the resonators. |
| Choke source | Manual, kick hits, note gates, steps 1–32 | Clears both tails. The manual CHOKE key works in every mode. |
| BAMBAM, direct kick | Off, Punch, Full and 0–100% | Full omits Forge's sub from Rack. Direct kick leaves the Strike send and ducking independent. |
| Monitor | Rack, Voice, Osc, Excite, Ring, Bands, Upper, Sub, Raw A, Raw B, Res Out, AB | Selects what you hear and export. The Ring and Bands taps follow Wet and Tone respectively. |
| Listening level | 0–100% | Adjusts listening volume after the WAV export point. |

## Patch bay

| Input or output | What happens when patched |
|---|---|
| B V/OCT | Breaks the normal from the note sequence. B takes a separate pitch relative to the pattern root, then applies ratio or interval and Fine. Tune, bend, register and chord offsets still apply. The simulator offers −24 to +24 semitones. |
| SYNC | A restarts on a rising edge. Internal Sync makes B follow A. Try the 88 Hz pulse while sweeping Tune. |
| EXT MOD | Replaces C in the two forward MOD positions. MOD 2 sets depth. Mutual keeps the delayed A signal. Try the 163 Hz sine. |
| RES IN | Replaces the internal send to the resonator network, including wet-only noise. Series still feeds R1 into R2. Try a short noise burst. |
| RAW A, RAW B | The centre pair after oscillator modulation and waveform generation, before faders, VCAs and bus mutes. They keep running with the gate low. |
| RES OUT | Sum of the R1 and R2 returns before Wet. Turn Wet down for an independent resonator. Choke still clears the tails. |
| UPPER, SUB, MIX | Processed upper path, clean sub or both together. The direct backing kick joins only at the Rack monitor. |

SYNC, EXT MOD and RES IN each accept a dedicated test signal, BAMBAM Punch or the EXT bus before its level fader. Set EXT Level to zero to keep that bus out of the dry mix. The browser shares one file or live audio stream across sockets. Select an output to monitor or export it. AB solo is an additional software tap.

## Sound settings

Positions count from the left of each physical row. Encoder numbers run from 1 to 4. The CV column names the nine dedicated CV sockets. **Virtual** marks settings reached through Mod slots or any assignable jack. All 39 patchable controls accept CV 1–4. A dash means no CV input. The ranges use displayed units, with st for semitones and ct for cents.

### Faders

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Fader 1 | OSC A | 0% to 100% | Virtual | Direct level of A. The A × B product remains available at zero |
| Fader 2 | OSC B | 0% to 100% | Virtual | Direct level of B. At zero, B can still modulate A and feed the product |
| Fader 3 | AB | 0% to 100% | Virtual | Level of Ring, Difference or Fold taken before the A and B faders |
| Fader 4 | NOISE | 0% to 100% | Virtual | Set the level of coloured noise sent to Excite, A phase or the body send only |
| Fader 5 | STRIKE | 0% to 100% | Virtual | Amount of the selected strike sent into Excite |
| Fader 6 | EXT IN | 0% to 100% | Virtual | Amount of the external input sent into Excite |
| Fader 7 | SUB | 0% to 100% | Virtual | Clean sine level. The backing kick can duck this path |
| Fader 8 | R1 | 0% to 100% | Virtual | First return level before Wet. Regen stays independent |
| Fader 9 | R2 | 0% to 100% | Virtual | Second return level before Wet. Regen stays independent |

### Upper knobs

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Upper 1 | SHAPE A | 0% to 100% | A SHP | Scan the selected A bank. The result feeds OSC A and the AB operator |
| Upper 2 | SHAPE B | 0% to 100% | B SHP | Scan the B bank before the B fader, AB operator and Mod Wave blend |
| Upper 3 | B RATIO | 0.5, 0.75, 1, 1.25, 4/3, 1.5, 1.75, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8 × A or -12, -7, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 19, 24 st | — | Set B relative to the carrier |
| Upper 4 | MOD 1 | 0–100% · PM 0–7.41 rad | MOD 1 | Depth of B → A modulation. Mod Wave selects the source blend |
| Upper 5 | C RATIO | 0.25–8× A or 0.025–25.6 Hz | Virtual | Tune C or set its LFO speed. Mutual or EXT MOD parks C |
| Upper 6 | MOD 2 | 0–100% · PM 0–5 rad | MOD 2 | MOD selects C → B, C → A or delayed A → B. EXT MOD replaces C |
| Upper 7 | SELF PM | -100% to +100% | Virtual | Signed phase feedback to A from the previous filtered Upper sample, before trim |

### Lower knobs

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Lower 1 | Tune · Ring Tune | -12 st to +24 st | TUNE | Tune R1 relative to A. R2 follows this setting plus its own offset |
| Lower 2 | REGEN | 0% to 100% | REGEN | R1 feedback on combs, pressure on other bodies |
| Lower 3 | WET | 0% to 100% | WET | Blend the two returns with the dry signal before Tone |
| Lower 4 | FOCUS | 180 Hz to 2880 Hz | FOCUS | EQ centre or VCF cutoff from 50 Hz to 12 kHz |
| Lower 5 | GAP | 0 st to 36 st | Virtual | EQ spacing or VCF resonance from Q 0.58 to 8.74 |
| Lower 6 | BANDS | -24 dB to +24 dB | Virtual | EQ gain or continuous LP to BP to HP filter mode. Centre selects BP |
| Lower 7 | DRIVE | 0% to 100% | Virtual | Saturate before the bodies, before Tone or after Tone, according to the Drive switch |

### Routing toggles

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Toggle | MOD | C → B → A / B → A ← C / A ↔ B | — | C→B — C modulates B. MOD 1 sends B into A. C→A — C and B modulate A independently. A⇄B — A modulates B one sample later. B modulates A. C is idle |
| Toggle | RES | Parallel / Series / Cross feedback | — | PAR — Both bodies take the same input. SER — R1 feeds R2 before the R1 fader. Both returns stay available. XFB — Each body feeds back into the other. Regen sets the crossfeed |
| Toggle | DRIVE | Before body / Before Tone / After Tone | — | PRE — Saturate Excite before it splits into dry and body sends. MID — Saturate the wet blend before Tone. POST — Saturate after Tone. The final filters always follow |
| Toggle | NOISE | Audio / A phase / Wet only | — | MIX — Add coloured noise to Excite. PM — Noise moves A’s phase. Use Noise for depth. WET — Send noise directly to the body input. Raise Wet to hear it |
| Toggle | AB | Ring / Difference / Fold | — | RING — Multiply shaped A by B. DIFF — Rectify A minus B and block its DC offset. FOLD — Fold the sum of A and B before the AB fader. Set depth on XMOD 4 |
| Toggle | TONE | Two-band EQ / Bypass / Multimode VCF | — | EQ — Focus, Gap and Bands set centre, spacing and gain. OFF — Skip tone processing. The output filters remain active. VCF — Use Freq, Q and Mode to sweep from low pass through band pass to high pass |

### VOICE

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| VOICE 1 | UNISON | 1 / 3 / 5 pairs | — | Repeat the same oscillator pair at slightly different pitches |
| VOICE 2 | SPREAD | 0 to ±60 ct | Virtual | Set detuning across the unison copies |
| VOICE 3 | TUNE | -12 st to +12 st | Virtual | Transpose the entire voice, including the sine |
| VOICE 4 | B FINE | -100 ct to +100 ct | Virtual | Offset B in cents, including when it is a silent modulator |
| VOICE SHIFT + 1 | Chord | Off · Unison / Power / Minor / Major / Sus2 / Diminished / Tritone / Minor 7 / Minor 9 / Cluster / Custom | — | Stack intervals above the root. Off returns to Unison. Press for voicing and inversion |
| VOICE SHIFT + 2 | Voicing | Close / Open / Wide | — | Space the chord tones. Press for Harmony |
| VOICE SHIFT + 3 | Inversion | Root / First / Second / Third / Fourth | — | Raise the lowest chord tones by one octave |
| VOICE SHIFT + 4 | Stretch | 0–200% | — | Scale the intervals of the chord. At 100% the intervals are unchanged |

### WAVE

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| WAVE 1 | BANK A | Pair / Classic / Vowel / Hollow / Teeth / Flange Squeeze / CZ Resonance / Talk Formants / Drawbars / Sine Burst / Riddim Growl / Tanh Body / Flange Chain Damped / Riddim Growl II / Saw Teeth | — | Choose a bank for A. Shape A and its CV scan the selected bank |
| WAVE 2 | BANK B | Pair / Classic / Vowel / Hollow / Teeth / Flange Squeeze / CZ Resonance / Talk Formants / Drawbars / Sine Burst / Riddim Growl / Tanh Body / Flange Chain Damped / Riddim Growl II / Saw Teeth | — | Choose a bank for B. Shape B also feeds the product and Mod Wave |
| WAVE 3 | BANK C | Pair / Classic / Vowel / Hollow / Teeth / Flange Squeeze / CZ Resonance / Talk Formants / Drawbars / Sine Burst / Riddim Growl / Tanh Body / Flange Chain Damped / Riddim Growl II / Saw Teeth | — | Choose a bank for C. Press to open the waveform preview |
| WAVE 4 | Shape C | 0–100% | — | Scan the C bank. Press to switch between audio and LFO |
| WAVE SHIFT + 1 | PD A | -100% to +100% | Virtual | Phase distortion after A’s phase inputs. From a sine, turn left for square-like tones or right for saw-like tones |
| WAVE SHIFT + 2 | PD B | -100% to +100% | Virtual | Phase distortion of B feeds its fader, A × B and the shaped end of Mod Wave. The sine end stays clean |
| WAVE SHIFT + 3 | C range | Audio / LFO | — | Use the C Ratio pot for pitch tracking or free LFO speed |
| WAVE SHIFT + 4 | PHASE | FREE / RESET | — | Reset A, B and C on each new gate or let them run freely |

### WAVE ×2 · XMOD

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| WAVE ×2 · XMOD 1 | MOD 1 type | PM / SCAN / PD / TZFM / AM / FOLD | — | Choose how B modulates A. The MOD 1 pot controls depth |
| WAVE ×2 · XMOD 2 | MOD 2 type | PM / SCAN / PD / TZFM / AM / FOLD | — | Choose how the second send modulates its destination. The MOD lever sets the route |
| WAVE ×2 · XMOD 3 | MOD WAVE | 0% to 100% | MOD W | Blend the sine of B into shaped B before MOD 1 |
| WAVE ×2 · XMOD 4 | FOLD | 1.00× to 6.00× | Virtual | Drive the folded sum of A and B from 1× to 6× before the AB fader |
| WAVE ×2 · XMOD SHIFT + 1 | BEND | -12 st to +12 st | Virtual | Pitch scoop on each gate. The sub and ring tuning stay steady |
| WAVE ×2 · XMOD SHIFT + 2 | BEND TIME | 5 ms to 300 ms | Virtual | Pitch bend decay time after each gate |
| WAVE ×2 · XMOD SHIFT + 3 | SYNC | FREE / SYNC | — | Restart B at each A cycle. Phase controls note attacks separately |
| WAVE ×2 · XMOD SHIFT + 4 | AB MIX | ADD / FADE | — | Add the product, or fade out A and B as the AB fader rises |

### BODY

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| BODY 1 | BODY | Comb + / Comb − / Pressure / Throat / Skin / Crush | — | Body for both returns. Comb + or − sets R1 feedback polarity |
| BODY 2 | R2 TUNE | -1200 ct to +1200 ct | Virtual | Second body offset from Ring Tune in cents |
| BODY 3 | R2 REGEN | -100% to +100% | Virtual | Signed feedback on combs. Else R2 pressure with negative values flipping the return |
| BODY 4 | DAMP | 0% to 100% | Virtual | Damp comb repeats or shape both returns (spread, vowel, brightness or tilt) |
| BODY SHIFT + 1 | Q | 0.65 to 13.24 | Virtual | Narrow both filter bands |
| BODY SHIFT + 2 | EQ LINK | LINK / SPLIT | — | Link both gains to Bands, or split Bands and High Gain |
| BODY SHIFT + 3 | HIGH GAIN | -24 dB to +24 dB | Virtual | Gain of the upper EQ band when split. Turning this control splits the bands |
| BODY SHIFT + 4 | Drive path | On / Bypass | — | Bypass saturation while keeping the output filters active |

### PATH

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| PATH 1 | COLOUR | 140 Hz to 9603 Hz | Virtual | Centre frequency of the noise band |
| PATH 2 | LENGTH | 5 to 986 ms, then Gate | Virtual | Noise decay after each note. Turn fully up to sustain for the whole gate |
| PATH 3 | OSC BUS | 0% to 100% | Virtual | Overall level of A, B and their product before the resonators |
| PATH 4 | Upper trim | −16 to +16 dB in 0.5 dB steps | — | Upper output gain after the filters. Leaves Sub and the self-PM tap unchanged |
| PATH SHIFT + 1 | B path | On / Off | — | Mute B audio, B → A modulation and AB together. Raw B stays live |
