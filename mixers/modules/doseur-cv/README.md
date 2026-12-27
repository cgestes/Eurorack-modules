# Doseur CV P2 · 8 HP balance and VCA controller

Run `python3 tools/gerbers.py doseur-cv-set` from the repository root to create the electronics ZIP. [Faceplates](../../production/README.md) are separate bare jobs.

[Factory files](../../production/sets/doseur-cv-set) · [Machine BOM](../../production/sets/doseur-cv-set/BOM.csv) · [Top placement](../../production/sets/doseur-cv-set/CPL.csv) · [Build guide and schematic](Build.pdf) · [Hand assembly](Hand-fit.csv)

[Separate front panel files](../../production/faceplates/doseur-cv) · [Front and hardware](../../docs/panels/PREPARATION.md) · [Front checks](FrontPanel/Validation.json)

[Face](Face/Face.kicad_pcb) · [Engine](Engine/Engine.kicad_pcb) · [Order panel](Panel/Panel.kicad_pcb) · [KiCad schematic](Schematic/B-CV.kicad_pro) · [Rear view](Rear.png) · [Validation](Validation.json)

Prototype for Doseur P5.1. The A2.11 circuit at `278a948` supplies 231 parts and 604 pins. P2 adds four stack connectors and 18 test pads. 170 passives use the smaller P5 footprints. The P1 stack, cable pinout, probe positions and front-panel geometry are unchanged.

## Changes since P1

P2 addresses the [two CV findings](../../docs/reviews/Doseur-P5-P1.md). Use the P2 Gerbers, BOM and CPL together. Estimated typical draw on +12 V rises from 33 to 43 mA. The −12 V pins remain open.

- The [sourcing review](../../docs/Sourcing.md) selects Samsung C39232 at C704 and retains the Nexperia clamp diodes.
- R102, R202, R302, R402, R502 and R602 use [Yageo AC0402FR-7W2K2L](https://www.digikey.com/en/products/detail/yageo/AC0402FR-7W2K2L/19913155), 2.2 kΩ ±1%, 0402, **125 mW**. Keep [C7209894](https://jlcpcb.com/partdetail/C7209894) on all six sites. At −12 V, minimum resistance and zero clamp drop, each dissipates at most 66.12 mW before thermal derating.
- R707 adds a second 470 Ω load across +5C. At 4.75 V the two loads alone draw at least 20.013 mA against a calculated maximum 19.972 mA from six +12 V inputs. Pots and ICs draw additional current. These are powered overload checks. Use 0 to +5 V for normal VCA operation.
- R122 and R123 and their five repeats bias both inputs of the right balance amplifier from +5C. Its nominal output remains `2K + BAL`. The [TI model](Core/Balance.txt) gives 0 V on U101 pin 5 at full left with BAL at −5 V. See the [limits and calculations](../../shared/circuits/README.md#doseur-cv-behaviour).

![Top of the Economic assembly panel](Preview.png)

## Build

One 95.14 × 117 mm panel holds two 39.57 × 110 mm four-layer boards. Specify two designs, 1.6 mm FR4, tented vias and top-only Economic assembly. The left half is Face rear and the right half is Engine front. Tooling uses three 2 mm holes, three 1 mm fiducials 3.85 mm from the edge and nine 5 mm breakaway tabs. A removable top rail supports both boards away from the clamp resistors. The nearest machine-fitted part is 4.50 mm from a tab. Check the preview before paying. Upload the ZIP, BOM and CPL together. Order the decorative PCB front separately.

| Half | Track | Vias | GND vias | Placed | Hand |
|---|---:|---:|---:|---:|---:|
| Face | 495 mm | 213 | 201 | 18 | 20 |
| Engine | 2,444 mm | 334 | 214 | 193 | 4 |

Fit plain 2.54 mm 36-way and 12-way rows. J710 and J712 run across the bottom. Fit 8.5 mm sockets J709 and J710 on Face rear, 2.5 mm male headers J711 and J712 on Engine front. Match square pads at both ends using the [pin map](Core/Stack.csv). No spacers. The nominal 11 mm gap leaves 3.6 mm above a 5.4 mm capacitor opposite a pin trimmed to 2 mm. Dry-fit headers and cables before soldering.

Fit six Thonk Alpha 9 mm T18 single B10k pots and twelve Thonkiconn PJ301M-12 jacks. J701 goes to Doseur J704 over a straight 26-way ribbon. J702 takes Eurorack power. The negative rail is unused. The two clamp types have different pin functions. D101 and its repeats are series pairs. D102 and D103 and their repeats are common-anode pairs. Power pin 1 is the red stripe. Mount all IDC bodies on the rear.

## Routing and checks

The Face clamps the VCA inputs close to the jacks. Each Engine channel keeps one TLV9064 with its feedback networks. All 30 sensitive amplifier input nets stay on one surface with zero vias. The longest measures 12.81 mm. TP1–TP6 cover the supplies, ground, VMID and VKNEE. TP7–TP18 expose the twelve commands.

In2 on Face and In1 on Engine carry only ground. Non-ground vias have a ground return within 2.85 mm. [Rail widths](Core/Engine-Rails.csv) include the sub-0.5 mm local connections. Raw positive input tracks are 0.8 mm. Every [Engine bypass](Core/Engine-Bypass.csv) has a direct component-side connection under 2.10 mm and a ground return within 0.81 mm.

- [x] KiCad ERC, filled-zone DRC, parity on each half and panel, every stack pin and 18 front-panel sites. No open nets.
- [x] Independent exposed-pad drill check, panel-to-half geometry, 48 plated slots, top paste flashes and rear openings. [Probe coordinates](Core/Test-points.csv) use the front-view datum. Minimum gap to exposed copper is 1.65 mm.
- [x] [Field model](Core/Coupling.csv) with supplies included, 2 mm margin and 75 µm lateral mesh. The model omits components, cables and solder mask. The largest simulated coupling from +5C to an amplifier input is 9.90 fF at U101 pin 5, up from a 4.77 fF maximum on P1. Check rail feedthrough on the prototype. See [reproduction](../../shared/tools/expand/README.md).
- [x] [Supplier listings](Core/Stock.csv) checked on 23 December 2026. All [catalog entries](Catalog.csv) showed stock then. Part numbers in BOM govern where schematic family names differ.
- [ ] Recheck stock, preview pin 1 and polarity at JLCPCB, and confirm the panel and slot interpretation. Use the placement pages for small passives and other ambiguous silkscreen references.
- [ ] Verify the gap, ribbon exits and rear probe access on a dry stack. Use a current-limited supply. Confirm the rails, VMID and VKNEE before connecting the mixer.
- [ ] Sweep BAL from 0 to −5 V and back at full left, then to +5 V. Test with VCA open and at 2.5 V. Check U101 pin 5, TP7 and TP8. Record absolute level and recovery. Left command movement during the negative sweep must stay within 5 mV. TI’s model predicts a 49 mV baseline with VCA open, about 1 dB of attenuation. Check all six channels.
- [ ] Check regulator and resistor temperature after stabilization. With the module powered, test current-limited overloads incrementally. Monitor TP2 with all six VCA jacks driven positive. Check the six input resistors under negative drive and verify recovery. Confirm thermal derating and actual rail limits before accepting sustained overloads.
