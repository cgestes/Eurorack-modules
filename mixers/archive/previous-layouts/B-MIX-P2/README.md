# Doseur A2.9 / P2 · Factory assembly trial

> Archived layout. Use [Doseur P5](../../../modules/doseur/README.md) for new builds. Run historical rebuilds in a separate checkout.

[Compare assembly costs](Cost.html) · [Cost preview](Cost.png) · [Batch estimates](Cost.csv) · [Assembly check results](Validation.json)

For this layout, choose **Economic Face and Standard Engine** to hand-fit 19 SMT parts. [P3](../B-MIX-P3/README.md) allows Economic assembly on both boards with the same hand work. Standard on both boards takes care of those LEDs too. All options keep the same audio circuit, stack and panel.

![The Face rear, Engine front and Engine rear on removable rails](Preview.png)

## Two separate orders

Use one factory ZIP for each board. Add the BOM and CPL from the same row for the chosen service. The PCBs are already framed with one design each. Select one copy per panel, 1.6 mm rigid FR4. Confirm the assembler accepts the existing tooling and the one-up carrier before paying. No files have been submitted.

| Factory upload | Assembly | Factory placements | Component files |
|---|---|---:|---|
| [Face Gerbers and drills](../../../production/archive/doseur-p2-face/) · 2 layers | **Economic**, bottom | 136 | [BOM](../../../production/archive/doseur-p2-face/Economic/BOM.csv) · [CPL](../../../production/archive/doseur-p2-face/Economic/CPL.csv) |
| [Face Gerbers and drills](../../../production/archive/doseur-p2-face/) · 2 layers | Standard, both sides | 152 | [BOM](../../../production/archive/doseur-p2-face/Standard/BOM.csv) · [CPL](../../../production/archive/doseur-p2-face/Standard/CPL.csv) |
| [Engine Gerbers and drills](../../../production/archive/doseur-p2-engine/) · 4 layers | Economic, top | 251 | [BOM](../../../production/archive/doseur-p2-engine/Economic/BOM.csv) · [CPL](../../../production/archive/doseur-p2-engine/Economic/CPL.csv) |
| [Engine Gerbers and drills](../../../production/archive/doseur-p2-engine/) · 4 layers | **Standard**, both sides | 384 | [BOM](../../../production/archive/doseur-p2-engine/Standard/BOM.csv) · [CPL](../../../production/archive/doseur-p2-engine/Standard/CPL.csv) |

For editing only, open the KiCad [Face](Face/Face.kicad_pcb) or [Engine](Engine/Engine.kicad_pcb). Use the [P1 panel centres](../B-MIX/Panel-map-P1.csv). The [unframed P1 stack](../B-MIX/README.md) remains the source for all board parts and routing.

## Cost of a five-mixer batch

| Face | Engine | Assembly per mixer | Hand SMT per mixer |
|---|---|---:|---:|
| Economic | Economic | $20.72 | 152 |
| Standard | Economic | $31.40–34.69 | 136 |
| Economic | Standard | $34.06–37.35 | 19 |
| Standard | Standard | $44.74–51.31 | 3 |

These are estimated assembly service charges in USD. The low and high figures exclude and include the listed rigid-board fixtures respectively. Each distinct SKU counts once per board. The model uses [JLCPCB's rates](https://jlcpcb.com/help/article/pcb-assembly-price) for setup, stencils, feeders and SMT joints. It counts all Extended parts as chargeable. Any [Preferred Extended exemptions](https://jlcpcb.com/help/article/pcb-assembly-faqs) can reduce Economic fees. It assumes the candidate tiers in [parts.csv](../../../shared/tools/pcba/parts.csv). Recheck library status, feeder count, any fixture charges and solder-joint counts against the live quote.

Parts, spares, attrition, bare PCBs, packing, taxes, shipping, optional services and hand work are extra. The calculator assumes one Face and one Engine per mixer and only the selected automatic placements. At larger quantities the one-time fees spread over more boards.

## Before approving placement

- Review the [Face drawing](Face/Face-assembly.svg) and [Engine drawing](Engine/Engine-assembly.svg) at high zoom. Top and bottom drawings face the observer. The bottom drawing is mirrored. CPL coordinates on both sides use the same top-view lower-left carrier origin in millimetres. Angles are native KiCad positions normalized to 0–359 degrees. Part-specific rotation offsets may still be necessary in the [supplier preview](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly).
- Check pin 1 on every IC, SOT-23 and DPAK, BAS70-05 common cathode on pin 3, LED cathode on pad 1, and both electrolytics. C712 positive is on +12A and C715 positive is on ground. The candidate green LED is low-voltage yellow-green. Assess both colours behind the panel at actual meter currents.
- Confirm all 42 candidate SKUs, especially LM2903BIDGKR, the two Vishay MOSFETs, the 6.3 × 5.4 mm electrolytics and both 0.5 W resistor values. Source availability and feeder tiers can change. Keep 22 Ω and 470 Ω outputs rated at 0.5 W. Retain the C0G or NP0 dielectric on the audio and feedback capacitors.
- Consult [Hand-fit.csv](Hand-fit.csv) for each board. Rows marked “Both tiers” are always required. Include “Economic only” for a board receiving single-side placement. Confirm stencil paste is omitted for hand-fit parts. Every mixer needs three [Thonk SSI2164s](https://www.thonk.co.uk/shop/ssi2164/) at U701, U704 and U706 plus 37 through-hole parts including Thonk controls, jacks, switches and headers. Fit these after depanelizing. Check cable orientation and the marked −12 V end of J708.
- Remove both rails, dress the six bridges flush and check dimensions before fitting the panel. Dry-fit both connectors, lead lengths, LED apertures, pot washers and plugs. Physical fit, electrical behaviour, headphone heating and audio quality still need prototype tests.

## Carrier and verification

JLCPCB lists a [70 × 70 mm Standard minimum](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Each 49.73 × 110 mm PCB becomes 81.73 × 110 mm during assembly. Two 14 mm rails with 2 mm routed separations carry three 1 mm [fiducials](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) per side, 2 mm mask openings and three 1.152 mm unplated [tooling holes](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order). Each breakaway bridge uses five 0.6 mm holes on 0.95 mm centres. No routing crosses a bridge.

P2 preserves placements, original pad nets, track segments and vias. The only copper changes are the tooling marks and ground fill at the break lines. Validation includes native KiCad DRC with refill and split-board schematic parity, independent via-hole clearance checks, a conservative [component-spacing screen](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components), footprint and track comparisons against the checked P1 files, matched placement and BOM lists, and confirmation of 1,325 machine-placed pads against Gerber flashes. The drill files and fiducial apertures are checked separately. No supplier-side DFM review has been run.

## Rebuild

From `mixers/`, the following commands regenerate the P2 files using KiCad 10 on macOS. Save any local edits first. The two preview PNGs are static review snapshots.

```sh
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 shared/tools/pcba/carrier.py
for board in Face Engine; do
  kicad-cli pcb drc --refill-zones --save-board --all-track-errors --exit-code-violations \
    -o "/tmp/B-MIX-P2-$board.rpt" "archive/previous-layouts/B-MIX-P2/$board/$board.kicad_pcb" || exit 1
done
"$kp" shared/tools/pcba/order.py
```
