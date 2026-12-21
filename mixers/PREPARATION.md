# A2.3.2 mixer hardware preparation

**Schematic draft ready for prototype layout.** Pinouts (`OPA1688` WSON-8 DRG, `G6K-2F-Y`, `TLV9064`, `SI2307CDS`/`SI2304DDS`), `C0G` feedback compensation (`≥ 74°` phase margin across all gain stages), coupling capacitors (`4.7 µF / 50 V X7R`), Class AB mode (`11k5 DNP`), per-receiver `100 Ω` + `10 pF C0G` link matching, and headphone gain (`5.6 kΩ` I/V) have been audited against datasheets and verified with ERC and ngspice. The active projects contain no electronics boards or fabrication release yet.

[Print the A4 fit study](kicad/Checks/fit.svg) · [Panel centres](kicad/Panel-map.csv) · [Part candidates](kicad/Parts-review.csv) · [Shared hardware and NLC findings](../hardware/README.md)

## Panel parts for one of each module

| Component | B:MIX 10 HP | B:SEND 14 HP | B:CV 8 HP | Total |
|---|---:|---:|---:|---:|
| Alpha T18 dual A10K | 0 | 18 | 0 | 18 |
| T18 single B10K, plain | 7 | 0 | 6 | 13 |
| Dailywell DW9 ON–OFF–(ON) | 6 | 0 | 0 | 6 |
| Switched mono Thonkiconn | 14 | 6 | 12 | 32 |
| Stereo Thonkiconn PJ366ST | 1 | 0 | 0 | 1 |

The schematic candidates use Thonk Alpha pots (`Alpha_T18_single` on all 7 B:MIX controls and all 6 B:CV controls; `Alpha_T18_dual` on the 18 B:SEND controls). For the single B10K positions, Tayda A-5622 has its own local footprint, `MixerLocal:Tayda_RV9312NO_T18`. Select the part and footprint together. The same geometry applies to A-5623 for B100K designs.

## Mechanical checks first

Print at 100% and check both 50 mm scales. This is a front view from the A2 panel map. Circles in orange mark LED windows. Confirm visibility of the paired emitters together with light pipes and panel thickness. Body outlines, shaft directions and washer clearance remain provisional. The drawing omits stack connectors.

- **B:MIX** has only 5.88 mm from pot centre to the right panel edge. A nominal 12 mm washer overhangs by 0.12 mm. Try a smaller washer, check nut and knob clearance, then test access to all six toggles with plugs installed. Verify that a T18 knob indexes correctly with the pin rows facing sideways.
- **B:CV** has 10.95 mm between adjacent jack centres. Two nominal 9 mm bodies leave a 1.95 mm gap. A 1.70 mm stack pad in that gap would leave 0.25 mm total before tolerances. Keep that area clear until soldering and header access are proven.
- **B:SEND** needs matched left and right operation through the full travel of each dual pot. Check the two rows of contacts, tab slots and knob clearance.
- Start with a nominal 10 mm pot seat and 9 mm jack body. Check jack spacers, protruding pins, DW9 seating height and LED alignment on actual parts before fixing board spacing. Test headphone J15 with a TRS plug. Sleeve is ground, ring is right and tip is left. Confirm [SSI2162 U32 package dimensions](https://www.soundsemiconductor.com/downloads/PODPSSL10.pdf) against the ordered SSOP-10.

| DW9 lever, viewed from the front | Expected contact with proposed orientation | Action |
|---|---|---|
| Up | Common 2 to lower 1 | Maintained ON |
| Centre | Neither throw | OFF |
| Down | Common 2 to upper 3 while held | TEMP, springs back to OFF |

Meter a loose DW9 before mounting. Both outer terminals share ground in the current schematic. This makes the maintained end a mechanical assembly choice. The [DW2 drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf) is a family reference only.

## Board planning after schematic review

Use **four-layer PCBs** for the audio boards (`B:MIX` and `B:SEND`) so uninterrupted ground and rail planes keep `10 kΩ`/`47 kΩ` summing nodes, `SSI2164` current inputs, relay coil currents, and `OPA1688` WSON-8 thermal vias cleanly separated. Aim for two stacked PCBs per module (four as fallback only if 10 HP density compromises quiet returns or assembly access). Plan roughly **~190 mA on +12 V** and **~100 mA on −12 V** idle per `B:MIX` (plus headphone load), and **~50 mA on +12 V** per `B:CV` (reflecting the `TLV9064` quiescent current) when sizing your case PSU.

Keep the six A2 channel rows at 16 mm pitch and use a 110 mm maximum electronics height unless a case-specific fit check supports a different envelope. Recheck rail insertion and rear plug clearance. Review the corrected netlists, shared cable pinout, actual device pin functions and power paths before defining any stack wiring. Electrical rule checks alone cannot resolve the reported schematic issues.

## Reproduce the preparation

From `mixers/`, run the following with KiCad 10 installed. The fit sheet generator reads the shared library and the two project CSVs. It writes only the static fit sheet.

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" ../hardware/check_panel_parts.py
"$kp" tools/generate_fit.py
python3 kicad/Checks/verify.py
```
