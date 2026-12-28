# Rastouille · JLCPCB prototype uploads

For the [S7.8 + J1.2 prototype](production/sets/rastouille-with-j-set/eco/README.md), choose its own Full or Low-fee ZIP, BOM and CPL. Use only its matching S7.8 firmware. S7.8 Controls requires the 2 MΩ pull-ups on J1.2 for joystick CV detection. The original S7.5 uploads follow.

From the repository root, run `python3 tools/gerbers.py modulation` to build the local upload ZIPs. The links below open the job folders. Upload one intact ZIP per job with its matching BOM and CPL for assembly.

**[Quote Core, Controls and J1 on one assembled panel](production/README.md)** with the matching upload ZIP, BOM and CPL. The combined job has 372 bottom placements. The table below is for bare boards and faceplates.

**Upload one ZIP per bare board. Leave it zipped.** The nine files below contain only flat Gerber layers and Excellon drills. No paste, parts sourcing, placement or assembly files are included.

| Module | Board | JLCPCB upload | Layers | Size in mm |
|---|---|---|---:|---|
| [Rastouille](modules/rastouille/README.md) | Core | [S7.5 Core](production/boards/rastouille-core/bare/) | 4 | 80.38 × 110 |
| | Controls and jacks | [S7.5.1 Controls](production/boards/rastouille-controls/bare/) | 4 | 80.38 × 110 |
| | 16 HP fit plate | [S7.5.1 Face FIT](production/faceplates/rastouille/) | 2 | 80.98 × 128.5 |
| [Rastouille X](modules/rastouille-x/README.md) | Passive expander | [X PCB](production/boards/rastouille-x/bare/) | 4 | 19.42 × 110 |
| | 4 HP fit plate | [X Face FIT](production/faceplates/rastouille-x/) | 2 | 20.02 × 128.5 |
| [Rastouille J](modules/rastouille-j/README.md) | Joystick board | [J1 PCB](production/boards/rastouille-j/bare/) | 2 | 58 × 32 |
| | 12 HP faceplate | [J1 Face](production/faceplates/rastouille-j/) | 2 | 60.60 × 128.5 |
| [Mini Rastouille](modules/mini-duo/README.md) | 8 HP fit plate only | [D9X.1 Face FIT](production/faceplates/mini-duo/) | 2 | 40.34 × 128.5 |
| [Mini X](modules/mini-x/README.md) | 4 HP fit plate only | [Mini X Face FIT](production/faceplates/mini-x/) | 2 | 20.02 × 128.5 |

## Choosing the boards

- The 16 HP host uses the Core and Controls PCBs together. KiCad calls the Controls board **Panel**. The Face ZIP is the separate front plate.
- Fit **one** expander to J6. X and J share the same Core copper. For the 10 kΩ joystick, fit **68 Ω at Core R1** using the [J parts variant](modules/rastouille-j/hardware/host-68R/Core-BOM.csv). The [standard S7.5 BOM](modules/rastouille/hardware/BOM.csv) uses 330 Ω. Check the [J assembly guide](modules/rastouille-j/hardware/review/Rastouille-J-build.pdf) and retain all six plated jack slots.
- Mini X uses the Duo's 12-pin J4. Both Mini plates are for mechanical tests. The [Mini electronics](modules/mini-duo/hardware/CAD/Checks.txt) are routed R01 prototypes. Keep them out of fabrication until the stack, component choices and [release checks](modules/mini-x/README.md#routed-boards) are reviewed.

## Before ordering

The plots use individual 1.6 mm FR-4 boards. For four-layer jobs check the copper order GTL, G1, G2, GBL in the preview. Keep plated and non-plated holes separate. Use black mask and white silkscreen for the faces. The 16 HP and joystick fronts use exposed copper with ENIG. The X and Mini fit plates are silkscreen templates with blank copper. Keep supplier markings off the front.

**FIT means a mechanical trial.** Check actual caps, nuts, washers, the encoder shaft and display window at 1:1. The [16 HP trial](modules/rastouille/hardware/review/Face.png) uses 39 non-plated openings and one routed display window. Its four Ø6.40 mm key holes match the new Thonk low-profile orange buttons. Check actuator travel and LCD fit on the [1:1 template](production/First-article.pdf). Review each drill, slot, cutout and board dimension in the manufacturer's viewer. Electrical tests, mechanical fit, supplier DFM and the [order checklist](../DESIGN-CHECKLIST.md) remain open.

## Reproduce

From the repository root, run `python3 modulation/fabrication.py` with KiCad 10, its Python interpreter in `KP`, `kicad-cli` on PATH and gerbonara 1.6.3 in the calling Python environment. Use `--write` to replace changed plots after reviewing the CAD. [Source and ZIP hashes, layer counts and drill counts](uploads.json) identify the checked files.

The exporter checks ERC, schematic parity, zone refill, DRC and drilled via clearance on the routed electronics. It checks all panel outlines, rail locations, drill sizes and slot orientations against the plots. For the original X and both Mini trial plates, it converts small circular profile cuts into non-plated drills in a temporary board and runs DRC again. The saved source boards stay intact.
