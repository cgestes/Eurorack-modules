# B:MIX A2.3.2 · Stereo mixer and linked sends

**Schematic ready for 4-layer prototype layout.** See [hardware preparation](../PREPARATION.md) and [1:1 fit study](Checks/fit.svg).

**A2.3.2 audio-grade schematic revision.** Pure `OPA1679` + `SSI2164`/`SSI2162` Class AB (`20 kΩ`, ~100 dB 6-channel bus SNR, `11.5 kΩ DNP` mode footprints) + `TLV9064` control (`±1.6 mV` max offset) with **`C0G` feedback compensation (`10 pF`/`22 pF`) on every gain stage (`≥ 74°` phase margin)**, single-gang `B10k` level pots on `B:MIX` driving the VCA CV directly, fixed unity main/send outputs (`470 Ω / 0.5 W`, no master level pot), `4.7 µF / 50 V X7R` AC coupling, decoupled clickless mutes (`220 kΩ` startup pull-up) + fast `16 kHz` B:CV path, `4.7 kΩ` meter isolation, differential `MAIN UP`/`SUM UP` receivers with per-receiver `100 Ω` + `10 pF C0G` matching, verified Omron `G6K-2F-Y` relay + `OPA1688` WSON-8 DRG (`5.6 kΩ` I/V, `4.7 Ω` out), and MOSFET (`SI2307CDS`/`SI2304DDS`) polarity protection + ferrite/electrolytic bulk filtering.

