# Reusable Eurorack audio circuit blocks

Vetted analog building blocks distilled from [B:MIX A2.7](../mixers/kicad/README.md), datasheet audits, and SPICE verification. Use these as starting points for future clean-audio Eurorack modules so pinout traps, noise regressions, and link crosstalk do not repeat.

> [!NOTE]
> All numbers below are derived from manufacturer datasheets and idealized ngspice simulations (`B:MIX A2.7`). Hardware bench verification (noise floor, THD, thermal rise, and mute thump) is still required on the first prototype build.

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

* **Single-gang level pot driving VCA CV:** Use one linear `B100k` pot (`CW = GND`, `CCW = +5C`, `10 kΩ` wiper shunt to `GND`, `10 kΩ / 100 nF` de-scratch filter) buffered by **`TLV9064`** (`±0.3 mV` typ / `±1.6 mV` max offset) into a `G = 2.00` (`10 kΩ / 10 kΩ || 68 pF C0G`, `3× 100 kΩ` inputs) `SSI2164` `VC` summer (`−33 mV/dB`, `0..+5 V` → `0..+3.33 V` = `−101 dB`).
  * Eliminates dual-gang Alpha pot tracking errors (`±2–3 dB`) and mechanical wiper scratchiness.
  * `G = 2.00` `TLV9064` (`0.026 dB` typ op-amp offset) + `0.1%` resistors + `SSI2164` matching (`~0.07 dB` typ) give **`~0.07 dB` typical** stereo L/R tracking (do **not** use `MCP6004` `±4.5 mV` in a CV summer).
  * **Always fit small `C0G` feedback capacitors on fast op-amps (`OPA1679` 16 MHz, `TLV9064` 10 MHz):** With `10–200 kΩ` resistors, `~10 pF` of input/stray capacitance pulls phase margin down to `~10°` unless compensated. Fit **`10 pF C0G`** across `47–200 kΩ` feedback resistors, **`22 pF C0G`** across `10 kΩ` audio inverters, and **`68 pF C0G`** across `10 kΩ` CV summers and `20 kΩ` I/V converters. That gives a phase margin of about `60°` or more, starting from the `55°` (`TLV9064`) and about `60°` (`OPA1679`) these parts have at unity gain.
  * **Check the track current, not only the curve.** A `B10k` with a `1 kΩ` shunt has the same curve, but near the low end about `5.5 mA` crosses a short piece of track. That equals `300 mW` on the full track, against a `50 mW` rating. `B100k + 10 kΩ` stays at `30 mW`.
  * Taper with `10 kΩ` shunt: `0% −101.0 dB`, `25% −26.4 dB`, `50% −14.4 dB`, `75% −8.8 dB`, `90% −5.3 dB`, `100% 0.0 dB`.
* **Keep `SSI2164` in Class AB (`Pin 1` open):**
  * At Eurorack `10 Vpp` into `20 kΩ`, Class A (`1.0 mA` mode current) degrades 6-channel bus SNR by ~`11 dB` (`~89 dB` vs `~100 dB` in Class AB) while barely moving THD (`~0.11%` vs `~0.125%`).
  * Keep `R_IN = R_FB = 20 kΩ` (or `15 kΩ`—`SSI2164` handles `1 mA` peak, 2× legacy `SSM2164`) for ~`3 dB` better SNR than legacy `33 kΩ` designs.
* **AC coupling capacitor:** Do **not** spec `1 µF C0G` in `1206` (not manufactured/stockable). Use **`4.7 µF / 50 V X7R` (`1206`)**: into `68 kΩ`, `f_c = 0.50 Hz`, keeping AC voltage drop across the ceramic below `2.4%` at `20 Hz` so voltage-coefficient distortion stays negligible.
* **Avoid `OPA4991` (and other RRIO CMOS op-amps) as audio followers:** Their complementary N/P input pair transition lands around `V+ − 1.5..2 V` (`+9.6..+10.5 V` on `±12 V`), right where hot Eurorack peaks swing. Use inverting `OPA1679` stages (zero common-mode swing, full rail-to-rail output headroom).
* **Isolated meter taps:** Never hang a `2.2 kΩ / 100 nF` passive diode peak detector straight on an audio op-amp output. Put **`20 kΩ` before each diode of a `BAS70-05` pair** into a `47 nF` envelope. Peak current stays near `0.5 mA`. If a comparator must see the peak before the envelope, split it: `4.7 kΩ` per diode, the tap, then `20 kΩ`.
* **Fixed Eurorack outputs:** `470 Ω / 0.5 W` (`1206`) handles a sustained dead short at `±12.5 V` (`336 mW < 500 mW`, `27 mA < 50 mA` `OPA1679` limit) with stronger drive into downstream mixers than `1 kΩ` (`0805` `1 kΩ` exceeds standard 125 mW ratings under a sustained short).

