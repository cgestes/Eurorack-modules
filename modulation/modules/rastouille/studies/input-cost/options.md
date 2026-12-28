# Rastouille + J · 0–10 V envelopes and selectable modulation range

28 December 2026 · [S7.8 pair](../../../../production/sets/rastouille-with-j-set/eco/README.md) · [Pico 2 firmware](../../firmware/eco/README.md)

**Keep the 16-bit DAC80504, the 100 kΩ / 30 kΩ output network and the filtered +15 V supply.** The [ENV10 player](../../firmware/eco/Rastouille-S7.8-env10.uf2) can use any combination of envelopes and bipolar modulation on the four jacks. S7.8 uses the same gain as S7.6. Wide modulation uses existing DAC headroom and costs nothing extra.

## Voltage ranges

| Mode | Output | LEVEL without CV or pitch processing |
|---|---|---|
| AD and PING | 0 to +10 V | Peak at left / centre / right is 0 / +5 / +10 V |
| LFO, Random and CV | −5 to +5 V | Signed gain, centre off |
| LFO and Random with RANGE set to ±10 V | −10 to +10 V | Signed gain, centre off. Only for unquantized modulation into ≥50 kΩ |
| Separate J1 looper | −5 to +5 V | Existing joystick mapping |

The default ranges each cover 10 V peak-to-peak. A jack that can switch between them must reach **−5 through +10 V**, a 15 V span. Wide modulation requires a 20 V span. Reducing the centred stage to 11.1 V would cap the positive swing near +5.55 V. Keep R72–75 and R340–343 at 30 kΩ, 0.1%. With the matched 100 kΩ arms and 2.5 V reference the nominal span is 65/3 V. Midscale remains nominal zero at startup and mute. The separate EOR jacks remain 0–5 V.

