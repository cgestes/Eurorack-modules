# Forge

[Play the 54 HP rack](prototypes/forge.html) · [Parameter map](modules/forge/docs/parameters.md) · [See the panel](prototypes/media/forge-panel.png) · [Open the editor](prototypes/forge.html#editor) · [Hear Mod Wave](prototypes/media/forge-pm-wave.wav) · [Hear four sounds](prototypes/media/forge-expanded.wav) · [Original six patches](prototypes/media/forge-six-patches.wav) · [Chimère](prototypes/chimere.html)

Press **Play loop** to hear **Neuro · Split pulse**. A starts as a triangle. B starts as a pulse. Turn **Shape B** between 75% and 100% and watch the pulse narrow. Press **WAVE** until **XMOD** appears. Sweep **Mod Wave** with encoder 3 to change the waveform bending A’s phase. Switch on **Follow module selection** for complete patches. Leave it off to keep your current CV connections as you change sounds.

**On iPhone**, turn the phone sideways in Rack and tap **Loop** above the screen. In portrait, tap **Play loop**. Adjust media volume while it runs. If the meters move but there is no sound, check which speaker or headphones are selected. Try opening the link directly in Safari and switching Silent Mode off. **↓ WAV** saves two bars of the selected monitor for playback outside Forge. **↓ One shot** saves [a single hit](#download-a-one-shot).

Forge and the wavetable study request the browser’s [playback audio session](https://developer.mozilla.org/en-US/docs/Web/API/AudioSession/type) on Play to address [iOS muting Web Audio in Silent Mode](https://bugs.webkit.org/show_bug.cgi?id=237322). Stop returns to automatic routing. Live EXT IN also uses automatic routing so the browser can connect the microphone. Browsers without session selection keep their usual audio route.

## Playing with digital blocks

The [patch book](prototypes/patch-book.html#forge) lists the digital edits, physical positions and performance inputs for all 432 examples across Forge and BAMBAM. [Hear the 36 cross-modulation patches](prototypes/forge-modulation.html#bank) and use Compare in Forge to inspect their settings.

[Open Shift + Voice](prototypes/forge.html#recall) for seven whole-voice starters and independent Voice, Body, Harmony, Motion and Routing blocks. **Turn 1** for scope and **turn 2** for sound. **Hold 2** to audition over live gates or **press 2** to load. **Turn and press 3** for Next / Now and Tune, Levels or Paths protection. **Press 4** to cancel or compare. **Hold 4 then press again** to save. Press VOICE to return. See the [complete list](modules/forge/README.md#digital-recall) and [Motion routings](modules/forge/docs/parameters.md#shift--voice).

Each block keeps eight local slots. These leave physical positions and all cable assignments in place. The complete examples below are a separate browser audition bank.

## Sound bank

[Browse all 228 sounds](prototypes/forge.html#sounds) · [Hear 12 examples in 33 seconds](prototypes/media/forge-128.wav) · [Play one shots](prototypes/forge.html?shot=1#detonator) · [Download one shots](prototypes/forge.html?download=1)

Use **Find a sound** below the panel or open **Guide**. Search by program number, family, name, body, waveform or CV route. Try **kick envelope**, **C ratio**, **Hollow** or **cross feedback**. Each result includes a playing tip. In landscape, **More** also has the numbered menu and previous and next arrows.

- **Sound + CV** loads the instrument and its modulation. Your notes, external source, Hold and monitor stay in place.
- **Module only** keeps the current CV routes, LFOs and Strike source. Loading a module this way turns Follow off.
- **Example** includes the suggested pattern, Hold, Voice monitor and any built-in example input. Connected file and live inputs stay in place. The [sound bank link](prototypes/forge.html#sounds) starts here.

Programs 001–180 keep their numbers. Programs 029–128 use the original 47 controls and 38 CV destinations, including the 14 destinations that previously had no factory routes. The bank uses LFO cycles from half a beat to eight beats and all three Strike sources. Some switch positions make no audible difference on a given sound, for example MOD with the oscillator bus silent.

| Programs | Family | Starting points |
|---|---|---|
| 001–028 | Originals | [First oscillator](prototypes/forge.html#001), Reese, growls, metallic hybrids, wavetables, Phase bite and the [eight contrasting patches](#eight-more-patches) |
| 029–053 | Atmospheres | [Drones](prototypes/forge.html#029), [pads](prototypes/forge.html#034), [choirs](prototypes/forge.html#039), [machines](prototypes/forge.html#044), [textures](prototypes/forge.html#049) |
| 054–078 | Transitions | [Risers](prototypes/forge.html#054), [falls](prototypes/forge.html#059), [sirens](prototypes/forge.html#064), [chops](prototypes/forge.html#069), [impacts](prototypes/forge.html#074) |
| 079–103 | Hardcore leads | [Anthems](prototypes/forge.html#079), [hoovers](prototypes/forge.html#084), [screeches](prototypes/forge.html#089), [acid](prototypes/forge.html#094), [rave keys](prototypes/forge.html#099) |
| 104–128 | Processors | [Punch](prototypes/forge.html#104), [tanks](prototypes/forge.html#109), [formants](prototypes/forge.html#114), [gates](prototypes/forge.html#119), [drive](prototypes/forge.html#124) |
| 129–140 | Harmony | [Iron fifth](prototypes/forge.html#129), [Velvet concrete](prototypes/forge.html#135), [Neon rain](prototypes/forge.html#136), [Outside air](prototypes/forge.html#138), [Split third](prototypes/forge.html#139) |
| 141–146 | Motion | [Double spring](prototypes/forge.html#141), [Long exposure](prototypes/forge.html#142), [Kick vacuum](prototypes/forge.html#143), [Relay chatter](prototypes/forge.html#146) |
| 147–152 | Four inputs | [Four hands](prototypes/forge.html#147), [Inversion wheel](prototypes/forge.html#148), [Stretch marks](prototypes/forge.html#149), [Scrap magnet](prototypes/forge.html#152) |
| 153–156 | Operators | [Fold pair](prototypes/forge.html#fold-pair), [Steel seam](prototypes/forge.html#steel-seam), [Rectifier](prototypes/forge.html#rectifier), [Cold weld](prototypes/forge.html#cold-weld) |
| 157–160 | Patch cables | [Counterweight](prototypes/forge.html#counterweight), [External teeth](prototypes/forge.html#external-teeth), [Reset drill](prototypes/forge.html#reset-drill), [Borrowed tank](prototypes/forge.html#borrowed-tank) |
| 161–180 | Wavetables | [Slipstream](prototypes/forge.html#slipstream), [Blue hour](prototypes/forge.html#blue-hour), [Jaw spring](prototypes/forge.html#jaw-spring), [Arc runner](prototypes/forge.html#arc-runner) |
| 181–216 | Cross modulation | [All 36](prototypes/forge-modulation.html#bank), [Back pressure](prototypes/forge.html#back-pressure), [Throat drill](prototypes/forge.html#throat-drill), [Foundry line](prototypes/forge.html#foundry-line) |
| 217–224 | Mean kicks | [Browse eight kicks](prototypes/forge.html#kicks) or [step through the WAVs](prototypes/forge.html?download=1#wrecking-crew) |
| 225–228 | Body voices | [Hydraulic lock](prototypes/forge.html#hydraulic-lock), [Bad language](prototypes/forge.html#bad-language), [Wire drum](prototypes/forge.html#wire-drum), [Clinker](prototypes/forge.html#clinker) |

**Processors** take two signals. Strike provides a built-in percussive input. EXT IN can take BAMBAM, the test saw, a file or live audio. Lower Strike to zero to process only the external source. Select Voice to leave the direct kick out of the mix. In [Keyhole](prototypes/forge.html#keyhole), the note envelope opens EXT IN. In [Side door](prototypes/forge.html#side-door), the kick closes it.

**Try [Keyhole](prototypes/forge.html#keyhole).** Start the loop and raise A. Lower A and raise AB on its own. The operator takes both oscillators before their faders. Programs 104–128 and 024, 047, 052, 055, 060 and 072 start with A, B and AB at zero and their shared **Osc Bus at 35%**. Their examples sound the same until you move a fader.

**When a fader looks dim**, move it to read the reason on the screen. In fullscreen the same hint appears over the jacks. You can set a dim fader in advance. It keeps its setting when the path opens.

| What you see | What to try |
|---|---|
| A, B and AB dim together, **Osc Bus 0%** on Levels | Press **PATH** and turn **encoder 3** up. |
| B and AB dim | Press **PATH**, hold **SHIFT** and tap **encoder 1** to restore B. B’s own fader only changes its direct level. |
| A and B dim, AB lit | In **Fade**, AB at 100% replaces both direct signals. Lower AB or choose **Add** on XMOD with SHIFT + 4. |
| **Raw A**, **Raw B** or **AB** solo | Select **Voice** to hear the final mix. These solos tap the sound before the faders. **Osc** lets you hear the fader mix before Osc Bus. |
| R1 and R2 dim | Raise **Wet** or monitor **Res Out** to hear the return directly. A patched **RES IN** replaces the internal send. |
| **EXT IN** dim or **Tone off** | Connect an input or load a file for EXT IN. Select EQ or VCF on the Tone lever to use the three shared pots. |
| **Waiting for gate** or **Waiting for kick** | Check the selected VCA and envelope trigger on **ENV**. A rest leaves the fader lights steady. A control with nonzero CV depth can move away from its stop, so the panel keeps that path lit. |

The [sampler](prototypes/media/forge-128.wav) uses the linked Voice examples at −22 LUFS per take. These gain adjustments apply only to the recording.

| Start | First take | Second take | Third take |
|---|---|---|---|
| Atmospheres | 0.00 s [Underpass](prototypes/forge.html#underpass) | 2.52 s [Vespers](prototypes/forge.html#vespers) | 6.07 s [Pressure valve](prototypes/forge.html#pressure-valve) |
| Transitions | 9.62 s [Launch rail](prototypes/forge.html#launch-rail) | 12.14 s [Two tone](prototypes/forge.html#two-tone) | 15.05 s [Glass floor](prototypes/forge.html#glass-floor) |
| Leads | 17.96 s [High water](prototypes/forge.html#high-water) | 20.48 s [Arc flash](prototypes/forge.html#arc-flash) | 22.44 s [Solvent](prototypes/forge.html#solvent) |
| Processors | 25.32 s [Water tower](prototypes/forge.html#water-tower) | 28.23 s [Talkback](prototypes/forge.html#talkback) | 31.11 s [Black box](prototypes/forge.html#black-box) |

## Harmony and modulation

[Hear six patches](prototypes/media/forge-harmony.wav) · [Four hands with Rastouille](prototypes/forge.html?rastouille=1#four-hands) · [Full parameter ranges](modules/forge/docs/parameters.md#harmony-and-cv)

The 20.31 s sampler plays Iron fifth at 0.00 s, Neon rain at 2.52 s, Double spring at 6.39 s, Relay chatter at 9.24 s, Four hands at 12.40 s and Stretch marks at 17.52 s. Each take uses Voice at −22 LUFS, with the original pattern and modulation.

**Patch without a preset.** Open [Forge with Rastouille](prototypes/forge.html?rastouille=1). CV 1–4 normally control PD A, PD B, Fold and Drive at +35%. Open A and B. For CV 3, set AB to Fold and raise its fader. On the CV page, turn for signed depth, SHIFT + turn to reassign, or press to go back to that jack’s printed target at the current depth. The screen shows the printed and active targets together when they differ.

**Player setup.** Tap a CV jack or the corresponding screen row. **Chord targets** maps all four to Chord, Inversion, Spread and B interval. **Reset CV 1–4** restores the printed targets and +35% depths. Both keep the cables connected. **Unplug all** leaves the assignments and amounts intact. Changes to assignment and depth are remembered on this browser, independently of any sound. There is no assignment preset bank.

**Try the four jacks.** Play [Four hands](prototypes/forge.html#four-hands). One held root feeds the whole voice. LFO 1 chooses the chord, LFO 2 changes inversion and the two kick envelopes control Spread and B interval. Listen to Sub alone to hear the pitch that stays put. Switch back to Voice and tap a numbered CV jack. **Patch Rastouille 1–4** replaces the internal sources with the actual outputs of the embedded [Rastouille player](../modulation/prototypes/Rastouille.html). **Edit Rastouille** opens its Contours patch. Try Free run or CV lab. The two clocks are independent. Unplug all to hear the base chord or open Four hands again to restore its example cables.

Two other live patches use the same four outputs. [Inversion wheel](prototypes/forge.html?rastouille=1#inversion-wheel) starts at a minor seventh and gives the second output nearly two inversions of travel. [Scrap magnet](prototypes/forge.html?rastouille=1#scrap-magnet) routes the four outputs to B Fine, Spread, Gap and Bands.

**Choose the notes.** Open [Harmony & CV](prototypes/forge.html#harmony) below the panel. In landscape tap a numbered CV input and choose Harmony. On VOICE, tap SHIFT and press encoder 1. Choose Musical on B Ratio for semitone intervals or Harmonic for frequency ratios. A and B keep independent shapes, levels, phase distortion and fine detuning on B. The chord offsets below apply to A. B and the C modulator follow each A in the stack. The resonators and Sub keep tracking the incoming note. Off restores Unison.

| Stack | Semitones | Stack | Semitones |
|---|---|---|---|
| Power | 0, 7, 12 | Tritone | 0, 6, 12 |
| Minor | 0, 3, 7 | Minor 7 | 0, 3, 7, 10 |
| Major | 0, 4, 7 | Minor 9 | 0, 3, 7, 10, 14 |
| Sus2 | 0, 2, 7 | Cluster | 0, 1, 2, 6, 7 |
| Diminished | 0, 3, 6 | Custom | Two to five editable offsets |

**Shape the movement.** Each ENV runs as a gate-triggered AD or ADSR, or a one-shot AD on each kick. Choose an envelope for Amplitude to hear release after a gate. For an independent, slower sweep, set an LFO to Hz, then change its phase and skew. Both LFOs, both envelopes, note decay and the kick envelope remain available in **+ Slot** even when all four jacks are busy. Each can drive several destinations at different signed depths. Inputs shows the source curves. The LCD CV view includes the four cable voltages.

**Two LFOs.** Press ENV and hold SHIFT for both wave and rate pairs. In the editor, **Edit LFOs** opens the same two generators. Each has a clock in beats or Hz. Set Restart to Pattern to lock phase to the beginning of each loop, Gate or Kick to retrigger on a hit, or Free to run continuously.

**Eight shared slots.** Press **CV** for the jacks and **CV** again for the slots. Turn 1 to choose a slot, 2 for its source, 3 for the destination and 4 for signed depth. Press 1 to see the matrix. On the enlarged screen tap a row to select it or drag for depth. SHIFT + press 4 clears the row. The editor’s **Mod slots** opens the same matrix.

Try [Underpass](prototypes/forge.html#underpass). LFO 1 raises B Fine by 4% while pulling Wet down by 9%. Change its wave or rate and both follow. LFO 2 moves PD A by 12% independently. Try adding ENV 1 to Wet in slot 4. Both movements add before the final limit.

[Audition the 30 redesigned sounds](prototypes/forge.html#reworked). In **Find a sound**, select **Reworked · 30** and **Example**. These programs previously used a third waveform. Their new arrangements keep the destinations and use two LFOs. The affected programs are 029, 031–044, 046–053, 067, 071–072, 086, 108, 115 and 117.

**Earlier A–D saves.** Forge reuses an exact LFO match or puts an older waveform on a free LFO. If neither is possible, the slot keeps its target and depth with the source off. A warning identifies the missing wave or any routes beyond the limit of eight. The earlier browser storage stays intact.

**Recall and export.** XMOD and Harmony follow Module. The amplitude source, generator settings and eight internal slots follow Modulation. Module, Follow, Modulation, Store A–D, Compare and Init keep the four live jacks independent. Direct listening links and the browser’s **Example** option can demonstrate the cable layouts of 147–152 without saving those layouts as your own. The embedded Rastouille patch and its live voltages remain external. Its four ±5 V outputs reach Forge at browser timer speed, roughly every 16 ms. Use the built-in generators for faster shapes. With a live route, start playback and use **Record 2 bars** or **Record hit**. The browser records what arrives. A standalone Forge file plays all 228 sounds without a connection. To patch the external player offline, keep the two prototype folders in their original relative locations.

## Kicks and bodies

[Play Wrecking crew](prototypes/forge.html#wrecking-crew) and press Loop. The **Kick line** pattern plays eight gates on F1 at 190 BPM. Voice isolates Forge from the backing kick. These patches use no Strike, external audio or kick CV. The normal backing sidechain still ducks the clean Sub. Switch the backing kick off to hear it at full strength.

**Try it from the panel.** Hold SHIFT and press VOICE. Choose **All → Demolition** to load Knock, Pressure and Snap together. Trigger low notes. Raise A, Sub and R1, bring Wet above halfway and turn up Drive. Choose **Motion → Snap** alone to put the two kick envelopes and five modulation slots on your own oscillator setup. The physical controls and four jack assignments stay put.

ENV 1 controls the length of the hit. ENV 2 drops Tune and MOD 1 back to their resting values in 16–57 ms. Bend adds an independent sweep to the upper oscillators. Go to **BODY** to change the processor or lower Wet for a dry comparison. Leave the playing pattern in place to compare tails at the same tempo.

| Body | First hit | Second hit | Turn encoder 4 |
|---|---|---|---|
| Pressure | [217 Wrecking crew](prototypes/forge.html#wrecking-crew) hits hard in the chest. | [223 Backbreaker](prototypes/forge.html#backbreaker) brings in a second low resonance. | Spread the upper two bands. |
| Throat | [218 Broken jaw](prototypes/forge.html#broken-jaw) snaps shut. | [224 Furnace mouth](prototypes/forge.html#furnace-mouth) rasps above a low vowel. | Sweep U, O, A, E and I. |
| Skin | [219 Cold hammer](prototypes/forge.html#cold-hammer) strikes two tuned heads. | Lower R2 to hear the first head alone. | Brighten the higher modes. |
| Crush | [220 Kiloton](prototypes/forge.html#kiloton) folds the attack. | [222 Sawed off](prototypes/forge.html#sawed-off) leaves space for speedcore doubles. | Shift drive toward the top band. |
| Twin comb | [221 Bunker door](prototypes/forge.html#bunker-door) brings a fifth up behind the click. | Switch from Comb + to Comb − to change the overtones. | Darken the repeats. |

[Browse all 28 Body edits](prototypes/forge.html#bodies). Alongside the twelve additions, programs 040, 042, 046, 061, 062, 070, 074, 077, 083, 085, 090, 097, 102, 107, 134 and 137 have new bodies, return settings and level trims. Search by body name to compare it across families.

## Patterns and one shots

The sequencer now offers **16 editable two-bar loops**. The first seven are the original genre patterns. For the other nine, try these pairings. Release **Hold** to hear the note and gate lanes when switching manually from a sustained patch.

| Pattern | BPM | Try it |
|---|---:|---|
| Long arc | 96 | [Dusk](prototypes/forge.html?pattern=long-arc#dusk) sustains for almost five seconds. |
| Glass steps | 128 | [Cold glass](prototypes/forge.html?pattern=glass-steps#cold-glass) climbs through short broken chords. |
| Half-time slides | 142 | [Low tide](prototypes/forge.html?pattern=half-time-slides#low-tide) glides across wide intervals. |
| Factory floor | 158 | [Tin can](prototypes/forge.html?pattern=factory-floor#tin-can) sets a five-step note pulse against grouped kicks. Set Choke to Steps for four cuts. |
| Acid relay | 168 | [Solvent](prototypes/forge.html?pattern=acid-relay#solvent) alternates short gates and slides. |
| Broken roller | 176 | [Jaw lock](prototypes/forge.html?pattern=broken-roller#jaw-lock) skips across offbeat kicks. |
| Skyline | 186 | [High water](prototypes/forge.html?pattern=skyline#high-water) plays a high melodic line. |
| Reverse gallop | 212 | [Backdraft](prototypes/forge.html?pattern=reverse-gallop#backdraft) answers the kick on the offbeats. |
| Kick line | 190 | [Kiloton](prototypes/forge.html?pattern=kick-line#kiloton) fires once per beat. |

### Download a one shot

Tap **↓ One shot** when you hear a sound you like. On a phone in landscape it is under **More**. A strip opens along the bottom and the panel stays playable. [Open it directly](prototypes/forge.html?download=1).

- It starts with the first note of the pattern you were hearing, at its pitch, length and tempo. With Hold on it lasts two seconds.
- **‹ ›** step through the 228 sounds with their modulation and play each one. Processors bring their example input. Until you touch Gate, each sound sets its own length.
- **Note** runs from C1 to C2 and **Gate** from 50 ms to 8 seconds. The tail comes on top.
- **Save WAV** writes what **Hit** plays as 48 kHz, 16-bit mono, cut to the sound with a 5 ms fade. The name holds the program, sound and note, such as `Forge-013-Neuro-Split-pulse-F1.wav`.
- **Full level** raises the peak to −1 dB. Turn it off to keep the levels between takes.
- The monitor choice applies. Select Upper or Sub to save one part.

Close the strip to return to your pattern. With live input or Rastouille patched, the button becomes **Record hit** and saves the next hit as it happens.

### The One shot pattern

Choose **One shot** in the pattern menu or open [Detonator](prototypes/forge.html?shot=1#detonator), [Minor stab](prototypes/forge.html?shot=1#minor-stab) or [Steel lattice](prototypes/forge.html?shot=1#steel-lattice). Tap **Hit** to play. Each retrigger starts from a fresh oscillator and delay state. The first kick supplies Strike and kick CV. Entering from Rack selects Voice so the direct kick stays out. Returning to a loop restores the previous monitor, Hold, pitch and gate overrides.

**More** in landscape and **Inputs** in portrait expose 13 pitches from C1 through C2 and a gate from 10 ms to 8 seconds. On a computer play **A W S E D F T G Y H U J K**. Space repeats the pitch. Stop cuts the sound early. On a shot the gate also shapes the test saw, file or live input.

**↓ WAV** prints the first attack and decay at 48 kHz mono. It keeps up to 3.2 seconds, or 1.2 seconds past a longer gate, fades the final 10 ms and trims trailing silence with a 60 ms margin. With live input connected, **Record hit** retriggers and records the full length. Automatic stop releases the stream. Ordinary loop export still prints a warmed two-bar pass.

**Limits to keep in mind.** Stacked notes share one gate, one pitch sequence and one processing chain. A one shot captures at most 1.2 seconds after a gate of 2 seconds or more, so long releases and slow sweeps can extend beyond the recording.

## Eight more patches

[Hear all eight in 22.61 seconds](prototypes/media/forge-contrasts.wav) · [Play Backdraft fullscreen](prototypes/forge.html?fullscreen=1#backdraft)

The reel plays two bars of each sound through **Voice**, matched to −22 LUFS. The direct kick stays out of the recording. Its envelope still moves the synth. Switch the monitor to **Rack** to hear how the parts fit together with BAMBAM.

| Start | Play in Forge | Pattern | What to try |
|---:|---|---|---|
| 0.00 s | [Frenchcore · Backdraft](prototypes/forge.html#backdraft) | Frenchcore · 200 BPM | The kick ducks the saws so they swell between hits. Move the Osc Bus CV depth from −91% towards zero to hear the overlap. |
| 2.52 s | [Dubstep · Low tide](prototypes/forge.html#low-tide) | Dubstep · 140 BPM | A dark bass with a two-bar swell. Hold a note and bring B down to hear what the octave adds. |
| 6.07 s | [Brostep · Jaw lock](prototypes/forge.html#jaw-lock) | Brostep · 150 BPM | One triangle opens the oscillator bus and sweeps the vowel on every beat. Set LFO 1 to ½ beat to double the wobble speed. |
| 9.39 s | [Industrial · Steam pipe](prototypes/forge.html#steam-pipe) | Industrial · 172 BPM | A burst and a sustained hiss excite two tuned delays. Pull Noise down to leave just the strike ringing through them. |
| 12.30 s | [Speedcore · Needle](prototypes/forge.html#needle) | Speedcore · 250 BPM | An 8 ms bend and phase reset sharpen the attack. Raise Osc Bus to let the sound sustain through long gates. |
| 14.34 s | [Terrorcore · Redline](prototypes/forge.html#redline) | Terrorcore · 260 BPM | A rising pitch scoop runs into cross-feedback. Reduce MOD 2 to break the feedback between A and B. |
| 16.31 s | [Rave · Minor stab](prototypes/forge.html#minor-stab) | DnB · 174 BPM | Five detuned pairs play a minor third. Move B Fine from −86 to +14 cents for a major third. |
| 19.18 s | [Break · Cold glass](prototypes/forge.html#cold-glass) | Dubstep · 140 BPM | A high chime rings through two delays tuned a fifth apart. Tap Choke to cut off the tail. |

Each link opens its suggested pattern with **Follow** on. Tap **Loop**, then **More → ›** in landscape to try the next patch over the same notes. Switching patches manually keeps your pattern. For a hybrid, open **Editor**, leave Backdraft on the module and choose Jaw lock under **Modulation**. The beat now drives the saws in place of the kick.

## Phase distortion

[Play Neuro · Phase bite](prototypes/forge.html#pd) · [Hear the comparison](prototypes/media/forge-pd.wav) · [See the waveforms](prototypes/media/forge-pd.png)

Press **Play loop**. Both oscillators start with a sine. The note envelope sweeps PD A towards a saw on the attack. A triangle LFO moves PD B through hollow, square-like shapes. B is silent at its fader and bends A through Mod Wave. Lower **MOD 1** to hear A alone.

| Upper comparison | What changes |
|---|---|
| 0.00 s | Both PD controls at zero. B still phase-modulates A. |
| 2.76 s | PD A at +18% with note decay at +40% depth. Listen to the brighter attack. |
| 5.52 s | Add PD B at −66% with triangle at +16% depth. Listen for movement between attacks. |

Each take repeats the same two bars of DnB, matched to −22 LUFS. The player opens on **Voice**, which also includes the clean sub.

On **WAVE**, tap SHIFT to turn PD A and PD B together on encoders 1 and 2. Both run from −100% to +100%. Tap either Shape knob for a slider beside the bank preview, or use the editor for exact amounts. Either depth can be a modulation destination. The two base values belong to Module and their routes belong to Modulation.

**What it does.** PM moves the read position using another signal. PD bends the time spent in different parts of each cycle, after those offsets and before the waveform lookup. Positive PD speeds past the wrap. Negative PD speeds past both sine zero crossings. Try both on a sine, then switch to Vowel or Teeth without moving Shape. All fifteen banks and every unison pair use the same bend. The running phase, hard sync, C and the sub stay independent. The bend eases at high pitches and the wavetable reader uses the fastest phase speed to choose its harmonic limit.

## Six routing switches

[Open the routing panel](prototypes/forge.html#panel) · [See the panel](prototypes/media/forge-panel-routes.png) · [Hear both patches](prototypes/media/forge-routes.wav)

Press **Path** to see all six connections. Drag a metal toggle up or down, tap a printed position or use the arrow keys. Graph and Editor share the same selectors. Each of the six switches has its own 5 ms crossfade, so you can change another connection while the first one settles. The oscillators and delay memories keep running through all 81 combinations.

The [5.52-second comparison](prototypes/media/forge-routes.wav) plays the same DnB pattern through **Upper** twice. The links below open the full rack with each patch’s own pattern and modulation.

| Start | Patch | Try this |
|---:|---|---|
| 0.00 s | [Industrial · Arc weld](prototypes/forge.html#panel) | A and B bend each other. Drive hits before the delays. Pull Wet down to hear the attack without the noise in the crossed feedback tails. |
| 2.76 s | [Neuro · Cascade](prototypes/forge.html#cascade) | B, C and noise modulate A. Turn R1 down, then switch RES between Series and Parallel. In Series, R1 still feeds R2 before its fader. |

To isolate the effect of the switches, open [Split pulse with different wiring](prototypes/forge.html#routing) and listen at **Upper**. The [graph](prototypes/media/forge-routing.png) shows A ↔ B, Cross, Pre and Wet only. Choose **Reload** under Module to restore the original wiring while the pattern plays. The oscillator settings, levels and CV connections stay the same.

| Toggle | Up | Centre | Down |
|---|---|---|---|
| MOD | **C → B → A** sends C into B. | **B → A ← C** lets B and C modulate A independently. | **A ↔ B** sends the previous sample of A into B and parks C. |
| AB | **Ring** multiplies the shaped pair. | **Diff** rectifies A minus B and blocks DC. | **Fold** reflects the driven sum of A and B. |
| TONE | **EQ** uses Focus, Gap and Bands. | **Off** passes the wet blend unchanged. | **VCF** uses the same controls for frequency, Q and a continuous LP/BP/HP blend. |
| RES | **PAR** feeds both bodies in parallel. | **SER** feeds R1 into R2 before the R1 fader. | **XFB** feeds each return into the other. The combs use signed feedback. The other bodies limit the crossfeed. |
| DRIVE | **PRE** saturates Excite before the dry and body paths split. | **MID** saturates the Wet blend before Tone. | **POST** saturates after Tone. |
| NOISE | **MIX** adds noise to Excite. | **PM** sends noise to A’s phase. | **WET** feeds only the body input, after the dry split. Raise Wet to hear it. |

**MOD 1** always controls B → A. **MOD 2** follows the MOD lever. Both knobs and CV jacks keep their depths when you switch routes. On A ↔ B, both signals come from before the faders. Muting the B path stops the exchange.

**RES** changes the connections between the two body processors. The Ring tap hears the Wet blend. **DRIVE** moves saturation. The output filters and the Self PM tap always follow.

**Compare resonators.** Open the [resonator lab](prototypes/forge-resonators.html) and play **Water tower** on **Return**. Hold **C** for the current twin comb and release to hear **Skin**. Try **Steam pipe** with **Plate**, then **Split pulse** with **Pressure**. The lab replays the same send and CV through each design. Its Mix tap sits before Tone and the output stages. Plate and the compensated delay remain lab experiments. Forge keeps both original comb polarities alongside the four new bodies.

**Compare body processors.** Open the [Body tab](prototypes/forge-resonators.html#body) and play **Split pulse**. Hold **Dry** to hear the untreated voice or **Twin comb** for a smoother attack. Release to return to **Pressure**. Sweep Shape on **Throat** for vowels, try **Skin** on a BAMBAM punch and push **Crush** on **Teeth**. Switch from **Voice** to **Osc A** to isolate the modulated carrier. Tune, Shape, Pressure and Mix stay put as you switch. Body uses one processor at a time. Its Twin comb uses the original delay lines in parallel, a fifth apart.

**Try Fold pair.** Open [153](prototypes/forge.html#153), open XMOD, turn encoder 4 and compare Ring, Diff and Fold. The folder acts on the average of the two shaped waveforms, driven from 1× to 6×. Its output has a dedicated AB VCA and fader. Direct A, direct B and Sub stay independent. The former A × B level and Add/Fade control now work in all three modes. For the isolated operator, choose AB in Monitor.

**Sweep the filter.** In VCF, the three shared pots sweep 50 Hz–12 kHz, Q 0.58–8.74 and low pass through band pass to high pass. Switch back to EQ to hear the same positions and CV as centre, spacing and gain. This is one switchable stage. The clean sub skips it.

**Try separate envelopes.** Use ENV for the four VCA assignments. Set A to Gate, B to ENV 2, AB to ENV 1 and Sub to Gate. A slow B swell and a short folded attack can share one note. Turning B down leaves its PM contribution and the AB operator intact.

The switches belong to **Module**. Save them with **Store** and A–D or copy one setting at a time in **Compare**. Loading Modulation alone leaves all six in place. The original 17 sounds and saved patches without switch values use C → B → A, Parallel, Post and Audio.

## Signal flow

[Open Graph](prototypes/forge.html#graph) · [See the wiring as a PNG](prototypes/media/forge-graph.png)

Choose **Graph** beside Rack and Editor while a loop plays. Select any block to see its job, the DSP functions that implement it and the controls that affect it. Selecting a block leaves the sound alone. **Hear** switches the monitor to the named tap, which can be several stages downstream. The same monitor feeds WAV export. Choose **Rack** in the Monitor menu to restore the full mix.

- **Overview** shows audio in gold, control signals in mint and feedback in coral. Dotted grey paths are off. The lines show routing, so an open path can be quiet between notes. A white dot marks a soloed tap.
- **Focus** lets you walk from a block to its inputs or destinations. This is the starting view on a phone.
- **Modulation** follows pitch, gate, note onset, choke and each patched CV. Tap a destination to inspect the function it controls. Stopped values show the base settings. During playback the readouts include CV.

Try **Follow module selection** with **Brostep · Hollow**. Follow B → A and listen at Osc. B bends A even with its own fader at zero. Switch to **Industrial · Teeth**. Now both direct faders are down and the oscillator sound comes from **A × B**. Follow that product through Excite, then switch between **Excite** and **Ring** to hear what the parallel delays add.

To trace BAMBAM, select its block in Focus. **Strike** emphasises kick transients and **EXT IN** can feed the full kick through the voice. **Direct kick** joins the Rack mix after processing. Turn the direct level down to remove the dry kick while keeping the sends and sub ducking.

## Oscillator modulation study

[Play all 36 presets](prototypes/forge-modulation.html#bank) · [Download the 1 min 51 s WAV](prototypes/media/forge-cross-modulation.wav) · [Compare individual modes](prototypes/forge-modulation.html)

Programs **181–216** cover every pairing of six modulation types. The first name is B → A. The second follows the MOD lever. Use the arrows to skip between examples and **Open** to play the current patch in Forge. The reel plays two bars of each patch through Voice at −22 LUFS per example. In the player, choose **Cross modulation** and **Example** in Find a sound to load the intended pattern.

Press **WAVE** until **XMOD** appears. Turn encoders 1 and 2 to choose the types, then raise MOD 1 and MOD 2. Try each knob alone. To hear the second send through B in a serial patch, turn up Mod Wave and MOD 1 or raise OSC B directly. Programs 001–180 and older saves start with PM on both sends and a sine on C.

| Type | What the signal changes | Try |
|---|---|---|
| PM | Offsets the phase used to read the waveform. | [Copper winding](prototypes/forge.html#copper-winding) |
| Scan | Moves the target’s Shape position by up to half a bank in either direction. | [Jaw motor](prototypes/forge.html#jaw-motor) |
| PD | Bends the phase within a cycle, adding to the target’s PD setting. | [Teeth marks](prototypes/forge.html#teeth-marks) |
| TZFM | Changes oscillator speed and runs the cycle backwards when the frequency crosses zero. | [Double reversal](prototypes/forge.html#double-reversal) |
| AM | Moves gain between silence and twice the original level at full depth. | [Stutter gate](prototypes/forge.html#stutter-gate) |
| Fold | Varies the drive of a wavefolder on the target oscillator. A single send spans 1× to 6×. | [Foundry line](prototypes/forge.html#foundry-line) |

In **Foundry line**, C folds B and B folds A. Lower AB to hear only the oscillators and their processing. Raise it to mix in the separate folded sum. The AB Fold encoder controls this third folder. In **Throat drill**, switch C between LFO and audio to move from a slow sweep of B to audio-rate scan. EXT MOD replaces C in both forward routes. Self PM always feeds the filtered upper path back to A’s phase.

The [25.6-second comparison](prototypes/media/forge-modulation.wav) plays Riddim Growl II at Deep. Each take lasts 3.2 seconds at −22 LUFS. In order, you hear dry A, PM, Scan, PD, TZFM, AM, PM with C scanning A, then Fold. The interactive page includes Vowel and Flange Squeeze and two depths per carrier for 48 takes. Tap **↓ WAV** to save any take.

## Wavetables

In **Find a sound**, select **Wavetables** and **Example** to recall the suggested pattern. The first sound of each pair plays the table on A. The second uses B as a voice, phase modulator or input to the A × B processor. Turn Follow off to keep your modulation when switching sounds.

| Table | Carrier A | Oscillator B |
|---|---|---|
| Flange Squeeze | [161 · Slipstream](prototypes/forge.html#slipstream) | [162 · Tin veil](prototypes/forge.html#tin-veil) |
| CZ Resonance | [163 · Acid wick](prototypes/forge.html#acid-wick) | [164 · Porcelain](prototypes/forge.html#porcelain) |
| Talk Formants | [165 · Short answer](prototypes/forge.html#short-answer) | [166 · Radio ghost](prototypes/forge.html#radio-ghost) |
| Drawbars | [167 · Blue hour](prototypes/forge.html#blue-hour) | [168 · Chime teeth](prototypes/forge.html#chime-teeth) |
| Sine Burst | [169 · Pin drop](prototypes/forge.html#pin-drop) | [170 · Rotor bass](prototypes/forge.html#rotor-bass) |
| Riddim Growl | [171 · Low argument](prototypes/forge.html#low-argument) | [172 · Underbite](prototypes/forge.html#underbite) |
| Tanh Body | [173 · Warm piston](prototypes/forge.html#warm-piston) | [174 · Slow current](prototypes/forge.html#slow-current) |
| Flange Chain Damped | [175 · Chain brake](prototypes/forge.html#chain-brake) | [176 · Wire mill](prototypes/forge.html#wire-mill) |
| Riddim Growl II | [177 · Jaw spring](prototypes/forge.html#jaw-spring) | [178 · Split tongue](prototypes/forge.html#split-tongue) |
| Saw Teeth | [179 · Concrete heel](prototypes/forge.html#concrete-heel) | [180 · Arc runner](prototypes/forge.html#arc-runner) |

[Compare the banks](prototypes/forge-wavetables.html) or [hear the 17.5-second reel](prototypes/media/forge-wavetables.wav). Each pair starts with Classic and repeats the same two bars through a wavetable. The study plays the Upper output alone, matched to −22 LUFS per take. **Fixed** holds Shape at 50%. **Scan** brings back the patch’s Shape CV. Use the left and right arrow keys to step through fourteen banks during playback. Press M for motion and Space to play or stop.

| Direct link | Path | Shape CV | What to listen for |
|---|---|---|---|
| [DnB · Vowel](prototypes/forge.html#vowel) | A through the oscillator bus | Sine ±43% on A | Two clusters of harmonics move over the fundamental. Try the same movement with Classic. |
| [Brostep · Hollow](prototypes/forge.html#hollow) | B → A phase modulation | Triangle ±44% on B | Both B and A × B are down. Lower Mod Wave to isolate the effect of B’s odd harmonics. |
| [Industrial · Teeth](prototypes/forge.html#teeth) | A × B through the twin resonators | Note decay +48% on B | Both direct faders are down. B Fine moves the metallic overtones. |

**Try the Eurozic banks** in three roles. On A, [Flange Squeeze](prototypes/forge.html#vowel-5-scan) sweeps notches, [Talk Formants](prototypes/forge.html#vowel-7-scan) articulates vowels with quiet gaps and [Riddim Growl](prototypes/forge.html#vowel-10-scan) adds a rough bass voice. Use [Tanh Body](prototypes/forge.html#vowel-11-scan) for a steady fundamental and increasing saturation. On B, [CZ Resonance](prototypes/forge.html#hollow-6-scan) and [Sine Burst](prototypes/forge.html#hollow-9-scan) change the texture of phase modulation. [Drawbars](prototypes/forge.html#teeth-8-scan) changes the balance of the partials entering the ring product.

For two A/B tests, switch between Flange Squeeze and [Flange Chain Damped](prototypes/forge.html#vowel-12-scan) to compare the low harmonics, then between Riddim Growl and [Riddim Growl II](prototypes/forge.html#vowel-13-scan) to hear the shift in the formants. Try [Saw Teeth](prototypes/forge.html#vowel-14-scan) on the carrier for a pitched Frenchcore body.

**Open in Forge** carries the path, bank, motion, pattern and Upper monitor into the live instrument. Press Play loop. The live patch uses its visible Upper trim and normal mixer controls. The study’s per-take loudness adjustment applies only to the comparison. A Fixed link disconnects Shape CV and leaves Follow off. Scan links start with Follow on. Loading a module from the regular menu still respects the current modulation and sequencer selections.

On the rack, tap **Shape A** or **Shape B** to open the [bank picker](prototypes/media/forge-bank.png). On WAVE, turn encoders 1–3 to change banks A, B and C. Press any of them to preview it. In the editor the three banks share the top row. The gold trace follows the modulated position. The slider and number set the base Shape. The same A SHP and B SHP jacks now scan the two banks. Bank selection belongs to the module. CV source and signed depth belong to modulation. Both can be saved, compared and recalled separately.

Each of the thirteen tables uses 33 single-cycle frames of 2,048 samples. Pair and Classic keep their original oscillators. The renderer interpolates within a cycle and between adjacent frames. It builds nine harmonic limits from 1 through 256 once per audio context and blends them as pitch rises. Switching banks crossfades the waveforms while preserving phase, the current gate and the resonator tails. High modulation depths, sync and drive can still introduce aliasing. C defaults to a sine and offers the same banks as A and B. The sub stays independent.

## Shape A, Shape B and Mod Wave

The first two black knobs set the waveforms independently. Tap either knob for exact shapes or drag to sweep continuously. In the **Classic** bank, the first three intervals blend adjacent waveforms. The last interval changes pulse width.

| Knob | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| Waveform | Sine | Triangle | Falling saw | Square | 12.5% pulse |

**Mod Wave** blends two signals derived from B’s phase, including any modulation from C. At 0% the signal is a sine. At 100% it follows Shape B and PD B. **MOD 1** sets the modulation depth. Turning Mod Wave has no effect when MOD 1 is zero or when B is a sine with PD B at zero. Shape B also feeds the direct B channel and the A × B product. The B fader controls only the direct channel.

To isolate the effect, turn on **Follow module selection**, choose **Brostep · Ghost B** and the **Brostep** pattern, then tap **Upper**. Both OSC B and A × B are down. A sine LFO moves Shape B. At zero Mod Wave that movement disappears from the sound. At full Mod Wave it reaches A through phase modulation alone.

The [9.6-second Ghost B comparison](prototypes/media/forge-pm-wave.wav) repeats the same two bars at **0%** (0.0 s), **50%** (3.2 s) and **100%** (6.4 s). Each Upper take is matched to −22 LUFS.

**Pair** keeps the original sine-to-saw sweep. The first twelve factory sounds and slots with a shared Shape setting recall Pair on A and B, including any Shape CV. The 44-control slots recall their former Pair or Full range as Pair or Classic on each oscillator. Either bank can then change independently.

## Front panel

[Compare the high-density display candidates](modules/forge/docs/displays.md) · [See the same patch at each native resolution](modules/forge/docs/forge-displays.html)

The **Rack**, **Editor** and **Graph** buttons change the layout while one audio engine keeps running. The [editor](prototypes/media/forge.png) exposes the full set of parameters together. Rack follows the BAMBAM Scope layout with a 95.04 × 53.86 mm screen over four push encoders. On a phone, swipe across the panel or use Mixer and Screen. Enlarge gives extra room for adjustments.

### Fullscreen

[Play Phase bite fullscreen](prototypes/forge.html?fullscreen=1#pd) · [Play Forge and Rastouille together](prototypes/forge.html?fullscreen=1&rastouille=1#four-hands) · [See the landscape panel](prototypes/media/forge-landscape.png) · [Keep the scrolling rack in landscape](prototypes/forge.html?fullscreen=0)

Turn a phone sideways in Rack to fill the page. Turn it upright to return. Tap **Fullscreen** for a persistent view. When you open a fullscreen link or rotate the phone, tap the mint corners between **Loop** and **More** to request browser fullscreen.

On iPhone, use Safari’s page menu → **Hide Toolbar**. For a launch without browser bars, choose **Share → Add to Home Screen**, turn on **Open as Web App** and use the new icon.

In landscape, the panel uses the full height available as the browser bars appear or disappear. The lower rail extends behind the home indicator. The menu and value readout stay above it. Tap either the icon or the label on **Loop** and **More**.

**Loop** starts and stops playback. **More** opens patch arrows, pattern, Hold, Follow, listening level and **Exit**. Turn Follow off to keep modulation when switching sounds. Tap the panel to resume playing or press Escape to close the menu. Exit and rotation preserve the sound and running loop.

**More → Rastouille** shows or hides the live modulator on the left. It appears automatically when you patch a Rastouille output to Forge. Matching colors mark the two ends of each connection. Drag a Rate, Shape or Level knob to change the modulation while the loop plays. Tap Rastouille’s LCD for presets and the full editor, then **Back to Forge** to return. Hiding Rastouille leaves its patched outputs running.

On a sound with no Rastouille connections, showing the panel leaves the current sources alone. **Patch OUT 1–4** connects all four outputs in order and keeps the existing destinations and depths. Tap any numbered Forge CV jack to change just one route.

Drag a knob up or right to increase its value, down or left to decrease it. Faders move vertically. Read the value over the jacks. In Pickup mode an arrow points to the stored target. Loop and More are player controls. The physical layout and print dimensions stay the same.

### Physical controls

The nine Alpha faders sit on 12 mm centres. The six toggles occupy two rows beside them. Fourteen pots use a 23.2 × 20.1 mm grid. Panel lines pair B Ratio with MOD 1 and C Ratio with MOD 2. The screen explains idle controls when touched.

Loading a sound moves the simulated knobs, faders and levers to the recalled values. Enable **Pickup** to leave them in place like passive hardware. The engine plays the stored values immediately. Drag a control and follow the arrow on the LCD. When you reach the stored value, the control takes over. A star on Routes shows a lever that differs from the patch. Move it to a new detent to change the sound. **Align** moves all the simulated controls to their targets without affecting the sound. Its number counts the controls left to match.

### Playing the four encoders

[Find a setting](prototypes/forge.html#guide) · [Parameter map and CV sockets](modules/forge/docs/parameters.md) · [See SHIFT on WAVE](prototypes/media/forge-shift.png) · [Start without a preset](prototypes/forge.html#instrument)

The manual link remembers digital settings on page hide in this browser. Absolute controls start at their initial positions. Sound banks and slots are browser audition tools.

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

### Displays and performance keys

**VOICE** opens the output traces, **WAVE** opens Waves, **BODY** opens the tone response and **PATH** opens Routes. Moving a toggle opens Routes while keeping the encoders assigned. **ENV** opens Levels. **CV** shows the modulation sources. **VIEW** cycles seven displays independently of the encoders.

The note, gate, bar number and step follow playback. While stopped, the display previews a short render near the first note.

| Screen | Signal |
|---|---|
| Waves | One cycle each of A, B and C. XMOD shows the B → A blend before MOD 1. Bright traces include Shape and PD with their CV. Faint traces show the same Shape without PD. The preview omits incoming oscillator modulation. Press View for the actual output waveforms. |
| Voice | Upper in gold and Sub in mint, before the rack mix. The two share a vertical scale that adapts to the louder peak. The buffer holds the last 1,024 samples of each jack at 48 kHz. |
| Stages | Osc, Excite and Ring from top to bottom. Each trace uses 128 readings at one eighth of the audio rate. |
| Levels | Nine channel meters from −54 to 0 dB relative to unity, with the current modulated fader percentages. The meters sample every eighth frame and can miss brief peaks. |
| EQ | The two-band response from 40 Hz to 10 kHz before gain compensation, with the current band centres. |
| CV | Press CV for the four jacks with voltages, destinations and depths. Press CV again to see all eight modulation slots and the selected row. |
| Routes | MOD shows the second phase send on the centre voice, relative to 5 radians. RES measures the wet return. AB shows operator contribution and TONE shows the change through EQ or VCF. DRIVE measures the change in the signal caused by saturation. NOISE measures the source before routing. The bars sample every eighth frame and show activity even when a downstream stage cuts the sound. |

Tap the glass or **Expand screen** to play from the display. Slide a value up or right to increase it, down or left to decrease it. Tap it for its push action. Hold **SHIFT** for the alternate row of four or tap to latch it. Press ENV, WAVE or CV repeatedly to step through the same pages as on the panel. Choke and the routing switches stay on the panel.

Slide any meter on **Levels** to set its fader, a wave on **Waves** to shape it, or the **EQ** curve to move the frequency. On **CV**, drag a row to change depth or tap it to edit the patch. On **Routes**, drag a row to change the value shown beside the route.

On Voice and Stages, tap or drag the plot to freeze the displayed samples and read time and amplitude. Use the arrow keys to step one reading, Shift for ten. Press Enter or tap the trace again to resume. The cursor measures a 21.33 ms window. Audio and the sequencer continue during inspection.

**Jacks** run left to right from pitch, gate, Strike, external audio and Choke through thirteen CV inputs to the three gold outputs. A SHP, B SHP and MOD W patch Shape A, Shape B and Mod Wave separately. Tap a jack to choose its simulated connection. Upper, Sub and Mix select listening taps. Mix plays the complete Forge voice. Press that output again for the rack with BAMBAM. Right-click a parameter to edit its first slot. Use **+ Slot** to add another source to the same destination. These shortcuts share the eight slots on CV ×2.

## Try the mixer

Tap the **Osc** trace. Pull **OSC A** and **OSC B** down to zero, leaving **AB** up in Ring mode. The oscillators still run and multiply. Sweep **C → B**, then **C Ratio** to move the sidebands. Lower **A × B** to zero and the oscillator tap goes silent. C has no direct audio path.

All nine faders have meters and accept CV. Drag vertically, use the arrows for small steps or tap a value to enter a percentage. Right-click a fader or choose **Patch CV** from its value dialog. Levels shows the modulated values. The editor also marks them with a dot. In Editor, double-click restores the setting from the loaded module.

| Fader | Signal |
|---|---|
| OSC A, OSC B | Direct oscillator levels. Turning B down preserves its modulation of A. **Mute B** also removes B → A and the product. |
| AB | Ring, Diff or Fold before the A and B faders. AB Mix adds it independently or fades the two direct channels as AB rises. |
| Noise, Strike, Ext In | Strike and Ext In join the oscillator bus at Excite. Noise can join them, modulate A or go directly to the delays. |
| Sub | The clean sine runs alongside the upper path. The kick can duck it. |
| R1, R2 | Two independently adjustable delay returns. **Wet** blends their sum with the dry excitation. With Wet at zero both returns are inaudible. Their feedback memories keep running until they decay or receive Choke. |

**Direct kick** in the rack mixer defaults to 85%. Lowering it to zero leaves the Strike tap, external input, kick CV and sub ducking intact. The direct level stays put when you load a sound. **Level** controls listening volume after the WAV export point.

## Four starting points

The [10.67-second reel](prototypes/media/forge-expanded.wav) is a direct render of the Voice monitor with matching modulation, Punch as the backing selection and EXT IN disconnected. Voice leaves out the direct kick. Strike can still excite the delays and the sub can still duck. Each example uses its own two-bar pattern.

| Start | Module | Pattern | Try this |
|---:|---|---|---|
| 0.00 s | Fracture · Alloy | DnB | Hold the note. Sweep Colour and take Length from Gate down to a short burst. Lower R1 and R2 in turn to hear each resonator alone. |
| 2.76 s | Throat · C to B | Brostep | Lower C → B to zero, then try C Ratio at 1.50× and 2.01×. Sweep Self PM gently. |
| 5.96 s | Rivet · Twin steel | Industrial | Hit Choke now between two strikes. Set Choke to Steps for precise gaps, then switch between Comb + and Comb − and listen to which pitches survive. |
| 8.75 s | Shear · Reset | Speedcore | Compare Reset with Free. Set the gate jack to sixteenths and move Bend Time from 5 to 300 ms. |

## One shared instrument

The diagram below shows the default wiring. Older 22-, 38-, 41-, 44- and 45-control slots load with both PD depths at zero and both PD inputs unpatched. A starts at full level for the 22- and 38-control slots. Patches using the old ring crossfade recall Fade. The old resonator balance becomes two complementary fader values with opposite CV depths. You can then change either return freely.

```text
 C sine → phase of B ┬→ sine ───────────┐
                     └→ PD B → Shape B ─┴→ Mod Wave → MOD 1 ─┐
 Self PM from previous upper sample ───────────────────────────┴→ phase of A → PD A → Shape A

 A, B, A × B → mixer → gate × Osc Bus ───────┐
 coloured noise → gate × decay × Noise ──────┤
 BAMBAM tap or short noise burst × Strike ───┼→ EXCITATION
 external jack × Ext Level ──────────────────┘

 EXCITATION ┬→ R1 (signed feedback) → R1 fader ─┐
            ├→ R2 (signed feedback) → R2 fader ─┴→ sum ─┐
            └→ dry signal ──────────────────────────────┴→ Wet

 Wet → two EQ bands → Drive → LP → HP → UPPER ┐
 pitch → clean sine → gate × Sub → duck → SUB ┴→ MIX

 selected voice paths ─┐
 BAMBAM × Direct kick ─┴→ Rack mixer
```

- **Noise** has independent level, band centre and decay. Length reaches sustained noise at Gate. The existing Strike noise is a separate short burst with a 9 ms decay constant. Noise and a BAMBAM strike can play together.
- **C Ratio** tunes C from 0.25× to 8× the pitch of A, or sets 0.025–25.6 Hz in LFO range. Each unison copy has its own C. In the default route, C modulates B. You can hear its effect through OSC B, MOD 1 or the AB output.
- **Self PM** uses the bounded, filtered upper signal from the previous audio sample, before Upper trim. Phase Reset restarts the upper oscillators at gate onsets with a short transition. The sine sub keeps running. Bend Time affects the upper pitch envelope.
- **Ring Tune** sets R1. **BODY 1** selects a shared model. R2 offsets R1 by up to ±1,200 cents. Comb + and − set the R1 feedback sign. R2 has independent signed feedback. On Pressure, Throat, Skin and Crush, Regen sets intensity and a negative R2 value inverts its return. Both processors share Damp or Shape.
- **EQ Link** ties the gains to Bands. In Split, the original knob reads Low Gain and High Gain is independent. Turning High Gain selects Split. The EQ display shows the two filters before level compensation.

## Audio and choke jacks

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
| Module | Harmony, 48 parameters, six routing switches, upper trim, B mute, Drive bypass and the editor Tone bypass |
| CV 1–4 | Live connections with their own persistent destinations and signed depths |
| Modulation | Eight slots with source, destination and signed depth, ENV and LFO settings, common envelope, four VCA assignments and the strike input source |
| Sequencer | Notes, gates, slides, tempo, root, upper pitch register, kick hits, choke steps and kick voice for this two-bar pattern |

**Follow module selection** immediately recalls the matching modulation and does the same on subsequent module loads. Selecting a different modulation turns Follow off. Hold, root-only pitch, gate overrides, backing mix and monitor stay shared. **Store** and a letter save the module and modulation in local browser storage when available. Tap the letter for both or select that slot in either menu to recall just one part.

The [input display](prototypes/media/forge-inputs.png) plots a fresh pass of the actual input signals. The playhead, gate, pitch and percentages follow the live audio engine while playing. Pitch is the incoming note before Tune, Bend and upper pitch transposition. It holds its last value through a rest. Gate shows which portions sound. Strike shows the source waveform before its level control. Sub duck shows attenuation from the kick. Each connected CV shows its destination, source, signed depth and current offset as a percentage of the control range. Curves are scaled individually. Hold sustains the root, so a note decay can die away after its first pass.

- Tap **1V/OCT** or **Edit notes** to add, move, shorten or delete notes and set glide in milliseconds. There are 32 sixteenths. Adding a note inside an earlier one shortens the earlier note.
- Tap kick steps to toggle BAMBAM hits. Tap a CV lane or the matching modulation row to set a source and type a signed depth. Use **+ Slot** for a new destination.
- Pattern edits restart playback at bar one and stay with the pattern while the page is open. **Restore pattern** returns that sequence to its starting values. A–D exclude pattern edits.
- In Editor, **Inputs first** moves the lanes above the panel on larger displays. Swipe the lanes horizontally on narrow screens.

## Rebuild an exact sound

Start on Reese with its matching modulation. Open [Compare](prototypes/media/forge-compare.png), select Growl and choose the module, modulation or both. The target leaves playback alone. Change settings manually or tap a green target value to copy one setting at a time. The difference count updates as you edit.

Matching the knobs alone leaves the following differences.

| Setting | Reese | Growl |
|---|---|---|
| Upper trim | +6.5 dB | −8 dB |
| MOD 1 CV | Off | Note decay +22% |
| Focus CV | LFO 1 +28% | LFO 1 +18% |
| Gap CV | LFO 2 −12% | LFO 1 −29% |
| LFO 2 | Triangle, 2 beats, Pattern | Triangle, 4 beats, Free (unused) |

A disconnected route can retain a depth for its next connection. Compare includes that stored value. Both examples use a two-beat sine on LFO 1 with Pattern restart and Punch as the strike source. Stop and play again to reset oscillator phase and feedback history. WAV export starts a fresh render each time.

## Three experiments without changing patch

For these starting points, enable **Follow module selection**.

1. **Get from a Reese to a growl.** Load Reese and press Hold. Lower Upper trim to −6 dB for headroom. Set Unison to 1, OSC B to zero and B Fine to zero. Keep Pair, set B Ratio to 3×, both Shape knobs to 20% and MOD 1 near 4 radians. Take Bands from a cut to +16 dB, then turn up Q. The previous modulation remains connected to Focus and Gap.
2. **Turn it into a siren.** Leave a little PM, turn OSC B up, choose 3.5×, engage Sync and add a positive Bend. Return to the sequence so each gate scoops into tune. Add unison and Spread separately.
3. **Let the rack play the body.** Set Strike near maximum, Wet to 90%, Regen near 95% and Damp near 25%. Lower Osc Bus. Try Ring Tune at +7 semitones and send a slow triangle to it. Try a noise burst instead of the kick. Noise fires once per gate, so release Hold to get repeated strikes.

## Listening guide

The [16.55-second comparison](prototypes/media/forge-six-patches.wav) uses the same original two-bar DnB pattern at 174 BPM, Voice monitor and 64% Sub. The kick is absent from the direct mix. Its tap can still excite the loop and the sine still ducks. Each patch gets a two-bar warm-up. To match the comparison, use the matching modulation for each sound and set Sub to 64% after each load.

| Start | Patch | Distinguishing settings |
|---:|---|---|
| 0.00 s | Reese · Split teeth | Near-unison saws, 16 cents apart, three pairs, moving cuts |
| 2.76 s | Growl · Open throat | One pair, 3× B ratio, strong PM, moving boosts |
| 5.52 s | Hoover · Siren | Five pairs, 3.5× B ratio, sync, +8 semitone attack |
| 8.28 s | Metal · Rail yard | Quiet oscillator, loud strike, +8 semitone ring, long feedback |
| 11.03 s | Hybrid · Grinding teeth | Near-unison beating, PM, resonator and moving peaks together |
| 13.79 s | Hybrid · Hollow reed | Synced 1.5× pair, rising attack, tuned delay and moving cuts |

The first five traces follow the upper path in order. Sub runs in parallel. Each trace samples a 21 ms window from its signal at a reduced display rate. These are listening aids. The taps have different fixed monitor gains. Bypass Drive leaves the final high-pass in place. Bypass Ring removes the return while the feedback memory continues to run.

**Patch CV** by tapping an input jack or right-clicking a knob or fader. Choose LFO 1/2, ENV 1/2, note decay or kick envelope, then set signed depth. Editor dots show moving values. B Ratio has discrete intervals and a separate fine offset. Shift-drag for precision. In Editor, double-click restores that control’s patch value. Each Reload restores the settings from its menu. Module Reload also restores modulation when Follow is on. Store followed by A–D saves a sound in browser storage when available.

**Rack** includes the selected BAMBAM backing. Punch leaves bass to Forge. Full lets BAMBAM carry the bass and removes Forge’s sine from Rack only. Voice is the complete instrument. Upper and Sub isolate the module outputs. WAV prints the selected monitor for two bars at 48 kHz mono before Level. A manual movement is captured at its current setting.

## Hardware direction to test

Keep phase, ratio, the unison copies and the pitch-tracked delay digital. Prototype the two boost/cut sections, analog drive and the final VCA mix on the bench. Send the sine separately from the upper signal. Give the strike input a switchable normal and independent level. The browser only simulates these connections.

The first hardware decision is whether the inharmonic PM and unison survive the filter and drive musically. Compare the dry pair, delay return and driven output at matched levels. Then test the highest pitch with maximum PM and sync for aliasing, rapid delay tuning for transients, and feedback headroom with a real kick at the strike input. No MCU load, converter path, circuit or physical fit is qualified here.

## Fit study

[Panel parts and switch contacts](modules/forge/README.md) · [Print the 1:1 fit pack](modules/forge/output/pdf/Forge-fit.pdf) · [Bare front](modules/forge/panel-bare.png) · [Control map](modules/forge/control-map.csv)

The 54 HP × 3U plate is 274.02 × 128.50 mm. The four mounting slots sit at X = 7.50 and 266.58 mm, Y = 3.00 and 125.50 mm. The display window starts at X = 171.05, Y = 13.93 mm. Four push encoders on 20.5 mm centres line up with the four readouts.

**Bare panel** hides removable hardware to expose the openings and fixed lettering. **Plug test** draws 10 mm heads in every socket. Print on A4 landscape at 100% and verify the 50 mm line with a ruler.

| Closest edges in the drawing | Nominal gap |
|---|---:|
| Two Sifam soft-touch fader caps with their indicator bands aligned | 4.60 mm |
| Two Alpha fader reserves behind the front | 2.00 mm |
| Two pot knobs | 10.25 mm |
| Two encoder knobs | 10.50 mm |
| Moving fader cap and nearest pot knob over 20 mm of travel | 5.37 mm |
| Rotary cap and a 10 mm plug | 7.53 mm |
| Two toggle envelopes | 7.85 mm |
| Toggle envelope and fader cap | 5.95 mm |
| Toggle envelope and rotary cap | 8.13 mm |
| Two 10 mm plugs | 2.98 mm |
| Stacked jack reserves behind the front | 0.60 mm |
| Display housing and encoder reserves behind the front | 0.95 mm |

These are projected gaps. Check grip, plug clearance, full travel, the display flex and mounting tolerances with real parts. The controller, scan noise and real-time signal path still need bench work.

## Verification

Run from the repository root with Node, FFmpeg and Playwright with Chrome and WebKit available.

```sh
node voices/prototypes/tests/forge-check.mjs --meter --write
node tools/wavetables/banks.mjs --check
node voices/prototypes/src/forge-wavetables/build.mjs
node voices/prototypes/src/forge-modulation/build.mjs
node voices/prototypes/tests/forge-cross-modulation.cjs
node voices/prototypes/tests/forge-modulation.cjs
node voices/prototypes/tests/forge-wavetables.cjs --write
node voices/prototypes/tests/forge-panel.cjs --write
node voices/prototypes/tests/forge-fullscreen.cjs --write
node voices/prototypes/tests/forge-fullscreen.cjs --webkit
node voices/modules/forge/panel.cjs
node voices/prototypes/tests/forge-graph.cjs --write
node voices/prototypes/tests/forge-routing.cjs --write
node voices/prototypes/tests/forge-browser.cjs --write
node voices/prototypes/tests/forge-harmony.cjs
node voices/prototypes/tests/forge-harmony.cjs --webkit
node voices/prototypes/tests/forge-repro.cjs --tour
node voices/prototypes/tests/forge-inputs.cjs --write
node voices/prototypes/tests/forge-download.cjs
node voices/prototypes/tests/forge-download.cjs --webkit
node voices/prototypes/tests/forge-expanded.cjs --write
```

Omit `--write` from the tests to preserve their WAVs and screenshots. Pass `--check` to the listening study builder to verify the generated page without replacing the page or its six-take reel. The builder embeds Forge’s DSP, the three patches, scan traces and measured gain offsets. A worker renders the comparisons locally. After changes, [refresh the Rackapp catalogue and offline pages](../rack/README.md#player-pages).

- **Panel.** Chrome checks the drawing, plug spacing, print scale, momentary and latched SHIFT, the parameter search, both endpoints of all 63 faders, knobs and encoder settings, screen views, cursor, encoder assignments, patching, uninterrupted layout changes, WAV equality and twelve viewport widths. The DSP test compares the native-rate display buffers with the two output taps sample by sample.
- **Fullscreen.** Chrome and WebKit check rotation, panel fit, round knobs, menu access, patch recall, Follow, SHIFT and the fallback when the native request fails. Both check Rastouille knob drags, jack colors, the expanded editor and the CV stream with the panel hidden. Chrome also checks the native fullscreen transition, touch drags and uninterrupted playback across rotation. Pass `--live` to compare the published player against the local file.
- **Graph.** Chrome checks all 21 blocks and 39 CV destinations, pre-fader routes, kick sends, feedback polarity, bypasses, all six taps, continuous playback across layouts and ten viewport widths.
- **Cross modulation.** The 36 examples cover every pair of types. Tests mute each send independently, compare the Sub samples and check that all types give the same result at zero depth.
- **Routing.** Across 729 combinations, held Split pulse produces 648 distinct Upper signals with identical Sub. Mid and Post Drive coincide when Tone is off. Tests also cover all four VCAs, B pitch, sync, PM substitution, operator isolation, independent resonator sends and raw taps.
- **Sound recall.** The DSP suite compares complete settings for all 51,756 ordered pairs of factory sounds. In Chrome, `--tour` rebuilds every patch once from a different bank through individual Compare actions, then compares WAV bytes against a direct load on DnB in Voice. Omit `--tour` to exercise all pairs through the UI. A separate test rebuilds Growl from Reese with panel and modulation controls alone. The tests also check 228 numbered and 208 named listening links, independent modulation recall and slots from five earlier panel versions.
- **Phase distortion.** Tests cover cycle boundaries, monotonic phase, both polarities in each bank, clean sine PM, the ring product, CV sweeps and sub isolation.
- **Waveforms.** The DSP tests check the five landmarks, pulse width, zero mean, continuity at each transition, independent shaping, the pre-fader PM blend and the ring product.
- **Wavetables.** Tests cover phase wrap, frame interpolation, rapid bank changes, all 84 comparison links into the live instrument, the six takes on the matching WAV reel and mobile bank selection.
- **Mixer and routing.** Checks cover independent oscillator and delay levels, modulation through C with no direct output, direct kick isolation, the six bypasses, sub independence, noise envelopes, repeated attacks and both feedback tails.
- **Inputs.** Tests cover independent recalls, edited notes, slides, kick timing, live pitch, gate, touch, local WAV playback, a synthetic MediaStream through the worklet, two-bar capture, one-shot retriggering, auto-stop, loop restoration and single-hit WAV equality.
- **Download mode.** Every saved file is compared byte for byte with a separate render, in Chrome and WebKit. The check renders all 228 sounds, verifies the −1 dB peak option and checks both ends of each hit. The strip is shared with BAMBAM. After editing [oneshot.js](../percussion/shared/oneshot.js), run `node percussion/shared/oneshot-embed.mjs` and rebuild BAMBAM.
- **Levels.** The default check renders all 228 sounds across 16 loops and One shot. The optional meter pass checks the Upper trims against −22 LUFS on DnB. The sampler uses the suggested sources for the processors. Detuning, feedback and edits can change levels over time.

Chrome tested the audio graph with speaker output disabled. Physical audio hardware, converter levels and aliasing at extreme phase modulation are unverified.
