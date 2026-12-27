# Shared design files

Open the [module folders](../README.md) for production schematics, routed boards and factory files. Run the commands below from `mixers/`.

- [circuits](circuits/README.md) holds the Send A2.9 and CV A2.11 circuits, family tables, [34-page PDF](circuits/B-MIX-A2-schematics.pdf) and checks. The main mixer has one [P5 schematic](../modules/doseur/Schematic/B-MIX.kicad_pro).
- [footprints](footprints/MixerLocal.pretty/) holds the six [panel hardware](../../hardware/README.md) footprints and two test pads. Each factory panel keeps its own tooling. Run the [hardware check](../../hardware/check_panel_parts.py) after changing a panel part. Temporary projects get their own library copies.
- [tools](tools/) generates the circuits and boards. [projects.py](tools/projects.py) maps KiCad identifiers to folders. The [P5](../modules/doseur/README.md#reproduce) and [expander](tools/expand/README.md) instructions cover board generation and factory exports.

## Choosing assembly parts

Give Basic and Extended (Preferred) equal priority for [Economic assembly](../../PCB-DESIGN.md#jlcpcb-assembly-parts). The [parts table](tools/pcba/parts.csv) abbreviates Extended (Preferred) to `Preferred`. The [current sourcing table](tools/p5/sourcing.csv) overrides three P4 part numbers for the production family. The [set generator](../production/sets/doseur-set/README.md#reproduce-the-order) groups the three orders by supplier code. The cost model accepts either spelling and counts only ordinary `Extended` loads on Economic orders.

## Change the design

Edit the sources and regenerate the circuits.

| Source | Holds |
|---|---|
| [values.py](tools/values.py) | Every component value and design constant |
| [generate_kicad.py](tools/generate_kicad.py) | The circuits |
| [schematic.py](tools/schematic.py) | Symbols, shared sheets and part numbers |

```sh
python3 shared/tools/update_kicad.py
```

This replaces the P5 schematic, both base expander projects, tables and PDFs. It runs the circuit checks and records the [results](circuits/Checks/results.txt). It needs KiCad 10, ngspice and pdfunite, and takes about 20 seconds. It stops if `shared/circuits/` or `modules/doseur/Schematic/` has uncommitted changes. Board-specific expander schematics and factory files have separate build steps. See the [verification notes](circuits/README.md#verification) for what is checked and what is not.

Generate drafts in new directories to leave the checked-in projects untouched.

```sh
python3 shared/tools/generate_kicad.py ../tmp/mixers-cad
python3 shared/tools/panel_lines.py ../tmp/mixers-panels
```

The second command uses the [panel environment](../../NLC/BUILD.md) and [current control positions](circuits/Panel-map.csv) to render the three illustrated fronts. See [front-panel fabrication](../docs/panels/PREPARATION.md) for the KiCad and Gerber exports. The older `generate_panels.py` recreates the A2 study derived from [B:RAID](https://github.com/cgestes/bartinstruments/tree/9a3b78a30e3ed14c6deba0d5e11b3d62f1b16175/MATRIX%20MIXER/rev2.1).
