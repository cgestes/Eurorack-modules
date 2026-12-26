# Rastouille · Four channels, five modes

## [Play Rastouille X · 16 + 4 HP](Rastouille-X.html)

**[S7.5 hardware](routing-s7.5/README.md)** · [Panel fit sheet](routing-s7.5/review/X-fit.pdf) · [23-sheet schematic](routing-s7.5/review/Rastouille-S7.5.pdf) · [Trace the three boards](routing-s7.5/review/Rastouille-routing.html) · [Editable review archive](routing-s7.5/Rastouille-S7.5-editable.zip)

[Try S7.5 pulse capture](routing-s7.5/review/Rastouille-capture.html) · [Pico bench instructions](routing-s7.5/bench/README.md) · [Earlier S7.4 hardware](routing-s7.4/README.md) · [Why change the input circuit?](studies/trigger-capture/README.md)

CV1–6, CLK and RST now have hardware edge memory alongside the 16-bit ADC. The 16 HP module has ten trigger-capable jacks and the 4 HP expander brings the total to twelve. In the offline pulse demo, select a jack and click **Route to CH 1**. Drag the cursor to inspect each rising edge.

X adds four bipolar MOD knobs and two independently detected 16-bit CV inputs. Open **X · Split chord**, drag CV5 and click the CV6 jack while its slider is at zero. Channels 3–4 now stay put when you move CV5. Choose **16 + 4 HP** on any other patch to use X there. The S7.5 Pico image is for bench diagnostics. The playable music engine runs in the browser.

## [Try Rastouille J · Joystick study](studies/joystick/Rastouille-J.html)

**[J1.0 routed 12 HP hardware](routing-j1/README.md)** · [Panel template and assembly guide](routing-j1/review/Rastouille-J-build.pdf) · [Editable KiCad](routing-j1/Rastouille-J1-editable.zip) · [Joystick study](studies/joystick/README.md)

The [dedicated Pico 2 looper](routing-j1/looper/README.md) and browser share a 250 Hz recorder. Record up to 128 seconds, overdub individual axes and recall 12 gestures. Each platform saves its own takes. The [firmware and source](routing-j1/looper/Rastouille-J1-looper.zip) are separate from the CAD package.

J replaces X on Core J6. The 12 HP prototype has X, Y, twist, an isolated cap switch and both switched CV inputs. Use **68 Ω at Core R1** with the 10 kΩ stick. The [matched Core](routing-j1/host-68R/Rastouille-Core/Rastouille-Core.kicad_pro) keeps the S7.5 routing. Hardware still needs fitting and bench checks. The browser also demonstrates pressure and the alternative J4 connection.

## [Play the four-channel quantizer](Rastouille.html)

**[S7.3 buffered CV hardware](routing-s7.3/README.md)** · [18-sheet schematic](routing-s7.3/review/Rastouille-S7.3.pdf) · [Copper viewer](routing-s7.3/review/Rastouille-routing.html) · [Pitch tests](routing-s7.3/simulation/README.md) · [Editable project and player](routing-s7.3/Rastouille-S7.3-editable.zip)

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

This player runs the [C++ pitch engine](pitch.h) in WebAssembly. S7.3 uses the 18-jack panel layout and the player simulates routing. The S7.3 UF2 is still a converter and jack diagnostic. Full performance firmware, on-board pitch calibration, measured tracking and physical EOR pulse timing remain open. The older S5 firmware targets different hardware.

![Harmony patch and pitch editor](Rastouille-pitch.png)

## Earlier hardware

**[S7.2 routed prototype](routing-s7.2/README.md)** · [Simulation bench](routing-s7.2/review/Rastouille-simulation.html) · [17-sheet schematic](routing-s7.2/review/Rastouille-S7.2.pdf) · [Copper viewer](routing-s7.2/review/Rastouille-routing.html) · [Tests and limits](routing-s7.2/simulation/README.md) · [Editable project for review](routing-s7.2/Rastouille-S7.2-editable.zip)

S7.2 changes the four output feedback networks and captures short TRIG pulses on GP0–3. Physical rail protection, output stability and timing still need bench verification.

**[S7.1 independent routing](routing-codex/README.md)** · [Trace nets and locate parts](routing-codex/review/Rastouille-routing.html) · [Core](routing-codex/Rastouille-Core/Rastouille-Core.kicad_pcb) · [Panel](routing-codex/Rastouille-Panel/Rastouille-Panel.kicad_pcb) · Use the matching S7.1 pair. The stack positions differ from S7.

