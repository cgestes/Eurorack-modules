# Rastouille + J1 · CV and component cost study

[S7.7 options](options.md) compare 14 and 16 bits, 0–10 V envelopes alongside ±5 V or ±10 V modulation, direct rack power and fewer component types for the S7.7 pair.

**Follow-up.** The [S7.7 prototype](../../../../production/sets/rastouille-with-j-set/eco/README.md) uses the OPA4991, TLV9034 and DAC80504 with a 100 kΩ / 30 kΩ network. Its [new results](../../hardware/review/eco/output.txt) supersede the 10 kΩ / 3 kΩ experiment for this revision. The original study below describes S7.5.

28 December 2026 · [S7.5 Core and Controls](../../hardware/README.md) · [J1](../../../rastouille-j/hardware/README.md) · [Current production options](../../../../production/sets/rastouille-with-j-set/README.md)

**Keep the ADA4096-4 on the first reference build. Trial TLV9304IPWR on a second Core once the protection checks below are in place.** Either TL074 model works well for ordinary ±5 V and 0–10 V CV in this circuit. Both lose the negative end of the full input range. The TLV9304 gives up just €1.11 per set against the cheapest TL074H option, preserves the range in simulation and uses the existing PW14 lands.

This is a simulation and sourcing study. No boards have been measured. All factory files and firmware keep their existing parts and behavior.

## Cost decisions

Estimated **parts savings per Core + Controls + J1 set**, using two sets, the [Full BOM](../../../../production/sets/rastouille-with-j-set/BOM-Full.csv) and small-quantity purchase rules. Fee changes are per order. Choose at most one replacement for each designator.

