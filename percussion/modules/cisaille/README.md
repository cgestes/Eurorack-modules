# Industrial percussion · three Eurorack concepts

[Play the comparison](../../prototypes/cisaille.html) · [17-second Cisaille demo](../../prototypes/media/cisaille.wav) · [Preview](../../prototypes/media/cisaille.png)

The sketches explore how many things should keep ringing at once. All three have an analog sound source and analog distortion. The 16-step grid stands in for an external sequencer. Widths are targets for a grip test. No electronics or panel design has been frozen.

## Three instruments

| Instrument | How to play it | Cost of the choice |
|---|---|---|
| **Pilon · 16 HP** | One analog voice. A fast pitch sweep, a resonant oscillator, noise and a bank of square waves feed a filter and clipper. Sweep material with a stepped voltage from kick to tom, snare and hat. Keep a common beater on the front of every hit with Strike. | One trigger takes over the whole voice. Ideal as a wild extra percussion track. An offbeat hat will eat a returning bass note. |
| **Cisaille · 24 HP** | An analog kick or tom, with its own bass return, plays alongside a digital snare or metal strike. Weld blends in an analog ring modulator driven by the falling body oscillator. Give hats their own envelope to play them over snares. | A kick and a tom share an oscillator. A snare and a steel hit share a strike voice. |
| **Fonderie · 28 HP** | Keep the analog kick. Add three digital parts with independent triggers and outputs for tom or steel, snare and hats. Feed all four into a driven resonator bank. Frame brings the ringing return into the dry mix. | The tom can overlap a kick, but it shares its voice with steel. More simultaneous controls compete for finger room. |

**Prototype Cisaille with separate hats first.** In this little set of grooves, giving hats an envelope of their own buys more than splitting the tom away from the kick. To hear where that decision fails, add a tom on top of the kick on step 1, then switch to Fonderie.

## One kick with three independent gestures

1. **Punch** resets a triangle-core analog oscillator, sweeps its pitch down and opens a fast VCA on the sine-shaped output. The first few milliseconds can stay consistent across bass notes.
2. **Return** opens another VCA on the same oscillator. Keep the sine fundamental clean. In parallel, boost a narrow band of a harmonically rich wave, overdrive it, cut the band back and high-pass the result. Blend this rasp into the clean bass. The sweep of that band should be playable even at full drive.
3. **Weld** takes a copy of the oscillator before the bass VCA and multiplies it by the upper percussion sound. Blend the result into the upper output. Keep the clean low output out of the multiplier. An external input should be able to replace the internal source feeding the driven filter.

Use a small controller for envelope timing, pitch calibration and per-hit sampling. Keep the oscillator, shaping, filter, clipping, VCAs and summing analog. The proposed digital voices supply a pitched snare shell, filtered wires, inharmonic steel and metallic hats. On the separate hat version, give hats their own high-pass filter and VCA. A short gate closes the hat, a longer one lets it ring. A new strike chokes the previous hat.

### Frenchcore gets a second trigger

At 200 BPM the beat lasts 300 ms. Start with a falling punch and a distorted F1 tail. Move Return between immediate sustain and a 150 ms offbeat. Patch **TAIL TRIG** to replace the internal delay, so an external sequencer can place the bass between kicks, omit it or repeat it. Sample pitch CV on that edge. The next body trigger cancels any pending internal return and quickly closes the old tail before restarting. A manual delay can run in milliseconds without assuming that every kick marks a quarter note.

For zaag, keep the tail open and move the pitch through the drive. The starting reference is the local Tabasseur Zaag patch's 108 to 66 Hz glide over 140 ms, after the brief attack. Other references are the held and gated Frenchcore patches and the DnB kit's 58 Hz kick and 196 Hz snare. The listening page synthesizes new strokes in JavaScript.

### First panel to try

Four columns of three controls above two jack rows. No shift layer. Start with 13 mm knobs and try 16 mm caps on Return and Rasp. Print a full-scale mock-up and try pinching and turning those two with all outputs and adjacent modules patched.

```text
 TUNE       DROP        GLIDE       PUNCH
 RETURN     LENGTH      RASP        COLOUR
 MATERIAL   EDGE TIME   HAT TIME    WELD

 BODY  TAIL  V/OCT  ACCENT  GLIDE  RASP  EDGE  HAT
 EXT   COLOUR  MATERIAL  WELD   LOW  EDGE  HAT  MIX
                               └──── outputs ─────┘
```

The proposed TAIL jack is a trigger input. The first four jacks on the second row are inputs. Group outputs with reversed artwork. Check the [panel hardware](../../../hardware/README.md) against the mock-up and use the [audio blocks](../../../hardware/AUDIO-BLOCKS.md) as starting points for clean VCAs, buffers and summing.

## Listening test

Open the HTML file locally, press Play and switch instruments during a loop. The groove stays in time. Tap a sound name to audition it alone. Click a step to edit it or Shift-click for a ghost. Matching numbers share one voice. On the same step the uppermost row wins and × marks blocked triggers. A later hit on that voice shortens the preceding sound, even when the counter says all hits played. The WAV button exports one bar at fixed gain. Level controls monitoring only.

| Start in demo | What to listen for |
|---|---|
| 0.0 s | Frenchcore at 200 BPM with the bass returning on the offbeat |
| 2.4 s | Same pattern with Return at zero |
| 4.8 s | Zaag at 160 BPM with sustained pitch movement |
| 7.8 s | DnB at 174 BPM with hats on both backbeats and quieter ghost strokes |
| 10.6 s | Techno at 138 BPM with toms between kicks |
| 14.0 s | Industrial at 148 BPM with steel and toms together |

The reel uses two bars of each sound with section gain adjusted for comparison. The browser test models voice allocation, timbre and delayed returns. Pitch sequences are fixed per example. External audio, independent tail triggers and physical CV are proposals for the hardware. This is a listening sketch, with no circuit simulation or bench data.

## First bench experiment

Build just the oscillator, punch and tail VCAs and parallel drive. Compare immediate, 75 ms and 150 ms returns at 200 BPM. Record low and dirty paths separately. Check punch repeatability while changing the tail pitch, the bass level during a colour sweep, and clicks on retriggers 75 ms apart. Then feed external hats and snares to the multiplier to decide whether Weld deserves its panel space. Revisit the [design checklist](../../../DESIGN-CHECKLIST.md) before schematic work.