**S7 hardware (D1-Compact 16 HP · 18 jacks · LED buttons · I2C)** · [17-sheet PDF](schematic-s7/output/pdf/Rastouille-S7.pdf) · [Circuit and upgrades](schematic-s7/README.md) · [Pico 2 bench firmware](schematic-s7/bench/README.md)

**Previous S6.1 hardware** · [17-sheet PDF](schematic-s6/output/pdf/Rastouille-S6.1.pdf) · [Editable KiCad archive](schematic-s6/output/Rastouille-S6.1-KiCad.zip) · [Circuit and first tests](schematic-s6/README.md) · [Pico 2 bench firmware](schematic-s6/bench/README.md)

[Try automatic plug detection](schematic-s6/output/Rastouille-Patch.html) · [Preview](schematic-s6/output/Rastouille-Patch.png) · [Previous S6 archive](schematic-s6/output/Rastouille-S6-KiCad.zip)

S6.1 senses every CV and TRIG plug, including cables at 0 V. The display shows both the physical connections and the source each channel follows. One patched TRIG can drive the next empty channels. A detected CV clock can drive channels with no preceding or local TRIG. The new panel needs the S6.1 scanner firmware.

S6.1 keeps the four-channel panel and moves CV to dedicated 16-bit converters. Every output can use 0–10 V or ±5 V with either envelopes or LFOs. The design targets 32 kS/s per output and 8 kS/s per input. The S6.1 bench firmware tests the hardware. The five-mode player below still uses S5. Keep each revision’s boards and firmware together.

[Try the 12 shapes](Rastouille-shapes.html) · [Play the four-channel patch](Rastouille.html) · [Compare the five modes](Rastouille-modes.html) · [Shape image](Rastouille-shapes.png) · [Panel image](Rastouille.png)

**Previous S5.1 hardware** · [12-sheet PDF](schematic/output/pdf/Rastouille-S5.1.pdf) · [KiCad projects and bench notes](schematic/README.md) · [Ornament & Crime hardware references](schematic/Ornament-and-Crime.md)

[16-bit CV study and checks](cv16/README.md) · [Bela hardware references](Bela.md) · [Try output ranges and audio-rate modulation](cv16/Rastouille-ranges.html)

S5 gives AD and PING six envelope shapes each, and LFO six waveforms with their own controls. Random and CV keep their S4 behaviour. The 16 HP panel still has three pots per channel and one shared EDIT encoder.

## Try Contours

Open [Rastouille.html](Rastouille.html) offline. The **Contours** preset starts with a 120 BPM clock. Channel 1 bounces once every two beats. Its first peak triggers a double attack on 2. Try outputs 1 and 2 on a filter and VCA. Move SHAPE 1 to shift the double attack, then turn EDIT to change how long the ball keeps bouncing. Channel 3 runs FM once per beat. Channel 4 runs twice per beat and sweeps through its waveforms every four cycles.

**Press EDIT twice from the overview** to open SHAPE in LFO, AD or PING. Turn EDIT to choose the waveform. The first menu row still controls phase or curve. The third row takes you to CV IN. The SHAPE pot continues to adjust the waveform or envelope skew. Random and CV have their own menus.

**For a shortcut, hold a channel number and turn EDIT.** Release the number and turn EDIT to adjust the selected shape’s main parameter. Each detent changes Ratchet by one hit or Steps by one level. Other amounts move in 5% increments. Classic gives immediate access to curve or phase on a turn. In the browser, the selector below the panel follows the same setting. Each channel remembers the shape and amounts separately for AD, PING and LFO until a preset change or restart.

**Try it with the keyboard.** On Contours, press **2**, then **Enter** twice. A right arrow changes Double to Ratchet. Press **Esc**, then use the arrows to change the hit count. Hold **2** and press the left arrow to go back to Double.

![The SHAPE menu on channel 2 with Ratchet selected](Rastouille-shape-menu.png)

![Twelve choices with Bounce and FM compared to Classic](Rastouille-shapes.png)

The [shape guide](Rastouille-shapes.html) plots four beats of the shared 8 kHz engine. White dots are input pulses. The thin grey line is Classic with your current knob positions. The large plot reflects edits. The thumbnails show fixed examples for identification.

