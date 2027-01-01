# BAMBAM · 64 HP kick reanimator

**[Play fullscreen on a phone](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html?fullscreen=1)** · Turn sideways to find **Loop** and **More** above M1–M4. Tap the mint corners between them for browser fullscreen. On iPhone, use Safari’s page menu → **Hide Toolbar** or launch from the Home Screen as a web app. Loop changes to Stop during playback. Tap More for patches, volume and Exit. Drag knobs vertically or horizontally to see their values over the jacks. All six output controls stay in their panel positions, including Mono, Mode and Travel. The loop keeps playing when you leave fullscreen.

**[Play Travel on Foudre](../../prototypes/bambam-widths.html?fullscreen=1&travel=ping-pong#foudre)** · [Scissors with Swell](../../prototypes/bambam-widths.html?travel=scissors&fade=swell#foudre) · [Stir on Contre jour](../../prototypes/bambam-widths.html?travel=stir#contre-jour)

Turn **Mode** between Mono and Fire to select one of 16 stereo moves. One click steps one move, wrapping at both ends. The name appears above the waveform while the four screen encoders stay on your page. Press Mode to open or close the Travel editor.

Tap **Fire** to start the loop and queue a move. Tap again before launch to cancel or during playback to ease back. **Mono** auditions the sum without stopping the move. Both keys are in the panel’s Output section.

During a queued or playing move, turn Mode to prepare the next one. **Next** shows your selection. The current move keeps its timing and finishes normally. Press Fire again after it ends to launch the new selection.

Tap **Travel** on either the panel or the enlarged screen to edit a move. Tap it again for Setup or use **Shift + Travel** for Recall. Slide the mode name or tap it to step. The four screen encoders control **Sync** (Now, Beat or Bar), **Length** (½–16 bars), **Depth** and **Fade**. Shift selects the two fade times, FX Pan for Balance moves and Flip for directional moves. Ride Depth while playing. Changing the patch or tempo ends the move. Travel settings last for the session and stay out of preset data and one-shot exports.

The 16 Stereo movements use the edited kick, including Stereo FX and SAG Link. The gold and mint curves show dry and FX movement on Balance, or Fold and Grind on split moves. Width scales the whole stereo image. The original mono sum stays intact. The separate [Travel Live player](../../prototypes/bambam-travel-live.html#listener) also has Listener scenes and Grit on three prepared kicks.

[Play BAMBAM](../../prototypes/bambam-widths.html) · [Interactive signal flow](../../prototypes/bambam-64-flow.html) · [Full-size panel](panels/output/pdf/BAMBAM-Matrix.pdf) · [64 HP hardware review](panels/README.md#64-hp-hardware-review) · [Earlier Fracas guide](../fracas/README.md) · [A0.1 bench schematics](../../shared/bambam/A0/README.md)

**[Find a preset for any control](../../prototypes/bambam-widths.html#parameters)** · [Broyage · brostep](../../prototypes/bambam-widths.html?texture=1#broyage) · [Pleine charge · Frenchcore](../../prototypes/bambam-widths.html?texture=1#pleine-charge) · [Live switches](../../prototypes/bambam-widths.html#bank-live)

Search the parameter map, then choose **Load example**. Each selector has an example per position. For continuous controls, the example gives you a patch where turning that control changes the output. Loading replaces the current edits.

**[Try all six C texture stages on Forge froide](../../prototypes/bambam-widths.html?texture=1&stereo=1#forge-froide)** · [Brostep on Machinerie](../../prototypes/bambam-widths.html?texture=1&stereo=1#machinerie) · [Trace the texture voice](../../prototypes/bambam-64-flow.html#140/src2/c)

Open **Texture** in the toolbar or **More → Texture** on a phone. Choose one of the [32 studies](docs/PATCHES.md), start Loop and compare **A · Bypass** with **B · Edited**. A bypasses all six texture stages at once. B restores the edited sound. Each On key parks one stage while keeping its settings. **Panel** returns to the edited sound. Selecting another patch recalls its factory values.

**[Play three-way SAG](../../prototypes/bambam-fracas.html#sag-bite)** · [Stereo comparison](audio/SAG-three-way.wav) · [Both returns](../../prototypes/bambam-fracas.html#sag-chain) · [Bite-only test](audio/SAG-Bite.wav) · [28 HP panel](panels/sag-pots.png) · [Placement A/B](audio/SAG-placement.wav) · [Tabasseur comparison](docs/SAG.md#does-it-match-tabasseur) · [Offline kit](downloads/BAMBAM-Fracas.zip)

**[Play SAG](../../prototypes/bambam-plus.html#sag)** · [Rack](../../prototypes/bambam-fracas.html#sag) · [Six A/B pairs](audio/SAG-AB.wav) · [Controls and signal path](docs/SAG.md) · [Offline listening pack](downloads/BAMBAM-SAG.zip)

**[Try Fonderie](../../prototypes/bambam-plus.html#fonderie)** · [Split Grind](../../prototypes/bambam-plus.html#split-grind) · [Both on the rack](../../prototypes/bambam-fracas.html#twin-bus) · [Teensy A/B reel](audio/Circuits-USB.wav) · [Circuit guide and CPU timings](docs/CIRCUITS.md)

Working name for a single-trigger, three-layer Eurorack kick. The reanimator is a wavefolder. It bends peaks back on themselves and moves the turning points over the course of a hit. This changes the buzz and growl above a steady bass note. A separate stereo stage widens a copy of that sound. The browser models both stages. The hardware is a proposal.

**[Six experiments in BAMBAM+](../../prototypes/bambam-plus.html#demo-2)** · [Earlier rack controls](../../prototypes/bambam-fracas.html#demo-11) · [Teensy USB recording](firmware/measurements/Voices-USB.wav) · [How to play them and board timings](docs/VOICE-TOOLS.md)

**[Earlier Teensy and hybrid signal flow](../../prototypes/bambam-signal-flow.html)** · [Diagram](signal-flow/BAMBAM-signal-flow.png) · [Print on one page](signal-flow/BAMBAM-signal-flow.pdf). Compare the all-digital [Teensy test rig](firmware/README.md) with the proposed hybrid [Core and Fracas](../../shared/bambam/A0/README.md). Select Stress 27, Iron Shell or Long Slide to see which layers reach each effect.

**[Download one shots](../../prototypes/bambam-widths.html?download=1)** · Tap **↓ One shot**, or **More → ↓ One shot** on a phone. A strip opens along the bottom and the panel stays playable. **‹ ›** step through the patches and play each one. Turn anything, tap **Hit**, then **Save WAV**. You get the hit you last heard, as 48 kHz, 16-bit audio. It is cut to the sound with a 5 ms fade, and stereo when the two sides differ. **Full level** raises the peak to −1 dB. Turn it off to keep the balance when you save Punch, Bass and Texture one by one with their **ON** keys. The patch library has a **↓ WAV** button too.

**[Browse 204 patches](../../prototypes/bambam-widths.html#library)** · [Waves](../../prototypes/bambam-widths.html#bank-waves) · [Frenchcore](../../prototypes/bambam-widths.html#bank-frenchcore) · [Gabber](../../prototypes/bambam-widths.html#bank-gabber) · [Brostep](../../prototypes/bambam-widths.html#bank-brostep) · [Dubstep](../../prototypes/bambam-widths.html#dubstep) · [Hats](../../prototypes/bambam-widths.html#hats) · [Cymbals](../../prototypes/bambam-widths.html#cymbals) · [Drums](../../prototypes/bambam-widths.html#drums) · [Limits](../../prototypes/bambam-widths.html#limits) · [Sound design notes](docs/PATCHES.md)

**[20 Stereo FX patches](../../prototypes/bambam-widths.html#bank-stereo)** · Loop [Double piston](../../prototypes/bambam-widths.html#compare-double-piston) and switch from **Mono FX** to **Link 0%** to hear the two sides drive Fold separately. Switch to **Link 100%** to hear the louder side control SAG for both. The previews match stereo RMS. **Load linked** restores the programmed level and opens the FX Side and SAG Link controls.

[Download the 64 HP player with 48 new one-shots and three previews](downloads/BAMBAM-48.zip) · [Earlier players and 60 stereo WAVs](downloads/BAMBAM-60.zip)

**[Try all 14 LIMIT prototypes](../../prototypes/bambam-lab.html)** · [32-second A/B reel](lab/compare.wav) · [Listening guide](lab/README.md) · [Offline lab and 28 WAVs](lab/BAMBAM-Lab.zip)

[Play the offline prototype](../../prototypes/bambam-classic.html) · [Compare stereo settings](audio/stereo-comparison.wav) · [Four patches](audio/four-kicks.wav) · [Compare the folder](audio/fold-comparison.wav) · [Screenshot](docs/images/preview.png)

The [public kick instrument](https://bambam-kick.cedric-gestes.chatgpt.site) serves the stereo kick from `cc809a6`. The [Unison study](docs/UNISON.md) is a separate experiment that turns one waveform into up to nine detuned voices. [Play Unison locally](../../prototypes/bambam-unison.html) or [compare the two stacks with the original](audio/unison-comparison.wav).

[Play BAMBAM+ locally](../../prototypes/bambam-plus.html) to try unison and saturation on each layer, then send any combination of layers to the Reanimator and Grind in parallel. [Listening guide](docs/PLUS.md) · [Original and expanded hits](audio/plus-comparison.wav) · [Waves and noise comparison](audio/waves-comparison.wav) · [Tabasseur Brown Noise and wavetable motion](audio/motion-comparison.wav) · [Panel](docs/images/plus.png)

**Start with [Reanimated in the editor](../../prototypes/bambam-plus.html#reanimated) or [the B Side page on Core](../../prototypes/bambam-fracas.html#reanimated).** Press Loop. Turn B Widen down and bring it back while moving B Side Drive. Compare with Mono. The 49 Hz bass stays centered while the upper harmonics spread. [Single hit](audio/reanimated.wav) · [Frenchcore and four stereo comparisons](audio/side-comparison.wav) · [Settings and signal path](docs/PLUS.md#side-bank)

## Waves on Punch and Bass

[Browse the Waves family](../../prototypes/bambam-widths.html#bank-waves) or jump straight to a sound. Each pair puts one table on Punch A, then Bass B. The other voice blends in a little of the same table’s first frame. The editor opens on the featured voice’s Scan page.

| Table | Punch A | Bass B |
|---|---|---|
| Climbing Band | [185 · Flare gun](../../prototypes/bambam-widths.html#flare-gun) | [186 · Lift shaft](../../prototypes/bambam-widths.html#lift-shaft) |
| Chirp Fold | [187 · Needle kick](../../prototypes/bambam-widths.html#needle-kick) | [188 · Rubber wheel](../../prototypes/bambam-widths.html#rubber-wheel) |
| Body Band Sparse | [189 · Foil stamp](../../prototypes/bambam-widths.html#foil-stamp) | [190 · Rail scrape](../../prototypes/bambam-widths.html#rail-scrape) |
| Riddim Growl | [191 · Reed knock](../../prototypes/bambam-widths.html#reed-knock) | [192 · Back talk](../../prototypes/bambam-widths.html#back-talk) |
| Square Phrase | [193 · Ratchet key](../../prototypes/bambam-widths.html#ratchet-key) | [194 · Skip tooth](../../prototypes/bambam-widths.html#skip-tooth) |
| Kick Steps Free | [195 · Double sole](../../prototypes/bambam-widths.html#double-sole) | [196 · Ghost pedal](../../prototypes/bambam-widths.html#ghost-pedal) |
| Tanh Body | [197 · Soft mallet](../../prototypes/bambam-widths.html#soft-mallet) | [198 · Hot cushion](../../prototypes/bambam-widths.html#hot-cushion) |
| Flange Chain Damped | [199 · Chain slap](../../prototypes/bambam-widths.html#chain-slap) | [200 · Long bore](../../prototypes/bambam-widths.html#long-bore) |
| Riddim Growl II | [201 · Jaw tap](../../prototypes/bambam-widths.html#jaw-tap) | [202 · Feral gap](../../prototypes/bambam-widths.html#feral-gap) |
| Saw Teeth | [203 · Steel toe](../../prototypes/bambam-widths.html#steel-toe) | [204 · Afterburner](../../prototypes/bambam-widths.html#afterburner) |

Open **Waves** in the [64 HP player](../../prototypes/bambam-widths.html). Try **Climbing Band**, **Chirp Fold** or **Body Band Sparse** on A for the first 48 ms. On B, try **Riddim Growl**, **Square Phrase** or **Kick Steps Free** over 146 ms. **Tanh Body** moves from a sine toward soft clipping on either layer. Use **Loop** to compare while the rest of the patch stays put.

[Try Saw Teeth on A with Riddim Growl II on B](../../prototypes/bambam-widths.html?waveA=Saw+Teeth&waveB=Riddim+Growl+II#brown-tail). Keep the attack and switch B to **Flange Chain Damped** to hear how the comb changes the tail. Compare the two versions of Riddim Growl on the same scan.

The ten added banks and Brown Noise each scan 65 positions. **Sweep new selections** sets a forward sweep from frame 5 to 59. Turn it off to keep the current scan. Scan puts Mode, Target, End and Time on encoders 1–4. For a bank, encoder 2 shows the frame count and stays inactive. Turn the Position pot to set the start. Select the source on Tune encoder 3. Voice groups Voices, Stack, Detune and Spread. Set Clip on Shape. These additions are in the browser player.

## One 64 HP instrument

**[Play Stereo FX on Chromium](../../prototypes/bambam-widths.html?stereo=1&wet=B#chromium)** · [Same hit with SAG fully linked](../../prototypes/bambam-widths.html?stereo=1&wet=B&link=100#chromium) · [Trace the L/R sends](../../prototypes/bambam-64-flow.html#124/stereoFX/stereo/twin/wet)

Start Loop. B is fully wet. Flip the **FX** lever beside Grind to hear the original mono distortion and the new stereo pair. The lever keeps the knob settings. Slots 1–140 recall Mono FX. New patches can recall Stereo FX with their own FX Side and SAG Link values. The main outputs can still be stereo in either position.

**Press Side twice** for the shared page. E1–3 set **A, B and C FX Side** from 0 to 100%. They scale the Spread and Widen sent into both processors, independently of the dry mix. At zero that voice sends only its centre. At full the entire difference reaches the processors. A voice with no Spread or Widen sends identical channels. All three default to 100%.

**E4 sets SAG Link.** At 0% each channel has its own detector. At 100% a detector follows the larger absolute input of each pair and applies the same gain to both channels. Between the endpoints the engine blends independent and common gains. Fold and Grind always have separate detectors. SAG Link has no effect with SAG at zero or with Mono FX. Assign any of the four values to M1–M4 for performance.

**Spread** pans the extra voices in each layer's stack. **Widen** also works on a single voice. Both feed the dry stereo mix. At full Dist their direct contribution disappears. Stereo FX can carry them through distortion, and **FX Detune** can widen either type of return. Air side adds an independent C noise difference before Drive. The clean sub stays centred.

**[Play Travel Live](../../prototypes/bambam-travel-live.html)** · **[Balance](../../prototypes/bambam-travel-live.html#ping-pong)** · **[Listener](../../prototypes/bambam-travel-live.html#listener)** · [17-second stereo WAV](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/media/bambam-travel-live.wav)

Start **Play loop** on Foudre. Select **Slingshot**, leave **Bar** selected and tap **Travel** once. The effect begins on the next downbeat, swings left then right for two bars and returns to the original kick. Try **Kickback** for one bar or **Scissors** for four. Orbit sweeps the field, Expansion opens it and Vacuum pulls it into the centre.

**[Try Ping Pong with fades](../../prototypes/bambam-travel-live.html?fade=both#ping-pong)**. Tap **Fades** before launching any Stereo or Listener move. **Rise** builds to the selected Depth over the first half. **Fall** eases back over the last half. **Both** uses the first and last quarters, leaving the middle at full Depth. **Swell** peaks halfway. **Off** keeps the original transitions.

Adjust the two times separately in steps of 1/16 of the phrase, up to half its length each. The preview and beat counts scale with **Length**. The fades affect only the change from the original kick. **Release** fades from the current amount using the selected fade-out time and never extends the phrase.

**Stereo** has three pages. Classic contains the six original moves. [Balance](../../prototypes/bambam-travel-live.html#balance) steers the dry kick and the effects together or separately. [Tails](../../prototypes/bambam-travel-live.html#tails) repeats a gesture within each kick, using the preset's bass entry as a timing reference.

- Use **Hold** to keep everything above the mono bass on one side. **Flip** chooses the other side. **Stir** gathers the sound on the left and whips it across. **Ping Pong** switches on each beat. **Pinball** speeds up through eighths and sixteenths.
- **Follow** moves Fold, Grind and their stereo returns with the dry kick. The width narrows at the edges. **Trail** delays the effects movement, by half a beat for Ping Pong. **Oppose** sends the effects the other way. Gold shows the dry path and mint shows the effects path. Their relative loudness depends on the kick.
- **Alternate**, **Bloom**, **Pull In** and **Fourth Hit** bring back the four-hit study. **Crosscut** crosses Fold and Grind on every hit. **Rebound** sends Fold first and returns Grind on the offbeat.

**Listener** uses the same three kicks and transport. For the original headphone experiments, pick Foudre, 4 bars, 100% Depth and Headphones. Leave Grit, Flip and Chaos off. The centre dot shows the simulated head and the tip shows which way it faces. The traces show the two ears of the prepared scene before mixing.

| Page | Movements |
|---|---|
| [Original](../../prototypes/bambam-travel-live.html#listener) | **Scissors 3D** circles in opposite directions, **Tunnel** races past eight sound sources and **Time Freeze** suspends fragments around the listener. |
| [Gravity](../../prototypes/bambam-travel-live.html#gravity) | **Black Hole** contracts to a bass-only break in Headphones. **Catapult** launches the listener through a wall of kicks. **Vertigo** tumbles around a steady punch. |
| [Shards](../../prototypes/bambam-travel-live.html#scissors-x) | **Scissors X** sheds fragments at each crossing. **Mirror Maze** adds eight reflections. **Time Split** accelerates slices on one side and gradually reverses them on the other. |
| [Warp](../../prototypes/bambam-travel-live.html#warp) | **Possession** locks granular distortion to the virtual head. **Teleport** jumps between four speakers. **Ricochet** bounces the kick across the room with delayed reflections. |

**Chaos** adds quick head turns to every scene. It also speeds up selected movements and changes the timings in Mirror Maze.

**Headphones** moves the upper part of the kick in both ears. **Club** keeps the original mono sum by adding only the change in stereo difference. Both paths protect the mono bass with the same 240–560 Hz transition as the main player. Use **Mono** to hear the actual sum, including upper-band changes in Headphones.

- Set the length from ½ to 16 bars in 4/4. **Now**, **Beat** and **Bar** choose the start. Cancel a queued move or release it early. The kick loop keeps its place.
- Set **Flip** before launch to reverse the pan. **Grit** uses a second render with unlinked SAG, full Fold and Grind Push and 20 cents of FX detune. Stereo blends in its moving returns. Listener uses its Fold and Grind taps to build the scene. Ride **Depth** while playing.
- The browser prepares a new binaural scene when the kick, movement, length, Grit or Chaos changes. You can tap **Travel** during preparation to fire at the first available launch point once ready. The prepared scene can be triggered repeatedly.
- Use **Space** for the loop, **1–6** to select a move (**1–4** on Balance, **1–3** in Listener) and **T** to fire. On browsers with MIDI input, enable it under **?** and start the loop. A note triggers the selected move when idle. CC1 controls Depth.

The stereo WAV plays Foudre at 221 BPM. Listen for Kickback on bar 4, Slingshot on bars 7–8 and Scissors on bars 11–14.

This standalone study uses the original tempo of each of the three kicks. The clock drives the movements independently of each trigger. The player filters Side after modulation and compensates for the filter delay before stereo decoding.

**[Try the original four-hit Travel study](../../prototypes/bambam-travel.html)** · [14-second stereo WAV](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/media/bambam-travel.wav)

Loop Foudre on headphones. Kickback moves the distortion across the stereo field as the offbeat comes in. Scissors sends Fold and Grind in opposite directions. Drag **Depth** to blend the movement with the original sound, then tap **Mono** to check the centre. This separate listening study offers six movements on Contre jour, Foudre and Tenailles. The WAV plays four original hits of Foudre, then eight hits per movement in button order.

**[Compare three stereo paths](../../prototypes/bambam-stereo.html)** · [Phone audio](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-stereo.html?audio=phone) · [36-second audio comparison](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/media/bambam-stereo.m4a)

Start with Chromium, tap **Loop**, then switch between **Current**, **Parallel width** and **Stereo distortion**. Tap **Mono** to hear how the centre changes. The first two share the same centre signal. The third drives separate left and right copies of both processors. The live lever reproduces Current and Stereo distortion with FX Side at 100% and SAG Link at 0%. Parallel width remains a listening experiment.

On iPhone and iPad, the comparison opens in **Phone audio**. Tap **Loop** to play. Each edit restarts the hit. **Use Web Audio** gives continuous playback with crossfades. On other devices, **Try phone audio** switches to the media player. After leaving the page, tap **Loop** to restart.

The comparison and the 64 HP instrument request media playback when you play a sound, including patch previews. If playback is silent inside an app, open the same link in Safari and check the media volume.

The audio file plays each patch with B fully wet, or C for Rust veil. Each route lasts two seconds in the same order as the buttons. The six sounds start at 0:00 Chromium, 0:06 Ressac, 0:12 Rust veil, 0:18 Scie circulaire, 0:24 Warehouse 92 and 0:30 Jawbreaker.

**[Trace the signal](../../prototypes/bambam-64-flow.html)** · [Reanimated](../../prototypes/bambam-64-flow.html#17/widen) · [Scie circulaire](../../prototypes/bambam-64-flow.html#93/spread) · [Chromium](../../prototypes/bambam-64-flow.html#124/local) · [Warehouse 92](../../prototypes/bambam-64-flow.html#97/grind) · [One-page diagram](signal-flow/BAMBAM-64-flow.pdf) · [Preview](signal-flow/BAMBAM-64-flow.png)

Choose a factory patch and click a block or jack. Each row gives the setting, panel location and available CV. Expand it for the range and playing notes. The guide reads all 136 settings from the 64 HP instrument. Its two balance sliders explore routing locally without changing audio or the player's stored settings.

**A, B and C OUT are mono.** They tap each voice after local processing and Level, before Dry / Dist. B OUT precedes Clean Sub. F and G OUT are mono after the return levels. For stereo, patch L/M and R. L/M alone is intended to give the centre mix.

Trace B on three patches. **Reanimated** uses Widen with one voice. **Scie circulaire** uses Spread with Widen at zero. **Chromium** uses both. Move B Dry / Dist to fully wet. Both direct Side contributions from B disappear. FX Detune still has its own feed from the average wet signal, even at zero cents because its two copies have different delays.

The local Drive shapes the centre and the stacked difference separately. B's optional vowel filters process the centre. Widen uses a copy of the dry source after any vowel and clean bass processing. Side Drive shapes only that copy. Sub Level adjusts the sine in Mid alone. All Side contributions share a final bass cut and Width control. A hardware implementation needs to retain each stack's difference inside the voice DSP. The mono output taps alone cannot reconstruct Spread.

### Inside the 64 HP signal path

[Zoom the overview](../../prototypes/bambam-64-flow.html) or open an individual path. The drawings show the 48 kHz browser instrument. Jacks and CV are the hardware plan. The Teensy streaming filter and timing differ from the offline renderer.

| Path | Follow this signal |
|---|---|
| [A · Punch](../../prototypes/bambam-64-flow.html#17/src0/a) | Trigger, sweep, wavetable, stacked heads, per-head pre-fold, local drive and envelope |
| [B · Bass](../../prototypes/bambam-64-flow.html#93/spread/b) | Gap, glide, Spread, formants, B OUT, Clean Sub and the separate phase copy |
| [C · Texture](../../prototypes/bambam-64-flow.html#26/shape2/c) | Metal and noise envelopes, rattle, close, choke and the two local Side paths |
| [Fold](../../prototypes/bambam-64-flow.html#119/sag/fold) | Move SAG F to Pre, Post or Band. Band processes just the Focus or Bite boost before clipping. At zero Heat the Bite boost is zero. |
| [Grind](../../prototypes/bambam-64-flow.html#124/sagG/grind) | SAG G stays on the summed input of each channel, before Classic rectification or Split's 52 Hz high-pass. |
| [Output](../../prototypes/bambam-64-flow.html#124/width/output) | Dry, sine correction, return sum, FX Detune, Side filter, headroom and the stereo decoder |

SAG amount and time are shared. Fold tracks the selected point in its circuit. Grind tracks the input. Zero amount bypasses both. A silent return contributes nothing. The Fold lever never moves SAG G.

### What changes if we widen earlier?

[Compare the routing diagrams](../../prototypes/bambam-64-flow.html#124/local/stereo/hold/wet) · [Hear Chromium with B fully wet](https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-stereo.html?audio=phone&patch=124&route=hold&balance=wet)

The **Stereo lab** measures one render per route for all 204 patches and a second balance for the six listening examples. The last column measures the RMS of the waveform left after subtracting Mono FX Mid, relative to Mono FX Mid. Two sounds with the same level can still have a large waveform difference.

| Chromium · B at full Dist | Side / Mid | Mid difference |
|---|---:|---:|
| [Mono FX](../../prototypes/bambam-64-flow.html#124/wet/stereo/current/wet) | −10.61 dB | Reference |
| [Parallel width](../../prototypes/bambam-64-flow.html#124/local/stereo/hold/wet) | −8.43 dB | Identical |
| [Stereo distortion](../../prototypes/bambam-64-flow.html#124/wet/stereo/twin/wet) | −9.01 dB | −11.16 dB |

For the 204 factory renders plus six fully wet examples, the worst Side energy through 240 Hz relative to total Mid was −118.76 dB for Mono FX, −113.45 dB for Parallel width and −115.87 dB for Stereo distortion. These are measurements of the 48 kHz floating-point renders before playback encoding. They test stereo bass leakage. A different Mid waveform can still change the sound of the bass.

**Parallel width** keeps Spread and Widen at the largest of the Dry, Fold and Grind gains, even at full Dist. The centre matched Mono FX sample for sample on all 204 patches.

**Stereo distortion** changed Mid on 152 of the 204 factory patches using their stored FX Side and SAG Link. Each send starts from the voice centre plus or minus its scaled stack difference, C noise difference and phase copy. B takes this copy before Clean Sub and its dry copy after Clean Sub. The two Fold and two Grind channels share knob settings. The player averages the two completed centre passes, sends the wet average to FX Detune and adds the wet half-difference to Side. Width at zero removes Side but leaves the new centre.

The listening study renders two complete passes offline. The live browser player shares sources, envelopes and unison sums across the two channels. The two implementations matched sample for sample at full FX Side and zero Link. Variation uses the initial seed for this comparison. A hardware version still needs matched processor channels and a CPU and memory test with maximum stacks and both processors enabled. The proposed mono inserts would replace both sends for a voice equally on left and right. F and G OUT would each carry the mean of their two channels. The player does not simulate patch cables.

### Physical panel

**[64 HP faceplate and mechanical fit](hardware/Bambam-Face/README.md)** · [Print on A3](hardware/Bambam-Face/BB64-FP-P1.2-A3.pdf) · [Print on two A4 sheets](hardware/Bambam-Face/BB64-FP-P1.2-A4.pdf)

BB64-FP P1.2 has the original 99 control positions. The [current 64 HP print](panels/output/pdf/BAMBAM-Matrix.pdf) has 102 positions, including a fourth lever for Stereo FX, a separate illuminated Travel key and a dedicated Mode encoder. The fit plate retains its three levers and 18 keys. The bench firmware does not implement Travel. Use the 100 mm rule to check print size before testing the custom caps and the Newhaven 3.5-inch display envelope. Its parallel RGB interface differs from the SPI bench display.

[Play the voice strips](../../prototypes/bambam-widths.html) · [Compare routing layouts](panels/README.md#matrix-at-64-hp) · [Check cable clearance](panels/output/BAMBAM-Matrix-plugs.png)

The three voices and both effects share one panel. M1–M4 and the four page encoders line up with the waveform display. Each setting has one control. The four assignable M pots stay available across pages. Follow each coloured strip down to Dry / Dist, Fold / Grind and its ON and FX keys. The letters beside the display select a voice for editing. Sub Level, FX Detune, Width, Mono, Mode and Fire sit together under the processors. The clean B sine stays available with Dry / Dist fully wet. Press Travel twice for Setup on either the panel or the enlarged screen. [The parameter map](../../prototypes/bambam-widths.html#parameters) covers 75 assignable settings and 61 settings on dedicated controls. The 29 sockets form two staggered rows. [Balance law and hardware notes](panels/README.md#blend-at-64-hp)

**Fold** still switches between Classic and Fonderie. Fonderie uses the Frenchcore drive for every patch, including stereo sends. Bite, Heat and Bite Cut remain adjustable.

**Init** restores the encoder values, including tempo and Travel. Physical controls, macro assignments and the running loop stay in place. The browser’s **Reload preset** recalls the complete example with its panel positions.

**Play from the display.** Tap the glass to open the touchscreen. Drag a value up or right to increase it, down or left to decrease it. Edit M1–M4 directly on the top row. The physical pots retain their positions until pickup. Edit A, B or C changes voices without leaving the current page or Shift row. Tune follows the voice. Use the first two encoders for A Pitch and Sweep, B Pitch and Gap, or C Vary and Delay. Tune encoder 3 selects the source. Voice groups Voices, Stack, Detune and Spread. Choose 1, 3, 5, 7 or 9 voices. Parentheses show settings held in reserve, such as Detune when only one voice is playing. Repeat a page key to step through its pages. For example, on C press Voice twice for Sculpt, or Shape twice for Filter. On Travel, Shift changes all four encoders. On B Vowels, C Envelope and C Filter it changes only encoder 4. Hold Shift on screen or on the computer keyboard for a temporary change. Alt gives fine control when dragging encoders. Tap a pitch, Sweep, Gap or C Delay on Tune for numeric entry. Hold a bottom value, release, then tap a destination to assign a macro. Drag the waveform to measure time. Tap the cursor to release it.

**Delay is external.** Use A, B, C, F or G OUT to feed a delay and mix the repeats alongside the stereo output. [Try the Dub Tail patch](panels/README.md#external-delay). C Delay still sets when the texture starts.

The earlier names Core and Fracas refer to sections of BAMBAM and to the original bench projects. The linked designs below document those prototypes.

## Earlier two-panel studies · 82 HP or 68 HP

[Play the working panel](../../prototypes/bambam-fracas.html) with the BAMBAM+ engine. Compare the 54 HP Core with a [four-view scope](panels/scope-views.png) and the compact 40 HP Core without interrupting playback. Each pairs with the 28 HP Fracas for 38 fixed pots, four assignable performance pots and five encoders. Use the three Fracas toggles to switch the reanimator, Grind and SAG placement. The original 24 HP plate is still available for comparison. [Open Tune](../../prototypes/bambam-fracas.html#tune) for A Pitch, A Sweep, B Pitch, B Gap and C Delay. Scope lines each value up with its encoder. The page keys sit underneath. Hold the silver encoder for a parameter, release and tap encoder 1–4 to assign it to M1–M4. Tap 5 to cancel. Follow the arrow to pick up the current value. A single View button cycles the waveform. Each of the six effect sends has a level pot and a lit switch. [Panel preview](panels/lineup.png) · [Control map and signal paths](panels/README.md) · [Original 24 HP fit sheets](panels/output/pdf/BAMBAM-fit.pdf)

**[A0.1 hardware study](../../shared/bambam/A0/README.md)** · [Core schematic](../../shared/bambam/A0/output/pdf/Core.pdf) · [Fracas schematic](../../shared/bambam/A0/output/pdf/Fracas.pdf) · [Component list](../../shared/bambam/A0/BOM.csv). These are editable KiCad bench designs with external voice and control ports. Validate the moving folder and stereo matrix before building the controller or cutting panels.

## First listen with BAMBAM Classic

Open [BAMBAM Classic](../../prototypes/bambam-classic.html) in a browser and press **Loop**. Start with **Frenchcore**. Turn off Texture to try the two-layer instrument. Move **Gap** from 0 to 50% to hear the bass separate from the punch. Then move **Motion** through zero to reverse the harmonic sweep. Hover over the waveform to see the transfer curve at that time. The dots mark the six knees. The curve shows the folder alone, before Focus, Drive and the return filter.

- **Compare stereo settings** plays the same Frenchcore hit in groups of four. Listen on headphones. First comes mono, then full width at zero detune, full width at ±20 cents, and finally the 60% / ±7 cent starting patch. All four sections have identical mono sums.
- **Four patches** plays four stereo hits each of Frenchcore, Industrial, Reverse bass and Steel drum at their own tempos with the same output pad.
- **Compare the folder** is a mono comparison of the same Frenchcore hit four times per setting. The first four are direct only, the next four use a static folder and the last four use moving thresholds. Whole-beat RMS is matched between sections. The live bypass leaves the direct gains alone.
- **Load audio** replaces the oscillator in the B send. Try a short vocal, kick or metallic hit with no leading silence. Its start follows Gap and its amplitude follows the bass envelope. The direct B sine stays in place. The file stays local and persists when changing patches until cleared or reset.
- **Save WAV** renders one beat, stereo 48 kHz, 16-bit PCM, upstream of monitor volume and mode. This is a sound sketch. A rendered hit repeats exactly, including its noise. A real noise source would vary each time.

## Classic prototype width, detune and mono bass

The original kick remains the center signal **M**. A copy of the folded return feeds the widening signal **S**. Gold on the scope shows M and green shows S. Switch the monitor to **Mono** to hear what a single speaker would reproduce, or **Side** to isolate what the widening adds. A zero return, a bypassed folder or no active sends will give silence in Side.

| Control | What to listen for |
|---|---|
| Width · 0–100% | At zero, the two channels are identical. Increase it to spread the upper harmonics. The two copies have different delays, so width works even at zero detune. |
| Detune · 0–20 cents per copy | Shift one copy up and the other down. At 7 cents the separation is 14 cents. Both copies contribute to Side. The original bass and center stay in tune. |
| Bass mono · fixed | Side is filtered **after** detuning. Its stopband extends through 240 Hz, with a gradual transition to full width around 560 Hz. The separate 120 Hz filter on the folded return still shapes the center. |

Try **60% / ±7 cents** for Frenchcore or **75% / ±13 cents** for Industrial. To spread only the bass growl, send B alone. To widen the metallic texture instead, send C alone. The dry layers always stay centered.

```text
M = dry layers + mono folder return
S = Width × high-pass(delayed, detuned difference of the return)
L = M + S          R = M − S          (L + R) / 2 = M
```

In the model, two read heads restart each beat with a relative delay of 8 ms. Their rates are 2^(±cents/1200). The faster head starts later so that even at 100 BPM and +20 cents it reads only past samples. A 1,201-tap linear-phase high-pass adds 12.5 ms to Side only. Its full response fits inside the beat because the input to the filter fades before the final 25 ms. The processor trades some width at the end of the hit for a clean retrigger. The prototype applies a single headroom trim to Side for the whole rendered hit, then sets Width. It quantizes M and S separately before adding and subtracting them for 16-bit export.

## Original Classic signal path

One trigger starts the entire kick. The dry layers have individual levels and on/off switches. Each can also feed a **single shared** nonlinear path. Turning up the texture can therefore change the sound of the bass. This interaction is the main reason to keep the third layer.

```text
TRIG ─┬─ A   pitch drop → rounded clip → VCA → A
      ├─ B   gap → pitched sine → VCA        → B
      └─ C   delay → rings + noise → VCA     → C

Direct sum of A, B and C ────────────────────────────┐
                                                     ├─ M → stereo matrix
Selected copies of A, B and C → fold gain            │
    → moving knees → focus → drive → LP → HP → return┘
```

| Layer | Job | Proposed analog source |
|---|---|---|
| A · Punch | First few cycles and impact, tune separately from the bass | Resettable oscillator, short fixed snap plus a second pitch envelope, soft clipping and VCA |
| B · Bass | Pitched body, from immediate to offbeat | Resettable sine VCO with pitch CV, delayed amplitude envelope and a parallel copy for the folder |
| C · Texture | Tok, sheet metal or a noisy edge | Two pinged resonators near a 1:1.47 ratio plus band-limited noise. A crossfade and one envelope set the character |

The three sends come **after** their envelopes. The sweep follows the B window when its send is selected. Otherwise it runs from the trigger to the later end of A and C, capped at one beat. A fading voice crosses fewer knees. **Motion** changes the knee spacing independently of this natural change. **Bias** makes the positive and negative half cycles different. **Focus** adds a resonant band before a second saturation stage. The return rolls off above 6.8 kHz and has two cascaded second-order 120 Hz high-pass sections after saturation. Cutting bass after the nonlinear stages lets the fundamental excite the folder while limiting low-frequency cancellation at the mix. Residual low frequencies can still sum or cancel.

| Starting point | Punch | Bass | Texture | Reanimation |
|---|---|---|---|---|
| Frenchcore · 200 BPM | 55 Hz, 13 ms pitch decay | 49 Hz, +129 ms, 6 ms attack | 29 ms tick | B only, forward sweep. At 50% Gap the bass begins at 150 ms. |
| Industrial · 172 BPM | 48 Hz, 26 ms pitch decay | 45 Hz, +17 ms | 520 Hz ring, +5 ms, 280 ms decay | A+B+C, reversed sweep, 395 Hz emphasis |
| Reverse bass · 190 BPM | Short 58 Hz hit | 55 Hz, +85 ms, 76 ms swell | Brief high tick | B only, gentler fold |
| Steel drum · 148 BPM | 72 Hz, 32 ms pitch decay | Level at zero | Resonant pair at the trigger | C only. Mute A to test the texture on its own. |

### Why these choices

I took the phrase “waveform reanimator” to refer to the moving thresholds in [WMD Skorpion](https://wmdevices.com/products/skorpion-waveform-reanimator). That instrument uses a target-seeking vector core. This proposal uses a continuous piecewise-linear transfer and one hit-synchronous sweep. The [DAFx paper on parallel wavefolding](https://www.dafx17.eca.ed.ac.uk/papers/DAFx17_paper_82.pdf) is a useful reference for summing separate folding cells. [On Point Samples' Frenchcore production walkthrough](https://onpointsamples.com/blogs/tutorials/frenchcore-kicks-serum-2) informed the separate attack and the combination of folding, EQ and distortion. The timings and tunings here are audition settings.

## Original Classic hardware ideas

Keep the oscillators, folder, direct path and mono mix analog. Use a controller for trigger timing, pitch and amplitude envelopes, and the sweep voltage. Smooth the output of a multichannel DAC and derive the three threshold references from one bipolar sweep voltage with fixed analog gains and offsets.

**Optional stereo branch.** Digitize only a tap of the folder return, create one filtered Side signal in DSP and feed a single DAC into a matched analog add/subtract pair. Apply Width to Side with a common gain before the split. A fixed stereo headroom allowance is needed in hardware because the software trim looks ahead over a whole hit. Leave the analog M path running if DSP is muted or absent. With the R jack empty, switch the L/MONO jack to M. Taking L alone while stereo is active gives M + S. Check level matching, DAC noise, reset clicks, high-frequency clipping, and actual bass rejection at both jacks on the bench.

- Use a separate optional **quarter-note clock** for Gap. With clock, 0–65% spans 0–195 ms at 200 BPM. Without clock use the same 0–195 ms range in absolute time. Avoid inferring tempo from a sparse kick pattern. On a new trigger, cancel pending delayed events, briefly ramp down any sounding layers, reset and restart. Test rolls and missing clock edges before committing to retrigger timing.
- A fully analog version can use one-shots, envelope generators and a direct millisecond Gap knob. This is the fallback if clock following proves unnecessary. A two-layer build can replace C with a fixed click, trading away the tunable ringing source and its interaction with the bass.
- Consider a digital source only if analog phase reset or pitch tracking proves unsatisfactory. The [SSI2130 datasheet](https://www.soundsemiconductor.com/downloads/ssi2130datasheet.pdf) describes hard sync and sine shaping. Its hard sync is level-sensitive. Use a short reset pulse and check the first cycle on the scope. Resetting the triangle to its low point does not guarantee a sine zero crossing. Test a simpler core for A before buying a second precision VCO.
- Reuse the repository’s [SSI2164 and OPA1679 blocks](../../../hardware/AUDIO-BLOCKS.md) for gain and summing where suitable. A first quad VCA allocation is A, B, C and fold input gain. Drive, return and layer trims can start as manual controls. The model uses a band boost and smooth mathematical clippers. Match those by ear and measurement before selecting a specific filter or clipper circuit.

### Front panel

The [current design](panels/README.md) puts all three layers and both processors on a single 64 HP front. Each A/B/C input replaces its matching internal feed to both processors. The original Classic player’s file input substitutes for the B Fold send alone.

## Analog folding experiment

The browser model runs at 192 kHz internally with a low-pass filter before decimation. The core is memoryless for a fixed sweep position. Let x be the driven send sum, b the bias in ±0.5 units and m the sweep position in ±1. The three positive thresholds stay ordered throughout the sweep. The negative thresholds mirror them.

```text
T1 = 1 + 0.32m       T2 = 3 − 0.60m       T3 = 5 + 0.70m
H(u,T) = max(u − T, 0) − max(−u − T, 0)
u = x + b
F = x − 2H(u,T1) + 2H(u,T2) − 2H(u,T3)
```

Six inverting active half-wave rectifiers provide the excess terms. Each has a second steering diode to maintain feedback when inactive. The two summing amplifiers restore the signs and weights. The design needs eight amplifier sections for the rectifiers and sums, plus input conditioning, threshold drivers and filtering. The [ngspice circuit](tests/folder.cir) includes the rectifiers and both sums. The CV sources and input buffers are ideal.

With a scale of 0.30 V per unit, three unit-peak layers at 8× gain give a worst-case input of ±7.2 V. Unity weighting at the first summer would demand up to about 20.5 V there. The experiment scales the first sum to one quarter and restores the factor of four in the second. Across 25,929 DC points with three bias and three motion positions, peak magnitudes were **5.115 V** at the first sum, **6.671 V** at the output and **7.742 V** at the highest steering driver. Worst deviation from the target curve was **1.986 mV**. These are idealized static results with generic high-gain stages limited to ±9 V. They cannot establish bandwidth, diode recovery, stability, real headroom or noise.

## Reproduce and prototype

From the repository root, with Node and ngspice available, run

```sh
node percussion/modules/bambam/tests/check.mjs --spice --write
```

Omit `--write` to leave the WAVs alone. Omit `--spice` to run the sound checks without ngspice. The tests cover the fold slopes and bias, silence, delay, dry routing, deterministic renders and peak levels. In the simulated Frenchcore bass alone, 24 Fold and Motion combinations changed the measured 49 Hz component by **−0.151 to +0.168 dB** relative to bypass. This uses a Hann-windowed six-cycle projection starting 10 ms into the bass. It says nothing about cancellation from simultaneous A and C or different pitches.

The stereo checks decode the exported 16-bit samples. Across four patches at their defaults and at full width with 0 and ±20 cents, the worst 0–240 Hz Side/Mid ratio was **−101.13 dB**. This compares integrated power in 1 Hz bins on each whole hit zero-padded to one second. Every averaged sample matched the mono PCM value. These measurements cover the rendered audio. The ngspice experiment covers only the folding cell at DC.

1. Breadboard **B and the parallel folder first**. Use an external sine and a ramp for m. Scope the summing and steering outputs through the full gain range. Compare 40, 49, 65 and 90 Hz with the return muted and active. Check threshold feedthrough with the input grounded.
2. Add A. Check repeatability on the first cycle, clipped punch headroom, double triggers and offbeat timing from 160–240 BPM. Compare direct and wet at equal listening levels. Verify the low end through a mono sum.
3. Add C on a separate breadboard. Compare a fixed click against the paired resonators with and without their send. Keep the third layer if it adds a useful independent tone across multiple patches. Test the proposed panel at 1:1 with real caps and cables before schematic freeze.
