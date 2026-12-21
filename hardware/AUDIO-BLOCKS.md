# Reusable Eurorack audio circuit blocks

Vetted analog building blocks distilled from [B:MIX A2.3.1](../mixers/kicad/README.md), datasheet audits, and SPICE verification. Use these as starting points for future clean-audio Eurorack modules so pinout traps, noise regressions, and link crosstalk do not repeat.

> [!NOTE]
> All numbers below are derived from manufacturer datasheets and idealized ngspice simulations (`B:MIX A2.3.1`). Hardware bench verification (noise floor, THD, thermal rise, relay timing, and mute thump) is still required on the first prototype build.

---

## 1. Stereo mixer / VCA core (`SSI2164` + `OPA1679` + `TLV9064`)

Widely regarded as the modern Eurorack sweet spot for clean multi-channel audio: four VCA cells per SOIC-16 (`SSI2164`) paired with quad SoundPlus audio op-amps (`OPA1679`, `4.5 nV/√Hz`, `0.0001%` THD, single differential pair with no RRIO crossover distortion, phase-reversal protected).

### Reference topology (per stereo channel)

```text
Jack -> 2.2k -> [150p C0G to GND] -> 4.7uF/50V X7R (1206)
     -> 68k -> OPA1679 inverting (68k || 10p C0G)              [zero CM swing]
     -> 20k -> SSI2164 (Class AB default, 220R + 1.2nF C0G comp)
     -> OPA1679 I/V (20k || 68p C0G) -> 10k summing bus (OPA1679, 10k || 22p C0G)
```

* **Single-gang level pot driving VCA CV:** Use one linear `B10k` pot (`CW = GND`, `CCW = VSPAN = 3.311 V`, `1 kΩ` wiper shunt to `GND`, `10 kΩ / 100 nF` de-scratch filter) buffered by **`TLV9064`** (`±0.3 mV` typ / `±1.6 mV` max offset) into the `SSI2164` `VC` summer (`−33 mV/dB`).
  * Eliminates dual-gang Alpha pot tracking errors (`±2–3 dB`) and mechanical wiper scratchiness.
  * `TLV9064` + `0.1%` resistors + `SSI2164` matching (`~0.07 dB` typ) give **`~0.1 dB` typical** stereo L/R tracking (`~0.15–0.2 dB` 95th percentile; do **not** use `MCP6004` `±4.5 mV` in a gain-3.3 CV summer—that degrades tracking to `~0.4 dB`).
  * **Always fit small `C0G` feedback capacitors on fast op-amps (`OPA1679` 16 MHz, `TLV9064` 10 MHz):** With `10–300 kΩ` resistors, `~10 pF` of input/stray capacitance pulls phase margin down to `~10°` unless compensated. Fit **`10 pF C0G`** across `22–300 kΩ` feedback resistors and **`22 pF C0G`** across `10 kΩ` inverters (`> 74°` phase margin, all corners `> 50 kHz`).
  * Taper with `1 kΩ` shunt: `0% −100.3 dB`, `25% −26.2 dB`, `50% −14.3 dB`, `75% −8.7 dB`, `90% −5.3 dB`, `100% 0.0 dB`.
* **Keep `SSI2164` in Class AB by default (`Pin 1` open / `11.5 kΩ` DNP):**
  * At Eurorack `10 Vpp` into `20 kΩ`, Class A (`1.0 mA` mode current) degrades 6-channel bus SNR by ~`11 dB` (`~89 dB` vs `~100 dB` in Class AB) while barely moving THD (`~0.11%` vs `~0.125%`).
  * Keep `R_IN = R_FB = 20 kΩ` (or `15 kΩ`—`SSI2164` handles `1 mA` peak, 2× legacy `SSM2164`) for ~`3 dB` better SNR than legacy `33 kΩ` designs.
* **AC coupling capacitor:** Do **not** spec `1 µF C0G` in `1206` (not manufactured/stockable). Use **`4.7 µF / 50 V X7R` (`1206`)**: into `68 kΩ`, `f_c = 0.50 Hz`, keeping AC voltage drop across the ceramic below `2.4%` at `20 Hz` so voltage-coefficient distortion stays negligible.
* **Avoid `OPA4991` (and other RRIO CMOS op-amps) as audio followers:** Their complementary N/P input pair transition lands around `V+ − 1.5..2 V` (`+9.6..+10.5 V` on `±12 V`), right where hot Eurorack peaks swing. Use inverting `OPA1679` stages (zero common-mode swing, full rail-to-rail output headroom).
* **Isolated meter taps:** Never hang a `2.2 kΩ / 100 nF` passive diode peak detector straight on an audio op-amp output. Put at least **`4.7 kΩ` before each `BAS70WS` diode** (plus `18 kΩ` into `47 nF` envelope) to cap peak nonlinear current to `< 0.4 mA`, or buffer with a high-Z op-amp tap.
* **Fixed Eurorack outputs:** `470 Ω / 0.5 W` (`1206`) handles a sustained dead short at `±12.5 V` (`336 mW < 500 mW`, `27 mA < 50 mA` `OPA1679` limit) with stronger drive into downstream mixers than `1 kΩ` (`0805` `1 kΩ` exceeds standard 125 mW ratings under a sustained short).

