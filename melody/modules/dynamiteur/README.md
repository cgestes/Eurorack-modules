# Dynamiteur · fills and breaks for Detonneur, 20 HP

[Play it with Detonneur](../../prototypes/detonneur.html#tuned-kick) · [Play the pads on a phone](https://cgestes.github.io/Eurorack-modules/prototypes/melody/detonneur.html?fullscreen=1&pads=1#tuned-kick) · [Every fill](fills.m4a) · [Front](panel.png) · [Row with BAMBAM](rack.png) · [Detonneur](../detonneur/README.md)

A playable proposal. No circuit or board exists yet.

A 20 HP expander on a ribbon behind Detonneur. It ends phrases: a roll into the next bar, a missing beat, a whole bar of nothing. It works on the kick first, and on any of the three voices.

![Dynamiteur](panel.png)

This is the VOICE FX page of the Detonneur generator, the one its frenchcore patches use. There the kick is a voice: it holds a note, follows the chords, and is the bass. **So this module has a kick output with its own pitch.** The kick goes into Detonneur's KICK jack and comes out here with its fills and its note.

## The twelve fills

On the panel, white strikes are the kick as written and gold ones are what the fill adds. White rings are the kicks it takes away. The fuse burns where the bar is silent.

| Hits | Rolls | Silences |
|---|---|---|
| **DOUBLE** A second kick on the last offbeat | **ROLL 4** A roll through the last beat | **DROP** No last beat |
| **LOWER** A double on two, the last beat moved by INTERVAL | **ROLL 3** A roll through the third beat | **STOP** One kick, then nothing |
| **DOTTED** Threes against the beat | **BUILD** Doubles, then a roll into the next bar | **RING** One kick held through the bar |
| **EIGHTHS** Every eighth | **MELODY** A roll through most of the bar. With STEP it is a tune. | **SILENT** Nothing |

## Controls

| Control | What it does |
|---|---|
| **Pads** | Tap: the fill finishes this bar. Hold: it plays every bar until you let go. A tap on the last beat runs on through the next bar. |
| **RATE** | How fast a roll strikes: 1/8, 1/8T, 1/16, 1/16T, 1/32. Turn it while a roll plays. |
| **INTERVAL** | Where LOWER lands and where rolls start, up to 12 semitones either way. |
| **STEP** | How far each strike of a roll moves from the one before. |
| **DECAY** | How much quieter each strike of a roll gets. |
| **EVERY, CHANCE** | The dice end every 1, 2, 4, 8 or 16 bars with a fill, this often. |
| **BREAK** | How often a section ends with a break instead. |
| **SIZE** | As drawn, or 1, 2, 4 or 8 beats, counted back from the end of the bar. |
| **PLAY, FILL, BREAK** | Play: the pads play. Fill and Break: tap the pads the dice may pick, for phrases and for the ends of sections. With none chosen they pick from all twelve. |
| **1 2 3 K** | Who plays the fills. All four at once is a full break. |
| **KEY, CHORD** | The kick stays on the home note, or follows the root of each chord. |
| **DICE** | Other fills in other bars. Hold for the throw before. |

Left to themselves, the dice pick each fill as often as the generator counted it on its frenchcore reference records: DOUBLE for almost half the fills on a fourth bar, SILENT for a third of those on a sixteenth, DOUBLE and DROP for most section ends.

The [recording](fills.m4a) plays each fill after a plain bar, in panel order. From 0:29 the dice end the phrases of sixteen bars.

## Patching with BAMBAM

| Dynamiteur | BAMBAM | |
|---|---|---|
| GATE | TRIG | Every strike of a roll is a gate |
| V/OCT | V/OCT | Tunes layer B, the bass, to the home note or the chord, moved by the fill |
| RISE | A SWP | Deepens the pitch drop of layer A through a fill, then lets go |

ACC carries the DECAY of a roll. FILL is high for as long as a fill lasts, for a drive, a send or a mute. NOW plays a fill while its gate is high, and RATE adds to the knob.

![Dynamiteur, BAMBAM Core and Doseur fill an 84 HP row](rack.png)

## What differs from the generator

- **The same fills.** Beside the generator's own code, on a plain kick, eleven of the twelve gave the same strikes, pitches and loudness in 4,950 combinations of SIZE, RATE, INTERVAL, STEP and DECAY. Here the pitch of the kick stops at 21 and 523 Hz.
- **Ring rings.** In the generator a kick on every beat ends exactly where the fill begins, so RING sounds the same as STOP. Here it holds.
- **One choice for everyone.** The generator rolls dice for each voice. Here all chosen voices play the same fill.
- **Voices stay in the scale.** INTERVAL and STEP move them by semitones, then to the next note of the scale.
- **Phrases are counted from Start**, straight through the sections, like the generator's `rolling` draw. The picks are its `fixed` draw: the same on every pass until you throw the dice.
- **One SIZE** for fills and breaks. The generator has two.

## Open questions

- **Which fills to keep.** The count found DOTTED only at section ends. It cannot tell RING from STOP, so the dice never pick RING unless you choose it.
- **Gate inputs.** The page draws the jacks but cannot send signals to them.
- **Live kick.** The page knows the kick pattern in advance. Hardware has to pass a live trigger straight through, and drop the gate for a moment before each new kick.
- **Parts.** The drawing assumes 17 lit keys, 8 pots, two toggles and 7 jacks. None has been chosen. V/OCT needs a calibrated converter.

The [checks](../detonneur/README.md#checks) cover all three modules.