| AD or PING | What you hear when driving a VCA | LFO | What it does |
|---|---|---|---|
| Classic | One attack and decay. EDIT bends both stages. | Classic | Sweep from rising ramp through triangle and falling ramp to square. EDIT shifts phase. |
| Bend | Make one stage sharper and the other rounder. At 50% the base curve returns. | Fold | Add peaks by reflecting the wave at its limits. EDIT raises drive. |
| Double | Two hits. The second starts 43% of the way through. EDIT sets its relative level. | Steps | Quantize the voltage. Turn from off through 16 levels to two. |
| Ratchet | Divide the duration into two to eight fading hits. | FM | Vary speed three times within a cycle. High depths briefly reverse the wave. |
| Bounce | Six progressively shorter arcs. EDIT sets how much energy survives each bounce. | Morph | Sweep SHAPE over four cycles. EDIT sets the sweep depth. |
| Vary | Randomize peak position and level on each trigger. EDIT sets how far they move. | Drift | Glide toward a new random shape each cycle. EDIT limits the excursion. |

**Link timing.** RATE still sets the entire duration or ratio. SHAPE moves the peak within each attack and decay. Each complete contour sends one end-of-rise at its first peak and one end-of-fall at the finish. The smaller peaks stay inside the channel. A retrigger can interrupt a contour before its end. At extreme rates and skews, peaks shorter than the 125 µs sample spacing can fall between samples. Vary and Drift use repeatable random sequences separate from the RND generator.

The [five-mode guide](Rastouille-modes.html) shows each generator or processor on its own. Choose a variation beside LFO, AD or Ping. Select Classic to adjust the underlying phase or curve. Linked and CV examples show their input in grey. The panel runs four channels at once.

Previous previews remain available for [S4](B-MOD-S4.html), [S4 modes](B-MOD-modes-S4.html), [S3](B-MOD-S3.html), [S2](B-MOD-S2.html), [S1](B-MOD-S1.html) and [A0](B-MOD-A0.html).

## Try CV lab

Open [Rastouille.html](Rastouille.html) in a browser. Select **CV lab** to make two pairs.

- Channel 1 generates random steps. Channel 2 takes OUT 1 internally and slews up faster than it slews down. Turn SHAPE 2 fully left for instant drops with gradual rises.
- Channel 3 generates a triangle. Channel 4 samples OUT 3 twice per beat. Switch 4 from Hold to Live in the Start column to compare the staircase with the continuous wave. Turn LEVEL 4 left of centre to invert it. Turn EDIT after tapping 4 to add offset.

To build a similar patch on hardware, put the receiving channel in CV mode, press EDIT twice from the overview to reach INPUT and turn to the source you want. The next press reaches CAPTURE. A final press or a hold returns to the overview. Tapping the route in the browser jumps to INPUT. A normalled clock can be present at TRIG in either setting.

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

