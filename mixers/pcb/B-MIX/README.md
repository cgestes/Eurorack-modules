# B:MIX A2.10 · Routed 4-Layer Two-Board Stack (Single-Side JLCPCB PCBA)

Native KiCad 10 routed PCB stack derived directly from [mixers/kicad/B-MIX/B-MIX.kicad_sch](../../kicad/B-MIX/B-MIX.kicad_sch) (A2.9 circuit + A2.10 bench test pads: 448× 0402 passives, `U710` = `LM2903B`, `J703` at `x = 28.05 mm`, OUT L/R LEDs at `y = 106.40 mm`, plus 20 rear bare-copper test pads `TP1`–`TP8`, `TP11`–`TP22` on `B-MIX-main B.Cu`). Upstream schematics remain untouched; `build_bmix_stack.py` leaves A2.9's `Stack` sheet (`J709`–`J712`) out when splitting and connects the two boards via our `H1`–`H4` 1×16 P2.00 mm stack headers.

## Architecture & Single-Side JLCPCB PCBA Split

Both boards share the exact **49.08 × 110.00 mm** (10 HP, ≤ 110 mm Eurorack rail height) 4-layer stackup (`F.Cu` / `In1.Cu` solid unbroken `GND` plane / `In2.Cu` signal & rail routing with `GND` copper pour / `B.Cu`) and mate via four single-row **1×16 P2.00 mm** vertical headers/sockets (`H1`–`H4`, 64 pins total, 0.000 mm pin-to-pin alignment) plus two matched M2.5 spacer mounting holes (`MH1` at `(29.0, 26.0)` mm and `MH2` at `(29.0, 90.0)` mm, 0.000 mm alignment).

| Board | Dimensions | Layers | JLCPCB Single-Side PCBA | Hand-Soldered Parts |
|---|---:|---:|---|---|
| [B-MIX-control](control/B-MIX-control.kicad_pro) | 49.08 × 110.00 mm | 4 | **`B.Cu` only — 168 SMT parts** (input RF/AC filters, mute debounce `U703`/`U705`, pot filters, all LED drivers `U702`/`U707`/`Q101`–`Q702`, Overload `U710 LM2903B`/`U711`, Headphones `U709`) | **`F.Cu`**: 28 THT panel controls (all 59 plated slots lengthened to `2.10 × 1.00 mm` / `2.30 × 1.10 mm` per `41bf2fa`) + 16 front 0402 LEDs (marked `G`/`R`)<br>**`B.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin headers (`Samtec TW-16-04-G-S-365-120`) |
| [B-MIX-main](main/B-MIX-main.kicad_pro) | 49.08 × 110.00 mm | 4 | **`F.Cu` only — 352 SMT parts** (`U101`–`U601` OPA1679, `U102`–`U602` TLV9064, `U708` Main Sum, `U712` L78M05ABDT-TR, MOSFET reverse-polarity protection, VCA/CV/summing passives, all bypass caps) | **`B.Cu`**: **3× Thonk `SSI2164`** (`U701`, `U704`, `U706`, SOIC-16 1.27 mm) + 5× rear IDC headers (`J704`–`J708`) + 20 bare-copper rear test pads (`TP1`–`TP8`, `TP11`–`TP22`, no part/paste)<br>**`F.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin sockets (`Samtec SQT-116-01-F-S`) |

Moving the LED drivers, overload peak detector, and OPA1688 headphone stage onto `B-MIX-control B.Cu` keeps high-current LED and headphone return currents physically separated from the Main audio summing nodes and `SSI2164` inputs, while keeping both boards 100% single-side Economic PCBA. Headphone `±12A` rails cross at the bottom of `H4` (pins 13–16, flanked by `GND`) directly beside `FB701`/`FB702` and `U709`, keeping `U709` supply runs short (`+12A` 31.7 mm, `-12A` 20.5 mm on Control) and isolated from Channel 1.

## Rear Bench Test Pads (`B-MIX-main B.Cu`, A2.10)

All 20 nets present on `B-MIX-main` are brought to **1.50 mm round bare-copper pads** (`TestPoint:TestPoint_Pad_D1.5mm`, `B.Cu` + `B.Mask` only, zero solder paste, excluded from BOM and CPL) on the rear of `B-MIX-main`, directly reachable on an assembled, powered module out of the case. Every pad has `>= 1.32 mm` edge-to-edge clearance from all other exposed copper (PTH pins, `SSI2164` pads, and other test pads), stays clear of the `J708` power cable keepout, and is labeled with both its `TP` reference and horizontal one-direction net name on `B.Silkscreen`.

