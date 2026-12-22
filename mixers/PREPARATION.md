# A2.10 mixer hardware preparation

**B:MIX has [two routed boards and assembly files](kicad/README.md#b-mix-boards).** B:SEND and B:CV have no boards or fabrication files yet, and their routing is on hold. See [what changed in A2.10](kicad/README.md#what-changed-in-a210).

[Print the A4 fit study](kicad/Checks/fit.svg) · [Panel centres](kicad/Panel-map.csv) · [Part candidates](kicad/Parts-review.csv) · [Shared hardware and NLC findings](../hardware/README.md)

## Panel parts for one of each module

| Component | B:MIX 10 HP | B:SEND 14 HP | B:CV 8 HP | Total |
|---|---:|---:|---:|---:|
| Alpha T18 dual A10K | 1 | 18 | 0 | 19 |
| T18 single B100K, plain | 6 | 0 | 0 | 6 |
| T18 single B10K, plain | 0 | 0 | 6 | 6 |
| Dailywell DW9 ON–OFF–(ON) | 6 | 0 | 0 | 6 |
| Switched mono Thonkiconn | 14 | 6 | 12 | 32 |
| Stereo Thonkiconn PJ366ST | 1 | 0 | 0 | 1 |

The schematic candidates use Thonk Alpha pots (`Alpha_T18_single` on the 6 B:MIX channel level controls and all 6 B:CV controls; `Alpha_T18_dual` on B:MIX `RV701` headphones and the 18 B:SEND controls). **Do not mix up the single pots:** the B:MIX level knobs are B100K, the B:CV balance knobs are B10K. A B10K in a B:MIX level position gives the wrong curve. Tayda A-5622 (B10K) and A-5623 (B100K) use another local footprint, `MixerLocal:Tayda_RV9312NO_T18`. Select the part and footprint together.

## Mechanical checks first

Print at 100% and check both 50 mm scales. This is a front view from the A2 panel map. Circles in orange mark LED windows. Confirm visibility of the paired emitters together with light pipes and panel thickness. Body outlines, shaft directions and washer clearance remain provisional. The drawing omits stack connectors.

- **B:MIX** has only 5.88 mm from pot centre to the right panel edge. A nominal 12 mm washer overhangs by 0.12 mm. Try a smaller washer, check nut and knob clearance, then test access to all six toggles with plugs installed. Verify that a T18 knob indexes correctly with the pin rows facing sideways.
- **B:CV** has 10.95 mm between adjacent jack centres. Two nominal 9 mm bodies leave a 1.95 mm gap. A 1.70 mm stack pad in that gap would leave 0.25 mm total before tolerances. Keep that area clear until soldering and header access are proven.
- **B:SEND** needs matched left and right operation through the full travel of each dual pot. Check the two rows of contacts, tab slots and knob clearance.
- Start with a nominal 10 mm pot seat and 9 mm jack body. Check jack spacers, protruding pins, DW9 seating height and LED alignment on actual parts before fixing board spacing. Test headphone jack J703 with a TRS plug. Sleeve is ground, ring is right and tip is left. Check dual-pot `RV701` beside it: its second pin row is 1.5 mm from the nominal jack body.

| DW9 lever, viewed from the front | Expected contact with proposed orientation | Action |
|---|---|---|
| Up | Common 2 to lower 1 | Maintained ON |
| Centre | Neither throw | OFF |
| Down | Common 2 to upper 3 while held | TEMP, springs back to OFF |

Meter a loose DW9 before mounting. Both outer terminals share ground in the schematic. This makes the maintained end a mechanical assembly choice. The [DW2 drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf) is a family reference only.

## Board planning after schematic review

B:MIX follows this plan. It still applies to B:SEND and B:CV.

Use **four-layer PCBs** for B:MIX and B:SEND, so that solid ground and rail planes separate the summing nodes and SSI2164 inputs from LED and headphone return currents. B:MIX has 24 chips, B:SEND 11 and B:CV 7. Plan for a two-board stack per module. Typical idle current is 111 mA on +12 V and 77 mA on −12 V per B:MIX (plus LEDs and headphones), 67 and 48 mA per B:SEND, and 33 mA on +12 V per B:CV.

Each B:MIX channel is one shared sheet with its own chips, capacitors and meter. The routed boards do not repeat one channel layout, because that left no room for one-sided assembly. The SSI2164, 74HC14 and meter op-amp are shared between two or more channels.

Keep the six A2 channel rows at 16 mm pitch and use a 110 mm maximum electronics height unless a case-specific fit check supports a different envelope. Recheck rail insertion and rear plug clearance. Review the corrected netlists, shared cable pinout, actual device pin functions and power paths before defining any stack wiring. Electrical rule checks alone cannot resolve the reported schematic issues.

## Reproduce the preparation

From `mixers/`, run the following with KiCad 10 installed. The fit sheet generator reads the shared library and the two project CSVs. It writes only the static fit sheet.

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" ../hardware/check_panel_parts.py
"$kp" tools/generate_fit.py
python3 kicad/Checks/verify.py
```
