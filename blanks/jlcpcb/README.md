# Blanks de dingue · JLCPCB

From the repository root, run `python3 tools/gerbers.py blanks` to build the local upload ZIPs. The links below open the job folders. Upload one intact ZIP per job with its matching BOM and CPL for assembly.

[Find a ZIP by either face](../README.md#all-designs) · [Compare all 19 blanks](../prototypes/finishes.html) · [1 HP close-up](one-hp.png) · [Shared test coupon](../production/coupons/finish-coupon/hatch/)

![Gold hatch and black relief on Magnet and La vie c'est bam bam](finishes.png)

Both editions use the same order settings. Choose a design and **one ZIP** from either [01 · Gold hatch](../production) or [03 · Black relief](../production). The difference is in the copper and solder mask artwork. Each ZIP is one board with artwork on both sides.

- **01 · Gold hatch** uses exposed gold for thin strokes and diagonal gold lines in broad fills. The nominal stripes are 0.22 mm wide on a 0.64 mm pitch. This is the more legible choice in dim rack lighting.
- **03 · Black relief** keeps the original gold highlights. Other copper stays under black mask, where it may be almost invisible until lit at an angle. There is no orange copper ink.

The offline comparison reads geometry from the plotted layers. The selector lists both faces of each blank. Change the light and click a panel to magnify both versions together. The lighting, colours and relief are illustrative. No physical sample has been inspected.

[Convection](../prototypes/finishes.html#convection) is the reverse of **Incinerator, 10 HP**. [Compression](../prototypes/finishes.html#compression) is the reverse of **Compactor, 12 HP**. Each ZIP is named after its front face. [Compare both reverses](../prototypes/finishes.html#convection-compression) or [open the PNG](convection-compression.png).

## Ordering

Use **Single PCB**, one design, **2-layer FR-4, 1.6 mm, 1 oz, black solder mask, white silkscreen on both faces and ENIG**. Choose no added marks and enable production file confirmation. Order bare boards without assembly. Each production ZIP includes six artwork layers, the outline and one metric NPTH drill file. Leave the ZIP intact.

[Finish coupon preview](sample/finish-coupon/front-back.png) · [Order the coupon first](../production/coupons/finish-coupon/hatch/). It measures 40.3 × 43 mm. Tilt the second swatch marked CU. The left half has covered copper and the right half has gold hatching. Compare them against the mask-only patch on the left and the solid gold and white patches on the right. Check the three groups of four bars at each line width. The covered copper bars may disappear head-on. The reverse samples crossings at actual size.

Suggested fabrication note for the order

> Reversible decorative Eurorack faceplate. All isolated copper, solder mask openings and white artwork on both sides are intentional. Please preserve both designs and the non-plated mounting holes or slots. Please contact me before changing the artwork or adding marks.

Review both sides of the production files for clipped lettering, removed isolated features, filled mask openings, marks and the correct non-plated holes or slots. JLCPCB lists [standard mask, legend and routing capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), [KiCad drill export settings](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9), [board marking options](https://jlcpcb.com/help/article/how-to-mark-on-pcb) and [production file confirmation](https://jlcpcb.com/help/article/how-to-confirm-the-production-file).

## Big Kick and Shockwave · 2 HP

Choose [gold hatch J1.1](../production/faceplates/big-kick-2hp/hatch/) or [black relief J3.1](../production/faceplates/big-kick-2hp/relief/). Each ZIP contains both faces of one 9.80 × 128.50 mm blank. [Compare the finishes](../prototypes/finishes.html#big-kick-2hp).

These revisions replace the four-hole J1 and J3 boards. The two Ø3.40 mm non-plated holes sit at x = 2.42 mm and y = 3.00 and 125.50 mm from the upper left of Big Kick. They appear on the right when Shockwave faces out. Check screw head clearance next to neighbouring panels.

## Three individual 1 HP boards

| Front / reverse | Gold hatch | Black relief |
|---|---|---|
| Arc / Corona | [Arc J1](../production/faceplates/arc-1hp/hatch/) | [Arc J3](../production/faceplates/arc-1hp/relief/) |
| Chain / Weave | [Chain J1](../production/faceplates/chain-1hp/hatch/) | [Chain J3](../production/faceplates/chain-1hp/relief/) |
| Pulse / Echo | [Pulse J1](../production/faceplates/pulse-1hp/hatch/) | [Pulse J3](../production/faceplates/pulse-1hp/relief/) |

Upload each chosen strip separately. Each is a single 4.80 × 128.50 mm rectangle with two round Ø3.40 mm NPTH holes centred at x = 2.40 mm and y = 3.00 and 125.50 mm from the top. Each has 0.70 mm of material either side of the holes before manufacturing tolerances. Check for overhanging screw heads or washers and avoid overtightening. There are no tabs, rails or scored lines. The Rev A frame in the parent folder depends on fabricator-added supports and is for OSH Park only.

JLCPCB lists a 3 × 3 mm minimum for 1.6 mm FR-4 and [manual review for high aspect ratios](https://jlcpcb.com/help/article/pcb-dimensions). Confirm acceptance of the long narrow boards before committing to a batch. All blanks are 128.5 mm tall. Allowing for the standard ±0.20 mm routing tolerance, the JLCPCB editions use 4.8 mm for 1 HP and 91.1 mm for 18 HP. Other nominal widths match [the original table](../README.md#rev-a-files). Mounting centres remain on the 5.08 mm rail grid.

## Verification and rebuilding

[Gold hatch checks](01-hatch/checks.json) · [Black relief checks](03-relief/checks.json) · [Coupon checks](sample/checks.json)

Each build runs KiCad DRC, reopens each ZIP and checks the perimeter, NPTH file, mounting grid, face orientation and agreement with the prepared polygons. The additional geometry checks use 0.153 mm for copper, 0.150 mm for mask and white ink, 0.150 mm between ink and mask openings, and 0.50 mm around board edges and holes. All decorative openings must have copper underneath. On signed faces, the plots must retain all 12 characters in MODUL.ARCORE, including the dot, with at least 0.20 mm of space between glyphs and all six letter counters open. These are local design checks. Factory review, physical fit and finish remain unverified.

Use the [same dependencies as Rev A](../README.md#editing-and-rebuilding). From the parent folder run the following in that Python environment. The build reuses the approved SVGs. A fresh output directory protects any direct KiCad edits.

~~~sh
python build_jlcpcb.py --output /tmp/blanks-jlc
python build_jlcpcb.py --output /tmp/blanks-jlc --check-only
python compare_finishes.py --folder /tmp/blanks-jlc
~~~

For one board, add the argument pair --variant 01-hatch or --variant 03-relief and the selection --only arc-1hp to the build command. Omit --output and --folder to use this directory. The PNG screenshots at the top level record examples of the viewer, independently of the generated board proofs.
