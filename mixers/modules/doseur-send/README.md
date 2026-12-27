# Doseur Send P2 · 14 HP stereo send matrix

Run `python3 tools/gerbers.py doseur-send-set` from the repository root to create the electronics ZIP. [Faceplates](../../production/README.md) are separate bare jobs.

[Factory files](../../production/sets/doseur-send-set) · [Machine BOM](../../production/sets/doseur-send-set/BOM.csv) · [Top placement](../../production/sets/doseur-send-set/CPL.csv) · [Build guide and schematic](Build.pdf) · [Hand assembly](Hand-fit.csv)

[Separate front panel files](../../production/faceplates/doseur-send) · [Front and hardware](../../docs/panels/PREPARATION.md) · [Front checks](FrontPanel/Validation.json)

[Face](Face/Face.kicad_pcb) · [Engine](Engine/Engine.kicad_pcb) · [Order panel](Panel/Panel.kicad_pcb) · [KiCad schematic](Schematic/B-SEND.kicad_pro) · [Rear view](Rear.png) · [Validation](Validation.json)

Prototype for Doseur P5.1. The A2.9 circuit at 50dff7c supplies 273 parts and 820 pins. The board adds four stack connectors and 12 test pads. 201 passives use the smaller P5 footprints. The original component values, circuit connections and cable pin numbers are unchanged.

## Changes since P1

P2 moves four resistors per bank (R401–R403 and R425 in bank A) and shifts the UPCR via. The closest exposed copper gap from the RV204, RV205 and RV206 tabs to R401, R501 and R601 grows from 0.224 to 0.501 mm. The export checks for at least 0.50 mm from all 36 tabs to every nearby 0402 land. The circuit, Engine copper, stack and cables are unchanged. The [sourcing review](../../docs/Sourcing.md) selects Samsung C39232 at C706 and C709. **Use the P2 Gerbers, BOM and CPL together.**

![Top of the Economic assembly panel](Preview.png)

## Build

One 156.10 × 110 mm panel holds two 70.05 × 110 mm four-layer boards. Specify two designs, 1.6 mm FR4, tented vias and top-only Economic assembly. The left half is Face rear and the right half is Engine front. Tooling uses three 2 mm holes, three 1 mm fiducials 3.85 mm from the edge and nine 5 mm breakaway tabs. The nearest machine-fitted part is 3.81 mm from a tab. Check the preview before paying. Upload the ZIP, BOM and CPL together. Order the decorative PCB front separately.

| Half | Track | Vias | GND vias | Placed | Hand |
|---|---:|---:|---:|---:|---:|
| Face | 3,481 mm | 475 | 347 | 123 | 32 |
| Engine | 2,687 mm | 444 | 376 | 115 | 7 |

Fit plain 2.54 mm 36-way rows on both sides. Fit 8.5 mm sockets J709 and J710 on Face rear, 2.5 mm male headers J711 and J712 on Engine front. Match square pads at both ends using the [pin map](Core/Stack.csv). No spacers. The nominal 11 mm gap leaves 3.6 mm above a 5.4 mm capacitor opposite a pin trimmed to 2 mm. Dry-fit headers and cables before soldering.

Solder the three red and three green 0402 LEDs on Face front first. Align the cathodes with pad 1. Then fit 18 Thonk Alpha 9 mm T18 dual A10k pots and six Thonkiconn PJ301M-12 jacks. J701 accepts the 24-way Doseur J705 ribbon. J702 passes it to the next send bank. J703 and J704 are the 14-way SUM UP and SUM DOWN links. J705 takes Eurorack power. Power pin 1 is the red stripe. Mount all IDC bodies on the rear.

Use a fine tip on the mounting tabs of RV204, RV205 and RV206. Inspect the nearby summing resistors for solder bridges before applying power. See the [assembly and ROW IN review](../../docs/reviews/Doseur-P5-P1.md).

## Routing and checks

Engine buffers all twelve incoming signals. The three OPA1679 summing stages, 47k networks, feedback capacitors and output jacks stay together on the Face. All 30 sensitive amplifier input nets use zero vias. The longest summing tree is 13.69 mm including its branches. The field model puts UPAR to U401A− at 1.16 fF (P1 was 0.78 fF), UPBR to U501A− at 1.25 fF (P1 was 0.87 fF), UPCR to U601A− at 1.13 fF (P1 was 1.19 fF) and TAP3R to U501C− at 0.82 fF. TP1–TP6 cover power and ground. TP7–TP12 monitor all six downstream buses.

In2 on Face and In1 on Engine carry only ground. Non-ground vias have a ground return within 2.9 mm. [Rail widths](Core/Engine-Rails.csv) include the sub-0.5 mm local connections. The raw inputs use 0.5 to 0.8 mm outer tracks. [Face rails](Core/Face-Rails.csv) feed only the local op-amps. The narrowest 0.22 mm runs keep the ground plane clear of signals. Every [Engine bypass](Core/Engine-Bypass.csv) and [Face bypass](Core/Face-Bypass.csv) has a direct component-side connection under 2.28 mm and a ground return within 0.81 mm.

- [x] KiCad ERC, filled-zone DRC, parity on each half and panel, every stack pin and 27 front-panel sites. No open nets.
- [x] Independent exposed-pad drill check, panel-to-half geometry, 54 plated slots, top paste flashes and rear openings. [Probe coordinates](Core/Test-points.csv) use the front-view datum. Minimum gap to exposed copper is 1.51 mm.
- [x] [Field model](Core/Coupling.csv) with supplies included, 2 mm margin and 50 µm lateral mesh. The model omits components, cables and solder mask. Values are simulated capacitances. See [reproduction](../../shared/tools/expand/README.md).
- [x] [Supplier listings](Core/Stock.csv) checked on 23 December 2026. All [catalog entries](Catalog.csv) showed stock then. Part numbers in BOM govern where schematic family names differ.
- [ ] Recheck stock, preview pin 1 and polarity at JLCPCB, and confirm the panel and slot interpretation. Use the placement pages for small passives and other ambiguous silkscreen references.
- [ ] Independently review and physically verify the gap, ribbon exits and rear probe access. Measure channel bleed, stereo separation, clipping, peak-light feedthrough and linked-row headroom, including with heavily distorted signals.
