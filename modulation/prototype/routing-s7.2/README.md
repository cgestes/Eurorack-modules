# Rastouille S7.2  /  D1-Compact

**Independent four-layer Core and Panel routing for engineering review. Build and verify the pair together.** The header positions differ from the S7 route. Keep the two board sets separate. The S7, S7.1 and historical S6.1 projects remain in their own folders.

[Simulation bench](review/Rastouille-simulation.html) · [Waveform preview](review/simulation.png) · [Test results and reproduction](simulation/README.md) · [17-sheet schematic PDF](review/Rastouille-S7.2.pdf)

## What changed after S7.1

Each output adds an 82 kΩ / 2.2 nF series feedback branch alongside 180 pF local feedback. The jack feedback resistor is now 4.7 kΩ. The Core was rerouted with eight additional passives. Panel geometry and the S7.1 stack locations remain unchanged.

| 1 V rising step into 50 kΩ | S7.1 overshoot | S7.2 overshoot | S7.1 → S7.2 settling to 1% |
|---|---:|---:|---:|
| 47 nF | 26.15% | 0.56% | 348.5 → 94.5 µs |
| 100 nF | 46.22% | 1.71% | 775.2 → 226.2 µs |

The 132 ngspice sweeps use TI's OPAx197 model. At 1 kHz, the 10 V peak-to-peak sine changes by less than 0.005 dB at 50 kΩ and 10 nF. The 4 kHz, 100 nF full-scale test still shows distortion. Use the stress cases to plan oscilloscope tests. The diode sensitivity study cannot confirm DAC protection without measured current and forward voltage.

The Pico 2 diagnostic now reads the GP0–3 falling-edge latches, so an isolated TRIG pulse can finish between level samples. With a simulated 5 µs pulse at the GPIO the host test improved from 20/125 to 125/125 phase positions. CLK and RST still share the ADC scan. Use pulses at least 0.5 ms high at 3.3–10 V for these two inputs, or route a narrow clock through TRIG 1. Validate minimum widths on the physical assembly.

[Open the offline copper and assembly viewer](review/Rastouille-routing.html) · [Routing overview](review/routing.png) · [Core rear](review/Core-rear.png) · [Panel rear](review/Panel-rear.png)

