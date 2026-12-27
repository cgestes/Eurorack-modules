# Tapage M2.0 · 10 HP clock and trigger

**JLCPCB prototype uploads** · [Electronics](../../../production/sets/tapage-set) · [BOM](../../../production/sets/tapage-set/Tapage-M2-BOM.csv) · [CPL](../../../production/sets/tapage-set/Tapage-M2-CPL.csv) · [Front plate](../../../production/faceplates/tapage) · [Settings and open checks](../../../production/README.md)

Upload the two ZIPs separately. The editable KiCad archives are for source review only.

**Routed prototype.** [Engine](Engine/Engine.kicad_pro) and [Face](Face/Face.kicad_pro) are separate KiCad 10 projects. Keep both in this folder with the shared libraries. [Read the six sheets](../output/pdf/Tapage-M2.pdf) or open the [interactive panel](../../../prototypes/Tapage.html). The [board review](../output/pdf/Tapage-M2-Boards.pdf) covers placement and the copper on each layer. [Panel](Panel/Panel.kicad_pcb) is the separate mechanical PCB. [Pico 2 bench firmware](../firmware/README.md) tests the TFT only. Hardware timing, expander firmware, mechanical qualification and vendor approval remain open.

| Design file | Use |
| --- | --- |
| [BOM](BOM.csv) · [JLC snapshot](jlc.json) | Selected components and purchasing links. LCD1 and CAP1 are separate mechanical purchases. |
| [Fit drawing](Fit.svg) · [Centres](Centres.csv) | Front projection of the two boards and the panel. Coordinates refer to nominal centres, not footprint origins. |
| [GPIO](GPIO.csv) · [Stack](Stack.csv) · [LCD](LCD.csv) | Controller pin budget, board interconnects and flex orientation |
| [EXP-26](EXP-26.csv) | J2 connector contract, reserved from the first revision |
| [Readiness](CHECKLIST.md) · [Engine ERC](checks/Engine.rpt) · [Face ERC](checks/Face.rpt) | Review at each change and again before release |

## Expander contract

[**Nocturne N1**](../../nocturne/hardware/README.md) is the routed 8 HP expander for rear header J2. N1 leaves the redundant ground returns on its own J1 pins 5 and 14 open. All pins on Tapage J2 retain their original assignments.

One short, straight, keyed 2×13 IDC cable, 2.54 mm pitch, target length up to 100 mm. Pin 1 and its stripe are ground. Mark **EXP-26 / stripe GND** on both ends. The 26-way body distinguishes it from the 10-way rack supply. Disconnect power before changing the ribbon. One follower, powered only from the master. No hot plug, backfeed or raw jack signals.

| J2 pins | Function | At the follower |
| --- | --- | --- |
| 1–12 | Odd GND, even X0 through X5 | Six 5 V logic outputs from U3 Q2–Q7. Each has 1 kΩ series resistance. Feed high-impedance buffer inputs. |
| 13, 14 | +5 V, GND | Reserve 50 mA for follower logic and drivers |
| 15–20 | GP0 through GP5, each via 100 Ω | Six 3.3 V bidirectional lanes. Default to inputs with defined idle states. |
| 21, 22 | GND, +3V3 | Reserve 25 mA on Pico 3V3 |
| 23, 24, 25, 26 | GP26/ADC0, GND, GP27/ADC1, GP28/ADC2 | Three 0–3.3 V buffered analogue inputs via 1 kΩ, also usable digitally |

Nocturne uses GP0–5 for clock, reset, run, tap, −1 and +1 respectively. GP26–28 receive tempo, length and ramp CV. X0–X5 drive clocks G–L through local buffers. All sixteen outputs share one latch edge. Select expander mode explicitly before enabling inputs. The connector has no presence pin.

The power figures are simultaneous design budgets, with no electronic current limiter at J2. The 100 Ω and 1 kΩ parts provide series damping or isolation only. External inputs need level conversion, clamps, negative-voltage protection and defined idle states on the expander. Scope edges at the receiver and check ADC settling after channel changes. Keep X bits low when unused. The six other unused latch bits are on the front lighting chain and have no connector.

## Engine · power, startup and timing

