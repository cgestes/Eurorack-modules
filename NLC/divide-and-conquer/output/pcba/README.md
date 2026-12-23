# DIVIDE & CONQUER — A0 bottom-side PCBA

Prepared for A0 vendor DFM and placement review; not production released.

Extract the [order archive](../../../output/jlcpcb/divide-and-conquer-JLCPCB-A0.zip). Upload `divide-and-conquer-electronics-A0-PROTOTYPE.zip` as the **PCB Gerber ZIP**, then `divide-and-conquer-BOM.csv` and `divide-and-conquer-CPL.csv` for assembly. Order the panel ZIP separately as a bare board. These are matched prototype files, not a production release.

Use **Bottom** SMT assembly, two copper layers, 1.6 mm FR-4. The electronics dimensions fit JLCPCB Economic PCBA's published single-board limits. Choose a supported finish/colour combination (green, lead-free HASL is a conservative prototype choice). No top-side placement is requested. The CPL uses the same absolute origin as the Gerbers, X right / Y up, without mirroring bottom X. Rotation applies the Fabrication Toolkit bottom transform and package corrections; confirm every IC pin 1 and diode cathode in JLCPCB's final engineering placement preview against `../pdf/assembly-B.pdf` and `placement-audit.json`.

`manual-assembly.csv` and `hardware.csv` are for hand assembly **after** reflow. DNP sites and bare test pads are excluded from the factory BOM/CPL. Leave all control holes empty at the factory. Read `../../circuit-review.md` for calibration, deviations and bench checks. A fitted panel, power cable and real rack rails must pass a dry fit. Catalogue stock was checked on 2026-12-22; recheck exact MPNs, stock and the vendor's actual attrition allowance before ordering. The observed stock covers two boards plus five spare parts per BOM line; this is not a stock reservation.

No order has been placed, no vendor DFM or placement preview has been approved, and no board has been bench-qualified.
