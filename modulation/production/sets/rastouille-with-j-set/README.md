# Rastouille + J1 · Cost options for two prototypes

From the repository root, run `python3 tools/gerbers.py modulation` to build the local upload ZIPs. Upload `UPLOAD-rastouille-with-j-set.zip` with its matching BOM and CPL for full assembly.

**[Full factory files](gerbers/) · [Full BOM](BOM-Full.csv) · [Full CPL](CPL.csv)**

Start with Full for the first pair of panels. All 372 bottom placements remain factory fitted, including the 68 Ω Core feed and all nine J1 parts. Follow the [assembly settings and first-article checks](../../README.md). Select three designs, one customer panel per set, four layers, 1.6 mm and Economic PCBA on Bottom. Verify **two assembled panels** in the quote before payment. The original BOM export header indicated five, although its purchased quantities matched two. Check [pin 1 and polarity](Orientation-Full.csv) in the factory viewer.

## Comparison

Estimates for two sets on 27 December 2026. Each set includes Core, Controls and J1. These figures exclude faceplates, the usual local hardware and hand work, shipping and taxes. Only the matched row comes from the original quote.

| Variant | PCBA parts | Extended codes | PCB + PCBA | Additional local parts | Total with allowance |
|---|---:|---:|---:|---:|---:|
| [Standard, matched TLV7034](BOM.csv) | €246.06 | 50 | €467.19 | — | €467.19 |
| **Full** | **€217.40** | **50** | **€438.53** | — | **€438.53** |
| [Hybrid](#hybrid) | €191.69 | 35 | €375.77 | €19.10 | €394.87 |

Full saves an estimated **€28.66** on parts with unchanged fees. The €467.19 starting point includes €399.64 of Economic PCBA. The earlier €509.11 figure leaves €41.92 unexplained. Check the supplier's final summary for costs outside this comparison.

Hybrid moves 15 entire codes to local assembly. It assumes €37.06 less in feeder charges, using 15/50 of the quoted €123.52. [Basic and Preferred avoid Economic feeder fees](https://jlcpcb.com/help/article/pcb-assembly-faqs). The BOM's Extended label alone does not establish which codes were billed. If the fee stays unchanged, Hybrid would be **€412.82** at the factory and about **€431.92** with the same local parts allowance. Both scenarios retain the full SMT and nitrogen charges. Actual prices, stock, placement minimums, tax, shipping and local labor can change the ranking. Hybrid beats Full if local sourcing and labor together cost less than the difference between the two fresh quotes.

[Component totals for two and five sets](Parts-estimate.csv) use the [price snapshot](../../../pcba/prices-2026-12-27.csv). Purchased quantity is the larger of the assembly minimum and fitted count plus spares. Apply the last USD unit-price step reached by that quantity. All 74 original line quantities and totals reconcile to 1,047 parts and $263.6242. The conversion factor is €246.06 / $263.6242. The local allowance uses exact fitted quantities and the same catalog rates, without factory minimums or spares. Obtain a local price before choosing Hybrid. Five Full sets model at €500.10 **for parts alone**, with availability unresolved.

## Full substitutions

Upload the Full BOM above. Only the first three rows below differ from the standard JLCPCB BOM. Both already use C3658291 at U103–U105. Keep the existing layout, firmware and all 100 kΩ pull-ups. Log these exceptions on the build sheet.

| Ref | Original | Select in JLCPCB | Saving for two | Bottom rotation |
|---|---|---|---:|---|
| U9 | ADS8688AIDBTR | [TI ADS8688IDBTR · C527390](https://jlcpcb.com/partdetail/C527390) | €15.72 | 270° |
| U11 | OPA4197IPWR | [TI OPA4191IPWR · C5214822](https://jlcpcb.com/partdetail/C5214822) | €9.11 | 90° |
| U2 | LM4040A30IDBZR | [Maxim LM4040AIM3-3.0+T · C143326](https://jlcpcb.com/partdetail/C143326) | €3.82 | 270° |
| U103–U105 | TLV7044PWR | [TI TLV7034PWR · C3658291](https://jlcpcb.com/partdetail/C3658291) | Already matched | 90°, 90°, 0° |

Row savings are rounded individually. All four package pairs matched the same EasyEDA IDs and numbered land geometries. JLCPCB public listings showed overseas counts of 8,245 / 1,162 / 4,044 / 161 respectively. Recheck the live match. The [DAC81404RHBT](https://jlcpcb.com/partdetail/C5215493) still showed only **two** overseas and the [SN74HCS165DR](https://jlcpcb.com/partdetail/C2864745) only **four**. Full needs all of them. These counts overlap presale stock and carry no reservation. Keep the exposed-pad DAC in reflow. Keep the ADA4096-4 input buffers for protection under patch and power sequencing faults, the precision networks and both high-power resistor grades.

### Checks before committing to a batch

- **U9** — [ADS8688](https://www.ti.com/lit/ds/symlink/ads8688.pdf) and [ADS8688A](https://www.ti.com/lit/ds/symlink/ads8688a.pdf) share DBT38 signal assignments in this circuit. The A device has an unused ALARM output at pin 35. The replacement requires this pin to float. The board and netlist leave it isolated. REFSEL goes to ground, REFIO uses the internal 4.096 V reference and R2 bleeds VA5 through 10 kΩ. The [protocol](../../../modules/rastouille/hardware/bench/protocol.h) sends 8500h, enables eight channels at 01h, writes range zero to 05h–0Ch, then issues A000h. Range zero provides ±10.24 V and offset-binary 16-bit readings with the same nominal 1 MΩ input model. The 12.5 MHz run clock stays below 17 MHz. The A device's extra narrow ranges and alarms are unavailable. Requalify before using firmware that depends on them. Test reset, channel ordering across all eight jacks, scan integrity and two-point calibration at the tips.
- **U11** — [OPA4191](https://www.ti.com/lit/ds/symlink/opa4191.pdf) preserves the PW14 map, rail-to-rail operation, 36 V supply rating and full differential input capability. The nominal 27 V span is within range. Its bandwidth drops from 10 MHz to 2.5 MHz and voltage noise rises. Check settling, noise, capacitive loads and short recovery on hardware before adopting it. If that tradeoff is undesirable, retain [OPA4197IPWR](https://www.ti.com/lit/ds/symlink/opa4197.pdf), C2057327, on the U11 row only.
- **U2** — [LM4040AIM3-3.0+T](https://www.analog.com/media/en/technical-documentation/data-sheets/LM4040.pdf) is a 3.000 V, 0.1%, 100 ppm/°C SOT-23 reference. Pin 1 goes to REF3 and pins 2 and 3 to ground. The ±22 mV temperature tolerance and up to 9 mV current variation fit the ±33 mV reference envelope used by the [J6 calculation](../../../modules/rastouille-j/check_j6.py). At R1 = 68 Ω with J1 the model gives 0.460–8.470 mA within the 67 µA to 15 mA operating limits. Measure REF3 with all three axes and the cap switch operating. Never fit the standalone 330 Ω feed here.
- **U103–U105** — Check the [push-pull substitution and all twelve jack states](../../notes/TLV7034PWR/README.md). Keep Schmitt inputs on U106/U107 for the slowly settling controls.

[TI model comparison](Output-check.txt) covers 32 combinations of amplifier, rail pair, 50 kΩ or effectively open circuit, and 0.1–10 nF loads. The model includes the DAC RC filter, both feedback branches and the protected 1 kΩ output. At 1 nF and 50 kΩ the replacement remained within 0.088 mV of its final target after 0.9 ms. With 10 nF and 1 GΩ, both devices missed the 0.25 mV screening target at 0.9 ms, reaching up to 0.321 mV for the original and 0.301 mV for the replacement. Both met it by 1.9 ms. Worst peaking from the noninverting input to the tip rose from 6.36 to 7.13 dB, while the complete modeled path from the DAC stayed below +0.1 dB. Check ringing with real cables and loads. These nominal single-channel simulations use ideal sources and omit board parasitics, thermal coupling, component spread and fault tests.

## Hybrid

**[Hybrid factory files](hybrid/) · [Hybrid BOM](hybrid/BOM.csv) · [Hybrid CPL](hybrid/CPL.csv)**

Use `hybrid/UPLOAD-rastouille-with-j-set-hybrid.zip` with `hybrid/BOM.csv` and `hybrid/CPL.csv`. The 346 factory placements include all 0603, TSSOP, QFN and J1 parts. The ZIP removes 114 bottom paste openings for the 26 local positions. All 11 other files are identical to Full. Check the [factory orientation list](hybrid/Orientation.csv) and confirm those empty pads in the supplier preview.

**Before applying power, fit every item in the [additional hand-fit list](hybrid/Extra-hand-fit.csv)** alongside the [normal local parts](../../README.md). These include the rail clamps, regulators, reset supervisor, reference and output protections. Allow for 21 extra parts on Core and five on Controls per set. Use the [Full pin 1 sheet](Orientation-Full.csv) and [build drawings](../../First-article.pdf). C4 positive goes to GND on the negative rail. C2 positive goes to +12A, C11 positive to V15. D12 cathode goes to V15, D13 cathode to GND. Both regulator tabs go to GND. Inspect solder wetting under L1, the regulator tabs and electrolytic terminals. Check continuity, polarity, shorts and rail sequencing on a current-limited fixture before connecting the Pico or expander.

## Reproduce

From the repository root, run the [base checks](../../README.md) first. Use KiCad 10 on PATH and a C++17 compiler. The commands below verify the existing files. To regenerate the cost options after rebuilding the standard jobs, use `optimize.py --write`. Append `--live-lands` to the cost script to compare public EasyEDA packages again. The [receipt](verified.json) binds these exports to the original panel checks.

```sh
python3 modulation/pcba/tlv7034.py
uv run --python 3.12 --no-project --with gerbonara==1.6.3 python modulation/pcba/optimize.py
```

For the output sweep use ngspice 47 and the local model files from TI's [SBOMA34D](https://www.ti.com/lit/zip/sboma34d) and [SBOMA30B](https://www.ti.com/lit/zip/sboma30b) archives. The log records model hashes. Run `python3 modulation/pcba/output_check.py /path/to/OPAx197.LIB /path/to/OPAx191.LIB`. The two gain columns report peak tip gain relative to the DAC and to the noninverting input. The final three columns show unipolar excursion beyond the rails of the input step and the maximum remaining step errors after 0.9 and 1.9 ms, in mV.
