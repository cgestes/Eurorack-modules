# Rastouille S7 · 16 HP D1-Compact (18 jacks, LED buttons, I2C)

[17-sheet schematic PDF](output/pdf/Rastouille-S7.pdf) · [Core project](Rastouille-Core/Rastouille-Core.kicad_pro) · [Panel project](Rastouille-Panel/Rastouille-Panel.kicad_pro) · [BOM](BOM.csv) · [Stack pinout](Stack.csv) · [Analogue checks](Operating-points.txt) · [Bench program](bench/README.md)

**S7 is a new schematic revision for engineering review (S6.1 is preserved untouched in `../schematic-s6/`).** It upgrades Rastouille to the **16 HP D1-Compact** layout: **18 patch jacks** (`6×3` @ 60° PCB rotation), **4 Quadrax-style illuminated channel buttons**, **4 dedicated `EOR 1–4` gate outputs**, **global `CLK` and `RST` inputs**, **10 digital plug detectors via `2× 74HC165`**, a **rear 4-pin buffered `I2C0` header** for Bela Gliss / Trill, and every electrical hardening fix from the S6.1 review. **Never mix S5.1, S6.1, and S7 boards or firmware.**

## What changed from S6.1 → S7

| Area | S6.1 | S7 (D1-Compact) |
|---|---|---|
| **Panel jacks (16 HP)** | 12 jacks (`4×3` @ 90°) | **18 jacks (`6×3` @ 60°)** — `TRIG 1–4`, `CV 1–4`, `OUT 1–4`, **`EOR 1–4`**, **`CLK`**, **`RST`**. Recovers full `17.5 mm` pot pitch and `4.50 mm` `LEVEL`-to-plug clearance. |
| **Buttons & LEDs** | 4 plain keys + 4 separate 3 mm LEDs | **4 illuminated 7×7 mm vertical buttons** (`Rastouille:PB61303_LED`, Quadrax-style) driven via `74HC595` (`U12`). |
| **ADC** | 4-ch `ADS8684A` (`CV 1–4`) | **8-ch pin-compatible `ADS8688A`** (`AIN0–3` = `CV 1–4`, `AIN4` = `CLK`, `AIN5` = `RST`, `5.33 kS/s` each; `CLK`/`RST` can also act as `CV 5/6`). |
| **Gate outputs** | None | **`EOR 1–4`** (`0–5 V`) via `74HC595` (`U12`) → `SN74LV4T125PWR` (`U13`, `I_OFF`-safe 3.3→5 V) → `BAS70-04` clamps + `1 kΩ 0.5 W` (`1206`). |
| **Plug & key scan** | 8 analog comparators (`44 mV` margin, `0.1%` resistors) → 8-level ADC ladders on `ADC1` | **10 clamped 1% comparators** (`BAS70-04` + `3× TLV7044`, `≥143 mV` worst-case margin, `100 nF` bypassed `TRIP`) → **`2× 74HC165`** digital shift register. Zero key-bounce plug crosstalk, drops `TLV9001` & 46× `0.1%` resistors. |
| **CV input Z** | `107 kΩ` (`120 kΩ` tip return) | **`180.5 kΩ`** (`220 kΩ` tip return, 1.68× higher; 1 kΩ source error drops `0.92% → 0.55%`). |
| **Rear I2C** | None | **`J4` 4-pin header (`PWR`, `GND`, `SDA`, `SCL`)** on `I2C0` (`GP4/GP5`) behind **`TCA9517ADGK`** (`I_OFF`-safe; A-side external), `100 Ω` series resistors, and open solder jumpers `JP1` (`3V3` for passive Trill; leave open for powered Gliss) and `JP2`/`JP3` (`4.7 kΩ` pull-ups). |
| **Electrical hardening** | `4.7 Ω` RC on `V15`; `R54 = 470 Ω`; `220 pF` OPA4197 fb; `U7` CS pulled to `3V3` | **`L1 = 22 µH` (`SRN4018`) LC pi-filter** on `V15`; **`150 Ω`** MISO series resistor; **`470 pF C0G`** OPA4197 feedback (flat to 22 nF pure capacitive load); **`Q5` `3V3`-sense guard** keeping `U7` Hi-Z and `ADC_CS_N`/`DAC_CS_N` HIGH to `VIO3` when Pico is unpopulated. |

## Why `2× 74HC165` + clamped 1% comparators beats the S6.1 analog ladders

1. **Zero key-bounce crosstalk:** In S6.1, pressing a channel key swept a shared 8-level resistor ladder through intermediate codes, risking 15 ms plug dropouts and clock-lock resets. In S7, `KEY 1–4` and all 10 plug detectors are completely independent digital bits.
2. **3.3×–5.9× wider comparator margins with ordinary 1% resistors:** Clamping each sense node with `BAS70-04` (`<100 nA` max leakage, `34 µA` max during `±13.2 V` jack contact overlap) lets the divider run ratiometrically from `3V3` (`390 kΩ / 1 MΩ`, `390 kΩ` to `TN`, `TRIP = 150 kΩ / 270 kΩ + 100 nF`). Across all corners (`3V3 3.15–3.45 V`, 1% tolerances, `ADS8688A` `0.9–1.1 MΩ` to `0–5.25 V`), plugged is **`≥ +208 mV`**, empty CV/CLK/RST is **`≤ −143 mV`**, empty TRIG is **`≤ −458 mV`** (`Q1–4` `V_base ≤ 0.29 V`).
3. **Cleaner BOM and higher CV input impedance:** Drops `U105` (`TLV9001`) and 46 precision `0.1%` thin-film resistors while raising CV DC input impedance from `107 kΩ` to **`180.5 kΩ`**.

