# Rastouille X · S7.4

**An optional 4 HP strip for the 16 HP four-channel module.** Four MOD knobs and two 16-bit CV inputs use the remaining input channels. Both jacks detect insertion independently, including a patch at 0 V. This is the six-control version. There are no AUX jacks or extra outputs.

[Play Split chord](../Rastouille-X.html) · [Print the 4 HP fit sheet](review/X-fit.pdf) · [Read the 21-sheet schematic](review/Rastouille-S7.4.pdf) · [Inspect all three boards](review/Rastouille-routing.html)

![Rastouille with optional X](review/front.png)

**Use the S7.4 Core and Panel together.** S7.3 grounds the spare inputs and has no X connector. X is passive and uses a single rear cable, with no separate rack power lead. The base module can operate without X. This is an editable engineering study. No hardware has been built or measured. The [Pico 2 diagnostic](bench/README.md) exercises the inputs, display and converters. Musical performance with X is implemented in the browser.

## Play it

Open **X · Split chord**, press Listen and move CV5. MOD 1 and 2 start at +50%, MOD 3 and 4 at −50%. Click the CV6 jack while its source is at 0 V. Only channels 1 and 2 now follow CV5. Move CV6 to control the second pair. Click CV6 again to restore the single source.

| Inserted cables | Auto on MOD 1–2 | Auto on MOD 3–4 |
|---|---|---|
| Neither | Silent | Silent |
| CV5 | CV5 | CV5 |
| CV6 | CV6 | CV6 |
| Both | CV5 | CV6 |

The browser gives each knob an independent source override. Choose CV5 or CV6 to keep a fixed assignment. An empty fixed input contributes zero. Choose +1 V to make the knob a manual ±1 V offset. Each knob scales its source from −100% to +100%. Double-click for zero. The [portable voice code](../voice.h) adds that contribution to the channel's existing input before processing. In CV mode this feeds the sample and hold, slew and quantizer. Other modes apply the existing destination and depth to the sum. The player runs at 8 kHz with ideal ±5 V outputs. Contact changes in the browser are immediate.

## Boards and connections