- **J1** is [Würth 61201021621](https://www.we-online.com/components/products/datasheet/61201021621.pdf). Pins 1 and 2 face the −12 V stripe and are isolated. Pins 3–8 are ground. Pins 9–10 feed SS14 D1, then [RECOM R-78E5.0-0.5](https://recom-power.com/en/products/switching-regulators/switching-regulators-sip/rec-p-R-78E5.0-0.5.html). D1 blocks a reversed rack ribbon. D2 isolates the local +5 V rail from the Pico VSYS and USB path. The **1 −12V** mark sits beyond the connector. Confirm visibility with the actual cable.
- **A1** is the [Raspberry Pi Pico 2 with headers SC1632](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf) with factory headers soldered into the rear board. It provides the reference clock, flash, regulator and USB loader. Keep BOOTSEL, USB and SWD reachable with the module out of the case. VSYS accepts 1.8–5.5 V. Leave VBUS, RUN, 3V3_EN and ADC_VREF pads open. Tie AGND to the continuous ground. Select non-wireless Pico 2 with RP2350 A4 silicon.
- **Budget** on +5 V for a prototype is 150 mA at VSYS including the 3V3 loads, 20 mA for backlight, 35 mA for lamps, 25 mA for logic, 30 mA for ten loaded outputs and 50 mA for J2. That totals 310 mA against a nominal 500 mA converter. At 12 V in and an assumed 85% overall efficiency this is about 152 mA from the rack. On 3V3 reserve 10 mA for LCD logic, 10 mA for the 165, bias and controls, plus 25 mA at J2. Those 45 mA are included in VSYS. These are allowances. Measure startup, thermal rise, ripple and current at full load before printing a rating.
- **Bypass placement** follows the current loop. C1/C2 go at U1.1, C3/C4 at U1.3, C5 at A1.39, C6 at A1.36, C7/C8 at U2/U3.16, C9/C10 at J2.13/22. On Face place C101/C102 at J102.4/J101.8, C103/C104 at J103.2/3, and C108–111 at U101–104.16 respectively. Check the effective bulk capacitances under bias. The [saved board audit](checks/layout.json) measures the nearest ground via to each capacitor. Probe supply transients at the device while it switches.
- **Blanking** defaults to disabled outputs. R7 (2.2 kΩ) holds ARM low and R6 pulls the five active-low enable pins up. Q1 is an NPN open collector. A high GP17 pulls the enable line low. R30–39 and R56–61 hold the jack and expansion drivers low during blanking. Software must preload and latch both complete zero images before asserting ARM. Clear the images and blank on faults. During USB service, GP24 senses VBUS. Keep ARM low from reset whenever USB is present, and require a fresh rack-only boot after service. This is a firmware rule. USB alone energizes VSYS and the 3V3 domain. Check phantom power, brownout, shutdown and enable glitches with a scope.
- **Timing** uses GP14–16 for serial data, shift clock and latch. Reserve PIO/DMA or a hardware timer for the gate schedule. At 4 MHz a 16-bit transfer takes 4 µs. Shift U3 then U2, MSB first, ahead of the event. One rising latch edge updates every jack and X output. U2 Q0–7 = A B C D E F RUN RESET. U3 Q0–7 = BAR PTN X0 X1 X2 X3 X4 X5. Plan 2 ms trigger widths, separate falling edges and a sustained RUN. Measure coincident reset and clock behaviour on real receivers. The [browser transport](../README.md#timing-contract) is the musical reference.

U2–3 and U102–104 are [Nexperia 74AHCT595PW,118](https://assets.nexperia.com/documents/data-sheet/74AHC_AHCT595.pdf) at 5 V. Their TTL-compatible 2 V minimum high threshold accepts 3.3 V logic. Preserve the AHCT suffix. Only the 3.3 V [74HC165PW,118](https://assets.nexperia.com/documents/data-sheet/74HC_HCT165.pdf) returns data to the Pico. Tie every unused serial input to its stated idle level. Leave spare outputs open.

### Output levels and faults

Ten outputs use two series [C4410](https://jlcpcb.com/partdetail/C4410) resistors each. These are 1 kΩ, 1%, 250 mW, 1206. The 2 kΩ total limits accidental load current for the latch. A nominal 5 V source gives 4.90 V into 100 kΩ or 4.17 V into 10 kΩ before driver drop. Verify the receiving threshold on buffered mults and low-impedance inputs. Do not combine outputs.

- Assuming a +5.25 V ceiling, both parts at 990 Ω give 2.65 mA into a ground short, under 7.0 mW per resistor. Eight simultaneous shorts on U2 draw about 21.2 mA plus internal current and bias.
- An opposing −12 V source gives 17.25 V across the pair in the ideal driver model, about 8.71 mA and 75.2 mW per element. That exceeds the 8 mA drive test condition. The resistor margin does **not** establish driver survival. Check pin clamps, rail injection, multiple faults, unpowered patching and recovery on sacrificial samples before connecting valuable gear. No jack TVS is fitted per project convention.
- Use 125 mW as the continuous design ceiling for each jack resistor, further limited by the [family derating curve](https://datasheet.lcsc.com/lcsc/2206010145_UNI-ROYAL-Uniroyal-Elec-1206W4F1000T5E_C17901.pdf#page=5) above 70 °C. Confirm part-specific curves, ambient and pad temperatures before release.

## Face · display, controls and fit

[EastRising ER-TFT018-3](https://www.buydisplay.com/download/manual/ER-TFT018-3_Datasheet.pdf#page=6), no touch, 1.8-inch ST7735S, 160 × 128 landscape. The 42.50 × 33 × 2.15 mm module spans x 5.49–47.99 and y 10.145–43.145 mm. Its 35.04 × 28.03 mm image starts 2.24 and 2.49 mm from the two reference edges. This places the active centre at (25.25, 26.65). The flex exit has 2.51 mm nominal clearance to the panel edge and 2.01 mm to the PCB edge. Check tolerance, edge shading and viewing angle with the bezel fitted.

**Build a flex mock-up first.** The 24 mm tail exits right. Its exposed contacts are on the reverse side before folding. Bring it behind the raised display onto the front PCB with contacts up. J103 is the [Hirose FH12A-12S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0696-4-55), top contact, 0.5 mm pitch, 0.3 mm tail. Target centre (32.50, 19.395) is provisional. The mouth faces right, with pad 1 at the bottom. Viewed from the front, flex contact 1 is at the top, hence flex n maps to J103 pad 13 − n. [LCD.csv](LCD.csv) lists every contact. Confirm ground on pads 1, 5, 8 and 12, anode at 4 and VCC at 2 and 3 with a sample **before power**. Confirm the insert depth, radius, lever clearance, permitted fold zones and display orientation before fixing the connector location.

The display uses 3.3 V logic per the 2.5–3.7 V operating range on p. 8. R101 supplies the parallel LEDs from 5 V through 150 Ω. Expect about 13 mA at 3 V forward voltage, below the panel's typical 30 mA operating point. Check brightness in the rack. With a shorted backlight, 5.25 V and −1% give 35.4 mA and 186 mW in the 250 mW resistor. Verify thermal derating. Use GP6/7 for SPI0, GP8–10 for D/C, chip select and reset. The 100 Ω source resistors start at the Pico. Start at 4 MHz, measure ringing at J103 and update changed regions. A full RGB565 frame costs 40,960 bytes or 82 ms at that speed.

| Part | Fit and assembly check |
| --- | --- |
| [Thonk low-profile LED switch](https://www.thonk.co.uk/shop/low-profile-led-buttons/) × 8 | Yellow, Ø5.5 actuator on a 7.5 mm body. Allow all three reliefs. At 14 mm overall and an assumed 10 mm PCB gap plus 1.6 mm panel, nominal projection is 2.4 mm. Meter the 1–4 diagonal and confirm pad 5 is L1 (+), 6 is L2 (−) against the [bottom view](https://www.thonk.co.uk/wp-content/uploads/2021/12/LowProfileButton.pdf) and a loose sample. |
| [Bourns PEC12R-3220F-S0024](https://www.bourns.com/docs/product-datasheets/pec12r.pdf#page=3) | Axial pins, 24 detents and pulses, 20 mm D-shaft with push. Verify supplier quantity. Bourns discourages hand soldering. Plan a qualified wave process for SW109 with the adjacent parts protected. |
| [Thonk white 1900h](https://www.thonk.co.uk/shop/white-no-line/) | Ø12 base, 16 mm high, line-free 6 mm D fitting. The M9 bushing reaches about 11.6 mm above the PCB. Plan clearance around it without relying on nut engagement. Try a Ø9.5 coupon and check shaft grip, push travel and panel support. |
| [PJ301M-12](https://www.thonk.co.uk/shop/thonkiconn/) × 10 | Use the project footprint with sleeve toward the top rail. Tip T goes to the output, S to ground and TN floats. Dry-fit the full staggered jack block and check the nuts. |
| Everlight 19-217/Y5C-AP1Q2/6T × 10 | Amber 0603, pad 1 cathode, long axis vertical to clear the sleeve tabs. Test Ø1.5 windows with opaque light wells and short clear guides across the gap. Verify bleed and legibility from the mixer. |

GP11–13 read quadrature and push. Each contact has a 10 kΩ pull-up, then 1 kΩ and 10 nF to ground. Use Schmitt inputs and a full quadrature transition table. Confirm direction and push debounce. The controller polls all eight active-low keys together. Pulse GP21 low then high, sample GP20 before the next rising edge and read D7 to D0 on the first eight clocks. D0–D7 order is BEAT, BAR, PTN, RAMP, PLAY, OUT, MINUS, PLUS. Shift the 24 lamp bits on GP19 with GP18 clock, then strobe GP22. Send U104, U103, U102 in that order, MSB first. U102 bits follow the keys, U103 follows U2 and U104 Q0/Q1 indicate BAR/PTN. Zero the remaining six. Stretch lamp indications in software independently of the pulses. The 2.2 kΩ resistors give approximately 1.36 mA at 2 V forward voltage.

## Mechanical stack and purchasing

Both electronics boards measure 49.5 × 110 mm, centred at y = 64.25 on a 50.5 × 128.5 mm front plate. [Fit.svg](Fit.svg) shows the whole assembly from the front. The actual Engine layout is viewed from the rear. The design reserves a 10 mm nominal gap between Face and the 1.6 mm panel underside. Raise the glass roughly 7.3 mm above Face with an insulated cradle, leaving roughly 0.55 mm to the panel. Validate support against switch force, FPC access and pressure on the LCD. The plate, cradle, light guides, retaining hardware and ribbons require a physical sample and are outside the component BOM.

- Fit [TSW-116-07-G-S](https://www.samtec.com/products/tsw-116-07-g-s) to the back of Face, mating with [SSW-116-01-G-S](https://www.samtec.com/products/ssw-116-01-g-s) on Engine. Both 1×16 strips have pin 1 uppermost at y = 42.80, x = 13.15 and 37.35. Pitch is 2.54 mm. Allow about 11 mm mated separation. Check engagement, tails and under-glass insulation with real strips. These two connectors support the stack.
- Rear J1 and [J2](https://www.we-online.com/components/products/datasheet/61202621621.pdf) reserve 20.36 and 40.68 mm respectively, long axes horizontal. The ribbon exits need a trial fit. Allow 1.6 + 10 + 1.6 + 11 + 1.6 = 25.8 mm from panel front to rear PCB surface. A 20 mm provisional allowance for rear parts and cable gives about 46 mm overall. Check inserted USB, SWD and both mated ribbons against the case. TP1–TP8 run down the right edge in the rear view at 4.4 mm pitch. Test probe access with both cables installed.
- The Economic assembly panel puts Engine on the left and Face on the right, with both F.Cu sides facing the placement machine. Fit small parts by single-sided reflow. Use 0402 resistors except the jack pairs and backlight. Use 0603 and 1210 capacitors for selected higher values. Qualify the through-hole process for SW109 before fitting hand parts, glass and knob.
- [BOM.csv](BOM.csv) counts 174 items per pair including display and knob, excluding 8 test pads. JLC places 76 Engine and 69 Face parts across 17 codes. The 2026-12-24 [snapshot](jlc.json) records catalogue fields, not allocations or a quote. Initial price is the raw catalogue field. Do not add overseas and presale inventory. [C554707](https://jlcpcb.com/partdetail/C554707) had 145 presellable, five per pair. Refresh stock, Preferred eligibility, substitutions, orientation and assembly fees before ordering. Check the exact encoder suffix, actuator colour and non-JLC availability separately.

The local libraries contain the project PJ301M12, [Thonk's relief footprint](https://www.thonk.co.uk/wp-content/uploads/2025/10/THONK-SW-LP-LED-KICAD.zip) with matching nonplated hole shapes, and modifications to [KiCad 10 library footprints](https://gitlab.com/kicad/libraries/kicad-footprints) under [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/). The PEC12R variant uses 4.1 × 2.0 plated slots. The two IDC variants use the specified 1.1 mm holes. FH12A uses the common [FH12 top/bottom land pattern, pp. 6 and 10](https://datasheet.octopart.com/FH12-8S-0.5SH%2855%29-HIROSE-ELECTRIC-datasheet-178267793.pdf#page=10). Removed mismatched 3D models. Check fit with the ordered parts.

## Routed boards

- The component sides face out. Stack headers are the only parts fitted from the inward faces. Both PCBs use F.Cu and B.Cu for signals, In1.Cu for ground and In2.Cu for routing with a ground fill. The common KiCad Pico footprint preserves its antenna keepout on all four layers even though the selected Pico 2 has no radio. Keep the two boards and libraries together.
- Track minimum 0.16 mm, clearance 0.15 mm, via 0.60 / 0.30 mm. RAW12, VIN and VSYS use 0.50 mm. The 5 V and 3.3 V tracks narrow locally to 0.16 mm. Check actual stack-up, current, local rail drop and clock edges before release. The board plots show the common component-side view. Use the annotated placement sheet to find references. Small part references are hidden on the actual silkscreen.
- [Engine DRC](checks/Engine.drc), [Face DRC](checks/Face.drc), [Panel DRC](checks/Panel.drc) and the [layout audit](checks/layout.json) cover the saved prototype. The audit records SHA-256 hashes, rail lengths by width, all 32 stack positions and net names, ground via density and conservative clearance to SMD pads, including same-net pads. Ground via centres lie within 1.025 mm of all capacitor ground pad centres. This is a geometric check. The actual return paths need inspection under load.
- [Front plate render](../Panel-M2.png) shows white silk and exposed gold on a black 1.6 mm PCB. The 36 × 29 mm opening with 0.8 mm radii is centred at (25.25, 26.65). The larger WINDOW in Centres.csv is the outside bezel envelope. Provisional cuts include four 5 × 3.25 rail slots, eight Ø6.1 buttons, Ø9.5 encoder, ten Ø6.4 jacks and ten Ø1.5 indicator holes. Test the small display margins at the viewing angle. The cradle, light guides, washer sizes and actual control heights are unresolved.

## Reproduction and prototype sequence

Use KiCad 10 and its standard footprint libraries, Python 3, Poppler, uv and KiCad's pcbnew Python. On other installations set KICAD_CLI, KICAD_PYTHON and KICAD10_FOOTPRINT_DIR. Run these checks from this folder. They read the saved designs and refresh the evidence and PDFs.

```sh
./check.sh
./boards.sh
```

The first script runs ERC, exports XML and a six-page schematic PDF, and checks pins, net names, no-connects, footprint pads and BOM. The second runs native DRC with schematic parity on both assemblies, checks the front plate and compares the exported Excellon holes and slots against the control centres. It also examines the saved PCB files directly and generates the A3 review. The PCB files remain editable in KiCad. See the [interactive checks](../README.md#reproduce) for browser tests.

**Regeneration overwrites design files.** Use a working copy with no manual edits to preserve. To regenerate from source, run these steps in order. The panel generator needs the same fonts as [panel_art.py](../panel_art.py). Board generation uses the installed KiCad libraries and a C++17 compiler. The route generator emits a fresh PCB with new object IDs. Inspect any differences and repeat the checks.

```sh
set -eu
python3 generate.py
python3 fit.py
./check.sh
uv run panel.py
app=/Applications/KiCad/KiCad.app/Contents
k=${KICAD_CLI:-$app/MacOS/kicad-cli}
kp=${KICAD_PYTHON:-$app/Frameworks/Python.framework/Versions/Current/bin/python3}
export FP=${KICAD10_FOOTPRINT_DIR:-$app/SharedSupport/footprints}
export T=$(mktemp -d)
c++ -O3 -std=c++17 route.cpp -o "$T/route"
for b in Engine Face; do
    "$kp" layout.py "$b" blank
    "$T/route" 3 65 "$T/$b.final" 49.5 < "$T/$b.pads"
    "$kp" layout.py "$b" reuse
    "$k" pcb drc --refill-zones --save-board --schematic-parity --severity-all --exit-code-violations -o "checks/$b.drc" "$b/$b.kicad_pcb"
done
./boards.sh
```

## Prototype sequence

1. Make a full-size fit coupon including the LCD, flex, one key, encoder and both jack rows. Meter switch polarity, connector order and jack terminals. Confirm knob travel and cable reach.
2. Breadboard one latch and the blanking circuit. Scope cold start, USB service, normal operation, brownout and off. Verify one edge per event at 40 and 240 BPM, including ramps, 24 PPQN, non-integer ratios, simultaneous updates and active screen writes.
3. Exercise a 100 mm test ribbon with high-impedance buffer inputs. Measure signal integrity, ADC noise and current. Test 100 kΩ, 10 kΩ and shorts with current limiting. Measure pulse width and reset timing at the receiving instrument.
4. Freeze verified mechanics, part sources and schematic revision before release. Update and reroute any changed interfaces. Check the [project rules](../../../../PCB-DESIGN.md), rear probe access, polarity lettering, bypass paths, via-to-pad gaps, complete DRC, parity and exports on the final boards.
