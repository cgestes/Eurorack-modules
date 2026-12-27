# BAMBAM · A0.1 hardware study

**Build the punch, bass and moving folder first.** A 2 ms trigger can excite two analog resonators, one at 159 Hz and the other at 49 Hz. Select those sources with jumpers, open the desired VCAs with fixed voltages, then bring up the effects. The same signal path accepts the programmable sources later. This lets us hear the analog circuit before choosing a processor or committing to a display cutout.

This is an editable **bench schematic**. The components have footprints. There is no board layout, assembly file, controller schematic, running firmware or measured hardware. The panel still plays the browser model.

| Read or open | Contents |
|---|---|
| [Core project](../../../modules/bambam/hardware/A0/Core.kicad_pro) · [16 drawings](output/pdf/Core.pdf) | Supply, controls, trigger, two resonators, three layer paths, direct mix, rear link and stereo matrix |
| [Fracas project](../../../modules/fracas/hardware/A0/Fracas.kicad_pro) · [18 drawings](output/pdf/Fracas.pdf) | Supply, switched inputs, six sends, moving folder, rectification, resonant filters, clipping and returns |
| [BOM](BOM.csv) · [catalog snapshot](Catalog.csv) | Quantities, footprints, exact references and candidate parts for each assembly |
| [Panel parts](Controls.csv) · [connector pins](Headers.csv) · [proposed channels](Controller.csv) | 92 mechanical controls and jacks, 366 connector pins and 141 controller signals |
| [Bench instructions and validation](BENCH.md) | Jumper settings, command voltages, test points, simulated results and reproduction commands |
| [Playable panel](../../../prototypes/bambam-fracas.html) · [panel preview](../../../modules/bambam/panels/lineup.png) · [paper fit](../../../modules/bambam/panels/output/pdf/BAMBAM-fit.pdf) | Playability, pitch and sweep pages, performance controls and physical proportions |

![A0.1 analog resonators, moving thresholds and mono jack simulated from KiCad netlists](output/traces.png)

## Signal path

```text
                               CORE
Trigger ─► pulse A ─► 159 Hz ┐
          voice card DAC A ──┴─► select ─► envelope × level ─► A out ─┬─► dry A ─┐
Trigger ─► pulse B ─► 49 Hz ─┐                                         │          │
          voice card DAC B ──┴─► select ─► envelope × level ─► B out ─┼─► dry B ─┤
          voice card DAC C ─────────────► envelope × level ─► C out ─┼─► dry C ─┤
                                                                    │          │
                                      FRACAS                        │          │
                  switched A / B / C inputs ◄── rear A / B / C ─────┘          │
                         ├─ 3 sends ─► Fold ─► Focus ─► soft clip ─► F level ──┤
                         └─ 3 sends ─► Grind ─► Peak ─► hard clip ─► G level ──┤
                                                                               ▼
          voice card DAC 4 ─► clean B correction ─► gated with B Dry ────────► Mid
          voice card DAC 5 ─► filtered difference ─► analog Width ─► Side     │
                                                                   └──► M ± S/2
                                                                     L/Mono · R
```

**What lives in analog.** The two optional fixed-pitch sources, level and dry VCAs, effect sends, folding, rectification, resonance, clipping, return filters, summing and switched mono output are drawn in KiCad. Each layer has a separate tap before dry muting. Both effects run in parallel. Each receives its own three continuously adjustable send pots and six independent gate channels serve the two paths. Plugging an input into Fracas replaces that layer on both paths. Plugging an F or G output leaves its rear return intact.

**What needs the voice card.** The fixed sources decay naturally and retain residual phase. The prototype's pitch sweep, exact tuning, Brown Noise table and scan, unison, C metal/noise, per-layer saturation, clean correction and stereo processing require the proposed digital card. The bench oscillators give a useful sound with fewer dependencies. They cannot reproduce a stored patch. A hybrid patch could take analog A and programmable B independently. Start with B Sub off when using the B resonator.

**What needs the control cards.** A0 exposes commands on headers. Pot scanning, pickup, numeric editing, parameter storage, the display, CV conversion, attack timing, mutes and sweep voltages need external electronics. The analog stages require driven commands even with no processor attached. Use the [bench wiring](BENCH.md) first.

## Parts for one pair

