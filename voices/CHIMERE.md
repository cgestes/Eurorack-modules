# Chimère

[Play the 40 HP concept](prototypes/chimere.html) · [Hear a four-bar orbit](prototypes/media/chimere-orbit.wav) · [Panel](prototypes/media/chimere.png) · [Earlier sound comparison](prototypes/index.html)

Start with **Play loop → Hold → Orbit**. A single pitch stays under the changing upper voice. Try **BAMBAM Off** to hear the oscillator by itself. To hear Ferraille without the kick exciting its resonators, tap **Strike** and choose **Internal pulse and noise only**.

## Playing the panel

| Control | Action |
|---|---|
| 1 · Faille | A pair of detuned saws and their octaves. Spread sets beating and Notch moves the cut. |
| 2 · Gueule | Phase modulation with two resonances. Turn up Index, then sweep Mouth slowly. |
| 3 · Meute | Five detuned oscillators with a pitch scoop. Sync sweeps a bright overtone above them. |
| 4 · Ferraille | Coupled tuned delays. Feedback sets sustain and Alloy moves the second resonance. |
| XY | Tap the four colored keys or press 1–4. Drag along an edge for two voices, inside for four. Press 0 for equal shares. |
| Pair | Choose any two voices and drag the pad or slider. Shift-click a second voice for a 50/50 blend. |
| Orbit | Visit Faille → Gueule → Ferraille → Meute over one, two or four bars. Drag the pad to take over. |
| Tune / Travel / Slew | Transpose in semitones, scale the motion within each sound or smooth the journey between sounds. |
| Drive / Sub | Saturate the mixed upper voice or set the independent sine level. |
| Store → A–D | Save a sound, including the knob positions, morph method and simulated input connections. The pattern, kick, hold, listening level and monitor stay independent. Storage is local to the browser when available. |

Drag knobs vertically, hold Shift for fine moves or use the arrow keys. Double-click to reset one knob. Press Space for transport. On small screens **Enlarge** opens a horizontally scrollable panel.

The gold output jacks monitor Upper, Sub or the module mix. Tap a jack again for the rack mix. Input jacks choose simulated CV and excitation sources. Try X on the one-cycle sine and Y on the three-cycle sine. X and Y override manual position until you drag or change morph modes.

### Three patches to try

- **DnB** · Select A, choose Punch and lower Travel. Slowly increase Faille Spread and Gueule Mouth. Press Sub to check that the sine holds together.
- **Frenchcore** · Choose Full, then B. Use Sync for the bright edge and pull the pad toward Gueule for accents. Full gives BAMBAM the bass in Rack. The module outputs remain available separately.
- **Industrial** · Press 1, then Shift-click 4. Set Slew high and move across the diagonal. Compare the three Strike options at the same feedback setting.

## Signal path and limits

Four engines run continuously on the same mono pitch and gate. They each pass through a low-pass and a fourth-order 125 Hz high-pass. XY maps the coordinates to four power shares. At position (x, y) the shares in key order are (1−x)(1−y), x(1−y), (1−x)y and xy. The mixer takes their square roots, slews those gains, then normalizes the sum of squares. Pair gives zero target gain to both unselected voices. The percentages show the smoothed power shares. Perceived loudness can still vary with waveform and phase. The animated lines are a position display.

The shared Drive follows the upper mix. A single sine bypasses that processing. Punch and Full duck the sine under kick transients. The backing track uses the BAMBAM Classic renderer from the earlier study. The audition panel to the right of the rack supplies the test sequencer, kick, monitoring and snapshot controls.

Audio runs at 48 kHz mono in an AudioWorklet. The page has a main-thread fallback. WAV renders the current monitor and any enabled modulation over two bars, or four for the long orbit, after a warm-up pass. A manual blend stays fixed during export. There is a 5 ms end taper. Live gestures are not recorded.

The 40 HP drawing uses a 202.88 × 128.5 mm face. The four knob pairs have 24.5 mm center spacing and the bottom row uses 23.4 mm. The illustrated 14.24 mm skirts leave about 10.3 and 9.2 mm respectively between their edges. Grip with fingers and patch leads, display fit and the proposed analog drive and VCA stages still need physical testing. This is a browser instrument with simulated jacks.

## Checks

From the repository root with Node, FFmpeg and Playwright with Chrome available, run

```sh
node voices/prototypes/tests/chimere-check.mjs --meter --write
node voices/prototypes/tests/chimere-browser.cjs --write
```

Omit `--write` to keep the existing WAV and screenshot. The first check exercises 441 XY coordinates, all six pairs and the same running generators and sine across 1,024 blocks of mode changes. The browser check verifies the audio signal, continuous switching, controls, jack assignments, saved sounds, seven patterns, touch operation and the downloaded WAV against the reference render. Chrome runs with speaker output disabled.
