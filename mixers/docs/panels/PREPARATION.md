# Doseur front panels and hardware

[Assembled rack](Assembled.png) · [Bare artwork](Bare.png) · [Bare SVG](Bare.svg) · [Style and logo](../../../PANEL-STYLE.md) · [Electronics orders](../../README.md)

![Doseur front-panel artwork](Bare.png)

Gold **L**, **R** and **PHONES** tabs and double rings identify outputs. Each bottle groups a stereo input pair with its toggle. The shared [MODUL.ARCORE logo](../../../hardware/MODUL.ARCORE.svg) has three dots and a short circuit trace. The small black centre at the end of that trace is solder mask, with no hole in the panel.

## Separate front-panel orders

Upload one Gerber ZIP per design. Specify a bare two-layer 1.6 mm FR-4 panel, black solder mask on both sides, white silkscreen and ENIG. Keep the four 5 × 3.25 mm horizontal non-plated mounting slots. These fronts need no BOM, placement file or assembly. Each is 128.5 mm high.

| Front | Width | Upload | Source | Plot checks |
|---|---:|---|---|---|
| CV P2 · 8 HP | 40.32 mm | [Gerbers](../../production/faceplates/doseur-cv/) | [KiCad](../../modules/doseur-cv/FrontPanel/doseur-cv-panel.kicad_pro) | [18 controls + 4 slots](../../modules/doseur-cv/FrontPanel/Validation.json) |
| Doseur P5.1 · 10 HP | 50.48 mm | [Gerbers](../../production/faceplates/doseur/) | [KiCad](../../modules/doseur/FrontPanel/doseur-panel.kicad_pro) | [36 controls + 4 slots](../../modules/doseur/FrontPanel/Validation.json) |
| Send P2 · 14 HP | 70.80 mm | [Gerbers](../../production/faceplates/doseur-send/) | [KiCad](../../modules/doseur-send/FrontPanel/doseur-send-panel.kicad_pro) | [27 controls + 4 slots](../../modules/doseur-send/FrontPanel/Validation.json) |

**Match the Doseur front to the Face PCB by the far-right headphone jack.** Moving J703 within the previous layout allowed only 0.15 mm before the dual pot pin courtyard. P5.1 swaps the controls and rotates RV701 with its pin rows towards the top. J703 is at X = 44.60, Y = 113.10 mm and RV701 is at X = 29.80, Y = 113.80 mm, measured from the front panel’s upper left. The Engine is unchanged.

