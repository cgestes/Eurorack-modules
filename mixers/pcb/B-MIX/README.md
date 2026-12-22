# B:MIX A2.9 · Routed 4-Layer Two-Board Stack (Single-Side JLCPCB PCBA)

Native KiCad 10 routed PCB stack derived directly from [mixers/kicad/B-MIX/B-MIX.kicad_sch](../../kicad/B-MIX/B-MIX.kicad_sch) (A2.9: 448× 0402 passives, `U710` = `LM2903B`, `J703` at `x = 28.05 mm`, OUT L/R LEDs at `y = 106.40 mm`). Upstream schematics remain untouched; `build_bmix_stack.py` leaves A2.9's `Stack` sheet (`J709`–`J712`) out when splitting and connects the two boards via our `H1`–`H4` 1×16 P2.00 mm stack headers.

## Architecture & Single-Side JLCPCB PCBA Split

Both boards share the exact **49.08 × 110.00 mm** (10 HP, ≤ 110 mm Eurorack rail height) 4-layer stackup (`F.Cu` / `In1.Cu` solid unbroken `GND` plane / `In2.Cu` signal & rail routing / `B.Cu`) and mate via four single-row **1×16 P2.00 mm** vertical headers/sockets (`H1`–`H4`, 64 pins total, 0.000 mm pin-to-pin alignment).

| Board | Dimensions | Layers | JLCPCB Single-Side PCBA | Hand-Soldered Parts |
|---|---:|---:|---|---|
| [B-MIX-control](control/B-MIX-control.kicad_pro) | 49.08 × 110.00 mm | 4 | **`B.Cu` only — 168 SMT parts** (input RF/AC filters, mute debounce `U703`/`U705`, pot filters, all LED drivers `U702`/`U707`/`Q101`–`Q702`, Overload `U710 LM2903B`/`U711`, Headphones `U709`) | **`F.Cu`**: 28 THT panel controls + 16 front 0402 LEDs<br>**`B.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin headers |
| [B-MIX-main](main/B-MIX-main.kicad_pro) | 49.08 × 110.00 mm | 4 | **`F.Cu` only — 352 SMT parts** (`U101`–`U601` OPA1679, `U102`–`U602` TLV9064, `U708` Main Sum, `U712` L78M05CDT, MOSFET reverse-polarity protection, VCA/CV/summing passives, all bypass caps) | **`B.Cu`**: **3× Thonk `SSI2164`** (`U701`, `U704`, `U706`, SOIC-16 1.27 mm) + 5× rear IDC headers (`J704`–`J708`)<br>**`F.Cu`**: `H1`–`H4` 1×16 P2.00 mm pin sockets |

Moving the LED drivers, overload peak detector, and OPA1688 headphone stage onto `B-MIX-control B.Cu` keeps high-current LED and headphone return currents physically separated from the Main audio summing nodes and `SSI2164` inputs, while keeping both boards 100% single-side PCBA.

## Ordering & Assembly Files

- **4-layer Gerbers + Excellon drills (ready to upload)**:
  - [B-MIX-control-A2.9-PROTOTYPE.zip](output/fabrication/B-MIX-control-A2.9-PROTOTYPE.zip)
  - [B-MIX-main-A2.9-PROTOTYPE.zip](output/fabrication/B-MIX-main-A2.9-PROTOTYPE.zip)
- **JLCPCB Single-Side PCBA BOM & CPL (SMT side only, 100% LCSC part numbers populated from `mixers/tools/board/parts.py`)**:
  - Control (`Bottom` side): [B-MIX-control-JLCPCB-BOM.csv](output/jlcpcb-pcba/B-MIX-control-JLCPCB-BOM.csv) · [B-MIX-control-JLCPCB-CPL-bottom.csv](output/jlcpcb-pcba/B-MIX-control-JLCPCB-CPL-bottom.csv)
  - Main (`Top` side): [B-MIX-main-JLCPCB-BOM.csv](output/jlcpcb-pcba/B-MIX-main-JLCPCB-BOM.csv) · [B-MIX-main-JLCPCB-CPL-top.csv](output/jlcpcb-pcba/B-MIX-main-JLCPCB-CPL-top.csv)
- **Hand-soldered parts lists**:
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
| Outward-polygon via-in-SMD-pad (`>= 0.15 mm` hole-to-pad) | PASS (256 vias, min 0.150 mm) | PASS (433 vias, min 0.150 mm) | [control-checks](validation/B-MIX-control-layout-checks.json) · [main-checks](validation/B-MIX-main-layout-checks.json) |
| Solid unbroken `In1.Cu` GND plane | PASS (0 non-GND tracks, 1 polygon, 53/53 GND vias filled) | PASS (0 non-GND tracks, 1 polygon, 59/59 GND vias filled) | Layout checks JSON |
| Single-side JLCPCB PCBA enforcement | PASS (168 SMT strictly on `B.Cu`) | PASS (352 SMT strictly on `F.Cu`) | Layout checks JSON |
| Mechanical envelope (`49.08 × 110.00 mm`, zero overhang) | PASS (min pad-to-edge 0.720 mm) | PASS (min pad-to-edge 0.880 mm) | Layout checks JSON |
| Power rail trunks & entry | `0.50 mm` rails (`+12A`/`-12A`/`+5C`, `0.30 mm` bypass necks) | `0.50 mm` rails, `0.45–0.60 mm` entry at `J708` (`6.1 mm` raw), 8× `U712` DPAK thermal GND vias | Layout checks JSON |
| Analog summing & stereo isolation | `OUT_L`/`OUT_R` `0.35 mm` clearance | `U708` summing nodes `10.4–20.8 mm`; `OUT`/`THRU`/`UP_REF` `0.28 mm` clearance | Audited on final boards |
| IC supply bypass proximity | 8 caps, avg 1.64 mm (max 2.00 mm) | 28 caps, avg 1.67 mm (max 2.00 mm) | Layout checks JSON |
| 64-pin stack mating (`H1`–`H4`, Control `B.Cu` ↔ Main `F.Cu`) | 0.00000 mm max misalignment | — | Verified on final saved boards |
| Rear `-12V` silkscreen mark | — | Mirrored `-12V` outside `J708` at `(43.5, 114.43)` mm | Verified in DRC & 3D render |

## Prototype Build & Dry-Fit Notes

- **Stack spacing (`H1`–`H4`)**: `C712` and `C715` (`47 µF / 25 V` electrolytics on `B-MIX-main F.Cu`) are 5.4 mm tall. Use a **≥ 8.5 mm** board-to-board mated height on the 2.00 mm headers/sockets (e.g., standard 4.3 mm female socket + tall/extended 2.00 mm male pin header, or 10 mm standoffs) so `C712`/`C715` clear the rear of `B-MIX-control` cleanly.
- **Panel mechanical fit (A2.9)**: With `J703` moved to `x = 28.05 mm` and OUT L/R LEDs (`D702`, `D705`, `D704`, `D706`) moved up to `y = 106.40 mm`, all potentiometers—including `RV601` and `RV701`—sit straight at `0°` with unmodified stock footprints and zero overhang past the 49.08 × 110.00 mm PCB or 10 HP panel boundary.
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
