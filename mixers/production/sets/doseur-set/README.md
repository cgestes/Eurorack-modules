# One panel for a complete Doseur set

From the repository root, run `python3 tools/gerbers.py doseur-set` to build the local upload ZIPs. Upload `UPLOAD-doseur-set.zip` with its matching BOM and CPL for full assembly.

[**Factory files**](gerbers/) · [Machine BOM](BOM.csv) · [Top placement CSV](CPL.csv) · [Validation](Validation.json) · [Cost comparison](../../../docs/Sourcing.md)

Each electronics panel yields one Doseur P5.1, one Send P2 and one CV P2. For five complete sets, request **five panels with six different designs each**. Use all three files above together. For different quantities, use the [individual orders](../../../README.md#individual-orders).

The [three front panels](../../../docs/panels/PREPARATION.md) are separate bare PCB orders. Use the P5.1 front with the headphone jack at the right. Match the front to the **DOSEUR P5.1** silkscreen on the Face. Discard older P5 downloads with the headphone jack farther left.

## Quoting and placement

- Select a customer-supplied panel, 191.35 × 236 mm, four layers, 1.6 mm FR-4, standard stackup, green mask, tented vias and **top-only Economic assembly**. The design includes rails and mouse bites. Leave V-cuts off and keep the panel at 1×1.
- Declare all six designs. Confirm JLCPCB accepts the panel, including the 2 mm routed gaps and support rails. The [published limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) cover this size. Supplier review and physical validation remain open.
- Check **969 placements, 49 part codes, 23 ordinary Extended loads**. The five Extended (Preferred) codes and 21 Basic codes qualify for the [Economic waiver](https://jlcpcb.com/help/article/pcb-assembly-faqs). If the quote differs, check the matched codes and quantities before paying.
- Check all rotations in the supplier preview, especially the polarized capacitors, transistors, diode pairs and regulators U1712, U2705 and U3701. Check the six CV clamp resistors use C7209894 at 125 mW. The other 2.2 kΩ parts use C25879 at 62.5 mW.
- The [preview](Preview.png) shows the stacked-board hardware and hand-fitted components where models are available. The BOM and placement CSV define the factory work. There is no bottom stencil or SSI2164 paste.

![Top of the six-board panel](Preview.png)

## Reference key

The **first digit after the letters** in a factory reference identifies the column. Remove this digit to find the original reference in the silkscreen, schematic or build notes. The top row holds all three Faces, already turned over for assembly. Their matching Engines sit directly below.

| Column from left | First digit | Factory → local | Hand assembly |
|---|---:|---|---|
| [Doseur P5.1](../../../modules/doseur/README.md) | 1 | C1713 → C713 | [56 parts](../../../modules/doseur/Hand-fit.csv) |
| [Send P2](../../../modules/doseur-send/README.md) | 2 | C2706 → C706 | [39 parts](../../../modules/doseur-send/Hand-fit.csv) |
| [CV P2](../../../modules/doseur-cv/README.md) | 3 | C3704 → C704 | [24 parts](../../../modules/doseur-cv/Hand-fit.csv) |

Support both sides of each tab when separating the boards. Keep each column together. Follow the individual build notes for header alignment, first power and bench tests.

## Reproduce the order

From `mixers`, use KiCad 10.0.5, its Python and `kicad-cli` on PATH. The [generator](../../../shared/tools/p5/set_order.py) reads the three validated panel projects and order manifests. It builds a temporary KiCad panel and a separate schematic for parity from the production netlists. Keep the directory to inspect the assembled project. Submit only `UPLOAD-doseur-set.zip`, `BOM.csv` and `CPL.csv`.

```sh
work=$(mktemp -d)
"$KICAD_PYTHON" shared/tools/p5/set_order.py "$work"
cmp production/sets/doseur-set/BOM.csv "$work/production/sets/doseur-set/BOM.csv"
cmp production/sets/doseur-set/CPL.csv "$work/production/sets/doseur-set/CPL.csv"
kicad-cli pcb render --zoom 0.9 --quality high --background opaque --width 1500 --height 1750 --output "$work/production/sets/doseur-set/Preview.png" "$work/B-MIX/B-MIX.kicad_pcb"
```

The generated panel retains the source footprints, pads, tracks, vias and zone outlines. Four vertical rails, a top rail and a central crossbar support the six boards. Each rail and crossbar is 5 mm wide. The 31 tabs use the same positions as the individual orders, with a separate tab for each board edge. The two CV end tabs meet the top rail and the crossbar. The extra 7 mm at the top leaves the bottom-left placement origin unchanged. Checks cover schematic parity, all three ERC runs, full panel DRC, via clearance, supplier pad positions and the exported plots. They compare drilled holes, all 161 plated slots, top paste, mask openings, copper flashes and tracks, and legend strokes with the three source ZIPs. ZIP dates and regenerated fill vertices can vary.
