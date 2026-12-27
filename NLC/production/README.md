# Ordering the A0 modules from JLCPCB

Run `python3 tools/gerbers.py NLC` from the repository root. Each module has two flat factory uploads.

1. Upload `UPLOAD-<module>-electronics-A0-PROTOTYPE.zip` as the PCB Gerber ZIP.
   Two layers, 1.6 mm FR-4, Bottom SMT assembly.
2. Upload `<module>-BOM.csv` and `<module>-CPL.csv` for assembly. Review the
   exact part matches, stock and attrition.
3. Check IC pin 1 and diode cathodes in the final JLC engineering placement
   preview against the module's `output/pdf/assembly-B.pdf` and
   `output/pcba/placement-audit.json`. Vendor DFM and placement approval have
   not been performed.
4. Order `UPLOAD-<module>-faceplate-A0-PROTOTYPE.zip` separately as a bare two-layer,
   1.6 mm panel: opaque black mask, white legend, ENIG; no front order marking.
5. Hand-fit the parts in the module's `output/pcba/manual-assembly.csv` and
   `hardware.csv` after reflow. Keep NSL-32 vactrols out of reflow and board
   cleaning. Leave DNPs empty.

All ten modules have zero JLCPCB sourcing holds. On Beat Freqs, U3
(TI CD40193BNSR, SO-16-208mil, Mouser 595-CD40193BNSR) is excluded from
factory BOM/CPL with no stencil paste for manual soldering after reflow.
Catalogue observations are dated 2026-12-22/23, not reservations. Check actual
order quantities/spares and JLCPCB Basic/Extended feeder selections.

The 2026-12-23 revision uses C4410 (1k, 1206, 0.25 W) at all 77 applicable
output resistors. See [the revision and checks](../OUTPUT-RESISTORS-1206.md).

All ten are unbuilt engineering prototypes. CAD checks passed; physical fit,
power-up, current, timing/audio, thermals and repeatability remain unqualified.

## Factory jobs

| Module | Assembly | Separate bare front |
|---|---|---|
| [beat-freqs](../modules/beat-freqs/README.md) | [PCB, BOM and CPL](boards/beat-freqs/) | [Faceplate](faceplates/beat-freqs/) |
| [bindubba](../modules/bindubba/README.md) | [PCB, BOM and CPL](boards/bindubba/) | [Faceplate](faceplates/bindubba/) |
| [bongo-fury](../modules/bongo-fury/README.md) | [PCB, BOM and CPL](boards/bongo-fury/) | [Faceplate](faceplates/bongo-fury/) |
| [choral-generator](../modules/choral-generator/README.md) | [PCB, BOM and CPL](boards/choral-generator/) | [Faceplate](faceplates/choral-generator/) |
| [divide-and-conquer](../modules/divide-and-conquer/README.md) | [PCB, BOM and CPL](boards/divide-and-conquer/) | [Faceplate](faceplates/divide-and-conquer/) |
| [hypster](../modules/hypster/README.md) | [PCB, BOM and CPL](boards/hypster/) | [Faceplate](faceplates/hypster/) |
| [lets-splosh](../modules/lets-splosh/README.md) | [PCB, BOM and CPL](boards/lets-splosh/) | [Faceplate](faceplates/lets-splosh/) |
| [razors](../modules/razors/README.md) | [PCB, BOM and CPL](boards/razors/) | [Faceplate](faceplates/razors/) |
| [triple-sloth](../modules/triple-sloth/README.md) | [PCB, BOM and CPL](boards/triple-sloth/) | [Faceplate](faceplates/triple-sloth/) |
| [valmorification](../modules/valmorification/README.md) | [PCB, BOM and CPL](boards/valmorification/) | [Faceplate](faceplates/valmorification/) |
