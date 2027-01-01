# Forge · 54 HP

[Play the six toggles](../../prototypes/forge.html#panel) · [Print the 1:1 fit sheets](output/pdf/Forge-fit.pdf) · [Control map](control-map.csv) · [Sound guide](../../FORGE.md)

Forge is a 54 HP, 3U complex oscillator at the mechanical study stage. The standalone instrument plays the sound. Rackapp shows the front at scale and locates every control in the Panel tab. The drawing follows the [panel guide](../../../PANEL-DESIGN.md), [house style](../../../PANEL-STYLE.md) and [shared parts](../../../hardware/README.md). Dimensions below are nominal millimetres in front view.

## What stays on the plate

[Look up the panel, harmony and modulation settings](docs/parameters.md) · [Search the current patch](../../prototypes/forge.html#guide)

Nine faders, fourteen pots and six maintained levers put 29 settings under your fingers. Four push encoders reach the digital settings. The two rows of pots group Shape A/B, B Ratio and MOD 1, C Ratio and MOD 2, the resonators, tone and drive. The screen explains inactive controls on touch. For example, turning C Ratio while EXT MOD is patched explains why C is idle.

In the simulator, a dim fader strip means the current routing or monitor blocks that level. Move the fader to see why. **Osc Bus 0%** groups A, B and AB on Levels. Press **PATH** and turn **encoder 3** up. A closed gate leaves the lights steady. See [the sound guide](../../FORGE.md#sound-bank) for the other cases.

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

## Signal switches

| Lever | MOD | AB | NOISE | RES | TONE | DRIVE | Assumed closed contacts |
|---|---|---|---|---|---|---|---|
| Up | C to B | Ring | Audio | Parallel | EQ | Before delays | 2 and 3 |
| Centre | C to A | Difference | A phase | Series | Bypass | Before Tone | Both open |
| Down | A to B | Fold | Wet only | Cross feedback | VCF | After Tone | 2 and 1 |

Use the [Dailywell DW2 drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf) with pin 1 toward the top in front view. Orient the shared DW9 land pattern 180° for that pad order. DW9 has a momentary end. Specify DW2 for three maintained positions. Confirm the table on a loose part with a meter. Read both throws with pull-ups and common to ground. Debounce in the controller before changing the DSP route. Reject both contacts active. Check centre dwell during a fast throw and test the 5 ms audio crossfade separately.

## Patch bay

CV 1–4 follow the [shared recall rules](../../../PANEL-DESIGN.md#playing-patching-and-recall). The printed assignments work at power-up with no menu or preset required.

| Jack | Printed target | How to hear it |
|---|---|---|
| CV 1 | PD A | Open A and start from a sine |
| CV 2 | PD B | Open B, or let its shaped waveform modulate A |
| CV 3 | Fold | Set AB to Fold and raise AB |
| CV 4 | Drive | Enable the Drive path and feed it a signal |

The four attenuverters start at +35%. The CV screen shows each printed target, any override, the source, voltage and signed depth. **Reset CV 1–4** in the jack editor restores all four printed destinations and depths without disconnecting the cables. **Chord targets** puts Chord, Inversion, Spread and B interval on the four jacks while keeping the current amounts.

The browser remembers assignments and depths separately from sounds. Module, Modulation, Follow, slot recall and Init leave the four jacks alone. Only explicit browser auditions can supply the example patch. Test voltages and live cable connections are session inputs.

The 28 sockets provide 22 inputs and six outputs. The nine dedicated CV destinations share their ranges with the panel. Tap **CV 1–4** to connect [Rastouille](../../prototypes/forge.html?rastouille=1#four-hands). The ±5 V range models its outputs. Analog front ends, pitch calibration and jack detection remain to be designed.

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

**Modulation.** Press **CV** twice. Turn 1–4 for slot, source, destination and signed depth. Press 1 for the full matrix. Eight slots can share a source or add together at one destination. Each LFO sends one waveform everywhere. Press ENV and hold SHIFT to change it. The editor offers **Mod slots** and **Edit LFOs**. All four CV inputs remain available.

**Manual power-up study.** [Start without a preset](../../prototypes/forge.html#instrument). The simulation starts its physical controls at initial positions and remembers encoder settings, modulation slots, harmony, both LFOs, envelopes and strike choice when this page is hidden. File, live audio, incoming pitch and the other external connections stay out of that memory. The hardware concept has no program selector. Browser examples and A–D storage remain available for testing.

**Browser example recall** moves the simulated controls to the patch. Enable **Pickup** to leave physical positions unchanged. A stored patch immediately controls the audio. Move a pot or fader through its saved value to take over. The display shows the direction during pickup. A star beside a route means the lever differs from the patch. The next change of detent takes over. The player’s Align button simulates matching the remaining controls by hand. Direct entry and the browser’s position selectors simulate manual adjustments. The nine channel meters live on the Levels screen.

## Digital Recall

The [patch book](../../prototypes/patch-book.html#forge) lists the digital edits, physical positions and performance inputs for all 432 browser examples across Forge and BAMBAM.

[Open Recall](../../prototypes/forge.html#recall). Try **Motion → Wobble** with A up and Tone on. Patch a CV into Drive and hold encoder 2 while a loop plays. Release to compare. The cable continues controlling Drive.

Hold or latch **SHIFT** and tap **VOICE** to open Recall. Tap VOICE again to leave. On the enlarged screen, slide or press the four bottom fields. No additional panel key is needed.

| Encoder | Turn | Press |
|---|---|---|
| 1 · Scope | Choose All or one block | Switch between All and the first block |
| 2 · Sound | Browse without changing the sound | Press to load. Hold to audition with the live inputs and release to restore. |
| 3 · Timing / Protect | Choose timing or one protection group | Toggle Next / Now or switch that protection on or off |
| 4 · User slot | Choose one of eight slots for this scope | Cancel a cue, otherwise swap the last change back and forth. Hold then press again to save or overwrite. |

Each scope has its own eight browser-local user slots after the starters. A slot contains a complete digital snapshot of its scope. Protections apply when reading it. Turn 3 to review the protections before recalling exact values. A different encoder cancels save confirmation. Leaving Recall cancels an outstanding cue. The screen suggests up to two actions if a layer or effect needs attention.

| Scope | Digital settings | Starters |
|---|---|---|
| All | One choice per block | Neutral, Foundry, Undertow, Cathedral, Hoist, Blackout, Demolition |
| Voice | Banks, XMOD, phase, PD, Mod Wave, Fold, B Fine, Sync, unison, spread and bend | Classic, Reese, Phase, Growl, Formants, Sync, Hoover, Fold, Hammer, Throat, Hinge, Reverse, Chopper, Press, Knock |
| Body | Noise colour and length, body model, damping or shape and detune, R2 Regen, Q and band linking | Clean, Wood, Steel, Glass, Pipe, Scream, Spring, Abyss, Pressure, Throat, Skin, Crush |
| Harmony | Ratio scale, chord, inversion, voicing, stretch and custom intervals | Off, Power, Minor, Major, Suspended, Diminished, Tritone, Minor 7, Minor 9, Cluster, Custom |
| Motion | ENV 1–2, LFO 1–2, VCA sources and eight editable modulation slots | Static, Pluck, Wobble, Growl, Kick duck, Rise, Fall, Split VCA, Snap |
| Routing | Osc Bus, Upper trim, AB mix, B mute and Drive bypass | Parallel, Crossfade, Carrier |

**Tune** preserves transpose. **Levels** preserves Upper trim and Osc Bus. **Paths** preserves the B mute and Drive bypass. All protections start on. To let Carrier mute B, select Paths on encoder 3 and press to unlock it. The six physical levers, faders, pots, monitor taps, pattern, test signals, cable sources, assignments and depths stay live. Next applies at the rising gate in the audio engine. Stopped, held and one-shot voices load immediately.

**Try it from the panel.** Hold SHIFT and press VOICE. Choose **All → Demolition** to load Knock, Pressure and Snap together. Trigger low notes. Raise A, Sub and R1, bring Wet above halfway and turn up Drive. Choose **Motion → Snap** alone to put the two kick envelopes and five modulation slots on your own oscillator setup. The physical controls and four jack assignments stay put.

The six Voice starters from Hammer through Press cover all six types on each path. Raise MOD 1 and MOD 2 to hear them. For the programmed knob positions and patterns, try the [36 full examples](../../prototypes/forge-modulation.html#bank).

The **Init** button uses PM on both paths, Classic on A and B, Mod Wave at 100%, Osc Bus at 70%, Damp at 42% and R2 Regen at 55%. Browser example 001 keeps its original values for reproduction. The 228 examples and browser slots A–D remain separate from this page.

## Parts for a first fit

The [Forge and BAMBAM display study](docs/displays.md) compares the original screens with three higher-density candidates. It includes a printable size comparison and a Teensy 4.1 bench plan. The table below retains the original fit reference.

| Qty | Candidate | Trial opening | What to check |
|---:|---|---|---|
| 14 | [Alpha 9 mm T18](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) single B10K with [Stubby](https://www.thonk.co.uk/shop/stubby-knobs-t18/) Ø9.85 | Ø7.2 | Alpha_T18_single with 9.60 bracket pitch, pins to the left. Check shaft length, pointer index and 280° simulated sweep against the stops. |
| 9 | [Alpha RA2045F-20](https://www.thonk.co.uk/wp-content/uploads/2019/05/RA_c3_a2_c2_96_c2_a1_c3_a2_c2_96_c2_a145F-2303679.pdf) linear, 20 travel, with [black Sifam soft-touch 3/02/LK070 02](https://www.thonk.co.uk/wp-content/uploads/2019/06/sifam-slider-cap-datasheet.pdf) | 2.8 × 27.6 | Trial the [clickless B50K version](https://www.thonk.co.uk/shop/alpha-sliders/) and [push-on cap](https://www.thonk.co.uk/shop/sifam-slider-caps/) on a 6 × 2 blade, long side along the slot. Check the lever length, cap seating, diffused LED and ADC settling on a sample. |
| 6 | [Dailywell DW2](https://www.thonk.co.uk/shop/sub-mini-toggle-switches/) SPDT ON–OFF–ON | Ø5.2 | Two nuts, washer and anti-rotation trial. The supplier shows a keyed cutout. The trial round opening follows Doseur. Check rotation under load. |
| 4 | [Bourns PEC12R-3220F-S0024](https://www.bourns.com/docs/product-datasheets/pec12r.pdf) push encoder with [Sifam Ø10 D knob](https://www.thonk.co.uk/shop/sifam-soft-touch-encoder-knobs/) | Ø9.5 | Follow [Tapage](../../../clocks/modules/tapage/hardware/README.md). Check M9 bushing, support, push stroke and shaft depth. |
| 9 | [Thonk low-profile LED switch](https://www.thonk.co.uk/shop/low-profile-led-buttons/) yellow, Ø5.5 actuator | Ø6.1 | Use the Tapage footprint including reliefs. Check travel with cables in place. |
| 28 | [PJ301M12 Thonkiconn](https://www.thonk.co.uk/shop/thonkiconn/) switched mono | Ø6.4 | Sleeve toward the top rail. Verify tip, normal, barrel relief and nut. Allow Ø10 plug heads. |
| 1 | [Newhaven NHD-4.3-480272EF-ASXP](https://newhavendisplay.com/content/specs/NHD-4.3-480272EF-ASXP.pdf#page=4) | 95.04 × 53.86 | The proposed window follows the active area. Check bezel tolerances, flex exit, viewing angle and cradle. Screen expansion is a browser aid. |

## Full-size test

Print A4 landscape at 100% and check the 50 mm bar. The 274.02 × 128.50 face uses four horizontal 5 × 3.25 rail slots at X 7.50 and 266.58, Y 3 and 125.5. Reserve the rear top band at X 20–51, Y 2–6 for the future faceplate ID and revision. The illustrated 1.6 mm plate uses black mask, white lettering and gold marks. The openings are provisional.

1. The nine faders sit on 12 mm centres, from X 10.5 to 106.5. The 6.4 mm cap bodies leave 5.6 mm between them. The 7.4 mm centre bands leave 4.6 mm when aligned. Place three caps at mid travel and sweep only the middle one with a fingertip. Repeat at each stop and with the other caps staggered. The 10 mm rear reserves leave 2 mm between adjacent faders.
2. Place real knobs and plugs on the assembled sheet. The pots use a 23.2 × 20.1 mm grid with at least 10.25 mm between knob edges. Encoder caps leave 10.50 mm. The tightest plug gap is 2.98 mm. Test the switches with faders at full travel and reach the lower pots with both jack rows full.
3. Start with a 10 mm PCB-to-panel gap as on Tapage. The fader case is 7 mm high. A 15 mm lever projects about 10.4 mm through a 1.6 mm plate. Check the cap socket against the resulting height and try a support under the panel before committing to one PCB plane.
4. Verify the 0.60 mm rear gap between stacked jack reserves. The 105.5 × 67.2 display case has 0.95 mm to the encoder reserves and 0.50 mm to the top of the centred 110 mm card. Route a real flex mockup before fixing the connector location.

The checks cover the nominal front and rear projections. No electronic layout, native DRC, tolerance stack, measured fit or fabrication release exists yet.

## Rebuild

Run from the repository root with Chrome, Playwright, Python 3.11+, Pillow, ReportLab and pypdf. The player defines all axes. The CSV records each centre (x, y), front envelope (w, h), cutout (cw, ch) and rear reserve (rw, rh) shifted by (dx, dy). All entries use millimetres. Fader envelopes include the full stroke. The first command also rebuilds the parameter tables from the player, starting at the Faders heading. Omit `--write` to check both maps.

```sh
node voices/modules/forge/panel.cjs --write
python3 voices/modules/forge/fit.py
node voices/prototypes/tests/forge-panel.cjs
node voices/prototypes/tests/forge-routing.cjs
python3 rack/tools/panels.py forge
python3 rack/tools/catalog.py
python3 rack/tools/docs.py forge
```