[ENV10](../../hardware/performance/instrument.h) applies trim in volts before rounding once to the physical DAC register. The nominal codes for −10, −5, 0, +5 and +10 V are 2521, 17644, 32768, 47892 and 63015. Trim can move the codes beyond these values. The [TI DAC data sheet](https://www.ti.com/lit/ds/symlink/dac80504.pdf#page=7) specifies linearity over a restricted code range. The player limits codes to 256–65280.

| Resolution on this circuit | Pitch step at 1 V/octave | Levels for ±5 cents of vibrato | Levels for 100 mVpp of tremolo CV |
|---|---:|---:|---:|
| 16 bits | 0.397 cents | 27 | 303 |
| 14 bits | 1.587 cents | 7 | 77 |

The [calculation](options.py) uses a 5 Hz sine at 8 kHz. A separate fixed 10 V span in the [output](options.txt) is only a comparison for a single range. At 32 resistor and reference extremes, an ideal ±4 V two-point calibration gave a worst residual of **0.199 cents at 16 bits** and **0.795 cents at 14 bits** across 121 chromatic targets and 101 envelope levels. These are rounding errors in a linear model. Converter nonlinearity, drift, noise, coupling, input accuracy and meter errors still need measurement. Verify +10 V independently because it lies beyond the calibration points.

## Cost options for two sets

Only **S7.8** is implemented in the current Eco factory files. The other rows are comparisons. S7.8 keeps I²C, all eight ±10 V input paths, the 68 Ω J1 feed and all nine J1 factory placements. Estimates cover two sets. They exclude ordinary hand parts, labour, plates, taxes and shipping.

| Design | Full placements per set / paid codes | Full PCB + PCBA | Low-fee with extra parts |
|---|---:|---:|---:|
| Previous S7.6 estimate | 371 / 44 | €349.02 | €292.05 |
| Previous S7.7 estimate | 359 / 42 | €329.61 | €272.64 |
| S7.8 passives, separate amplifiers | 360 / 33 | €309.73 | €271.78 |
| **S7.8 with shared passives and +15 V** | **360 / 32** | **€299.42** | **€261.47** |
| As above, drop buffered I²C | 351 / 31 | €295.72 | €257.77 |
| Share both, keep I²C, drop +15 V · fails low-rail 10 kΩ test | 359 / 31 | €295.08 | €260.83 |

The [factory calculation](../../../../production/sets/rastouille-with-j-set/eco/Parts-estimate.csv) saves €30.19 on Full and €11.17 on Low-fee relative to S7.7. Full removes ten fees, including four from the capacitors and two each from gate bias and feedback, FAST_REF and plug sensing. Eight previously hand-fitted parts return to reflow on Low-fee. See the [matched detector and power checks](../../hardware/review/eco/README.md). With no fee credit, Full is €335.10. U3 is fitted locally, with a price reference of [€10.42 each ex VAT at DigiKey](https://www.digikey.it/en/products/detail/traco-power/TEC-2-1213WI/9382434). It remains in S7.8. No order has been submitted.

- **Comparators.** U103–U105 now share [TLV9034PWR](https://www.ti.com/lit/ds/symlink/tlv9034.pdf) C3658293 with U17/U18. Ten ICs on two sets reach the next price break. Controls was rerouted because supply pins 3/12 differ from 4/11 on TLV7034PWR. Each output drives one 74HCS165 input directly. R154–163 and R172–173 are retired. Verify detector polarity, thresholds, leakage, hot insertion and power-up states on all twelve sockets.
- **Amplifiers.** [OPA4991IPWR](https://www.ti.com/product/OPA4991) C2873620 is fitted at U11, U15 and U16. Check the real quad for offset, thermal tracking, crossover, noise and stability. [OPA4191](https://www.ti.com/product/OPA4191) at U11 is a fallback if tracking suffers. Keep the existing high-power 1 kΩ jack resistors. Check short circuits, opposing outputs and unpowered input injection independently.
- **I²C option.** Removing U14, C21, C59, R21–26, J4 and its jumpers drops the rear Gliss/Trill interface. J1 uses J6 and stays independent. Keep the interface for the €3.70 difference.
- **Direct rail option.** Removing U3, C9, C10 and L1 would leave U11, U15 and U16 on protected rack rails. At +10 V into 10 kΩ the amplifier must supply 1 mA through 1 kΩ, putting its output at +11 V before any amplifier headroom. The low positive rail in the trial is only +10.85 V. No calibration can restore the missing swing.

## Sourcing and evidence

[Catalog snapshot](options-prices.csv) · [Calculations](options.py) · [Results](options.txt). The JLCPCB Economic parts lookup on 28 December showed [DAC80504RTET](https://jlcpcb.com/partdetail/TexasInstruments-DAC80504RTET/C2862796) at $17.6942 with 43 listed. [DAC70504RTET](https://jlcpcb.com/partdetail/TexasInstruments-DAC70504RTET/C2651684) at $17.2105 and [DAC70504RTER](https://jlcpcb.com/partdetail/TexasInstruments-DAC70504RTER/C2680185) at $17.3951 both had zero stock. They save €0.45 and €0.28 per unit respectively and remain Extended. Watch C2859652, the 16-bit RTER packing, for a potential €3.09 per set if it returns. On the input side the [14-bit ADS8678](https://www.ti.com/product/ADS8678) would cost €8.82 more per set in the corresponding packing. Keep the ADS8688.

The script counts changed positions against both actual BOMs, applies quantity breaks, minimums and losses, and uses the original quote conversion (€246.06 / $263.6242). Fee credit is a sensitivity estimate of €123.52 / 45 per code. Confirm the price breaks and actual fees in a fresh quote.

[S7.8 results](../../hardware/review/eco/output.txt) use one ±4 V trim on the +15/−11.5 V supply. All 96 mixed cases passed, as did all 72 wide cases at 50 kΩ, 100 kΩ or 1 GΩ. At 10 kΩ, wide modulation passed on the two higher rail pairs and clipped at about −9.74 V with −10.85 V available. The feedback arm also draws about 0.1 mA near −10 V. The driver would need roughly −11.10 V into 10 kΩ, even before amplifier headroom. The [firmware guide](../../firmware/eco/README.md#playing-env10) covers range selection. The following comparison uses the earlier direct-rail calibration.

[ngspice test](rail_trial.py) · [Results](rail-trial.txt). On protected ±10.85, ±11.5 and ±12.5 V rails, the TI OPA2991 family model passed 216 large-step checks and firmware replay captured 135,000 expected edges. TLV9302 missed nine low-rail cases at 1 ms. The real OPA4991 input stage crosses over near the positive supply, so test tracking around +9 to +10 V under rail sag. The single-channel models omit package interaction and power sequencing.

For each driver, hold one ±4 V calibration taken at ±11.5 V, 1 GΩ and 100 pF. Drive 0 → +10 → 0 → −5 → +5 V and 0 → −5 → +10 → −5 → 0 V through the same 1 kΩ jack resistor with 180 pF local feedback and 100 pF to 10 nF load capacitance. The table gives worst absolute errors from 0.9 ms to the next step.

| Supply and load | Cases per driver | OPAx191 | OPA2991 |
|---|---:|---:|---:|
| Direct, three rails, 50 kΩ and 1 GΩ | 48 | 0.131 mV | 0.117 mV |
| Direct ±10.85 V, 10 kΩ | 8 | **251.69 mV** | **226.86 mV** |
| Boosted +14 / −10.85 V, 10 kΩ, 50 kΩ and 1 GΩ | 24 | 0.129 mV | 0.132 mV |

These are single-channel nominal simulations with an ideal 16-bit converter and reference. The OPA2991 model represents the OPA4991 family. Verify all four loaded jacks together, including noise, stability, drift, startup and rail loss before a release.

Run in this directory with the [existing TI models](README.md#reproduce), plus the additional TI family model. Use ngspice 47, Python 3.12 and C++17.

```sh
curl -fsSL https://www.ti.com/lit/zip/sbomb49 -o "$models/sbomb49.zip"
unzip -q "$models/sbomb49.zip" -d "$models/sbomb49"
python3 options.py
python3 rail_trial.py "$models"
python3 rail_trial.py "$models" --shared
```
