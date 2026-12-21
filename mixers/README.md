# B:MIX A2.4 · Linked stereo mixers

[All 35 schematic sheets (PDF)](kicad/B-MIX-A2-schematics.pdf) · [Earlier A2.2 schematic bundle (ZIP)](downloads/B-MIX-A2.2-KiCad.zip) · [Circuit notes and cable guide](kicad/README.md)

![A2 mixer with the balance and VCA controller and stereo sends](panels/B-MIX-A2-rack.png)

A standalone six-channel stereo mixer can grow in two directions. Add a send bank to the right for three more stereo destinations. Add another row below for six more stereo inputs. The optional B:CV on the left controls the six local channels.

| Module | Width | KiCad project | Schematic | Panel |
|---|---:|---|---|---|
| B:MIX · 6 stereo channels, main and phones | 10 HP | [B-MIX](kicad/B-MIX/B-MIX.kicad_pro) | [14 sheets](kicad/B-MIX/B-MIX.pdf) | [A2](panels/B-MIX-A2.svg) |
| B:SEND · 6 × 3 stereo sends | 14 HP | [B-SEND](kicad/B-SEND/B-SEND.kicad_pro) | [11 sheets](kicad/B-SEND/B-SEND.pdf) | [Send](panels/B-SEND-14HP.svg) |
| B:CV · balance and VCA commands | 8 HP | [B-CV](kicad/B-CV/B-CV.kicad_pro) | [10 sheets](kicad/B-CV/B-CV.pdf) | [Control](panels/B-CV-8HP.svg) |

**A2.4 is a lean, factorized clean-audio architecture built around pure `OPA1679` + `SSI2164` Class AB (`20 kΩ`, ~100 dB 6-channel bus SNR) + `TLV9064` control, using just 46 unique passive/semi BOM lines across all three modules.** Every `B:MIX` channel uses exactly **1× `OPA1679` quad** (two pure inverting `68 kΩ` inputs + two `20 kΩ` `SSI2164` I/V converters) and **1× `TLV9064` quad** (single-gang `B10k` level buffer, asymmetric clickless mute buffer, and two `G = 2.00` log-domain `VC` summers giving `~0.07 dB` typical L/R tracking with `SSI2164`), with half-wave `4.7 kΩ`-isolated input meters, differential `20 kΩ`/`47 kΩ` `UP` links (per-receiver `100 Ω` + `10 pF C0G`, `< −115 dB` simulated crosstalk target), a simple AC-coupled headphone stage (`Dual A10k -> OPA1688 SOIC-8 -> 22 Ω / 0.5 W -> TRS`), `470 Ω / 0.5 W` fixed unity outputs (no master level pot), and MOSFET (`SI2307CDS`/`SI2304DDS`) polarity protection + ferrite/electrolytic bulk filtering. `B:CV` uses **1× `TLV9064` quad per channel** (`6` op-amp ICs total, 0 idle sections) for `−50 dB` hard pan and `−99 dB` exponential VCA control.

**Schematic ready for 4-layer prototype layout.** See [hardware preparation](PREPARATION.md) and [1:1 fit study](kicad/Checks/fit.svg). Plan roughly **~145 mA on `+12 V`** and **~85 mA on `−12 V`** idle per B:MIX, and **~25 mA on `+12 V`** per B:CV. Hardware build, physical fit, and analogue bench measurements are still pending.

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

From this directory, run `python3 kicad/Checks/verify.py` with KiCad 10 installed. Run `python3 kicad/Checks/operating_points.py` with ngspice to exercise the audio, TEMP, peak indicator, phase-margin and supply models. The KiCad check exports fresh netlists from temporary project copies and checks panel references, signal paths and the ideal control law. See the [verification notes](kicad/README.md#verification) for configuration. The [linked routing model](kicad/Checks/linked.py) runs separately with ngspice in a scratch directory. It includes loaded 10 kΩ send pots and link resistances. [Recorded results](kicad/Checks/results.txt) cover 3,360 control points and 5,200 routing comparisons.

## Regenerate the design

The source generators use Python 3 and the standard library. Run each with a new output directory. Both refuse to overwrite an existing directory, so edits made in KiCad are preserved.

```sh
python3 tools/generate_kicad.py ../tmp/mixers-cad
python3 tools/generate_panels.py ../tmp/mixers-panels
```

The first command rebuilds the project files, schematics, local symbol libraries, library tables and generator metadata, and copies candidate footprints from [the shared library](../hardware/Panel.pretty/). The second rebuilds the three front SVGs and combined centres table. Review changes against the checked-in projects before updating PDFs, checks or archives. The panel style derives from the [B:RAID design family](https://github.com/cgestes/bartinstruments/tree/9a3b78a30e3ed14c6deba0d5e11b3d62f1b16175/MATRIX%20MIXER/rev2.1).
