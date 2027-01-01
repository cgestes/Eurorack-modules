# Rastouille · Four channels, five modes

**[S7.8 Core and Controls + J1.2](../../production/sets/rastouille-with-j-set/eco/README.md)** · [Pico 2 firmware](./firmware/eco/README.md). Use these three revisions together. S7.8 Controls expects the 2 MΩ pull-ups on J1.2. Earlier X and J boards can report false plug states. The older build guides below describe the S7.5 family.

**[PCBA upload sets and assembly guide](../../production/README.md)** · [Pico 2 player and calibration](hardware/performance/README.md)

**[Bare-board prototype uploads](../../JLCPCB.md)** · [Core](../../production/boards/rastouille-core/bare) · [Controls](../../production/boards/rastouille-controls/bare) · [16 HP fit plate](../../production/faceplates/rastouille) · [Plate preview](hardware/review/Face.png)

[Module and hardware index](../../README.md) · [Engineering studies and earlier prototypes](studies/README.md)

[Play fullscreen](../../prototypes/Rastouille.html?fullscreen=1) · [Four-channel player](../../prototypes/Rastouille.html) · [Try the 12 shapes](../../prototypes/Rastouille-shapes.html) · [Compare the five modes](../../prototypes/Rastouille-modes.html) · [Shape image](images/Rastouille-shapes.png) · [Panel image](images/Rastouille.png)

## Fullscreen

Tap **Fullscreen** or turn a phone sideways. The knobs and jacks move beside the display in landscape. The patch keeps running. The mint corners ask the browser to hide its toolbars. Tap **More → Exit fullscreen** to return to the full editor. A link ending in `?fullscreen=1` starts in the panel view and `?fullscreen=0` keeps the editor on rotation.

- Use the arrows beside the patch name to change patches. **Listen** plays the quantized channels at 1 V/oct. When no channel is quantized, the fullscreen player previews all four outputs at 5 V/oct to keep modulation audible. This changes only the preview oscillators. **Hold** freezes the engine and silences them.
- Tap the LCD to enlarge it. The four channel keys and EDIT still work. Drag up or right to increase a value. **Mode / Shape** opens the same immediate picker as the channel keys. Tap any mode or shape tile to switch live, then **Done** or **Overview**.
- Tap **TR** to send a pulse or **CV** to reach that input. **Inputs** also sets clock divisions and routing. **Quantizer** opens the browser scale editor. **More** gives access to tempo, patch reset, shape variations and the X expander.

## Channel menu

**Select a channel and press EDIT.** Turn to highlight a setting, press to open it, turn to adjust it and press to return to the same tile. Browsing leaves the sound alone. Hold EDIT for the overview. In the browser you can also tap the tiles.

- **[Mode + Shape](../../prototypes/Rastouille.html?fullscreen=1&patch=0&channel=1&menu=channel)** opens the immediate waveform picker. Modes and shapes switch live as you turn or tap, with no auto-cancel timeout.
- **[Quantizer](../../prototypes/Rastouille.html?fullscreen=1&patch=7&channel=1&menu=quantizer)** is one click clockwise from Mode + Shape in all five modes. Its tile shows OFF or the root and scale. Press to open it, then press again to toggle it. Turn to Scale or Root to edit either while bypassed. Switching on recalls those settings.
- **Compare channels** by tapping another number in either menu. Tap the current number to see its waveform. Back in the quantizer returns to the channel menu. Hold EDIT from either page to see all four outputs.

![Channel menu on an LFO with quantization off, and the quantizer on a random loop in C minor](images/Rastouille-menu.png)

## Choosing a mode and shape

**Tap a channel once to see its waveform.** The curve stays on screen as you work. Turn a pot to highlight its value or press EDIT for the channel menu. Hold EDIT to return to the four output traces. In the browser, Escape does the same.

