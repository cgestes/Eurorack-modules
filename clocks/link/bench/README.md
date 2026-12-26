# LINK on a breadboard

Two Pico 2 boards, one TL072 and one LM393. It answers the question the simulation cannot: does LINK survive real cables, real mults and a real rack?

[Schematic](Schematic.svg) · [Parts and wiring](Wiring.md) · [Firmware for both boards](LINK-bench.uf2) · [What LINK is](../README.md)

**Not built yet.** The circuit is simulated and the firmware has only run in an emulator.

## Build

1. Wire it from [Wiring.md](Wiring.md), without the Picos and chips. Keep C3 and C4 next to U1, and C5 next to U2.
2. Check the diodes: the band on D1 faces U1, the band on D2 faces the supply. Then power the ±12 V alone. Expect +11.7 to +12 V on U1 pin 8 and −11.7 to −12 V on pin 4.
3. Power off. Fit the chips and the Picos.
4. Hold BOOTSEL, plug in USB and copy `LINK-bench.uf2` to the drive that appears. Do this on **both** boards. The wire from GP22 to ground makes one of them the receiver.
5. Connect both boards by USB, then turn on the ±12 V. Both LEDs flash on the beat.

Open each board in its own terminal. Leave `screen` with Ctrl-A, then K.

```sh
ls /dev/cu.usbmodem*
screen /dev/cu.usbmodemXXXX
```

| Sender key | Action |
|---|---|
| a | Jump 70 ↔ 140 BPM at the next bar, announced |
| l | Jump now, too late to announce |
| d | Data on or off. The clock keeps running |
| 1 2 3 4 | 62.5, 125, 250, 500 kbit/s. Starts at 125 |

On the receiver, 1 to 4 must match the sender, and r clears the counters. After changing speed, press r once both match.

## Tests

The receiver prints a line every second. Patch J2 to J5, then J2 → J3 and J4 → J5, then your own mult between J2 and J5.

| Reading | Good result | Simulated, straight / TL072 mult |
|---|---|---|
| pulses, TRIG, sent | All three equal | equal |
| damaged, empty | 0 and 0 | 0 |
| edge | Steady, whatever its value | 1.6 / 1.8 µs late |
| length | Steady | +0.2 / +0.2 µs |
| JUMP, plain clock | 8.9 ms up, 17.9 ms down | same |
| JUMP, LINK late | About 0.5 ms up, 1.1 ms down | same |
| JUMP, LINK announced | Under 0.02 ms | 0.002 ms |

1. **Long run:** 140 BPM for 10 minutes is 33,600 pulses. Expect 0 damaged.
2. **Speed margin:** repeat at 250 and 500 kbit/s. If 250 also passes through your mult, 125 has room to spare.
3. **Patching:** plug and unplug other cables on the mult while it runs. Some damaged pulses are fine. `pulses` must still equal `sent`.
4. **Noise:** run an audio cable tight against the LINK cable for 1 m, into the mixer with gain up and nothing playing. Compare data on and off with d. Use a laptop on battery, or its charger may be the noise you hear.
5. **Real modules:** a plain clock and LINK should trigger them the same number of times. Try drums quietly first: some are hit about a third harder.

J5 loads the signal with both the LINK detector and a copy of a Rastouille TRIG input, so it is a slightly harder test than a real module.

## What was checked

- **Circuit** (`circuit.py`, ngspice): data passes straight, through the TL072 mult and through two mults at all four speeds. At 125 kbit/s, 36 of 36 random builds passed with 5% resistors, three times the cable capacitance and ±4% supplies. A slow op-amp mult passes at 125 kbit/s with little margin. A logic buffer loses the data and keeps the clock.
- **Drawing:** its lines are read back and must match the parts list that was simulated.
- **Messages** (`test.py`): `link.h` gives the same bytes and the same decisions as `../protocol.py`, damage included.
- **Firmware** (`emulate.mjs`): the UF2 itself runs on two emulated Pico 2 boards, wired bit by bit through the simulated delays. All speeds, both kinds of jump, data off and on, a missing REF wire, a slow mult and damaged bits were tried, for 1 to 2 seconds each.
- **Not covered:** breadboard faults, noise, ground loops, plugging transients, real chip behaviour beyond simple models, long runs.

## Rebuild

Needs the Pico SDK 2.2.0, `arm-none-eabi-gcc`, ngspice and Node 24 or later.

```sh
python3 test.py
python3 circuit.py
work=$(mktemp -d)
PICO_SDK_PATH=/path/to/pico-sdk cmake -S . -B "$work/build" -G Ninja
cmake --build "$work/build"
(cd "$work" && npm i --ignore-scripts rp2350js@2.0.1)
EMU="$work" node emulate.mjs "$work/build/link_bench.uf2" 1.2 '{"keys":[[0.3,"s","l"]]}'
```

The emulator runs about 40 times slower than real time. `emulate.mjs` corrects two of its faults: double-precision registers and the processor clock speed.