`TP9` (`Headphones_PH_L`) and `TP10` (`Headphones_PH_R`) exist only on `B-MIX-control` and do not cross `H1`–`H4`; per owner direction no header pins were added and the front-panel headphone jack `J703` serves as those two test points.

| Ref | Net | Rear Label | Pad (mm) | Position `(x, y)` mm | Ref | Net | Rear Label | Pad (mm) | Position `(x, y)` mm |
|---|---|---|---|---:|---|---|---|---|---:|
| TP1 | `+12A` | `+12A` | 1.50 | `(16.95, 96.40)` | TP13 | `Channel_2_VC_L` | `VC2L` | 1.50 | `(35.18, 29.70)` |
| TP2 | `-12A` | `-12A` | 1.50 | `(17.00, 5.85)` | TP14 | `Channel_2_VC_R` | `VC2R` | 1.50 | `(31.69, 20.56)` |
| TP3 | `+5C` | `+5C` | 1.50 | `(30.33, 51.13)` | TP15 | `Channel_3_VC_L` | `VC3L` | 1.50 | `(28.20, 46.28)` |
| TP4 | `GND` | `GND` | 1.50 | `(17.96, 27.25)` | TP16 | `Channel_3_VC_R` | `VC3R` | 1.50 | `(18.27, 36.93)` |
| TP5 | `Supply_RAW_P` | `RAW_P` | 1.50 | `(31.14, 92.20)` | TP17 | `Channel_4_VC_L` | `VC4L` | 1.50 | `(33.06, 52.49)` |
| TP6 | `Supply_RAW_N` | `RAW_N` | 1.50 | `(32.64, 100.20)` | TP18 | `Channel_4_VC_R` | `VC4R` | 1.50 | `(35.66, 47.46)` |
| TP7 | `BUS_L` | `BUS_L` | 1.50 | `(7.20, 96.71)` | TP19 | `Channel_5_VC_L` | `VC5L` | 1.50 | `(8.21, 85.99)` |
| TP8 | `BUS_R` | `BUS_R` | 1.50 | `(23.70, 89.19)` | TP20 | `Channel_5_VC_R` | `VC5R` | 1.50 | `(29.06, 69.90)` |
| TP11 | `Channel_1_VC_L` | `VC1L` | 1.50 | `(37.26, 14.75)` | TP21 | `Channel_6_VC_L` | `VC6L` | 1.50 | `(32.44, 86.20)` |
| TP12 | `Channel_1_VC_R` | `VC1R` | 1.50 | `(14.26, 7.61)` | TP22 | `Channel_6_VC_R` | `VC6R` | 1.50 | `(26.49, 90.42)` |

*(Coordinates are measured from board top-left origin `(0, 0)` on the `49.08 × 110.00 mm` outline.)*

## Ordering & Assembly Files

- **4-layer Gerbers + Excellon drills (ready to upload)**:
  - [B-MIX-control-A2.10-PROTOTYPE.zip](output/fabrication/B-MIX-control-A2.10-PROTOTYPE.zip)
  - [B-MIX-main-A2.10-PROTOTYPE.zip](output/fabrication/B-MIX-main-A2.10-PROTOTYPE.zip)
- **JLCPCB Single-Side PCBA BOM & CPL (SMT side only, comma-separated designators, 100% LCSC part numbers from `mixers/tools/board/parts.py`, numbered-pad-fitted JLCPCB CPL origins & rotations `< 0.21 mm` fit error; test pads excluded)**:
  - Control (`Bottom` side): [B-MIX-control-JLCPCB-BOM.csv](output/jlcpcb-pcba/B-MIX-control-JLCPCB-BOM.csv) · [B-MIX-control-JLCPCB-CPL-bottom.csv](output/jlcpcb-pcba/B-MIX-control-JLCPCB-CPL-bottom.csv)
  - Main (`Top` side): [B-MIX-main-JLCPCB-BOM.csv](output/jlcpcb-pcba/B-MIX-main-JLCPCB-BOM.csv) · [B-MIX-main-JLCPCB-CPL-top.csv](output/jlcpcb-pcba/B-MIX-main-JLCPCB-CPL-top.csv)
- **Hand-soldered parts lists** (including exact `10.00 mm` Samtec stack connectors and `2× 10 mm M2.5` standoffs):
  - [B-MIX-control-HAND-SOLDER-BOM.csv](output/jlcpcb-pcba/B-MIX-control-HAND-SOLDER-BOM.csv)
  - [B-MIX-main-HAND-SOLDER-BOM.csv](output/jlcpcb-pcba/B-MIX-main-HAND-SOLDER-BOM.csv)
