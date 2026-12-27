# Doseur sourcing and feeder costs · 23 December 2026

For matching quantities, the [six-board order](../production/sets/doseur-set/README.md) removes **20 of 43 paid feeder loads**. One BOM row covers every use of a JLCPCB code on the panel. This keeps the original footprints, performance grades, placement rotations and hand assembly. For unequal quantities, the [individual orders](../README.md#individual-orders) remain available.

## Cost per complete set

One set is a Doseur P5, a Send P2 and a CV P2. Prices are in USD for fitted SMT parts and Economic assembly. The last column shows how much extra the combined batch could cost in bare PCBs and other charges before it loses its advantage over the revised individual orders.

| Sets | [Previous orders](Doseur-costs-e9e13c8.csv) per set | Revised separate per set | Combined per set | Combined saving per batch vs revised separate |
|---:|---:|---:|---:|---:|
| 5 | $76.95 | $75.83 | **$62.58** | $66.27 |
| 10 | $57.24 | $56.11 | **$46.81** | $93.04 |
| 20 | $44.35 | $43.22 | **$38.61** | $92.17 |

[Price and stock breakdown for all 49 codes](Doseur-costs.csv). Prices use the listed quantity breaks for each order, before minimum buys or overage. Batch savings use unrounded totals. Both options pay for six designs and 2,403 joints per set. At [JLCPCB's published rates](https://jlcpcb.com/help/article/pcb-assembly-price), the combined order saves $61.40 on feeders and $3.06 on stencils. Buying the shared parts together saves another $1.81, $28.58 or $27.71 for batches of 5, 10 or 20.

| Order | Placements | Basic | Extended (Preferred) | Paid loads | Loading fee per batch |
|---|---:|---:|---:|---:|---:|
| Doseur | 520 | 20 | 5 | 18 | $55.26 |
| Send | 238 | 13 | 1 | 14 | $42.98 |
| CV | 211 | 8 | 1 | 11 | $33.77 |
| Three separate orders | 969 | 41 | 7 | 43 | $132.01 |
| One combined order | 969 | 21 | 5 | 23 | **$70.61** |

Each order costs $8.18 per design including setup, $1.53 for a stencil, $3.07 per ordinary Extended code and $0.0016 per SMT joint. [Basic and Extended (Preferred) incur no Economic loading fee](https://jlcpcb.com/help/article/pcb-assembly-faqs). The combined panel occupies 438.19 cm², 8.6% more than the three separate panels together. Get quotes including the correct [different-design charges](https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra) for the bare boards. Front panels, hand parts, labor, options, shipping and taxes are also excluded. Check stock, tier changes and placement preview before checkout.

## Which loads disappear

Seven codes appear in all three orders, saving 14 loads. Six appear in Doseur and Send, saving six more. The remaining ten codes occur in just one module each. The 23 lines below cover all 43 original charges.

The [JLCPCB parts library](https://jlcpcb.com/parts/basic_parts/) search covered 351 Basic and 1,235 Preferred codes. The two filters were paginated independently and deduplicated by JLCPCB code. Every current order code was checked against that list and its own listing. All had sufficient listed stock for 20 sets at fitted quantities. No fee-free replacement met all the existing footprint, value, rating and performance requirements.

| Fitted part | JLCPCB code | Orders using it | Why the load remains |
|---|---|---|---|
| 10 kΩ 0.1% | C190095 | All | C25744 is 1%. Only the previously approved positions use it. |
| 20 kΩ 0.1% | C705630 | All | C25765 is 1%. Keep precision networks at 0.1%. |
| 100 kΩ 0.1% | C852472 | All | C25741 is 1%. Keep precision networks at 0.1%. |
| 10 µF 25 V X7R | C39232 | All | No 1210 MLCC in either fee-free tier. |
| 47 µF 25 V electrolytic | C970677 | All | No matching 6.3 × 5.4 mm aluminum can. |
| SI2307CDS | C141561 | All | Keep the qualified P-channel protection part. C10487 is a different 20 V device. |
| TLV9064IDR | C388176 | All | No equivalent rail-to-rail quad in SOIC-14. |
| 470 Ω 0.5 W | C137212 | Doseur, Send | No 1206 match at 0.5 W. C23179 is 0603, 0.1 W. |
| 47 nF X7R | C107020 | Doseur, Send | No 0402 match. Retain the timing capacitor pending bias data. |
| BAS70-05 | C194653 | Doseur, Send | C22466366 uses SOT-323. C7502689 is rated 40 V against 70 V. |
| LM2903DGKR | C110543 | Doseur, Send | C7955 uses SOIC-8. These lands require VSSOP-8. |
| OPA1679IPWR | C2057264 | Doseur, Send | No matching TSSOP-14 quad audio amplifier. |
| SI2306BDS | C727384 | Doseur, Send | Keep the qualified N-channel protection part. |
| 150 pF C0G | C301964 | Doseur | C1527 uses X7R at 10%. These sites require C0G at 5%. |
| 1.2 nF C0G | C3010430 | Doseur | No 1.2 nF match in 0402. |
| 22 Ω 0.5 W | C859157 | Doseur | C17958 allows 0.25 W. |
| 68 kΩ 0.1% | C5266108 | Doseur | C36871 is 1%. |
| OPA1688IDR | C206212 | Doseur | Preserve the SOIC-8 headphone driver and its output capability. |
| 47 kΩ 0.1% | C351697 | Send | C25792 is 1%. Cheaper Extended candidates also lose the 10 ppm/°C grade. |
| 200 kΩ 0.1% | C7431048 | CV | C25764 is 1%. |
| 2.2 kΩ 125 mW | C7209894 | CV | At the [66.12 mW clamp limit](../modules/doseur-cv/README.md), C25879 exceeds its 62.5 mW rating. |
| BAS70-04 | C389351 | CV | Preferred C7502687 permits higher leakage. |
| BAS70-06 | C8651 | CV | Preferred C22466364 permits higher leakage. |

The two Preferred HJC parts have the right pinouts. Their [BAS70-04](https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8755882808944672768) and [BAS70-06](https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8755882544174903296) sheets allow 200 nA at 50 V and 25 °C and specify a 125 °C junction limit. The current [Nexperia BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf) and [BAS70-06](https://assets.nexperia.com/documents/data-sheet/BAS70-06.pdf) specify 100 nA and 150 °C. The HJC sheet takes precedence over the lower leakage in the C7502687 listing.

## Parts savings in both order options

Three same-grade Extended substitutions cut another $5.57 per five sets versus the previous separate BOMs. These substitutions alone leave the feeder count unchanged. The [shared sourcing table](../shared/tools/p5/sourcing.csv) applies to P5 and both P2 expanders. P4 retains its historical catalog.

| Sites per set | Previous → current | Preserved specification | Unit price at five sets |
|---|---|---|---:|
| 5 rail capacitors | C700527 → [Samsung C39232](https://jlcpcb.com/partdetail/C39232) | 1210, 10 µF, 25 V, X7R, ±10% | $0.3079 → $0.1010 |
| 12 RF capacitors | C106998 → [Walsin C301964](https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588946161356967936) | 0402, 150 pF, 50 V, C0G, ±5% | $0.0042 → $0.0024 |
| 24 resistors | C852889 → [Viking C5266108](https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8756457465808596992) | 0402, 68 kΩ thin film, ±0.1%, 25 ppm/°C, 62.5 mW, 50 V | $0.0295 → $0.0271 |

[Samsung's characteristic curve](https://product.samsungsem.com/mlcc/CL32B106KAJNNN.do) suggests about 7.4 µF typical under 12 V bias. All five positions are rail bypasses with a parallel 47 µF electrolytic. The 11 mm nominal gap minus the 2.70 mm maximum capacitor height leaves 8.30 mm at Doseur C716 and Send C706/C709. Allowing 2 mm for opposing leads leaves 6.30 mm at Doseur C713 and CV C704. Check actual stack clearance and rail noise under load on the first build.
