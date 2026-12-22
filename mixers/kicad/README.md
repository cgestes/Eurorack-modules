# B:MIX A2.10 · Stereo mixer and linked sends

**B:MIX has two routed boards and files for machine assembly. B:SEND and B:CV are schematics only, and their routing is on hold.** Nothing has been built or measured yet. See [hardware preparation](../PREPARATION.md) and the [1:1 fit study](Checks/fit.svg).

[All 35 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Pages | Files | Parts | Idle current, typical |
|---|---|---:|---:|---:|---|
| [B:MIX · 10 HP](B-MIX/B-MIX.kicad_pro) | [Stereo mixer](B-MIX/B-MIX.pdf) | 15 | 10 | 576 | 111 mA on +12 V, 77 mA on −12 V |
| [B:SEND · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 7 | 273 | 67 mA on +12 V, 48 mA on −12 V |
| [B:CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 9 | 4 | 218 | 33 mA on +12 V |

Keep the folders intact. Each project has its own symbol library and panel footprints. Every part has a footprint, and its pads are checked against KiCad 10. The current figures come from typical datasheet values. LEDs and headphones add to them.

## B:MIX boards

![Control board, front and rear, then main board, front and rear](B-MIX/boards.png)

Two 4-layer boards, 49.28 × 110 mm each, plug together behind the panel. Each board has machine-fitted parts on **one side only**.

| Board | Carries | Machine side | Track | Vias |
|---|---|---|---:|---:|
| [Control](B-MIX/B-MIX-control.kicad_pcb), behind the panel | Panel parts, input filters, switch logic, meters, headphone amplifier | Rear | 1.7 m | 417 |
| [Main](B-MIX/B-MIX-main.kicad_pcb), at the rear | Audio path, VCAs, gain control, main bus, power, cable headers | Front | 4.4 m | 786 |

- **Layers:** signals on the outer two, solid ground on In1. In2 is +5 V on the control board, and +12, −12 and +5 V side by side on the main board, seen from the front. No signal runs on an inner layer.
- **Rules:** 0.2 mm tracks, 0.15 mm clearance, 0.5/0.3 mm vias, no via in a solder pad. Supplies use 0.5 mm, with 0.3 mm at chip pins and 1.0 mm for raw −12 V. No via of the supply entry stands alone. Surface-mount bodies stay 2.5 mm from the board edge.
- **Supply feeds:** chips take their supply from the planes. On the main board the longest runs from a plane to a chip pin are 19 mm (+5 V, U202), 14 mm (+12 V, U708) and 11 mm (−12 V, U501). The ferrites FB701 and FB702 reach the ±12 V planes through 12 and 6 mm of 0.5 mm track, about 12 and 6 mΩ. Ahead of the ferrites, the raw −12 V track from the power header is 55 mm long and 1.0 mm wide, and the +12 V one is 16 mm at 0.5 mm.
- **Slots:** the 59 plated slots of the jacks and pots are at least twice as long as wide, as JLCPCB [asks](https://jlcpcb.com/capabilities/pcb-capabilities): 2.10 × 1.00 mm for the jacks and 2.30 × 1.10 mm for the pots. The part drawings show shorter slots, with the same width and centres.
- **Stack:** two rows of 36 pins at 2.54 mm carry 40 nets, with a ground beside each input. Nominal gap 11 mm (8.5 mm socket, 2.5 mm header).
- **Spacers:** two M2.5 holes at x = 29.0 mm, y = 25.9 and 89.9 mm, go through both boards. Fit an 11 mm spacer in each, up to 5 mm across the flats, and fit the screws on the control board before the panel. The holes are not in the schematic.
- **Bypassing:** every 100 nF is within 2.2 mm of the supply pin it serves, with at most 3 mm of track between them and its own ground via within 2 mm. The six of the SSI2164 sit on the other side of the board, under the chip.
- **Cooling:** 25 ground vias surround the tab of regulator U712.
- **Crosstalk:** a field calculation on the finished tracks puts the worst leakage at 20 kHz at −84 dB from another channel, −87 dB past a closed mute, −91 dB between left and right and −94 dB from the meter and switch lines. At 1 kHz it is about 26 dB lower. Noise, cables and coupling inside the chips are not included, so measure it on the first board.

[DRC](Checks/B-MIX-boards.drc.txt) finds nothing on either board at any severity, and KiCad's own comparison with the schematic finds no difference. The [board report](Checks/B-MIX-boards.json) shows that the two boards together have every part, value and pad net of the schematic, and that the stack pins meet.

### Test pads

22 bare copper pads take a probe or a wire. No part is fitted, and they are not in the BOM or the placement file. All are on the front copper of their board, which faces the panel on the control board and the control board on the main board. **Neither side can be reached once the module is assembled.** Probe the boards before you stack them, or solder thin wires to the pads first.

| Pad | Net | Board | Panel x, y (mm) | Size |
|---|---|---|---|---:|
| TP1 | +12A | Main | 31.6, 83.4 | 1.5 mm |
| TP2 | −12A | Main | 30.3, 112.7 | 1.5 mm |
| TP3 | +5C | Main | 20.9, 78.8 | 1.5 mm |
| TP4 | GND | Main | 30.6, 103.5 | 1.5 mm |
| TP5 | RAW_P | Main | 31.5, 77.2 | 1.5 mm |
| TP6 | RAW_N | Main | 45.0, 110.9 | 1.5 mm |
| TP7 | BUS_L | Main | 28.1, 105.8 | 1.5 mm |
| TP8 | BUS_R | Main | 26.2, 109.9 | 1.5 mm |
| TP9 | PH_L | Control | 32.5, 103.4 | 1.5 mm |
| TP10 | PH_R | Control | 32.5, 101.1 | 1.5 mm |
| TP11 | VC1L | Main | 11.3, 34.2 | 1.5 mm |
| TP12 | VC1R | Main | 17.0, 45.8 | 1.5 mm |
| TP13 | VC2L | Main | 14.1, 12.6 | 1.0 mm |
| TP14 | VC2R | Main | 2.5, 22.3 | 1.5 mm |
| TP15 | VC3L | Main | 13.7, 72.7 | 1.0 mm |
| TP16 | VC3R | Main | 6.5, 81.4 | 1.5 mm |
| TP17 | VC4L | Main | 37.5, 45.2 | 1.0 mm |
| TP18 | VC4R | Main | 30.4, 59.2 | 1.5 mm |
| TP19 | VC5L | Main | 12.4, 94.9 | 1.0 mm |
| TP20 | VC5R | Main | 41.9, 85.8 | 1.5 mm |
| TP21 | VC6L | Main | 40.6, 100.6 | 1.5 mm |
| TP22 | VC6R | Main | 47.3, 92.9 | 1.5 mm |

### Order it assembled

The files are for JLCPCB. Both boards sit in [one panel](B-MIX/B-MIX-panel.kicad_pcb) of 114.56 × 110 mm, with the control board turned over so that every machine-fitted part is on top.

| File | Use |
|---|---|
| [Gerbers and drill](B-MIX/pcba/B-MIX-gerbers.zip) | The panel, 4 layers |
| [BOM](B-MIX/pcba/B-MIX-bom.csv) | 40 part numbers |
| [Placement](B-MIX/pcba/B-MIX-cpl.csv) | 520 parts, all on top |
| [Hand soldering](B-MIX/pcba/B-MIX-hand.csv) | 56 parts |

**Solder by hand:**

| Parts | Count | Where |
|---|---:|---|
| SSI2164 (SOIC-16, not sold by JLCPCB) | 3 | Main board, rear |
| LEDs (0402), marked G and R on the board | 16 | Control board, front |
| Jacks, pots, switches, headers and stack rows | 37 | Both boards |

The green LEDs must be the 2 V yellow-green kind. A 3 V emerald green would not light fully from +5 V.

Solder the LEDs and the three SSI2164 first, then the panel parts, cable headers and stack rows. 47 joints on the control board and 40 on the main board are 0.55 to 1 mm from a 0402 part, so use a fine tip.

**Ordered under another name than in the schematic:**

| Part | Schematic | Ordered | Why |
|---|---|---|---|
| Q704 | SI2304DDS | SI2306BDS (C727384) | JLCPCB had 73 of the first and 43,374 of the second on 22 December 2026 |
| U710 | LM2903B | LM2903 (C110543) | JLCPCB had 210 of the first and 15,604 of the second |
| U712 | L78M05CDT | L78M05ABDT (C58069) | No setup fee, and a tighter +5 V |

They have the same pins and pads. The LM2903 has wider limits than the LM2903B. By calculation, this moves the point where the output light turns red by up to 1.5%, or 3% over the full temperature range.

`tools/board/export.py` writes these files. It stops if a board or the schematic has changed since the last check.

**Check before ordering:**

- Look at the rotation of every chip, diode, transistor and electrolytic in JLCPCB's placement preview. The angles were computed from its footprints, not tested on an order. U712 matters most: JLCPCB draws the new part turned by 90° from the old one.
- State two different designs in the order. JLCPCB's Economic assembly [accepts panels with mouse bites](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) up to 250 × 250 mm, and its [price list](https://jlcpcb.com/help/article/pcb-assembly-price) adds $8.18 for the second design. The bare-board surcharge for two designs is not published, so read it in the quote.
- Look through the main-board layout by eye, mainly the VCA inputs and the bus. The longest summing node is 17 mm (U201B), and the longest VCA input is 16 mm (U706B).
- Dry-fit the stack, the spacers, the panel parts and the cables.
- 125 references are printed: chips, connectors, diodes, transistors, switches, pots, electrolytics and test pads. The small resistors and capacitors have theirs on the F.Fab and B.Fab layers only, so use the placement pages for them.

## What changed in A2.10

| Change | Why |
|---|---|
| New Test_points sheet on B:MIX with 22 bare pads, TP1 to TP22 | A place for the probe on every supply, bus and gain control voltage. No part is fitted |
| References printed for the larger parts and the test pads | The chips had their name under the body, and the connectors had none |
| Raw −12 V is 1.0 mm wide, and every via of the supply entry has a second one beside it | Half the voltage drop, about 6 mV at full load |
| 16 nets of B:MIX have a shorter name, such as VC1L for /Channel_1/VC_L | Each pad has the name of its net as its value |

The circuit is that of A2.9. A comparison of the two netlists finds the same 576 parts and 367 nets. B:SEND and B:CV only carry the new number.

## What changed in A2.9

| Change | Why |
|---|---|
| New Stack sheet with J709 to J712 on B:MIX | B:MIX needs two boards. The connections are otherwise those of A2.8 |
| B:MIX resistors and capacitors are 0402 (were 0603), except 470 Ω and 1 µF | Room for all machine-fitted parts on one side of each board |
| Peak comparator LM2903B (was TLV1702) on B:MIX and B:SEND | JLCPCB has no TLV1702. The pins are the same |
| Headphone jack J703 moves 2.30 mm left, to x = 28.05 mm | The second pin row of RV701 ran under its body, so the two parts could not both be fitted |
| OUT L and OUT R lights move up 2.22 mm, to y = 106.40 mm | Makes room for the moved jack |

The rack picture and the system drawings still show the old jack position.

## What changed in A2.8

The [A2.7 review](../A2.7-REVIEW.md) led to the changes below. The panel parts and cable pinout stay the same.

| Where | Change | Reason |
|---|---|---|
| B:MIX R745 and R748 before RV701 | 20 kΩ → 56 kΩ | Reduce heat when driving both headphone channels |
| B:MIX R729, R730, R737, R738 and B:SEND R429–432, R529–532, R629–632 | 4.7 kΩ → 1 kΩ | Improve the response to short bus peaks |

B:SEND adds 2.2 kΩ in series at each of its twelve ROW IN pins, ahead of the 1 MΩ pulldown and the OPA1679. The 100 Ω transmitter stays in place. A 12 V source would inject about 5 mA per input into a 0.5 V clamp with a dead supply rail. A floating receiver can still be back-powered, especially with several channels active. Keep both modules powered together. The specified input range reaches +10 V on ±12 V rails. Check that limit on hot positive peaks. See [OPA1679, pp. 6, 8, 15–16](https://www.ti.com/lit/ds/symlink/opa1679.pdf#page=15).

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
| Headphone series resistors are 20 kΩ (were 10 kΩ) | Reduced drive. The A2.7 review identified further stereo heating and A2.8 changes these to 56 kΩ |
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

Each row down costs 0.03 dB. Each bank to the right costs 0.020 dB, or 0.080 dB through four banks.

## Mute

SW101 to SW601 are ON-OFF-(ON) toggles, debounced into a 74HC14. The mute ramp closes through 150 kΩ and opens faster through a diode and 6.8 kΩ. The debounce capacitor presets the logic. The analog ramp capacitor still has to charge. At full channel level with an empty capacitor, simulated attenuation after a mute command step is 6.6 dB at 1 ms, 50.0 dB at 10 ms and 99.2 dB at 50 ms. Reaching −60 dB takes 13.1 ms with a step or 15.7 ms with a 5 ms ramp. Reaching −90 dB takes 31.2 or 33.8 ms respectively. The ideal powered amplifiers exclude rail sequencing. Scope the main and headphone outputs on startup, shutdown and brownout before assuming silent power changes.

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

With a discharged envelope and +5.00 V supply, isolated 100 µs pulses of either polarity at 10.5 V peak pull HOLD down to 0.63 V in the model. At +5.25 V the same pulse misses the threshold. A 100 µs, 11.2 V pulse still triggers at +4.75 V and +5.25 V, all other values nominal. Verify the comparator, Schmitt input and audio loading on the bench.

On a lower row the output LED watches the complete mix, but it sees negative peaks only from its own row. A negative peak from the row above can go unnoticed there. The row above shows its own peaks.

## Headphones

Sheet 9 connects the main bus through 4.7 µF and 56 kΩ to the dual A10k volume knob RV701. Each SOIC-8 [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf#page=4) output drives J703 through 22 Ω. Maximum jack-to-headphone gain is −21.9 dB into 32 Ω and −18.1 dB into 250 Ω, about 7 dB lower than A2.7. The main and send gains are unchanged.

At full volume, an 11.2 V peak square wave on both buses into two 32 Ω loads requires an estimated 29.0 mA per side. With ±12 V rails, typical idle current, 40 °C ambient and TI's 116.1 °C/W reference board, the stereo package estimate is 0.681 W and 119 °C junction, rising to 128 °C with a +20% pot. These estimates assume linear drive. The ±75 mA figure is typical short-circuit current. The continuous ground-short rating covers only one amplifier per package. Check actual stereo heating in the enclosure.

**There is no relay and no limiter. Unplug headphones before switching the rack on or off. Test on 32 Ω and 250 Ω dummy loads before wearing headphones.**

## B:CV behaviour

K is the balance knob voltage, 0 to +5 V. BAL takes −5 to +5 V and rests at the centre when nothing is plugged in. VCA takes 0 to +5 V and rests at +5 V. A 2.2 kΩ resistor and a dual Schottky diode ([BAS70-04](https://www.diodes.com/assets/Datasheets/ds11007.pdf)) hold it between 0 and +5 V. A hot envelope does not disturb the balance, and the negative half of an LFO just closes the VCA. Voltages from −12 to +12 V are safe.

BAL has no external clamp. With the knob fully left and BAL at −5 V the generic diode model gives −0.61 V on GR (+). TI's [TLV9062 model for the TLV9064 family](https://www.ti.com/product/TLV9064#design-tools-simulation) gives −0.37 V and about 19.5 µA of input current. Both models leave the [specified common-mode range](https://www.ti.com/lit/ds/symlink/tlv9064.pdf#page=13), which starts at −0.1 V on this supply.

With reference capacitors initialized, sweeping BAL from 0 to −5 V and back at hard left moved CV L by less than 0.01 mV in TI's model, both with VCA normalled and at 2.5 V. CV R recovered when BAL reached +5 V. TI's model also predicts a 49 mV baseline on CV L with VCA normalled, equivalent to about 1 dB of attenuation in the ideal mixer. Check the absolute level as well as movement. The four independent amplifier models cannot predict interference on a shared die. Keep the [breadboard check](#before-layout).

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

These figures use the simplified amplifier model in verify.py at 27 °C. Between 10 and 50 °C the gentle part moves by less than 0.1 dB. The steep part moves by several dB, for example −21 to −30 dB at 0.5 V. The last tenth of the knob is steep, so left and right can differ by about 3 dB there.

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
- On B:SEND and B:CV, lay out one block and repeat it. B:MIX does not, because repeated blocks left no room for one-sided assembly.
- Prototype one channel, one loaded send, one meter and the headphones first. Check offsets, centre balance, the VCA near zero, mute and heat.
- On a B:CV breadboard, turn the balance knob fully left and leave VCA unplugged. Sweep BAL from 0 to −5 V, then repeat with 2.5 V on VCA. Measure the baseline first, then verify recovery on return to 0 V and +5 V. The left command (CV L) must not move by more than 5 mV, which is 0.1 dB. If it does, add one BAS70-05 per channel with pin 1 on ground and pin 3 on the GR (+) input.
- Use 0.1% resistors in the audio sums, the gain-control sums and the B:CV gain stages.

## Verification

To rebuild the projects, tables, PDFs and results from the sources, and run every check:

```sh
python3 ../tools/update_kicad.py
```

It needs KiCad 10, ngspice and pdfunite, and takes about 20 seconds. It replaces the schematics, so it stops if this folder has uncommitted changes. To run the standard checks from this folder, use the commands below.

```sh
python3 Checks/verify.py
python3 Checks/operating_points.py
checks="$PWD/Checks"; (cd "$(mktemp -d)" && python3 "$checks/linked.py")
```

- [verify.py](Checks/verify.py) exports fresh netlists. It checks ERC, every signal path, supply pins, footprints, 81 panel sites and 194 cable pins. It calculates the phase margin of every op-amp stage with gain, and simulates the B:CV law from the netlist. It also checks that no B:CV op-amp input leaves the supply range, except in the BAL case above.
- [operating_points.py](Checks/operating_points.py) covers levels, currents, mute timing, LEDs, crosstalk and supply current.
- [linked.py](Checks/linked.py) simulates the full 12 × 12 grid: 5,200 gains, crosstalk and ground rejection.

For the A2.7 comparison, run `python3 ../tools/stress_check.py`. For the additional BAL transient, download the [TI SBOMAG1E ZIP](https://www.ti.com/lit/zip/sbomag1) and run `python3 Checks/balance_extreme.py /path/to/sbomag1e.zip`. This optional test uses ngspice in PSpice compatibility mode on a fresh KiCad netlist of the first channel. The manufacturer model is separate from the standard suite.

The lowest phase margin is 60°. It assumes 60° at unity gain for the OPA1679, a cautious reading of its datasheet plot and not a guaranteed value. The LED drivers are not included, because their feedback passes through a transistor. A separate simulation gave 37° to 49° for them. The models do not predict noise, distortion or layout effects. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR if KiCad is not in its default folder.