[All 36 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Sheets | Parts per module |
|---|---|---:|---:|
| [B:MIX · 10 HP](B-MIX/B-MIX.kicad_pro) | [Stereo mixer](B-MIX/B-MIX.pdf) | 15 | 754 |
| [B:SEND · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 308 |
| [B:CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 10 | 332 |

Keep the folders intact. Each project includes a local symbol library, candidate panel footprints and a root sheet with a hierarchy index. Counts include passives (including 4 DNP mode-resistor sites on B:MIX), panel parts and headers. All footprints are assigned and pad-checked against KiCad 10. Plan roughly **~190 mA on `+12 V`** and **~100 mA on `−12 V`** idle per B:MIX, and **~50 mA on `+12 V`** per B:CV.

## Signal path and meters

On B:MIX sheets 2–7, the left jack feeds the right normal until R is patched. Each side passes through `2.2 kΩ` + `150 pF C0G` RF filter + `4.7 µF / 50 V X7R` (`1206`, `f_c = 0.5 Hz`, `< 2.4%` voltage drop at 20 Hz) into a `68 kΩ / 68 kΩ || 10 pF C0G` inverting `OPA1679` stage (zero common-mode swing, full `±11.4 V` headroom). That feeds `20 kΩ` into a Class AB [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) cell (`11.5 kΩ` mode resistor left **DNP** by default: ~100 dB 6-channel bus SNR vs ~89 dB in Class A, with ~0.125% THD at 10 Vpp) and `20 kΩ || 68 pF C0G` `OPA1679` I/V converter. A side-chain `100 kΩ / 100 kΩ || 10 pF C0G` `OPA1679` inverter provides the opposite phase for the pre-level meter without loading the audio path.

Each channel level knob (`RV1–RV6`) is a **single-gang `B10k` pot** (`CW = GND`, `CCW = VSPAN = 3.311 V`, `1 kΩ` wiper shunt to `GND`, `10 kΩ / 100 nF` filter: `-26.2 dB @ 25%`, `-14.3 dB @ 50%`, `-5.3 dB @ 90%`, `0 dB @ 100%`) buffered into a log-domain [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) summer (`23.2 kΩ || 10 pF C0G`; `±0.3 mV` typ / `±1.6 mV` max offset + `SSI2164` `~0.07 dB` typ matching -> **~0.1 dB typical** L/R tracking with 0.1% resistors) alongside the clickless mute ramp and external B:CV attenuation demand.

Every input and output meter places **`4.7 kΩ` before each `BAS70WS` detector diode** (`18 kΩ` into `47 nF`, `470 kΩ / 100 kΩ` divider), capping nonlinear transient current drawn from audio op-amps to `< 0.4 mA`. A `470 kΩ` pull-up against `1 kΩ` sets ~10.6 mV idle emitter bias across all eleven level detectors (60.5 mV nominal turn-on after diodes). Peak overload compares `@PK` against `1.385 V` (`~8.3 V` on the internal bus) with `15.3 ms` 50% release.

## Unity gain, differential UP links and send loading

B:MIX sheet 9 uses an impedance-balanced `22 kΩ` (0.1%) `OPA1679` **differential receiver** on `MAIN UP`, with `MAIN DOWN` Pin 5 tied directly to upstream `GND`, a **separate `100 Ω` matching resistor at each receiver's `UP_REF` (`−`) leg**, and **matched `10 pF C0G` feedback and `(+)`-to-`GND` capacitors** (ideal simulated design target `< -115 dB` crosstalk and `> 90 dB` CMRR; actual PCB layout sets the measured value). `10 kΩ` summing + `22 pF C0G` feedback and a `10 kΩ / 10 kΩ || 22 pF C0G` polarity inverter feed `470 Ω / 0.5 W` (`1206`, continuous-short safe at `±12.5 V`) fixed unity outputs (no master level pot). B:SEND uses pure `OPA1679` row followers, `47 kΩ` differential `SUM UP` receivers with per-receiver `100 Ω` + `10 pF C0G` matching, `47 kΩ` summing (`10 pF C0G`), `10 kΩ || 22 pF C0G` inverters, and `470 Ω / 0.5 W` outputs.

## Power, clickless mutes and fast B:CV link

Each module uses **MOSFET reverse-polarity protection** (`SI2307CDS` P-FET on `+12 V`, `SI2304DDS` N-FET on `-12 V`, `±20 V` `V_GS`, `< 25 mV` drop), `600 Ω @ 100 MHz` ferrite beads, and damped `47 µF / 25 V` aluminum electrolytic + `10 µF` + `100 nF` bulk filtering (with `-12A` electrolytic oriented `+` to `GND`, `-` to `-12A`), plus a local [L78M05CDT](https://www.st.com/resource/en/datasheet/l78m.pdf#page=7) with `910 Ω` 1% preload (≥ 5.17 mA).

On B:MIX, `SW1–SW6` (`ON-OFF-(ON)`) use `10 kΩ` pull-up + `1 kΩ / 220 nF` debounce into `74HC14`. [TMUX1574](https://www.ti.com/lit/ds/symlink/tmux1574.pdf) isolates external `CV1L..6R` (`1.9 kΩ / 2 kΩ` divider, max `2.653 V < 3.6 V` powered-off limit) on poles 1–2 and selects `GND` vs `@VSPAN` on pole 3 (`220 kΩ` mute fail-safe pulls muted channels to `-23.8 dB` at 10 ms and `-74.3 dB` at 50 ms on power-up). Mute switching uses a dedicated **asymmetric clickless slew network** (`150 kΩ` close || `BAS70WS + 6.8 kΩ` open into `100 nF`, buffered by `TLV9064`), giving `3.39 ms` close to `-20 dB` and `1.21 ms` open to `-20 dB` with `0.004 dB` idle bias—while external `B:CV` modulation bypasses the mute filter via a fast `1 kΩ / 10 nF` (`16 kHz`, `~45 µs` step) path.

| Simulated TEMP event from the control edge | Standalone | B:CV at 0 V |
|---|---:|---:|
| Open to −20 dB | 1.22 ms | 1.21 ms |
| Open to −3 dB | 3.85 ms | 3.81 ms |
| Open to −1 dB | 8.22 ms | 8.13 ms |
| Close to −20 dB | 3.39 ms | 3.39 ms |
| Close to −60 dB | 14.01 ms | 14.01 ms |

## Headphones

Sheet 10 shares the buffered `@VSPAN` (`3.311 V`) two-slope control (`1 MΩ` open-wiper mute fail-safe) driving an AC-coupled (`4.7 µF / 50 V X7R`) Class AB [SSI2162](https://www.soundsemiconductor.com/downloads/ssi2162datasheet.pdf) (`22 kΩ` in, `110 Ω + 2.2 nF C0G` comp, `5.6 kΩ || 82 pF C0G` I/V -> `-13.1 dB @ 32 Ω` / `-12.1 dB @ 250 Ω`, keeping 10 Vpk main peaks at `69 mA pk`, below `OPA1688`'s `75 mA` limit). An [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf) in thermally enhanced **`WSON-8-1EP` (DRG)** (verified DRG pinout: `1=+INA, 2=V+, 3=V−, 4=+INB, 5=−INB, 6=OUTB, 7=OUTA, 8=−INA, 9=EP=−12A`) drives `4.7 Ω / 0.25 W` series resistors into an **Omron `G6K-2F-Y`** 5 V gold-contact DPDT relay (verified pinout: `1=K+, 8=K−, 3/6=COM, 4/5=NO, 2/7=NC`; NC contacts ground `PH_L/PH_R` during startup, shutdown, and faults, with `BAT54WS` flyback clamp across the 21 mA coil). The [LTC2909ITS8-5](https://www.analog.com/media/en/technical-documentation/data-sheets/2909fb.pdf) triple rail monitor (`+10.05 V`, `-10.0 V`, `+4.425 V`, 200 ms delay) controls `2N7002` `Q9` (`@DISABLE`).

**Use 32 Ω and 250 Ω dummy loads before connecting headphones.** Measure DC, startup, abrupt rail loss, slow ramps, short interruptions, plug insertion, shorts, maximum level, distortion and driver temperature. The rail monitor cannot sense output DC or guarantee silent switching. The design has no limiter.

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

- Review the reported schematic issues first. Check the provisional DW9, PJ366ST and SSI2162 assignments on B:MIX against the exact parts. Confirm switch direction, TRS contacts, pot slots and package dimensions.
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
