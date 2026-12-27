# Rastouille X · 4 HP

[Play the X patch](../../prototypes/Rastouille-X.html) · [JLCPCB PCB](../../production/boards/rastouille-x/bare) · [JLCPCB fit plate](../../production/faceplates/rastouille-x) · [Upload notes](../../JLCPCB.md)

X adds four bipolar MOD knobs and two independently detected 16-bit CV inputs to the [16 HP Rastouille](../rastouille/README.md). Plug X into Core J6 with the [14-way harness](../rastouille/hardware/Harness.csv). This socket takes X or J. The [Mini X](../mini-x/README.md) uses a different cable and circuit.

## Hardware

- Open the [S7.5 X electrical project](hardware/Rastouille-X/Rastouille-X.kicad_pro) and [4 HP fit plate](hardware/Rastouille-X-Face/Rastouille-X-Face.kicad_pro).
- [Print the trial plate at 100%](../rastouille/hardware/review/X-fit.pdf). Check the actual pots, plugs and cable routing before assembly.
- Review the [combined schematic](../rastouille/hardware/review/Rastouille-S7.5.pdf), [BOM](../rastouille/hardware/BOM.csv) and [copper viewer](../rastouille/hardware/review/Rastouille-routing.html). The host contains the signal conditioning, plug detectors and edge memory.
- The [shared S7.5 hardware scripts](../rastouille/hardware/README.md#reproduce) build and test the pair together. The [browser build](../rastouille/README.md#reproduce) generates both players. The PCB is routed and awaits bench testing.

## Try it

Select **X · Split chord**. Move CV5, then insert CV6 at zero volts. Watch the normalled source change. Assign individual knobs to CV5, CV6 or a +1 V manual reference. Double-click a knob to centre it.