| Captured part | Core | Fracas | Reason |
|---|---:|---:|---|
| [OPA1679IPWR](https://www.ti.com/product/OPA1679) · TSSOP-14 | 7 | 13 | Common quad for integrators, I/V, sums, buffers and steering cells |
| [SSI2164S](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) · SOIC-16 | 2 | 3 | Twenty gain cells, including four filter integrators. Hand fit, class AB |
| [LM2903BIDGKR](https://www.ti.com/product/LM2903B/part-details/LM2903BIDGKR) | 1 | 0 | Separate clock and trigger receivers |
| [1N4148W-7-F](https://www.diodes.com/part/view/1N4148W) · SOD-123 | 0 | 18 | Twelve folder, two rectifier and four clipper diodes |
| [Alpha vertical 9 mm T18](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) B10k / A10k | 22 / 0 | 10 / 8 | Linear wipers, Rectify, Res and Tone. Audio taper for six sends and two returns |
| [Alps EC11E15244G1](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) | 5 | 0 | Relative push encoders below the one display |
| [CAX 6 × 6 × 13 mm](https://www.lcsc.com/product-detail/C51927206.html) keys and separate green LEDs | 15 pairs | 6 pairs | Candidate actuators. Check cap, guide and panel depth |
| [Thonkiconn WQP518MA](https://www.thonk.co.uk/shop/thonkiconn/) | 16 | 10 | Switched mono jacks. Prove normal contact orientation with real parts |
| **All fitted references, including headers and passives** | **324** | **388** | 70 grouped lines, 712 parts. 21 bare test pads excluded |

The count excludes the LCD, controllers, mating sockets, four shorting links, cables, caps, light pipes, panel hardware and PCBs. The [JLCPCB snapshot](Catalog.csv) covers 25 of the 70 lines and 525 fitted placements. The referenced pages reported stock on 26 December 2026. C970677 adds the rating to its manufacturer string. This does not confirm order quantity, assembly class or present availability. Refresh all lines and resolve every family-level resistor selection before a PCB freeze. The shared mixer catalog uses different devices at two sites. A0 explicitly selects [Si2304DDS](https://jlcpcb.com/partdetail/SI2304DDS-T1-GE3/C56372) and [LM2903B](https://jlcpcb.com/partdetail/LM2903BIDGKR/C2868210).

Start with one-sided Economic assembly and 0402 passives. Exceptions include [1% 10 nF](https://www.digikey.com/en/products/detail/kemet/C0603C103F3GACTU/2199737) and [2% 2 nF](https://www.digikey.com/en/products/detail/kemet/C0603C202G1GACTU/12701146) C0G pairs in 0603, larger bulk and coupling capacitors, ferrites and seven 1206 output resistors. Keep the [20 MΩ](https://www.digikey.com/en/products/detail/yageo/RC0402JR-0720ML/2832972) filter nodes clean. Match the 10k, 20k and 4k99 ratios before evaluating knee accuracy.

### Power and interconnect

Each assembly has an independent keyed 2×5 Eurorack entry, ground-referenced [P-channel](https://www.vishay.com/docs/68768/si2307cds.pdf) and [N-channel](https://www.vishay.com/docs/65175/si2304dds.pdf) reverse protection, ferrites, 47 µF + 10 µF + 100 nF per rail and local 100 nF at each IC supply. Every jack output uses [1 kΩ, 1206, 250 mW](https://jlcpcb.com/partdetail/1206W4F1001T5E/C4410). A sustained ground short with 13.2 V across 990 Ω dissipates 176 mW. Verify hot derating, driver survival and output-to-output faults separately. No jack ESD arrays per the project checklist.

At TI's typical 2 mA per [OPA1679 channel](https://www.ti.com/product/OPA1679), the amplifiers alone account for **56 mA per rail on Core and 104 mA on Fracas**. That is about 3.84 W combined at ±12 V before VCAs, loads, digital rails or backlight. Measure rail current and temperature early. Keep the controller and LED boost supply external during bring-up. Check one-rail loss, reverse insertion and one unpowered end of the ribbon before rack use.

J121 ↔ J512 is straight-through keyed 2×10 IDC. Pins 1/3/5 carry A/B/C, 7 is the Core ground sense, 9/11 are 0–3.3 V sweep ramps, 13/15 carry F/G and 17 is Fracas ground sense. Pin 19 is open. All even pins are ground. Drivers have 100 Ω isolation. Receivers use four 20k resistors to subtract the remote reference, held locally by 100 Ω. Check source impedance mismatch, cable length, common-mode rejection and crosstalk. No power travels on this cable. Use 2.54 mm unshrouded headers for the bench cards. Final stack height and board partition are open.

## Proposed controllers, outside the two schematics

| Device | Core | Fracas | Allocation |
|---|---:|---:|---|
| [Teensy 4.1](https://www.pjrc.com/store/teensy41.html) / [Pico 2](https://www.raspberrypi.com/products/raspberry-pi-pico-2/) | 1 Teensy | 1 Pico | Core handles synthesis, screen, timing and controls. Fracas can run with only its own command card and external sources |
| [PCM3168A](https://www.ti.com/product/PCM3168A) | 1 | 0 | 48 kHz TDM target. Five of eight playback channels and six capture channels |
| [DAC81416](https://www.ti.com/product/DAC81416) | 1 | 1 | 10 and 14 channels. Unipolar 0–5 V range limited to 3.3 V for gain, timing and tuning. Bipolar ±2.5 V for knees and bias |
| [MCP3208](https://www.microchip.com/en-us/product/mcp3208) | 3 | 1 | 22 and 7 wipers, 12 bits ratiometric to UI_3V3 |
| [ADS8688A](https://www.ti.com/product/ADS8688A) | 2 | 1 | Nine Core bipolar CVs. Five Fracas CVs plus the two rear timing references |
| [MCP23017](https://www.microchip.com/en-us/product/mcp23017) | 2 | 1 | Keys and LEDs. Reserve GPA7 and GPB7 for outputs. Route Hit, encoder contacts, Trigger and Clock directly to the Core processor |

[Controller.csv](Controller.csv) gives channel numbers. For eight-channel banks use integer division by eight for the device and the remainder for the input. MCU numbers are logical slots. Still to capture are physical MCU pins, clocks, voltage references, reconstruction filters, ADC buffers and biasing, level conversion, regulators, watchdog and a hard boot mute. A reset to 0 V opens the gain cells. Keep the sources muted until all commands are valid. Check bus timing, DAC settling and simultaneous updates at a tentative 10 kHz control rate.

- **Clean sub.** DAC 4 should supply the synchronous difference between the desired anchored B and the processed B already on Direct. Apply the same dry trim to both. Mute the correction whenever B Dry or B Sub is off. Measure phase alignment before enabling it.
- **Width.** Keep independent phase and saturation state for A, B and C. Apply each Widen after its own saturation. Add the unison and detuned return differences. High-pass the resulting Side signal with a target stopband through 240 Hz before DAC 5. The hardware Width VCA scales it once. **A0 has no bass filter on the Side input.** A raw bass signal there will widen the bass. The browser's look-ahead, stereo headroom and 12.5 ms filter delay need a real-time solution.
- **Scope.** J124 exposes post-envelope A/B/C, Mid, inverted Wet and inverted Side. Use high-impedance ADC conditioning. Do not feed these bipolar taps straight into the codec. Display the last complete triggered hit. Fracas threshold telemetry is absent. Its on-screen fold curve would be an estimate.
- **Pot assignments.** M1–M4 are RV119–RV122, linear pots without push contacts, Map buttons or individual displays. Hold a silver encoder for 550 ms, release, then tap encoder 1–4. Encoder 5 cancels. Use the main screen for pickup feedback. The five values stay above the encoder row and the six page keys below it.

## Display and panel

The 54 HP face is 274.02 mm wide. The [Newhaven 4.3-inch drawing, page 4](https://newhavendisplay.com/content/specs/NHD-4.3-480272EF-ASXP.pdf#page=4) gives 95.04 mm active width, 5.23 mm left offset and a 105.5 ±0.2 mm housing. Centering the pixels at x = 222.5 mm puts the right edge at **275.25 mm**, a **1.23 mm overhang** before tolerance or supports. A nominal 480 × 272 screen allows 96 pixels per encoder column. Its 3.3 V RGB interface and nominal 25.6 V / 40 mA backlight need a display controller and current-regulated boost stage.

Keep the existing panel for grip tests. Try a **56 HP Core** with the whole screen and encoder group moved 4 mm right. That gives about 4.93 mm nominal right clearance and frees the Edit side. Check mounting rails, bolt keepouts, FFC bend, pot brackets, nut clearance, the encoder switch stroke and light paths on a physical coupon. An alternate narrow housing could retain 54 HP. No dimension is frozen. The 40 HP Compact variant needs a different display.

Follow the [design checklist](../../../../DESIGN-CHECKLIST.md), [PCB rules](../../../../PCB-DESIGN.md), [panel drawings](../../../../hardware/README.md) and [audio guidance](../../../../hardware/AUDIO-BLOCKS.md) before routing. Keep the analog stages close, the ground plane continuous under the VCAs and digital returns away from summing inputs. Leave test pads accessible with the boards stacked.