The PJ366ST body is 10 mm wide in the footprint, compared with 9 mm for a mono jack. Both footprints use the same nominal 6 mm barrel. The prototypes use Ø6.4 mm jack holes, Ø7.2 mm pot holes, Ø5.2 mm DW9 holes and Ø2.5 mm LED windows. Confirm these sizes on the purchased parts. The [Thonk switch listing](https://www.thonk.co.uk/shop/sub-mini-toggle-switches/) gives the pin pitch, and the DW2 drawing below is a family reference for the DW9.

[Print the A4 fit study](../../shared/circuits/Checks/fit.svg) · [Panel centres](../../shared/circuits/Panel-map.csv) · [Part candidates](../../shared/circuits/Parts-review.csv) · [Shared hardware and NLC findings](../../../hardware/README.md)

## Panel parts for one of each module

| Component | Doseur 10 HP | Doseur Send 14 HP | Doseur CV 8 HP | Total |
|---|---:|---:|---:|---:|
| Alpha T18 dual A10K | 1 | 18 | 0 | 19 |
| T18 single B100K, plain | 6 | 0 | 0 | 6 |
| T18 single B10K, plain | 0 | 0 | 6 | 6 |
| Dailywell DW9 ON–OFF–(ON) | 6 | 0 | 0 | 6 |
| Switched mono Thonkiconn | 14 | 6 | 12 | 32 |
| Stereo Thonkiconn PJ366ST | 1 | 0 | 0 | 1 |

The schematic candidates use Thonk Alpha pots (`Alpha_T18_single` on the 6 Doseur channel level controls and all 6 Doseur CV controls; `Alpha_T18_dual` on Doseur `RV701` headphones and the 18 Doseur Send controls). **Do not mix up the single pots:** the Doseur level knobs are B100K, the Doseur CV balance knobs are B10K. A B10K in a Doseur level position gives the wrong curve. Tayda A-5622 (B10K) and A-5623 (B100K) use another local footprint, `MixerLocal:Tayda_RV9312NO_T18`. Select the part and footprint together.

## Mechanical checks first

Print at 100% and check both 50 mm scales. The front view uses the current panel map and each saved Face PCB’s footprint rotations. Circles in orange mark LED windows. Confirm visibility of the paired emitters together with light pipes and panel thickness. Body outlines, shaft directions and washer clearance remain provisional. The drawing omits stack connectors.

- **Doseur** has only 5.88 mm from each channel pot centre and J703 to the right panel edge. A nominal 12 mm washer overhangs by 0.12 mm. Try a smaller washer, check nut and knob clearance, then test access to all six toggles with plugs installed. Verify that a T18 knob indexes correctly with the pin rows facing sideways.
- **Headphone clearance** is 14.82 mm centre to centre from J703 to RV701. A 10 mm plug collar and 9 mm knob leave 5.32 mm between them. The nearest main output is 12.29 mm from RV701. Try turning the volume with both jacks plugged and a Send fitted on the right. Check RV701 pointer indexing with the pins facing up.
- **Doseur CV** has 10.95 mm between adjacent jack centres. Two nominal 9 mm bodies leave a 1.95 mm gap. A 1.70 mm stack pad in that gap would leave 0.25 mm total before tolerances. Keep that area clear until soldering and header access are proven.
- **Doseur Send** needs matched left and right operation through the full travel of each dual pot. Check the two rows of contacts, tab slots and knob clearance.
- Start with a nominal 10 mm pot seat and 9 mm jack body. Check jack spacers, protruding pins, DW9 seating height and LED alignment on actual parts before fixing board spacing. Test headphone jack J703 with a TRS plug. Sleeve is ground, ring is right and tip is left. Check dual-pot `RV701` body depth at the bottom of Doseur.

| DW9 lever, viewed from the front | Expected contact with proposed orientation | Action |
|---|---|---|
| Up | Common 2 to lower 1 | Maintained ON |
| Centre | Neither throw | OFF |
| Down | Common 2 to upper 3 while held | TEMP, springs back to OFF |

Meter a loose DW9 before mounting. Both outer terminals share ground in the schematic. This makes the maintained end a mechanical assembly choice. The [DW2 drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf) is a family reference only.

## Earlier A2.9 planning notes

The [A2 rack](A2/B-MIX-A2-rack.png) and [interactive study](../../prototypes/B-MIX-A2.html) predate the final output lights and headphone layout. Use the front files above for fabrication.

The following notes describe P1. The [current P5 pair](../../modules/doseur/README.md) uses two four-layer boards and a different stack pinout.

Doseur P1 uses a four-layer Engine with a dedicated ground plane and a two-layer Face with ground pours. Check coupling from LED drive and headphone currents in the prototype. Plan for four layers on Doseur Send. Doseur has 24 chips, Doseur Send 11 and Doseur CV 7. Plan for a two-board stack per module. Typical idle current is 111 mA on +12 V and 77 mA on −12 V per Doseur (plus LEDs and headphones), 67 and 48 mA per Doseur Send, and 33 mA on +12 V per Doseur CV.

Each Doseur channel is one shared sheet with its own chips, capacitors and meter. Lay out one channel, then repeat the block at the 16 mm row pitch. The SSI2164, 74HC14 and meter op-amp are shared between two or more channels and sit outside the repeated block.

Keep the six A2 channel rows at 16 mm pitch and use a 110 mm maximum electronics height unless a case-specific fit check supports a different envelope. Recheck rail insertion and rear plug clearance. Review the corrected netlists, shared cable pinout, actual device pin functions and power paths before defining any stack wiring. Electrical rule checks alone cannot resolve the reported schematic issues.

## Rebuild and verify

Run from `mixers/` with KiCad 10 on PATH, ngspice and the [NLC panel environment](../../../NLC/BUILD.md) active. The panel Python needs the [pinned packages](../../../NLC/modules/bongo-fury/requirements.txt), Cairo and DIN fonts. KiCad Python reads the boards. The final command updates the previews, fit sheet, all three FrontPanel projects and their ZIPs.

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" ../hardware/check_panel_parts.py Doseur*/Face/Face.kicad_pcb
python3 shared/circuits/Checks/verify.py
python3 shared/tools/panel_lines.py docs/panels --fab "$kp"
```

For a preview only, run `python3 shared/tools/panel_lines.py /tmp/doseur-preview`. The artwork comes from [panel_lines.py](../../shared/tools/panel_lines.py). [generate_fit.py](../../shared/tools/generate_fit.py) compares the map against all 81 fitted positions within 0.005 mm, using the midpoint of each LED pair.

[panel_fab.py](../../shared/tools/panel_fab.py) runs native DRC, reopens the ZIP and compares its outline, drills, rail grid, front layers and logo with the drawing. It also checks the number, spacing and internal openings of letters cut out of the gold output tabs. The validation records bind each ZIP and panel to the corresponding Face PCB by SHA-256. Physical fit and supplier acceptance remain open.
