# Forge parameter map

[Find a setting in the player](../../../prototypes/forge.html#guide) · [Play Forge](../../../prototypes/forge.html) · [Panel and parts](../README.md) · [Signal flow and patches](../../../FORGE.md)

**The front panel maps 58 settings directly.** Nine faders, fourteen knobs and four routing switches put 27 of them under your fingers at all times. The five push encoders reach the other 31. WAVE 5 selects either of two phase distortion depths. This covers the 47 engine parameters, upper trim, six mutes or bypasses and four routing choices.

## The nine keys

Read each encoder row from left to right. The bottom line of the LCD previews the other row. Hold **SHIFT** to use it temporarily. A short tap locks it across page changes. Tap again to release. The lit SHIFT key and amber LCD strip show when it is active.

| Key | Encoders 1–5 | With SHIFT |
|---|---|---|
| WAVE | Bank A, Bank B, PM Wave, B Fine, PD A/B | Pitch — Tune, Bend, Bend Time, Phase, Sync |
| BODY | Colour, Length, R1 Sign, R2 Tune, R2 Regen | Tone — Damp, Q, EQ Link, High Gain, Upper Trim |
| PATH | Strike, Ring, EQ, Drive and Sub on/off | Voice — Unison, Spread, Osc Bus, Ring Mix, B on/off |
| PLAY | Five favourites. Defaults are Tune, Unison, Spread, Colour and Length | Same assignments with finer turns |

**Phase distortion.** Turn **WAVE 5** for PD A. Press it to select PD B, then press again to return to A. Each has its own value and virtual CV input. Centre is clean. With a sine, turn left for a square-like wave or right for a saw-like wave. The bright trace follows CV over a faint undistorted cycle. Map both depths to PLAY for simultaneous control. **SHIFT + WAVE 5** still toggles Sync. [Try Phase bite](../../../prototypes/forge.html#pd).

**Example.** To adjust R2 without losing its return level, press BODY and turn encoder 4 for tuning and 5 for feedback. Hold SHIFT and turn encoder 1 to darken both resonators. Release SHIFT to return to the same R2 controls. The R2 fader only changes what you hear in the return.

**VIEW** cycles Voice, Stages, Levels, EQ, CV, Routes and Waves. **LEVELS** jumps to the nine channel meters. **CV** shows the modulation sources, depths and moving values. These are display shortcuts. They leave the encoders assigned. **CHOKE** clears both delay memories during playback. These four utility keys plus SHIFT and the four page keys occupy the original nine holes.

**PLAY** remembers five assignments across sounds in this browser. Hold PLAY for 550 ms to map any of the 47 engine settings, trim or a mute or bypass. The four routing toggles stay on the panel. In the simulator the computer keyboard's Shift key also slows a drag, independently of the panel key.

## What changes with a patch

- **Module** recalls the 58 panel settings and Harmony. The simulated controls follow the loaded sound. Enable **Pickup** to test a panel with passive controls. Move a fader or pot through its recalled value to take over. A changed lever takes over at the next detent. A star on Routes marks a mismatch.
- **Modulation** recalls the source and signed depth for each of 38 destinations plus both envelope and LFO configurations, the amplitude source, four jack routes, the original LFO cycle and Strike source. Follow links this recall to the module selection. Loading a modulation separately turns Follow off.
- **Store A–D** saves module and modulation together. Tap a slot to recall both. Choose a slot in just one menu to recall that part independently with Follow off.
- **Sequencer, connections and monitoring** stay separate. Matching the sound alone can still produce a different performance when those inputs differ.

## Harmony and CV

Tap [Harmony & CV](../../../prototypes/forge.html#harmony) below the panel, press **SHIFT + PATH encoder 1** or tap **CV 1–4**. In the editor use the link under Modulation. **Playing** shows the effective chord after CV, semitones above the incoming note and the current B/A ratio. The selectors show the unchanged base values.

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
| Destination | 38 continuous controls plus Chord, Inversion, Stretch and B interval | Add each signed contribution to the control after its virtual route. Chord and inversion step with a small hysteresis. |
| Depth | −100% to +100% per jack | At full positive depth +5 V adds a full knob range, 10 chord indices, four inversions, 200 percentage points of stretch or 24 st on B. Negative voltages reverse direction. |
| Amplitude | Gate, ENV 1 or ENV 2 | Shapes the oscillator bank, noise and sub. A resonator can keep ringing. |
| ENV 1 and 2 | Gate AD, gate ADSR or kick AD | Attack 0–4000 ms, decay 1–8000 ms, sustain 0–100%, release 1–8000 ms. Kick always completes the AD contour. Curve −100 to +100 changes the shape from fast-start to slow-start. |
| LFO 1 and 2 | Sine, triangle, rise, fall, pulse or sample and hold | Free 0.01–40 Hz or ⅛–16 beats per cycle including triplets. Restart freely, on gates or on kicks. Phase 0–359°, skew 1–99%. |
| External patch | Patch Rastouille 1–4, Edit Rastouille, Chord targets, Unplug all | OUT 1–4 feed CV 1–4 in order. Chord targets sets Chord, Inversion, Spread and B interval. Routing and depths are saved with modulation. Rastouille runs its own patch and clock outside the saved Forge sound. |

## Modulation, inputs and monitoring

| Setting | Range or choices | What it controls |
|---|---|---|
| Source per destination | Unpatched, sine LFO, triangle LFO, rising ramp, note decay, kick envelope, ENV 1/2 or LFO 1/2 | The LFOs are bipolar. The envelopes are unipolar. |
| Depth per destination | −100% to +100% | Scales the source by the control's range before clamping. An unplugged route remembers its depth. |
| LFO cycle | 2 bars, 1 bar, half a bar, 1 beat, half a beat | Shared by the clocked waveforms. |
| Strike input | Punch, noise burst, full kick | Selects the signal heard through the Strike fader. |
| Pattern | Two bars of 32 sixteenth notes | Selects the notes, gates, kick and choke steps. Edits last for the session. |
| Tempo, root, upper register | 80–320 BPM, C1–C2, +1 or +2 octaves | Upper register offsets A and its dependent voices above the sub. |
| Note | Start 1–32, −12 to +24 semitones, length in 0.1 steps up to the next onset, glide 0–1000 ms | Sets note pitch, duration and transition from the preceding pitch. |
| Kick | Frenchcore or Industrial, hits on steps 1–32 | Supplies the backing, kick envelope and kick-triggered events. |
| 1V/OCT, Gate, Hold | Pattern or root only, pattern or eighths or sixteenths, Hold off/on | Hold sustains the root and overrides the incoming gate. |
| EXT IN | Off, kick punch, full kick, 110 Hz saw, local file, live input | Feeds the external level fader before the resonators. |
| Choke source | Manual, kick hits, note gates, steps 1–32 | Clears both tails. The manual CHOKE key works in every mode. |
| BAMBAM, direct kick | Off, Punch, Full and 0–100% | Full omits Forge's sub from Rack. Direct kick leaves the Strike send and ducking independent. |
| Monitor | Rack, Voice, Osc, Excite, Ring, Bands, Upper, Sub | Selects what you hear and export. The panel outputs are Upper, Sub and Mix. Mix selects Voice. |
| Listening level | 0–100% | Adjusts listening volume after the WAV export point. |

## Sound settings

Positions count from the left of each physical row. Encoder numbers run from 1 to 5. The CV column names the nine dedicated CV sockets. **Virtual** marks settings reached through + CV or any assignable jack. All 38 patchable controls accept CV 1–4. A dash means no CV input. The ranges use displayed units, with st for semitones and ct for cents.

### Faders

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Fader 1 | OSC A | 0% to 100% | Virtual | Direct level of A. The A × B product remains available at zero |
| Fader 2 | OSC B | 0% to 100% | Virtual | Direct level of B. At zero, B can still modulate A and feed the product |
| Fader 3 | A × B | 0% to 100% | Virtual | Level of the ring product taken before the A and B faders |
| Fader 4 | NOISE | 0% to 100% | Virtual | Set the level of coloured noise sent to Excite, A phase or the delays only |
| Fader 5 | STRIKE | 0% to 100% | Virtual | Amount of the selected strike sent into Excite |
| Fader 6 | EXT IN | 0% to 100% | Virtual | Amount of the external input sent into Excite |
| Fader 7 | SUB | 0% to 100% | Virtual | Clean sine level. The backing kick can duck this path |
| Fader 8 | R1 | 0% to 100% | Virtual | First delay return level before Wet. Regen stays independent |
| Fader 9 | R2 | 0% to 100% | Virtual | Second delay return level before Wet. Regen stays independent |

### Upper knobs

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Upper 1 | SHAPE A | 0% to 100% | A SHP | Scan the selected A bank. The result feeds OSC A and the A × B product |
| Upper 2 | SHAPE B | 0% to 100% | B SHP | Scan the B bank before the B fader, A × B product and PM Wave blend |
| Upper 3 | B RATIO | 0.5, 0.75, 1, 1.25, 4/3, 1.5, 1.75, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8 × A or -12, -7, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 19, 24 st | — | Set B relative to the carrier |
| Upper 4 | PM 1 · PM Index | 0.00 rad to 7.41 rad | PM 1 | Depth of B → A modulation. PM Wave selects the source blend |
| Upper 5 | C RATIO | 0.25× to 8.00× | Virtual | Tune sine C relative to A. C is idle when A and B modulate one another |
| Upper 6 | PM 2 | 0.00 rad to 5.00 rad | PM 2 | Second phase depth. MOD chooses C → B, C → A or one-sample-delayed A → B |
| Upper 7 | SELF PM | -100% to +100% | Virtual | Signed phase feedback to A from the previous filtered Upper sample, before trim |

### Lower knobs

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Lower 1 | Ring · Ring Tune | -12 st to +24 st | RING | Tune R1 relative to A. R2 follows this setting plus its own offset |
| Lower 2 | REGEN | 0% to 100% | REGEN | R1 feedback amount. R1 Sign sets polarity. In Cross, R2 feeds R1 |
| Lower 3 | WET | 0% to 100% | WET | Choose how much of the delayed signal reaches the filter |
| Lower 4 | FOCUS | 180 Hz to 2880 Hz | FOCUS | Geometric centre of the two EQ bands |
| Lower 5 | GAP | 0 st to 36 st | Virtual | Separate the filter bands in semitones |
| Lower 6 | BANDS | -24 dB to +24 dB | Virtual | Gain for both bands when linked, or the lower band when split |
| Lower 7 | DRIVE | 0% to 100% | Virtual | Saturate before the delays, before EQ or after EQ, according to the Drive switch |

### Routing toggles

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| Toggle | MOD | C → B → A / B → A ← C / A ↔ B | — | C→B — C bends B. PM Index sends B into A. C→A — C and B bend A independently. A⇄B — A bends B one sample later. PM Index sends B back to A. C Ratio is idle |
| Toggle | RING | Parallel / Series / Cross feedback | — | PAR — Both delays take the same input. SER — R1 feeds R2 before the R1 fader. Both returns stay available. XFB — Each delay feeds back into the other. The receiving delay sets the gain and sign |
| Toggle | DRIVE | Before delays / Before EQ / After EQ | — | PRE — Saturate Excite before it splits into dry and delay sends. MID — Saturate the wet blend before both EQ bands. POST — Saturate after both EQ bands. The final filters always follow |
| Toggle | NOISE | Audio / A phase / Delays only | — | MIX — Add coloured noise to Excite. PM — Noise moves A’s phase. Use Noise for depth. WET — Send noise directly into the delays. Raise Wet to hear it |

### WAVE + Pitch

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| WAVE 1 | BANK A | Pair / Classic / Vowel / Hollow / Teeth | — | Choose a bank for A. Shape A and its CV scan the selected bank |
| WAVE 2 | BANK B | Pair / Classic / Vowel / Hollow / Teeth | — | Choose a bank for B. Shape B also feeds the product and PM Wave |
| WAVE 3 | PM WAVE | 0% to 100% | PM W | Blend the sine of B into shaped B for phase modulation of A. PM Index sets the depth |
| WAVE 4 | B FINE | -100 ct to +100 ct | Virtual | Offset B in cents, including when it is a silent modulator |
| WAVE 5 · press A/B | PD A | -100% to +100% | Virtual | Phase distortion after A’s phase inputs. From a sine, turn left for square-like tones or right for saw-like tones |
| WAVE 5 · press A/B | PD B | -100% to +100% | Virtual | Phase distortion of B feeds its fader, A × B and the shaped end of PM Wave. The sine end stays clean |
| SHIFT + WAVE 1 | TUNE | -12 st to +12 st | Virtual | Transpose the entire voice, including the sine |
| SHIFT + WAVE 2 | BEND | -12 st to +12 st | Virtual | Pitch scoop on each gate. The sub and ring tuning stay steady |
| SHIFT + WAVE 3 | BEND TIME | 5 ms to 300 ms | Virtual | Pitch bend decay time after each gate |
| SHIFT + WAVE 4 | PHASE | FREE / RESET | — | Reset A, B and C on each new gate or let them run freely |
| SHIFT + WAVE 5 | SYNC | FREE / SYNC | — | Restart B at each A cycle. Phase controls note attacks separately |

### BODY + Tone

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| BODY 1 | COLOUR | 140 Hz to 9603 Hz | Virtual | Centre frequency of the noise band |
| BODY 2 | LENGTH | 5 to 986 ms, then Gate | Virtual | Noise decay after each note. Turn fully up to sustain for the whole gate |
| BODY 3 | R1 SIGN | POS / NEG | — | Choose the polarity of feedback into R1 |
| BODY 4 | R2 TUNE | -1200 ct to +1200 ct | Virtual | Second resonator offset from Ring Tune in cents |
| BODY 5 | R2 REGEN | -100% to +100% | Virtual | Signed R2 feedback. In Cross, R1 feeds R2 |
| SHIFT + BODY 1 | DAMP | 0% to 100% | Virtual | Darken the repeats in both resonators |
| SHIFT + BODY 2 | Q | 0.65 to 13.24 | Virtual | Narrow both filter bands |
| SHIFT + BODY 3 | EQ LINK | LINK / SPLIT | — | Link both gains to Bands, or split Bands and High Gain |
| SHIFT + BODY 4 | HIGH GAIN | -24 dB to +24 dB | Virtual | Gain of the upper EQ band when split. Turning this control splits the bands |
| SHIFT + BODY 5 | Upper trim | −16 to +16 dB in 0.5 dB steps | — | Upper output gain after the filters. Leaves Sub and the self-PM tap unchanged |

### PATH + Voice

| Position | Setting | Range or choices | CV | Function |
|---|---|---|---|---|
| PATH 1 | Strike path | On / Off | — | Mute the strike input independently of the backing |
| PATH 2 | Ring path | On / Bypass | — | Bypass the return while the delay memories keep running |
| PATH 3 | EQ path | On / Bypass | — | Bypass both EQ bands |
| PATH 4 | Drive path | On / Bypass | — | Bypass saturation while keeping the output filters active |
| PATH 5 | Sub path | On / Off | — | Mute the clean sine output |
| SHIFT + PATH 1 | UNISON | 1 / 3 / 5 pairs | — | Repeat the same oscillator pair at slightly different pitches |
| SHIFT + PATH 2 | SPREAD | 0 to ±60 ct | Virtual | Set detuning across the unison copies |
| SHIFT + PATH 3 | OSC BUS | 0% to 100% | Virtual | Overall level of A, B and their product before the resonators |
| SHIFT + PATH 4 | RING MIX | ADD / FADE | — | Add the product, or fade out A and B as the A × B fader rises |
| SHIFT + PATH 5 | B path | On / Off | — | Mute B audio, B → A modulation and A × B together |
