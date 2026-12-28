# Rastouille + J · S7.7 prototype assembly

**Quote two sets using Full first.** Each 210.76 × 110 mm customer panel yields one 16 HP Rastouille and one passive 12 HP joystick. Specify three designs, four layers, 1.6 mm and Economic PCBA on Bottom. Set the **assembly quantity** to two panels. Both options include all nine joystick SMT placements. The faceplates are separate.

These boards are for first-article evaluation. Keep **RAS-CORE S7.7**, **RAS-CTRL S7.7** and **RAS-J J1.1 / 4L** together. Fit the new [S7.7 Pico 2 firmware](../../../../modules/rastouille/firmware/eco/README.md) before patching. An archived S7.5 image can drive OUT2 to full scale at startup.

## Files for JLCPCB

Run `python3 tools/gerbers.py modulation` at the repository root to recreate the ignored ZIPs from the checked-in plots. Choose a single row. The solder paste differs between the two archives.

| Profile | Upload ZIP in this folder | Assembly uploads | Check in the viewer | Factory / extra hand placements per set |
|---|---|---|---|---:|
| [Full plots](gerbers/) | `UPLOAD-rastouille-with-j-set-eco.zip` | [BOM](BOM.csv) · [CPL](CPL.csv) | [Orientation](Orientation.csv) | 359 / 0 |
| [Low-fee plots](low-fee/gerbers/) | `low-fee/UPLOAD-rastouille-with-j-set-eco-low-fee.zip` | [BOM](low-fee/BOM.csv) · [CPL](low-fee/CPL.csv) | [Orientation](low-fee/Orientation.csv) | 330 / 29 |

- **Full** keeps the power supply, precision components and all SMT logic at the factory. For two prototypes, paying about €57 more avoids sourcing and fitting 58 additional parts.
- **Low-fee** removes 18 complete Extended part numbers from the factory load and 95 openings from the paste film. Order the [extra parts](low-fee/Extra-hand-fit.csv) locally and fit them before power-up. They include regulators, protection diodes and the boost inductor. Use the complete [rear view](Rear.svg) and [Workshop PDF](Workshop.pdf) for location and polarity.
- **Both** need the usual hand assembly of [Core](Core-Hand-fit.csv), [Controls](Panel-Hand-fit.csv) and [J](J-Hand-fit.csv), plus the LCD, stick and 1:1 J6–J201 cable. Confirm R1 = 68 Ω, U10 orientation and exposed pad, D12/D13 polarity, the two 14-pin connectors and front-to-back registration. Check tabs, slots and drill recognition in the preview.

## What two sets cost

| Option | Factory components | Basic / Preferred / paid | PCB + PCBA | Additional local parts | Total estimate | Saving versus [S7.5](../README.md) in the same profile |
|---|---:|---:|---:|---:|---:|---:|
| Full | €116.71 | 23 / 5 / 42 | €329.61 | — | **€329.61** | €108.92 |
| Low-fee | €93.89 | 23 / 5 / 24 | €257.38 | €15.26 | **€272.64** | €106.17 |

These estimates use the supplied €467.19 PCB + PCBA baseline with €246.06 of parts and €123.52 in Extended fees spread over 45 codes. Each removed paid code saves an assumed €2.74. With no fee credit, budget €337.84 Full or €330.28 Low-fee including extra parts. Check both live quotes before paying. Faceplates, normal hand-fit parts, labor, shipping and taxes are excluded. The local allowance uses exact quantities at catalog prices. Distributor minimums and freight can wipe out the gain. The earlier €509.11 total included €41.92 outside this model.

[Materials for two and five sets](Parts-estimate.csv) use the [27 December price breaks](../../../../pcba/prices-2026-12-27.csv) and [28 December additions and updates](../../../../pcba/eco.py). The [28 December 2026 stock snapshot](stock-2026-12-28.csv) covers the modeled factory purchases for both quantities, including loss and minimum quantities. Check L1 C2042973 first, with 11 listed and five purchased even for two sets. U10 C2862796 had 43. Stock is unreserved.

## Why the boards changed

- U11, U15 and U16 share [OPA4991IPWR](https://www.ti.com/lit/ds/symlink/opa4991.pdf) C2873620. Keep the filtered +15 V supply. Check the [simulations](../../../../modules/rastouille/hardware/review/eco/output.txt), then measure tracking and power-loss behaviour on the first assembled unit.
- U17, U18 and U103–U105 share [TLV9034PWR](https://www.ti.com/product/TLV9034/part-details/TLV9034PWR) C3658293. S7.7 Controls has new routing with supplies on pins 3 and 12. Each detector drives one shift-register input. The twelve 100 kΩ output pull-ups R154–R163 and R172–R173 are removed. **Never substitute this BOM on an earlier PCB.**
- U10 uses [DAC80504RTET](https://www.ti.com/lit/ds/symlink/dac80504.pdf) on RTE0016D lands with midscale reset. The 100 kΩ / 30 kΩ network gives a nominal 0.331 mV step, or 0.397 cents at 1 V/octave. The [ENV10 player](../../../../modules/rastouille/firmware/eco/README.md#playing-env10) provides 0–10 V envelopes and ±5 V modulation. Optional ±10 V LFO and Random target loads of at least 50 kΩ.
- U106/U107 share the TSSOP-16 SN74HCS165PWR with U23/U24. The ADS8688, I²C buffer and high-power output resistors stay fitted.
- The J1.1 expander carries the J1 circuit on the four-layer carrier. No signal routing or planes are added on the inner layers. The original J1 mechanics, cable and reference feed are retained.

See the [electrical checks and first-article procedure](../../../../modules/rastouille/hardware/review/eco/README.md), [factory checks](verified.json) and [firmware builds](../../../../modules/rastouille/firmware/eco/README.md). The [S7.5 order files](../README.md) remain available separately.
