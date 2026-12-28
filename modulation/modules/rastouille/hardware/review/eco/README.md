# Rastouille S7.8 and J1.2 · engineering review

[Factory files and cost](../../../../../production/sets/rastouille-with-j-set/eco/README.md) · [Workshop drawings](../../../../../production/sets/rastouille-with-j-set/eco/Workshop.pdf) · [Pico 2 firmware](../../../firmware/eco/README.md)

**First-article candidate, 28 December 2026.** The checks below cover design files, software and models. No assembled hardware has been measured. Keep the S7.5 workstation files and binaries separate.

## Checked from the KiCad projects

- [Core](../../Rastouille-Eco-Core/), [Controls](../../Rastouille-Eco-Panel/) and [joystick](../../../../rastouille-j/hardware/Rastouille-J-Set/) passed KiCad 10.0.5 ERC and DRC including schematic parity. The [engineering BOM](BOM.csv) covers all three projects. Use the profile-specific BOM for ordering.
- The [70 stack contacts](Stack.csv) match in signal and position. The [14 harness contacts](Harness.csv) match at J6 and J201. R1 is 68 Ω. The static [REF3 budget](../../../../rastouille-j/check_j6.py) puts shunt current at 0.460–8.470 mA with J fitted. The model covers stick resistance, switch, pots, loading and supply variation. Measure this with a real Pico and cable.
- [Via and layout checks](layout-checks.json) found a minimum 0.2123 mm from drilled holes to exposed SMT pads on Core, 0.2195 mm on Controls and 0.7500 mm on J. Core and Controls have continuous In1 ground planes. J uses outer layers only for routing. The carrier contains 827 vias. The 0603 passives retain the existing assembly geometry. Outputs keep the higher power ratings for sustained faults.
- Check [power trace widths](power-widths.csv) and [bypass routes](bypasses.csv) on the first article. All audited local bypasses stayed on one layer. Scope U9.5–C34 (4.911 mm), U104.3–C127 (4.566 mm) and U12.16/C20 (1.697 mm ground return to via). The [field calculation](Coupling.csv) covers both references, all eight ADC channels, two multiplexers and the three stick wipers. It also covers FAST_REF, TRIP and XD5/XD6 at both ends of the harness. It estimates electrostatic coupling, without modeling supply noise or return inductance.
- The [combined assembly check](../../../../../production/sets/rastouille-with-j-set/eco/verified.json) compares board copper, drill, mask and paste data to the combined carrier. The Low-fee stencil omits exactly the 21 extra hand placements. Eleven other factory files are identical. Both use the same nine factory-fitted joystick positions.

## Electrical evidence

