# Rastouille S7.5 · Dual CV and trigger inputs

For the cost-reduced [S7.8 Core and Controls](review/eco/README.md), use **S7.8 firmware** and **J1.2**. Earlier X and J plug detectors have different dividers. This S7.5 guide uses a different converter and startup sequence.

**[Try 100 µs pulses](review/Rastouille-capture.html)** · [23-sheet schematic](review/Rastouille-S7.5.pdf) · [Follow the copper](review/Rastouille-routing.html) · [Pico 2 diagnostic](bench/README.md) · [Print the X fit sheet](review/X-fit.pdf)

Rastouille has **ten trigger-capable inputs in 16 HP**. The passive 4 HP X adds two more. All eight analogue jacks now feed both the 16-bit ADC and a hardware gate detector with edge memory. The four dedicated TRIG sockets retain their independent GPIO receivers. All twelve sockets detect insertion separately, including a patch at 0 V.

| Socket | Analogue input | Rising edge | Plug detection |
|---|---|---|---|
| TRIG 1–4 | — | NPN receiver and GP0–3 falling-edge flags | TN contact |
| CV1–4 | U9 AIN0–3, nominal 2.2 MΩ | U17 → U19, U20 | TN contact |
| CLK, RST | U9 AIN4–5, nominal 220 kΩ | U18 → U21 | TN contact |
| X CV5, CV6 | U9 AIN6–7, nominal 2.202 MΩ | U18 → U22 | TN contact |

**Pair S7.5 Core with S7.5.1 Controls.** The new Controls accept the low-profile orange keys and use the same stack as S7.5. Fit R1 = 68 Ω on Core for J. The 14-pin X cable and passive X circuit are unchanged from S7.4. No rear signal buses, extra processors or new front controls are needed. This is a routed engineering prototype. Electrical performance and real-time operation remain unmeasured.

[![Simulated pulse timing and the diagnostic LCD](review/capture.png)](review/Rastouille-capture.html)

## Capture circuit