| Change | €/set saved | Paid codes | Decision |
|---|---:|---:|---|
| U15/U16 → TL074CPWR C96507 | 17.06 | same | Clips at the negative end |
| U15/U16 → TL074HIPWR C4370424 | 17.61 | same | Also clips on the low supply |
| U15/U16 → [TLV9304IPWR C2862599](https://jlcpcb.com/partdetail/C2862599) | 16.50 | same | First alternative to test on the bench |
| U15/U16 → OPA4191IPWR C5214822 | 7.64 | −1 | Reuses U11, similar protection question |
| U10 → [DAC80504RTET C2862796](https://jlcpcb.com/partdetail/C2862796) and new gain network | 24.94 | same¹ | New Core and firmware, promising if coarser pitch increments are acceptable |
| U106/U107 → SN74HCS165PWR C2867845 | 1.65 | −1 | New Controls layout, also addresses a stock issue |
| Omit U14 | 0.45 | −1 | Loses buffered J4 I²C. Leave fitted |

¹ On Full, dropping C60–C63 removes C107043 and adding the 3 kΩ resistors introduces C136963. C95204 already feeds R333. Low-fee hand-fits R333, so moving these new 10 kΩ parts to the factory would reintroduce a paid code. U106/U107 are already hand-fitted on Hybrid and Low-fee.

The two main changes together model **€41.44 per set, about €83 for two** before any extra protection, reference buffering, board, placement or qualification costs. Neither change cuts a feeder fee on Full. Adding the Controls shift-register change brings the Full estimate to about €43 per set plus one feeder saved per order. These figures are engineering estimates, not an available upload option.

[Price snapshot](prices.csv) · [Calculations](screen.py) · [Two and five sets](screen.txt). Prices and availability come from the JLCPCB parts catalog on 28 December, with the [27 December price breaks](../../../../pcba/prices-2026-12-27.csv) for the two shift registers and the [28 December stock check](../../../../pcba/fees-2026-12-28.csv). Use the conversion in the supplied quote (€246.06 / US$263.6242). No shipping, taxes, labor, fees or unrelated build costs are included. Recheck before ordering. Only two C5215493 were listed. The cheaper packing options ADA4096-4ARUZ C654042 and DAC81404RHBR C2915305 would save €8.50 and €6.78 per set respectively while keeping the silicon. Both had zero stock.

## Can a TL074 handle these jacks?

U15/U16 are unity followers for **CV1–4, CLK, RST and J1 CV5/6**. The stick's three wipers and switch take a separate path. J1 still requires the 68 Ω Core R1. The ADC stays at ±10.24 V. Check the ±10 V patch span even if a particular patch only uses positive CV.

At the low supply used by the [existing output test](../../../../pcba/output_check.py), −10 V is just 0.85 V above the −10.85 V rail. [TI TL07xx, rev W](https://www.ti.com/lit/ds/symlink/tl074.pdf) §5.3 puts the recommended PW14 lower edge at the negative rail plus 4 V. Even the more generous new-die common-mode figure in §5.7 is plus 1.5 V, or −9.35 V here. Non-H stock can contain either die (§9.1.1). The [TLV9304](https://www.ti.com/lit/ds/symlink/tlv9304.pdf) §6.3 recommended input range is −10.95 to +12 V on +14/−10.85 V rails.

### Results

| TI channel model | Buffer at −10 V, low supply¹ | Worst ±10 V error after trim, low supply | Worst ±10 V error, +15/−11.5 V | Rise delay | Large steps outside one ADC step after 1 ms² |
|---|---:|---:|---:|---:|---:|
| TL074 legacy | −9.3184 V | 681.28 mV | 73.01 mV | 1.38–13.00 µs | 36/216 |
| TL074H | −9.8500 V | 154.16 mV | 0.0022 mV | 1.35–12.99 µs | 18/216 |
| TLV930x | −10.0006 V | 0.0099 mV | 0.0099 mV | 1.51–13.11 µs | 0/216 |
| OPAx191 | −10.0000 V | <0.001 mV | <0.001 mV | 1.39–13.02 µs | 0/216 |

¹ CV1, low source impedance. ² All three rail scenarios combined. Every missed step targeted −10 V. The TLV930x model settled within one ADC step by 549 µs. No extra or missing gate transitions appeared in the large steps. All four models stayed under 0.015 mV of **modeled nonlinearity** after trim on ±5 V and 0–10 V sweeps. The legacy model dates from 1989 and targets ±15 V. Treat clipping voltages as illustrative, particularly beyond specified limits.

- [Plateaus and pulses](inputs.py) · [Results and model hashes](inputs.txt). Each model sees 83 plateaus from −10.25 to +10.25 V at 0.25 V intervals, three source resistances (0/1/2 kΩ), three input networks and three supply scenarios. That gives 2,241 points per model. The two outer points stress the model. Range and monotonicity checks stop at ±10 V. Sample near the end of each 1 ms plateau and check the ADC resistor balance to 1 µV. Direct DC sweeps produced inconsistent bias voltages under ngspice and were discarded.
- CV1–4 have 2.2 MΩ to ground ahead of 2.21 kΩ. CLK/RST use 220 kΩ. CV5/6 on J put the 2.2 MΩ after 2.21 kΩ. The model adds a 100 pF allowance to the first 2.2 nF. The follower drives the actual Schmitt divider and a second 2.21 kΩ / 22 nF filter into a 1 MΩ ADC load biased at 2.25 V. Model +14/−10.85, +15/−11.5 and +15/−12.5 V with 3.15/3.30/3.45 V logic, −3/0/+3 mV comparator offset and +5% first capacitor on the outer two cases. These are selected scenarios at 25 °C.
- [Large steps](recovery.py) · [Results](recovery.txt). Start at zero, then drive −4, +4, −10, +10, −10, 0, −5 and +5 V for 1 ms each. Compare the calibrated analog node against the settled connected tip. The last sample is just under 1 ms. The ADC step is 0.3125 mV, or 0.375 cents at 1 V/octave. The ADC actually scans at 4 kHz/channel in the performance image, so several readings can fall in the settling interval.
- [Firmware replay](../../hardware/bench/phase.cpp). Each candidate captured **135,000/135,000** rises in 45,000 cases across eight jacks. Reuse 135 analog traces, three 100 µs pulses with 100 µs gaps, five swings (0 to 3.3/5/9/10 V and −5 to +5 V) and 125 phases per 32 kHz read. The separate 1,024 comparator corners give 1.827–2.189 V up and 0.714–0.966 V down. The [existing behavioral follower](../../hardware/test_capture.py) also passed, with 5.28–35.99 µs rise delay. That baseline is a simplified ADA4096 proxy. No ADI transistor or vendor model was used for it.

Calibration uses the actual connected tip at ±4 V, per the [meter workflow](../../hardware/performance/README.md). It removes linear gain and offset. A 5 V source with 1 kΩ output resistance already loses 2.27 mV (2.73 cents) into 2.2 MΩ. A 30 °C change at typical offset drift alone represents about 0.65 cents for the legacy TL074 and 0.07 for TL074H or TLV9304. These examples exclude tolerances, noise, converter nonlinearity, quantization, thermal gradients and injection between channels. Tiny residuals in simulations do not predict total pitch accuracy.

### Why keep a buffer and qualify its protection?

Removing the followers would let the gate's positive feedback shift the ADC reading at the same CV. At 1.4 V both gate states are stable. Solving both networks gives 2.29–4.27 mV difference (2.74–5.12 cents) over the three source resistances. A linear calibration cannot remove that effect.

The [ADA4096-4, p. 21](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf#page=21) specifies overvoltage behavior up to 32 V past the rails even with power off. The TLV9304 has input clamps to the supplies and a 10 mA absolute limit (§6.1). [OPA4191](https://www.ti.com/lit/ds/symlink/opa4191.pdf) also lists ±10 mA as a stress limit. Neither replacement establishes equivalent protection.

With a rail held at zero, an ideal clamp, zero source resistance and the minimum 2.21 kΩ (0.1%), a 13.2 V patch could supply 5.98 mA per input, or **47.83 mA across eight** of the same polarity. This calculation bounds the external contribution under those assumptions. It cannot establish the real off-state current path or rail voltage. D12/D13 protect against reverse rail polarity and cannot be counted on to sink backfeed in the normal polarity.

Before changing U15/U16, use a current-limited fixture on a sacrificial prototype. Monitor V15, −12A, 5 V, 3V3, ADC pins and incoming current. Start with one jack and low voltage. Check both polarities, rail sequencing, one missing rail, rack off, USB only and powered operation. Stop if a rail lifts or a device approaches its limits. Only progress to multiple jacks after reviewing the individual paths. Check unplug recovery, retained calibration, false triggers, joystick presence and temperature drift against a protected reference unit. Keep ADA4096-4 if equivalent patch tolerance cannot be demonstrated.

## What else is worth changing?

### Keep U11 on the current design

[Output script](outputs.py) · [Results](outputs.txt). Reused the production circuit and thresholds on 50 kΩ and 1 GΩ with 100 pF, 1 nF, 5 nF and 10 nF, each at +15/−11.5 V and +14/−10.85 V. Drove 0 → +10 → 0 → −5 → +5 V. Checked AC peaking, overshoot on the 0/+10 V segment and worst absolute error in the last 0.1 ms of each plateau.

| U11 model | Passed including <0.25 mV at 1.9 ms | Worst error after subtracting one fixed zero¹ |
|---|---:|---:|
| TL074 | 0/16 | 0.331 mV |
| TL074H | 0/16 | 0.569 mV |
| TLV930x | 0/16 | 0.793 mV |
| OPAx191 | 16/16 | 0.003 mV |

¹ Measured at 3.99 ms in the simulated 50 kΩ / 100 pF case on +15/−11.5 V. This is a separate sensitivity check. The production limit includes offset. Failure alone does not establish oscillation. The OPA4191 still misses the earlier 0.9 ms goal at 1 GΩ / 10 nF (0.301 mV). Simply bridging U11 and keeping 1 kΩ in series loses about 196 mV at +10 V into 50 kΩ. Keep the output feedback sensing the jack side.

### U10 is the largest opportunity

At about €41.81 each, the DAC81404 costs more than both input amplifiers together. Two cheaper routes have material drawbacks.

- The [DAC61404](https://www.ti.com/lit/ds/symlink/dac81404.pdf) would save €18.05 but reduces the 10 V span to 12 bits. One code becomes 2.44 mV or 2.93 cents at 1 V/octave. Its left-aligned payload and device ID 0x0920 conflict with the [existing startup check](../../hardware/bench/protocol.h) for 0x0A60.
- The [DAC8564IAPWR](https://www.ti.com/lit/ds/symlink/dac8564.pdf) saves €30.65 on the IC alone. Its A grade allows ±12 codes integral nonlinearity. Zero-scale reset would command a large negative voltage through the centered stage below.

**Prototype the [DAC80504](https://www.ti.com/lit/ds/symlink/dac80504.pdf) with U11 retained.** It offers four 16-bit channels and ±1 code INL over the specified test range. It needs a 16-pin RTE footprint in place of 32-pin RHB, new decoupling and routing, a new SPI driver, reset handling, readback checks, range mapping and calibration. Check both the performance and J1 images. Keep V15 for U11 headroom.

[Gain and settling model](dac.py) · [Results](dac.txt). Use 5 V analog and 3.3 V logic, GAIN and REFDIV low, RSTSEL high for midscale, and at least 150 nF from REF to ground per TI. Stage all channels and update together via LDAC. Use an ideal 2.5 V reference and code source driving the TI OPAx191 model. Retain the 2.21 kΩ / 10 nF input, 180 pF local compensation and 1 kΩ series output. Per channel, connect the inverting input to the jack through 10 kΩ, to ground through 3 kΩ, and to the reference through 10 kΩ in parallel with 3 kΩ.

- The ideal transfer is `Vjack = (26 / 3) × (Vdac − 1.25 V)`. Use only the requested −5…+5 and 0…10 V ranges. Codes for −5, 0, +5 and +10 V are 17644, 32768, 47892 and 63015. Resolution changes from 0.153 to 0.331 mV, or **0.183 to 0.397 cents per code**. The wider ideal transfer span is calibration margin. Full-scale negative output is outside the tested swing.
- Across 32 combinations of ±0.1% resistors and ±5 mV reference variation, the ideal worst midscale error is 10.87 mV and the +10 V error reaches 36.10 mV before calibration. Verify power sequencing and mute during reset. Midscale reset alone cannot ensure a silent start.
- With the existing 82 kΩ / 2.2 nF feedback branch the new stage misses the 0.9 ms goal by a wide margin, up to 15.34 mV error. Omitting that branch **only on this proposed stage** gave <0.13 mV error by 0.9 ms in all 32 nominal load/rail cases. Peak positive drive was 10.96 V. The test assumes ideal DAC steps and reference. It excludes converter glitch, thermal drift and actual PCB parasitics.
- Four channels together draw up to 3.17 mA from the reference in this sequence, within the listed ±5 mA. Test interchannel coupling. Three simultaneous −5 to +10 V changes alter reference loading by about 2.25 mA. At typical 100 µV/mA regulation that suggests a 225 µV reference change, equivalent to 0.90 mV on a held +10 V channel if the full change appears ratiometrically. Measure this before choosing resistor scaling or a reference buffer. Check 8 kHz updates, pitch, noise, shorts, patch loads and stability on hardware.

### Smaller savings and availability

- The [SN74HCS165](https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf) D and PW packages share the pin functions. U106/U107 are SOIC-16 and the current DR part had zero stock. Moving both to the same TSSOP-16 as U23/U24 saves one fee on Full and retains Schmitt inputs. It requires a Controls footprint and routing change. Check panel serial data and all jack states on the revised board.
- Keep TLV7034PWR C3658291 on U103–U105. [TLV7034 PW](https://www.ti.com/lit/ds/symlink/tlv7034.pdf#page=5) uses supply pins 4/11. [TLV9034 PW](https://www.ti.com/lit/ds/symlink/tlv9034.pdf#page=5) uses 3/12. The €3.16 difference assumes rerouting and requalification.
- Keep the [ADS8688](https://www.ti.com/lit/ds/symlink/ads8688.pdf) at U9 (€7.87). It covers all eight multiplexed 16-bit bipolar inputs. Losing channels, range or the present input impedance would affect both modules.

## Reproduce

Run from the repository root with Python 3.12 or newer, a C++17 compiler, ngspice 47, curl and unzip. TI distributes the individual models. The scripts check their SHA-256 digests and use local copies only. [TI's TLV9304 product page](https://www.ti.com/product/TLV9304) links the TLV9302 family model. The output names below correspond to the checked-in text results.

```sh
cd modulation/modules/rastouille/studies/input-cost
models=$(mktemp -d)
for item in sloj068 slom513a sbomax4c sboma30b
do
    curl -fsSL "https://www.ti.com/lit/zip/$item" -o "$models/$item.zip"
    unzip -q "$models/$item.zip" -d "$models/$item"
done
python3 ../../hardware/test_capture.py
python3 inputs.py "$models"
python3 recovery.py "$models"
python3 outputs.py "$models"
python3 dac.py "$models"
python3 screen.py
```

All results here came from completed traces. Some models needed ngspice fallback convergence methods. Replaying the original OPA4197 and OPA4191 check reproduced the [production output result](../../../../production/sets/rastouille-with-j-set/Output-check.txt) byte for byte. The study neither selects parts in the generator nor modifies a factory BOM.