**Shared parts.** U11, U15 and U16 use OPA4991IPWR. U17, U18 and U103–U105 use TLV9034PWR. See [TI comparator pinout, figure 4-5](https://www.ti.com/lit/ds/symlink/tlv9034.pdf#page=5) and [TI amplifier pinout, table 5-5](https://www.ti.com/lit/ds/symlink/opa4991.pdf#page=8). The PW14 supply pins are 3/12 and 4/11 respectively. All twelve panel outputs connect directly to separate 74HCS165 inputs. TRIP goes to IN+, sense to IN−. A plug reads low. The [static corner test](../../../tests/plug_detectors.py) found a minimum margin of 202.6 mV with assumed ±100 nA sense leakage, ±30 nA tip leakage and ±10 mV threshold allowance. Check the actual leakage, power-up readings and switch bounce on hardware.

**Matched detector network.** Controls R164/R165 use 110 kΩ over 150 kΩ. TRIP is 1.904 V at 3.3 V. All six CV contacts use 2 MΩ over 4.7 MΩ. The last two pull-ups are on J1.2. The [detector results](detection.txt) show at least 117.9 mV margin with an additional 60 °C of independent resistor drift and ±150 nA leakage. The older J1.1 and Controls dividers fail when mixed with these values. The contact model swept 0.6–1.5 nF total on XD5/XD6 and ±5% on the 2.2 nF input capacitor. The longest simulated release was 7.40 ms before firmware debounce. Check cable pickup, hot leakage and contact overlap separately. The model assumes ideal switches.

**Gate thresholds.** R301–R332 repeat 150 kΩ, 30 kΩ, 30 kΩ, 390 kΩ. Both 30 kΩ legs are 0.1% thin film. R333 and R334 use the existing 2.21 kΩ precision part and R344 shunts R334 with 100 kΩ. C80 remains 100 nF. FAST_REF is nominally 1.632 V, drawing about 0.75 mA through R333. Measure the faster reference ramp and check false edges on power-up. The 2,048 DC cases include 3.15–3.45 V logic, ±3 mV offset, 0–100 mV output swing loss and 60 °C drift at 100 ppm/°C for 1% resistors and 25 ppm/°C for precision ones. Thresholds at the follower are 1.815–2.320 V up and 0.630–1.033 V down.

**Capacitors.** C6/C7 use [10 µF 1206](https://jlcpcb.com/partdetail/C13585), C8 [4.7 µF 0805](https://jlcpcb.com/partdetail/C1779) and C116 [10 µF 0805](https://jlcpcb.com/partdetail/C15850), all X5R. Keep the bodies below 85 °C. With +10% tolerance C6 and C7 together contribute 22 µF before the Pico and other loads. Verify the total against the [R-78E5.0-0.5 limit of 220 µF](https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf#page=1). Check effective capacitance with DC bias, USB and rack ramps, inrush and LCD current steps. Only the two presence filters C133/C134 change from C0G to [1 nF X7R](https://jlcpcb.com/partdetail/1940-CL10B102KB8NNNC/C1588). Check their delay with the actual cable.

The [input sweep and gate replay](output.txt) use TI's OPA2991 channel model for the [OPA4991 family](https://www.ti.com/product/OPA4991). The three rail pairs are +14/−10.85, +15/−11.5 and +15/−12.5 V. All 216 large-step checks at 1 ms passed. Each of three firmware replays captured all 135,000 expected rising edges from 100 µs pulses, at nominal resistances and at the combinations with the highest rise and lowest release thresholds. With the rail held at zero, 13.2 V and minimum input resistance imply up to 5.98 mA per input or 47.83 mA across eight. This bounds external current under those assumptions. It does not predict actual rail rise, establish safe chip dissipation or qualify an unpowered patch.

The [output simulation](output.txt) uses the same nominal model, an ideal 16-bit DAC and stiff 2.5 V reference. U11 sees a 2.21 kΩ / 10 nF input filter, 180 pF local compensation and feedback from the jack side of the 1 kΩ resistor. The ideal output is (26/3) × (DAC − REF/2). The 100 kΩ and 30 kΩ resistor pairs have 0.1% tolerance.

- All 96 mixed-range cases passed at 10 kΩ, 50 kΩ, 100 kΩ and 1 GΩ with 100 pF through 10 nF. The largest simulated error after 0.9 ms was 0.134 mV. A single nominal ±4 V trim was held across loads and supply settings.
- For ±10 V, 88 of 96 cases passed. Eight 10 kΩ low-rail cases clipped at the negative end by up to 257 mV. Use a total load of 50 kΩ or higher in wide mode pending bench validation. Verify settling at the actual 8 kHz update rate separately.
- Estimated reference current for four simultaneous channels peaked at 0.317 mA for mixed ranges, 0.417 mA for passing wide cases and 0.472 mA during saturation. The [DAC80504 reference table](https://www.ti.com/lit/ds/symlink/dac80504.pdf#page=9) lists ±5 mA. Measure coupling from three switching channels to one held output. The model omits package interaction, DAC settling, glitches, noise and reference dynamics.
- The 32 resistor and reference extremes give up to 10.87 mV zero error and 36.10 mV at +10 V before trim. Calibrate each board. Retain the high-power 1 kΩ resistors. A continuous 16 V across 990 Ω alone dissipates 0.259 W, already over a 0.25 W rating.
- [Host tests](../../../tests/dac80504.cpp) cover 131,072 unipolar and bipolar code mappings, 65,536 device ID words, simultaneous updates and 21 injected startup faults. All five Pico 2 builds fit. [ENV10](../../../firmware/eco/README.md#playing-env10) selects 0–10 V for AD and PING and ±5 V for modulation independently on each jack, with ±10 V selectable on unquantized LFO and Random. The looper leaves 187,952 bytes of static RAM headroom after the reserved heap. Runtime timing and stack usage still require hardware.

## First article before a batch

1. Inspect U10 pin 1 and EP17, D12/D13, all powered connectors, and the short straight J6 harness by continuity. Fit the Low-fee omissions if applicable. Check USB access, display, stick travel, cable bends and the two faceplates before soldering controls.
2. Start on a current-limited fixture with no external patch or downstream equipment. Verify supply polarity, input draw, regulated rails, REF3, U10 reference and temperatures. Flash only the S7.8 diagnostic. Scope all four outputs on cold start, Pico-only reset, slow ramp, brownout, shutdown and both rail-loss cases. A midscale strap cannot guarantee a quiet power sequence.
3. With current-limited sources, characterize backfeed during power loss, beginning with a single input. Monitor rail rise, clamp current, unexpected startup and heating. Stop if rails lift unexpectedly or device limits are approached. Revisit protection before any run if the result is unsafe.
4. Measure ±10 V input sweeps, gain and zero across all eight paths, comparator hysteresis and 100 µs pulse capture while exercising controls and plugs. Check REF3 droop and MOD4 with the three stick axes at their extremes and the switch held.
5. Calibrate at ±4 V. On each ENV10 lane verify modulation from −5 V to +5 V and envelopes from zero to +10 V in 1 V steps. Test wide modulation at ±10 V into 50 kΩ and 100 kΩ, including reduced negative supply. Check drift, channel interaction, loaded steps, cable stability, recovery from protected shorts and temperature. Compare pitch against the reference design. Record readings by printed board ID and fitted part numbers before releasing a batch.

## Reproduce from the repository root

Use KiCad 10 with its Python bindings and footprint libraries, Python 3.12, uv, C++17 and ngspice 47. Set `KP` to KiCad Python and put `kicad-cli` on PATH. The firmware guide lists the Pico SDK build. The [model guide](../../../studies/input-cost/README.md#reproduce) and [OPA4991 instructions](../../../studies/input-cost/options.md#sourcing-and-evidence) show how to populate `$models` with TI models.

```sh
m=modulation/modules/rastouille
sh "$m/hardware/rebuild-eco.sh" /tmp/ras-checked --check
sh "$m/hardware/rebuild-eco.sh" /tmp/ras-routed --route
sh "$m/tests/check-eco.sh"
python3 "$m/hardware/test_x.py" --eco
python3 "$m/studies/input-cost/rail_trial.py" "$models" --shared
uv run --python 3.12 --no-project --with scipy python modulation/pcba/fields.py --eco
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/eco.py
python3 tools/gerbers.py modulation
python3 tools/gerbers.py --check
python3 -m unittest discover -s tools
```

The two hardware commands require new directories. Compare the resulting BOM, harness, stack and review files to this directory. When intentionally updating CAD, refresh those files from the checked projects and rerun the field screen. The assembly script compares the generated job to the saved one by default. Use `--write` to publish an approved change locally, then regenerate the workshop PDF with `uv run --python 3.12 --no-project --with gerbonara==1.6.3 --with pymupdf python modulation/pcba/booklet.py --eco`. Refresh live availability separately with `python3 modulation/pcba/fees.py modulation/production/sets/rastouille-with-j-set/eco/BOM.csv`.
