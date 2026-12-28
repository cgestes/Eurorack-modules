# Rastouille J · Joystick study

**[S7.8 Core and Controls + J1.2](../../production/sets/rastouille-with-j-set/eco/README.md)** · [Pico 2 firmware](../rastouille/firmware/eco/README.md). Use these three revisions together. S7.8 Controls expects the 2 MΩ pull-ups on J1.2. Earlier X and J boards can report false plug states. The older build guides below describe the S7.5 family.

**[PCBA upload sets for the host and joystick](../../production/README.md)** · [68 Ω Core and assembly notes](hardware/README.md)

**[Bare-board prototype uploads](../../JLCPCB.md)** · [Joystick PCB](../../production/boards/rastouille-j/bare) · [12 HP faceplate](../../production/faceplates/rastouille-j)

[Play J in the rack](https://cgestes.github.io/Eurorack-modules/#rastouille-j) · [Play the offline prototype](../../prototypes/Rastouille-J.html) · [Preview](Rastouille-J.png) · [S7.5 hardware](../rastouille/hardware/README.md)

**[J1.0 routed hardware](hardware/README.md)** · [A4 fit sheet and wiring](hardware/review/Rastouille-J-build.pdf) · [KiCad projects](hardware/) · [STEP fit model](hardware/review/Rastouille-J1-fit.step)

**Use J in place of X on J6** for the simplest electronics. Keep CV5 and CV6. Use the joystick cap for Hold. A pressure pad can take the fourth wire instead. The routed cap build uses a [68 Ω Core feed](#one-proposed-core-value-change) with the 10 kΩ stick. The original J4 option is available for comparison.

The standalone study is silent and includes the fit sheet. The rack version drives the browser modulator through its existing MOD inputs. Press **Power** in the drum mix to hear it with Doseur. J1.0 has a panel and a routed PCB. The [Pico 2 looper](hardware/looper/README.md) is a dedicated application for the J6 cap build. Physical validation is still open.

## Play it

Choose **J6 · Replace X** or **J4 · Keep X**. Try **Play example** and press **Hold** to catch a position. Drag the stick or plot and rotate the mix with **Q / E**. With the optional pad, use **P** for pressure. Use **Record loop** to capture up to 128 seconds of movement. Tap again to play it back. Switch mappings during playback to see how the same movement drives different channels.

Choose **Free** or **1–64 bars** of 4/4 within the 128-second limit. In the powered rack open **LOOP** to select the internal clock or CLK in at one pulse per quarter. Try recording XY first, then overdub just the twist. Hold freezes the playhead. Live offset adds your movement without overwriting the take. Try reverse or ping-pong and speeds from ¼× to 4×. The 12 slots use local browser storage and stay out of rack share links.

| Control | Vector | Direct |
| --- | --- | --- |
| X / Y | Steer between 1 upper left, 2 upper right, 3 lower left and 4 lower right | Bipolar modulation on channels 1 and 2 |
| Twist | Rotate the mix up to 90° in either direction | Bipolar modulation on channel 3 |
| Optional pressure pad | Set total depth from 50% to 100% | Independent 0–100% on channel 4 |
| Without the pad | Total depth stays at 100% | Channel 4 follows the distance from centre |
| Hold | Freeze or release the gesture | Same |
| MAP / LOOP | Change mapping / record, play, stop | Same |

The white dot tracks the stick. The gold ring shows where the mix lands. Vector rotates the circular input, maps full travel to the square perimeter and uses bilinear weights. At centre, each channel gets a quarter of the total depth. At a corner, one gets all of it. The percentages describe modulation amounts, independent of the output voltage range. The sliders stay put for mouse testing. Arrow keys, Q/E and P spring back when released unless held. Changing the connection or pad option resets the loop.

## Recommended build · passive J on J6

Replace the four X potentiometers with the joystick and a fourth control. Put both X jacks and their six resistors on the J panel. This uses the same straight 14-way JST SH cable and the existing Pico control scan. **Choose J or X with power off.** J4 stays available for Bela. No local ADC, MCU, power header, I²C driver or data cable in addition to J6 is needed.

| [Core J6](../rastouille/hardware/Harness.csv) | Proposed J connections |
| --- | --- |
| 1 · REF3 | Common high side of the three joystick tracks and MOD4 divider |
| 2, 3, 4 · MOD1–3 | X, Y, twist wipers in order |
| 5 · MOD4 | Cap switch **or** pressure divider |
| 6, 10, 12, 14 · GND | Low ends, returns and sleeves |
| 7, 9 · XD5, XD6 | Each jack normal via 390 kΩ, with a 1.2 MΩ pull-up per sense node to pin 8 |
| 8 · BIAS_X | Jack detection pull-ups only |
| 11, 13 · CV5, CV6 | Each jack tip via 2.21 kΩ 0.1% |

Copy the [switched sockets](../rastouille/hardware/generate.py#L1030-L1053) unchanged. The host still provides separate insertion detection, 16-bit ADC paths and hardware trigger capture. This retains both jacks even with the pad installed. The four physical MOD knobs go away. The visual demo shows jack fit only.

**The simplest build uses the cap.** Fit a single normally open switch in the MOD4 branch. For independent pressure, fit a force sensor there instead and leave the switch disconnected. This avoids multiplexing button codes with a pressure reading. The options below are alternative hardware builds.

```text
REF3 ── 22 kΩ ── cap switch or FSR ──┬── MOD4
                                    └── 47 kΩ ── GND
```

[Panel R169 and C132](../rastouille/hardware/generate.py#L979-L986) already supply 4.7 MΩ and 100 nF to ground. A closed switch gives about 2.04 V. Nominal RC time constants are 1.49 ms on press and 4.65 ms on release. Use hysteresis, debounce and an initial release before accepting a Hold press. For the pad, measure the usable range with its load spreader installed and calibrate the response curve.

The [bench scan](../rastouille/hardware/bench/main.cpp#L142-L182) samples each MOD wiper once per millisecond through U102. The dedicated J1 looper reads the cap and provides centre and endpoint calibration with a dead zone for spring return. A future combined firmware could offer manual **Off / X / J-cap / J-pressure** selection. There is no dedicated identity pin.

### One proposed Core value change

The [JH-D400X-R4](https://core-electronics.com.au/attachments/localcontent/XMS_D400X-R4_409_47110494766.pdf#page=3) has three 10 kΩ tracks. They draw about 0.90 mA at 3 V, compared with about 0.12 mA for four 100 kΩ knobs. At low supply the [existing R1](../rastouille/hardware/generate.py#L299-L314) can leave too little current for U2 to regulate. **Evaluate 68 Ω, 1%, in place of 330 Ω on the Core.** This uses the existing 0603 footprint. The original S7.5 project and BOM still specify 330 Ω. The [J1.0 Core variant](hardware/host-68R/Core-BOM.csv) specifies 68 Ω.

| Core R1 | Accessory | Calculated U2 current budget |
| --- | --- | --- |
| 330 Ω | J | −0.892 to 2.773 mA |
| 68 Ω | J | 0.460 to 8.470 mA |
| 68 Ω | X | 1.399 to 9.159 mA |
| 68 Ω | None | 1.553 to 9.257 mA |

Negative budget means the circuit cannot sustain the target reference under that load. The [TI LM4040A30I](https://www.ti.com/lit/ds/symlink/lm4040.pdf#page=12) needs up to 82 µA minimum over temperature and has a 15 mA recommended maximum. The [Pico 2 reference feed](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf#page=15) is included in parallel with R1.

[Reproduce the DC bounds](check_j6.py) with `python3 check_j6.py`. The model sweeps 3.15–3.45 V, REF3 at 3 V ±33 mV, 201 Ω ±5% for the Pico path, 150–250 µA ADC load, ±20% panel pots, ±13% joystick pots including a drift allowance, and 1% external resistors. This deliberately widens the room-temperature assumptions in the [X model](../rastouille/hardware/test_x.py). The voltage and load ranges are design assumptions. The result covers steady current only.

Before committing, measure REF3 on startup, at minimum supply and during rapid stick and button moves. Check reference ripple and noise on adjacent controls, switch reliability at low current, peak current and temperature with no expander, and CV5/CV6 detection and pulse capture while the LCD runs. Confirm the voltage and noise margin with the actual Pico. The revised Core and passive panel still need bench testing.

## Components and references

The [JH-D400X-R4](https://core-electronics.com.au/3-axis-joystick-with-button.html) has three 10 kΩ potentiometers and a momentary cap switch. A [Doepfer A-174-4](https://doepfer.de/a1744.htm) is a useful reference for the twist and quadrants. [Planar 2](https://intellijel.com/shop/eurorack/planar-2/) is a reference for recording a gesture.

For four independent continuous values, use an [Interlink FSR 402](https://www.interlinkelectronics.com/products/fsr-model-402) below the stick with a load spreader, divider and calibrated response curve. This may need a second hand. A pressure-sensitive cap would allow one-handed pressure at the cost of a new grip and wiring that must tolerate twist and tilt. The stock button only reports open or closed.

## Alternative · active J on J4 alongside X

Use this separate board design only if keeping X or using the cap and pressure pad together is important. Switching boards in the demo compares two hardware options. Never connect a J6 circuit to J4.

- **Core J4** carries buffered I²C0. [The pin map](../rastouille/hardware/generate.py#L407-L438) gives 1 switched 3.3 V via JP1, 2 GND, 3 SDA and 4 SCL. X stays on **Core J6**. No spare Pico pins, main ADC channels or new front-panel CV jacks are required. J4 is also the proposed Gliss / Trill port. Simultaneous use would need a pass-through and bus qualification.
- **Local conversion** could use one [TI TLA2528](https://www.ti.com/product/TLA2528). Assign AIN0–3 to X, Y, twist and optional pressure, GPIO4–6 to cap, MAP and LOOP, and GPIO7 to a status LED driver. The 12-bit conversion is local to hand controls. The 16-bit signal paths are unchanged.
- **Power and bus** need checking before connection. JP1 defaults open. Verify supply headroom including the LED, divider, converter and pull-ups. The three pots alone take about 1 mA at 3.3 V. Use a single suitable pair of pull-ups on the external segment, checking JP2 / JP3 and cable rise time. Connect with power off.
- **Firmware** currently [probes for a device](../rastouille/hardware/bench/main.cpp#L57-L86). Add a dedicated reader with centre and endpoint calibration, deadband, button debounce, smoothing and a timeout that fades the assigned amounts to neutral. Aim for 250–500 updates per second independently of LCD redraws. Measure latency and missed 32 kHz ticks with X and the display active before relying on that rate.

## Panel test

**12 HP** is the selected panel width. Keep 16 HP for comparison during the physical fit check. Use **Print 1:1** at actual size to compare with **12 HP**. Measure the 50 mm line. Place the paper between patched modules and check full tilt with fingers around the grip. Test the actual unit before cutting a panel.

The [mechanical drawing on page 2](https://core-electronics.com.au/attachments/localcontent/XMS_D400X-R4_409_47110494766.pdf#page=2) shows a Ø35 mm grip, a Ø41 mm opening, four Ø2.5 mm holes on a 32.5 mm square and a 49.6 mm rear span. The pot projects to one side. Assuming a centred 40.4 mm core, that side reaches about 29.4 mm from the axis, leaving only 0.9 mm on a 60.6 mm panel before wiring. Confirm this offset on the part. Check the 33.5 mm base dimension plus wiring and the tall handle against the case lid. The ±21 mm grip travel in the drawing assumes a 50 mm arm and 25° of tilt. It is an estimate.

## Reproduce the preview

Run `node check.cjs --preview` here with `playwright-core` on the Node module path. Set `CHROME_PATH` when Chrome is outside the standard macOS location. The check runs offline, exercises both connections, the controls and loop, and verifies viewport widths and print dimensions in CSS. Run `node check-looper.cjs` for accelerated transport and storage checks. Run `node check-realtime.cjs` in Chrome for a full 128-second recording, save and reload. These tests do not measure a printer or hardware.
