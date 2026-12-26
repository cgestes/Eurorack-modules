# BAMBAM Core + Fracas · Scope and Compact

[Play the panel offline](index.html) · [See the whole rack](lineup.png) · [Four waveform views](scope-views.png) · [Print the actual-size sheets](output/pdf/BAMBAM-fit.pdf) · [Open the sound editor](../plus.html)

One trigger starts a punch, a bass tail and a texture. Core plays all three on its own. Fracas takes the same three signals into two parallel effects. Plug another source into any Fracas input to replace the corresponding feed from Core.

**[Start on Tune](index.html#tune).** Press Loop. Turn M2 to move the bass against the punch. Then press M1 and tap silver encoder 2. M1 now plays A Sweep. Change pages and keep turning both black knobs. The outline of the kick stays on screen as you work.

**[Try Reanimated with Side selected](index.html#reanimated).** On the factory map, M3 and silver encoder 1 both control B Widen. Turn up Side Drive on 2 and then change to Edit A. The six silver encoders now control A. M3 still controls B. [Hear the comparison](../side-comparison.wav).

## Waveform study

**Try Scope first.** The 54 HP Core replaces the small status display with a 95 × 54 mm window, about 4.3 inches diagonally. Add Fracas for 78 HP total. Select Compact at the top to play the 64 HP version with your edits intact. Switching sizes preserves the sound, ongoing playback, encoder page and assignments. Compact has a small status display. Its waveform appears below the panel in the browser.

| Panel | Fixed pots | Performance encoders | Page encoders | Buttons | Jacks |
|---|---:|---:|---:|---:|---:|
| Scope Core · 54 HP | 19 | 4 | 6 | 15 | 16 |
| Compact Core · 40 HP | 19 | 4 | 6 | 15 | 16 |
| Fracas · 24 HP | 18 | 0 | 0 | 6 | 10 |

Press **View** next to Hit to cycle Mix → Attack → Layers → Fold → Mix. The page and sound keep playing unchanged. The top right of Scope shows the current page and the last encoder you moved, including its value. During assignment it shows the proposed destination.

| View | What it shows | Try this |
|---|---|---|
| **Mix** | One beat of the actual rendered Mid in gold and Side in mint. The orange marker tracks B onset. | Loop Brown tail at 200 BPM. Move B Gap from 43% to 50%. The marker moves from 129 to 150 ms. Turn Width down and watch Side disappear. |
| **Attack** | The first 50 ms at the same amplitude scale as Mix. | Change A Sweep, then Fall. Compare the spacing of the first cycles. |
| **Layers** | The A, B and C taps after drive and amplitude envelopes, before the dry switches, B sub restoration and effect sends. | Turn down B Gap until the bass overlaps A. Switching B Dry off leaves its signal visible here. |
| **Fold** | A short Mix trace above the folder transfer curve. Six mint dots mark the fold points at the cursor. Grey shows the sweep endpoint. | Pin the cursor just after B starts. Turn Motion through zero, then try Bias. The curve models the folder before the resonant filter and post-drive. |

Hover to inspect a time, or drag across the screen to keep the cursor at that time during playback and sound edits. Tap the cursor again to release. With the graph focused, arrow keys move by 1 ms, Shift moves by 10 ms and Enter releases the cursor. **Expand waveform** opens a larger browser view with its own View key, a shared cursor and transport. A pinned time freezes the measurement point only. Playback continues.

### What the physical screen would need

Keep the waveform trigger-aligned. The browser has the whole synthesized beat available in advance. Hardware would capture one hit into a buffer and display the last complete hit while collecting the next. Use min/max pairs per screen column to retain narrow spikes. The screen must never block trigger handling or audio. A useful first experiment is capture of the actual analog center together with the digital Side, followed by the three layer taps. Tap the analog signals with buffers and keep display switching noise away from the summing nodes.

The Fold curve is a model of the commanded thresholds. To track the separate analog Fracas module, the controller needs to know Motion, Bias and the active sweep reference, including external modulation. The current proposed audio link alone cannot report all of that. Prototype telemetry or measured threshold taps before promising a calibrated curve. A single View key selects all four plots without touch. The browser's drag cursor would require touch sensing or an additional physical cursor control.

## Four performance knobs and six page encoders

The **black M1–M4 knobs** are endless push encoders with 12 mm caps, position rings and individual labels. Each controls one parameter directly. It starts at the current value when assigned, so remapping never changes the sound. All four stay available on every page.

| M1 | M2 | M3 | M4 |
|---|---|---|---|
| A Stack | B Gap | B Widen | C Detune |

- To copy a visible control, **press an M knob, then tap the silver encoder**. This also works for Pitch, Sweep and Gap on Tune.
- To browse all **42 parameters**, press an M knob, turn it and press it again to save. Edit A, B and C jump to the first parameter for each layer while browsing. Escape cancels in the browser. A page key exits assignment mode.
- To set a second bank of favorites, press **Play**. Press, turn and press any of the six silver encoders to reassign it. Play recalls all six together. The factory order groups A/B/C Stack on 1–3 and A/B/C Detune on 4–6.
- **Performance knobs & Play assignments** exposes the same ten choices in the browser. Both maps survive reference changes and are saved when browser storage is available. Existing six-slot maps keep their Play order and gain the four factory M assignments.

The six **silver encoders** sit below the large display. All six follow the selected page. The labels under the knobs show the actual target and value. Select the layer with **Edit A, B or C** for Voice, Shape, Scan and Side. **Tune** always groups A and B together.

| Page | Silver encoders 1 through 6 |
|---|---|
| Play | Six user assignments |
| Tune | A Pitch, A Sweep, A Detune, B Pitch, B Gap, B Detune |
| Voice | Source, Voices, Stack, Detune, Spread, Clip |
| Shape | Clip, Pre-fold (C uses Color), Spread, Dry trim, Source, Voices |
| Scan · A and B | Mode, End, Time, Target, Source, Pre-fold |
| Side | Widen, Side Drive, Spread, Dry trim, Stack, Detune |

**Full row** keeps the page until you choose another. **One turn** returns to Play after one silver encoder gesture. Wheel or keyboard changes return after a 650 ms pause. Turning an M knob never closes the page.

Selecting C while on Scan opens Shape because C has no wavetable sweep. Brown Noise on A and B uses its own 65 frames. The morph target applies again when you switch to another source.

### Controls that stay put

| Section | Fixed controls in panel order | What to listen for |
|---|---|---|
| A · Punch | Fall, Length, Position, Drive and Level | Set the pitch drop on Tune, then change how fast it falls. |
| B · Bass | Rise, Length, Position, Drive and Level | Tune sets Gap. Rise and Length shape the swell and decay. Position sets the start of the sweep after Gap. |
| C · Texture | Ring, Noise, Delay, Length, Pre-fold, Drive and Level | The fifth pot folds the resonances before clipping. |
| Stereo | Width, FX Detune | Width controls filtered Side. FX Detune shifts copies of the wet returns by 0 to ±20 cents. |
| Fracas · Fold | Fold, Motion, Focus, Bias, Drive, Level | Motion and Bias are bipolar with zero at twelve o'clock. Level sets the return after clipping. |
| Fracas · Grind | Push, Rectify, Peak, Res, Tone, Level | Tune the resonant band and how hard it clips. Level sets the return. |
| Fracas · sends | A, B and C to Fold, A, B and C to Grind | Each send affects the sum entering one nonlinear circuit. A louder A can alter the way B breaks up. |

**Numeric tuning.** Press a pitch, Sweep or Gap encoder on Tune to type an exact value. Both pitches move in 0.1 Hz steps and Sweep in whole Hz. Gap runs from 0 to 65% of one beat in 1% steps. Both the encoder window and Scope show its millisecond equivalent. The GAP jack remains dedicated. On hardware, try fine steps when turning slowly and coarser steps at speed. The displayed value is the base setting before CV. A Sweep is the depth of the pitch drop, independent of the wavetable scan.

**Unison.** Stack fades in extra pairs up to 3, 5, 7 or 9 total voices. At zero only the center plays. The browser maps the original single-voice sounds to zero Stack and five voices ready to fade in. Detune sets the outer pair from 0 to ±50 cents. Spread places the pairs on that layer's Dry path. Master Width stays in reach.

**Layer widening.** Side Drive saturates a phase-shifted copy of the selected layer. Widen blends in that copy after saturation. It works on a single voice or noise, independent of Stack. Dry must be on, Dry trim above zero and Master Width up. Unlink Fracas to hear Core’s stereo processing alone. All three layers, the unison pairs and the detuned returns share the final bass filter. See the [signal path and patch settings](../PLUS.md#side-bank).

**Dedicated buttons.** Three Dry switches and six send switches retain the path levels. Each lit switch opens one route. Layer Level sits upstream of all three paths. B Sub keeps a clean fundamental under processed B when B Dry is open. Stereo bass protection stays active independently. Hit fires the kick.

**Browser controls.** Drag vertically, use Shift for fine moves or focus a knob and use the arrow keys. You can turn two controls together on a touch screen. Enlarge adds horizontal scrolling. Fracas linked disconnects the rear link for an audition of Core alone. Plug test draws 10 mm cable heads. Select a jack for its proposed wiring.

The reference picker and Reset simulate setting every control by hand. A physical instrument should use each pot's actual position at power-up and after any edit. Only encoder assignments and values and illuminated switch states are candidates for recall.

## Patching and hardware direction

- **Core inputs.** Trigger, quarter-note clock, B 1 V/oct, Gap, A Sweep, B Rise, A Position, B Position, B Detune, C Ring and Width. At 200 BPM, a 50% Gap delays B by 150 ms. Without clock, propose 0–195 ms. A new hit cancels pending events and ramps down active envelopes.
- **Core outputs.** A, B and C are post-drive and post-envelope mono taps before Dry switching. B Out carries the processed signal. The optional clean sine lives on B Dry. L/M and R carry the stereo mix. With R unpatched, L/M should output the center sum.
- **Fracas.** A In, B In and C In break their respective rear normals before both send pots. The other five inputs modulate Fold, Motion, Focus, Push and Peak. F Out and G Out are independent mono returns. Fracas can run alone with external sources. With no rear sweep, try a patched envelope into Motion. Provide independent protected power entries.
- **Rear link.** Plan for three outbound mono layer feeds, two mono returns, a timing reference and grounds. To follow the [sound engine](../PLUS.md), Fracas needs the delayed B sweep when B Fold is active with nonzero gain and the A/C sweep otherwise. Prototype sending both references and selecting locally. Test cable pickup, grounding, crosstalk, disconnection and switching artifacts before selecting a connector.
- **Analog path.** Start with resettable A and B sine cores, resonators and noise for C, local saturation and envelope VCAs. Keep the center sum, six send gains, moving folder and rectifier/clipper paths analog. Try physical send pots followed by click-suppressed analog switches. The controller need only read pots that control envelopes, digital generation or other voltage-controlled functions. A dedicated pot can control a digital parameter. A shared encoder adjusting an analog trim needs a controllable gain stage.
- **Digital path.** Use DSP for complex tables, unison companions and the stereo difference. Tap each Dry layer separately, including B after clean sub restoration. Give each phase network and saturator its own state. Sum the widened copies only after each Widen gain. Match reset phase, pitch and delay against the analog center. The final Side filter follows saturation and detuning with a stopband through 240 Hz independent of B Sub. Use one Width gain before adding and subtracting Side. Replace the browser's whole-hit gain calculation with real-time headroom and measure mono null, low-frequency leakage and peak levels at the jacks.
- **Scope.** The model runs the same renderer as [BAMBAM+](../plus.html). It simulates the rear link opening. Real external audio, pitch tracking, CV, trigger timing, analog path switching, a closed-loop stereo headroom solution and the choice of physical saturators need bench work. The original [DC experiment](../README.md#analog-folding-experiment) covers the folding core alone.

## Fit check

The faces are 128.50 mm tall. Allow 5.08 mm per HP minus 0.30 mm per face. The drawing leaves 0.30 mm between faces. M3 centers use the 7.5 + n × 5.08 mm grid at 3 and 125.5 mm. The M knobs use the same 12 mm cap diameter as the main Core pots. The six silver page encoders use 10 mm caps. The numbers on the knobs identify the controls in this drawing. Put those legends on fixed surrounds or displays in hardware so they stay upright as the shafts turn.

| Drawing | Width | Cap diameters | Minimum cap gap | Cap to plug | Plug to plug |
|---|---:|---:|---:|---:|---:|
| Scope Core | 274.02 mm | 8, 10 and 12 mm | 9.00 mm | 15.36 mm | 7.04 mm |
| Compact Core | 202.90 mm | 8, 10 and 12 mm | 9.00 mm | 15.36 mm | 2.30 mm |
| Fracas | 121.62 mm | 8 and 11 mm | 9.00 mm | 35.00 mm | 2.00 mm |

**Small plastic caps.** Try 8 mm ribbed caps for A Fall, C Delay, C Pre-fold, FX Detune, Fold Bias and Grind Res. These are secondary adjustments. Keep the larger caps for Rise, both Position pots, Motion, Width, all drives, levels and sends. A smaller cap gives the next control more finger room without changing shaft spacing.

**Display risk.** The 95 × 54 mm Scope window leaves 4.02 mm to the right panel edge. Fit the actual display body, ribbon and bezel before committing to this width. Compact uses a 26.4 × 17 mm status window. Each Core reserves two 40.4 × 8 mm paired M readouts and three paired page readouts, 36.4 × 8 mm on Scope or 37.4 × 8 mm on Compact. The closest cap edge is 1.2 mm from a window. Validate the display package, bezel, encoder body, nut and panel support before freezing the width. The on-screen arcs and colors are aids for evaluating the controls. The hardware could use monochrome labels and values.

Print either Core and the shared Fracas sheet at 100%, verify the 50 mm bars, cut along the crop marks and place the faces together. Fit real caps, adjacent modules and a full row of plugs. Try turning M3 while changing pages, then reach for View and read the row with your hand still on M3. Check visibility over the cables, grip on the small caps, access to the page keys and the outermost sockets against neighboring modules. The edge gaps describe the drawing only. Hand clearance, body and footprint fit, depth, display legibility, stock, price and current draw remain open.

Use the [panel hardware notes](../../hardware/README.md), [checklist](../../DESIGN-CHECKLIST.md), [board rules](../../PCB-DESIGN.md) and [analog building blocks](../../hardware/AUDIO-BLOCKS.md) at the next stage. Prefer vertical T18 single pots and switched Thonkiconn mono jacks. Use relative encoders with push switches for all ten assignable controls.

## Reproduce

From the repository root with Node, Playwright, Chrome, ReportLab and pypdf available, run

```sh
node reanimator/check-plus.mjs --write
node reanimator/panels/embed.mjs --check
node reanimator/panels/check.cjs --write
python3 reanimator/panels/fit.py
```

Omit `--check` to refresh the inline renderer from BAMBAM+. The Chrome checks cover the four screen views, cursor, matching audio with and without layer taps, uninterrupted size changes, all 42 destinations on each M knob, two-press assignment, saved maps, numeric entry, simultaneous touch input, both page behaviors, all 20 reference sounds, layer widening, bypass, WAV export, independent routing, playback, mobile widths and the drawing geometry. Omit `--write` on both checks to keep the current assets. The last command places and verifies each plate at actual size on its own A4 landscape page.