The [O_C T4.1 design](https://github.com/PaulStoffregen/O_C_T41#external-trigger) shares the first four analogue sockets with dedicated trigger comparators. Its [annotated schematic](https://github.com/PaulStoffregen/O_C_T41/blob/main/pictures/ext_trigger_schematic_default.png) shows the parallel signal paths. The target here is the short end of the range supported by the [ER-101](https://docs.orthogonaldevices.com/images/er-101-user-manual-f2.09.pdf#page=28) and [Ladik U-090](https://ladik.ladik.eu/?page_id=2857).

The earlier 4 kS/s scan left 250 µs between observations. On S7.4 a 3.3 V, 100 µs pulse from 1 kΩ peaked near 1.77 V on the passive timing path. A faster scan alone would still miss it at a 2 V threshold. See sheets 5–6 and 10–12 for the revised circuit.

- A 2.21 kΩ / 2.2 nF input filter feeds an overvoltage-protected [ADA4096-4](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf) follower. U16 is now a quad to include CLK and RST. The new comparator network loads the buffer output, preserving the pitch input impedance. Only the precision branch passes through the second 2.21 kΩ / 22 nF filter into U9. Recheck alias rejection and calibrate at the jack.
- Two [TLV9034PWR](https://www.ti.com/lit/ds/symlink/tlv9034.pdf) push-pull comparators use the **PW14** pinout. Each non-inverting input sees 100 kΩ from the buffer, 20 kΩ each to 3V3 and ground, and 274 kΩ of positive feedback. R333/R334 set FAST_REF near 1.630 V. The ideal buffer thresholds are 2.024 V rising and 0.820 V falling at 3.3 V. The divider and feedback resistors use 0.1% tolerance.
- U19–22 are [74AHC74PW](https://assets.nexperia.com/documents/data-sheet/74AHC_AHCT74.pdf) flip-flops wired to toggle on each rising edge. U23 samples their states. U24 samples gate levels independently. A parity change counts once, including a pulse entirely between reads. An initial low establishes the baseline after patching. **Two rises between reads cancel.** The circuit does not count arbitrary pulse rates or recover exact timestamps.
- Four [74HCS165](https://assets.nexperia.com/documents/data-sheet/74HCS165.pdf) shift registers share a strobe and clock. Schmitt inputs tolerate slow settling of the panel pull-ups. The Pico reads the first two bytes at 32 kHz and the two panel bytes at 1 kHz. Panel U108 holds POT_S0 while GP20 shifts data. GP7 now reads Core U23, which explains why old diagnostics are incompatible. All 26 exposed Pico GPIO assignments remain occupied.
- In the routing viewer, search **BUF5**, **GATE6**, **PAR6**, then **CAP_DATA** to trace X CV5. Search **XD5** to follow the independent insertion detector. GATE and PAR suffixes follow the zero-based ADC index.

## What the simulation establishes

[Reproduce the model](test_capture.py) · [Replay through firmware](bench/phase.cpp) · [Results](review/trigger-tests.txt) · [Browser checks](review/capture-tests.txt)

The model counted **135,000 of 135,000 rising edges** in 45,000 cases. Three pulses were each 100 µs high with 100 µs gaps. The study covers all eight jacks, 125 arrival phases per 31.25 µs read, source resistances of 0, 1 and 2 kΩ, and swings of 0–3.3, 0–5, 0–9, 0–10 and −5 to +5 V. It reuses 135 ngspice traces across electrically equivalent inputs. Simulated input-to-comparator rise delay was 5.28–35.99 µs. A subsequent snapshot, processing and output update add latency.

The DC check spans 1,024 combinations of divider tolerances, a 3.15–3.45 V rail, ±3 mV effective offset allowance and up to 100 mV output headroom loss. The dynamic cases use nominal resistors with 100 pF extra input capacitance. The two stress cases use ±3 mV offset, 3.15 or 3.45 V, a 5% larger first capacitor and 0.2 V/µs slew versus nominal 0.4 V/µs. These are behavioural models. Real edge skew, metastability, logic loading, output current limiting, supply sequencing, noise and missed ticks still require measurements. The browser replays the nominal traces and runs the actual routing and LCD code in WebAssembly. The mV display approximates the sampled ADC pin with ideal conversion. The cursor freezes a diagnostic snapshot independent of the physical LCD refresh interval.

## Existing five-mode player

[Play Split chord](../../../prototypes/Rastouille-X.html). The optional X keeps its four MOD knobs and both CV sockets. This eight-kilohertz player demonstrates modulation and the quantizer. The separate pulse preview above demonstrates the S7.5 input electronics. The [Pico 2 performance and meter images](performance/README.md) are separate from the bench diagnostic.

![Rastouille with optional X](review/front.png)

Move CV5 on **X · Split chord**. MOD 1 and 2 start at +50%, MOD 3 and 4 at −50%. Click the CV6 jack while its source is at 0 V. Only channels 1 and 2 now follow CV5. Move CV6 to control the second pair. Click CV6 again to restore the single source.

| Inserted cables | Auto on MOD 1–2 | Auto on MOD 3–4 |
|---|---|---|
| Neither | Silent | Silent |
| CV5 | CV5 | CV5 |
| CV6 | CV6 | CV6 |
| Both | CV5 | CV6 |

The browser gives each knob an independent source override. Choose CV5 or CV6 to keep a fixed assignment. An empty fixed input contributes zero. Choose +1 V to make the knob a manual ±1 V offset. Each knob scales its source from −100% to +100%. Double-click for zero. The [portable voice code](../src/voice.h) adds that contribution to the channel's existing input before processing. In CV mode this feeds the sample and hold, slew and quantizer. Other modes apply the existing destination and depth to the sum. The player runs at 8 kHz with ideal ±5 V outputs. Contact changes in the browser are immediate.

## Boards and connections

[Core](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [X](../../rastouille-x/hardware/Rastouille-X/Rastouille-X.kicad_pro) · [X faceplate](../../rastouille-x/hardware/Rastouille-X-Face/Rastouille-X-Face.kicad_pcb) · [Parts list](BOM.csv) · [Stack](Stack.csv) · [Cable](Harness.csv)

- J5 to J104 is a new 2 × 4 internal stack connection. Use a matched height with J1/J101 and J2/J102. The X control board plugs into **Core J6** via X J201. J4 remains the buffered I²C port. Power down before connecting the rear cable.
- Use two JST SH 14-position housings, with a short, straight, pin-for-pin cable. Check every position for continuity and shorts before fitting. Keep the high-impedance leads away from switching regulators, display and clock wiring. J6 carries REF3, four wipers, limited detector bias, two sense nodes, two filtered-path inputs and ground returns. The connector mounting tabs are grounded locally.
- U102 Y4–7 scan MOD 1–4 at 1 kHz each via the second Pico ADC bus. The Panel holds each wiper down through 4.7 MΩ with a local 100 nF reservoir. Four extra B100k pots draw about 120 µA from REF3, plus at most 2.6 µA from the returns. The estimated maximum wiper nonlinearity is 0.314% of travel. Check physical midpoint and endpoints before using the knobs for tuned intervals.
- J202 and J203 go through 2.21 kΩ on X, then a 2.2 MΩ return and 2.2 nF capacitor on the Core. U16, an [ADA4096-4ARUZ](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf), isolates each high-impedance input from a second 2.21 kΩ and 22 nF filter at U9. The nominal DC load at the jack is 2.20221 MΩ. The first divider is included in the diagnostic conversion. Calibrate at the jack with a known source before assessing pitch accuracy.
- On the [ADS8688A](https://www.ti.com/lit/ds/symlink/ads8688a.pdf), zero-based AIN6P and AIN7P are pins 12 and 14. They use board nets AIN7 and AIN8. CLK and RST retain AIN4P and AIN5P. Eight conversions per scan at the same 32 kHz tick budget give **4 kS/s per input** instead of 5.33 kS/s. Output writes still target 32 kHz. Bench timing, alias rejection and tracking remain to be tested.
- The switched normals feed XD5 and XD6 through 390 kΩ each. X supplies the 1.2 MΩ pull-ups via R76. The Panel supplies 3.3 MΩ pull-downs, clamps and 1 nF filtering. With X absent, both sense nodes stay low. Inserting a plug opens the normal, raising the sense voltage above the nominal 2.12 V threshold of [U105C/D](https://www.ti.com/lit/ds/symlink/tlv7044.pdf). The active-low outputs use U107 bits 0 and 1. The firmware accepts a change after 15 matching 1 ms scans. Always ignore the biased tip of an empty jack. There is no separate hardware bit to distinguish X absent from both sockets empty.

## Verification and limits

| Board | Footprints | Through vias | Minimum hole edge to SMD pad | DRC / open / parity issues |
|---|---:|---:|---:|---:|
| Core | 268 | 488 | 0.2142 mm | 0 / 0 / 0 |
| Panel | 190 | 334 | 0.2103 mm | 0 / 0 / 0 |
| X | 13 | 15 | 0.2163 mm | 0 / 0 / 0 |

[ERC and netlists](review/erc.txt) · [Board hashes and clearance](review/layout-checks.json) · [Bypass paths](review/bypasses.csv) · [Power widths](review/power-widths.csv) · [Detector model](review/x-tests.txt) · [Diagnostic tests](review/bench-checks.txt) · [Player tests](review/player-tests.txt)

KiCad 10.0.5 checked all three four-layer boards and the separate fit faceplate. There are 1,542 logical pins across the three netlists. Independent checks match 70 board-to-board contacts by net and position and 14 harness pins by number and net. The [viewer](review/Rastouille-routing.html) traces nets such as XD5 across projects. Select Parts and Rear for the mirrored component layout.

The X presence model sweeps 4,096 corners per state. It assumes 3.15–3.45 V logic, ±100 nA total sense leakage, ±30 nA buffer bias, up to 10 mV shared feed drop and ±10 mV comparator offset allowance. The smallest modeled margins are 152.5 mV plugged, 178.0 mV empty and 1.67 V with X absent. These are assumption-dependent margins. The ngspice model uses ideal switched contacts, a lumped 100 pF cable and simplified clamps. At +10 V the nominal detector release fell from 31.40 ms with 15 nF ahead of U16 to 5.56 ms with 2.2 nF, before debounce. Contact overlap, cable noise, leakage versus temperature and full ADC dynamics are outside that transient model.

## 16 HP fit plate

The [mechanical trial plate](Rastouille-Face/Rastouille-Face.kicad_pro) follows the [saved control axes](review/Face-axes.csv) on the S7.5.1 Panel PCB. The card sits 0.30 mm inboard and 9.25 mm below the upper edge. The EC11E footprint rotates the local shaft offset to +2.5, −7.5 mm. The assumed LCD window is 35.08 × 19.96 mm at (40.49, 20.75) mm, using the Mini aperture. The four Ø6.40 mm key holes clear nominal Ø5.50 mm [Thonk low-profile LED actuators](https://www.thonk.co.uk/shop/low-profile-led-buttons/). Align the two round reliefs above each button and its LED anode on the right. Check the actual display carrier, cable, key travel and shaft heights. [Preview the face](review/Face.png).

Run `python3 control_plate.py` from the hardware folder in the source checkout to rebuild the plate. It uses the shared [boardkit](../../../../tools/boardkit/README.md) lettering, DIN fonts, KiCad Python in `KP` and the J Python requirements.

## Checks before fabrication release

1. Print [X-fit.pdf](review/X-fit.pdf) at 100% and check both rulers. The [trial apertures](review/axes.csv) use the saved X footprint axes. The 19.42 × 110 mm PCB sits 0.30 mm inboard and 9.25 mm down on the 20.02 × 128.50 mm face. Control pitch is 19 mm for the knobs and 17 mm for the jacks. Dry-fit nuts, washers, actual shafts and cable boots. Verify the 7.5 mm rail column, main LCD gap, three header heights, harness bend radius, case depth and access with adjoining modules.
2. Check part availability, package drawings and ratings against the purchased parts. Inspect the 3.3 MΩ nodes for flux leakage. Review the longer bypass routes to U9.5, U10.16 and U104.4. Validate the reference with all knobs turned, ground offsets across the harness and interference while exercising the display.
3. On a current-limited bench, validate power sequencing, including loss of either rail, D12/D13 clamp voltages and DAC reset before enabling any outputs. Check unloaded and loaded power, ripple, clipping and output faults. Recheck the power budget including U16–24, U108, the faster shift clock and X.
4. Use the [diagnostic procedure](bench/README.md) to check open, grounded, active and absent cases. Measure release after both voltage extremes, rapid re-patching, missed ticks and clock capture. Assess pitch against a metered source and compare CV5/6 to CV1–4 over frequency and temperature. The first resistor and return order differs on X. Use the [meter and per-unit trim workflow](performance/README.md) before judging the five-mode image. The 1% R77/R78 divider model contributes at most 15.73 ppm of gain variation for a fixed 1 kΩ source. This excludes source resistance changes and converter errors.

## Reproduce

From this directory, set KP to KiCad 10's Python with pcbnew. The rebuild script defaults to the macOS KiCad path and accepts KICAD_CLI, KP and KICAD10_FOOTPRINT_DIR overrides. The ADC and presence models run locally with Python 3 and ngspice. See the [Pico build steps](bench/README.md#build-and-test).

```sh
export KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 verify.py
"$KP" check_layout.py
"$KP" review_board.py
python3 check_release.py
python3 test_x.py
python3 test_capture.py
# Use a clang++ with wasm32 support for this command.
python3 build_bench.py
node check_capture.cjs
node check_viewer.cjs
# For a full CAD rebuild, choose a fresh destination.
./rebuild.sh "$(mktemp -d)/s75"
```

The player sources are in [../src](../src). Run `python3 src/build_preview.py` from the module folder with a WebAssembly-capable clang++ on PATH. The two browser tests use Node, playwright-core and installed Chrome. Set CHROME to override the browser path for the player.
