# Doseur production

Run `python3 tools/gerbers.py mixers` from the repository root. Choose the [complete set](sets/doseur-set/README.md) or individual sets. Generate the local ZIP and upload it with the BOM and CPL from the same directory.

| Job | Boards on one carrier | Files for assembly |
|---|---|---|
| [doseur-set](sets/doseur-set/) | All three pairs below, six designs | [BOM](sets/doseur-set/BOM.csv) · [CPL](sets/doseur-set/CPL.csv) |
| [doseur-main-set](sets/doseur-main-set/) | Doseur P5.1 Engine and Face | [BOM](sets/doseur-main-set/BOM.csv) · [CPL](sets/doseur-main-set/CPL.csv) |
| [doseur-send-set](sets/doseur-send-set/) | Send P2 Engine and Face | [BOM](sets/doseur-send-set/BOM.csv) · [CPL](sets/doseur-send-set/CPL.csv) |
| [doseur-cv-set](sets/doseur-cv-set/) | CV P2 Engine and Face | [BOM](sets/doseur-cv-set/BOM.csv) · [CPL](sets/doseur-cv-set/CPL.csv) |

Order the mechanical fronts separately as bare boards. The [Doseur](faceplates/doseur/), [Send](faceplates/doseur-send/) and [CV](faceplates/doseur-cv/) jobs each have their own ZIP. See the [front preparation notes](../docs/panels/PREPARATION.md) and [assembly guide](../README.md).

**At the fab since 24 December 2026:** five complete sets. The [fabrication history](history/README.md) lists the exact files sent.

The [archive](archive/) preserves six older P2–P4 single-board releases with their original file names. They support historical checks and comparisons. Use the current jobs above for new builds.
