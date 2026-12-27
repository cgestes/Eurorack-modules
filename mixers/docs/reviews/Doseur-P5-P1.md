# Doseur P5 and P1 engineering review

23 December 2026 · Codex · Routed boards at `3319434` · [Checklist](../../../DESIGN-CHECKLIST.md)

**CV P2 follow-up, 23 December 2026.** The hold below applies to CV P1. [CV P2](../../modules/doseur-cv/README.md) addresses Codex-01 and Codex-02 in the design. R102 through R602 now use 125 mW parts, R707 adds a second rail load and two 200 kΩ resistors per channel shift the right amplifier inputs while retaining the nominal balance law. The [updated checks](../../shared/circuits/Checks/results.txt) include hard left and the [TI transient](../../modules/doseur-cv/Core/Balance.txt) gives 0 V at pin 5. Confirm rotation, temperature, absolute level and recovery on the prototype.

**Send P2 follow-up, 23 December 2026.** [Send P2](../../modules/doseur-send/README.md) addresses Codex-05. R401, R501 and R601 now clear the mounting tabs by 0.501 mm. All 36 tabs pass the 0.50 mm clearance check on the Face and the mirrored panel. The [updated field model](../../modules/doseur-send/Core/Coupling.csv) puts the three right UP lines at 1.16, 1.25 and 1.13 fF into their respective left summing nodes. Confirm stereo separation and inspect the solder joints on the prototype.