## Pin & Interconnect Allocation

* **Mezzanine `J1 ↔ J101` (`2 × 13`)**: Logic power (`3V3`, `REF3`, `GND`), LCD SPI1, encoder, `S0–S2`, `SR_LATCH`, `SR_DATA`, `LED1–4`, `ADC_A/B`.
* **Mezzanine `J2 ↔ J102` (`2 × 18`)**: Odd pins `TRIG1–4`, `OUT1–4`, `CV1–4`, `CLK_IN`, `RST_IN`, `EOR1–4`; all 18 even pins are `GND`.
* **Pico 2 GPIOs (`26 / 26`)**:
  * `GP0–3`: `EDGE1_N–4_N` (active-low fast triggers)
  * `GP4, 5`: `I2C0_SDA`, `I2C0_SCL` → `U14` (`TCA9517ADGK`) → `J4`
  * `GP6`: `SR_LATCH` (`74HC595` `RCLK` + `2× 74HC165` `SH/LD_N`)
  * `GP7`: `SR_DATA` (`2× 74HC165` serial output `QH`)
  * `GP8–11, 28`: SPI1 LCD (`DC`, `CS`, `SCK`, `DIN`, `RST`)
  * `GP12, 13, 15`: EDIT encoder (`A`, `B`, `SW`)
  * `GP14, 16, 17, 18, 19`: SPI0 (`ADC_SEL_N`, `SPI_RX`, `DAC_SEL_N`, `SCK_SRC`, `SDI_SRC`)
  * `GP20–22`: Mux `S0–S2` (`S0` also clocks `2× 74HC165` at 1 kHz during idle slot 3)
  * `GP26, 27`: `ADC0` (`RATE/LEVEL`), `ADC1` (`SHAPE`)

## Rear I2C (`J4`) wiring guide (Bela Gliss / Trill)

`J4` is a `1 × 4` 2.54 mm vertical header (`1: PWR`, `2: GND`, `3: SDA`, `4: SCL`):
* **Bela Gliss or another powered Eurorack I2C module:** Leave **`JP1` OPEN** (connect only `GND`, `SDA`, `SCL` — never tie two modules' `3V3` rails together). Leave `JP2`/`JP3` open if the bus already has pull-ups, or bridge both if Rastouille is the bus pull-up provider. *(Note: Gliss's underside I2C port requires custom Gliss firmware.)*
* **Passive Bela Trill sensor (3.3 V):** Bridge **`JP1`**, **`JP2`**, and **`JP3`**, and connect all 4 pins (`PWR`, `GND`, `SDA`, `SCL`).

## Routed 4-layer PCBs (`Rastouille-Core` & `Rastouille-Panel`)

Both boards are placed and routed on a 4-layer stackup (`80.38 × 110.00 mm`, `F.Cu` / `In1.Cu` solid `GND` plane / `In2.Cu` / `B.Cu`, `0.50 mm` `PowerTrunk`, `0.25 mm` `PowerFine`, `0.20 mm` signals, `0.60 / 0.30 mm` vias) with custom `.kicad_dru` enforcing `>= 0.15 mm` hole-edge to SMD-pad-edge clearance:

| Board | Footprints | Tracks (`In1.Cu`) | Vias (`in SMD pad`, tightest) | KiCad 10 DRC (`--severity-all --schematic-parity`) |
|---|---|---|---|---|
| **[Rastouille-Panel.kicad_pcb](Rastouille-Panel/Rastouille-Panel.kicad_pcb)** | 171 (18 jacks @ 60°, 12 pots, 4 `PB61303_LED`, `EC11E`, `J101–103`, 7 ICs) | 1,977 (**0** on `In1.Cu`) | 254 (**0**, `0.1500 mm`) | **0 errors, 0 warnings, 0 unconnected, 0 parity** |
| **[Rastouille-Core.kicad_pcb](Rastouille-Core/Rastouille-Core.kicad_pcb)** | 188 (`A1` Pico 2, `J1–J4`, `U1/U3` DC-DC, `ADS8688A`, `DAC81404`, `OPA4197`, `TCA9517A`, etc.) | 1,877 (**0** on `In1.Cu`) | 307 (**0**, `0.1502 mm`) | **0 errors, 0 warnings, 0 unconnected, 0 parity** |

* **Mezzanine alignment:** `J1 ↔ J101` (26 pins) and `J2 ↔ J102` (36 pins) sit vertically in the open `6.50 mm` corridors between pot columns (`x = 18.47 mm` and `x = 58.96 mm`; `J103` LCD breakout in the middle corridor at `x = 38.72 mm`) with **`0.0000 mm`** pin-to-pin mating error and zero PTH-in-courtyard conflicts.
* **Rear silkscreen:** `J3` marks `+12V` (pins 9–10) and `-12V PIN1` (pins 1–2) outside the shroud; `J4` labels `I2C0` pin-for-pin (`4 SCL`, `3 SDA`, `2 GND`, `1 PWR`) above open solder jumpers `JP1–JP3`.
* **Mechanical checks before fab:** Verify angled 60° oval jack slots with your fab and confirm `PB61303_LED` cap height against the Alpha 9 mm pot bushings.

## Reproduce

```sh
python3 verify.py
python3 operating_points.py
python3 export_pdf.py
dest=$(mktemp -d)
python3 generate.py "$dest"
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 place_and_route.py
```
