# Detonneur · three voices of melody, 48 HP

[Play it with its expanders](../../prototypes/detonneur.html) · [Play fullscreen on a phone](https://cgestes.github.io/Eurorack-modules/prototypes/melody/detonneur.html?fullscreen=1) · [Six patches](six-patches.m4a) · [Front](panel.png) · [Full row](rack.png) · [Derailleur](../derailleur/README.md) · [Dynamiteur](../dynamiteur/README.md)

A playable study. No circuit or board exists yet. It turns the ideas of the Detonneur generator into a panel you play by hand. It has no clock of its own: [Tapage](../../../clocks/modules/tapage/README.md) or any sixteenth clock drives it.

![Tapage, Detonneur, Derailleur and a 2 HP blank fill an 84 HP row](rack.png)

## Playing it

| Control | What it does |
|---|---|
| **1 2 3** | Point the five encoders at a voice. |
| **Density, Offbeat, Span, Chord pull, Length** | One knob each, per voice, always live. |
| **NEW** | Tap for another tune on that voice. Hold for the one before. It lands on the next bar. |
| **ON** | Mute or play the voice. |
| **Energy** | Thins or thickens all three voices together. |
| **M1–M4** | Any four settings you want under your hand. Hold an encoder, release, press 1–4. They wait for the pointer to reach the current value, as on BAMBAM. |
| **A B C D** | Go to a section on the next bar and stay there. Tap again to return to the form. The dim key is the section playing now. |
| **Play, Chords, Form, Rhythm, Pitch, Phrase, Duet** | What the five encoders edit. Each page brings the picture that explains it. Tap the lit key to change the picture. |
| **SHIFT** | Five more settings on each of those pages. Hold it, or tap it to lock it. |

Voices are numbers and sections are letters.

The [recording](six-patches.m4a) plays eight bars of six starting patches: Trance 0:00, Acid 0:14, Frenchcore 0:29, Call and answer 0:39, Canon 0:55, Odd loops 1:14. The seventh, Tuned kick, is in [Dynamiteur's recording](../dynamiteur/fills.m4a). The eighth, Tresillo, has one of the newer engines on each voice.

## Rhythm and pitch engines

Encoder 1 on the Rhythm page chooses how the rhythm is made, and on the Pitch page how the line is made. The encoders beside it then hold the settings of that engine. Encoder 5 is Steps on one page and Register on the other.

| Rhythm | Its own settings | |
|---|---|---|
| **Figure** | Figure, Place, Weight | Sixteen weights. Density plays the heaviest first. |
| **Threes** | Hop, Turn | Hops round the loop 3, 5, 7 or 11 steps at a time. |
| **Beats** | Beat, Other, Where | One shape for a beat, and a second for some of the beats. |
| **Euclid** | Spacing, Turn, Rest | Notes spread evenly, with the long gaps together, or unevenly. |
| **Runs** | Apart, Turn | A run of notes at one distance, then silence. |
| **Cycles** | Gate loop, Accent loop, Restart | Gates and accents in loops of their own, against the loop of notes. |
| **Dice** | Favour | The tune number decides. Favour leans it to the beats. |

| Line | Its own settings | |
|---|---|---|
| **Arc** | Shape, Waves, Ripple | One curve over the loop. |
| **Walk** | Moves, Onward, Tether | Wanders, by small moves or leaps. |
| **Arp** | Order, Ladder, Notes | Climbs the chord, its sevenths or a pentatonic. |
| **Cell** | Motif, Plan, Move | Repeats a motif: the same, higher, mirrored, answered. |
| **Pedal** | Home, Away, Jump | Stays on one note and jumps away from it. |
| **Approach** | Lead-in, Aim | Aims at chord notes and leans into each from beside it. |

**Choose a figure.** Turn encoder 2 for one of the generator's sixteen: Straight, Pulse, Backbeat, Offbeat, Syncope, Triplet, Gallop, Clave, Downbeat, Pickup, Call resp, Burst, Jig, Groups, Tresillo, Push. Grid, the first position, fits a loop of any length.

**Draw your own.** Encoder 3 moves the cursor over the sixteen steps, encoder 4 sets the weight of the step under it. Press encoder 4 to shut the step or open it. The drawing starts from the figure you had, and each voice keeps its own.

![The Rhythm page with a clave, the cursor on its third note](figure.png)

- A step with weight zero never plays, at any Density. Kick to the right, and Timing to the right on the Duet page, may still open it.
- An **Order**, a **Motif** or a **Lead-in** you choose is played note by note, so you hear all of it whatever the rhythm. What the tune number draws, shown as Seed, stays tied to its step.
- With Euclid, Density moves notes as well as adding them. With the other rhythms the notes you hear stay where they are.
- On Play and on M1–M4 a setting brings its engine with it. In grey, it belongs to an engine the voice is not using.

The figures, the approaches, the motifs and most of the engines come from the generator. Threes and Pedal were made for the module.

## Behind SHIFT

Hold SHIFT and the encoders reach the second row of the page. Let go and they are back. Tap it and it stays, also when you change pages. The strip on the screen turns amber while the second row is under your hands.

| Page | Encoder 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **Chords** | Sub A | Sub B | Sub C | Sub D | Cadence |
| **Form** | Energy A | Energy B | Energy C | Energy D | Vary |
| **Rhythm** | Rotate | Loose | Anticipate | Clump | Kick |
| **Pitch** | Leap | Repeat | Root | Throw | Richness |
| **Phrase** | Transform | Landings | Lead | Doubles | Evolve |
| **Duet** | Split | Gap | Every | Drift | Alter |

- **Sub** gives a section other chords: relative, suspended, secondary, 2 5 into the next, or a turnaround. **Cadence** decides how the form ends.
- **Anticipate** leans the rhythm a sixteenth early or late. **Clump** gathers notes into groups. **Kick** dodges the kick or follows it.
- **Root** sends a share of the notes to the root of the chord. **Throw** puts a share of them an octave away. **Richness** limits the line to a few notes of the scale.
- **Transform** answers, inverts, reverses or cuts the end of each section. **Doubles** strikes the strongest notes twice. **Evolve** changes the second and third of every four loops, then comes back.
- **Split** with **Every** deals one tune out to two voices. **Drift** makes a canon slide a little further every bar. **Alter** leaves the scale, as do the chromatic lead-ins of Approach.
- The first row of **Phrase** is Accent, Restrike, Slide, Glides and Miss.
- When one of the second row is turned, SHIFT glows and a dot marks its encoder.
- They can go on M1–M4 like the others. On Play, SHIFT makes the encoders turn finer.

They come from the SHIFT pages of the generator, simplified. Its chord swaps may borrow notes from other scales. These stay in the scale.

## On a phone

Turn the phone sideways and the panel fills the screen. Turn it back for the whole page. **Fullscreen** does the same by hand.

![The two fullscreen views: Detonneur, then Derailleur beside Dynamiteur](phone.png)

- **Play** starts and stops. **Pads** flips to Derailleur and Dynamiteur, **Tune** flips back. The button is gold while a pad is changing the tune. A pad you hold keeps playing while you flip.
- **Drag a knob up and down or sideways.** Its value appears over the jacks. Touch a jack to read what it is for. Several fingers can play at once, so one can hold SHIFT while another turns.
- **More** has the patches, kick, tempo, volume and **Exit**. Touching the panel closes it.
- **To hide Safari's bars**, choose Share, then Add to Home Screen, and open Detonneur from there. iPhones do not let a web page hide them.
- The page asks the phone to keep its screen on while it plays, and to play with the ringer switched to silent. If a call or another app stops the sound, tap Play again.

`?fullscreen=1` opens it filled, `&pads=1` on the pads, `?fullscreen=0` keeps the page when the phone turns. A patch name can follow, as in `?fullscreen=1&pads=1#tuned-kick`.

## How a tune is made

- **A tune is a number.** The same number with the same knobs always gives the same notes.
- **Every step has a height and a rank, played or not.** Density decides how many of the highest ranked steps sound. Raising it uncovers more of the same tune. The three staves on the panel show this: one tune at three densities, with the added notes in gold.
- **Pitches stay scale steps until the last moment.** Change the chords and the tune keeps its shape. Chord pull sets how many notes must belong to the chord, strong beats first.
- **Form.** Contrast sets how far sections B, C and D move from A. Ending rewrites the last steps of each section. Vary rewrites a share of the steps on every pass.
- **Voices listen.** Kick dodges or follows the kick. Duet plays in another voice's gaps, doubles it, or repeats it later as a canon.

The engine is a small rewrite in JavaScript, with seven rhythm and six pitch engines. The generator has ten and eleven. Euclid here covers three of its rhythms. Not here: its rhythms made from beat divisions and from note lengths, and its field, Slonimsky, Markov, grammar and gravity lines.

## The two expanders

- [Derailleur](../derailleur/README.md), 24 HP, bends these melodies while they play: twelve effects, each with a knob and a pad.
- [Dynamiteur](../dynamiteur/README.md), 20 HP, ends the phrases: twelve fills and breaks, and a kick that follows the chords.

Both are on the same page.

## Patching with Tapage

| Tapage | Detonneur | |
|---|---|---|
| C (×4) | CLOCK | Sixteenths |
| RESET | RESET | First step of the form |
| PTN | NEXT | Optional. Every pattern gets its own section. Unpatched, Detonneur counts its own bars. |

Mult the kick trigger to KICK. ROOT moves the key at 1 V/oct. ENERGY and VARY add to their knobs. Each voice has V/OCT, GATE and ACC.

## Open questions

- **Rackapp.** The page plays on its own. Clocking it from Tapage in the rack, and sending its notes to the voices there, needs an engine.
- **Parts.** The drawing assumes a 95 × 54 mm display window, 20 pots, 5 push encoders, 21 lit keys and 16 jacks. None has been chosen. Three accurate pitch outputs need a calibrated converter.
- **Fit.** On the drawing the closest knobs and keys are 4.8 mm apart, plugs 3.4 mm apart, and no control is closer than 7.7 mm to a plug. Print the page at 1:1 and try real caps and cables.
- **Live kick.** The page knows the kick pattern in advance. Hardware has to learn it over one bar.
- **Panel artwork.** It follows the [panel style](../../../PANEL-STYLE.md) but has not been checked for fabrication.

## Checks

The page is its own source. Edit [detonneur.html](../../prototypes/detonneur.html), then run these from the repository root.

```sh
node melody/modules/detonneur/tests/check.mjs
node melody/modules/derailleur/tests/check.mjs
node melody/modules/dynamiteur/tests/check.mjs
node melody/modules/detonneur/tests/browser.cjs --write
node melody/modules/detonneur/tests/fullscreen.cjs --write
node melody/modules/detonneur/tests/fullscreen.cjs --webkit
```

The first tests the engine's promises on every starting patch, the next two those of the effects and the fills. `browser.cjs` plays the page in Chrome through Playwright. With `--write` it also refreshes the pictures and recordings of all three modules, on macOS. `fullscreen.cjs` plays the phone view with touches at six iPhone sizes, in Chrome and in Safari's engine. With `--live` it compares the published page with this one first. Set `PLAYWRIGHT` to its folder if Node cannot find it.

Then [rebuild the Rackapp copies](../../../rack/README.md#player-pages). After a change to a front, also run `python3 rack/tools/panels.py detonneur derailleur dynamiteur`.
