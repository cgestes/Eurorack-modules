# Fonderie · two percussion sounds in stereo

**[Play it](prototypes/fonderie.html)**. The page opens from disk.

One box for frenchcore, zaag, industrial, DnB and techno kicks, toms, snares and hi-hats. It plays two sounds at most, such as kick and snare or closed and open hat, and gives them one stereo output. It is a concept and a sound study. There is no schematic, no board and no Rackapp module. The working width is 28 HP, from a first panel sketch.

Pick a kit, press **Play**, then turn the knobs. Compare **Frenchcore** with **Reanimated**: the second one runs the kick through the reanimator with almost no drive. **Copy settings** gives a text that the page can load again.

Two other pages use the name:

- The **Fonderie** fold circuit of [BAMBAM and Fracas](modules/bambam/docs/CIRCUITS.md#signal-path) is a port of the reanimator and drive in this study. That guide identifies the source by the checksum of `engine.js`, so a change to the engine here leaves the port behind.
- The **Fonderie · 28 HP** in the [Cisaille comparison](modules/cisaille/README.md#three-instruments) is a different concept: an analog kick, three digital parts and a resonator bank.

## Signal path

| Stage | Sound A | Sound B |
|---|---|---|
| Digital source | TUNE, SWEEP, DECAY, SHAPE, DETUNE | The same |
| Analog wave shaping | Reanimator: FOLD, SLOPE, MOTION | Folder: FOLD |
| Analog drive | BITE, HEAT, CUT, LEVEL | The same |
| Analog stereo | WIDEN, WIDTH and SIDES A/B, shared knobs | |

- **DETUNE** plays two copies of the source and restarts both on each hit. The bass lost to their beating is small up to about 20 cents: 1.0 dB after 300 ms at 43.65 Hz, against 4.7 dB at 40 cents.
- **Reanimator** is our working name for comparators that steer a ramp. Each threshold that the source crosses turns the ramp around. The output is the ramp. The module needs its own name for it, since *Waveform Reanimator* belongs to WMD.
- **Drive** boosts a band at BITE, clips, then cuts the same band by CUT. A second clipper fades in above 12 dB of HEAT.
- **WIDEN** sends the centre through a 150 Hz highpass and four allpasses (250, 700, 2000 and 5600 Hz) into the sides.
- **WIDTH** drives the same centre 18 dB harder, matches its level, and puts the difference in the sides.
- Both are highpassed at 150 Hz and cancel in mono.

## What the simulation says

`fonderie-check.cjs` prints these levels. All are sides against centre above 150 Hz.

**Each sound needs its own side distortion.** With a shared one, a quiet sound beside a frenchcore kick takes the heavy drive of the kick and comes out too wide.

| Beside a frenchcore kick | One per sound | Shared, LEVEL 100% | 55% | 25% |
|---|---|---|---|---|
| Snare | −6.5 dB | +2.9 | +7.3 | +12.6 |
| Open hat | −6.1 dB | +1.9 | +4.8 | +7.2 |

**WIDEN is easier to set after the drive.** On a frenchcore kick:

| WIDEN | 5% | 25% | 60% | 100% |
|---|---|---|---|---|
| After the drive | −24.9 dB | −10.9 | −3.3 | +1.1 |
| Before the drive | −4.7 dB | −0.2 | +0.7 | +1.1 |

The bass stays in the centre. Below 120 Hz the sides are at least 29 dB under the whole centre signal in all eight kits.

The page starts with one side distortion per sound and WIDEN after the drive. Two switches under the panel give the alternatives.

## Limits

- The distortion is ideal, with no noise, tolerances or chip limits, and the reanimator is a simplified model.
- Nothing has been compared with a circuit or judged on a sound system.
- The page evens out loudness, so a louder setting does not win by being louder. Spiky sounds such as hats can still end up quieter.

## Still open

1. WIDEN after or before the drive, by ear.
2. The reanimator alone on a frenchcore kick: is it enough without the drive?
3. Digital sources into analog shaping, drive and stereo: to confirm before any circuit.
4. Which concept goes forward, this one or one of the three in the [Cisaille comparison](prototypes/cisaille.html), and which of them keeps the name.

## Change it

| Part | File |
|---|---|
| Sound | [engine.js](prototypes/src/fonderie/engine.js) |
| Sounds and kits | [kits.js](prototypes/src/fonderie/kits.js) |
| Page | [page.html](prototypes/src/fonderie/page.html) |

`prototypes/fonderie.html` is built from these three. From the repository root:

```sh
node percussion/prototypes/src/fonderie/build.mjs
node percussion/prototypes/tests/fonderie-check.cjs     # the engine in Node, in a few seconds
node percussion/prototypes/tests/fonderie-browser.cjs   # the page in Chrome
python3 rack/tools/catalog.py
```

The browser check needs `NODE_PATH`, as [the rack checks](../rack/README.md#check) do.