- **Assembly PDFs & 3D Renders**:
  - [output/pdf/](output/pdf/) (front & mirrored rear assembly drawings + schematics)
  - [preview/](preview/) (`B-MIX-control-top.png`, `B-MIX-control-bottom.png`, `B-MIX-main-top.png`, `B-MIX-main-bottom.png`, and per-layer copper SVGs)

## Verification Summary (all passing, 0 violations)

| Check | B-MIX-control | B-MIX-main | Evidence |
|---|---:|---:|---|
| Native KiCad 10 ERC | 0 errors, 0 warnings | 0 errors, 0 warnings | [control-erc](validation/B-MIX-control-erc.json) · [main-erc](validation/B-MIX-main-erc.json) |
| Native KiCad 10 DRC (`--schematic-parity --refill-zones`) | 0 violations, 0 unconnected, 0 parity | 0 violations, 0 unconnected, 0 parity | [control-drc](validation/B-MIX-control-drc.json) · [main-drc](validation/B-MIX-main-drc.json) |
| Merged routed-PCB netlist vs `mixers/kicad/B-MIX` (excl. `J709`–`J712` / `H1`–`H4`, plus 20 `TP*`) | 212 + 360 = 572 circuit parts, 354/354 multi-pin nets exact | + 20 bare-copper rear `TP*` verified | [stack-netlist-equivalence.json](validation/stack-netlist-equivalence.json) |
| Routed track length & vias | 2929.0 mm, 491 vias (`313` GND, `5.80/cm²`) | 7158.3 mm, 761 vias (`307` GND, `5.69/cm²`) | Verified on final saved boards |
| Grounding & return vias (`audit.py`) | Max empty circle `4.4 mm` (`0.0%` > 5 mm), `1/156` sig vias > 3 mm (median `1.36 mm`) | Max empty circle `5.9 mm` (`0.1%` > 5 mm), `48/401` sig vias > 3 mm (median `1.77 mm`) | Audited with `audit.py` |
| Outward-polygon via-in-SMD-pad (`>= 0.15 mm` hole-to-pad) | PASS (491 vias, min `0.150 mm`) | PASS (761 vias, min `0.150 mm`) | [control-checks](validation/B-MIX-control-layout-checks.json) · [main-checks](validation/B-MIX-main-layout-checks.json) |
| Solid unbroken `In1.Cu` GND plane + `In2.Cu` GND pour | PASS (0 non-GND tracks on `In1.Cu`, 313/313 GND vias filled) | PASS (0 non-GND tracks on `In1.Cu`, 307/307 GND vias filled) | Layout checks JSON |
| Single-side JLCPCB PCBA enforcement | PASS (168 SMT strictly on `B.Cu`, min SMT pad-to-edge `2.56 mm`) | PASS (352 SMT strictly on `F.Cu`, 20 rear bare-copper TPs with 0 paste & `>= 1.32 mm` exposed-copper gap) | Layout checks JSON |
| Plated slots (`>= 2.0×` width per `41bf2fa`) | PASS (59/59 slots, `2.10 × 1.00` / `2.30 × 1.10 mm`, min ratio `2.091`) | N/A | Verified on final saved board & `check_panel_parts.py` |
| Power rail trunks, raw entry & copper drop (`audit.py`) | `0.50 mm` rails (`+12A` `4.93 mV`, `-12A` `2.62 mV`, `+5C` `5.46 mV`) | `RAW_P` `1.20 mm` `In2.Cu` + `0.70 mm` `F.Cu` (`9.6×`, `0.78 mV`), `RAW_N` `1.10/0.80/0.75 mm` (`20.0×`, `0.51 mV`), `Q703-S` `0.62 mm` (`11.4×`), `Q704-S` `0.80 mm` (`21.4×`), `-12A` drop `10.29 mV` (halved via `0.72 mm` 1 oz `B.Cu` express spine), `+12A` `9.98 mV` | Audited with `audit.py` |
| Silkscreen references (`>= 0.80 mm`, `0` hidden, `0` on pads, `<= 2` directions/side) | `47` refs (`28` `F.SilkS` + `19` `B.SilkS`, including `H1`–`H4`) | `63` refs (`35` `F.SilkS` + `8` `B.SilkS` + `20` `TP*`) + `20` horizontal `B.SilkS` net labels; `H4` clear | Audited with `audit.py` & 3D renders |
| Analog summing & stereo isolation | `OUT_L`/`OUT_R` `0.35 mm` clearance | Zero changes to summing/feedback/VCA-input nets (Ch A/C summing `113.2 mm` max `12.9 mm`, VCA IN `97.1 mm` max `11.3 mm`, Ch B/D I/V `208.2 mm` max `23.1 mm`) | Audited on final boards |
| IC supply bypass proximity | 8 caps, avg `1.70 mm` (max `2.52 mm`) | 28 caps, avg `1.67 mm` (max `2.00 mm`); `C726` GND via improved `2.31 → 1.61 mm` | Layout checks JSON |
| 64-pin stack mating + 2× M2.5 spacer holes (`H1`–`H4`, `MH1`–`MH2`) | `0.00000 mm` max misalignment | — | Verified on final saved boards |
| Rear `-12V` silkscreen & front LED `G`/`R` marks | `1.00 mm` `G`/`R` marks on all 8 LED pairs | Mirrored `-12V` outside `J708` at `(43.5, 114.43)` mm; `1.00 mm` silkscreen | Verified in DRC & 3D renders |

