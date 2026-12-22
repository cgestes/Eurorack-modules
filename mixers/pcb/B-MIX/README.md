# B:MIX A2.9 · Routed 4-Layer Two-Board Stack (Single-Side JLCPCB PCBA)

Native KiCad 10 routed PCB stack derived directly from [mixers/kicad/B-MIX/B-MIX.kicad_sch](../../kicad/B-MIX/B-MIX.kicad_sch) (A2.9: 448× 0402 passives, `U710` = `LM2903B`, `J703` at `x = 28.05 mm`, OUT L/R LEDs at `y = 106.40 mm`). Upstream schematics remain untouched; `build_bmix_stack.py` leaves A2.9's `Stack` sheet (`J709`–`J712`) out when splitting and connects the two boards via our `H1`–`H4` 1×16 P2.00 mm stack headers.

## Architecture & Single-Side JLCPCB PCBA Split

Both boards share the exact **49.08 × 110.00 mm** (10 HP, ≤ 110 mm Eurorack rail height) 4-layer stackup (`F.Cu` / `In1.Cu` solid unbroken `GND` plane / `In2.Cu` signal & rail routing with `GND` copper pour / `B.Cu`) and mate via four single-row **1×16 P2.00 mm** vertical headers/sockets (`H1`–`H4`, 64 pins total, 0.000 mm pin-to-pin alignment) plus two matched M2.5 spacer mounting holes (`MH1` at `(29.0, 26.0)` mm and `MH2` at `(29.0, 90.0)` mm, 0.000 mm alignment).

| Board | Dimensions | Layers | JLCPCB Single-Side PCBA | Hand-Soldered Parts |
|---|---:|---:|---|---|
| [B-MIX-control](control/B-MIX-control.kicad_pro) | 49.08 × 110.00 mm | 4 | **`B.Cu` only — 168 SMT parts** (input RF/AC filters, mute debounce `U703`/`U705`, pot filters, all LED drivers `U702`/`U707`/`Q101`–`Q702`, Overload `U710 LM2903B`/`U711`, Headphones `U709`) | **`F.Cu`**: 28 THT panel controls (all 59 plated slots lengthened to `2.10 × 1.00 mm` / `2.30 × 1.10 mm` per `41bf2fa`) + 16 front 0402 LEDs (marked `G`/`R`)<br>**`B.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin headers (`Samtec TW-16-04-G-S-365-120`) |
| [B-MIX-main](main/B-MIX-main.kicad_pro) | 49.08 × 110.00 mm | 4 | **`F.Cu` only — 352 SMT parts** (`U101`–`U601` OPA1679, `U102`–`U602` TLV9064, `U708` Main Sum, `U712` L78M05CDT, MOSFET reverse-polarity protection, VCA/CV/summing passives, all bypass caps) | **`B.Cu`**: **3× Thonk `SSI2164`** (`U701`, `U704`, `U706`, SOIC-16 1.27 mm) + 5× rear IDC headers (`J704`–`J708`)<br>**`F.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin sockets (`Samtec SQT-116-01-F-S`) |

Moving the LED drivers, overload peak detector, and OPA1688 headphone stage onto `B-MIX-control B.Cu` keeps high-current LED and headphone return currents physically separated from the Main audio summing nodes and `SSI2164` inputs, while keeping both boards 100% single-side Economic PCBA. Headphone `±12A` rails cross at the bottom of `H4` (pins 13–16, flanked by `GND`) directly beside `FB701`/`FB702` and `U709`, keeping `U709` supply runs short (`+12A` 31.7 mm, `-12A` 20.5 mm on Control) and isolated from Channel 1.

## Ordering & Assembly Files

- **4-layer Gerbers + Excellon drills (ready to upload)**:
  - [B-MIX-control-A2.9-PROTOTYPE.zip](output/fabrication/B-MIX-control-A2.9-PROTOTYPE.zip)
  - [B-MIX-main-A2.9-PROTOTYPE.zip](output/fabrication/B-MIX-main-A2.9-PROTOTYPE.zip)
