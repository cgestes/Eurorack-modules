# Rastouille · JLCPCB prototype uploads

**[Quote Core, Controls and J1 on one assembled panel](JLCPCB_PCBA/README.md)** with the matching upload ZIP, BOM and CPL. The combined job has 372 bottom placements. The table below is for bare boards and faceplates.

**Upload one ZIP per bare board. Leave it zipped.** The nine files below contain only flat Gerber layers and Excellon drills. Use the separate editable archives for KiCad. No paste, parts sourcing, placement or assembly files are included.

| Module | Board | JLCPCB upload | Layers | Size in mm |
|---|---|---|---:|---|
| [Rastouille](Rastouille/README.md) | Core | [S7.5 Core](Rastouille/JLCPCB_UPLOAD/UPLOAD-Rastouille-S7.5-Core.zip) | 4 | 80.38 × 110 |
| | Controls and jacks | [S7.5.1 Controls](Rastouille/JLCPCB_UPLOAD/UPLOAD-Rastouille-S7.5.1-Controls.zip) | 4 | 80.38 × 110 |
| | 16 HP fit plate | [S7.5.1 Face FIT](Rastouille/JLCPCB_UPLOAD/UPLOAD-Rastouille-S7.5.1-Face-FIT.zip) | 2 | 80.98 × 128.5 |
| [Rastouille X](Rastouille-X/README.md) | Passive expander | [X PCB](Rastouille-X/JLCPCB_UPLOAD/UPLOAD-Rastouille-X-S7.5-PCB.zip) | 4 | 19.42 × 110 |
| | 4 HP fit plate | [X Face FIT](Rastouille-X/JLCPCB_UPLOAD/UPLOAD-Rastouille-X-S7.5-Face-FIT.zip) | 2 | 20.02 × 128.5 |
| [Rastouille J](Rastouille-J/README.md) | Joystick board | [J1 PCB](Rastouille-J/JLCPCB_UPLOAD/UPLOAD-Rastouille-J1-PCB.zip) | 2 | 58 × 32 |
| | 12 HP faceplate | [J1 Face](Rastouille-J/JLCPCB_UPLOAD/UPLOAD-Rastouille-J1-Face.zip) | 2 | 60.60 × 128.5 |
| [Mini Rastouille](Mini-Rastouille/README.md) | 8 HP fit plate only | [D9X.1 Face FIT](Mini-Rastouille/JLCPCB_UPLOAD/UPLOAD-Mini-Rastouille-D9X.1-Face-FIT.zip) | 2 | 40.34 × 128.5 |
| [Mini X](Mini-Rastouille-X/README.md) | 4 HP fit plate only | [Mini X Face FIT](Mini-Rastouille-X/JLCPCB_UPLOAD/UPLOAD-Mini-Rastouille-X-D9X.1-Face-FIT.zip) | 2 | 20.02 × 128.5 |

## Choosing the boards

- The 16 HP host uses the Core and Controls PCBs together. KiCad calls the Controls board **Panel**. The Face ZIP is the separate front plate.
- Fit **one** expander to J6. X and J share the same Core copper. For the 10 kΩ joystick, fit **68 Ω at Core R1** using the [J parts variant](Rastouille-J/hardware/host-68R/Core-BOM.csv). The [standard S7.5 BOM](Rastouille/hardware/BOM.csv) uses 330 Ω. Check the [J assembly guide](Rastouille-J/hardware/review/Rastouille-J-build.pdf) and retain all six plated jack slots.
- Mini X uses the Duo's 12-pin J4. Both Mini plates are for mechanical tests. The Mini Core, controls and expander still have [474, 251 and 22 open connections](Mini-Rastouille/hardware/CAD/Checks.txt). Their electronics are excluded from fabrication.

## Before ordering

The plots use individual 1.6 mm FR-4 boards. For four-layer jobs check the copper order GTL, G1, G2, GBL in the preview. Keep plated and non-plated holes separate. Use black mask and white silkscreen for the faces. The 16 HP and joystick fronts use exposed copper with ENIG. The X and Mini fit plates are silkscreen templates with blank copper. Keep supplier markings off the front.

**FIT means a mechanical trial.** Check actual caps, nuts, washers, the encoder shaft and display window at 1:1. The [16 HP trial](Rastouille/hardware/review/Face.png) uses 39 non-plated openings and one routed display window. Its four Ø6.40 mm key holes match the new Thonk low-profile orange buttons. Check actuator travel and LCD fit on the [1:1 template](JLCPCB_PCBA/First-article.pdf). Review each drill, slot, cutout and board dimension in the manufacturer's viewer. Electrical tests, mechanical fit, supplier DFM and the [order checklist](../DESIGN-CHECKLIST.md) remain open.

## Reproduce

From the repository root, run `python3 modulation/fabrication.py` with KiCad 10, its Python interpreter in `KP`, `kicad-cli` on PATH and gerbonara 1.6.3 in the calling Python environment. Use `--write` to replace changed plots after reviewing the CAD. [Source and ZIP hashes, layer counts and drill counts](uploads.json) identify the checked files.

The exporter checks ERC, schematic parity, zone refill, DRC and drilled via clearance on the routed electronics. It checks all panel outlines, rail locations, drill sizes and slot orientations against the plots. For the original X and both Mini trial plates, it converts small circular profile cuts into non-plated drills in a temporary board and runs DRC again. The saved source boards stay intact.
