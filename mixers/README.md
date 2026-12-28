# Doseur

From the repository root, run `python3 tools/gerbers.py mixers` to build the local upload ZIPs. The links below open the job folders. Upload one intact ZIP per job with its matching BOM and CPL for assembly.

Six stereo channels, main mix and headphones. Add **Send** on the right for three stereo buses per bank, **CV** on the left for balance and level control, or another row below for six more inputs.

![Doseur CV, Doseur and Doseur Send assembled](docs/panels/Assembled.png)

## Front panels

[**CV 8 HP**](production/faceplates/doseur-cv/) · [**Doseur 10 HP**](production/faceplates/doseur/) · [**Send 14 HP**](production/faceplates/doseur-send/) · [Bare artwork](docs/panels/Bare.png) · [Settings and fit checks](docs/panels/PREPARATION.md)

Order each front separately as a two-layer bare PCB with black mask, white lettering and ENIG. **The P5.1 front requires the new Doseur Face with J703 at the far right.** The electronics orders below include only the stacked boards.

## Complete sets

[**Factory files**](production/sets/doseur-set/) · [BOM](production/sets/doseur-set/BOM.csv) · [CPL](production/sets/doseur-set/CPL.csv) · [Order settings and reference key](production/sets/doseur-set/README.md)

Each panel makes one of each module. Order five panels for five sets and declare six designs. One shared order reduces the paid feeder count from 43 to 23, saving $61.40 per batch. For different quantities, use the individual orders below.

The [23 December 2026 estimates](docs/Sourcing.md) cover machine-fitted parts and Economic assembly. The combined panel costs $62.58 per set at five sets, $46.81 at ten and $38.61 at twenty. [Compare prices and stock](docs/Doseur-costs.csv). Confirm the full quote including bare boards, panels, hand assembly and parts, excess quantities, shipping and taxes.

## Individual orders

| Module and build notes | Revision | Production schematic | Factory files |
|---|---|---|---|
| [Doseur · 10 HP](modules/doseur/README.md) | P5.1 · A2.10 | [KiCad](modules/doseur/Schematic/B-MIX.kicad_pro) · [PDF](modules/doseur/Schematic/B-MIX.pdf) | [Gerbers](production/sets/doseur-main-set/) · [BOM](production/sets/doseur-main-set/BOM.csv) · [CPL](production/sets/doseur-main-set/CPL.csv) |
| [Doseur Send · 14 HP](modules/doseur-send/README.md) | P2 · A2.9 | [KiCad](modules/doseur-send/Schematic/B-SEND.kicad_pro) · [Build PDF](modules/doseur-send/Build.pdf) | [Gerbers](production/sets/doseur-send-set/) · [BOM](production/sets/doseur-send-set/BOM.csv) · [CPL](production/sets/doseur-send-set/CPL.csv) |
| [Doseur CV · 8 HP](modules/doseur-cv/README.md) | P2 · A2.11 | [KiCad](modules/doseur-cv/Schematic/B-CV.kicad_pro) · [Build PDF](modules/doseur-cv/Build.pdf) | [Gerbers](production/sets/doseur-cv-set/) · [BOM](production/sets/doseur-cv-set/BOM.csv) · [CPL](production/sets/doseur-cv-set/CPL.csv) |

**[Sent to fab](../FAB.md#doseur-mixers)** · Doseur, Send and CV still need physical fit and audio checks. Pair the P5.1 Face with the P5.1 front and the P5 Engine. P4 uses different connector assignments.

## Inside each module

- `Schematic/` contains the production KiCad project. The filenames keep the original B-MIX, B-SEND and B-CV identifiers.
- `Face/` and `Engine/` are the two stacked PCBs. `Panel/` combines them for factory assembly. `FrontPanel/` holds the separate decorative front, its KiCad project and plot checks.
- [Production](production/README.md) holds the sets, faceplates, BOMs and placement CSVs. `Hand-fit.csv` lists the remaining parts.
- `Core/` contains the stack pinout, probe coordinates and engineering data. `Validation.json` records the release checks.

## Assembly panel checks

All four electronics orders use 5 mm tabs across 2 mm routed gaps. Each break line has five Ø0.60 mm holes on 0.90 mm centres, leaving 0.30 mm between holes. The width meets [JLCPCB’s minimum for mouse-bite tabs](https://jlcpcb.com/capabilities/pcb-capabilities/). Keep at least 2.5 mm between the full tab and the nearest machine-fitted part, including its pads.

Run `python3 shared/tools/p5/check_tabs.py` from `mixers/` to check the routed profiles and drill rows inside all four ZIPs. The individual release checks measure part clearances on the source boards. The set reuses those same break lines.

## Working on the family

- [Circuit notes and checks](shared/circuits/README.md) · [Generators and shared footprints](shared/README.md)
- [Panel fit and parts](docs/panels/PREPARATION.md) · [12 × 12 system](docs/system/README.md) · [Cables](shared/circuits/Connector-pinout.csv)
- [Independent reviews](docs/reviews/README.md) · [Earlier layouts and studies](archive/README.md)

Keep `shared/` with the modules when opening them in KiCad. Rebuilding also requires the [P4 reference files](archive/README.md#p4-build-inputs).
