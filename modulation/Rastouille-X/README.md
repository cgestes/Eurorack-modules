# Rastouille X · 4 HP

[Play the X patch](Rastouille-X.html) · [JLCPCB PCB](JLCPCB_UPLOAD/UPLOAD-Rastouille-X-S7.5-PCB.zip) · [JLCPCB fit plate](JLCPCB_UPLOAD/UPLOAD-Rastouille-X-S7.5-Face-FIT.zip) · [Upload notes](../JLCPCB.md)

X adds four bipolar MOD knobs and two independently detected 16-bit CV inputs to the [16 HP Rastouille](../Rastouille/README.md). Plug X into Core J6 with the [14-way harness](../Rastouille/hardware/Harness.csv). This socket takes X or J. The [Mini X](../Mini-Rastouille-X/README.md) uses a different cable and circuit.

## Hardware

- Open the [S7.5 X electrical project](hardware/Rastouille-X/Rastouille-X.kicad_pro) and [4 HP fit plate](hardware/Rastouille-X-Face/Rastouille-X-Face.kicad_pro).
- [Print the trial plate at 100%](../Rastouille/hardware/review/X-fit.pdf). Check the actual pots, plugs and cable routing before assembly.
- Review the [combined schematic](../Rastouille/hardware/review/Rastouille-S7.5.pdf), [BOM](../Rastouille/hardware/BOM.csv) and [copper viewer](../Rastouille/hardware/review/Rastouille-routing.html). The host contains the signal conditioning, plug detectors and edge memory.
- The [shared S7.5 hardware scripts](../Rastouille/hardware/README.md#reproduce) build and test the pair together. The [browser build](../Rastouille/README.md#reproduce) generates both players. The PCB is routed and awaits bench testing.

## Try it

Select **X · Split chord**. Move CV5, then insert CV6 at zero volts. Watch the normalled source change. Assign individual knobs to CV5, CV6 or a +1 V manual reference. Double-click a knob to centre it.