**Mixer P5 follow-up, 23 December 2026.** [The revised Engine](../../modules/doseur/README.md#supply-copper-near-the-vcas) addresses Codex-06. The In2 ±12 V fills now clear all three SSI2164s and all twelve input nets. The largest modeled rail coupling on the five affected nets changes from 2.584 to 2.582 fF. See the [new results](out/doseur-vca.csv) and [track-only rail check](out/doseur-power.txt).

## Original review at `3319434`

All six boards and the three assembly panels were fully routed. **Hold the CV P1 order until the input rating is settled.** The mixer and Send can proceed to controlled prototype tests with the limits below. No open nets or connector swaps turned up. This is a CAD review with numerical screens. There are no physical test results or supplier sign-offs.

## Findings in priority order

### Codex-01 · High · CV input resistor has almost no margin at −12 V

The P1 production BOM specified [C25879](https://www.lcsc.com/product-detail/C25879.html), 2.2 kΩ ±1%, 0402, 62.5 mW at R102, R202, R302, R402, R502 and R602. The old calculation used 100 mW for the 0603 in the source circuit. The P1 VCA input connects through this resistor to pin 3 of the [BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf#page=3), with pin 1 at ground and pin 2 at +5 V.

At −12 V DC and 2178 Ω, power is (12 − Vf)² / 2178. A 0.35 V drop gives **62.32 mW**, leaving 0.18 mW. The rating is reached at 0.333 V. At 0.30 V the result is 62.85 mW. These are sensitivity cases. Nexperia supplies no minimum forward drop, and the actual temperature and source resistance matter. The old ±12 V guarantee cannot be justified. At +12 V on six inputs the estimated injection is 18.3 mA at 0.35 V drop. Check for a rise on TP2 with all six driven, since the assumed 24 mA load depends on typical amplifier current.

**Disposition.** Keep VCA within 0 to +5 V for bring-up. The calculation in `3bae70d` checks the six ordered parts, and the schematic notes and guides have been corrected. The order remains unchanged. To retain bipolar overload tolerance, qualify [Yageo AC0402FR-7W2K2L](https://www.digikey.com/en/products/detail/yageo/AC0402FR-7W2K2L/19913155) for these six sites. It has the same resistance, tolerance and package with a 125 mW rating. The zero-drop bound of 66.12 mW would use 53% of that rating. Check derating, land pattern and assembly stock before substituting. Recheck both polarities on all six channels.

### Codex-02 · High · BAL can drive the CV amplifier outside its input range

On U101B and its five repeats, the right channel's non-inverting input is fed by 100 kΩ from K and 200 kΩ from BAL. Before clamp conduction its voltage is (2K + BAL) / 3. At BAL = −5 V the divider asks for less than −0.1 V whenever the actual K voltage is below 2.35 V. This affects a substantial part of the knob travel. The [TLV9064 recommended range](https://www.ti.com/lit/ds/symlink/tlv9064.pdf#page=10) starts at −0.1 V on this supply.

The P1 ngspice sweep in `3bae70d` gave −0.61 V at full left with a generic input diode. The P1 simulation deliberately omitted this region from its range assertion. Actual clamp voltage, shared-die effects and recovery remain uncertain. This result alone does not establish damage.

**Disposition.** Sweep BAL through −5 V and back at full left and near the 2.35 V K boundary. Repeat with VCA open and at 2.5 V. Measure U101 pin 5, TP7 and TP8. Record absolute level, opposite-side movement (target ≤5 mV) and recovery. To guarantee the entire BAL range, shift the input bias and compensate the transfer function so the pin stays in range. A successful recovery test alone cannot establish that guarantee.

### Codex-03 · Medium · Mixer headphone heating under low loads

For U709 at full volume, both buses at 11.2 V peak square, ±12 V supplies and 40 °C ambient, the existing [linear power estimate](../../shared/tools/stress_check.py) gives the following junction temperatures. The [OPA1688 SOIC-8 data](https://www.ti.com/lit/ds/symlink/opa1688.pdf#page=4) give 116.1 °C/W on the reference board and a 150 °C absolute maximum.

| Stereo load per side | Nominal pot | +20% pot |
|---|---:|---:|
| 32 Ω | 119 °C | 128 °C |
| 16 Ω | 149 °C | 161 °C |

The high-pot 16 Ω case requests 47.3 mA per side and dissipates about 1.04 W in the package. Real temperature depends on copper, enclosure, waveform and limiting. Start with 250 Ω and 32 Ω stereo dummy loads. Measure current, THD and temperature after stabilization. Leave 16 Ω and a mono plug shorting the ring outside the supported configurations pending separate tests.

### Codex-04 · Medium · Send input headroom above +10 V

The 12 ROW IN followers on U101, U201 and U301 see a 100 Ω transmitter, 2.2 kΩ series resistor and 1 MΩ pulldown. On ±12 V the [OPA1679 linear common-mode range](https://www.ti.com/lit/ds/symlink/opa1679.pdf#page=8) ends at +10 V. A +10 V POST peak gives +9.98 V at the pin. A hot channel reaching the estimated +11.2 V swing would present +11.17 V, outside that range. The linked simulation uses ideal stages. The mixer bus can be quiet while one POST clips.

**Disposition.** Sweep a single hot channel while probing the input and TAP output, then repeat through a second Send. Check positive peaks and recovery with all three pot loads. Keep input peaks below the measured linear limit. If full swing is required, provide attenuation and recover the gain, or qualify a wider-input buffer.

### Codex-05 · Medium · Send pot tabs close to summing resistors

On Send P1 the mounting slots of RV204, RV205 and RV206 were about **0.224 mm** from pad 2 of R401, R501 and R601 respectively. These 0402 pads connect to the inverting summing inputs. The gap is between exposed copper lands. The via-hole criterion is a separate measurement. Use a fine tip, avoid flooding the tabs and inspect all three for bridges under magnification before power. Move these parts apart on the next placement pass if repeatable hand assembly proves difficult.

### Codex-06 · Layout exception · Mixer supply pours below VCA tracks

The P5 Engine at `3319434` had In2 supply copper under U701 A–D and U704 D input traces, contrary to checklist section 4. In1 contains ground between the rails and all twelve F.Cu input centre lines at 20 µm sampling. The original field solutions gave at most 2.584 fF from either ±12 V rail on those five inputs. The largest rail value across all twelve is 5.040 fF from +12A to U706D, outside that group. POST3R to U706A measures 2.402 fF, consistent with the earlier result.

The model uses a 50 µm mesh, 2 mm margin and εr = 4.4. Blanks mean below the 0.02 fF reporting threshold. It excludes the assembled stack, cables, magnetic effects and common return impedance. The new layout retains the ground shield. Measure rail feedthrough and channel bleed on the prototype. Mixer Face also has 3.13 ground vias/cm² against the approximate 5–6 target. Check return noise under meter and headphone load.

## Evidence and limits after the CV P2 update

[Per-board results](out/doseur.txt) include board hashes, IC pin-to-capacitor pairs, ground returns and closest hand-solder lands. The [circuit runs](../../shared/circuits/Checks/results.txt) cover 5,040 CV outputs over three temperatures and four linked patterns of 1,300 gains. The shared simulations use the expander source circuits. The mechanical, release, connector and part checks use the routed Send P2 and CV P2 projects. The original P1 results and scripts are preserved at `3bae70d`.

| Module | Stack contacts | Rear test pads | Minimum via hole to SMD | Machine parts | Face / Engine visible references including probes |
|---|---:|---:|---:|---:|---:|
| Doseur P5 | 72 | 20 | 0.2750 mm | 520 | 65 / 60 |
| Doseur Send P2 | 72 | 12 | 0.2266 mm | 238 | 41 / 36 |
| Doseur CV P2 | 48 | 18 | 0.2870 mm | 211 | 26 / 44 |

- KiCad 10.0.5 passed ERC and zone-refilled DRC with schematic parity for all three products. All nine boards have matching validation hashes and custom via rules. Independent via checks use outward 1 µm polygons, zero tolerance and downward rounding. All 62 bypass pairs have a ground via within 0.865 mm of the capacitor ground pad centre.
- Stack coordinates, nets, keyed cable pin sequences, ground returns, electrolytics and polarity paths agree. The fitted [P-channel](https://www.vishay.com/docs/68768/si2307cds.pdf) and [N-channel](https://www.vishay.com/docs/73234/si2306bds.pdf) devices use grounded gates and feed the protected rails through beads. CV leaves both negative power pins open. The [470 Ω main and Send output parts](https://www.lcsc.com/product-detail/C137212.html) are rated 500 mW against the 336 mW short-circuit screen.
- The six finished boards measure 110 mm high. Modeled Fab shapes and pad boxes stay inside the cut lines. All 50 rear test pads have bottom mask openings, no paste and at least 1.5 mm to exposed pad copper. Check actual lead lengths, cable bends, probe access and front-panel fit on a dry stack. Use the assembly drawings because many part references are omitted and reading directions vary. P5 still lacks a combined production book with all routing layers.
- Fresh exports of Doseur P5, Send P2 and CV P2 reproduce all three BOMs, placement lists and fabrication archives after normalizing KiCad timestamps. The revised mixer and Send field tables cover 56 and 30 nodes respectively. Confirm live stock, assembly preview, actual thermal margins and audio performance before relying on these results.

## Reproduce

Run from the repository root with KiCad 10, ngspice and uv. Export in a disposable copy because the factory scripts write order files. The first script also works without the last argument to check committed files only.

```sh
set -eu
export KICAD_PYTHON=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
work=$(mktemp -d)
git archive HEAD mixers hardware NLC/scripts/via_rules.py | tar -xf - -C "$work"
(
  cd "$work/mixers"
  "$KICAD_PYTHON" shared/tools/p5/factory.py
  for module in B-CV B-SEND
  do
    "$KICAD_PYTHON" shared/tools/expand/release.py "$module" "$work"
  done
  "$KICAD_PYTHON" ../hardware/check_panel_parts.py Doseur*/Face/Face.kicad_pcb
  python3 shared/circuits/Checks/verify.py
  python3 shared/circuits/Checks/operating_points.py
  python3 shared/circuits/Checks/linked.py
  uv run --python 3.13 --with numpy --with scipy python shared/tools/expand/fields.py docs/reviews/scripts
)
cd mixers
"$KICAD_PYTHON" docs/reviews/scripts/doseur.py "$work/mixers" > "$work/boards.txt"
diff -u docs/reviews/out/doseur.txt "$work/boards.txt"
"$KICAD_PYTHON" docs/reviews/scripts/doseur_power.py > "$work/power.txt"
diff -u docs/reviews/out/doseur-power.txt "$work/power.txt"
for m in Doseur-CV Doseur-Send
do
  cmp "$m/Core/Coupling.csv" "$work/mixers/$m/Core/Coupling.csv"
done
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 uv run --python 3.13 --with numpy --with scipy python docs/reviews/scripts/doseur_vca.py > "$work/vca.csv"
diff -u docs/reviews/out/doseur-vca.csv "$work/vca.csv"
```
