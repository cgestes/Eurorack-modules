# B:MIX A2.4 · Stereo mixer and linked sends

**Schematic ready for 4-layer prototype layout.** See [hardware preparation](../PREPARATION.md) and [1:1 fit study](Checks/fit.svg).

**A2.4 lean, factorized audio-grade revision.** Pure `OPA1679` + `SSI2164` Class AB (`20 kΩ`, ~100 dB 6-channel bus SNR, pin 1 open) + `TLV9064` control with **`C0G` feedback compensation (`10 pF`/`22 pF`/`68 pF`) on every gain stage (`≥ 78°` phase margin)**, single-gang `B10k` channel pots driving `G = 2.00` `TLV9064` CV summers (`100 kΩ / 10 kΩ`), direct `74HC14` clickless mutes (no `TMUX1574` or `LTC2909`) + fast `16 kHz` `B:CV` path, `4.7 kΩ`-isolated meters, differential `20 kΩ`/`47 kΩ` `UP` receivers, simple `Dual A10k -> OPA1688 SOIC-8 -> 22 Ω / 0.5 W` headphones, fixed unity `470 Ω / 0.5 W` outputs, MOSFET polarity protection + ferrite/electrolytic bulk filtering, and a 1-quad-per-channel `B:CV` (`6 × TLV9064`).

[All 35 sheets](B-MIX-A2-schematics.pdf) · [Test results](Checks/results.txt) · [Panel references](Panel-map.csv) · [Header pinout](Connector-pinout.csv) · [Parts review](Parts-review.csv)

