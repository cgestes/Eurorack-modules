# Doseur A2.10 · Linked stereo mixers

Doseur was called B:MIX, and folder and file names still use B-MIX, B-SEND and B-CV.

**[Doseur P5 · A2.10 production layout](boards/B-MIX-P5/README.md)** uses one four-layer Economic panel. [Factory ZIP](boards/B-MIX-P5/Order/B-MIX-P5-Gerbers.zip) · [BOM](boards/B-MIX-P5/Order/BOM.csv) · [Top placement](boards/B-MIX-P5/Order/CPL.csv) · [Schematic with Stack](boards/B-MIX-P5/B-MIX/B-MIX.pdf) · [Preview](boards/B-MIX-P5/Preview.png)

**[Doseur Send P1](boards/B-SEND/README.md)** · [Build guide](boards/B-SEND/Build.pdf) · [Factory ZIP](boards/B-SEND/Order/B-SEND-P1-Gerbers.zip)

**[Doseur CV P1](boards/B-CV/README.md)** · [Build guide](boards/B-CV/Build.pdf) · [Factory ZIP](boards/B-CV/Order/B-CV-P1-Gerbers.zip)

Pair only P5 Face with P5 Engine. The [connector assignments](boards/B-MIX-P5/Core/Stack.csv) changed after P4. The 14-sheet P5 project is the single Doseur schematic. The kicad/B-MIX shortcut opens that same project, including its two stack rows. On P5, use the [20 Engine rear pads](boards/B-MIX-P5/Test-points.svg) and J703 tip and ring for the two headphone checks.

[All 34 schematic pages (PDF)](kicad/B-MIX-A2-schematics.pdf) · [Earlier A2.2 schematic bundle (ZIP)](downloads/B-MIX-A2.2-KiCad.zip) · [Circuit notes and cable guide](kicad/README.md)

![A2 mixer with the balance and VCA controller and stereo sends](panels/B-MIX-A2-rack.png)

A standalone six-channel stereo mixer can grow in two directions. Add a send bank to the right for three more stereo destinations. Add another row below for six more stereo inputs. The optional Doseur CV on the left controls the six local channels.

| Module | Width | KiCad project | Schematic | Panel |
|---|---:|---|---|---|
| Doseur · 6 stereo channels, main and phones | 10 HP | [Doseur](kicad/B-MIX/B-MIX.kicad_pro) | [14 pages](kicad/B-MIX/B-MIX.pdf) | [Doseur](panels/B-MIX-A2.svg) |
| Doseur Send · 6 × 3 stereo sends | 14 HP | [Doseur Send](kicad/B-SEND/B-SEND.kicad_pro) | [11 pages](kicad/B-SEND/B-SEND.pdf) | [Send](panels/B-SEND-14HP.svg) |
| Doseur CV · balance and VCA commands | 8 HP | [Doseur CV](kicad/B-CV/B-CV.kicad_pro) | [9 pages](kicad/B-CV/B-CV.pdf) | [Control](panels/B-CV-8HP.svg) |

