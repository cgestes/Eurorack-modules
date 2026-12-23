# Doseur

Six stereo channels, main mix and headphones. Add **Send** on the right for three stereo buses per bank, **CV** on the left for balance and level control, or another row below for six more inputs.

| Module and build notes | Revision | Production schematic | Factory files |
|---|---|---|---|
| [Doseur · 10 HP](Doseur/README.md) | P5 · A2.10 | [KiCad](Doseur/Schematic/B-MIX.kicad_pro) · [PDF](Doseur/Schematic/B-MIX.pdf) | [Gerbers](Doseur/Order/B-MIX-P5-Gerbers.zip) · [BOM](Doseur/Order/BOM.csv) · [CPL](Doseur/Order/CPL.csv) |
| [Doseur Send · 14 HP](Doseur-Send/README.md) | P2 · A2.9 | [KiCad](Doseur-Send/Schematic/B-SEND.kicad_pro) · [Build PDF](Doseur-Send/Build.pdf) | [Gerbers](Doseur-Send/Order/B-SEND-P2-Gerbers.zip) · [BOM](Doseur-Send/Order/BOM.csv) · [CPL](Doseur-Send/Order/CPL.csv) |
| [Doseur CV · 8 HP](Doseur-CV/README.md) | P2 · A2.11 | [KiCad](Doseur-CV/Schematic/B-CV.kicad_pro) · [Build PDF](Doseur-CV/Build.pdf) | [Gerbers](Doseur-CV/Order/B-CV-P2-Gerbers.zip) · [BOM](Doseur-CV/Order/BOM.csv) · [CPL](Doseur-CV/Order/CPL.csv) |

**Prototype status.** Physical fit and audio performance still need bench checks. Pair a P5 Face only with a P5 Engine. P4 uses different connector assignments.

The [23 December 2026 cost breakdown](docs/Doseur-costs-e9e13c8.csv) uses the BOMs at `e9e13c8`. For one of each module, the estimated machine-fitted parts and Economic assembly cost $76.95 per set at five sets, $57.24 at ten and $44.35 at twenty. Budget separately for bare boards, panels, hand assembly and parts, excess quantities, shipping and taxes. Confirm prices and stock when ordering.

## Inside each module

- `Schematic/` contains the production KiCad project. The filenames keep the original B-MIX, B-SEND and B-CV identifiers.
- `Face/` and `Engine/` are the two stacked PCBs. `Panel/` combines them for factory assembly. Front-panel artwork lives in [docs/panels](docs/panels/).
- `Order/` holds the upload ZIP, BOM and placement CSV. `Hand-fit.csv` lists the remaining parts.
- `Core/` contains the stack pinout, probe coordinates and engineering data. `Validation.json` records the release checks.

## Working on the family

- [Circuit notes and checks](shared/circuits/README.md) · [Generators and shared footprints](shared/README.md)
- [Panel fit and parts](docs/panels/PREPARATION.md) · [12 × 12 system](docs/system/README.md) · [Cables](shared/circuits/Connector-pinout.csv)
- [Independent reviews](docs/reviews/README.md) · [Earlier layouts and studies](archive/README.md)

Keep `shared/` with the modules when opening them in KiCad. Rebuilding also requires the [P4 reference files](archive/README.md#p4-build-inputs).
