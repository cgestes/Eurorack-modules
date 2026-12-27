# Doseur A2.10 / P4 R3 · Economic assembly

> Archived layout. Use [Doseur P5](../../../modules/doseur/README.md) for new builds. Run historical rebuilds in a separate checkout.

**Build Face R3 and Engine R3 together.** R3 keeps the R2 stack pinout. Seven [stack contacts](Core/Stack.csv) changed from P4 at `438395d`. A pre-R2 Face would connect the headphone wipers to ±12 V. Check the R3 marking on both boards before applying power. The [10 HP panel](../B-MIX/B-MIX-P1.svg), 572 A2.9 circuit parts and 1,532 circuit pin assignments are unchanged.

## Before ordering

**Use the revised Face ZIP with 59 longer plated slots.** The 45 jack slots measure 2.10 × 1.00 mm and the 14 Alpha bracket slots measure 2.30 × 1.10 mm. Both exceed [JLCPCB’s 2:1 minimum](https://jlcpcb.com/capabilities/pcb-capabilities) and leave at least 0.25 mm of nominal copper around each opening. The order check reads the drill tool and G85 endpoints from the ZIP and compares each slot’s dimensions and centre against the hand-fit list.

**Dry-fit the controls before soldering.** The [4ms and VCO comparisons](../../../../hardware/README.md#eurorack-footprint-references) confirm the single Alpha bracket centres and mono jack contact positions. Each Alpha slot extends 0.25 mm farther at each end than the [nominal PCB opening](../../../../hardware/README.md#potentiometer-bracket-geometry), with the same width and centre. Check that the brackets seat and align the shafts and jacks with the panel before tacking them in place.

**Order by JLCPCB part number.** The schematic values and BOM comments retain the A2.9 lookup names. The [parts list](../../../shared/tools/pcba/parts.csv) and [catalog](Catalog.csv) identify the actual components. The 22 December 2026 stock check found 43,374 of Q704 and 15,604 of U710. Confirm stock, stackup, tooling and panel handling in the live quote. No inventory is reserved.

| Board | BOM comment | Order part | JLCPCB |
|---|---|---|---|
| Engine Q704 | SI2304DDS | Vishay SI2306BDS-T1-E3 | [C727384](https://jlcpcb.com/partdetail/C727384) |
| Engine U710 | LM2903B | TI LM2903DGKR | [C110543](https://jlcpcb.com/partdetail/C110543) |
| Engine U712 | L78M05CDT | ST L78M05ABDT-TR | [C58069](https://jlcpcb.com/partdetail/C58069) |
| Engine | 10p C0G | CL05C100JB5NNNC | [C32949](https://jlcpcb.com/partdetail/C32949) |
| Face | 220n | CL05B224KO5NNNC | [C16772](https://jlcpcb.com/partdetail/C16772) |
| Face and Engine | 4u7/50V X7R | 1206B475K500NT | [C29823](https://jlcpcb.com/partdetail/C29823) |
| Engine | 68p C0G | CL05C680JB5NNNC | [C14441](https://jlcpcb.com/partdetail/C14441) |

Keep Vishay SI2307CDS-T1-GE3 (C141561) on Q703. U710 has wider offset and input bias limits than the B version. Check the peak light threshold and response to short pulses on the prototype.

## Factory files

Use two separate [single-sided Economic](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) jobs. Upload each Gerber ZIP with the BOM and CPL on the same row. The filtered stencils in the ZIPs omit the 16 LEDs and three VCAs fitted by hand. The editable KiCad projects retain their regular paste layers.

| Board | Gerbers and drills | Factory placements | Factory data | Hand parts | Assembly map |
|---|---|---:|---|---:|---|
| Face, two layers | [Face-P4-Gerbers.zip](../../../production/archive/doseur-p4-face/) | 147 bottom | [BOM](../../../production/archive/doseur-p4-face/Economic/BOM.csv) · [CPL](../../../production/archive/doseur-p4-face/Economic/CPL.csv) | 46 | [Face](Face/Face-assembly.svg) |
| Engine, four layers | [Engine-P4-Gerbers.zip](../../../production/archive/doseur-p4-engine/) | 373 top | [BOM](../../../production/archive/doseur-p4-engine/Economic/BOM.csv) · [CPL](../../../production/archive/doseur-p4-engine/Economic/CPL.csv) | 10 | [Engine](Engine/Engine-assembly.svg) |

Both carriers are 63.73 × 110 mm, one design per carrier, 1.6 mm green FR4. Two 5 mm rails and two 2 mm gaps replace the previous 14 mm rails and 2 mm gaps. The finished boards are 49.73 × 110 mm.

The [service estimate](Cost.csv) uses [JLCPCB’s fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) and the [Preferred exemption](https://jlcpcb.com/help/article/pcb-assembly-faqs). The two orders have 8 and 15 chargeable feeders. Six fewer loads at $3.07 save $18.42 per batch because both boards use the 4u7. A further $15.35 correction reflects the existing Preferred 150k, 470k, 56k and 6k8 parts, with 470k on both boards. Estimated assembly is $94.17 for two mixers or $100.37 for five, excluding PCBs, components, mechanical hardware, shipping and taxes.

![P4 R3 KiCad model views of the trimmed boards](Preview.png)

**Check the [placement preview](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly) before releasing assembly.** CPL positions use the lower-left carrier origin in top view. Angles use the fitted side. The [templates](../../../shared/tools/pcba/jlc-pads.json) correct 13 Face and 25 Engine angles relative to KiCad. Confirm bottom mirroring, pin 1, diodes, Q704, U710 and U712. Check C712 positive at +12A and C715 positive at ground.

The new supplier footprints were checked against the [JLCEDA](https://lceda.cn/) and [EasyEDA](https://easyeda.com/) official library previews. The four capacitors retain their footprint IDs. U712 at 0° has pin 1 on +12A, pin 3 on +5C and supplier tab 4 on KiCad pad 2 (GND). The tab pad centres differ by 0.434 mm because the two land patterns use different lengths. Both lead contact outlines and the full tab contact fit the board lands.

## Probe access and routing in R3

[Numbered probe map](Test-points.svg) · [Probe centres and full KiCad net names](Core/Test-points.csv)

Check the boards from above before fitting the panel and mating the stack. For powered tests of the complete circuit, use an extension fixture that preserves both 36-pin rows and their orientation. The Engine top faces the gap between the boards. The Face top faces the panel. Coordinates start at the upper left of each trimmed board, with X right and Y down. The CPL origin includes the rails.

| Pads | Board | What to measure |
|---|---|---|
| TP1–TP4 | Engine | +12A, −12A, +5C and ground |
| TP5–TP6 | Engine | RAW_P and RAW_N at the input, before Q703 and Q704 |
| TP7–TP8 | Engine | BUS_L and BUS_R |
| TP9–TP10 | Face | PH_L and PH_R at J703, after the 22 Ω resistors |
| TP11–TP22 | Engine | VCA control voltages in channel order, left then right. Odd is left. |

All 22 are exposed top pads without paste. TP6 uses 1.0 mm near J708. The other 21 use 1.5 mm. The channel instances keep the local values `VC_L` and `VC_R`. The schematic sheet path identifies the channel. The BOM, CPL and fitted parts are unchanged from `cd4e2b3`. No dedicated ESD parts were added. The series resistors and RC networks remain as in A2.9.

| Board | Track mm, R2 → R3 | Vias, R2 → R3 | Ground vias, R2 → R3 | Printed refs, top / back | Test pads |
|---|---:|---:|---:|---:|---:|
| Face | 2,687.77 → 2,698.17 | 168 → 269 | 59 → 160 | 46 / 21 | 2 |
| Engine | 5,856.47 → 5,886.11 | 480 → 617 | 149 → 283 | 55 / 5 | 20 |

The added 101 Face and 134 Engine stitches each enter ground fills on at least two layers. On a 0.5 mm grid over the outer ground pours, the largest distance to a ground via or pin fell from 14.9 to 5.0 mm on Face and from 11.5 to 4.9 mm on Engine. Two Face signal vias on C705.1 and Q702.E moved by less than 0.6 mm. Previously 119 of 352 signal layer changes were over 3 mm from a return. All 87 Face and 265 Engine changes are now within 2.985 and 2.864 mm respectively. Geometric proximity does not establish return impedance.

RAW_P and Q703 source tracks are 0.80 mm on In2.Cu and at least 0.50 mm on F.Cu. Three pairs of 0.50/0.25 mm vias replace the single transitions. Two nearby control traces at U502 detour around the wider feeds. The headphone outputs still run directly to J703 on the back. The two probe branches leave its pins on the front and measure 6.25 and 4.14 mm.

## Earlier routing changes through R2

![Actual routing at U501, U704 and J703](Routing.png)

| Measured quantity | P4 at `438395d` | P4 R2 |
|---|---:|---:|
| Face track length / vias | 2,581.77 mm / 134 | 2,687.77 mm / 168 |
| Engine track length / vias | 6,058.21 mm / 480 | 5,856.47 mm / 480 |
| Face ground vias | 19 | 59 |
| Headphone wipers L / R | 56.69 / 48.56 mm | 17.73 / 15.40 mm |
| Headphone outputs PH_L / PH_R | 63.37 / 61.63 mm | 2.65 / 8.52 mm |
| Pot inputs HPT_L / HPT_R | 65.54 / 36.32 mm | 6.44 / 10.01 mm |
| Longest SSI2164 input | 3.17 mm | 3.57 mm |
| Nearest factory pad to SSI2164 pad | 0.59 mm | 1.03 mm |
| Longest checked bypass or VCA ground return | 1.38 mm rounded up | 0.87 mm rounded up |

The slot revision after `e36e6df` moves only two traces. A 0.07 mm shift on `Net-(R417-Pad1)` clears J302.S on B.Cu and a 0.10 mm shift on `OK_R` clears J502.S on F.Cu. That slot change preserved component and via positions and the Engine layout.

**Headphones.** U709, C707, C708, C734, C735 and R745–R750 moved to Face B.Cu. R751 belongs to the overload circuit. HPT_L/R are the pot feeds after the 56 kΩ resistors. PH_L/R drive J703 after the 22 Ω resistors. All six paths stay on Face. J709/J711 pins 34–36 carry BUS_L, ground and BUS_R. J710/J712 pins 31–35 carry ground, +12A, ground, −12A and ground. U709 has two 1.80 mm bypass links. Its supply branches start at the filtered rails.

**VCAs and separation.** All 12 compensation links are 1.30 mm. The 12 VCA inputs, 24 channel inverting nodes and two main summing nodes remain on Engine F.Cu without vias. The latter two groups reach 15.76 and 18.97 mm. Gaining 0.44 mm of solder clearance raised the VCA input length check from 3.5 to 3.6 mm. U501.9 and C502.2 no longer run alongside each other. At edge gaps up to 0.45 mm, the longest parallel segment on CV6L/R is 0.20 mm. C705.1 against POST2R, RF6L/R, UPMR against UP_REF and D706-A against PEAK5 have zero parallel overlap by this test. [Measurements](Core/Validation.json) cover straight tracks on the same layer. Channel separation and mute leakage require bench tests.

**Returns and heat.** Engine In1.Cu has one ground region. Face retains two layers. R3 reduces the longest ground pad to nearest ground hole centre from 3.74 to 2.87 mm. Opposite-layer ground still has gaps. The output returns share Face ground. Measure headphone bleed into quiet inputs.

All 36 [bypasses](Core/Bypass.csv) use the IC side, within 2.20 mm. After removing the 0.22 mm supply stubs in memory, the 0.50 mm feeds still reach all shared loads. U712 has eight 0.50/0.25 mm thermal vias with centres 0.60 mm outside the tab. The check verifies continuous copper to the tab and inner plane. At 12 V in, the [typical current model](../../../shared/circuits/Checks/operating_points.py) gives roughly 28 mA load and 6 mA regulator current, about 0.27 W idle. Eight extra 2 mA LED loads would bring that estimate to 0.38 W. Check actual dissipation with all meters active in the case.

## Assembly sequence

1. **Remove rails before through-hole work.** Support the board and cut the tabs without bending the ceramics. The minimum Engine distance from a full 4.6 mm bridge to a reflow part envelope is 2.51 mm. Some components remain close to the ordinary board edge. Seven perforation rows are 0.20 mm inside the edge. Three on the right of Face sit 0.13 mm outside to clear pots. The two left Engine rows at panel y = 51.25 and 98 mm sit 0.50 mm outside to clear J705/J707. Dress all remnants flush and check the 49.73 mm finished width.
2. **Fit the [manual parts](Hand-fit.csv).** On Engine, solder the three SSI2164s first under magnification, pin 1 upper right in front view. Inspect before adding the seven headers. IDC joints can be as close as 0.57 mm to a small part. Trim stack tails for rear cable clearance. Check J708 with the −12 V end up. On Face, solder J709 and J710 before the 16 LEDs. J710 is 0.57 mm from the nearest LED pad. Green goes above red, with pad 1, the cathode, on the left. Test polarity before adding the controls.
3. **Support the pair.** Use two [Samtec SSQ-136-01-G-S sockets](https://www.digikey.com/en/products/detail/samtec-inc/SSQ-136-01-G-S/1110583) on Face and two [TSW-136-07-G-S headers](https://www.digikey.com/en/products/detail/samtec-inc/TSW-136-07-G-S/1101291) on Engine. Their 8.51 and 2.54 mm insulators give a nominal 11.05 mm gap. Match J709 to J711 and J710 to J712. Fit insulating M2 hardware in the two 2.2 mm cutouts at panel coordinates (30.40, 25.90) and (36.15, 105.45) mm. Use round heads and standoffs no more than 4 mm in diameter. Allow for the actual mated gap with 11 mm spacers and shims as needed. The tightest centre-to-part envelope is 2.398 mm. Dry-fit without preload. Hardware is additional to the 56 soldered parts.
4. **Dry-fit the panel.** Allow for solder tails opposite U712 and the two 5.4 mm electrolytics C712 and C715. The latter leave nominally 5.65 mm to the other PCB. Check Thonk Alpha vertical T18 B100k singles and dual A10k, DW9 ON-OFF-(ON), PJ301M12 mono jacks and PJ366ST stereo jack against the actual panel before completing solder joints. J703 is at x = 28.05 mm. The output LED pairs are centred at y = 106.40 mm.
5. **Bench test.** Check resistance to ground before using a current-limited supply. Load headphones with dummy resistors. Measure U712 temperature, rail modulation and LED pickup. Sweep gain and check VCA stability. Drive channel 2 right, terminate channel 3 at unity and compare POST2R with U301 pin 1 and POST3L at 1, 10 and 20 kHz. Repeat with clipping, and check channel 5 separation with a closed mute.

## Verification and rebuild

[Core checks](Core/Validation.json) · [Carrier and order checks](Validation.json) · [Routing tests](../../../shared/tools/stack/audio.py) · [Face PCB](Face/Face.kicad_pcb) · [Engine PCB](Engine/Engine.kicad_pcb)

KiCad 10.0.5 passed ERC and zone-refilled DRC with all track errors and schematic parity on both bare boards and both carriers. Zero violations, opens, parity issues or vias in SMT pads. Minimum hole-edge to SMD land gaps are 0.2849 mm on Face and 0.2750 mm on Engine. Both 36-pin rows agree at every position. An independent comparison with the A2.9 XML from `f6d910d` matched all 572 circuit parts and 1,532 pins, plus 144 connector pins in the local R2 order and the 22 new A2.10 probe assignments. The order checks cover board hashes, track and via identity, spacing, tooling, mount cutouts, plated slots, 1,293 machine pad positions, 1,296 stencil apertures, BOM/CPL agreement and ZIP integrity.

The 127 reference fields use 0.80 mm height and 0.15 mm strokes at 0° or 90° on the component side. The three former under-chip labels have been removed. The [production checks](../../../shared/tools/stack/production.py) compare text boxes with pad and Fab body bounds. Find small passives on the assembly maps. The J705–J707 pin-1 triangles approach J711 round lands. Exact segment-to-circle spacing including the ink stroke is about 0.137 mm at six lands. Their rectangular bounds overlap but the ink clears copper. Check the supplier’s mask and legend preview. No IDC footprint was edited.

Run from `mixers/`. The parity command builds temporary per-board schematics from the shared parent, then runs native KiCad checks without modifying the saved boards.

```sh
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 shared/tools/pcba/check_economic.py
"$kp" ../hardware/check_panel_parts.py archive/previous-layouts/B-MIX-P4/Face/Face.kicad_pcb
BMIX_ECONOMIC=P4 "$kp" shared/tools/stack/parity.py \
    archive/previous-layouts/B-MIX-P4/Face/Face.kicad_pcb archive/previous-layouts/B-MIX-P4/Engine/Engine.kicad_pcb
```

To rebuild, run `"$kp" shared/tools/pcba/economic.py --revision P4` with a C++17 compiler available. This replaces the P4 board files, assembly maps, reports and order files. The probe map is generated from the validated coordinates and carrier boards. The two PNG views and catalog are snapshots. Hardware fit, supplier acceptance and audio performance remain unverified.