| Open in KiCad | Review PDF | Sheets | Parts per module |
|---|---|---:|---:|
| [B:MIX · 10 HP](B-MIX/B-MIX.kicad_pro) | [Stereo mixer](B-MIX/B-MIX.pdf) | 14 | 615 |
| [B:SEND · 14 HP](B-SEND/B-SEND.kicad_pro) | [Stereo sends](B-SEND/B-SEND.pdf) | 11 | 308 |
| [B:CV · 8 HP](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 10 | 190 |

Keep the folders intact. Each project includes a local symbol library, candidate panel footprints and a root sheet with a hierarchy index. Counts include passives, panel parts and headers (46 unique passive/semi BOM lines across all three modules). All footprints are assigned and pad-checked against KiCad 10. Plan roughly **~145 mA on `+12 V`** and **~85 mA on `−12 V`** idle per B:MIX, and **~25 mA on `+12 V`** per B:CV.

## Signal path and meters

On B:MIX sheets 2–7, the left jack feeds the right normal until R is patched. Each side passes through `2.2 kΩ` + `150 pF C0G` RF filter + `4.7 µF / 50 V X7R` (`1206`, `f_c = 0.5 Hz`, `< 2.4%` voltage drop at 20 Hz) into a `68 kΩ / 68 kΩ || 10 pF C0G` inverting `OPA1679` stage (zero common-mode swing, full `±11.4 V` headroom). That feeds `20 kΩ` into a Class AB [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) cell (pin 1 open: ~100 dB 6-channel bus SNR, ~0.125% THD at 10 Vpp) and `20 kΩ || 68 pF C0G` `OPA1679` I/V converter. Each stereo channel packs cleanly into exactly **1× `OPA1679` quad** and **1× `TLV9064` quad**.

Each channel level knob (`RV1–RV6`) is a **single-gang `B10k` pot** (`CW = GND`, `CCW = +5C`, `1 kΩ` wiper shunt to `GND`, `10 kΩ / 100 nF` filter: `-26.4 dB @ 25%`, `-14.4 dB @ 50%`, `-5.3 dB @ 90%`, `0 dB @ 100%`) buffered into a `G = 2.00` (`10 kΩ / 10 kΩ || 68 pF C0G`, `3× 100 kΩ` inputs) [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf) summer alongside the clickless mute ramp and fast external `B:CV` demand. Lowering summer noise gain to `2.00` trims op-amp offset error to `0.026 dB` typ (`0.097 dB` worst case), giving **~0.07 dB typical** L/R tracking with `SSI2164` matching and `0.1%` resistors.

Every input and output meter places **`4.7 kΩ` before each `BAS70WS` detector diode** (`20 kΩ` into `47 nF`, `470 kΩ / 100 kΩ` divider), capping nonlinear transient current drawn from audio op-amps to `< 0.4 mA`. Input presence meters tap `@N1L..@N6R` half-wave directly (no extra phase-inverter ICs); output meters detect full-wave across both main/send polarities. A `470 kΩ` pull-up against `1 kΩ` sets ~10.6 mV idle emitter bias across all eleven level detectors (60.5 mV nominal turn-on after diodes). Peak overload compares `@PK` against `1.667 V` (`20 kΩ / 10 kΩ` -> `9.50 V` at PK, `~9.9 V` on the internal bus, `~1.5 dB` below clip) with `15.3 ms` 50% release and `1 kΩ` red LED drive.

## Unity gain, differential UP links and send loading

B:MIX sheet 9 uses an impedance-balanced `20 kΩ` (0.1%) `OPA1679` **differential receiver** on `MAIN UP`, with `MAIN DOWN` Pin 5 tied directly to upstream `GND`, a **separate `100 Ω` matching resistor at each receiver's `UP_REF` (`−`) leg**, and **matched `10 pF C0G` feedback and `(+)`-to-`GND` capacitors** (ideal simulated design target `< -115 dB` crosstalk and `> 90 dB` CMRR; actual PCB layout sets the measured value). `10 kΩ` summing + `22 pF C0G` feedback and a `10 kΩ / 10 kΩ || 22 pF C0G` polarity inverter feed `470 Ω / 0.5 W` (`1206`, continuous-short safe at `±12.5 V`) fixed unity outputs (no master level pot). B:SEND uses pure `OPA1679` row followers, `47 kΩ` differential `SUM UP` receivers with per-receiver `100 Ω` + `10 pF C0G` matching, `47 kΩ` summing (`10 pF C0G`), `10 kΩ || 22 pF C0G` inverters, and `470 Ω / 0.5 W` outputs.

## Power, clickless mutes and fast B:CV link

Each module uses **MOSFET reverse-polarity protection** (`SI2307CDS` P-FET on `+12 V`, `SI2304DDS` N-FET on `-12 V`, `±20 V` `V_GS`, `< 25 mV` drop), `600 Ω @ 100 MHz` ferrite beads, and damped `47 µF / 25 V` aluminum electrolytic + `10 µF` + `100 nF` bulk filtering (with `-12A` electrolytic oriented `+` to `GND`, `-` to `-12A`), plus a local [L78M05CDT](https://www.st.com/resource/en/datasheet/l78m.pdf#page=7) with `470 Ω` preload (`≥ 10 mA`, `< 60 mW` in 0603).

On B:MIX, `SW1–SW6` (`ON-OFF-(ON)`) use `10 kΩ` pull-up + `1 kΩ / 220 nF` debounce (with `220 nF` tied to `+5C` so muted channels boot straight into `@MUTE = +5C` at `t = 0`: `−49 dB` by 10 ms and `−97 dB` by 50 ms) into `74HC14`. `@MUTE` drives a dedicated **asymmetric clickless slew network** (`150 kΩ` close || `BAS70WS + 6.8 kΩ` open into `100 nF`, buffered by `TLV9064`), giving `3.22 ms` close to `-20 dB` and `1.18 ms` open to `-20 dB` with `0.002 dB` idle bias. External `B:CV` inputs (`CV1L..6R`) bypass the mute filter via a `4.7 kΩ` pulldown + fast `1 kΩ / 10 nF` (`16 kHz`, `~25 µs` step) filter and `100 kΩ` summing resistor (capping any unpowered-module fault current to `52 µA << 10 mA` ESD rating, eliminating `TMUX1574` and `LTC2909`).

| Simulated TEMP event from the control edge | Standalone | B:CV at 0 V |
|---|---:|---:|
| Open to −20 dB | 1.18 ms | 1.17 ms |
| Open to −3 dB | 3.27 ms | 3.24 ms |
| Open to −1 dB | 6.56 ms | 6.50 ms |
| Close to −20 dB | 3.22 ms | 3.28 ms |
| Close to −60 dB | 13.01 ms | 13.31 ms |

## Headphones

Sheet 10 drives the headphone output directly from the non-inverted main bus (`@BUS_L`/`@BUS_R`): `4.7 µF / 50 V X7R` (`1206`, `f_c = 1.8 Hz`) -> `10 kΩ` -> **Dual `A10k` pot** (`RV7`, `100 kΩ` wiper-to-`GND` fail-safe) -> [OPA1688](https://www.ti.com/lit/ds/symlink/opa1688.pdf) unity-gain buffer in standard **`SOIC-8`** (`1=OUTA, 2=−INA, 3=+INA, 4=−12A, 5=+INB, 6=−INB, 7=OUTB, 8=+12A`; `±75 mA` output current) -> **`22 Ω / 0.5 W`** (`1206`) series resistors -> `3.5 mm` TRS jack (`J15`, `100 kΩ` bleed to `GND`). Full-CW gain is **`−11.3 dB` into `32 Ω`** (`31 mW` @ `5 Vpk`, `44 mA pk`) and **`−7.5 dB` into `250 Ω`** (`10 mW` @ `5 Vpk`), and a dead short at `OPA1688`'s `±75 mA` current limit dissipates only `124 mW` in the `22 Ω / 0.5 W` resistor.

**Unplug headphones before powering the rack (no output relay), and test on 32 Ω and 250 Ω dummy loads before wearing headphones.** The design has no limiter.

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

Each pot sets K from `0` to `+5 V`. The `BAL` input is nominally `−5` to `+5 V` with a ground normal. The `VCA` input is nominally `0` to `+5 V` with a `+5 V` normal through `470 Ω`. Every channel uses **one single `TLV9064` quad** (6 ICs total across 6 channels, zero idle sections, with a passive `20 kΩ / 10 kΩ + 1 µF` `@VREF = 1.667 V` reference driving only high-Z CMOS inputs): `PL = clip(K + 0.5·BAL − 2.5)` and `PR = clip(2.5 − K − 0.5·BAL)` (`0` to `−50 dB` hard pan), summed with `5 − VCA` (`DL = clip(5 − VCA + PL)`, `DR = clip(5 − VCA + PR)`, `0` to `−99 dB` textbook exponential VCA at `20 dB/V`). All audio stays on B-MIX.

## Before layout

- Review the reported schematic issues first. Check the provisional DW9 and PJ366ST assignments on B:MIX against the exact parts. Confirm switch direction, TRS contacts, pot slots and package dimensions.
- Check every optical centre, dual emitter, pot, jack, cable exit and rear header in a physical mockup. Coordinates use the upper left viewed from the front.
- Prototype a stereo channel, a loaded send, the meter and the headphone path first. Check offsets, centre balance, VCA tracking near zero, control recovery from saturation, simultaneous mute and thermal margin. Use matched 0.1% ratios in the audio summers, monitor dividers and CV arithmetic.
- Verify keyed power connectors, diode orientation, rail paths, bypass placement and return currents against the repository PCB guidelines.

## Verification

KiCad 10.0.5 exported all 35 sheets. Default ERC reported zero errors and zero warnings for each module. The [original reports](Checks/) list the default ignored categories. See the [recorded results](Checks/results.txt).

From this folder with Python 3, KiCad 10 and ngspice installed, run the following in a POSIX shell. Set KICAD_CLI and KICAD10_FOOTPRINT_DIR for nonstandard installations. The latter enables checks against the installed standard footprints.

```sh
python3 Checks/verify.py
python3 Checks/operating_points.py
checks="$PWD/Checks"
scratch="$(mktemp -d)"
(cd "$scratch" && python3 "$checks/linked.py")
```

- [verify.py](Checks/verify.py) works on temporary copies. It checks ERC, fresh XML netlists, reference and pin sets, part values, assigned footprint pins, supplies, meters, audio and control paths, 81 panel sites and 194 cable pins. The 3,360 ideal B:CV arithmetic checks stop before the cable resistors. Review the baseline separately for intentional edits.
- [operating_points.py](Checks/operating_points.py) runs the three simplified SPICE models (`audio`, `mute`, `peak`) and checks phase margins, power and component limits.
- [linked.py](Checks/linked.py) writes its generated files in the scratch directory. Four patterns, 25 excitations and 52 observations give 5,200 comparisons for the 12 × 12 stereo grid. This model includes cable resistors, receivers and send wiper loads. Its ideal amplifiers cannot predict clipping or stability.