### When to step up from `SSI2164` + `OPA1679`
* **Master bus VCA / dynamics / 2-channel mastering strip:** Use **`THAT2180`** (pre-trimmed Blackmer VCA, `< 0.001%` THD) + `OPA1656`/`OPA1612`, or **parallel 2× `SSI2164` cells** per side (`−3 dB` VCA noise) if space allows.

---

## 2. Clickless audio muting (soft-ramped VCA)

Soft-ramping an exponential VCA over **3–6 ms** (decoupled from fast external CV) is widely regarded as the best modern Eurorack & pro-audio mute architecture: RoHS-clean (no CdS vactrols), repeatable, `−100 dB` off-isolation, handles both audio and CV without zero-crossing latency or JFET distortion.

### Reference topology

```text
Toggle (DW9) -> 10k pull-up + 1k / 220n debounce -> 74HC14 (LIVE / MUTE)
             -> TMUX1574 (GND vs VSPAN=3.31V; 220k pull-up to VSPAN when DISABLED)
             -> [150k close || (BAS70WS + 6.8k open)] -> 100nF to GND
             -> TLV9064 follower -> summed into SSI2164 VC
```

* **Why asymmetric RC:** Driving a `−33 mV/dB` exponential VCA with a plain symmetric RC closes ~8× faster than it opens (causing sub-bass clicks on mute-close). The `BAS70WS + 6.8 kΩ` discharge branch balances both transitions:
  * **Close to `−20 dB`:** `3.39 ms` (`−60 dB` in `14.0 ms`) — click-free on 50 Hz bass and drones.
  * **Open to `−20 dB`:** `1.21 ms` (`−3 dB` in `3.81 ms`) — responsive for momentary `TEMP` unmutes.
* **Decouple from external VCA CV:** External modulation (`B:CV`) takes a separate fast `1 kΩ / 10 nF` (`16 kHz`, `~45 µs` step) leg into the log-domain `VC` summer so percussive 1 ms envelopes stay sharp.
* **Power-up mute speed:** Use a **`220 kΩ`** (not `2.2 MΩ`) fail-safe pull-up to `VSPAN` when `TMUX1574` is disabled during startup: pulls muted channels to `−23.8 dB` by `10 ms` and `−74.4 dB` by `50 ms` while adding only `0.004 dB` live idle attenuation.
* **Keep pre-VCA DC offset low:** Any DC voltage at the VCA input gets modulated into a thump when muting silence. AC-couple ahead of the VCA and minimize pre-VCA stages (one `OPA1679` before `SSI2164`).

### Alternatives compared
* **Current-source linear ramp -> exponential VCA:** True constant `dB/ms` fade (identical open/close shape); nice upgrade for a dedicated mute module at slightly higher part count.
* **Vactrol (LED + LDR):** Organic feel with few parts, but RoHS-restricted (CdS), sluggish tail, part-to-part spread, and `−60..−80 dB` bleed.
* **Zero-crossing switch:** Zero step on steady audio sines, but adds up to `25 ms` random latency on `20 Hz` bass and hangs on DC/CV.
* **Shunt/series JFET (`J111`):** Cheap when no VCA exists, but must sit at a virtual-earth node to avoid distorting `±10 V` swings and needs careful gate-slew tuning against charge-injection clicks.

---

## 3. Headphone output stage (`SSI2162` + `OPA1688` + `G6K-2F-Y` + `LTC2909`)

### Reference topology

```text
Main Bus -> 4.7uF/50V X7R -> 22k -> SSI2162 (Class AB, 110R + 2.2nF C0G comp)
         -> OPA1679 I/V (5.6k || 82p C0G) -> OPA1688 (WSON-8 DRG, EP -> -12A)
         -> 4.7R / 0.25W -> Omron G6K-2F-Y DPDT relay -> 3.5 mm TRS jack
```

