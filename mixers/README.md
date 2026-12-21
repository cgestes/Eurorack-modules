# B:MIX A2.2 · Linked stereo mixers

[All 36 schematic sheets (PDF)](kicad/B-MIX-A2-schematics.pdf) · [KiCad project bundle (ZIP)](downloads/B-MIX-A2.2-KiCad.zip) · [Circuit notes and cable guide](kicad/README.md)

![A2 mixer with the balance and VCA controller and stereo sends](panels/B-MIX-A2-rack.png)

A standalone six-channel stereo mixer can grow in two directions. Add a send bank to the right for three more stereo destinations. Add another row below for six more stereo inputs. The optional B:CV on the left controls the six local channels.

| Module | Width | KiCad project | Schematic | Panel |
|---|---:|---|---|---|
| B:MIX · 6 stereo channels, main and phones | 10 HP | [B-MIX](kicad/B-MIX/B-MIX.kicad_pro) | [15 sheets](kicad/B-MIX/B-MIX.pdf) | [A2](panels/B-MIX-A2.svg) |
| B:SEND · 6 × 3 stereo sends | 14 HP | [B-SEND](kicad/B-SEND/B-SEND.kicad_pro) | [11 sheets](kicad/B-SEND/B-SEND.pdf) | [Send](panels/B-SEND-14HP.svg) |
| B:CV · balance and VCA commands | 8 HP | [B-CV](kicad/B-CV/B-CV.kicad_pro) | [10 sheets](kicad/B-CV/B-CV.pdf) | [Control](panels/B-CV-8HP.svg) |

**A2.2 keeps unity at full channel and send level.** The controls set mix headroom. The existing output windows now warn in red on peaks. Each input still shows its signal level in green when live and red when muted. B:MIX adds protected CV switching, a rail-controlled headphone disconnect and a revised PHONES taper. B:SEND drops nine quad amplifiers per module while keeping row and UP buffers.

**Schematic draft.** Keep the project folders intact when opening the files in KiCad. The panel drawings are fit studies. The headphone circuit, physical fit, rail budget and analogue performance are untested. Eight B:MIX footprints still need selection or confirmation. No PCB layout or fabrication release is included.

## 12 × 12 stereo

Two rows of one B:MIX and four B:SENDs give twelve stereo inputs, twelve independent stereo sends and a separate main mix. Each row uses 66 HP, or 74 HP with B:CV. Use the bottom row for the full sums.

```text
1–6    B:CV → B:MIX → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   B:CV → B:MIX → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

[12 × 12 overview](system/B-MIX-12x12.pdf) · [Connector pinout](kicad/Connector-pinout.csv) · [Parts review](kicad/Parts-review.csv) · [Panel references](kicad/Panel-map.csv)

## Files and revisions

- [Current panels](panels/) contains the A2 artwork, [all 81 centres in millimetres](panels/panel-centres-mm.csv) and the [interactive mixer](panels/B-MIX-A2.html). Download HTML files and open them locally in a browser. These mechanical studies predate the output peak warnings. See the [A2.2 circuit notes](kicad/README.md) for indicator behaviour.
- [System studies](system/) explains the expansion paths. The original [control and 12 × 6](simulations/control-and-12x6/) and [12 × 12](simulations/12x12/) models document the early design assumptions. Use the [KiCad projects](kicad/) for the current parts and wiring.
- [Earlier layouts and spacing comparisons](studies/) preserve the alternatives, including the original 10 HP coordinates. Use the A2 drawings in `panels/` for the current layout.
- [Downloads](downloads/) contains the [A2.2 KiCad bundle](downloads/B-MIX-A2.2-KiCad.zip) and earlier archives. The B-MIX-A2-KiCad.zip archive is the original A2.0 design with reduced summing gain.

## Reproduce the checks

From this directory, run `python3 kicad/Checks/verify.py` with KiCad 10 installed. Run `python3 kicad/Checks/operating_points.py` with ngspice to exercise the audio, TEMP, PHONES, peak indicator and supply models. The KiCad check exports fresh netlists from temporary project copies and checks panel references, signal paths and the ideal control law. See the [verification notes](kicad/README.md#verification) for configuration. The [linked routing model](kicad/Checks/linked.py) runs separately with ngspice in a scratch directory. It includes loaded 10 kΩ send pots and link resistances. [Recorded results](kicad/Checks/results.txt) cover 3,360 control points and 5,200 routing comparisons.

## Regenerate the design

The source generators use Python 3 and the standard library. Run each with a new output directory. Both refuse to overwrite an existing directory, so edits made in KiCad are preserved.

```sh
python3 tools/generate_kicad.py ../tmp/mixers-cad
python3 tools/generate_panels.py ../tmp/mixers-panels
```

The first command rebuilds the project files, schematics, local symbol libraries, library tables and generator metadata. The second rebuilds the three front SVGs and combined centres table. Review changes against the checked-in projects before updating PDFs, checks or archives. The panel style derives from the [B:RAID design family](https://github.com/cgestes/bartinstruments/tree/9a3b78a30e3ed14c6deba0d5e11b3d62f1b16175/MATRIX%20MIXER/rev2.1).
