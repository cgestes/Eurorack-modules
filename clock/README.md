# Cadenceur · clock and trigger module · 14 HP

**C1, concept.** Working name. [Play the panel](Cadenceur.html) in a browser, offline. There is no schematic, board or firmware yet.

![Panel with a tempo change waiting for the next pattern](Cadenceur.png)

## The idea

**Prepare a change, then choose when it happens.** Turn TEMPO, or press PLAY (to stop) or ONE. Nothing changes yet. Press BEAT, BAR or PATTERN and it happens exactly there. The screen counts down the beats.

| Control | What it does |
|---|---|
| TEMPO | Turn: prepare a new BPM, 1 per click. Push and turn: 0.1. Push: apply now. Hold: setup. |
| GLIDE | Spread the tempo change over 0, 1, 2, 4, 8 or 16 bars. A glide always ends on a bar line. |
| BEAT, BAR, PATTERN | Launch the prepared change at that boundary. They flash with the count, glow while a change waits and blink once armed. Press the blinking one again to cancel. |
| − and + | Bend the clock ±4% while held, to line up with a deck or another machine. The set BPM does not change. |
| PLAY | Start on beat one. While running, prepare a stop. A second press stops now. |
| ONE | Prepare a restart of the count, to realign the bar with another source. A second press does it now. |
| TAP | Four taps set the BPM immediately. |

While stopped, TEMPO acts immediately. Several prepared changes launch together.

## The screen

- **Pattern number, bar in the pattern, and beats left** are the largest figures.
- The box on the right counts down to the pattern change, or to your armed change. **It turns amber for the last four beats.**
- The bottom row shows every beat of the pattern, grouped by bar.

A pattern is 1, 2, 4, 8 or 16 bars of 4/4. The default is 4.

## Jacks

| Jack | Signal |
|---|---|
| OUT 1–4 | 24 PPQN, 1/32, 1/16 T, 1/16, 1/8 T, 1/8, offbeat, 1/4, 2 and 4, 1/2, or RUN gate |
| BAR, PATT | Trigger on the first beat of each bar or pattern |
| RST out | Trigger on start and on ONE |
| MIDI | 24 PPQN clock with start and stop, on a stereo jack |
| CLK, RST, RUN in | Follow an external clock, reset and run |
| BEND in | CV version of − and + |

Swing (50–75%) applies to the 1/16 outputs.

**With a cable in CLK, the external clock sets the tempo.** TEMPO and GLIDE cannot then apply. PLAY and ONE still can. The preview does not simulate the input jacks.

## Sync with Rastouille

Proposed: **LINK**, a normal 24-pulse clock that also carries tempo changes and patterns on the same cable. Messages carry a module address and a checksum. See the [simulation and message format](../clocks/link/README.md). It needs an output that can produce 0, 5 and 8 V, and a second detector on Rastouille.

## Proposed hardware

- **Pico 2**, as in Rastouille. Outputs come straight from its pins through 5 V buffers, never through a shift register, to keep edges tight.
- **Buttons and LEDs** share shift registers. That puts the first count at 25 of 26 GPIOs, to be confirmed in the schematic.
- **Screen:** [Waveshare 1.9" 320 × 170](https://www.waveshare.com/1.9inch-LCD-Module.htm), 42.72 × 22.70 mm visible, 51.2 × 27.3 mm module.
- **Power:** +12 V only is the target, with reverse protection. −12 V stays unconnected unless the BEND input needs it.
- **Controls:** EC11E encoder, Alpha T18 pot, eight PB61303 lit buttons, 11 mono jacks and one green stereo jack.

The panel is 70.8 × 128.5 mm. In the check, all parts fit the 110 mm board, and the closest courtyards are 0.95 mm apart. Physical fit, plug clearance and the screen's mounting are unchecked.

## Open decisions

1. **Pattern length:** is 4 bars the right default, or do you mix in 8 or 16?
2. **Triggers:** C1 has fixed rhythms only. Programmable or Euclidean patterns would need more controls, or more setup pages.
3. **Half and double time:** not on the panel yet.

## Checks

```sh
node check.cjs          # timing model and panel geometry
node check.cjs --page   # also drives the page in Chrome, needs Playwright
```

The timing model sits in the `engine` block of the page, separate from the drawing code. It advances in 96 ticks per beat, so every launch lands on an exact tick. Real jitter needs a bench measurement.