[Core KiCad project](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel KiCad project](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [BOM](BOM.csv) · [Stack pinout](Stack.csv) · [Pico 2 diagnostic](bench/README.md)

## Layout

The schematic and 16 HP control geometry come from the S7 D1-Compact design. I generated the component placements and trace paths from the netlists, footprints, board outline and fixed control coordinates. The Core carries a horizontal Pico 2, with USB at the edge for bench access. Power enters at the opposite end of the top edge. The converters sit beside the analogue connector. The four feedback paths mirror one another around U11. The Panel keeps the 12 pots, four illuminated keys, encoder and 18 rotated jacks. Ten normal contacts cover CV1–4, TRIG1–4, CLK and RST.

Both 80.38 × 110 mm boards use F.Cu for the front, In1.Cu for ground, In2.Cu for additional routing with a ground fill and B.Cu for rear-side components and local traces. The common Pico footprint retains its all-layer antenna keepout. In1 has a single connected fill on each board. The viewer omits the fills to show the traces. Use the KiCad projects to inspect the actual filled copper.

| Board | Footprints | Track segments | Through vias | Minimum drill edge to SMD pad | DRC / open / parity issues |
|---|---:|---:|---:|---:|---:|
| [Core](Rastouille-Core/Rastouille-Core.kicad_pcb) | 199 | 1,784 | 299 | 0.2163 mm | 0 / 0 / 0 |
| [Panel](Rastouille-Panel/Rastouille-Panel.kicad_pcb) | 171 | 1,768 | 267 | 0.2112 mm | 0 / 0 / 0 |

Measurements use KiCad 10.0.5. Both projects passed ERC and the netlist checks covering 1,158 pins. The board audit confirms all 62 mating contacts on the same coordinates and nets. It checks the via holes against outward-rounded pad polygons on both faces, including same-net pads. All 209 ground vias land in the filled In1 planes. See the [layout audit](review/layout-checks.json), [Core DRC](review/Core-drc.json), [Panel DRC](review/Panel-drc.json) and [schematic audit](review/schematic-checks.txt).

- **Power and ground.** The 0.50 mm trunks narrow to 0.16 mm where necessary. Clearance is 0.15 mm, with 0.60/0.30 mm vias. The longest contiguous narrow section on a supply is 2.38 mm. The power entry, +12A, REG5, VSYS and BOOST all stay at 0.50 mm. With assumed 35 µm copper and 17.2 nΩ·m resistivity, even the full 79.46 mm VSYS copper length at 270 mA gives about 21 mV of resistive loss. This excludes connector, diode, via and return drops. Confirm copper weight and rail margins with the fabricator and prototype. [Widths by rail](review/power-widths.csv)
- **Local current loops.** All 36 audited rail and reference paths stay on one face. C9 and C10 mount on the Core front, directly at U3's through-pins. Each has a 2.3 mm supply path. C21 and C59 serve U14's two supplies independently. The longest audited run is U104 pin 4 to C127 at 5.76 mm around the pot and comparator pad field. Check that node and U10's shared VIO3 bypass under switching load. The [path measurements](review/bypasses.csv) follow routed centre lines to capacitor pads and capacitor ground pads to an In1 via. They do not model inductance or the plane return to the IC.
- **Stack and assembly.** Looking through the panel, J1/J101 centre on (58.6625, 43.00) mm and J2/J102 on (38.4175, 48.00) mm from the PCB upper left. The Panel uses rear sockets and the Core uses front headers. Direct-solder the short LCD harness at J103 by signal name. The header model marks the hole pattern. A mated vertical plug may foul the Core. Dry-fit the LCD, key caps, pots, jack tabs, solder tails, USB plug and rack ribbon before approving the stack. The nominal LCD-to-pot gap is about 0.6 mm. Check flex at the unsupported board edges. The render uses library models and omits some bodies, including U3. Use the Parts view for reference designators.

## S6.1 review disposition

| Item | Disposition in this pair |
|---|---|
| Reverse excursions at the DAC | D12 has its anode at GND and cathode at V15. D13 has its anode at −12A and cathode at GND. Both use [PMEG3030EP](https://assets.nexperia.com/documents/data-sheet/PMEG3030EP.pdf) with pin 1 at the band. Scope the rails at the DAC before accepting the protection. A Schottky's forward voltage depends on current and temperature. |
| U3 and input power | Retained the 15 V converter and SS14 entry to preserve headroom at the 10.8 V low-line target. The proposed MOSFET entry with an 11.3 V minimum would relax that requirement. The [TEC 2 data](https://www.tracopower.com/products/tec2wi.pdf) gives 35 mA typical at no load for the 12 V models. The updated estimate uses that allowance plus 70% assumed incremental conversion efficiency. Budget about 266 mA at 10.8 V on the positive input and 13.6 mA on the negative rail. This is a planning estimate, excluding accessories, startup surges and temperature-dependent clamp leakage. |
| Trigger loss | The two 74HC165s provide dedicated bits. In the revised diagnostic, initial detection and arming require stable inputs. Routing keeps the last confirmed state while debouncing changes. A host test injected a single erroneous plug scan before each of 96 edges. All four outputs received all 96. S6.1's old analogue scanner remains archived. |
| Input range and bias | All six [ADS8688A](https://www.ti.com/lit/ds/symlink/ads8688a.pdf) channels use range code 0, ±10.24 V. Typical predicted offset at a grounded jack is +9.90 mV for this range, +8.80 mV at ±5.12 V and +11.00 mV at 0–10.24 V. The diagnostic applies a nominal correction and uses 2.0 V / 0.8 V clock and reset thresholds. Individual gain and offset calibration for each jack and range still needs measured data and storage. The DAC demonstration alternates 0–10 V and ±5 V outputs independently of input range. |
| Musical controls | The existing five-mode player still needs select-only taps, MODE first in EDIT, pot freeze with pickup during CV assignment and the CONTOUR label. This diagnostic uses keys for test outputs. The shared screen support files do not implement a playable S7.2 instrument. |
| Persistence and timing | No persistent settings or calibration yet. Internal flash would avoid using a 27th GPIO. Validate a RAM-resident save path, including interrupts and both cores, before enabling writes during playback. A 32 kHz diagnostic build is available. The five-mode engine still needs an S7.2 port and physical deadline measurements. |

[Operating-point calculations](review/operating-points.txt) · [Host tests and RP2350 build](review/bench-checks.txt)

## Checks before fabrication release

1. Confirm courtyard and mounting heights on a full-size fit check, including the actual illuminated switch variant, LCD harness and connector separation. Review drill, solder-mask and paste settings with the chosen process.
2. On a current-limited test assembly, characterise power entry and the converter before fitting the DAC. Then scope the actual loaded rails at U10 for startup, shutdown, USB-only and either missing rack rail. Check hot and cold behaviour and LC overshoot. The [DAC81404 absolute maxima](https://www.ti.com/lit/ds/symlink/dac81404.pdf) require AVDD ≥ −0.30 V, AVSS ≤ +0.30 V and AVDD − AVSS ≥ −0.30 V. Require margin on all three.
3. Check noise and settling at ADC_REF, REFCAP, DAC_REF and the op-amp outputs. Probe both sides of each 1 kΩ resistor. The simulated S7.2 driver reaches +14.79 V during a 0–10 V swing into 50 kΩ and 100 nF. Verify the actual OPA4197 and expected patch loads for ringing and stability before qualifying long cables. Measure zero and a reference voltage for every input and selected range. Confirm output headroom into 50 kΩ at low line.
4. Exercise simultaneous clocks, key bounce, cable insertion, display traffic and I²C. The six-channel scan delivers about 5.33 kS/s per channel at a 32 kHz tick. The diagnostic uses dedicated CLK and RST. It does not automatically repurpose CV1–4. Measure worst-case execution time and missed updates across all five modes, including storage operations, against 31.25 µs.

## Reproduce

Run from this directory. The scripts use KiCad 10 with its matching libraries and Python bindings. Override `KICAD_CLI`, `KP` and `KICAD10_FOOTPRINT_DIR` if needed. The default paths target macOS. The full rebuild uses Python 3 and a C++17 compiler and requires a fresh destination. The placement engine uses the KiCad courtyards. The grid router negotiates conflicting connections, reserves critical local bypasses, then merges shared intervals. A failing route aborts the rebuild.

```sh
python3 verify.py
python3 operating_points.py
python3 export_pdf.py
export KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$KP" check_layout.py
"$KP" review_board.py
./rebuild.sh "$(mktemp -d)/S7.2"
```

The PDF export uses pypdf or pdfunite. See the [simulation instructions](simulation/README.md) for the ngspice tests and the [bench instructions](bench/README.md) for the diagnostic build. Use the editable project archive for review only. No Gerber or production upload package is included.
