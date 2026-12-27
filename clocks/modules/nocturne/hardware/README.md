# Nocturne N1.0 · engineering notes

**JLCPCB prototype uploads** · [Electronics](../../../production/boards/nocturne) · [BOM](../../../production/boards/nocturne/Nocturne-N1-BOM.csv) · [CPL](../../../production/boards/nocturne/Nocturne-N1-CPL.csv) · [Front plate](../../../production/faceplates/nocturne) · [Settings and open checks](../../../production/README.md)

Upload the two ZIPs separately. The editable KiCad archives are for source review only.

[KiCad 10 project](Nocturne/Nocturne.kicad_pro) · [Panel](Panel/Panel.kicad_pcb) · [Schematics](../output/pdf/Nocturne-N1.pdf) · [Assembly and routing](../output/pdf/Nocturne-N1-Boards.pdf) · [Centres](Centres.csv) · [Readiness](CHECKLIST.md)

One four-layer I/O board and one two-layer panel. This design reuses the [Tapage M2 engine](../../tapage/hardware/README.md#expander-contract), including its Pico 2, both shift registers, regulators and gate blanking. No firmware, independent supply or bus addressing lives on Nocturne. Use one expander. The checked CAD is a prototype. Nothing has been built or electrically qualified.

## Straight EXP-26 cable

Use the [board BOM](BOM.csv) **and** the separate [cable parts](Harness.csv). Fit [Würth 61202621621 headers](https://www.we-online.com/components/products/datasheet/61202621621.pdf) and crimp two [61202623021 sockets](https://www.we-online.com/components/products/datasheet/61202623021.pdf) to [63912615521CAB ribbon](https://www.we-online.com/components/products/datasheet/63912615521CAB.pdf). The sockets have 2.54 mm contacts. The 26-conductor cable uses 1.27 mm pitch. Target at most 100 mm between terminations. The two headers sit at right angles when installed. Allow a gentle quarter-turn without pulling on the solder joints. Confirm depth and exit direction at the case rails with the actual strain reliefs.

Disconnect both USB and rack power before mating. Verify straight 1–1 through 26–26 continuity with no adjacent shorts. Mark both ends EXP-26 and put the stripe at pin 1, ground. Nocturne J1 plugs into Tapage J2 only. The rear J1 marker is at the top. Do not feed rack voltage into this connector.

| Tapage J2 and Nocturne J1 pins | Signal and direction at Nocturne | Use |
| --- | --- | --- |
| 2, 4, 6, 8, 10, 12 | X0–X5 in | Master U3 Q2–7. G, H, I, J, K, L |
| 1, 3, 7, 9, 11, 21, 24 | GND | Ground returns |
| 5, 14 | GND at Tapage, open on Nocturne | Omit two redundant returns so a 180° reversal avoids a direct supply-to-ground short. A reversed or offset harness can still damage signals. |
| 13 | +5 V in, 50 mA budget | D1 feeds local V5, U2–3 and D21–26 |
| 15–20 | IO0–5 out | GP0–5 receive clock, reset, run, tap, −1 and +1 |
| 22 | +3.3 V in, 25 mA budget | D2 feeds local V3, U1 and U4 |
| 23, 25, 26 | ADC0–2 out | GP26–28 receive tempo, bars and ramp |

[EXP-26.csv](EXP-26.csv) records the master view. The J1 symbol and its parity check implement the two open positions. Every available signal has a job. No pin is available for presence detection, automatic jack sensing or a second expander.

## Signal paths and assumptions

- **Gates.** Each tip drives a 27 kΩ series resistor and 27 kΩ base return, a [BAT54S](https://assets.nexperia.com/documents/data-sheet/BAT54S.pdf) clamp, MMBT3904 and 10 kΩ collector pull-up. A [74AHC14](https://assets.nexperia.com/documents/data-sheet/74AHC_AHCT14.pdf) on V3 restores positive logic. Each output crosses 1 kΩ here and 100 Ω on Tapage. Target positive 3.3 V and 5 V triggers, with a low idle. Verify thresholds, slow edges, chatter, release time and shortest reliable pulses over temperature. At an assumed 0.8 V base voltage the 3.3 V source provides about 62 µA net base current at adverse resistor tolerance. The input pair limits current on negative excursions. There is no separate jack TVS.
- **CV.** J8–10 see 100 kΩ in series and 27 kΩ to ground, 10 nF and a BAT54S. The three [TLV9004](https://www.ti.com/lit/ds/symlink/tlv9004.pdf) followers drive the ribbon via 100 Ω each. Tapage adds 1 kΩ at the ADCs. The fourth channel follows ground. Nominal input resistance is 127 kΩ. The 213 µs time constant gives a 749 Hz pole. For 10 V in, expect 2.126 V at the ADC, or 2.093–2.160 V from resistance tolerance alone. Include source impedance, clamp leakage, amplifier error and actual ADC reference in calibration. Negative inputs saturate near zero. Check clipping and interchannel settling with all digital lines active.
- **Clocks.** Tapage's 5 V AHCT595s update A–L and transport on the same latch edge. Local 100 kΩ pulldowns give X0–5 a defined low when blanked. U2 and U3 are two successive AHC14 inversions at V5. U2 sinks each [L-934LYD](https://leds-and-more.de/mediafiles/Sonstiges/3mm/Kingbright_L-934LYD.pdf) lamp through 2.2 kΩ. U3 drives the jack through two 1 kΩ, 1206, 250 mW [C4410](https://jlcpcb.com/partdetail/C4410) resistors. This preserves pulse polarity. There is no hardware lamp stretcher. Check visibility at 2 ms and the slowest divisions. Output high follows the local rail after D1 and driver losses. A 100 kΩ receiver sees about 98% of the driven level, a 10 kΩ load about 83%. Test receiver thresholds before assuming compatibility.
- **Power.** D1 and D2 are series SS14s. Each local rail has 1 µF and a 2.2 kΩ discharge resistor, with 100 nF at each IC. Check the diode drops under load, USB-only operation, power loss and injection from patched cables. These diodes do not protect every signal from backfeed. The host bus has no electronic current limiter.

[DC calculations](checks/operating_points.json) use 1% passives and assumed upper rails of 5.25 V and 3.465 V. Six asserted, grounded clocks, all lamps at zero assumed forward drop, V5 bleed and X pulldowns account for at most 33.11 mA. The six collector loads and V3 bleed account for 3.70 mA. The remaining 16.89 mA and 21.30 mA budgets must cover IC, dynamic and other loads. Measure actual rail peaks, combined host demand, drops and inrush.

At a short to ground the resistor model bounds one output at 2.66 mA. Against −12 V it gives 8.72 mA and below 77 mW per resistor, under the design ceiling of 125 mW. That checks the resistor pair only. A forced voltage can exceed the driver's characterized drive, inject into V5 or stress several outputs at once. Limit current during qualification. Check U3 and both powered and unpowered rail voltages before accepting this output stage.

## Layout and assembly

The panel measures 40.3 × 128.5 mm. The single electronics PCB measures 39.3 × 110 mm. Its top edge is 9.25 mm below the panel top and both sides are inset 0.5 mm. Use the [1:1 A4 test](../output/pdf/Nocturne-1-to-1.pdf) at 100%. The closest horizontal pitch is 12.9 mm, leaving 2.9 mm between two assumed 10 mm plug bodies. Check actual grip clearance with all neighbours patched.

F.Cu faces the rear. Reflow the 89 SMD positions there and mount the header by hand. B.Cu faces the player. Fit the fifteen [PJ301M-12](https://www.thonk.co.uk/shop/thonkiconn/) jacks and six yellow LEDs there. Set lamp heights with the panel in place. Cathodes face left from the front. Check that the header tails clear the panel and that all jack leads are accessible before choosing the hand assembly order. TP1–6, left to right on the rear, are GND, V5, V3, IO0, ADC0 and X0. Probe pitch is 6.65 mm.

The [layout audit](checks/layout.json) traces each bypass path on F.Cu, including routes from both ground pins to vias. In1.Cu is reserved for ground. In2.Cu also takes signal tracks. The 254 ground vias give 5.88 per cm². The minimum measured via hole to SMD pad clearance is 0.2123 mm. All 45 plated jack slots reach 2.1 to 1. KiCad's panel drill export matches all 25 apertures.

| IC and pin | Rail | Capacitor | Supply route | Capacitor to GND via | IC return to via |
| --- | --- | --- | --- | --- | --- |
| U1.14 | V3 | C3 | 1.783 mm | 0.720 mm | 0.663 mm |
| U2.14 | V5 | C4 | 2.107 mm | 0.720 mm | 0.663 mm |
| U3.14 | V5 | C5 | 2.107 mm | 0.720 mm | 0.663 mm |
| U4.4 | V3 | C6 | 1.958 mm | 0.720 mm | 1.138 mm |

The [JLCPCB snapshot](jlc.json) of 25 December 2026 covers the 15 SMD order codes. Confirm availability, fees and rotations against the actual order. The BOM contains 111 fitted components plus six bare test pads excluded from purchasing. Hand parts, panel hardware, cable material, assembly fees and shipping need separate costing.

## Prototype sequence

1. Print and dry-fit the panel. Check sleeves, normals, nuts, lamp height and the IDC cable in both rack positions. Verify keyed orientation with a meter.
2. Start with current-limited supplies and the master blanked. Check V5 and V3, clock outputs low, grounded and open inputs, and any unpowered injection. Exercise boot, USB-only, rack-only, removal and brownout before enabling the clock chain.
3. Implement an explicit Nocturne mode on Tapage. Configure GP0–5 as inputs without pulls and GP26–28 as analog inputs. Ignore absent inputs in standalone mode. Use a selectable external RUN gate mode to distinguish stopped operation from a missing cable. Enable CV control per destination so unpatched 0 V never forces 40 BPM by default. Calibrate at 0, 5 and 10 V and add hysteresis at range boundaries.
4. Implement 24 PPQN edge capture, lock and loss behaviour, the output latch schedule, reset priority and 2 ms pulses. Test phase alignment between A and G, pulses against simultaneous reset, late input events, dropout, PWM noise and the ADC readings while clocking all outputs. Verify current and loaded high levels into actual modules.
5. Freeze the revision and complete the [release checklist](CHECKLIST.md) before placing a prototype order.

## Reproduce the checks

Use KiCad 10 with its footprint libraries, Python 3, and uv. The scripts default to the macOS app paths. Override KICAD_CLI, KICAD_PYTHON and KICAD10_FOOTPRINT_DIR for other installations. Keep the sibling Tapage folder for its J2 netlist. From this directory, check the saved designs with the following commands.

```sh
./check.sh
./boards.sh
```

Regenerating replaces project files and copper. To rebuild in a working copy, install a C++17 compiler and the two DIN fonts referenced in panel_art.py, then run the following in order. The browser test requires Chrome and Playwright.

```sh
python3 generate.py
./check.sh
uv run panel_art.py
uv run panel.py
./route.sh
python3 ../preview.py
node ../browser.cjs
./boards.sh
python3 ../package.py
```
