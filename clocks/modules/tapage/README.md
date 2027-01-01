# Tapage · performance clock and trigger

**JLCPCB prototype uploads** · [Electronics](../../production/sets/tapage-set) · [BOM](../../production/sets/tapage-set/Tapage-M2-BOM.csv) · [CPL](../../production/sets/tapage-set/Tapage-M2-CPL.csv) · [Front plate](../../production/faceplates/tapage) · [Settings and open checks](../../production/README.md)

Upload the two ZIPs separately.

[Play fullscreen](../../prototypes/Tapage.html?fullscreen=1) · [Play the offline prototype](../../prototypes/Tapage.html) · [Fitted 10 HP panel](Tapage-10HP.png) · [Rack view](Rack.png) · [Prototype controls](Preview.png) · [Compare widths](Comparison.png) · [Print the 10 HP fit study](output/pdf/Tapage-1-to-1.pdf)

**M2.0** fits six independent clocks, four transport outputs, eight keys and a push encoder into 10 HP. The home screen shows the current pattern, bar and beat in large digits. When the bottom strip is free it shows the six clock settings. A dash means muted.

[Assembly and routed layers](output/pdf/Tapage-M2-Boards.pdf) · [Six schematic sheets](output/pdf/Tapage-M2.pdf) · [Pico 2 screen test](firmware/README.md) · [KiCad panel render](Panel-M2.png) · [Engineering notes](hardware/README.md) · [Selected parts](hardware/BOM.csv) · [Panel and board positions](hardware/Fit.svg) · [Nocturne bus](hardware/EXP-26.csv)

Use **10 HP / 16 HP** to compare grip and reach during playback. Both widths share the same running clock and pending changes. The image below uses one scale for both panels.

![Tapage at pattern 03, bar 07, beat 2 with clock B changing from 5:4 to ×2 on pattern 04](Comparison.png)

## De jour comme de nuit