Tap the selected channel again to see all five modes. Turn EDIT to switch modes immediately across the top row—the live curve, description and knob roles (`RATE` / `SHAPE`) update right away. **Push EDIT to step down to the Shape / Loop / Capture row**, turn EDIT to pick the variation live, and **push EDIT again when done** to return to the channel view. You can also tap the same channel key to toggle between the two rows, or hold EDIT to return to the overview.

![Channel 1 switched immediately to AD Bounce with live knob roles](images/Rastouille-picker.png)

The solid tile shows the row EDIT currently changes; the outline shows the active choice in the other row. LFO, AD and PING each offer six shapes. RND offers Free or a loop of 1–16 steps. CV offers Live or Hold capture. The picker stays open until you press Done, hold EDIT or select another channel.

### Reading the waveform

The large graph shows the shape at full level, even when the channel is silent. The voltage in the corner and the four overview traces show the actual digital output commands, including level, pitch processing and mute. These are the views to use when checking a patch.

| Open a channel in the player | What to look for |
|---|---|
| [LFO](../../prototypes/Rastouille.html?fullscreen=1&patch=0&channel=1) | The white dot follows the repeating cycle. Turn SHAPE to move from a ramp through triangle to square. |
| [AD](../../prototypes/Rastouille.html?fullscreen=1&patch=0&channel=2) | A trigger starts one envelope. Turn SHAPE to move the peak and watch the attack and decay times change, even between triggers. |
| [PING](../../prototypes/Rastouille.html?fullscreen=1&patch=4&channel=1) | White ticks mark clock beats. Compare two beats per envelope at ÷2 with two envelopes per beat at ×2. |
| [Random](../../prototypes/Rastouille.html?fullscreen=1&patch=7&channel=1) | An example pattern repeats twice. The white mark shows where the loop restarts. Turn SHAPE to glide between values. |
| [CV Hold](../../prototypes/Rastouille.html?fullscreen=1&patch=5&channel=4) | Grey dots sketch an example input. The purple line shows the response at unit gain. Hold samples at each white tick. Try Live to follow the input continuously. |

![The mode picker and all five channel displays](images/Rastouille-waveforms.png)

| On the module | Result |
|---|---|
| Hold a number and turn EDIT from the overview | Switch the variation live. Release the number and turn EDIT to adjust the amount on a non-Classic shape. |
| Hold a number and click EDIT | Mute or unmute that channel. OUT and its internal CV feed go to zero, EOR stops and the LCD shows MUTE. The voice keeps running and envelope links keep their timing. |
| Hold a number alone for half a second and release | Open the quantizer for that channel (the top bar highlights **RELEASE FOR QUANTIZER** once ready). Turn left for OFF; push or turn right for ON. ON restores the previous scale or starts chromatic. Push while on to edit the scale, then the root. |
| Hold EDIT on a selected channel or in a menu | Return to the overview. Release before a separate global arm or mute. |
| Hold EDIT alone from the overview for 0.8 seconds | Arm or mute all hardware outputs. Individual channel mutes survive this toggle. |

Presets are browser-only. Power cycling clears performance edits and channel mutes. The Pico starts with all outputs globally muted.

## [Play Rastouille X · 16 + 4 HP](../../prototypes/Rastouille-X.html)

**[S7.5 hardware](hardware/README.md)** · [X panel fit sheet](hardware/review/X-fit.pdf) · [23-sheet schematic](hardware/review/Rastouille-S7.5.pdf) · [Trace the three boards](hardware/review/Rastouille-routing.html) · [KiCad projects](hardware/)

[Try S7.5 pulse capture](hardware/review/Rastouille-capture.html) · [Pico bench instructions](hardware/bench/README.md)

CV1–6, CLK and RST now have hardware edge memory alongside the 16-bit ADC. The 16 HP module has ten trigger-capable jacks and the 4 HP expander brings the total to twelve. In the offline pulse demo, select a jack and click **Route to CH 1**. Drag the cursor to inspect each rising edge.

