# Doseur A2.10 · Stereo mixer and linked sends

The [main mixer](../../modules/doseur/README.md) uses its P5 production schematic directly. The Send and CV projects below describe the base circuits. Their production schematics add the board connectors and probe pads. Open [Doseur Send P2](../../modules/doseur-send/Schematic/B-SEND.kicad_pro) or [Doseur CV P2](../../modules/doseur-cv/Schematic/B-CV.kicad_pro) to inspect those connections.

[All 34 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Pages | Files | Parts | Idle current, typical |
|---|---|---:|---:|---:|---|
| [Doseur · 10 HP](../../modules/doseur/Schematic/B-MIX.kicad_pro) | [Stereo mixer](../../modules/doseur/Schematic/B-MIX.pdf) | 14 | 14 | 576 | 111 mA on +12 V, 77 mA on −12 V |
| [Doseur Send · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 7 | 273 | 67 mA on +12 V, 48 mA on −12 V |
| [Doseur CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 9 | 4 | 231 | 43 mA on +12 V |

Each project has its own symbol library and uses the [shared footprints](../footprints/MixerLocal.pretty/). Every part has a footprint, and its pads are checked against KiCad 10. The current figures come from typical datasheet values. LEDs and headphones add to them.

## What changed in A2.11

[Doseur CV P2](../../modules/doseur-cv/README.md) adds two 200 kΩ bias resistors to each balance amplifier and a second 470 Ω load on the regulated supply. Its production BOM doubles the VCA input resistor power rating. Doseur stays at A2.10 and Send at A2.9.

## What changed in A2.10

P5 uses [20 rear probe pads](../../modules/doseur/Test-points.svg) and the tip and ring of J703 for the headphone checks. Use only a P5 Face with a P5 Engine. See the [P5 stack pinout](../../modules/doseur/Core/Stack.csv).

The earlier Doseur P4 adds [22 test pads](../../archive/previous-layouts/B-MIX-P4/Test-points.svg) to existing nets. The 572 circuit parts and 1,532 original pins are unchanged. TP1–TP6 are on Supply, TP7–TP10 on Headphones and TP11–TP22 on the six Channel instances. See [net names and coordinates](../../archive/previous-layouts/B-MIX-P4/Core/Test-points.csv). The pads are excluded from parts and placement lists. The matching [P4 R3 stack](../../archive/previous-layouts/B-MIX-P4/Core/Stack.csv) retains the R2 pinout. Earlier mixer builds, Doseur Send P1 and Doseur CV P1 use A2.9.

## What changed in A2.9

Doseur uses 0402 packages for 448 resistors and capacitors previously in 0603. C718, C721 and R776 stay in 0603. Larger parts, values and Doseur Send passives are unchanged. The peak comparators at Doseur U710 and Doseur Send U702 and U704 are now LM2903B in VSSOP-8. Doseur CV carries the new revision number.

The A2.9 layout placed J703 at x = 28.05 mm. The [P5.1 front](../../docs/panels/PREPARATION.md) now puts J703 at (44.60, 113.10) mm and RV701 at (29.80, 113.80) mm. Each pair of output LEDs is centred at y = 106.40 mm. The archived A2 rack and system drawings predate these changes.

This layout generates J709–J712 in [layout.py](../tools/stack/layout.py). The [original P1–P3 pinout](../../archive/previous-layouts/B-MIX/Stack.csv) is specific to these boards. The [comparison with the A2.9 source](../../archive/previous-layouts/B-MIX/A2.9-report.md) covers every circuit pin.

## What changed in A2.8

The [A2.7 review](../../docs/reviews/A2.7-REVIEW.md) led to the changes below. The panel parts and cable pinout stay the same.

| Where | Change | Reason |
|---|---|---|
| Doseur R745 and R748 before RV701 | 20 kΩ → 56 kΩ | Reduce heat when driving both headphone channels |
| Doseur R729, R730, R737, R738 and Doseur Send R429–432, R529–532, R629–632 | 4.7 kΩ → 1 kΩ | Improve the response to short bus peaks |

Doseur Send adds 2.2 kΩ in series at each of its twelve ROW IN pins, ahead of the 1 MΩ pulldown and the OPA1679. The 100 Ω transmitter stays in place. A 12 V source would inject about 5 mA per input into a 0.5 V clamp with a dead supply rail. A floating receiver can still be back-powered, especially with several channels active. Keep both modules powered together. The specified input range reaches +10 V on ±12 V rails. Check that limit on hot positive peaks. See [OPA1679, pp. 6, 8, 15–16](https://www.ti.com/lit/ds/symlink/opa1679.pdf#page=15).

## What changed in A2.7

Every Schottky diode is now half of a SOT-23 pair from [one family](https://www.diodes.com/assets/Datasheets/ds11007.pdf). The connections are the same as in A2.6, with 26 parts less in the three modules.

| Part | Shared pin 3 | Used for |
|---|---|---|
| BAS70-04 | middle of two in series | VCA input clamps on Doseur CV |
| BAS70-05 | cathodes | all meters, and the mute ramp on Doseur, which uses one half |
| BAS70-06 | anodes | the fast-closing legs on Doseur CV |

**The three parts look alike and are not interchangeable.** Check the reel label before fitting them.

## What changed in A2.6

Only Doseur CV changes. The other two modules carry the new number so that all three match.

| Change | Why |
|---|---|
| Each VCA input is held between 0 and +5 V by one dual diode, BAS70-04 (was one BAS70WS to +5 V) | A bipolar LFO used to push the op-amp inputs below ground. The part count stays the same |
| The clamp diode is drawn the right way round | Its symbol was upside down. The connections were correct |

## What changed in A2.5

| Change | Why |
|---|---|
| Level knobs are B100k with a 10 kΩ shunt (were B10k with 1 kΩ) | Same curve. The old values could overload the 50 mW track near the low end |
| New balance and VCA law on Doseur CV | 4 V on a VCA input used to give −20 dB, and an envelope above 7.5 V cancelled a hard pan |
| Headphone series resistors are 20 kΩ (were 10 kΩ) | Reduced drive. The A2.7 review identified further stereo heating and A2.8 changes these to 56 kΩ |
| The link from the row above enters each bus at its second op-amp | One op-amp less per bus side, and less noise on the sends |
| 330 Ω LED resistors, headphone bleeds and some meter resistors removed | The emitter resistor already sets the LED current |
| Channels, sends, banks and controls are shared sheets | One file per block. Copies cannot drift apart |
| All values live in [values.py](../tools/values.py) | The generator, the checks and the SPICE models read the same numbers |

## Part numbers

Copy 1 of a shared sheet numbers its parts 101, 102 and so on. Copy 2 starts at 201. A part has the same last two digits in every copy, so R105, R205 and R605 do the same job. Parts that belong to the whole module, or to several copies, start at 701. On Doseur Send, copies 1–3 are the row pairs and copies 4–6 are banks A–C.

## Signal path

Sheets 2–7 of Doseur are the six channels. Each one holds everything the channel needs, including its level meter and supply pins.

1. The left jack feeds the right one until something is plugged into R. A 2.2 kΩ and 150 pF filter blocks radio frequencies, and 4.7 µF removes DC (0.5 Hz corner).
2. An inverting OPA1679 stage with 68 kΩ resistors drives a [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) cell through 20 kΩ. Pin 1 stays open for Class AB.
3. A second OPA1679 stage turns the cell current back into a voltage. The full path keeps the polarity of the input.
4. The channel then goes to the main bus and, through 100 Ω, to the row link. Sends are therefore after level, balance and mute.

Three voltages add up as decibels of attenuation: the level knob, the mute ramp and the Doseur CV command. A [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) sums them with a gain of 2 into the 33 mV/dB control input.

| Level knob | 0% | 25% | 50% | 75% | 90% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| Gain | −101 dB | −26.4 dB | −14.4 dB | −8.8 dB | −5.3 dB | 0 dB |

Main and send outputs have a fixed gain of 1 (−0.3 dB from input jack to output jack) and a 470 Ω, 0.5 W series resistor that survives a permanent short.

## Links between rows

On each bus, the first op-amp sums the six local channels. The second one restores the polarity and adds UP minus UP_REF, where UP_REF is the ground of the module above. Ground noise between the two rows is rejected by about 50 dB, and tolerance of 0.1% parts can move that by a few dB. The earlier separate receiver reached 57 to 68 dB in the same model, at the cost of one more op-amp per side and more noise.

R775 on Doseur and R718 on Doseur Send tie UP_REF to ground with 100 Ω. Without it, a module with no cable from above would leak treble between left and right (−64 dB at 20 kHz instead of −98 dB).

Each row down costs 0.03 dB. Each bank to the right costs 0.020 dB, or 0.080 dB through four banks.

## Mute

SW101 to SW601 are ON-OFF-(ON) toggles, debounced into a 74HC14. The mute ramp closes through 150 kΩ and opens faster through a diode and 6.8 kΩ. The debounce capacitor presets the logic. The analog ramp capacitor still has to charge. At full channel level with an empty capacitor, simulated attenuation after a mute command step is 6.6 dB at 1 ms, 50.0 dB at 10 ms and 99.2 dB at 50 ms. Reaching −60 dB takes 13.1 ms with a step or 15.7 ms with a 5 ms ramp. Reaching −90 dB takes 31.2 or 33.8 ms respectively. The ideal powered amplifiers exclude rail sequencing. Scope the main and headphone outputs on startup, shutdown and brownout before assuming silent power changes.

| Simulated from the switch edge | Doseur alone | With Doseur CV |
|---|---:|---:|
| Open to −20 dB | 1.3 ms | 1.3 ms |
| Open to −3 dB | 7.0 ms | 6.8 ms |
| Open to −1 dB | 21.6 ms | 21.3 ms |
| Close to −20 dB | 3.2 ms | 3.3 ms |
| Close to −60 dB | 13.1 ms | 13.4 ms |

The last decibels are slow because the diode stops conducting. Doseur CV signals bypass the ramp and settle in about 25 µs.

## Meters

Input LEDs show the level before the knob and the mute: green when the channel is on, red when it is muted, dark without signal. Output LEDs are green and turn red for a moment when the bus peaks near 10 V, about 1 dB below clipping. The LED current follows the level, up to about 2 mA.

With a discharged envelope and +5.00 V supply, isolated 100 µs pulses of either polarity at 10.5 V peak pull HOLD down to 0.63 V in the model. At +5.25 V the same pulse misses the threshold. A 100 µs, 11.2 V pulse still triggers at +4.75 V and +5.25 V, all other values nominal. Verify the comparator, Schmitt input and audio loading on the bench.

On a lower row the output LED watches the complete mix, but it sees negative peaks only from its own row. A negative peak from the row above can go unnoticed there. The row above shows its own peaks.

## Headphones

Sheet 9 connects the main bus through 4.7 µF and 56 kΩ to the dual A10k volume knob RV701. Each SOIC-8 [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf#page=4) output drives J703 through 22 Ω. Maximum jack-to-headphone gain is −21.9 dB into 32 Ω and −18.1 dB into 250 Ω, about 7 dB lower than A2.7. The main and send gains are unchanged.

At full volume, an 11.2 V peak square wave on both buses into two 32 Ω loads requires an estimated 29.0 mA per side. With ±12 V rails, typical idle current, 40 °C ambient and TI's 116.1 °C/W reference board, the stereo package estimate is 0.681 W and 119 °C junction, rising to 128 °C with a +20% pot. These estimates assume linear drive. The ±75 mA figure is typical short-circuit current. The continuous ground-short rating covers only one amplifier per package. Check actual stereo heating in the enclosure.

**There is no relay and no limiter. Unplug headphones before switching the rack on or off. Test on 32 Ω and 250 Ω dummy loads before wearing headphones.**

## Doseur CV behaviour

K is the balance knob voltage, 0 to +5 V. BAL takes −5 to +5 V and rests at the centre when nothing is plugged in. VCA takes 0 to +5 V and rests at +5 V. A 2.2 kΩ resistor limits current into a dual Schottky clamp ([Nexperia BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf)). The negative half of an LFO closes the VCA.

The [P2 order](../../production/sets/doseur-cv-set/BOM.csv) uses [125 mW 2.2 kΩ resistors](https://www.digikey.com/en/products/detail/yageo/AC0402FR-7W2K2L/19913155) for the six VCA clamps. The [P1 review](../../docs/reviews/Doseur-P5-P1.md) applies to the older 62.5 mW part. At −12 V and −1% resistance, the upper bound with no diode drop is 144 / 2178 = 66.12 mW. For six +12 V inputs and a 4.75 V supply, the same assumptions give 19.972 mA into +5C. R706 and R707 draw at least 20.013 mA at +1% resistance, before other loads. At 5.25 V and −1% each dissipates 59.24 mW against a nominal 100 mW. Verify temperature, rail voltage and recovery on hardware. These calculations assume a powered board.

The right amplifier uses two 200 kΩ, 0.1% bias resistors from +5C. R123 brings GR (+) to `(2K + BAL + VCC) / 4`. R122 on the feedback side gives `GR = 4 × GR (+) − VCC` before limiting. The supply terms cancel. With a 5 V rail, K at ground and BAL at −5 V, pin 5 now sits at 0 V. The [corner calculation](Checks/operating_points.py) covers 4.75–5.25 V, ±0.1% resistors and 100 mV of assumed output swing loss. The two balance stages stay between −90 mV and VCC + 63 mV, inside the [TLV9064 recommended range](https://www.ti.com/lit/ds/symlink/tlv9064.pdf#page=10). The low end leaves only 10 mV in this calculation. Verify the limiting cases with the actual board and source.

With reference capacitors initialized, [TI’s model](../../modules/doseur-cv/Core/Balance.txt) predicts that sweeping BAL from 0 to −5 V and back at hard left moves CV L by less than 0.01 mV, both with VCA normalled and at 2.5 V. CV R recovers when BAL reaches +5 V. TI's model also predicts a 49 mV baseline on CV L with VCA normalled, equivalent to about 1 dB of attenuation in the ideal mixer. Check the absolute level as well as movement. The [TI macro](https://www.ti.com/product/TLV9064#design-tools-simulation) models four independent amplifiers and cannot predict interference on a shared die. Keep the [breadboard check](#before-layout).

Each channel uses one TLV9064:

- `GL = 10 − 2K − BAL` and `GR = 2K + BAL`, both limited to 0 to +5 V.
- Each side then loses 2 dB per volt below +5 V, for VCA and for GL or GR. Below about 0.7 V, two diode legs take over and close the VCA quickly.

| VCA input | 5 V | 4 V | 2.5 V | 1 V | 0.5 V | 0 V |
|---|---:|---:|---:|---:|---:|---:|
| Gain | 0 dB | −1.7 dB | −4.6 dB | −7.5 dB | −24.9 dB | −98.3 dB |

| Balance knob, clockwise | 50% | 60% | 75% | 90% | 95% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| Left | 0 dB | −1.6 dB | −4.5 dB | −7.5 dB | −21 dB | −98 dB |
| Right | 0 dB | 0 dB | 0 dB | 0 dB | 0 dB | 0 dB |

These figures use the simplified amplifier model in verify.py at 27 °C. Between 10 and 50 °C the gentle part moves by less than 0.1 dB. The steep part moves by several dB, for example −21 to −30 dB at 0.5 V. The last tenth of the knob is steep, so left and right can differ by about 3 dB there.

## Power

Series MOSFETs (SI2307CDS and SI2304DDS) block reversed power. Each rail has a ferrite bead, 47 µF, 10 µF and 100 nF. A local [L78M05](https://www.st.com/resource/en/datasheet/l78m.pdf#page=7) makes +5 V, with a 470 Ω minimum load on the mixer and Send and two parallel 470 Ω loads on CV. Note the −12 V electrolytic: + goes to ground.

## Build up to 12 × 12 stereo

A row can be just Doseur. Doseur CV and every Doseur Send are optional. The full example uses two mixers, eight send modules and two controllers. Each row takes 74 HP with its controller, or 66 HP without it. A to L are stereo destinations in addition to the main pair.

```text
1–6    Doseur CV → Doseur → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   Doseur CV → Doseur → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

The names A, B and C are local to each Doseur Send. Read the complete mixes from the bottom row. The upper outputs and headphones carry only the upper row.

| Cable | From | To | Pins | Count in the full example |
|---|---|---|---:|---:|
| Control | Doseur CV J701 | Doseur J704 beside it | 26 | 2 |
| Row audio | Doseur J705 or previous Doseur Send J702 | Next Doseur Send J701 | 24 | 8 |
| Main | Upper Doseur J707 | Lower Doseur J706 | 6 | 1 |
| Send sums | Upper Doseur Send J704 | Doseur Send J703 below | 14 | 4 |

Use short, keyed, pin-for-pin IDC cables with pin 1 marked. All even pins are ground. Leave unused headers open. Never join two driven outputs. Power off before changing a cable. The 10-pin power headers are Doseur J708, Doseur Send J705 and Doseur CV J702. Check every rail and the key before applying power.

## Before layout

- Confirm the DW9 and PJ366ST footprints against the exact parts: switch direction, jack contacts, pot slots and package size.
- Check every optical centre, LED pair, pot, jack, cable exit and rear header on a physical mockup.
- Lay out one channel and repeat it six times. The shared sheet makes this possible.
- Prototype one channel, one loaded send, one meter and the headphones first. Check offsets, centre balance, the VCA near zero, mute and heat.
- On a Doseur CV breadboard, turn the balance knob fully left and leave VCA unplugged. Sweep BAL from 0 to −5 V, then repeat with 2.5 V on VCA. Measure the baseline first, then verify recovery on return to 0 V and +5 V. The left command (CV L) must not move by more than 5 mV, which is 0.1 dB. Measure U101 pins 2 and 5 near both limits and repeat at the low supply corner.
- Use 0.1% resistors in the audio sums, the gain-control sums and the Doseur CV gain stages.

## Verification

Run the circuit build from this folder to refresh the projects, tables, PDFs and check results.

```sh
python3 ../tools/update_kicad.py
```

It needs KiCad 10, ngspice and pdfunite, and takes about 20 seconds. It replaces the schematics, so it stops if this folder or the P5 schematic has uncommitted changes. To run the standard checks from this folder, use the commands below.

```sh
python3 Checks/verify.py
python3 Checks/operating_points.py
python3 Checks/linked.py
```

- [verify.py](Checks/verify.py) exports fresh netlists. It checks ERC, every signal path, supply pins, footprints, 81 panel sites and 194 cable pins. It calculates the phase margin of every op-amp stage with gain, and simulates the Doseur CV law from the netlist. It checks the op-amp input limits at every point, including hard left with BAL at −5 V.
- [operating_points.py](Checks/operating_points.py) covers levels, currents, mute timing, LEDs, crosstalk and supply current.
- [linked.py](Checks/linked.py) simulates the full 12 × 12 grid: 5,200 gains, crosstalk and ground rejection. Add a folder to the command to keep its netlists and tables.

For the A2.7 comparison, run `python3 ../tools/stress_check.py`. For the additional BAL transient, download the [TI SBOMAG1E ZIP](https://www.ti.com/lit/zip/sbomag1) and run `python3 Checks/balance_extreme.py /path/to/sbomag1e.zip`. This optional test uses ngspice in PSpice compatibility mode on a fresh KiCad netlist of the first channel. The manufacturer model is separate from the standard suite.

The lowest phase margin is 60°. It assumes 60° at unity gain for the OPA1679, a cautious reading of its datasheet plot and not a guaranteed value. The LED drivers are not included, because their feedback passes through a transistor. A separate simulation gave 37° to 49° for them. The models do not predict noise, distortion or layout effects. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR if KiCad is not in its default folder.