**TAPAGE** is the master clock. [**NOCTURNE**](../nocturne/README.md) is the 8 HP expander for [EXP-26](hardware/README.md#expander-contract). [Play the pair](../../prototypes/Nocturne.html) with twelve clocks, six trigger inputs and three CV inputs.

The black face, white DIN lettering and gold lines follow the [Blanks de dingue J1 finish](../../../blanks/README.md) and [NLC illustrated panels](../../../NLC/PANEL-ARTWORK.md). The corner brackets and three-dot signature with its short trace follow the Toil CLONK and GARGLER panels. The signature uses the same 0.23 mm letter spacing as Toil. The gold frames identify outputs, including the four transport signals.

The [rack view](Rack.png) places Divide & Conquer, Spin, Tapage and CLONK side by side at the same scale. The reference panels retain their original hardware and mounting-slot illustrations.

On the 10 HP panel, three lines weave down each side of the centred display. The encoder sits inside a 60-division clock scale. The two traces above the signature show six pulses against four across one bar. These are permanent illustrations. The display, key lights and jack lamps show the live state.

[panel_art.py](panel_art.py) generates the two SVG drawings, wordmark, key and jack legends in [Tapage.html](../../prototypes/Tapage.html). It outlines the lettering for offline use. The artwork represents black solder mask, exposed ENIG and white silk. Colour, finish, clearance and readability still need a physical sample.

## Fullscreen player

Tap **Fullscreen** or turn a phone sideways. The mint corners ask the browser to hide its toolbars. Tap **More → Exit fullscreen** to return to the panel. The running clock, monitor and pending edits stay together. Use `?fullscreen=1` to keep the player in both orientations or `?fullscreen=0` to disable automatic entry.

The eight keys and the push encoder operate the clock. The jacks and screen are passive. The lamps follow the signals. The strip below the controls shows what turning, pushing, holding and OUT will do next.

- Pick **Beat**, **Bar** or **PTN** before a change. Tap **Ramp** to cycle the transition time. Drag or scroll the encoder to preview the tempo and press to arm it. Hold **PTN** and turn the encoder with a second finger to change pattern length.
- Press **OUT** or push the idle encoder. Turn to browse A–F. [Nocturne](../../prototypes/Nocturne.html?fullscreen=1) adds G–L. Push to edit the ratio, turn and push to confirm. **OUT** returns to tempo.
- Hold the encoder for **Config**. Turn for beats per bar, push for bars per pattern, then push for patterns per loop. One more push saves.
- On a keyboard use **Q** for OUT, **1 / 2 / 3 / R** for the top row, **− / +** for the nudge keys and **Space** for play/stop. The up and down arrows turn the encoder and **Enter** presses it. Hold **Enter** for Config. Hold **3** and use the arrows to change pattern length.
- **Listen** and **Mute** change browser audio only. Choose **Groove** under **More** to hear the selected output and C together.

## Set a clock

1. Choose **Beat**, **Bar** or **PTN** for the next change. Press **OUT**. Turn the encoder to select a channel. **− / +** also move through the channels. Selection wraps in either direction.
2. The solid mint tile shows the channel under the encoder. Push to move to its ratio. The channel stays outlined as you turn. Push again to arm the preview and return to browsing. A push without a turn leaves that channel unchanged. The four gold keys still select **÷4, ÷2, ×2 or ×4** directly.
3. A gold line under a channel marks a queued change. Each channel keeps its own deadline. Tap a waiting shortcut again or set the current live ratio to cancel that edit. This preserves the channel’s phase.
4. Press **OUT** again to return to tempo. Changing a clock never sends reset. Only the edited output starts a new pulse train when its change lands.

In the editor outside fullscreen, click a jack or its letter to select it in either mode. The buttons show the live setting and an arrow to any queued setting. Solid gold in the ratio grid is live. A dashed outline is pending. **A S D F G** play ÷4 through ×4, **Z X C V B** choose the five alternate rhythms and **Q** toggles OUT. The browser remembers applied settings when local storage is available. Reloading discards pending tempo and ratio edits.

| Setting | Clock pulses in 4/4 |
| --- | --- |
| OFF | None |
| ÷16, ÷8 | One every four or two bars |
| ÷4, ÷2 | One or two per bar |
| ×1, ×2, ×4 | Four, eight or sixteen per bar |
| 2:3 | Two every three beats, eight over three bars |
| 5:4, 3:2, 7:4 | Five, six or seven per bar |
| ×3, ×6 | Twelve or twenty-four per bar |
| ×8, ×12, ×16 | Thirty-two, forty-eight or sixty-four per bar |
| ×24 | 24 pulses per quarter note (PPQN), 96 per bar |

All ratios are relative to one master quarter note. Each new setting starts on its chosen boundary, then runs continuously across bar and pattern changes. For example, a 2:3 clock returns to the same downbeat alignment every three bars. The bar and pattern outputs always follow the master.

## First mix

Open the HTML file. The clock starts silently at 128 BPM. Stop, choose four bars per pattern and start again. The browser's **Click** monitor plays the master beat and a brighter tick from the selected output. In **Groove**, the kick follows the master, the hat follows the selected jack and the bass sequencer follows C. The proposed hardware has no audio path.

1. Select **PTN**. Tap **Ramp** three times for four bars. Drag the dial upward to 136 BPM and press it. Live tempo stays at 128.
2. Before the pattern ends, press **OUT**. Choose B with **+** and tap **×4**. Step to C and tap **÷2**. Look for a gold mark under both B and C. In the editor, two rows of dots compare its live pulses with the beat.
3. Watch the beat strip and count down the last four beats. On the first beat of the next pattern, B and C both switch and tempo starts climbing. The ramp reaches 136 on the following pattern's first beat.
4. Exit OUT and cycle **Ramp** back to **Step**. Choose **Bar** and tap **−** twice. The next downbeat lands at 134 BPM. Hold **+** briefly to bring the beat forward without changing that setting.

The editor’s graph shortcuts queue a four-bar ramp from the current nominal tempo at the selected boundary. They also leave Ramp set to four bars.

## Config

Hold the encoder still for **550 ms**. Config opens on the first row. Turn to change the highlighted value. Push to move down, then push on the last row to save. The menu stays open until you save or cancel.

| Field | Range | Default | Jump key |
| --- | --- | --- | --- |
| Beats per bar | 1–16 quarter notes | 4 | BEAT |
| Bars per pattern | 1–32 | 8 | BAR |
| Patterns per loop | 1–99 | 99 | PTN |

**− / +** move between rows. Hold the encoder again or press **RAMP** to save from any row. **OUT** cancels the draft. All three values take effect together at the next pattern, or immediately when stopped. Stop also accepts a saved change. The standalone player remembers saved Config values when storage is available. The rack saves them with each module.

## Reading the clock

A beat is a quarter note. For example, 7 beats × 3 bars × 2 patterns gives a 42-beat loop. The pattern counter goes from 01 to 02 and back to 01. The clock keeps running without a RESET pulse. An output that spans a bar or loop keeps its phase.

- The strip on the home screen marks groups of four bars with a larger gap. In other meters the length field shows beats × bars. The countdown includes the current partial bar and switches to beats during the last bar.
- Hold **PTN** and turn to step through the 1, 2, 4, 8, 16 and 32 bar presets, also available in the editor. Config allows every value in between.
- The clock cannot infer another device's pattern ID from pulses. The patch can keep instruments aligned from a common reset if their lengths and advance rules agree. A device that loops A01 twice may still show A01 when Tapage reads 02. Displaying actual external slots would require explicit pattern data and a defined source of truth.

## Performance controls

| Gesture | Result |
| --- | --- |
| Beat, Bar, PTN | Pick the next strictly future boundary for new commands. Existing commands retain their deadlines. |
| OUT | Toggle output editing. Switching modes discards unconfirmed dial edits and keeps armed changes. |
| − / + in OUT | Select the previous or next clock. The BPM and current clock settings stay put. |
| Tap − / + in tempo mode | Queue a 1 BPM change on release. Repeated taps add to the target. During a ramp they adjust its destination via a new command. |
| Hold − / + in tempo mode for 220 ms | Bend by −3% or +3% immediately after the hold threshold. Release restores the underlying tempo and keeps the phase correction. |
| Ramp | Cycle Step, 1, 2, 4, 8 and 16 bars. The selection persists. |
| Turn encoder | Preview a target, 40 to 240 BPM. In OUT, browse channels or adjust the selected ratio. Drag vertically or horizontally in the browser, or use the wheel. In the editor, Shift gives 0.1 BPM steps. |
| Press encoder | Confirm a preview. In tempo mode with no preview, cancel the pending tempo change, freeze a running ramp or open the channel picker if idle. In OUT, switch between channel and ratio. |
| Hold encoder | Open Config. Inside Config, hold again to save. |
| Start / stop | Start at 01 / 01 / 1 with reset. Stop clears pending changes and rewinds while retaining the current nominal tempo and all six live settings. Stopped edits set the starting values directly. |

The clock holds one pending tempo command and one per jack. A new choice replaces only the command for its destination. A running ramp continues until a new tempo command starts, then the replacement begins at the instantaneous nominal BPM. Clock changes are discrete even during a ramp.

## Patch plan

The first three columns are independent clocks. The two right columns are dedicated to transport. All ten proposed jacks are mono outputs.

| Row | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Top | A · ×1 | B · ×2 | C · ×4 | RUN | RESET |
| Bottom | D · ×24 | E · ×3 | F · ÷2 | BAR | PTN |

A–F show their defaults above. RUN stays high during playback. RESET fires at Start. BAR and PTN trigger on the first beat of each bar and pattern respectively. Only the editor adds a selection halo. In hardware, the ten single-colour amber lamps show the signals and the display identifies the selected jack.

**Patch example.** Connect D and RUN to a 24 PPQN receiver. Send C to a 16-step sequencer. On the next bar, take B to 5:4 and E to 7:4. D continues at 24 PPQN and C keeps advancing in sixteenths. If a sequencer needs to restart on every pattern, patch PTN to its reset input and check how it handles coincident reset and clock edges.

## Timing contract

The embedded transport represents one quarter note as 1,680 integer units. Its internal 24 PPQN grid uses 70 units per interval, even if all six clocks are off. A clock at n:d uses 1,680 × d / n units. A 7:4 interval is exactly 960 units. The engine advances to the earliest grid or output event, applies every due edit and emits coincident edges once. Each changed clock starts a new phase on that event. Other clocks keep their original phase. Muting suppresses the pulse on the chosen boundary.

A tempo step changes the intervals after the chosen edge. A ramp uses the number of beats per bar at its start, including a meter change on that downbeat. A later meter change preserves its duration in beats. For a ramp over N bars of M beats, nominal BPM at beat offset b is the starting BPM plus the difference to target multiplied by b / (MN). Integrating the reciprocal tempo gives elapsed time. In 4/4 the ramp from 128 to 136 over four bars lasts 16 beats, about 7.275 seconds. A temporary bend changes elapsed seconds while preserving the number of beats.

The browser predicts 90 ms ahead for Web Audio and draws the position separately. Indicators stretch short pulses for visibility. Monitor audio is synthesized locally. A backgrounded tab, audio buffering or a stalled browser can affect playback. This simulation sends no MIDI or jack voltages.

For firmware, use a hardware timer for rising and falling edges. Group coincident outputs on a common timer event. Give display updates and button scanning lower priority. **Prototype targets** are positive 5 V pulses, 2 ms wide, and a sustained RUN gate. At 240 BPM with a +3% bend the shortest 24 PPQ period is about 10.1 ms. The model emits reset and the first clock together. Bench-test a selectable reset lead and RUN pre-roll against real receivers before locking timing. Test that continuous tempo changes produce exactly one edge per intended step.

## Panel fit and M2 electronics

**10 HP is the hardware design.** The 16 HP view remains a reach comparison with a larger 2.8-inch screen. Both use the same controls. The 10 HP version retains all six editable clocks and dedicated RUN, RESET, BAR and PTN outputs.

The [EastRising ER-TFT018-3 drawing, p. 6](https://www.buydisplay.com/download/manual/ER-TFT018-3_Datasheet.pdf#page=6) allows a centred picture. The screen and encoder share the centreline at x = 25.25 mm. The panel margin to the visible area is 7.73 mm on either side. The glass itself sits further right to accommodate the flex. The old 2-inch part left insufficient space at the right edge when centred.

![LCD at 160 by 128](LCD-160x128.png)

In the editor, click the LCD to inspect the live frame at 1×, 2× or 3×, subject to screen space. Chrome draws the same 160 × 128 RGB565 pixels as the [Pico 2 renderer](firmware/display.cpp). Bitmap text, digits, colours and layout all come from that file. The 16 HP control study displays the same image on its larger reference screen. [See the enlarged example](LCD-3x.png). The framing, rotation, brightness and readability need checking on the actual backlit sample. The [1:1 fit sheet](output/pdf/Tapage-1-to-1.pdf) provides an initial size check.

| 10 HP feature | X from left, mm | Y from top, mm | Selected geometry |
| --- | --- | --- | --- |
| Faceplate | 0 | 0 | 50.50 × 128.50 |
| Mounting screws | 7.50, 43.06 | 3.00, 125.50 | M3 on the fixed rail grid |
| Display pixels | 25.25 | 26.65 | 35.04 × 28.03 |
| Beat, Bar, PTN, Ramp | 6.65, 19.05, 31.45, 43.85 | 51.50 | Thonk low-profile illuminated, Ø5.5 actuator |
| Play, OUT | 6.65 | 64, 77.5 | Same switches, 7.5 mm bodies |
| +, − | 43.85 | 64, 77.5 | Same switches |
| Encoder | 25.25 | 70.75 | Bourns PEC12R, white Ø12 knob |
| Jacks | 5.65, 15.45, 25.25, 35.05, 44.85 | 97.5 / 112.5 | Thonkiconn, columns 2 and 4 raised by 6.5 |
| Signal lamps | Jack x − 3.4 | Jack y − 6.8 | Yellow 0603, projected Ø1.5 windows |

Read the [mechanical study](hardware/Fit.svg) as a front projection. [Centres.csv](hardware/Centres.csv) records the nominal coordinates. Chrome checks these against each visible part. The 10 HP jack courtyard gap is just 0.30 mm between columns. Check real washers, lead access and tall plugs before committing to this density.

| Projected clearance | 10 HP | 16 HP reference |
| --- | ---: | ---: |
| Knob rim to nearest cap bounding box | 10.35 mm | 12.92 mm |
| Knob rim to nearest Ø10 plug | 11.50 mm | 14.61 mm |
| Knob rim to panel side | 19.25 mm | 10.50 mm |
| Nearest jack centres | 11.76 mm | 15.00 mm |
| Ø10 plug to closest printed label area | 0.20 mm | 0.22 mm |

Try a real 12 mm knob and push while turning. Fill every jack, remove a middle cable and read the row behind the plugs. Tall connectors and adjacent modules affect finger access.

[Engine](hardware/Engine/Engine.kicad_pro) and [Face](hardware/Face/Face.kicad_pro) are routed four-layer boards. [Panel](hardware/Panel/Panel.kicad_pcb) is the separate two-layer front plate. The rear EXP-26 header for Nocturne reserves six synchronous output bits, six GPIO and three ADC-capable GPIO. The [hardware notes](hardware/README.md) explain levels, startup, stack, sourcing, outstanding fit checks and verification. The browser runs the clock. The [UF2](output/Tapage-M2-display.uf2) exercises the display only, with outputs disabled. Embedded transport, expander firmware, bench qualification and vendor approval remain open.

## Musical references

- [Ableton Live launch quantization](https://www.ableton.com/en/live-manual/12/launching-clips/) and [temporary phase nudging](https://www.ableton.com/en/live-manual/12/audio-clips-tempo-and-warping/) inform the separate scheduled and held gestures.
- [Digitakt II manual, p. 46](https://www.elektron.se/wp-content/uploads/2025/06/Digitakt-2-User-Manual_ENG_OS1.15_250625-1.pdf#page=46) distinguishes pattern change length from track length and reset. Align Tapage with the intended change interval.
- [Pamela’s Pro Workout manual, section 7](https://assets.busycircuits.com/docs/alm034-manual.pdf#page=22) recommends 24 PPQN plus Run for external sync. This motivates the default on D alongside the RUN gate.

## Reproduce

From the repository root, run the transport tests with Node. The optional interaction and export checks use Playwright with installed Google Chrome. The HTML itself needs no dependencies or server.

```sh
node --test clocks/modules/tapage/test.mjs
node clocks/modules/tapage/browser.cjs
node clocks/modules/tapage/check_fullscreen.cjs
node clocks/modules/tapage/check_fullscreen.cjs --webkit
node clocks/modules/tapage/browser.cjs --export
```

The fullscreen checks use Playwright Core with installed Chrome or Playwright WebKit. After editing the standalone Tapage page, run `python3 clocks/modules/nocturne/preview.py` to regenerate the pair before running these checks.

To change the panel artwork, edit the generator and run `uv run clocks/modules/tapage/panel_art.py` before the Chrome export. The generator uses DIN Condensed Bold and DIN Alternate Bold from the macOS Supplemental fonts folder. Set `DIN_DIR` to use another directory containing those files. The generated HTML opens without a font installation.

The Chrome script reads the rendered dimensions of both panels and the local jack footprint. It checks the alignment of the ten output frames and clock scale, courtyard spacing, plug and cap gaps, control gestures, per-jack changes across a width switch, persistence, LCD labels, different viewports and the browser monitor signal. The monitor check uses a silent Web Audio sink and an internal meter. The export option rewrites the fitted panel, preview, comparison and fit sheet. Set `TOIL_PANELS` to the directory containing `CLONK/PanelDesign` to regenerate the optional rack image too. Without TOIL_PANELS the local rack image is preserved. See the [firmware steps](firmware/README.md) to rebuild the offline renderer and run ARM pixel comparisons. The [board checks](hardware/README.md#reproduction-and-prototype-sequence) audit KiCad files, stack alignment, drill positions and via clearance.