* **Level & current budgeting on `±12 V`:** With `22 kΩ / 5.6 kΩ` and `4.7 Ω` series resistance, CW gain is **`−13.4 dB` into `32 Ω`** (`19 mW` @ `5 Vpk`, `69 mA pk` @ `10 Vpk`—safely below `OPA1688`'s `±75 mA` current limit) and **`−12.3 dB` into `250 Ω`**. Output impedance is `~4.8 Ω` (clean damping and flat response from 32 Ω to 300 Ω).
* **Zero-distortion mechanical relay mute:** **Omron `G6K-2F-Y`** (5 V single-side stable DPDT, bifurcated gold-alloy contacts `~50 mΩ`, `21 mA` coil driven by `2N7002` with `BAT54WS` flyback diode) eliminates PhotoMOS `R_ON` modulation distortion and actively grounds `PH_L`/`PH_R` via its NC contacts whenever power is off, ramping, or faulted.
* **Triple-rail supervisor:** **`LTC2909ITS8-5`** monitors `+12A` (`+10.05 V`), `−12A` (`−10.0 V`, `BAT54WS` clamp if `−12 V` arrives first), and `+5C` (`+4.425 V`) with a `200 ms` startup delay and instant release on rail drop.
* **Two-slope volume pot with fail-safe:** Single-gang `B10k` pot + `1 MΩ` pull-up to `VSPAN` (mutes safely if a wiper ever opens) -> `TLV9064` two-slope network (`−28.1 dB @ 25%`, `−18.7 dB @ 50%`, `−9.4 dB @ 75%`, `0 dB @ 100%`).

### Verified pinout traps (check every layout!)

> [!CAUTION]
> Both parts below have non-obvious pinouts that caused schematic bugs in an earlier draft—verify directly against the datasheet drawings before any PCB layout.

| Part & Package | Verified Datasheet Pinout | Trap to Avoid |
|---|---|---|
| **`OPA1688` WSON-8 (`DRG`)** | `1 = +IN A`, `2 = V+`, `3 = V−`, `4 = +IN B`, `5 = −IN B`, `6 = OUT B`, `7 = OUT A`, `8 = −IN A`, `9 (EP) = V−` | **Not pin-compatible with SOIC-8 (`D`)**! Thermal pad (`EP`) connects to **`V−` (`−12A`)**, never `GND`. |
| **Omron `G6K-2F-Y` (5 V)** | `1 = Coil +` (`+5C`), `8 = Coil −` (`Q9`), `3 = COM1`, `4 = NO1`, `2 = NC1`, `6 = COM2`, `5 = NO2`, `7 = NC2` | Coil is **polarized** (`1 = +`, `8 = −`); swapping COM (`3,6`) and NO (`4,5`) shorts the amp to ground at rest. |

### When to step up the headphone driver
* **Dedicated standalone headphone/monitoring module (16 Ω IEMs, high SPL, or dual jacks):** Upgrade `OPA1688` (`±75 mA`, `−110 dB` THD+N) to **TI `OPA1622`** (`VSON-10 DRC`, **`+145 / −130 mA`**, **`−119 dB` THD+N @ 100 mW / 32 Ω**, `±18 V` supplies—note its exposed thermal pad also connects to **`V−`**, never `GND`). Keep the same `SSI2162` + `4.7 Ω` + `G6K-2F-Y` + `LTC2909` wrapper.
* Avoid `TPA6120A2` in compact Eurorack unless space and heat dissipation allow it (runs hot on `±12 V`, requires `≥ 10 Ω` output resistors, strict CFA layout).

---

## 4. Supporting reusable blocks

### Power entry (low-drop MOSFET polarity protection + HF damping)
* **Positive rail (`+12 V`):** `RAW_P` -> **`SI2307CDS`** (P-FET SOT-23, `−30 V`, `±20 V` `V_GS`: `3 = D` to `RAW_P`, `2 = S` to `PROT_P`, `1 = G` to `GND`) -> `600 Ω @ 100 MHz` ferrite bead (`0805`) -> `+12A` + `47 µF / 25 V` aluminum electrolytic + `10 µF` (`1210`) + `100 nF`.
* **Negative rail (`−12 V`):** `RAW_N` -> **`SI2304DDS`** (N-FET SOT-23, `+30 V`, `±20 V` `V_GS`: `3 = D` to `RAW_N`, `2 = S` to `PROT_N`, `1 = G` to `GND`) -> `600 Ω @ 100 MHz` ferrite bead (`0805`) -> `−12A` + **`47 µF / 25 V` electrolytic (`+` pin 1 to `GND`, `−` pin 2 to `−12A`!)** + `10 µF` (`1210`) + `100 nF`.
* `< 25 mV` drop (recovers `~0.8 Vpp` headroom over `SS14` Schottkys) and damped electrolytic + ferrite filtering rejects switching-PSU hash without LC hot-plug ringing.

### Inter-board differential audio links (zero shared-reference crosstalk)
* Interleave every ribbon signal pin with `GND` on the even pins (`2, 4, 6, ...`).
* Tie the dedicated ground-sense reference pin (`UP_REF`) **directly to `GND` (`0 Ω`) at the source board**—never put a single shared `100 Ω` resistor at the source (a shared `100 Ω` couples `−53 dB` L→R crosstalk on a `22 kΩ` link).
* Place a **separate `100 Ω` matching resistor in series with each receiver's `UP_REF` (`−`) leg** (`0.1%` matched `22 kΩ` or `47 kΩ` `OPA1679` diff amp) plus **matched `10 pF C0G` across feedback AND from `(+)` to `GND`** for stability and high-frequency CMRR (ideal simulated design target `< −115 dB` crosstalk, `> 90 dB` CMRR; actual board layout will set the measured figure).
* Use **4-layer PCBs** for dense audio boards so unbroken ground/rail planes isolate summing junctions, `SSI2164` current inputs, relay/LED returns, and thermal vias.
