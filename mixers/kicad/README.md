# B:MIX A2.2 · Stereo mixer and linked sends

**Schematic draft for prototyping.** A fully open channel or send contributes nominal unity gain to the bus. The musician sets headroom with the channel and send knobs. The 10 HP mixer keeps the A2 panel, AC coupling, fixed main output, ON–OFF–(TEMP) switches and separate PHONES level. A2.0 used one eighth gain per local input. Start with levels down when comparing revisions.

[All 36 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Sheets | Parts per module |
|---|---|---:|---:|
| [B:MIX · 10 HP](B-MIX/B-MIX.kicad_pro) | [Stereo mixer](B-MIX/B-MIX.pdf) | 15 | 582 |
| [B:SEND · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 249 |
| [B:CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 10 | 282 |

Keep the folders intact. Each project includes a local symbol library and a root sheet with a hierarchy index. B:MIX also includes a local PhotoMOS footprint. Counts include passives, panel parts and headers. Widths are mechanical targets. No PCB placement, routing or fabrication files are included.

## Signal path and meters

On B:MIX sheet 2, the left jack feeds the right normal until R is patched. Each side is AC coupled. A buffer and inverter supply opposite phases. The dual level pot feeds the negative phase to an [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) cell. The inverting current-to-voltage stage restores polarity. B:CV controls these cells remotely.

Each input window measures the stronger side before level, balance and mute. Two emitters share the same envelope. ON and held TEMP show green. OFF shows red. Silence should be dark in either state. Verify low-level detection, idle glow, colour matching and switch clicks on the prototype.

A 470 kΩ pull-up against 1 kΩ sets the idle emitter voltage to about 10.6 mV at all eleven level detectors. This keeps small positive amplifier offsets from turning the LED on at silence. The nominal added threshold at the envelope capacitor is 60 mV. The input diode drop still applies. The calculation sweeps ±4.5 mV offset from the [MCP6004 electrical table](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP6001-1R-1U-2-4-1-MHz-Low-Power-Op-Amp-DS20001733L.pdf#page=3), 1% resistors and 4.75–5.25 V. Leakage, temperature drift and actual light output require measurement.

The two main windows monitor L and R separately. Each send window monitors both sides of one stereo destination. The existing windows show green level with a brief red warning on large peaks. A [TLV1702](https://www.ti.com/lit/ds/symlink/tlv1702.pdf) compares the rectified signal with a threshold equivalent to 7.895 V after the detector diodes. A 0.30 V drop gives an estimated **8.2 V peak** on the internal bus. The 470 kΩ and 47 nF release reaches half supply in 15.3 ms. Pulse length, diode drop and logic thresholds matter. A brief red flash is possible at power-up.

Check each row independently. An upper bus can clip before reaching a lower row. The warning neither measures distortion nor limits the signal. Calibrate it against measured clipping under load.

## Unity gain and send loading

B:MIX sheet 9 uses 10 kΩ for each channel, UP and feedback, with 22 pF across feedback. B:SEND sheets 5–7 use 47 kΩ throughout each summing stage with 10 pF feedback. A second inverter restores polarity. The model predicts −0.276 dB from input jack to main jack at 1 kHz into 100 kΩ with an ideal 0 dB VCA. The input and output resistances account for most of the loss. The control bias below adds a small further loss.

B:SEND retains 12 row buffers and six UP buffers. Each 10 kΩ wiper now drives a 47 kΩ summing resistor directly. For electrical fraction f the contribution is `f × 47000 / (47000 + 10000 × f × (1 − f))`. The largest nominal relative change is −0.45 dB at electrical midpoint. Full travel still reaches unity. Electrical fraction differs from knob angle on an audio pot.

Removing nine [OPA4991](https://www.ti.com/lit/ds/symlink/opa991.pdf) quads saves about 20.2 mA per rail per B:SEND in typical amplifier idle current alone. The regulator, LED, logic and signal currents still count toward the rack budget. Measure noise, ringing, crosstalk and pot tracking with the higher resistance and all three loads connected to each row driver.

## Power and control link

Each board has its own protected rack supply and local [L78M05CDT](https://www.st.com/resource/en/datasheet/l78m.pdf#page=7). A 910 Ω, 1% preload draws at least 5.17 mA at 4.75 V even with dark LEDs. Allow up to 30.6 mW in that resistor at 5.25 V. Confirm regulator temperature and available rail current with all indicators lit.

B:CV sends twelve nominal 0–5 V commands. Its 100 Ω output resistors plus 1.9 kΩ series and 2 kΩ shunt resistors on B:MIX halve the commands before the [TMUX1574](https://www.ti.com/lit/ds/symlink/tmux1574.pdf) selectors. With a 5.25 V source, +50 mV ground error, 1% source resistor and 0.1% divider parts, the maximum calculated switch input is 2.653 V. The specified powered-off signal limit is 3.6 V. The boards require a common ground. Verify both power orders with all commands high, including leakage, ground offsets and any rise on the unpowered rail.

ON and TEMP select the divided commands. OFF selects a local half-supply reference. When the supervisor disables the selectors, a weak 2.2 MΩ pull biases each control toward mute. A 43 kΩ and 33 nF filter feeds a gain of 1.332 for about 3.33 V at mute. The no-cable default is near unity. Modelled residual attenuation is 0.092 dB standalone and 0.046 dB with B:CV commanding 0 V.

| Simulated TEMP event from the control edge | Standalone | B:CV at 0 V |
|---|---:|---:|
| Open to −20 dB | 2.41 ms | 2.35 ms |
| Open to −3 dB | 5.27 ms | 5.13 ms |
| Open to −1 dB | 6.99 ms | 6.77 ms |
| Close to −20 dB | 0.31 ms | 0.31 ms |

These estimates use a 3 Ω switch, ideal amplifiers and a 33 mV/dB gain law. Test simultaneous switching, bounce, actual mute depth and feedthrough with the real gain cells.

## Headphones

Sheet 10 uses a shared B10k pot and two-slope control for the [SSI2162](https://www.soundsemiconductor.com/downloads/ssi2162datasheet.pdf) pair. A 1 MΩ pull takes an open wiper toward mute. Simulated attenuation relative to full clockwise is 28.1 dB at one quarter, 18.7 dB halfway and 9.4 dB at three quarters. The [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf) drivers retain 33 Ω per side.

Sheet 11 places normally open [AQW212S](https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqw212s) contacts between the drivers and TRS jack. The [LTC2909ITS8-5](https://www.analog.com/media/en/technical-documentation/data-sheets/2909fb.pdf) monitors both protected audio rails and the +5 V control supply. SEL is intentionally open and TMR grounded. Nominal thresholds are +10.05 V, −10.0 V and +4.425 V. A [BAT54WS](https://www.vishay.com/docs/86465/bat54ws.pdf) clamps the negative sense node if −12 V arrives first. After all three rails have been valid for nominally 200 ms, Q9 pulls DISABLE low to enable the selectors and the two series relay LEDs. Losing a monitored rail removes drive without the startup delay. Fault detection and contact release still take time.

**Use 32 Ω and 250 Ω dummy loads before connecting headphones.** Measure DC, startup, abrupt rail loss, slow ramps, short interruptions, plug insertion, shorts, maximum level, distortion and driver temperature. The rail monitor cannot sense output DC or guarantee silent switching. The design has no limiter. Verify the [relay land pattern, page 6](https://www.elpro.org/gb/index.php?controller=attachment&id_attachment=25260#page=6) against the exact ordered package.

## Build up to 12 × 12 stereo

A row can be just B-MIX. B-CV and every B-SEND are optional. The full example uses two mixers, eight send modules and two controllers. Each row occupies 74 HP with its controller, or 66 HP without it. A through L are stereo destinations in addition to the main pair.

```text
1–6    B:CV → B:MIX → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   B:CV → B:MIX → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

All four B-SEND boards in a row use the same schematic. The panel names A, B and C are local to each board. Read the complete mixes from the bottom. The upper main, phones and send outputs monitor just the upper row. Every new row adds its own six local terms at the chosen channel and send gains and carries the incoming sum at nominal unity. The 100 Ω and 1 MΩ link terminations give a small additional attenuation per hop. The horizontal path contains only local, post-level, post-balance, post-mute audio.

| Cable | Source | Destination | Pins | Count in full example |
|---|---|---|---:|---:|
| Control | B-CV J13 | Adjacent B-MIX J16 | 26 | 2 |
| Row audio | B-MIX J17 or previous B-SEND J8 | Next B-SEND J7 | 24 | 8 |
| Main | Upper B-MIX J19 | Lower B-MIX J18 | 6 | 1 |
| Send sums | Upper B-SEND J10 | B-SEND J9 immediately below | 14 | 4 |

Use short, keyed, straight-through IDC cables with pin 1 marked. All even signal-header pins return to ground. The final pair on the control, main and send-sum headers is also ground. Leave unused inputs and final outputs open. Power off before changing the harness. Never join two driven outputs. The independent 10-pin power headers are B-MIX J20, B-SEND J11 and B-CV J14. Only B-CV leaves the negative supply pins unused. Confirm every rail and key orientation before applying power.

## B-CV behaviour

Each pot sets K from 0 to 5 V. The BAL input is nominally −5 to +5 V with a ground normal. The VCA input is nominally 0 to 5 V with a 5 V normal through 470 Ω. Centred balance and VCA at 5 V request nominal unity. Clockwise rotation or positive BAL attenuates the left side. The two-slope network gives a steeper fade near silence. Higher output command voltage means more attenuation. There are nine amplifier sections per row, one shared midpoint buffer and one parked section in 14 quad packages. All audio stays on B-MIX.

## Before layout

- Choose footprints for SW1–SW6, J15 and U32 on B:MIX. Confirm the momentary direction, TRS pinout and exact SSI2162 package. All assigned footprints are provisional.
- Check every optical centre, dual emitter, pot, jack, cable exit and rear header in a physical mockup. Coordinates use the upper left viewed from the front.
- Prototype a stereo channel, a loaded send, the meter and the headphone path first. Check offsets, centre balance, VCA tracking near zero, control recovery from saturation, simultaneous mute and thermal margin. Use matched 0.1% ratios in the audio summers, monitor dividers and CV arithmetic.
- Verify keyed power connectors, diode orientation, rail paths, bypass placement and return currents against the repository PCB guidelines.

## Verification

KiCad 10.0.5 exported all 36 sheets. Default ERC reported zero errors and zero warnings for each module. The [original reports](Checks/) list the default ignored categories. See the [recorded results](Checks/results.txt).

From this folder with Python 3, KiCad 10 and ngspice installed, run the following in a POSIX shell. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR for nonstandard installations. The latter enables checks against the installed standard footprints.

```sh
python3 Checks/verify.py
python3 Checks/operating_points.py
checks="$PWD/Checks"
scratch="$(mktemp -d)"
(cd "$scratch" && python3 "$checks/linked.py")
```

- [verify.py](Checks/verify.py) works on temporary copies. It checks ERC, fresh XML netlists, reference and pin sets, part values, assigned footprint pins, supplies, meters, audio and control paths, 81 panel sites and 194 cable pins. The 3,360 ideal B:CV arithmetic checks stop before the cable resistors. Review the baseline separately for intentional edits.
- [operating_points.py](Checks/operating_points.py) runs the four simplified SPICE models and checks power and component limits. The 54 sequencing cases exercise an ideal timer truth table. They omit real supply waveforms, contact lag and audio transients.
- [linked.py](Checks/linked.py) writes its generated files in the scratch directory. Four patterns, 25 excitations and 52 observations give 5,200 comparisons for the 12 × 12 stereo grid. This model includes cable resistors, receivers and send wiper loads. Its ideal amplifiers cannot predict clipping or stability.
