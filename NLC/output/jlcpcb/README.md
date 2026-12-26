# Ordering the A0 modules from JLCPCB

There is one archive per module. Extract it first, then:

1. Upload `<module>-electronics-A0-PROTOTYPE.zip` as the PCB Gerber ZIP.
   Two layers, 1.6 mm FR-4, Bottom SMT assembly.
2. Upload `<module>-BOM.csv` and `<module>-CPL.csv` for assembly. Review the
   exact part matches, stock and attrition.
3. Check IC pin 1 and diode cathodes in the final JLC engineering placement
   preview against the module's `output/pdf/assembly-B.pdf` and
   `output/pcba/placement-audit.json`. Vendor DFM and placement approval have
   not been performed.
4. Order `<module>-panel-A0-PROTOTYPE.zip` separately as a bare two-layer,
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
output resistors. See [the revision and checks](../../OUTPUT-RESISTORS-1206.md).

All ten are unbuilt engineering prototypes. CAD checks passed; physical fit,
power-up, current, timing/audio, thermals and repeatability remain unqualified.

## Module order packages

Extract each package; upload only its inner electronics or panel Gerber ZIP.

- [hypster](hypster-JLCPCB-A0.zip)
- [triple-sloth](triple-sloth-JLCPCB-A0.zip)
- [bongo-fury](bongo-fury-JLCPCB-A0.zip)
- [lets-splosh](lets-splosh-JLCPCB-A0.zip)
- [choral-generator](choral-generator-JLCPCB-A0.zip)
- [razors](razors-JLCPCB-A0.zip)
- [valmorification](valmorification-JLCPCB-A0.zip)
- [beat-freqs](beat-freqs-JLCPCB-A0.zip)
- [bindubba](bindubba-JLCPCB-A0.zip)
- [divide-and-conquer](divide-and-conquer-JLCPCB-A0.zip)
