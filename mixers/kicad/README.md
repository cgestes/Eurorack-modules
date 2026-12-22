# B:MIX A2.8 · Stereo mixer and linked sends

**B:MIX has two routed boards. B:SEND and B:CV are ready for layout.** Nothing has been built or measured yet. See [hardware preparation](../PREPARATION.md) and the [1:1 fit study](Checks/fit.svg).

[All 34 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Pages | Files | Parts | Idle current, typical |
|---|---|---:|---:|---:|---|
| [B:MIX · 10 HP](B-MIX/B-MIX.kicad_pro) | [Stereo mixer](B-MIX/B-MIX.pdf) | 14 | 9 | 576 | 111 mA on +12 V, 77 mA on −12 V |
| [B:SEND · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 7 | 261 | 67 mA on +12 V, 48 mA on −12 V |
| [B:CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 9 | 4 | 218 | 33 mA on +12 V |

Keep the folders intact. Each project has its own symbol library and panel footprints. Every part has a footprint, and its pads are checked against KiCad 10. The current figures come from typical datasheet values. LEDs and headphones add to them.

## B:MIX boards

![Control board, front and rear, then main board, front and rear](B-MIX/boards.png)

Two 4-layer boards, 49.28 × 110 mm each, plug together behind the panel.

| Board | Carries | Track | Vias |
|---|---|---:|---:|
| [Control](B-MIX/B-MIX-control.kicad_pcb), behind the panel | Panel parts, input filters, switch logic, meters, headphone amplifier | 1.7 m | 397 |
| [Main](B-MIX/B-MIX-main.kicad_pcb), at the rear | Audio path, VCAs, gain control, main bus, power, cable headers | 3.8 m | 735 |

- **Layers:** signals on the outer two, solid ground on In1. In2 is +5 V on the control board, and +5, −12 and +12 V side by side on the main board. No signal runs on an inner layer.
- **Rules:** 0.2 mm tracks, 0.15 mm clearance, 0.6/0.3 mm vias, no via in a solder pad. Supplies use 0.5 mm, with 0.3 mm at chip pins.
- **Stack:** two rows of 36 pins at 2.54 mm carry 40 nets, with a ground beside each input. Nominal gap 11 mm (8.5 mm socket, 2.5 mm header).
- **Repeat:** the layout of channels 1 and 2 is used three times on the main board. The tracks are not identical.

[DRC](Checks/B-MIX-boards.drc.txt) finds nothing on either board at any severity. The [board report](Checks/B-MIX-boards.json) shows that the two boards together have every part, value and pad net of the schematic, and that the stack pins meet.

**Check before ordering:**

- Look through the main-board layout by eye, mainly the VCA inputs and the bus. No tool here predicts crosstalk or noise.
- Bypass capacitors on several OPA1679 chips (U101 to U601) sit 4.0 to 4.6 mm from the supply pin, because the socket row takes the nearer space. Nine others are on the opposite side of their chip. All go straight into the planes.
- Dry-fit the stack, the panel parts and the four cables. The two 36-pin rows also hold the boards together, so decide whether a spacer is needed.
- Small parts have no printed names. They are on the F.Fab and B.Fab layers.

## What changed in A2.8

| Change | Why |
|---|---|
| New Stack sheet with J709 to J712 | B:MIX needs two boards. The circuit is unchanged |
| Headphone jack J703 moves 2.30 mm left, to x = 28.05 mm | The second pin row of RV701 ran under its body, so the two parts could not both be fitted |
| OUT L and OUT R lights move up 2.22 mm, to y = 106.40 mm | Makes room for the moved jack |

Only B:MIX changes. The rack picture and the system drawings still show the old jack position.

## What changed in A2.7

Every Schottky diode is now half of a SOT-23 pair from [one family](https://www.diodes.com/assets/Datasheets/ds11007.pdf). The connections are the same as in A2.6, with 26 parts less in the three modules.

| Part | Shared pin 3 | Used for |
|---|---|---|
| BAS70-04 | middle of two in series | VCA input clamps on B:CV |
| BAS70-05 | cathodes | all meters, and the mute ramp on B:MIX, which uses one half |
| BAS70-06 | anodes | the fast-closing legs on B:CV |

**The three parts look alike and are not interchangeable.** Check the reel label before fitting them.

## What changed in A2.6

Only B:CV changes. The other two modules carry the new number so that all three match.

| Change | Why |
|---|---|
| Each VCA input is held between 0 and +5 V by one dual diode, BAS70-04 (was one BAS70WS to +5 V) | A bipolar LFO used to push the op-amp inputs below ground. The part count stays the same |
| The clamp diode is drawn the right way round | Its symbol was upside down. The connections were correct |

## What changed in A2.5

| Change | Why |
|---|---|
| Level knobs are B100k with a 10 kΩ shunt (were B10k with 1 kΩ) | Same curve. The old values could overload the 50 mW track near the low end |
| New balance and VCA law on B:CV | 4 V on a VCA input used to give −20 dB, and an envelope above 7.5 V cancelled a hard pan |
| Headphone series resistors are 20 kΩ (were 10 kΩ) | Keeps the OPA1688 below its 75 mA limit into 32 Ω up to bus clipping |
| The link from the row above enters each bus at its second op-amp | One op-amp less per bus side, and less noise on the sends |
| 330 Ω LED resistors, headphone bleeds and some meter resistors removed | The emitter resistor already sets the LED current |
| Channels, sends, banks and controls are shared sheets | One file per block. Copies cannot drift apart |
| All values live in [values.py](../tools/values.py) | The generator, the checks and the SPICE models read the same numbers |

## Part numbers

Copy 1 of a shared sheet numbers its parts 101, 102 and so on. Copy 2 starts at 201. A part has the same last two digits in every copy, so R105, R205 and R605 do the same job. Parts that belong to the whole module, or to several copies, start at 701. On B:SEND, copies 1–3 are the row pairs and copies 4–6 are banks A–C.

## Signal path

Sheets 2–7 of B:MIX are the six channels. Each one holds everything the channel needs, including its level meter and supply pins.

1. The left jack feeds the right one until something is plugged into R. A 2.2 kΩ and 150 pF filter blocks radio frequencies, and 4.7 µF removes DC (0.5 Hz corner).
2. An inverting OPA1679 stage with 68 kΩ resistors drives a [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) cell through 20 kΩ. Pin 1 stays open for Class AB.
3. A second OPA1679 stage turns the cell current back into a voltage. The full path keeps the polarity of the input.
4. The channel then goes to the main bus and, through 100 Ω, to the row link. Sends are therefore after level, balance and mute.

Three voltages add up as decibels of attenuation: the level knob, the mute ramp and the B:CV command. A [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) sums them with a gain of 2 into the 33 mV/dB control input.

| Level knob | 0% | 25% | 50% | 75% | 90% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| Gain | −101 dB | −26.4 dB | −14.4 dB | −8.8 dB | −5.3 dB | 0 dB |

Main and send outputs have a fixed gain of 1 (−0.3 dB from input jack to output jack) and a 470 Ω, 0.5 W series resistor that survives a permanent short.

## Links between rows

On each bus, the first op-amp sums the six local channels. The second one restores the polarity and adds UP minus UP_REF, where UP_REF is the ground of the module above. Ground noise between the two rows is rejected by about 50 dB, and tolerance of 0.1% parts can move that by a few dB. The earlier separate receiver reached 57 to 68 dB in the same model, at the cost of one more op-amp per side and more noise.

R775 on B:MIX and R718 on B:SEND tie UP_REF to ground with 100 Ω. Without it, a module with no cable from above would leak treble between left and right (−64 dB at 20 kHz instead of −98 dB).

Each row down costs 0.03 dB. Each bank to the right costs 0.001 dB.

## Mute

SW101 to SW601 are ON-OFF-(ON) toggles, debounced into a 74HC14. The mute ramp closes through 150 kΩ and opens faster through a diode and 6.8 kΩ. The debounce capacitor returns to +5 V, so a muted channel is silent from power-up: −49 dB after 10 ms, −97 dB after 50 ms.

| Simulated from the switch edge | B:MIX alone | With B:CV |
|---|---:|---:|
| Open to −20 dB | 1.3 ms | 1.3 ms |
| Open to −3 dB | 7.0 ms | 6.8 ms |
| Open to −1 dB | 21.6 ms | 21.3 ms |
| Close to −20 dB | 3.2 ms | 3.3 ms |
| Close to −60 dB | 13.1 ms | 13.4 ms |

The last decibels are slow because the diode stops conducting. B:CV signals bypass the ramp and settle in about 25 µs.

## Meters

Input LEDs show the level before the knob and the mute: green when the channel is on, red when it is muted, dark without signal. Output LEDs are green and turn red for a moment when the bus peaks near 10 V, about 1 dB below clipping. The LED current follows the level, up to about 2 mA.

On a lower row the output LED watches the complete mix, but it sees negative peaks only from its own row. A negative peak from the row above can go unnoticed there. The row above shows its own peaks.

## Headphones

Sheet 9: main bus, 4.7 µF, 20 kΩ, dual A10k volume knob RV701, [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf) in SOIC-8, 22 Ω, jack J703. At maximum the gain is −14.9 dB into 32 Ω and −11.1 dB into 250 Ω. Peak current into 32 Ω is 55 mA at the peak warning and 63 mA at bus clipping, below the 75 mA limit. Loads below 32 Ω can exceed it.

**There is no relay and no limiter. Unplug headphones before switching the rack on or off. Test on 32 Ω and 250 Ω dummy loads before wearing headphones.**

## B:CV behaviour

K is the balance knob voltage, 0 to +5 V. BAL takes −5 to +5 V and rests at the centre when nothing is plugged in. VCA takes 0 to +5 V and rests at +5 V. A 2.2 kΩ resistor and a dual Schottky diode ([BAS70-04](https://www.diodes.com/assets/Datasheets/ds11007.pdf)) hold it between 0 and +5 V. A hot envelope does not disturb the balance, and the negative half of an LFO just closes the VCA. Voltages from −12 to +12 V are safe.

BAL has no clamp. When `2K + BAL` is negative, for example with the knob fully left and −5 V on BAL, the GR op-amp input sits about 0.6 V below ground. Its internal diode then carries about 16 µA. The [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) allows 10 mA, but whether the left gain moves must be measured, see [Before layout](#before-layout).

Each channel uses one TLV9064:

- `GL = 10 − 2K − BAL` and `GR = 2K + BAL`, both limited to 0 to +5 V.
- Each side then loses 2 dB per volt below +5 V, for VCA and for GL or GR. Below about 0.7 V, two diode legs take over and close the VCA quickly.

| VCA input | 5 V | 4 V | 2.5 V | 1 V | 0.5 V | 0 V |
|---|---:|---:|---:|---:|---:|---:|
| Gain | 0 dB | −1.7 dB | −4.6 dB | −7.5 dB | −25 dB | −98 dB |

| Balance knob, clockwise | 50% | 60% | 75% | 90% | 95% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| Left | 0 dB | −1.6 dB | −4.5 dB | −7.5 dB | −21 dB | −98 dB |
| Right | 0 dB | 0 dB | 0 dB | 0 dB | 0 dB | 0 dB |

These figures are simulated from the netlist at 27 °C. Between 10 and 50 °C the gentle part moves by less than 0.1 dB. The steep part moves by several dB, for example −21 to −30 dB at 0.5 V. The last tenth of the knob is steep, so left and right can differ by about 3 dB there.

## Power

Series MOSFETs (SI2307CDS and SI2304DDS) block reversed power. Each rail has a ferrite bead, 47 µF, 10 µF and 100 nF. A local [L78M05](https://www.st.com/resource/en/datasheet/l78m.pdf#page=7) makes +5 V, with a 470 Ω minimum load. Note the −12 V electrolytic: + goes to ground.

## Build up to 12 × 12 stereo

A row can be just B:MIX. B:CV and every B:SEND are optional. The full example uses two mixers, eight send modules and two controllers. Each row takes 74 HP with its controller, or 66 HP without it. A to L are stereo destinations in addition to the main pair.

```text
1–6    B:CV → B:MIX → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   B:CV → B:MIX → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

The names A, B and C are local to each B:SEND. Read the complete mixes from the bottom row. The upper outputs and headphones carry only the upper row.

| Cable | From | To | Pins | Count in the full example |
|---|---|---|---:|---:|
| Control | B:CV J701 | B:MIX J704 beside it | 26 | 2 |
| Row audio | B:MIX J705 or previous B:SEND J702 | Next B:SEND J701 | 24 | 8 |
| Main | Upper B:MIX J707 | Lower B:MIX J706 | 6 | 1 |
| Send sums | Upper B:SEND J704 | B:SEND J703 below | 14 | 4 |

Use short, keyed, pin-for-pin IDC cables with pin 1 marked. All even pins are ground. Leave unused headers open. Never join two driven outputs. Power off before changing a cable. The 10-pin power headers are B:MIX J708, B:SEND J705 and B:CV J702. Check every rail and the key before applying power.

## Before layout

These points were open before the B:MIX layout and still need real parts or a breadboard.

- Confirm the DW9 and PJ366ST footprints against the exact parts: switch direction, jack contacts, pot slots and package size.
- Check every optical centre, LED pair, pot, jack, cable exit and rear header on a physical mockup.
- Lay out one channel and repeat it six times. The shared sheet makes this possible.
- Prototype one channel, one loaded send, one meter and the headphones first. Check offsets, centre balance, the VCA near zero, mute and heat.
- On a B:CV breadboard, turn the balance knob fully left and leave VCA unplugged. Sweep BAL from 0 to −5 V, then repeat with 2.5 V on VCA. The left command (CV L) must not move by more than 5 mV, which is 0.1 dB. If it does, add one BAS70-05 per channel with pin 1 on ground and pin 3 on the GR (+) input.
- Use 0.1% resistors in the audio sums, the gain-control sums and the B:CV gain stages.

## Verification

To rebuild the projects, tables, PDFs and results from the sources, and run every check:

```sh
python3 ../tools/update_kicad.py
```

It needs KiCad 10, ngspice and pdfunite, and takes about 20 seconds. It replaces the schematics, so it stops if this folder has uncommitted changes. To run only the checks:

```sh
python3 Checks/verify.py
python3 Checks/operating_points.py
checks="$PWD/Checks"; (cd "$(mktemp -d)" && python3 "$checks/linked.py")
```

- [verify.py](Checks/verify.py) exports fresh netlists. It checks ERC, every signal path, supply pins, footprints, 81 panel sites and 194 cable pins. It calculates the phase margin of every op-amp stage with gain, and simulates the B:CV law from the netlist. It also checks that no B:CV op-amp input leaves the supply range, except in the BAL case above.
- [operating_points.py](Checks/operating_points.py) covers levels, currents, mute timing, LEDs, crosstalk and supply current.
- [linked.py](Checks/linked.py) simulates the full 12 × 12 grid: 5,200 gains, crosstalk and ground rejection.

The lowest phase margin is 60°. It assumes 60° at unity gain for the OPA1679, a cautious reading of its datasheet plot and not a guaranteed value. The LED drivers are not included, because their feedback passes through a transistor. A separate simulation gave 37° to 49° for them. The models do not predict noise, distortion or layout effects. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR if KiCad is not in its default folder.