X adds four bipolar MOD knobs and two independently detected 16-bit CV inputs. Open **X · Split chord**, drag CV5 and click the CV6 jack while its slider is at zero. Channels 3–4 now stay put when you move CV5. Choose **16 + 4 HP** on any other patch to use X there. Use the [Pico 2 performance image](hardware/performance/README.md) to run the five modes on the host. The hardware still needs a bench trial.

## [Play Rastouille J · 12 HP joystick](../../prototypes/Rastouille-J.html)

**[J1.0 routed 12 HP hardware](../rastouille-j/hardware/README.md)** · [Panel template and assembly guide](../rastouille-j/hardware/review/Rastouille-J-build.pdf) · [Joystick study](../rastouille-j/README.md)

The [dedicated Pico 2 looper](../rastouille-j/hardware/looper/README.md) and browser share a 250 Hz recorder. Record up to 128 seconds, overdub individual axes and recall 12 gestures. Each platform saves its own takes. The [firmware and source](../rastouille-j/hardware/looper/Rastouille-J1-looper.zip) are separate from the CAD package.

J replaces X on Core J6. The 12 HP prototype has X, Y, twist, an isolated cap switch and both switched CV inputs. Use **68 Ω at Core R1** with the 10 kΩ stick. The [matched Core](../rastouille-j/hardware/host-68R/Rastouille-Core/Rastouille-Core.kicad_pro) keeps the S7.5 routing. Hardware still needs fitting and bench checks. The browser also demonstrates pressure and the alternative J4 connection.

## Playing it

Open the HTML directly. The larger screen mirrors the one in the panel. Every row shows a channel number, mode or shape abbreviation, 2.4 seconds of output history and a time, clock ratio or quantized target note. A white triangle marks the selection. The browser also outlines the selected key in gold. The channel number flashes on a trigger, or on target changes when quantized. The amber lights beside RATE track output magnitude. Voltages show the digital commands sent toward the DAC. The screen cannot measure the voltage actually arriving at a patched destination.

