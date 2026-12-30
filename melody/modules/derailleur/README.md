# Derailleur · effects for Detonneur, 24 HP

[Play it with Detonneur](../../prototypes/detonneur.html) · [Play the pads on a phone](https://cgestes.github.io/Eurorack-modules/prototypes/melody/detonneur.html?fullscreen=1&pads=1) · [Every effect](effects.m4a) · [Front](panel.png) · [Detonneur](../detonneur/README.md)

A playable proposal. No circuit or board exists yet.

A 24 HP expander on a ribbon behind Detonneur. It adds pads, knobs and inputs. Detonneur does the work, and the notes leave through its own V/OCT, GATE and ACC jacks.

![Derailleur](panel.png)

These are the GROOVE and ORNAMENTS pages that a melody voice opens in the Detonneur generator, with a pad beside each knob. **The centre is the tune as written. Left and right are two opposite versions of it.** Turning further changes more notes. The tune itself never changes, so switching an effect off lands exactly where it would have been.

## The twelve effects

Under each effect the panel shows the same little tune in white, and in gold what the effect makes of it turned right (Trill turned left).

| | Turned left | Turned right |
|---|---|---|
| **BOUNCE** | Loose notes fall onto the beat until the line marches | Beats gather pickups and echoes, ba-boom |
| **GATHER** | Notes spread evenly on a wider grid | Notes crowd together, with air between the groups |
| **NEGATIVE** | Notes move into the gap before them | Notes move into the gap after them |
| **BORROW** | Another bar's rhythm, backwards | Another bar's rhythm |
| **REACH** | Leaps shrink into steps | Steps grow into leaps |
| **RECOVER** | After a leap, carry on the same way | After a leap, walk back through the gap |
| **HINGE** | Pieces upside down around their last note | Pieces upside down around their first note |
| **SLIP** | Pitches slide earlier along the rhythm | Pitches slide later along the rhythm |
| **QUOTE** | Bits of the tune in the wrong place, quoting earlier quotes | The same, from the original |
| **BRAID** | Two notes from another bar, two from this one | Two from this one, two from another |
| **COLOUR** | Weak notes approach the next one, in the scale | The same in semitones |
| **TRILL** | Notes struck twice in their own space | Long notes trill, short ones get a grace |

The first row moves notes in time. Gather, Negative and Borrow keep every pitch. The other rows never move a note in time. Only Colour turned right leaves the scale.

## Controls

| Control | What it does |
|---|---|
| **Pads** | Tap: the effect stays on. Hold: only while you hold. Hold a lit pad to take it out for a moment. They stack. |
| **1 2 3** | Choose the voices the next pad works on. The dots beside each pad show them. |
| **STEP, BEAT, BAR** | When a pad lands, and how much LOOP repeats. |
| **LOOP** | Plays the last step, beat or bar over and over. The other pads still work on it. |
| **DICE** | The same effects pick other notes. Hold for the throw before. |
| **KEEP** | What the pads did on the last pass of this section comes back on every pass. Hold to forget. It keeps the moves, not the notes or the knob positions. |
| **CLEAR** | All pads off. Kept moves stay. |
| **ROW 1, 2, 3** | With a cable, the lit pads of that row play only while the gate is high. |
| **CV 1, 2, 3** | Adds to the knobs of the lit pads in that row, through the centre. |
| **ANY** | High while any effect is on. |

The [recording](effects.m4a) plays each bar twice, as written and then with one effect, in panel order. A short set on the pads starts at 0:42.

## What differs from the generator

- **Rewritten, not shared.** The passes follow `generate.cpp` and `ornament.cpp` and run in the same order, on this page's simpler tunes. The random picks are not the same ones.
- **Borrow and Braid** take from another voice when all bars of a voice are alike. Tunes here often loop every bar.
- **Colour** puts two modes on one knob, diatonic left and chromatic right. The blues mode is missing.
- **Trill** puts TRILL and DOUBLES on one knob. The grace on short notes borrows the idea of the generator's grace mode.
- **Quote** always takes runs of one to five notes. The generator has a RUN knob.
- **Defer is left out.** Here nearly every note already belongs to the chord, so it changed 1 to 9% of them.
- **Not on the panel:** ACCENT, BREATHE, DETACH, MISS, THIN, THICK and YOKE, the loop settings, and phrase TRANSFORM. The VOICE FX page, with its fills and breaks, is [Dynamiteur](../dynamiteur/README.md). Density and Length already do most of THIN, THICK and DETACH.

## Open questions

- **Which effects to keep.** Twelve is a lot to learn.
- **Gate inputs.** The page draws the jacks but cannot send signals to them.
- **Parts.** The drawing assumes 12 pots with a centre click, 19 lit keys, a three-way toggle, 36 small LEDs and 9 jacks. None has been chosen.

The [checks](../detonneur/README.md#checks) cover all three modules.