## Prototype Build & Dry-Fit Notes

- **Stack spacing (`H1`–`H4` & `MH1`–`MH2`)**: `C712` and `C715` (`47 µF / 25 V` electrolytics on `B-MIX-main F.Cu`) are 5.4 mm tall. The specified 2.00 mm mating pair—**4× `Samtec SQT-116-01-F-S`** (`6.35 mm` female socket on Main `F.Cu`) + **4× `Samtec TW-16-04-G-S-365-120`** (`3.65 mm` insulator male header on Control `B.Cu`)—sets an exact **10.00 mm** board-to-board spacing, matched by **2× 10 mm M2.5 hex standoffs** at `MH1`/`MH2`, clearing `C712`/`C715` plus opposite-side passives by `> 3.6 mm`.
- **Panel mechanical fit (A2.9 + `41bf2fa`)**: With `J703` at `x = 28.05 mm`, OUT L/R LEDs (`D702`, `D705`, `D704`, `D706`) centered at `y = 106.40 mm`, and all 59 jack/pot plated slots lengthened to `2.10 × 1.00 mm` / `2.30 × 1.10 mm`, all potentiometers sit straight at `0°` with zero overhang past the `49.08 × 110.00 mm` PCB or 10 HP panel boundary.
- **JLCPCB CPL verification**: Every multi-pin IC, transistor, diode, regulator (`U712` = `C58069` `L78M05ABDT-TR` at `0°`, `Q704` = `C727384` `SI2306BDS-T1-E3` at `180°`, `U710` = `C110543` `LM2903DGKR` at `90°`), and polarized electrolytic (`C712`/`C715`) is fitted directly against JLCPCB's EasyEDA numbered-pad geometry (`< 0.21 mm` max error), and BOM designators are comma-separated. Confirm orientation visually in JLCPCB's 3D assembly preview before checkout.
- **JLCPCB stock & Basic/Preferred swaps**: `Q704` (`C727384`, Vishay `SI2306BDS-T1-E3`) and `U710` (`C110543`, TI `LM2903DGKR`) replace the low-stock A2.9 picks, and `10p` (`C32949`), `68p` (`C14441`), `220n` (`C16772`), `4u7` (`C29823`), and `U712` (`C58069`, `L78M05ABDT-TR`) use Basic/Preferred JLCPCB parts while leaving schematics, footprints, placement, and routing untouched (`Q703` stays Vishay `C141561` `SI2307CDS`).
- **Negative rail electrolytic (`C715`)**: Pin 1 (`+`) connects to `GND` and Pin 2 (`−`) connects to `-12A`; double-check orientation before power-up.
- **0.1% resistors**: Use 0.1% tolerance in the 68 kΩ, 20 kΩ, 10 kΩ Main Sum, and gain-control sum positions as specified in [mixers/kicad/README.md](../../kicad/README.md).
- **Reproduce**:
  ```sh
  python3 mixers/tools/build_bmix_stack.py
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 mixers/tools/place_bmix_stack.py
  python3 NLC/scripts/autoroute.py /path/to/freerouting-2.6.0.jar mixers/pcb/B-MIX/control/B-MIX-control.dsn mixers/pcb/B-MIX/control/B-MIX-control.ses --router.fanout.max_passes=3 --router.autorouter.max_passes=60 --router.optimizer.enabled=false
  python3 NLC/scripts/autoroute.py /path/to/freerouting-2.6.0.jar mixers/pcb/B-MIX/main/B-MIX-main.dsn mixers/pcb/B-MIX/main/B-MIX-main.ses --router.fanout.max_passes=3 --router.autorouter.max_passes=60 --router.optimizer.enabled=false
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 mixers/tools/finish_and_verify_bmix.py
  ```