- **Keyboard 1–4** presses the four channel buttons, including holds and adjacent envelope links. Selecting a channel with the keyboard puts focus on EDIT. Use arrows to turn, Enter to push and Escape to return home. The top number row and the numeric keypad both work.
- **Tap a number once** to select a channel, then again to browse. On a keyboard, hold the number and press Enter to mute or unmute. The editor also has a direct mode selector beside the quantizer switch.
- **Turn EDIT** to adjust the selected channel immediately. In the browser drag the silver knob vertically, scroll over it, or focus it and use the arrow keys. The highlighted setting stays visible for 1.6 seconds after a turn from the overview. The setting and channel selection survive the timeout.
- **Press EDIT** to open the [channel menu](#channel-menu). Turn to a setting and press to edit it. Press again to go back to that tile. Hold for 0.55 seconds to return to the overview. In the browser use Enter to press and Escape to go home.
- **Turn a channel pot** to see a larger trace, output voltage, parameter value, CV target and incoming voltage. Classic AD shows separate attack and decay times. Other AD shapes show total length or time to the first peak. This also selects that channel for EDIT unless a press has pinned the editor. External CV alone leaves the overview in place. In the browser drag vertically, use arrow keys or double-click for centre.
- **Hold a number and turn one of its pots** by more than 5% of travel to assign the local CV input to that parameter. The pot value changes too. This shortcut keeps the current depth. In CV mode it chooses the local jack and leaves the generator routing intact.

| Mode | RATE clockwise | SHAPE clockwise | EDIT on turn with Classic | TRIG |
|---|---|---|---|---|
| Green LFO | 64 seconds per cycle through 16 Hz | Rising ramp → triangle → falling ramp → square | Phase offset, 0 to 355° in 5° steps | Sync or Reset |
| Red AD | Shorten from 8 seconds to 7.8 ms | Move peak from 5% to 95% of duration | Curve, −100% to +100%, linear at zero | Restart from zero |
| Amber random | Same as LFO | Stepped → continuous glide | Free or repeat the last 1 to 16 values | Sync or Reset |
| Blue PING | ÷8, ÷4, ÷3, ÷2, ×1, ×2, ×3, ×4, ×8 | Move peak from 5% to 95% of duration | Curve as in AD | Measure clock independently of the link |
| Violet CV | Increase rise time | Increase fall time | Offset | Ignore in Live or capture in Hold |

![Turning the encoder to set the first LFO to a 90 degree offset](images/Rastouille-edit.png)

**Try it.** In Shared clock, drag EDIT up by 126 pixels to put channel 1 at 90°. Tap 3 and turn four clicks clockwise to loop four random values. Tap 1 again to control its phase. Each channel remembers phase, curve and loop length independently. AD and PING share curvature. LFO and random share the trigger setting. A patch reset or power cycle clears edits.

## Clocking and tap tempo

- **PING** waits for two pings between 20 ms and 60 s apart. Its display reads WAIT until the second edge. The rate ratio latches on an input beat. If the external clock stops, PING keeps predicting beats from the last measured interval. Change modes to clear that tempo.
- **Tap tempo** by opening the PING channel menu and choosing TAP TEMPO. Click twice to set the tempo. Each click release supplies one local ping to the selected channel. Turn to exit. Disconnect the incoming clock before tapping, since both sources enter the measurement. In the browser you can also choose 0 V and click Tap twice in the input row. This simulates pulses at the jack, including later normalled inputs.
- **Cycle** repeats at the chosen ratio. A linked PING fires only on its neighbour’s selected event after the clock is established. It takes its duration at that moment. Changes to clock or ratio affect subsequent shots. A second event restarts the shot.
- **LFO and RND** offer TRIG in the channel menu. Sync uses the incoming interval to select a clock ratio. Reset keeps the free speed set by RATE and restarts the cycle on each edge. Random draws a new value on reset. An R marks Reset on the overview.

## Routing

For LFO, AD, RND and PING, **CV IN** selects any of the four physical inputs. **TARGET** selects Rate, Shape or Level. **DEPTH** runs from −100% through zero to +100% in 5% steps. At full depth a ±5 V input changes its destination by up to half the total travel. Each channel accepts one route. Several channels can share an input. In the preview, click a route in the patch table to jump directly to CV IN. Click the voltage to zero that input.

For example, leave channel 1 at CV 1 → Rate +100%. Give channel 2 CV 1 → Shape −50%. Moving the CV 1 slider positive speeds up channel 1 and moves the AD peak earlier on channel 2. Clocked LFO ratio changes take effect on a beat.

**LINK** on AD and **START** on PING appear when the selected channel and the previous one are both envelope modes. Choose Jack for AD or Cycle for PING, the end of the earlier channel’s rise (↑ EOR) or the end of its fall (↓ EOF). Pressing two adjacent envelope buttons together cycles these options. The Start selector does the same in the preview. A link replaces the start event only. The physical normal to the next jack remains intact. Changing either channel to LFO, RND or CV clears the link.

**Try Cascade.** Channel 1 takes a half-speed clock. Channel 2 starts at 1’s peak, 3 starts when 2 finishes and 4 starts at 3’s peak. Move SHAPE on 1 to shift the whole chain. Changing CURVE bends both stages while preserving their timing. LEVEL can silence or invert a channel while it still clocks its neighbour. This timing idea comes from [Quadrax channel links](https://intellijel.com/shop/eurorack/quadrax/).

LFO and random target ±5 V at full level. AD and PING give 0 to +5 V at full clockwise and 0 to −5 V at full anticlockwise. LEVEL at centre is zero. In LFO and RND Sync, clock intervals of 20 ms to 4 s give ratios ÷8, ÷4, ÷2, ×1, ×2, ×3 and ×4. Division changes latch on an edge. A late beat holds the end value until the next edge or timeout at 2½ periods. The first interval uses free speed. Modes and routing are volatile. Random starts from repeatable seeds.

## [Play the four-channel quantizer](../../prototypes/Rastouille.html)

Each channel can quantize its output in any mode. From the channel menu choose **Quantizer**. The first tile toggles pitch processing. The other tiles set the scale, root, octave, scale degree and hysteresis. CV Hold also offers a sampling delay. When the strip of twelve notes is visible, the underline marks the root and white follows the target. OFF remembers your scale, including custom notes.

Open the offline player and click **Listen**. It starts with **Harmony**, an eight-step random pattern in C minor. Channel 1 plays the melody. The other channels read OUT 1 internally and generate a third, fifth and octave. Try Dorian, then **Scale to all**. Tap any of the twelve notes to build your own scale. Amber follows the target. Each output tile shows the target note and actual digital voltage, including any glide.

| Patch | Try this |
|---|---|
| Harmony | Select a channel and change its degree. +2 moves two scale steps from the melody, making a diatonic third in a seven-note scale. |
| Pitch CV | Each channel tracks its own CV jack. Move the four voltage sliders. Switch a channel to Hold and tap ↑ to sample a note. |
| Canon | The first LFO feeds three channels that sample the same melody at different rates. Try different trigger divisions and octaves. |
| Any earlier patch | Choose an output and select a scale. Off bypasses the pitch stage. The original LFO, AD, RND, PING and CV modes remain available. |

**1–4** select channels. Press **Q** or **Q · EDIT** to open the pitch page. Arrows turn EDIT. Enter advances through scale, root, octave, scale degree, hysteresis and, in CV Hold, capture delay. Esc returns home. Changing the scale on one channel leaves the others untouched until you choose **Scale to all**. That copies just the scale, custom pattern and root. Hold and Reset in the top bar act on the whole player.

In quantized CV mode, RATE sets the glide time from 0 to 500 ms per volt, SHAPE transposes by up to 12 semitones before rounding and LEVEL sets bipolar gain. Set RATE fully left, SHAPE to centre and LEVEL fully right for direct tracking. The ordinary EDIT offset also applies before snapping. CV Hold waits 1 ms by default to let a simultaneous pitch change settle. Set it to zero if the pitch is already stable. With quantization Off, RATE and SHAPE resume independent rise and fall slew.

The browser models ±5 V at 8 kHz, with 0 V mapped to C3 for audition. Each changed target starts a 5 ms event for the virtual EOR indicator, independent of the envelope events used for internal links. The screen stretches the flash for visibility. Hysteresis defaults to 4 cents beyond each midpoint. Target notes stay within the output rails. The preview oscillators only monitor quantized channels and do not change the CV. Resetting the patch reloads its initial values.

The browser runs the [C++ pitch engine](src/pitch.h) in WebAssembly. The [S7.5 diagnostic](hardware/bench/README.md) tests the electronics. The [J looper](../rastouille-j/hardware/looper/README.md) records and replays gestures. The separate performance image shares the browser’s voice and pitch engines.

![Harmony patch and pitch editor](images/Rastouille-pitch.png)

[View the Harmony patch](images/Rastouille-harmony.png)

## Modes and variations

AD and PING each offer six envelope shapes. LFO has six waveforms with their own controls. All five modes share three pots per channel and one EDIT encoder.

## Try Contours

Open [Rastouille.html](../../prototypes/Rastouille.html) offline. The **Contours** preset starts with a 120 BPM clock. Channel 1 bounces once every two beats. Its first peak triggers a double attack on 2. Try outputs 1 and 2 on a filter and VCA. Move SHAPE 1 to shift the double attack, then turn EDIT to change how long the ball keeps bouncing. Channel 3 runs FM once per beat. Channel 4 runs twice per beat and sweeps through its waveforms every four cycles.

**Choose Mode + Shape in the channel menu.** Tap the selected number to move to the lower row. Turn EDIT to preview a variation and press to apply it. The SHAPE pot continues to adjust the waveform or envelope skew. Random offers loop lengths and CV offers Live or Hold.

**For a shortcut, hold a channel number and turn EDIT.** Release the number and turn EDIT to adjust the selected shape’s main parameter. Each detent changes Ratchet by one hit or Steps by one level. Other amounts move in 5% increments. Classic gives immediate access to curve or phase on a turn. In the browser, the selector below the panel follows the same setting. Each channel remembers the shape and amounts separately for AD, PING and LFO until a preset change or restart.

**Try it with the keyboard.** On Contours, press **2** to select channel 2, **Enter** to open its menu and **Enter** again for Mode + Shape. Press **2** to switch rows. The right arrow previews Ratchet in place of Double. Press **Enter** to apply, then use the arrows to change the hit count. Hold **2** and press the left arrow to go back to Double.

![The SHAPE menu on channel 2 with Ratchet selected](images/Rastouille-shape-menu.png)

![Twelve choices with Bounce and FM compared to Classic](images/Rastouille-shapes.png)

The [shape guide](../../prototypes/Rastouille-shapes.html) plots four beats of the shared 8 kHz engine. White dots are input pulses. The thin grey line is Classic with your current knob positions. The large plot reflects edits. The thumbnails show fixed examples for identification.

| AD or PING | What you hear when driving a VCA | LFO | What it does |
|---|---|---|---|
| Classic | One attack and decay. EDIT bends both stages. | Classic | Sweep from rising ramp through triangle and falling ramp to square. EDIT shifts phase. |
| Bend | Make one stage sharper and the other rounder. At 50% the base curve returns. | Fold | Add peaks by reflecting the wave at its limits. EDIT raises drive. |
| Double | Two hits. The second starts 43% of the way through. EDIT sets its relative level. | Steps | Quantize the voltage. Turn from off through 16 levels to two. |
| Ratchet | Divide the duration into two to eight fading hits. | FM | Vary speed three times within a cycle. High depths briefly reverse the wave. |
| Bounce | Six progressively shorter arcs. EDIT sets how much energy survives each bounce. | Morph | Sweep SHAPE over four cycles. EDIT sets the sweep depth. |
| Vary | Randomize peak position and level on each trigger. EDIT sets how far they move. | Drift | Glide toward a new random shape each cycle. EDIT limits the excursion. |

**Link timing.** RATE still sets the entire duration or ratio. SHAPE moves the peak within each attack and decay. Each complete contour sends one end-of-rise at its first peak and one end-of-fall at the finish. The smaller peaks stay inside the channel. A retrigger can interrupt a contour before its end. At extreme rates and skews, peaks shorter than the 125 µs sample spacing can fall between samples. Vary and Drift use repeatable random sequences separate from the RND generator.

The [five-mode guide](../../prototypes/Rastouille-modes.html) shows each generator or processor on its own. Choose a variation beside LFO, AD or Ping. Select Classic to adjust the underlying phase or curve. Linked and CV examples show their input in grey. The panel runs four channels at once.

See the [earlier prototypes](studies/README.md) for previous versions of the controls.

## Try CV lab

Open [Rastouille.html](../../prototypes/Rastouille.html) in a browser. Select **CV lab** to make two pairs.

- Channel 1 generates random steps. Channel 2 takes OUT 1 internally and slews up faster than it slews down. Turn SHAPE 2 fully left for instant drops with gradual rises.
- Channel 3 generates a triangle. Channel 4 samples OUT 3 twice per beat. Switch 4 from Hold to Live in the Start column to compare the staircase with the continuous wave. Turn LEVEL 4 left of centre to invert it. Turn EDIT after tapping 4 to add offset.

To build a similar patch on hardware, put the receiving channel in CV mode, press EDIT and choose INPUT. Turn to select the source, then press to return and choose CAPTURE for Live or Hold. Hold EDIT for the overview. Tapping the route in the browser jumps to INPUT. A normalled clock can be present at TRIG in either setting.

| Control in CV mode | What it does |
|---|---|
| RATE | Rise time for an upward input change. Fully left follows instantly. |
| SHAPE | Fall time for a downward input change. Fully left follows instantly. |
| LEVEL | Gain from −1 to +1. Centre silences the input and leaves the offset. |
| EDIT | Offset from −5 V to +5 V in 100 mV steps. |
| INPUT | Any of the four physical CV jacks or one of the three other channel outputs. |
| CAPTURE | Live tracks continuously. Hold samples on rising TRIG edges and keeps the last value between edges. |

The order is **input → optional sample and hold → rise/fall slew → gain → offset → ±5 V limit**. Slew times range from immediate to 2 s for a 5 V change. A 10 V excursion takes twice as long. Entering CV in Hold starts with zero until the first trigger. Switching from Live to Hold freezes the most recent sample until the next trigger. Times apply before inversion. Set both slew knobs to zero to use a plain attenuverter or a hard sample and hold.

Internal sources read the previous 8 kHz output frame, a fixed delay of 125 µs in either direction. A CV jack still scans at 1 kHz. A trigger captures the last available sample. External high-frequency tracking and precision pitch work have not been validated. CV mode remembers its source separately from the other modes’ CV target and depth.

## What fits from Stages

Pages 2–5 of the [Qiemem cheat sheets by Philip Belesky](https://raw.githubusercontent.com/qiemem/eurorack/bipolar/stages/resources/Stages%20Qiemem%20Cheatsheets.pdf) show 16 standalone configurations. The [guide](../../prototypes/Rastouille-modes.html#refs) compares them by musical function. It uses our own controls and parameter ranges.

- The four free or clocked oscillator and random cases map to LFO and RND. CV covers separate or equal rise and fall, scaling, sampling and scaled sampling.
- AD at minimum peak position approximates a decay with a short attack. RND can repeat a captured pattern. A probabilistic shift register would also alter the pattern over time.
- The two CV delay ranges, adjustable gate width, probability gates and a smooth chaotic source remain ideas. They have no dedicated modes in the player.

## Play Ping pair

Open [Rastouille.html](../../prototypes/Rastouille.html) directly in a browser. Select **Ping pair** to restore this patch at any time. The 120 BPM clock enters TRIG 1 and passes down the normalled jacks.

| Channel | Role | What to listen or look for |
|---|---|---|
| 1 | PING ÷2, Cycle | One 1,000 ms envelope every two beats. Turn SHAPE 1 to move its peak. |
| 2 | PING ×2, start at 1 ↑ Rise | A 250 ms inverted envelope starts when channel 1 peaks. RATE 2 sets its length. |
| 3 | LFO, Reset | The clock restarts an independent 1.5 Hz LFO on every beat. Select Sync in the Start column to compare. |
| 4 | Random, Sync | Two values per beat. Tap 4 and turn EDIT four clicks to repeat four values. |

![A shift from a 25 percent peak to a 75 percent peak moves the next envelope by 500 milliseconds](images/Rastouille-timing.png)

Drag SHAPE 1 upward. At 75%, channel 2 moves to the last quarter of the cycle while its length stays at 250 ms. Change the second Trigger selector from Follow 1 to Clock ×2. Its length halves to 125 ms and its start still follows the first peak. Try using output 1 to open a filter and output 2 to duck a VCA with a positive bias.

The panel LCD shows both output histories while adjusting the first peak. In the browser the extra drawing below the panel projects one cycle at the current settings. The projection responds immediately to a new skew. A rise event that has already fired waits until the next cycle. The LCD shows what actually happened in the signal engine.

![The physical screen design shows the two linked channels and the timing of the first peak](images/Rastouille-ping.png)

The demo loads a simulated patch with a clock and preset knob positions. To recreate the pair, select PING on channels 1 and 2, patch a clock into TRIG 1, leave TRIG 2 unpatched, set RATE 1 to ÷2 and RATE 2 to ×2, and set START 2 to 1 EOR. Set LEVEL 1 positive and LEVEL 2 negative.

## Panel drawing

The player uses DIN lettering, black, gold and white, ten gold ticks around each knob, gold legend plates on the eight outputs and the full signature. Three gold ribbons between the channels draw an LFO, an envelope and stepped random. On X, two gold traces show how CV5 reaches all four MOD knobs until CV6 is patched and takes over knobs 3 and 4.

The player places jack legends under the nuts to clear the LEVEL legends on the 11.5 mm grid. Its title baseline is 6.6 mm from the top. The tagline is part of the study. For production artwork, follow the [current panel style](../../../PANEL-STYLE.md).

![Rastouille player and its 320 by 172 pixel frame buffer](images/Rastouille.png)

## Design references

- [O_C T4.1 / O.R.N.8](https://github.com/PaulStoffregen/O_C_T41) and [Phazerville](https://firmware.phazerville.com/) are the main hardware and four-part interface references. The [comparison](studies/Ornament-and-Crime.md) covers the original, µO_C, Teensy 4.0 upgrade and T4.1 redesign. The two Rastouille Bench sheets apply the test-point approach to our own supply rails and converter ranges.
- [Peaks Dead Man’s Catch v0.7 beta](https://github.com/timchurches/Mutated-Mutables/releases/tag/DMC-v0.7-beta) inspired the extra attacks, bouncing ball, random accents and internal LFO modulation. These are original Rastouille algorithms. Double schedules its second attack from a single trigger. Vary preserves the end time. FM uses periodic phase modulation to keep the cycle boundary on the beat.
- The [Quadrax manual, pages 17 and 28–30](https://intellijel.com/downloads/manuals/quadrax_manual_1.4.5_2026.09.11.pdf) informed the opposing envelope curves and continuously variable LFO shapes.
- The [4ms PEG](https://4mscompany.com/peg.php) separates the length of the cycle from its skew and curvature. The [Mini PEG manual](https://4mscompany.com/media/MPEG/manual/MiniPEG-manual-v1.0a.pdf) also separates the input clock from the trigger and offers cycling. In Rastouille the existing TRIG jack supplies the clock. A neighbour can supply the separate start internally, so this version has no dedicated second trigger jack per channel.
- [Qiemem’s Stages v1.3.0 release](https://github.com/qiemem/eurorack/releases/tag/v1.3.0) and its [segment guide](https://github.com/qiemem/eurorack/blob/v1.3.0/stages/README.md) prompted the independent Sync or Reset choice. The choice lives on the display because the S5 inputs sense edges only. S6.1 adds plug detection.
- [Intellijel Quadrax](https://intellijel.com/shop/eurorack/quadrax/) inspired the four independent channels and the end-of-rise and end-of-fall links. Combining these links with a separately timed shot is the point of this patch.
- The [HAGIWO MOD2](https://note.com/solder_state/n/nce8f7defcf98?hl=en) is a useful RP2350 reference. [HENDL’s scan routine](https://github.com/wgd-modular/hendl-firmware/blob/main/src/adc_mux.c) demonstrates the 4051 approach.
- [Bela hardware references](studies/Bela.md) and the [16-bit converter study](studies/cv16/README.md) cover voltage ranges and audio-rate modulation.

## Reproduce

The browser uses the [shapes](src/shapes.h), [modulation](src/voice.h), [ping timing](src/ping.h), [encoder](src/encoder.h), [button](src/monitor.h) and [display](src/screen.h) code in `src/`. Run from `modulation/modules/rastouille` with a WebAssembly-capable clang++, wasm-ld, Node, Playwright and Chrome.

For browser-only edits, use `python3 build_preview.py --ui-only` from `src/` to retain the embedded WebAssembly. Both standalone players include the fullscreen HTML, CSS and JavaScript from that folder. Rebuild the [Rackapp copies](../../../rack/README.md#player-pages) after changing a player.

```sh
cd src
python3 check_panel.py
python3 build_preview.py
node check_player.cjs
node check_expander.cjs
node check_fullscreen.cjs
node check_fullscreen.cjs --webkit
```