Pages 2–5 of the [Qiemem cheat sheets by Philip Belesky](https://raw.githubusercontent.com/qiemem/eurorack/bipolar/stages/resources/Stages%20Qiemem%20Cheatsheets.pdf) show 16 standalone configurations. The [guide](Rastouille-modes.html#refs) compares them by musical function. It uses our own controls and parameter ranges.

- The four free or clocked oscillator and random cases map to LFO and RND. CV covers separate or equal rise and fall, scaling, sampling and scaled sampling.
- AD at minimum peak position approximates a decay with a short attack. RND can repeat a captured pattern. A probabilistic shift register would also alter the pattern over time.
- The two CV delay ranges, adjustable gate width, probability gates and a smooth chaotic source remain ideas. They have no dedicated modes in S5.

## Play Ping pair

Open [Rastouille.html](Rastouille.html) directly in a browser. Select **Ping pair** to restore this patch at any time. The 120 BPM clock enters TRIG 1 and passes down the normalled jacks.

| Channel | Role | What to listen or look for |
|---|---|---|
| 1 | PING ÷2, Cycle | One 1,000 ms envelope every two beats. Turn SHAPE 1 to move its peak. |
| 2 | PING ×2, start at 1 ↑ Rise | A 250 ms inverted envelope starts when channel 1 peaks. RATE 2 sets its length. |
| 3 | LFO, Reset | The clock restarts an independent 1.5 Hz LFO on every beat. Select Sync in the Start column to compare. |
| 4 | Random, Sync | Two values per beat. Tap 4 and turn EDIT four clicks to repeat four values. |

![A shift from a 25 percent peak to a 75 percent peak moves the next envelope by 500 milliseconds](Rastouille-timing.png)

Drag SHAPE 1 upward. At 75%, channel 2 moves to the last quarter of the cycle while its length stays at 250 ms. Change the second Trigger selector from Follow 1 to Clock ×2. Its length halves to 125 ms and its start still follows the first peak. Try using output 1 to open a filter and output 2 to duck a VCA with a positive bias.

The panel LCD shows both output histories while adjusting the first peak. In the browser the extra drawing below the panel projects one cycle at the current settings. The projection responds immediately to a new skew. A rise event that has already fired waits until the next cycle. The LCD shows what actually happened in the signal engine.

![The physical screen design shows the two linked channels and the timing of the first peak](Rastouille-ping.png)

The demo loads a simulated patch with a clock and preset knob positions. The Pico firmware still starts with LFO, AD, RND and LFO, and reads actual pot positions. To recreate the pair, select PING on channels 1 and 2, patch a clock into TRIG 1, leave TRIG 2 unpatched, set RATE 1 to ÷2 and RATE 2 to ×2, and set START 2 to 1 EOR. Set LEVEL 1 positive and LEVEL 2 negative.

## Design references

- [O_C T4.1 / O.R.N.8](https://github.com/PaulStoffregen/O_C_T41) and [Phazerville](https://firmware.phazerville.com/) are the main hardware and four-part interface references. The [comparison](schematic/Ornament-and-Crime.md) covers the original, µO_C, Teensy 4.0 upgrade and T4.1 redesign. The two Rastouille Bench sheets apply the test-point approach to our own supply rails and converter ranges.
- [Peaks Dead Man’s Catch v0.7 beta](https://github.com/timchurches/Mutated-Mutables/releases/tag/DMC-v0.7-beta) inspired the extra attacks, bouncing ball, random accents and internal LFO modulation. These are original Rastouille algorithms. Double schedules its second attack from a single trigger. Vary preserves the end time. FM uses periodic phase modulation to keep the cycle boundary on the beat.
- The [Quadrax manual, pages 17 and 28–30](https://intellijel.com/downloads/manuals/quadrax_manual_1.4.5_2026.09.11.pdf) informed the opposing envelope curves and continuously variable LFO shapes.
- The [4ms PEG](https://4mscompany.com/peg.php) separates the length of the cycle from its skew and curvature. The [Mini PEG manual](https://4mscompany.com/media/MPEG/manual/MiniPEG-manual-v1.0a.pdf) also separates the input clock from the trigger and offers cycling. In Rastouille the existing TRIG jack supplies the clock. A neighbour can supply the separate start internally, so this version has no dedicated second trigger jack per channel.
- [Qiemem’s Stages v1.3.0 release](https://github.com/qiemem/eurorack/releases/tag/v1.3.0) and its [segment guide](https://github.com/qiemem/eurorack/blob/v1.3.0/stages/README.md) prompted the independent Sync or Reset choice. The choice lives on the display because the S5 inputs sense edges only. S6.1 adds plug detection.
- [Intellijel Quadrax](https://intellijel.com/shop/eurorack/quadrax/) inspired the four independent channels and the end-of-rise and end-of-fall links. Combining these links with a separately timed shot is the point of this patch.

The browser and Pico 2 share [shapes](shapes.h), [modulation](voice.h), [ping timing](ping.h), [encoder editing](encoder.h), [button handling](monitor.h) and [LCD drawing](screen.h) code. The firmware builds for Pico 2. Physical display, encoder, circuit and timing have yet to be bench tested. S5 uses the twelve-pot, four-channel S2 wiring. The S5 firmware is incompatible with S6, S6.1, the separate three-channel B:MOD study, S1, A0 and HENDL.

![Rastouille S5 and its 320 by 172 pixel frame buffer](Rastouille.png)

## Playing it

Open the HTML directly. The larger screen mirrors the one in the panel. Every row shows a channel number, mode or shape abbreviation, 2.4 seconds of output history and a time, clock ratio or quantized target note. A white triangle marks the selection. The browser also outlines the selected key in gold. The channel number flashes on a trigger, or on target changes when quantized. The amber lights beside RATE track output magnitude. Voltages show the digital commands sent toward the DAC. The screen cannot measure the voltage actually arriving at a patched destination.

- **Keyboard 1–4** presses the four channel buttons, including holds and adjacent envelope links. Selecting a channel with the keyboard puts focus on EDIT. Use arrows to turn, Enter to push and Escape to return home. The top number row and the numeric keypad both work.
- **Tap a number once** to select a channel. Repeated taps in the player keep the mode. Use the mode selector beside Quantize to change it. The historical S5 firmware still cycles modes on a second tap.
- **Turn EDIT** to adjust the selected channel immediately. In the browser drag the silver knob vertically, scroll over it, or focus it and use the arrow keys. The highlighted setting stays visible for 1.6 seconds after a turn from the overview. The setting and channel selection survive the timeout.
- **Press EDIT** from the overview to keep the first field open. Each subsequent press advances one row. If a quick turn already opened the first row, the next press advances directly to the second row. Turn the encoder to change the highlighted value. Press after the last row or **hold for 0.55 seconds** to return to the overview. In the browser Enter advances and Escape returns.
- **Turn a channel pot** to see a larger trace, output voltage, parameter value, CV target and incoming voltage. Classic AD shows separate attack and decay times. Other AD shapes show total length or time to the first peak. This also selects that channel for EDIT unless a press has pinned the editor. External CV alone leaves the overview in place. In the browser drag vertically, use arrow keys or double-click for centre.
- **Hold a number and turn one of its pots** by more than 5% of travel to assign the local CV input to that parameter. The pot value changes too. This shortcut keeps the current depth. In CV mode it chooses the local jack and leaves the generator routing intact.

| Mode | RATE clockwise | SHAPE clockwise | EDIT on turn with Classic | TRIG |
|---|---|---|---|---|
| Green LFO | 64 seconds per cycle through 16 Hz | Rising ramp → triangle → falling ramp → square | Phase offset, 0 to 355° in 5° steps | Sync or Reset |
| Red AD | Shorten from 8 seconds to 7.8 ms | Move peak from 5% to 95% of duration | Curve, −100% to +100%, linear at zero | Restart from zero |
| Amber random | Same as LFO | Stepped → continuous glide | Free or repeat the last 1 to 16 values | Sync or Reset |
| Blue PING | ÷8, ÷4, ÷3, ÷2, ×1, ×2, ×3, ×4, ×8 | Move peak from 5% to 95% of duration | Curve as in AD | Measure clock independently of the link |
| Violet CV | Increase rise time | Increase fall time | Offset | Ignore in Live or capture in Hold |

![Turning the encoder to set the first LFO to a 90 degree offset](Rastouille-edit.png)

**Try it.** In Shared clock, drag EDIT up by 126 pixels to put channel 1 at 90°. Tap 3 and turn four clicks clockwise to loop four random values. Tap 1 again to control its phase. Each channel remembers phase, curve and loop length independently. AD and PING share curvature. LFO and random share the trigger setting. A patch reset or power cycle clears edits.

## Clocking and tap tempo

- **PING** waits for two pings between 20 ms and 60 s apart. Its display reads WAIT until the second edge. The rate ratio latches on an input beat. If the external clock stops, PING keeps predicting beats from the last measured interval. Change modes to clear that tempo.
- **Tap tempo** by holding the PING channel number and clicking EDIT twice. Each click release supplies one local ping. In the browser, choose 0 V on the row to silence any incoming clock and click Tap twice. This simulates a pulse at the jack, which also passes to later normalled inputs. The physical button chord is local to the selected channel. Clock and tap pulses both enter the timing measurement, so disconnect the clock before tapping.
- **Cycle** repeats at the chosen ratio. A linked PING fires only on its neighbour’s selected event after the clock is established. It takes its duration at that moment. Changes to clock or ratio affect subsequent shots. A second event restarts the shot.
- **LFO and RND** offer TRIG on the last row of EDIT. Sync uses the incoming interval to select a clock ratio. Reset keeps the free speed set by RATE and restarts the cycle on each edge. Random draws a new value on reset. An R marks Reset on the overview.

## Routing

For LFO, AD, RND and PING, **CV IN** selects any of the four physical inputs. **TARGET** selects Rate, Shape or Level. **DEPTH** runs from −100% through zero to +100% in 5% steps. At full depth a ±5 V input changes its destination by up to half the total travel. Each channel accepts one route. Several channels can share an input. In the preview, click a route in the patch table to jump directly to CV IN. Click the voltage to zero that input.

For example, leave channel 1 at CV 1 → Rate +100%. Give channel 2 CV 1 → Shape −50%. Moving the CV 1 slider positive speeds up channel 1 and moves the AD peak earlier on channel 2. Clocked LFO ratio changes take effect on a beat.

**LINK** on AD and **START** on PING appear when the selected channel and the previous one are both envelope modes. Choose Jack for AD or Cycle for PING, the end of the earlier channel’s rise (↑ EOR) or the end of its fall (↓ EOF). Pressing two adjacent envelope buttons together cycles these options. The Start selector does the same in the preview. A link replaces the start event only. The physical normal to the next jack remains intact. Changing either channel to LFO, RND or CV clears the link.

**Try Cascade.** Channel 1 takes a half-speed clock. Channel 2 starts at 1’s peak, 3 starts when 2 finishes and 4 starts at 3’s peak. Move SHAPE on 1 to shift the whole chain. Changing CURVE bends both stages while preserving their timing. LEVEL can silence or invert a channel while it still clocks its neighbour. This timing idea comes from [Quadrax channel links](https://intellijel.com/shop/eurorack/quadrax/).

LFO and random target ±5 V at full level. AD and PING give 0 to +5 V at full clockwise and 0 to −5 V at full anticlockwise. LEVEL at centre is zero. In LFO and RND Sync, clock intervals of 20 ms to 4 s give ratios ÷8, ÷4, ÷2, ×1, ×2, ×3 and ×4. Division changes latch on an edge. A late beat holds the end value until the next edge or timeout at 2½ periods. The first interval uses free speed. Modes and routing are volatile. Random starts from repeatable seeds.

## S2 through S5 hardware

The [Rastouille S5.1 schematics](schematic/README.md) capture this pin map across a core board and a panel board. Use these projects for S5 firmware only. The [S6.1 pin map](schematic-s6/README.md#board-connections) changes the two interconnects and SPI0. Neither revision has a PCB layout.

The candidate is [Waveshare 22224](https://www.waveshare.com/1.47inch-LCD-Module.htm), a 1.47 inch ST7789V3 IPS module, landscape, 320 × 172. The active area is 32.35 × 17.39 mm on a 38.5 × 22 mm board. Connect supply and logic at 3.3 V. The [manufacturer’s FAQ](https://www.waveshare.com/wiki/1.47inch_LCD_Module) lists 47 mA at 3.3 V. Include this additional load in the 3.3 V and upstream regulator budgets. Check actual backlight current and thermal rise. The [controller datasheet](https://files.waveshare.com/upload/c/c1/ST7789V3_V0.1.pdf) and [vendor examples](https://files.waveshare.com/upload/8/8d/LCD_Module_code.zip) informed the landscape mapping, with visible rows 34–205 in controller memory.

**S2 pin changes.** GP12–15 previously served the four numbered buttons. S2 scans them through an additional 74HC4051 and devotes three pins to EDIT. This keeps both ADC channels and all the existing triggers, LEDs and converters. SPI1 runs independently of the two MCP4822s on SPI0. See the [RP2350 GPIO functions](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf), [bench firmware](main.cpp) and [screen driver](lcd.h).

| GPIO | Connection |
|---|---|
| 0 … 3 | TRIG 1 … 4 through inverting transistor stages, rising jack voltage gives falling GPIO edge |
| 4 … 7 | Four individual active-high amber LEDs via series resistors |
| 8, 9 | LCD D/C, active-low CS |
| 10, 11 | SPI1 SCK, TX to LCD DIN |
| 12, 13 | EDIT A and B, encoder common to ground. External pull-ups to 3.3 V |
| 14 | Third 74HC4051 common Z, external 10 kΩ pull-up to 3.3 V |
| 15 | EDIT push switch to ground, external pull-up to 3.3 V |
| 17, 16 | Active-low chip selects for DAC 1 (outputs 1/2) and DAC 2 (outputs 3/4). Fit external pull-ups |
| 18, 19 | SPI0 SCK, TX to DACs, mode 0, 16-bit words, requested 12.5 MHz |
| 20 … 22 | Shared mux address, GP20 low bit |
| 26, 27 | ADC0 and ADC1 for mux A and B |
| 28 | LCD active-low reset. BL is fixed on at the module’s 3.3 V logic level |

The [HAGIWO MOD2](https://note.com/solder_state/n/nce8f7defcf98?hl=en) is a useful RP2350 reference. [HENDL’s scan routine](https://github.com/wgd-modular/hendl-firmware/blob/main/src/adc_mux.c) demonstrates the 4051 approach. S2 scans 12 pots and four CVs through two 3.3 V [74HC4051s](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf) with VEE and active-low enable grounded. Addresses 0–3 select RATE 1–4 on A and SHAPE 1–4 on B. Addresses 4–7 select LEVEL 1–4 on A and conditioned CV 1–4 on B.

The third 74HC4051 shares GP20–22 and has the same 3.3 V supply and grounded VEE and enable. Connect Y0–Y3 to normally open switches 1–4 to ground, ground unused Y4–Y7, and use the pull-up on Z. Each key is sampled at 1 kHz. A dedicated switch mux allows two buttons to be held at once without a resistor ladder.

The candidate [Alps Alpine EC11E15244B2](https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/) has a 20 mm flat shaft, 30 detents, 15 pulses and a nominal 1.5 mm push stroke. At detents A is stable and B may change. The 8 kHz decoder captures B on A transitions and waits for 3 ms of stable A before applying the step. The push switch is sampled at 1 kHz with 15 ms debounce. Start with 2.2 kΩ pull-ups to 3.3 V on A, B and push, about 1.5 mA per closed contact. Confirm contact performance at 3.3 V, orientation, slow reversals, fast turns and bounce on a scope. The vendor gives noise limits at a different load. Verify one change per detent and check for spurious changes when pushing.

Use a 3.0 V ADC reference as described in the [Pico 2 datasheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf). TRIG 1 normal goes to ground. Each following normal connects to the previous tip before the input stage. Ground unpatched CV normals. Never apply patch voltages directly to the Pico. Keep the protected ±12 V rack entry, a regulated 5 V path with a second Schottky to VSYS and local bypasses. Check USB-only backfeed into unpowered stages. Both incoming rack rails need polarity protection.

## Timing, display and analogue limits

Core 0 runs the 8 kHz modulation loop. Each 125 µs frame selects one mux address, waits 8 µs, discards one conversion per ADC input, keeps the next, computes four voltages and writes the two [MCP4822s](https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf) at unity gain with LDAC grounded. This gives 1 kS/s per knob and CV. The four SPI words need 5.12 µs of wire time at 12.5 MHz plus software and select gaps. Writes are sequential. The onboard LED latches on a missed deadline. Polling can miss sub-frame triggers.

Every 20 ms the signal core sends the minimum, maximum, last value and trigger activity of all 160 samples for each channel to core 1. Each trace uses 120 columns. This preserves short peaks, though a fast waveform can fill a band. The display core draws a 110,080-byte RGB565 frame and writes it over SPI1. At a requested 25 MHz that takes 35.2 ms of wire time. The refresh target is 20 fps. A full queue drops display data and increments the debugger counter `lcd::dropped` without waiting in the voice loop.

- The [ngspice DC check](inputs.cir) models a TLV9064 stage with 100 kΩ input, 27 kΩ ∥ 2.2 nF feedback and a 15.4 kΩ / 10 kΩ bias divider. An ideal shunt and amplifier give 2.85, 1.50 and 0.15 V for −5, 0 and +5 V at the jack. S5.1 adds a 330 Ω feed in parallel with the Pico’s nominal 201 Ω. The calculated shunt current is 1.666 mA with twelve B100K pots, both bias dividers and 170 µA ADC load. The LCD must draw from 3V3, never ADC_VREF.
- The S2 output stage assumes OPA1679, 10 kΩ in, 60.4 kΩ ∥ 470 pF feedback, and 24.3 kΩ / 10 kΩ bias from 3.0 V. The unloaded formula is `Vout = 7.04 × (30 / 34.3) − 0.00302 × code`. Codes 3695, 2039 and 383 target −5, 0 and +5 V. Real offsets, gain, DAC error and the 1 kΩ series resistor matter. Measure each output and set zero and codes-per-volt in `trim`. No calibration storage yet.
- Before a PCB, bench one analogue path with all three muxes loaded. Check input overload and protection, mux settling, noise, reference sag, boot voltage, short protection, cable loading, current draw and power sequencing. Compare DAC update jitter and CV noise with LCD writes off and on. Confirm display orientation, colours, active area, current and refresh in the actual stack. There is no physical or real-time validation yet.

## Panel drawing

The player uses DIN lettering, black, gold and white, ten gold ticks around each knob, gold legend plates on the eight outputs and the full signature. Three gold ribbons between the channels draw an LFO, an envelope and stepped random. On X, two gold traces show how CV5 reaches all four MOD knobs until CV6 is patched and takes over knobs 3 and 4.

The S7.4 preview places jack legends under the nuts to clear the LEVEL legends on the 11.5 mm grid. Its title baseline is 6.6 mm from the top. The tagline is part of the study. For production artwork, follow the [current panel style](../../PANEL-STYLE.md).

## Fit

Use Print 1:1, disable scaling, and measure the 50 mm line. Lay actual knobs and plugs on the print. The four columns occupy equal quarters of an 80.98 mm (16 HP) or 91.14 mm (18 HP) panel. The display centre is at y = 20.75 mm. RATE, SHAPE, LEVEL, TRIG, CV and OUT sit at y = 39.5, 57, 74.5, 87.6, 99.5 and 112.5 mm. With 10 mm caps the side gap is 10.2 or 12.8 mm. Both have 7.5 mm vertical clearance, down from 10 mm on the screenless 16 HP version.

The display is centred horizontally. The 12 mm EDIT cap is centred at (70.36, 20.75) mm on the 16 HP version. The four keys sit at x = 5.31 and 15.93 mm and y = 15.35 and 26.15 mm. The nearest cap to EDIT is RATE 4. Their edge gap is 7.76 mm at 16 HP and 7.83 mm at 18 HP. Widening the panel mostly helps with side grip between channel pots. Check finger access with neighbours on both sides, the two-by-two key spacing and full encoder travel with a real cap fitted.

[The bounding-box check](check_panel.py) reads the shared Alpha T18 single and PJ301M12 courtyards and KiCad 10 vertical EC11E switch and 6 mm button footprints. **Rotate the jacks a quarter turn with sleeves towards positive X** to avoid an overlap. The encoder and switch courtyards also use a quarter turn. The nearest boxes leave 0.60 mm from the LCD carrier to the top pot courtyards. With a 110 mm tall board inset 0.30 mm on each side, minimum edge margins are 0.47 mm at 16 HP and 0.50 mm at 18 HP. These are nominal. The 3.5 mm LED boxes are provisional. Check the exact parts, connector, cable exit, tolerance, mounting and component heights before accepting fit. No drilling or manufacturing data is provided.

## Reproduce

From this directory, with Pico SDK 2.2.0 in `PICO_SDK_PATH`, Arm GNU tools, CMake, Ninja, picotool, clang with wasm32 support, wasm-ld, Python 3, KiCad 10 footprints and ngspice available, run

```sh
work=$(mktemp -d)
for test in check check_screen check_encoder check_ping check_cv check_shapes check_pitch; do
  clang++ -std=c++17 -Wall -Wextra -fsanitize=undefined,address "$test.cpp" -o "$work/$test"
  "$work/$test"
done
python3 check_panel.py
ngspice -b inputs.cir
cmake -S . -B "$work/build" -G Ninja
cmake --build "$work/build" --parallel 4
picotool info -a "$work/build/rastouille_s5.uf2"
python3 build_preview.py
open Rastouille-shapes.html Rastouille.html
```

To test the offline player in a real browser, make playwright-core available to Node and run `node check_player.cjs`. Set CHROME to your Chrome or Chromium executable if needed. The test samples Web Audio with a virtual output device. It checks all ten patches, the five modes, keyboard and encoder operation, custom scales, CV Hold and mobile widths. Set PREVIEW_DIR to an existing directory to save the screenshots there.

The host tests cover 900,000 samples across modes and targets, envelope links, button gestures, focus timeout, peak capture, 605 display renders and 2,472 editor renders under sanitizers. They also exercise simulated quadrature transitions, bounce, press handling, signed shared inputs, phase wrap, loop lengths and timing under curvature changes. The [PING tests](check_ping.cpp) exercise all nine ratios, fractional periods, link timing, tap gestures, late pulses, continuing after clock removal, the 60 second limit, Reset and Sync. The [CV tests](check_cv.cpp) cover live input, captured voltage, independent slew, gain, offset, clipping, seven sources per channel and switching back to a generator. The [shape tests](check_shapes.cpp) cover 144 envelope timing cases, 72 LFO comparisons against Classic, discrete edits, hold-and-turn gestures, memory and screen views. Offline Chrome also produced distinct plots for all twelve choices and exercised the Contours preset and the shared encoder. Keyboard checks covered the number row, numeric keypad, holds, repeat suppression, two-key linking, focus loss and selecting all six shapes from the menu on every eligible channel and mode. Picotool identified the build as RP2350 ARM for Pico 2. Offline Chrome checks covered all five guide examples, the 16 reference entries, CV lab, input selection, Live and Hold, matching panel and mirror pixels, the encoder, independent settings, quick and pinned editing, channel selection, mode changes, patching, link clearing, animation, the 250 to 750 ms peak shift, independent follower clocks, taps, both widths, print CSS dimensions and mobile layouts.