- **JLCPCB Single-Side PCBA BOM & CPL (SMT side only, comma-separated designators, 100% LCSC part numbers from `mixers/tools/board/parts.py`, numbered-pad-fitted JLCPCB CPL origins & rotations `< 0.40 mm` fit error)**:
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
| Merged routed-PCB netlist vs `mixers/kicad/B-MIX` (excl. `J709`–`J712` / `H1`–`H4`) | 212 + 360 = 572 parts, 354/354 multi-pin nets exact | — | [stack-netlist-equivalence.json](validation/stack-netlist-equivalence.json) |
| Routed track length & vias | 2929.0 mm, 251 vias (73 GND) | 6934.9 mm, 577 vias (137 GND) | Verified on final saved boards |
| Outward-polygon via-in-SMD-pad (`>= 0.15 mm` hole-to-pad) | PASS (251 vias, min 0.150 mm) | PASS (577 vias, min 0.150 mm) | [control-checks](validation/B-MIX-control-layout-checks.json) · [main-checks](validation/B-MIX-main-layout-checks.json) |
| Solid unbroken `In1.Cu` GND plane + `In2.Cu` GND pour | PASS (0 non-GND tracks on `In1.Cu`, 73/73 GND vias filled) | PASS (0 non-GND tracks on `In1.Cu`, 137/137 GND vias filled) | Layout checks JSON |
| Single-side JLCPCB PCBA enforcement | PASS (168 SMT strictly on `B.Cu`, min SMT pad-to-edge 2.56 mm) | PASS (352 SMT strictly on `F.Cu`, min SMT pad-to-edge 1.75 mm) | Layout checks JSON |
| Plated slots (`>= 2.0×` width per `41bf2fa`) | PASS (59/59 slots, `2.10 × 1.00` / `2.30 × 1.10 mm`, min ratio 2.091) | N/A | Verified on final saved board & `check_panel_parts.py` |
| Mechanical envelope (`49.08 × 110.00 mm`, zero overhang) | PASS (min pad-to-edge 0.520 mm at THT slot) | PASS (min pad-to-edge 1.750 mm) | Layout checks JSON |
| Power rail trunks & entry | `0.50 mm` rails (`+12A` 31.7 mm, `-12A` 20.5 mm at `H4` pins 13–16) | `0.50 mm` rails, `0.45–0.60 mm` entry at `J708`, 8× `U712` thermal GND vias | Layout checks JSON |
| Analog summing & stereo isolation | `OUT_L`/`OUT_R` `0.35 mm` clearance | Ch A/C summing 113.2 mm total (max 12.9 mm), VCA IN 97.1 mm (max 11.3 mm), Ch B/D I/V 208.2 mm (max 23.1 mm); `OUT`/`DNM`/`UPM`/`PK` `0.28 mm` clearance | Audited on final boards |
| IC supply bypass proximity | 8 caps, avg 1.70 mm (max 2.52 mm) | 28 caps, avg 1.67 mm (max 2.00 mm); all 6 `SSI2164` opposite-side bypass routed lengths 1.02–3.08 mm via dedicated locked vias | Layout checks JSON |
| 64-pin stack mating + 2× M2.5 spacer holes (`H1`–`H4`, `MH1`–`MH2`) | 0.00000 mm max misalignment | — | Verified on final saved boards |
| Rear `-12V` silkscreen & front LED `G`/`R` marks | `1.00 mm` `G`/`R` marks on all 8 LED pairs | Mirrored `-12V` outside `J708` at `(43.5, 114.43)` mm; `1.00 mm` silkscreen | Verified in DRC & 3D renders |

## Prototype Build & Dry-Fit Notes

- **Stack spacing (`H1`–`H4` & `MH1`–`MH2`)**: `C712` and `C715` (`47 µF / 25 V` electrolytics on `B-MIX-main F.Cu`) are 5.4 mm tall. The specified 2.00 mm mating pair—**4× `Samtec SQT-116-01-F-S`** (`6.35 mm` female socket on Main `F.Cu`) + **4× `Samtec TW-16-04-G-S-365-120`** (`3.65 mm` insulator male header on Control `B.Cu`)—sets an exact **10.00 mm** board-to-board spacing, matched by **2× 10 mm M2.5 hex standoffs** at `MH1`/`MH2`, clearing `C712`/`C715` plus opposite-side passives by `> 3.6 mm`.
- **Panel mechanical fit (A2.9 + `41bf2fa`)**: With `J703` at `x = 28.05 mm`, OUT L/R LEDs (`D702`, `D705`, `D704`, `D706`) centered at `y = 106.40 mm`, and all 59 jack/pot plated slots lengthened to `2.10 × 1.00 mm` / `2.30 × 1.10 mm`, all potentiometers sit straight at `0°` with zero overhang past the `49.08 × 110.00 mm` PCB or 10 HP panel boundary.
- **JLCPCB CPL verification**: Every multi-pin IC, transistor, diode, regulator (`U712` = `C58069` `L78M05ABDT-TR` at `0°`, `Q704` = `C727384` `SI2306BDS-T1-E3` at `180°`, `U710` = `C110543` `LM2903DGKR` at `90°`), and polarized electrolytic (`C712`/`C715`) is fitted directly against JLCPCB's EasyEDA numbered-pad geometry (`< 0.25 mm` max error), and BOM designators are comma-separated. Confirm orientation visually in JLCPCB's 3D assembly preview before checkout.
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