[Core](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [X](Rastouille-X/Rastouille-X.kicad_pro) · [X faceplate](Rastouille-X-Face/Rastouille-X-Face.kicad_pcb) · [Parts list](BOM.csv) · [Stack](Stack.csv) · [Cable](Harness.csv)

- J5 to J104 is a new 2 × 4 internal stack connection. Use a matched height with J1/J101 and J2/J102. The X control board plugs into **Core J6** via X J201. J4 remains the buffered I²C port. Power down before connecting the rear cable.
- Use two JST SH 14-position housings, with a short, straight, pin-for-pin cable. Check every position for continuity and shorts before fitting. Keep the high-impedance leads away from switching regulators, display and clock wiring. J6 carries REF3, four wipers, limited detector bias, two sense nodes, two filtered-path inputs and ground returns. The connector mounting tabs are grounded locally.
- U102 Y4–7 scan MOD 1–4 at 1 kHz each via the second Pico ADC bus. The Panel holds each wiper down through 4.7 MΩ with a local 100 nF reservoir. Four extra B100k pots draw about 120 µA from REF3, plus at most 2.6 µA from the returns. The estimated maximum wiper nonlinearity is 0.314% of travel. Check physical midpoint and endpoints before using the knobs for tuned intervals.
- J202 and J203 go through 2.21 kΩ on X, then a 2.2 MΩ return and 2.2 nF capacitor on the Core. U16, an [ADA4096-2ARMZ](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf), isolates each high-impedance input from a second 2.21 kΩ and 22 nF filter at U9. The nominal DC load at the jack is 2.20221 MΩ. The first divider is included in the diagnostic conversion. Calibrate at the jack with a known source before assessing pitch accuracy.
- On the [ADS8688A](https://www.ti.com/lit/ds/symlink/ads8688a.pdf), zero-based AIN6P and AIN7P are pins 12 and 14. They use board nets AIN7 and AIN8. CLK and RST retain AIN4P and AIN5P. Eight conversions per scan at the same 32 kHz tick budget give **4 kS/s per input** instead of 5.33 kS/s. Output writes still target 32 kHz. Bench timing, alias rejection and tracking remain to be tested.
- The switched normals feed XD5 and XD6 through 390 kΩ each. X supplies the 1.2 MΩ pull-ups via R76. The Panel supplies 3.3 MΩ pull-downs, clamps and 1 nF filtering. With X absent, both sense nodes stay low. Inserting a plug opens the normal, raising the sense voltage above the nominal 2.12 V threshold of [U105C/D](https://www.ti.com/lit/ds/symlink/tlv7044.pdf). The active-low outputs use U107 bits 0 and 1. The firmware accepts a change after 15 matching 1 ms scans. Always ignore the biased tip of an empty jack. There is no separate hardware bit to distinguish X absent from both sockets empty.

## Verification and limits

| Board | Footprints | Through vias | Minimum hole edge to SMD pad | DRC / open / parity issues |
|---|---:|---:|---:|---:|
| Core | 216 | 341 | 0.2142 mm | 0 / 0 / 0 |
| Panel | 188 | 299 | 0.2103 mm | 0 / 0 / 0 |
| X | 13 | 15 | 0.2163 mm | 0 / 0 / 0 |

[ERC and netlists](review/erc.txt) · [Board hashes and clearance](review/layout-checks.json) · [Bypass paths](review/bypasses.csv) · [Power widths](review/power-widths.csv) · [Detector model](review/x-tests.txt) · [Diagnostic tests](review/bench-checks.txt) · [Player tests](review/player-tests.txt)

KiCad 10.0.5 checked all three four-layer boards and the separate fit faceplate. There are 1,316 logical pins across the three netlists. Independent checks match 70 board-to-board contacts by net and position and 14 harness pins by number and net. The [viewer](review/Rastouille-routing.html) traces nets such as XD5 across projects. Select Parts and Rear for the mirrored component layout.

The model sweeps 4,096 corners per state. It assumes 3.15–3.45 V logic, ±100 nA total sense leakage, ±30 nA buffer bias, up to 10 mV shared feed drop and ±10 mV comparator offset allowance. The smallest modeled margins are 152.5 mV plugged, 181.5 mV empty and 1.67 V with X absent. These are assumption-dependent margins. The ngspice model uses ideal switched contacts, a lumped 100 pF cable and simplified clamps. At +10 V the nominal detector release fell from 31.40 ms with 15 nF ahead of U16 to 5.56 ms with 2.2 nF, before debounce. Contact overlap, cable noise, leakage versus temperature and full ADC dynamics are outside that transient model.

## Checks before fabrication release

1. Print [X-fit.pdf](review/X-fit.pdf) at 100% and check both rulers. The [trial apertures](review/axes.csv) use the saved X footprint axes. The 19.42 × 110 mm PCB sits 0.30 mm inboard and 9.25 mm down on the 20.02 × 128.50 mm face. Control pitch is 19 mm for the knobs and 17 mm for the jacks. Dry-fit nuts, washers, actual shafts and cable boots. Verify the 7.5 mm rail column, main LCD gap, three header heights, harness bend radius, case depth and access with adjoining modules.
2. Check part availability, package drawings and ratings against the purchased parts. Inspect the 3.3 MΩ nodes for flux leakage. Review the longer bypass routes to U9.5, U10.16 and U104.4. Validate the reference with all knobs turned, ground offsets across the harness and interference while exercising the display.
3. On a current-limited bench, validate power sequencing, including loss of either rail, D12/D13 clamp voltages and DAC reset before enabling any outputs. Check unloaded and loaded power, ripple, clipping and output faults. The earlier supply estimates need a physical update including U16 and X.
4. Use the [diagnostic procedure](bench/README.md) to check open, grounded, active and absent cases. Measure release after both voltage extremes, rapid re-patching, missed ticks and clock capture. Assess pitch against a metered source and compare CV5/6 to CV1–4 over frequency and temperature. The two filter networks differ. Saved calibration and the full Pico performance engine are still pending.

## Reproduce

From this directory, set KP to KiCad 10's Python with pcbnew. The rebuild script defaults to the macOS KiCad path and accepts KICAD_CLI, KP and KICAD10_FOOTPRINT_DIR overrides. The ADC and presence models run locally with Python 3 and ngspice. See the [Pico build steps](bench/README.md#build-and-test).

```sh
export KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 verify.py
"$KP" check_layout.py
"$KP" review_board.py
python3 test_x.py
node check_viewer.cjs
# For a full CAD rebuild, choose a fresh destination.
./rebuild.sh "$(mktemp -d)/s74"
```

The archive includes the offline player and sources in the player directory. Run python3 build_preview.py there with a WebAssembly-capable clang++ on PATH. The two browser tests use Node, playwright-core and installed Chrome. Set CHROME to override the browser path for the player.