**A2.10 on P4** adds [22 exposed test pads](boards/B-MIX-P4/Test-points.svg) to the A2.9 mixer circuit. Doseur Send and Doseur CV stay at A2.9. Doseur uses OPA1679 for audio, SSI2164 (Class AB) for the VCAs and TLV9064 for control. Each stereo channel takes one OPA1679, one TLV9064 and half an SSI2164. Sends are taken after level, balance and mute. All three modules together use 48 different passives and semiconductors. See [what changed in A2.9](kicad/README.md#what-changed-in-a29).

**[Doseur P1 is routed](boards/B-MIX/README.md)** on a two-layer Face and a four-layer Engine. All variants use the [same A2.9 panel](boards/B-MIX/B-MIX-P1.svg). P1 through P3 share the [original stack](boards/B-MIX/Stack.csv). **Use P4 R3 only as a matched pair.** Its [new stack](boards/B-MIX-P4/Core/Stack.csv) carries ±12 V on two former pot contacts. See the [P1–P3 routing comparison](boards/B-MIX/A2.9-report.md). [Doseur Send P1](boards/B-SEND/README.md) and [Doseur CV P1](boards/B-CV/README.md) each use one four-layer Economic panel and two stacked boards. The horizontal row receivers, startup behaviour and extreme balance settings still need review on hardware. See [hardware preparation](PREPARATION.md) and the [1:1 fit study](kicad/Checks/fit.svg). Typical idle current is 111 mA on +12 V and 77 mA on −12 V for Doseur, 67 and 48 mA for Doseur Send, and 33 mA on +12 V for Doseur CV. Nothing has been built or measured yet.

**[Doseur P4 R3 · Economic assembly on both boards](boards/B-MIX-P4/README.md)** · [Rerouted audio and supply paths](boards/B-MIX-P4/Routing.png) · [Board preview](boards/B-MIX-P4/Preview.png) · [19 SMT and 37 through-hole parts to fit by hand](boards/B-MIX-P4/Hand-fit.csv)

[Previous P3 Economic layout](boards/B-MIX-P3/README.md) · [Board preview](boards/B-MIX-P3/Preview.png) · [19 SMT and 37 through-hole parts to fit by hand](boards/B-MIX-P3/Hand-fit.csv)

[Doseur P2 factory assembly trial](boards/B-MIX-P2/README.md) · [Assembly cost calculator](boards/B-MIX-P2/Cost.html) · [Framed board preview](boards/B-MIX-P2/Preview.png)

## 12 × 12 stereo

Two rows of one Doseur and four Doseur Send modules give twelve stereo inputs, twelve independent stereo sends and a separate main mix. Each row uses 66 HP, or 74 HP with Doseur CV. Use the bottom row for the full sums.

```text
1–6    Doseur CV → Doseur → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   Doseur CV → Doseur → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

[12 × 12 overview](system/B-MIX-12x12.pdf) · [Connector pinout](kicad/Connector-pinout.csv) · [Parts review](kicad/Parts-review.csv) · [Panel references](kicad/Panel-map.csv)

## Files and revisions

- [A2 panel studies](panels/) contains the A2 artwork, [all 81 centres in millimetres](panels/panel-centres-mm.csv) and the [interactive mixer](panels/B-MIX-A2.html). Download HTML files and open them locally in a browser. These mechanical studies predate the output peak warnings. See the [circuit notes](kicad/README.md) for indicator behaviour.
- [System studies](system/) explains the expansion paths. The original [control and 12 × 6](simulations/control-and-12x6/) and [12 × 12](simulations/12x12/) models document the early design assumptions. Use the [KiCad projects](kicad/) for the current parts and wiring.
- [Earlier layouts and spacing comparisons](studies/) preserve the alternatives, including the original 10 HP coordinates. The early system drawings still show the old jack position. Use the A2.9 panel map for construction.
- [Downloads](downloads/) contains the [A2.2 KiCad bundle](downloads/B-MIX-A2.2-KiCad.zip) and earlier archives. The B-MIX-A2-KiCad.zip archive is the original A2.0 design with reduced summing gain.

## Change the design

Edit the sources, then rebuild:

| Source | Holds |
|---|---|
| [tools/values.py](tools/values.py) | Every component value and design constant |
| [tools/generate_kicad.py](tools/generate_kicad.py) | The circuits |
| [tools/schematic.py](tools/schematic.py) | The drawing engine: symbols, shared sheets, part numbers |

```sh
python3 tools/update_kicad.py
```

This replaces the KiCad projects, tables and PDFs, then runs every check and records the [results](kicad/Checks/results.txt). It needs KiCad 10, ngspice and pdfunite, and takes about 20 seconds. It stops if `kicad/` has uncommitted changes, so edits made in KiCad are not lost. See the [verification notes](kicad/README.md#verification) for what is checked and what is not.

To look at a draft without touching the projects, give a new directory. Both commands refuse to overwrite an existing one.

```sh
python3 tools/generate_kicad.py ../tmp/mixers-cad
python3 tools/generate_panels.py ../tmp/mixers-panels
```

The second command rebuilds the three front panels and the table of centres. The panel style derives from the [B:RAID design family](https://github.com/cgestes/bartinstruments/tree/9a3b78a30e3ed14c6deba0d5e11b3d62f1b16175/MATRIX%20MIXER/rev2.1).
