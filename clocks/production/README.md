# Tapage + Nocturne · JLCPCB uploads

From the repository root, run `python3 tools/gerbers.py clocks` to build the local upload ZIPs. The links below open the job folders. Upload one intact ZIP per job with its matching BOM and CPL for assembly.

Upload **each of the four ZIPs separately**. Each is a flat set of Gerbers and Excellon drills for one job. Leave it zipped. For assembly, add only the BOM and CPL on the same row. The editable KiCad archives and the repository ZIP are for source review only.

| Job | Gerber and drill upload | Assembly BOM | Placement CPL | Size in mm |
| --- | --- | --- | --- | --- |
| Tapage electronics | [UPLOAD-tapage-set.zip](sets/tapage-set/) | [BOM](sets/tapage-set/Tapage-M2-BOM.csv) | [CPL](sets/tapage-set/Tapage-M2-CPL.csv) | 115 × 110 |
| Tapage front plate | [UPLOAD-tapage-faceplate.zip](faceplates/tapage/) | Bare PCB | [Plot proof](faceplates/tapage/Tapage-M2-Panel.svg) | 50.5 × 128.5 |
| Nocturne electronics | [UPLOAD-nocturne.zip](boards/nocturne/) | [BOM](boards/nocturne/Nocturne-N1-BOM.csv) | [CPL](boards/nocturne/Nocturne-N1-CPL.csv) | 39.3 × 110 |
| Nocturne front plate | [UPLOAD-nocturne-faceplate.zip](faceplates/nocturne/) | Bare PCB | [Plot proof](faceplates/nocturne/Nocturne-N1-Panel.svg) | 40.3 × 128.5 |

## Electronics

Use 1.6 mm FR-4, four copper layers in GTL / G1 / G2 / GBL order, standard stack-up, tented vias and top-side SMT only. The target is [JLCPCB Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). CPL coordinates are millimetres from the same lower-left origin as the Gerbers and drills. Positive Y points up. All through-hole parts are excluded from assembly. Decline automatic substitutions until polarity and footprint have been verified.

- **Tapage M2** is one customer panel containing **two different designs** and 145 placements. Select the supplied routed panel with mouse bites. Keep its orientation, 5 mm side rails, three fiducials, three tooling holes and 2 mm channels. No extra panelization or V-cut. One panel yields one Engine on the left and one Face on the right, each 49.5 × 110 mm. Separate the boards with a supported cutter and trim the tabs flush before fitting the through-hole parts. Use the [manual parts list](sets/tapage-set/Tapage-M2-Manual.csv) and [assembly maps](../modules/tapage/output/pdf/Tapage-M2-Boards.pdf).
- **Nocturne N1** is one design on a single PCB with 89 placements. The rear is the SMT side. Fit its [manual parts](boards/nocturne/Nocturne-N1-Manual.csv) following the [assembly maps](../modules/nocturne/output/pdf/Nocturne-N1-Boards.pdf). The [EXP-26 ribbon](../modules/nocturne/hardware/Harness.csv) is a separate purchase.

Check JLCPCB's [placement preview](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly) against the [Tapage](sets/tapage-set/Tapage-M2-Review.csv) and [Nocturne](boards/nocturne/Nocturne-N1-Review.csv) pad-1 coordinates. Inspect each IC, diode, transistor and the flex connector J103. **Confirm the cathode on all ten Tapage LEDs D101–D110**. The C2986063 supplier land pattern was unavailable. The CPL keeps KiCad's 90° orientation and the intended cathode sits at the lower pad in the top view. The review and manual CSVs are for inspection only.

## Front plates

Use a separate 1.6 mm, two-layer FR-4 order for each. Select black solder mask, white silkscreen, ENIG, no assembly and no visible factory order number. Check the four mounting slots on each plate and the centred TFT cutout on Tapage. The SVG proofs use the actual plotted regions and apertures. Grey indicates a cutout.

## Prototype status

[Verification report](../fab/verification.json) · [Stock snapshot](../fab/stock-2026-12-26.csv) · [Rebuild instructions](../fab/README.md)

These are unbuilt prototype files. No vendor DFM, placement approval, physical fit, signal integrity, thermal or bench qualification has been completed. Check actual availability and assembly loss allowances when quoting. Dry-fit the panels, display flex, jacks, headers and cable first. The clock runs in the browser. The current [Pico 2 firmware](../modules/tapage/firmware/README.md) is a screen test with outputs disabled.