### When to step up from `SSI2164` + `OPA1679`
* **Master bus VCA / dynamics / 2-channel mastering strip:** Use **`THAT2180`** (pre-trimmed Blackmer VCA, [`0.005%` typical THD](https://thatcorp.com/?p=580)) + `OPA1656`/`OPA1612`, or **parallel 2× `SSI2164` cells** per side (`−3 dB` VCA noise) if space allows.

---

### Gentle VCA law with a fast close (used in `B:CV A2.7`)

An exponential VCA driven straight from a 0–5 V input is unusable by hand: at `20 dB/V`, an envelope at `4 V` is already at `−20 dB`. One op-amp gives a gentler law that still closes fully:

```text
CV (0..5 V, clamped) -> 1M  -----------------> op-amp (−), 100k || 10p feedback, (+) at 0.82 V
CV                   -> 6.8k -> BAS70 (K)   ->      out: 0 V = unity, +5 V = off
```

* The `1 MΩ` leg gives `2 dB` per volt. Below about `0.7 V` the diode conducts and the `6.8 kΩ` leg closes the VCA: `4 V −1.7 dB`, `2.5 V −4.6 dB`, `1 V −7.5 dB`, `0.5 V −25 dB`, `0 V −98 dB`.
* Add a second pair of legs for a balance control. The two attenuations add, and one `BAS70-06` holds both diodes.
* Set the `(+)` reference slightly low, so the output rests firmly at `0 V` at full level.
* Clamp the CV input to both `+5 V` and `GND` (`2.2 kΩ` and one dual `BAS70-04`: pin 1 to `GND`, pin 2 to `+5 V`, pin 3 to the signal). That stops a `10 V` envelope from cancelling a hard pan and keeps bipolar LFOs off the op-amp ESD diodes. Doepfer describes [the same clamp](https://doepfer.de/DIY/a100_diy.htm). Check that the `+5 V` rail uses more current than the clamps can feed into it.

---

## 2. Clickless audio muting (soft-ramped VCA)

Soft-ramping an exponential VCA over **3–6 ms** (decoupled from fast external CV) is widely regarded as the best modern Eurorack & pro-audio mute architecture: RoHS-clean (no CdS vactrols), repeatable, `−100 dB` off-isolation, handles both audio and CV without zero-crossing latency or JFET distortion.

### Reference topology

```text
Toggle (DW9) -> 10k pull-up + 1k / 220n (to +5C!) debounce -> 74HC14 (LIVE / MUTE)
             -> [150k close || (BAS70 + 6.8k open)] -> 100nF to GND
             -> TLV9064 follower -> 100k into G=2.00 SSI2164 VC summer
```

* **Why asymmetric RC:** Driving a `−33 mV/dB` exponential VCA with a plain symmetric RC closes ~8× faster than it opens (causing sub-bass clicks on mute-close). The `BAS70 + 6.8 kΩ` discharge branch balances both transitions:
  * **Close to `−20 dB`:** `3.22 ms` (`−60 dB` in `13.0 ms`) — click-free on 50 Hz bass and drones.
  * **Open to `−20 dB`:** `1.3 ms` (`−3 dB` in `7 ms`, `−1 dB` in `22 ms`) — responsive for momentary `TEMP` unmutes. The end is slow because the diode stops conducting below about `0.2 V`. Use a diode model fitted to the datasheet curve, or the simulation looks twice as fast.
* **Decouple from external VCA CV:** External modulation (`B:CV`) takes a separate fast `4.7 kΩ` pulldown + `1 kΩ / 10 nF` (`16 kHz`, `~25 µs` step) + `100 kΩ` summing leg into the `G = 2.00` `VC` summer (limiting any unpowered-module fault current to `52 µA << 10 mA` ESD rating, with no analog switch IC required).
* **Power-up mute speed:** Tie the `220 nF` switch-debounce capacitor to **`+5C`** instead of `GND` so muted channels boot with `@MUTE = +5C` from `t = 0` (`150 kΩ × 100 nF` ramps to `−49.1 dB` at 10 ms and `−97.4 dB` at 50 ms, with `0.15 dB` left `49 ms` after opening).
* **Keep pre-VCA DC offset low:** Any DC voltage at the VCA input gets modulated into a thump when muting silence. AC-couple ahead of the VCA and minimize pre-VCA stages (one `OPA1679` before `SSI2164`).

### Alternatives compared
* **Current-source linear ramp -> exponential VCA:** True constant `dB/ms` fade (identical open/close shape); nice upgrade for a dedicated mute module at slightly higher part count.
* **Vactrol (LED + LDR):** Organic feel with few parts, but RoHS-restricted (CdS), sluggish tail, part-to-part spread, and `−60..−80 dB` bleed.
* **Zero-crossing switch:** Zero step on steady audio sines, but adds up to `25 ms` random latency on `20 Hz` bass and hangs on DC/CV.
* **Shunt/series JFET (`J111`):** Cheap when no VCA exists, but must sit at a virtual-earth node to avoid distorting `±10 V` swings and needs careful gate-slew tuning against charge-injection clicks.

---

## 3. Headphone output stage (`Dual A10k` + `OPA1688` SOIC-8 + `22 Ω`)

For a Eurorack mixer or output module, a passive log pot directly into a high-current audio op-amp is the practical sweet spot: tiny footprint, zero extra VCA/relay current draw, effortless soldering, and cleaner than any extra active stage.

### Default clean topology (used in `B:MIX A2.7`)

```text
Main Bus -> 4.7uF/50V X7R (1206) -> 20k -> Dual A10k pot (100k wiper shunt to GND)
         -> OPA1688 (SOIC-8 unity follower) -> 22R / 0.5W (1206) -> 3.5 mm TRS jack
```

* **Level & current budgeting on `±12 V`:** Full-CW gain is **`−14.9 dB` into `32 Ω`** and **`−11.1 dB` into `250 Ω`**. **Size the series resistor for the clipped bus, not for `5 Vpk`:** `20 kΩ` gives `63 mA` peak into `32 Ω` at an `11.2 V` bus peak, below the `75 mA` limit. `10 kΩ` would ask for about `99 mA` and distort first in the headphone amplifier.
* **Why `OPA1688` in standard `SOIC-8` (`±75 mA`, `−110 dB` THD+N, `±10 pA` CMOS input bias):** Standard dual op-amp pinout (`1=OUTA, 2=−INA, 3=+INA, 4=V−, 5=+INB, 6=−INB, 7=OUTB, 8=V+`), zero pot-wiper DC offset scratchiness, and plenty of headroom on `±12 V`. A budget drop-in alternative is `NJM4556A` (`SOIC-8`, `±70 mA`, bipolar).
* **Why `22 Ω / 0.5 W` (`1206`) series output resistors:** Isolates headphone cable capacitance so the unity follower stays unconditionally stable, keeps frequency-response tilt negligible on `32–300 Ω` studio headphones, and limits dead-short dissipation to `124 mW` at `OPA1688`'s `±75 mA` current limit (`<< 500 mW`).
* **Trade-off:** No power-on pop relay — unplug headphones before switching the rack on/off, and accept normal dual-pot L/R tracking (`±1–2 dB`) on cue monitoring.

### Optional hi-fi / anti-thump upgrades (for a dedicated studio/IEM headphone module)
* **High-current / low-Z IEM driver:** Upgrade `OPA1688` to **TI `OPA1622`** (`VSON-10 DRC`, **`+145 / −130 mA`**, **`−119 dB` THD+N @ 100 mW / 32 Ω**, `±18 V` supplies, `4.7 Ω` series resistor—note its exposed thermal pad connects to **`V−`**, never `GND`). Avoid `TPA6120A2` in cramped Eurorack unless space and heat dissipation allow it.
* **Zero-thump mechanical mute relay:** Add an **Omron `G6K-2F-Y`** (`5 V` / `21 mA` single-side stable DPDT, bifurcated gold-alloy contacts `~50 mΩ`, `BAT54WS` flyback diode) driven by an **`LTC2909ITS8-5`** triple-rail supervisor (`200 ms` startup delay) so NC contacts short `PH_L`/`PH_R` to `GND` during power-up/down.

> [!CAUTION]
> **Verified pinout traps if using the optional WSON / relay upgrades:** Both parts below have non-obvious pinouts that caused bugs in an earlier draft—verify directly against the datasheet drawings before layout.
>
> | Part & Package | Verified Datasheet Pinout | Trap to Avoid |
> |---|---|---|
> | **`OPA1688` WSON-8 (`DRG`)** | `1 = +IN A`, `2 = V+`, `3 = V−`, `4 = +IN B`, `5 = −IN B`, `6 = OUT B`, `7 = OUT A`, `8 = −IN A`, `9 (EP) = V−` | **Not pin-compatible with SOIC-8 (`D`)**! Thermal pad (`EP`) connects to **`V−` (`−12A`)**, never `GND`. |
> | **Omron `G6K-2F-Y` (5 V)** | `1 = Coil +` (`+5C`), `8 = Coil −` (`Q9`), `3 = COM1`, `4 = NO1`, `2 = NC1`, `6 = COM2`, `5 = NO2`, `7 = NC2` | Coil is **polarized** (`1 = +`, `8 = −`); swapping COM (`3,6`) and NO (`4,5`) shorts the amp to ground at rest. |

---

## 4. Supporting reusable blocks

### Power entry (low-drop MOSFET polarity protection + HF damping)
* **Positive rail (`+12 V`):** `RAW_P` -> **`SI2307CDS`** (P-FET SOT-23, `−30 V`, `±20 V` `V_GS`: `3 = D` to `RAW_P`, `2 = S` to `PROT_P`, `1 = G` to `GND`) -> `600 Ω @ 100 MHz` ferrite bead (`0805`) -> `+12A` + `47 µF / 25 V` aluminum electrolytic + `10 µF` (`1210`) + `100 nF`.
* **Negative rail (`−12 V`):** `RAW_N` -> **`SI2304DDS`** (N-FET SOT-23, `+30 V`, `±20 V` `V_GS`: `3 = D` to `RAW_N`, `2 = S` to `PROT_N`, `1 = G` to `GND`) -> `600 Ω @ 100 MHz` ferrite bead (`0805`) -> `−12A` + **`47 µF / 25 V` electrolytic (`+` pin 1 to `GND`, `−` pin 2 to `−12A`!)** + `10 µF` (`1210`) + `100 nF`.
* `< 25 mV` drop (recovers `~0.8 Vpp` headroom over `SS14` Schottkys) and damped electrolytic + ferrite filtering rejects switching-PSU hash without LC hot-plug ringing.

### Inter-board audio links with ground sensing
* Interleave every ribbon signal pin with `GND` on the even pins (`2, 4, 6, ...`).
* Tie the ground-sense pin (`UP_REF`) **directly to `GND` at the source board**. A shared `100 Ω` resistor there couples left into right at about `−53 dB`.
* **No separate receiver is needed when the signal goes into a bus.** A bus already has an inverting sum followed by an inverter. Feed the link into the inverter: signal through `20 kΩ` to its `+` input with `10 kΩ` to `GND`, and `UP_REF` through `10 kΩ` to its `−` input, next to the `10 kΩ` from the sum. The output is `sum + UP − UP_REF`. This saves one op-amp per channel and lowers the noise.
  * Cost: about `50 dB` of ground rejection, against `57–68 dB` for a matched `0.1%` differential receiver. Use a real receiver when the two boards have separate supplies.
* **Hold `UP_REF` with `100 Ω` to local `GND`** when several channels share it. If the pin floats because no cable is fitted, treble leaks between them through their `−` inputs: `−64 dB` at `20 kHz` for two channels with `10 kΩ` legs. With `100 Ω` it is `−98 dB`.
* Use **4-layer PCBs** for dense audio boards so unbroken ground/rail planes isolate summing junctions, `SSI2164` current inputs, relay/LED returns, and thermal vias.
