# Independent review of two B:MIX layouts on A2.9: mixer P4 and Claude's

22 December 2026. Reviewed from the commits, in copies of my own. Nothing was changed or committed in the two workspaces. There I only read the earlier review files and ran one read-only `git status` at the end.

| Layout | Commit | Boards | Findings |
|---|---|---|---|
| mixer P4 | `29586de` | Face (2 layers) and Engine (4 layers), `mixers/boards/B-MIX-P4/` | MX-1 to MX-17 |
| Claude's | `41bf2fa` | control and main (4 layers each), one panel, `mixers/kicad/B-MIX/` | CL-1 to CL-15 |

## Verdict

Neither layout has a blocker. Both match the circuit, both stacks mate pin for pin, and both pass DRC with schematic parity at every severity.

**I would build Claude's layout today.** It builds in one order with ordinary stack headers and metal M2.5 spacers, and KiCad itself checks every stack pin because the connectors are in its schematic. Its weak point is audio: the VCAs sit on the rear over the ±12 V planes, so supply noise reaches the bus at −45 dB at 20 kHz (CL-1). I calculate that as inaudible, but it is the largest stray path on either board and a plane cut-out removes it.

Mixer P4 has the better audio layout around the VCAs. Its open points are in the build: stack connectors missing from the schematic (MX-1), spacer holes with tracks under the spacer (MX-2), no reference designators on the silkscreen (MX-3), two orders and Samtec connectors (MX-11).

## How I checked

| Check | Tool | Result files |
|---|---|---|
| Sources | `git archive <commit> mixers` into `src/p4` and `src/cl` | `src/` |
| ERC | KiCad 10.0.5 `kicad-cli sch erc`, all severities | `out/erc/` |
| DRC with parity | `scripts/run_drc.py`: `kicad-cli pcb drc --schematic-parity --severity-all --refill-zones --all-track-errors`, each board with its own rule file | `out/drc/` |
| Parts, values, footprints, nets | `scripts/parity.py`: netlist exported from each schematic against the pad nets of the boards | `out/net/`, `out/dump/` |
| Stack mating | pad position and net of every pin, front board against rear board | section 1 |
| Lengths, layers, vias | `scripts/netlen.py` | `out/netlen.txt` |
| Crosstalk | `scripts/field.py`, a 3D electrostatic field solution on a 0.05 mm grid, 112 nets solved | `out/field/`, `out/xtalk.txt`, `out/near.txt` |
| Planes, ground vias | `scripts/planes.py` | `out/planes.txt` |
| Rails and decoupling | `scripts/power.py`, `scripts/decouple.py` | `out/power.txt`, `out/decouple.txt` |
| Minimum features | `scripts/audit.py` | `out/audit.txt` |
| Spacers, hand joints, placement files | `scripts/spacer.py`, `scripts/hand.py`, `scripts/cpl.py` | `out/spacer.txt` |
| JLCPCB limits, fees, stock | pages and part records fetched on 22 December 2026 | `web/` |

**Crosstalk method.** The solver sets one net (the victim) to 1 V and all other copper to 0 V, including tracks, pads, via and hole barrels and the zone fills on every layer. The charge induced on each other net is its mutual capacitance Cm. For a summing node with resistance R the figure is 20·log10(2π·f·Cm·R) at f = 20 kHz. It falls 6 dB per octave, so subtract 26 dB for 1 kHz. R is 20 kΩ for VCA inputs and current-to-voltage nodes, 68 kΩ for the input stages and 10 kΩ for the main bus. Limits: FR-4 at 4.4 everywhere, no solder mask, no part bodies, no connector pins between the boards, and only copper within 2 mm of the victim. JLC04161H-7628 is assumed for the four-layer boards (0.21 mm from each outer layer to the nearest inner layer).

**Not done.** No live JLCPCB price for the bare boards (the price request was refused), so board prices are an estimate. No stability simulation. Hand-fitted parts are not priced.

## Side by side

| | mixer P4 | Claude's |
|---|---|---|
| ERC | 0 | 0 |
| DRC, own rules, all severities | 0 violations, 0 unconnected on both boards | 0 and 0 on both boards and on the panel |
| Parity | 18 + 4 net-name warnings, no real difference (see section 1) | 0 |
| Parts of the circuit on the boards | 572 of 572 | 576 of 576 |
| Stack connectors in the schematic | no (MX-1) | yes |
| Stack pins that mate with the same net | 72 of 72 | 72 of 72 |
| Layers | Face 2, Engine 4 | 4 and 4 |
| Ground vias per cm² | 1.1 and 2.7 | 5.3 and 6.9 |
| Supply | 0.5 mm tracks, up to 0.16 Ω to a chip | planes on In2 |
| VCA inputs | 3.6 mm at most, no via, over ground | 18.5 mm at most, one via each, over the supply planes |
| Worst VCA-input crosstalk at 20 kHz | −104 dB | −83 dB |
| Supply rail into the bus at 20 kHz | −82 dB | −45 dB (CL-1) |
| Worst figure found at 20 kHz | −73 dB, rectified meter net into the left bus (MX-5) | −45 dB, CL-1; next −79 dB (CL-3) |
| Decoupling, 34 supply pins | all within 2.2 mm, same side | all within 2.2 mm, six through one via |
| Panel positions, 36 sites | all within 0.005 mm | all within 0.005 mm |
| Spacers | M2, insulating only (MX-2) | M2.5, clean 2.9 mm keep-out |
| Silkscreen references | none | 29 |
| JLCPCB orders | two | one panel |
| Assembly fees for five | $134.14 | $111.12 |

## 1. Correctness

**Two commits are called A2.9.** `f6d910d` (Claude's branch) adds a Stack sheet with J709 to J712. `30fa49a` (mixer branch) has no Stack sheet. Apart from those four connectors the two schematics are identical: 572 parts with the same values and footprints, and the same 367 nets (compared pin by pin from the exported netlists).

**Parts, values, footprints, nets.**

- Claude's: 576 schematic parts, none missing, no value, footprint or net difference. Four extra board footprints are the spacer holes HOLE1 to HOLE4.
- Mixer P4 against its own schematic: 572 parts, none missing, no value, footprint or net difference. Extra board footprints are J709 to J712 and the rail footprint MH1.
- Mixer P4 against the Stack sheet of `f6d910d`: J709 to J712 differ in value, footprint and every pin net, because P4 chose another pinout and another split between the boards. This is MX-1.

**DRC.** Zero violations and zero unconnected items on all four boards and on Claude's panel. P4 shows 18 parity warnings on Face and 4 on Engine. All are `net_conflict` on unnamed nets whose naming pin is on the other board, for example `Net-(U102A-+)` against `Net-(R123-Pad2)`. My netlist comparison finds no real difference behind them.

**Stack mating.** Each pin was matched to its partner by position. No mismatch on either layout.

| Row | mixer P4 | Claude's |
|---|---|---|
| Audio row | J709 on Face with J711 on Engine: RF1 to RF6, PEAK1 to PEAK6, OK_L, OK_R, both red LED drives, OUT_L, OUT_R, BUS_L, BUS_R, +5C, 9 ground pins | J709 on control with J710 on main: RF1 to RF6, OUT_L, OUT_R, HPT_L, HPT_R, 20 ground pins |
| Control row | J710 with J712: 12 control nodes (each with 100 nF), 2 meter nodes, +5C twice, +12A, −12A, 18 ground pins | J711 with J712: KNOB, PEAK and MUTE 1 to 6, PK_L, PK_R, +5C three times, +12A, −12A, 11 ground pins |

**Order files.** Drill counts in the order ZIPs equal the boards (P4 Face 341 plated and 48 unplated, Engine 624 and 33, Claude's panel 1538 and 83). Every placement file has each machine part once, on the right side, and its BOM has the same references (P4 147 + 373, Claude's 520). Both generators fit rotations to JLCPCB's own pad templates.

**Rules looser than JLCPCB's limits.** Nothing on either layout passes only because of a loose rule: every measured feature is inside JLCPCB's published limits. The rules below would not catch a later mistake.

| Rule | JLCPCB | mixer P4 | Claude's | Smallest measured |
|---|---|---|---|---|
| Plated hole to track | 0.28 mm, 0.35 recommended | 0.20 | 0.25 | P4 0.405, Claude's 0.37 |
| Silkscreen text height and line | 1.0 and 0.15 mm | 0.8 and 0.08 | 1.0 and 0.15 | 1.0 and 0.15 on all boards |
| Silkscreen to pad | 0.15 mm | 0.15 | 0.099 (custom rule) | not measured |
| Severities | | Face sets silk overlap, text height and hole-to-hole to warning or ignore | all errors | |
| Unplated hole to track | 0.20 mm | | | P4 0.225 at Face J302, Claude's 0.263 |
| Via hole to other-net track | 0.20 mm | | | P4 0.295, Claude's 0.259 |
| Plated-hole ring, multilayer | 0.20 recommended, 0.15 minimum | | | P4 0.25, Claude's 0.20 on the stack pads (CL-7) |

## 2. Audio

**Lengths (mm, longest of each group).**

| Net group | mixer P4 | Claude's |
|---|---|---|
| VCA inputs | 3.6, no via, Engine front | 18.5 (U706B, 17 mm on the rear), one via each |
| Current-to-voltage nodes | 15.8, no via | 14.8, 14 vias in total |
| Input-stage summing nodes | 6.0 | 8.1 |
| Main bus summing nodes | 19.0 | 8.5 |
| Main bus + inputs | 19.7, three vias each | 13.2 |
| NEG_L, NEG_R | 20.7 | 72.1 with 14 vias |
| Headphone pot feed HPT | 10.0, on Face | 47.8 with three vias, across the stack |
| PH_L, PH_R to the jack | 8.5 | 18.7 |
| OK_L, OK_R (logic to the green LEDs) | 57.4, across the stack | 17.9 |
| Red LED drives | 58.5, across the stack | 7 |
| PK_L, PK_R (rectified bus) | 50.0, on Engine | 32.6, across the stack |

**Ground.** In1 is one unbroken ground region on all three four-layer boards (P4 Engine 90 % of the board, Claude's main 84 %, control 81 %). P4 Face has ground pours on both layers (76 % and 69 %) joined by 59 vias, with routing corridors up to 489 mm². P4 Engine also routes 434 signal segments (1.7 m) on In2 beside a ground fill. Claude's routes no signal on inner layers.

**Crosstalk at 20 kHz, worst net of each group.**

| Victim | Aggressor | mixer P4 | Claude's |
|---|---|---|---|
| VCA input | another channel | −104 dB | −85 dB (RF1R into U701C) |
| VCA input | other side of the same channel | below −104 dB | −83 dB (POST3R into U704A) |
| VCA input | ±12 V rails | −98 dB | −49 dB (1.44 pF) |
| Current-to-voltage node | another channel | −92 dB | −91 dB |
| Current-to-voltage node | own input, past a closed VCA | −85 dB, median −90 | −93 dB, median −108 |
| Current-to-voltage node | ±12 V rails | −99 dB | −55 dB (0.73 pF) |
| Input-stage node | another channel | −79 dB (POST4L into U501C), median −101 | −85 dB, median −102 |
| Input-stage node | rails | −84 dB (+5C) | −50 dB (+12A), median −94 |
| Main bus node | other side | −107 dB | −98 dB |
| Main bus + input | worst | −73 dB, rectified PK_L (MX-5) | −79 dB, RF3R (CL-3) |
| Headphone feed HPT | other side | −83 dB | −85 dB |
| Headphone feed HPT | rails | −116 dB | −60 dB |

**Switching lines.** Claude's keeps the LED and logic lines on the control board; only MUTE1 to MUTE6 cross the stack, each beside PEAK (47 nF) and ground. P4 sends OK_L, OK_R and both red LED drives 47 to 58 mm across the stack beside RF5 and RF6 (MX-4). In the field results the largest coupling from a logic or LED line into a solved audio node is 0.002 pF on Claude's (an LED cathode into HPT_L, −113 dB) and 0.0001 pF on P4 (−127 dB).

## 3. Power

**Load, my estimate.** About 111 mA on +12 V and 77 mA on −12 V idle; about 200 and 145 mA with LEDs and headphones.

**IPC-2221, 10 °C rise.** I = k·ΔT^0.44·A^0.725, k = 0.048 outside and 0.024 inside, A in square mil.

| Track | Capacity | Used for |
|---|---|---|
| 0.50 mm, 1 oz, outer | 1.45 A | rail trunks on both; power entry on both |
| 0.30 mm, 1 oz, outer | 1.00 A | Claude's stubs from plane to pin |
| 0.22 mm, 1 oz, outer | 0.80 A | P4 stubs to pins |
| 0.50 mm, 0.5 oz, inner | 0.44 A | P4 rails on In2 (123 mm of +12A) |

The smallest margin is 2.2 times, on P4's inner rail tracks. Both are sized correctly.

**Rail resistance.** P4 has no supply plane. From the ferrite to the furthest chip: +12A 95 mm and 164 mΩ (U101), −12A 133 mm and 160 mΩ, +5C 73 mm and 108 mΩ. Claude's feeds the planes through 7 mm of 0.5 mm track. Its README gives stubs of at most 19 mm from a plane to a chip; my path check confirms that every chip is fed from a plane.

**Decoupling.** Each of the 34 supply pins has its 100 nF within 2.2 mm on both layouts. P4: all on the chip side, no via in the path, ground via within 0.87 mm. Claude's: six paths pass one via because the SSI2164 capacitors are on the opposite side; ground via within 1.83 mm.

**U712.** About 0.27 W idle and 0.38 W with all LEDs. The tab is soldered to ground copper with 8 thermal vias (P4) or 25 (Claude's). Even with no help from the board (100 °C/W for a bare DPAK) the rise is under 40 °C. Fine on both.

**Entry and reverse protection.** Same circuit on both: P-channel Q703 in +12 V and N-channel Q704 in −12 V, gates to ground, 12 V gate drive against a ±20 V rating, then ferrite, 47 µF, 10 µF. P4 keeps the entry compact: 5.8 and 4.4 mm of unprotected track. Claude's spreads it: the unprotected −12 V runs 53.6 mm across the main board (CL-5).

## 4. Build

**Assembly service.** Both fit JLCPCB Economic assembly: one side, 0402 and larger, standard stack-up. Both BOMs are the same 40 lines and 520 machine placements per mixer: 13 basic and 27 extended.

**Stock on 22 December 2026.** Q704 SI2304DDS (C56372) 73 pieces. U710 LM2903BIDGKR (C2868210) 210, with the same chip as C3659284 (200) and C5665044 (250). Everything else is above 4,500.

**Hand work, the same on both:** 3 SSI2164, 16 LEDs in 0402 on the front side, 37 through-hole parts. That is 383 joints per mixer. Closest hand joint to a machine pad of another net: P4 0.41 mm (MX-14), Claude's 0.60 mm (J706.3 to R235.2).

**One order of five mixers.**

| Item | mixer P4 | Claude's | Source |
|---|---|---|---|
| Setup | $16.36 (two orders) | $8.18 | fee table |
| Second design on the panel | | $8.18 | fee table |
| Stencil | $3.06 | $1.53 | fee table |
| Extended parts, $3.07 each | $104.38 (34 loads) | $82.89 (27 loads) | fee table |
| SMT joints, 6,465 at $0.0016 | $10.34 | $10.34 | fee table |
| **Assembly fees** | **$134.14** | **$111.12** | exact |
| Machine parts with attrition and minimum lots | $106.39 | $105.14 | live part prices at quantity 1 |
| Bare boards | about $25 to $40 | about $35 to $60 | **estimate, not a quote** |
| **Total** | **about $265 to $280** | **about $250 to $275** | estimate |

Shipping, tax and all hand-fitted parts are excluded. The two layouts cost the same within the uncertainty of the board price. P4 also needs four Samtec connectors per mixer; Claude's uses plain 2.54 mm headers and sockets.

## 5. Mechanical

- **Panel positions.** All 36 sites on both front boards are within 0.005 mm of `Panel-map.csv`. J703 is at x = 28.05 mm on both.
- **Main LEDs.** Claude's has D702, D704, D705 and D706 all at y = 106.40 mm, side by side. P4 centres each pair on y = 106.40 mm but stacks them: D702 and D704 at 105.86 mm, D705 and D706 at 106.94 mm (MX-13). Both fit the 2.5 mm panel window.
- **Gap between boards.** 11 mm nominal on both. The tallest parts inside are the two 5.4 mm electrolytics, leaving 5.65 mm.
- **Spacers.** See MX-2. Claude's two M2.5 holes have no copper within 2.92 mm of the centre and no pad within 3.24 mm.
- **Boards.** P4: 49.73 × 110 mm each, on 63.73 × 110 mm carriers with rails. Claude's: 49.28 × 110 mm each, one 114.56 × 110 mm panel with fiducials and tooling holes. Nearest 0402 to a break-off hole: 2.47 mm (P4), 2.51 mm (Claude's).

## 6. A friend's questions

| Question | mixer P4 | Claude's | Fix without a schematic change |
|---|---|---|---|
| References readable, same direction? | None printed. Other text is 1.0 mm high, 0.15 mm line. | 29 printed, 1.0 mm high. Two directions on the main front (8 at 0°, 5 at 90°). | P4: show references for chips, connectors and diodes. Claude's: turn the five 90° ones and add more. |
| Test pads on top? | None. | None. | Add board-only pads on ±12A, +5C, GND, BUS_L, BUS_R. The rear headers already expose THRU, CV and UPM nets. |
| Tracks sized for current? | Yes, 2.2 times margin or more. | Yes. | Nothing needed. |
| Vias for ground and supply impedance? | 208 ground vias; supply on tracks. | 663 ground vias; supply planes. | P4: stitch the Face pours more densely and flood rails on Engine In2. Claude's: nothing. |
| ESD protection? | None beyond the circuit's series parts: 2.2 kΩ and 150 pF on inputs, 470 Ω on outputs, 22 Ω on headphones. | Same. | None. A TVS is a schematic change. The input filters already sit at the jacks on both. |

## Findings: mixer P4

**MX-1 · should fix · Face and Engine · J709 to J712 (144 pads)**
- Wrong: the schematic in this commit has no stack connectors. They exist only on the boards, marked "not in schematic", so KiCad's parity check skips all 144 pad nets. Their check is P4's own script `tools/stack/parity.py`.
- Evidence: `out/net/p4-A29.xml` has 572 parts and no J709 to J712; `src/p4/mixers/kicad/B-MIX/` has no `Stack.kicad_sch`. My position check finds all 72 mated pins correct.
- Fix: add a Stack sheet with P4's pinout. No circuit change.

**MX-2 · should fix · Face and Engine · spacer holes at panel (30.40, 25.90) and (36.15, 105.45)**
- Wrong: the 2.2 mm holes have no copper keep-out. Tracks pass 0.43 to 0.45 mm from the hole edge: `/Channel_2/LIVE` and `+5C` on Face, `BUS_R` on Face, `Net-(U602D-−)` on Engine. A 4 mm spacer covers them. On Engine the courtyard of C715 crosses the lower hole, and pads R221.2 and C708.1 on Face are 1.38 and 1.30 mm from the hole edges.
- Evidence: `out/spacer.txt`.
- Consequence: only insulating M2 hardware is safe, and a 4 mm hex spacer clears the C715 body by about 0.15 mm.
- Fix: keep copper 2.5 mm from each centre (five tracks move), or use Claude's M2.5 holes.

**MX-3 · should fix · Face and Engine · silkscreen**
- Wrong: no reference designator is printed. 0 of 194 footprints on Face and 0 of 384 on Engine show one. Parts can only be found with the assembly drawings.
- Evidence: `out/audit.txt`, "footprints 384, with visible silk reference 0".
- Fix: show references for chips, connectors, diodes and transistors.

**MX-4 · nice to have · stack J709/J711 · pins 21 to 29**
- Wrong: OK_L (21) and OK_R (23) sit on both sides of RF5L (22) and beside RF5R (24). The red LED drives (26, 28) sit on both sides of RF6L (27) and beside RF6R (29). Inputs 1 to 4 have ground or a filtered node beside them. These logic lines also run 47 to 58 mm.
- Evidence: pin table in section 1; `out/netlen.txt` lines 92 to 99.
- Size, estimated: about 0.5 pF between adjacent pins against 150 pF on the input gives a click of roughly 0.2 mV per LED edge in the audio band, about −87 dB below a 5 V signal.
- Fix: move the four lines to J710/J712, which has 18 ground pins.

**MX-5 · nice to have · Engine · panel (8 to 12, 115 to 117)**
- Wrong: PK_L, the full-wave rectified left bus, runs on the rear layer directly over the In2 track of `Net-(U708B-+)` for 2.2 mm, at panel x 9.6 to 11.2, y 115.5 to 116.6. The layers are 0.21 mm apart. Cm = 0.085 pF.
- Size: −73 dB at 20 kHz with J706 driven, −70 dB with it open. Because PK_L is rectified this adds even harmonics to the left bus: about −85 dB (0.006 %) second harmonic for a 5 kHz tone, −100 dB for 1 kHz. The right side is clean (−87 dB worst).
- Evidence: `out/xtalk.txt`, "Main bus + inputs"; overlap list from `scripts/near.py`.
- Fix: move PK_L out of that corridor.

**MX-6 · nice to have · Engine · panel (15.7, 76.0)**
- Wrong: a POST4L via is 0.38 mm from the summing node `Net-(U501C-−)` of input 5 right. Cm = 0.013 pF, −79 dB at 20 kHz of channel 4 into channel 5. The median of the twelve nodes is −101 dB.
- Fix: move the via 1 mm.

**MX-7 · nice to have · Engine · every channel, worst at panel (19.7, 21.2)**
- Wrong: the pre-VCA net `/Channel_1/N_R` (pad R110.1) runs 0.20 mm from the current-to-voltage node `Net-(U101D-−)` for 3 mm. Cm = 0.023 pF. A closed VCA leaks −85 dB at 20 kHz (median −90 dB); Claude's median is −108 dB.
- Fix: widen the gap at R110 and its five copies.

**MX-8 · nice to have · Engine · rails**
- Wrong: no supply plane. Rails are 0.5 mm tracks up to 133 mm long and 0.16 Ω, with 123 mm of +12A on the thinner inner layer. Margin against IPC-2221 is still 2.2 times.
- Evidence: `out/power.txt`.
- Fix: flood the free part of In2 with the rails.

**MX-9 · nice to have · Face · whole board**
- Wrong: two layers, against the project's four-layer rule in `PREPARATION.md`, which this branch reworded. Ground is two pours with 59 vias (1.1 per cm²).
- Evidence: `out/planes.txt`. I measured no penalty: the headphone nets on Face are at −83 dB or better.

**MX-10 · nice to have · rule files**
- Wrong: rules below JLCPCB's limits (table in section 1) and Face severities lowered to warning or ignore. Smallest real margin: unplated hole to track 0.225 mm at J302 against 0.20 mm.

**MX-11 · nice to have · orders**
- Wrong: two orders mean two setups and 34 extended-part loads instead of 27: $23.02 more in fees for five. The stack needs Samtec SSQ-136-01-G-S and TSW-136-07-G-S.

**MX-12 · nice to have · Face placement file**
- Wrong: Face is assembled on its bottom side, where the rotation convention is the usual trap. The file uses 180° minus the KiCad angle plus the package offset, which I believe is right. Confirm in JLCPCB's placement preview.

**MX-13 · nice to have · Face · D702, D704, D705, D706**
- Wrong: the LEDs of each pair are stacked 0.54 mm above and below y = 106.40 mm, not on it.

**MX-14 · nice to have · Face · panel (17.6, 106.1)**
- Wrong: the hand joint J702 sleeve (ground) is 0.41 mm from pad 1 of R750, the output of headphone amplifier U709B. A solder bridge shorts that output.

## Findings: Claude's

**CL-1 · should fix · main · U701, U704, U706 and their nets on the rear, for example U706 at panel (14.9, 92.9)**
- Wrong: the SSI2164s are on the rear layer, 0.21 mm above the ±12 V planes on In2. Their input and output pins and tracks couple to the supply, not to ground.
- Evidence: `out/xtalk.txt`. Per node up to 1.44 pF to +12A (`Net-(U706B-IN)`) and 0.73 pF (`Net-(U501B-−)`). Summed over the six current-to-voltage nodes of one bus: 2.1 to 2.3 pF to +12A and 0.9 to 2.0 pF to −12A. A parallel-plate estimate of one pad plus 17 mm of track gives the same 1.4 pF.
- Size: +12 V noise reaches the bus at −45 dB at 20 kHz and −71 dB at 1 kHz, even with every channel muted. P4 measures −82 dB or better.
- Consequence: 20 mV of 10 kHz ripple gives about 56 µV at the output, near the noise floor. Not audible in my estimate.
- Fix: cut the supply planes away under the three VCAs and their rear tracks and fill with ground.

**CL-2 · nice to have · main · VCA inputs, worst at panel (14 to 15, 65.5 to 66.5) and (26.4, 19.2)**
- Wrong: every VCA input passes a via and one is 18.5 mm long. POST3R couples 0.027 pF into `Net-(U704A-IN)` (−83 dB, left to right in channel 3) and RF1R couples 0.022 pF into `Net-(U701C-IN)` (−85 dB, channel 1 into channel 2). P4's worst is −104 dB.
- Fix: move POST3R away from R312 and RF1R away from R204.

**CL-3 · nice to have · main · panel (23.8, 47.0)**
- Wrong: the track of `Net-(U708B-+)`, an input of the left bus, passes stack pin J710.14 (RF3R). Cm = 0.043 pF. Input 3 right leaks into the left bus at −79 dB at 20 kHz (−76 dB with J706 open), whatever the mute.
- Fix: route that track clear of the J710 row.

**CL-4 · nice to have · control and main · HPT_L, HPT_R**
- Wrong: the 8.5 kΩ headphone feed crosses the stack. HPT_L is 47.8 mm with three vias and 7 pF of stray capacitance, of which 1.0, 0.8 and 0.7 pF go to +12A, −12A and +5C (−60 dB at 20 kHz). P4's is 6 to 10 mm and −116 dB.
- Fix: route HPT on the front layer over ground.

**CL-5 · nice to have · main · J708 at panel (45.1, 59.0) to Q704 at (45.7, 114.0)**
- Wrong: raw −12 V runs 53.6 mm (53 mΩ) across the board before its protection FET and ferrite. P4 needs 4.4 mm.
- Fix: move Q704, FB702 and C715 to J708.

**CL-6 · nice to have · main · NEG_L**
- Wrong: 72.1 mm with 14 vias for the left bus between its two stages; NEG_R needs 25.5 mm. Low impedance, so no measured penalty.

**CL-7 · nice to have · control and main · J709 to J712**
- Wrong: stack pads are 1.7 × 1.4 mm on a 1.0 mm hole, a 0.20 mm ring across the row. That is JLCPCB's recommended minimum; P4 has 0.35 mm.

**CL-8 · nice to have · rule files**
- Wrong: silkscreen-to-pad rule 0.099 mm against JLCPCB's 0.15 mm; hole clearance 0.25 mm against 0.28 mm. Measured hole to track is 0.37 mm, so nothing fails.

**CL-9 · nice to have · silkscreen**
- Wrong: only 29 of 576 references are printed, in two directions on the main front.

**CL-10 · nice to have · panel**
- Wrong: two designs in one panel add $8.18 to assembly and an unquoted amount to the bare board. Break-off holes are 0.4 mm apart against the recommended 0.2 to 0.3 mm (P4 0.35 mm).

## Findings on both

**MX-15 / CL-11 · should fix before ordering · BOM**
- Q704 has 73 pieces in stock and no checked alternate. Its part record also shows a minimum purchase of 78. U710 has 210.

**MX-16 / CL-12 · should fix · schematic**
- Two different commits are titled A2.9 (section 1). Decide which is the reference before either layout is merged.

**MX-17 / CL-13 · nice to have · stack pins 31 and 32**
- OUT_L and OUT_R are adjacent on both. Estimated −90 dB at 20 kHz behind the 470 Ω output resistors.

**CL-14 · nice to have · both, listed once · hand work**
- Sixteen 0402 LEDs per mixer are soldered by hand on the front side on both layouts.

**CL-15 · nice to have · both, listed once · test access**
- No test pads and no ESD parts on either (section 6).

## What each does better

**Mixer P4**
- VCA inputs 3.6 mm long with no via, over solid ground; 20 dB less crosstalk there.
- Supply noise into the audio path 37 dB lower.
- Headphone amplifier fed locally; pot feed 6 to 10 mm.
- Compact power entry.
- Decoupling all on the chip side with no via.
- Six identical channel blocks.
- Carrier rails included; thicker stack pad rings.

**Claude's**
- Stack connectors in the schematic, so KiCad checks every pin.
- Four layers on both boards, supply planes, three to five times the ground vias.
- Main bus nodes half as long; no signal on inner layers.
- LED and logic lines stay on the control board; every input pin on the stack has ground beside it.
- Spacer holes with a proper keep-out, for metal M2.5 hardware.
- One order, one stencil, ordinary headers; $23 less in fees.
- All DRC severities are errors; references on the silkscreen.

## Which I would build today

Claude's layout.

- It is the lower-risk build: one panel, one order, standard connectors and spacers, and no dependence on a check outside KiCad.
- Its audio weakness (CL-1) is real but, by calculation, below audibility. P4's build weaknesses need action before or during assembly.
- Cost is the same within the estimate.
- For the next revision, cut the supply planes under the VCAs (CL-1) and re-route the two tracks of CL-2 and CL-3. That would bring it close to P4's figures.

If mixer P4 is built instead: use insulating M2 hardware, pair Face R2 with Engine R2 only, and work from the assembly drawings.

## Comparison with the earlier reviews

Written after everything above. I opened the three cross-reviews only once my findings were saved; `REVIEW-before-reading-earlier-reviews.md` is that saved copy. Since then I corrected five details above after re-measuring, none prompted by the earlier reviews and none changing a severity: the overlap length in MX-5 (2.2 mm, not 13 mm), the logic-line sentence in section 2, Claude's closest hand joint (0.60 mm, not 0.55 mm), the source of the 19 mm stub figure, and the label "my estimate" on the load currents.

The earlier reviews looked at older commits: mixer P4 at `438395d` and Claude's at `75894f0`. Both layouts were reworked afterwards, so many earlier findings no longer apply.

### Earlier findings that I confirm are fixed

| Earlier finding | Now |
|---|---|
| Plated slots shorter than twice their width (both layouts) | 2.10 × 1.00 and 2.30 × 1.10 mm on both |
| P4: U709 on the Engine, headphone nets 57 to 65 mm | U709 on Face; HPT 6 to 10 mm, PH 2.7 and 8.5 mm |
| P4: SSI2164 pads 0.59 mm from 0402 pads | 1.03 mm |
| P4: placement angles off by 90° or 180° | fitted to JLCPCB pad templates; top-side offsets equal Claude's |
| P4: parts 0.95 mm from break-off tabs | nearest 0402 is 2.47 mm from a break-off hole |
| P4: 19 ground vias on Face, 2 at the regulator | 59 on Face, 8 thermal vias at U712 |
| P4: no stack part numbers, no spacer holes, 14 mm rails | Samtec parts named, two holes (see MX-2), 5 mm rails |
| P4: U501.9 beside `Net-(C502-Pad2)`, −78 dB | 0.0006 pF now, −106 dB (but see MX-6) |
| Claude's: six TLV9064 soldered by hand on the rear | on the machine side; 56 hand parts, as P4 |
| Claude's: U709 38 mm from the pot, wipers 43 and 45 mm | wipers 8.3 and 5.1 mm |
| Claude's: C419, C420, C730 far from pin or ground via | all capacitors within 2.2 mm, ground via within 1.83 mm |
| Claude's: ferrites to planes through 26 and 33 mm | 7 and 6 mm |
| Claude's: bottom paste file in the order ZIP | not in the ZIP |

### Which of my findings are new

| Finding | New? |
|---|---|
| MX-1, MX-16 / CL-12: P4's schematic has no stack connectors; two commits called A2.9 | **New.** Earlier reviews compared "excluding the stack" and did not say why. |
| MX-2: spacer holes without keep-out | **New.** The holes were added after the reviews, which had asked for them. |
| MX-3: no references on silkscreen | Raised by the neon review (nice to have). I rate it higher. |
| MX-4: logic lines beside RF5 and RF6 on the stack | **New.** The pinout changed after the reviews. |
| MX-5: PK_L over a left-bus input, −73 dB | **New.** Claude's review gave −98.5 dB for meter lines at the older commit. |
| MX-6: POST4L via at the input-5 node, −79 dB | **New.** Same node as the fixed C502 finding, different neighbour. |
| MX-7: leakage past a closed VCA, −85 dB | Raised by Claude's review (−83 to −88 dB). Confirmed. |
| MX-8: rails on tracks, 0.16 Ω | **New** as a finding. |
| MX-9: two-layer Face | Raised by both other reviews. I measured no penalty. |
| MX-10, CL-8: rules looser than JLCPCB | Partly raised (silkscreen clearance, hole clearance). |
| MX-11, CL-10: order count and panel fee | Raised; I price it from the fee table. |
| MX-12: bottom-side angle convention | Raised by Claude's review as an assumption. Still one. |
| MX-13: LED pairs stacked | In the neon review's table only. |
| MX-14: J702 joint 0.41 mm from the U709B output pad | **New.** U709 moved to Face afterwards. |
| MX-15 / CL-11: stock of Q704 and U710 | Raised. The minimum-purchase figure of 78 is new. |
| MX-17 / CL-13: OUT_L and OUT_R on adjacent pins | **New.** |
| CL-1: supply planes under the VCAs, −45 dB from rail to bus | **New** in mechanism and figure. Two reviews noted rear tracks beside the supply planes without a number. |
| CL-2: VCA inputs up to 18.5 mm, −83 and −85 dB | **New.** At the older commit the longest was 6.3 mm, so the rework made this worse. |
| CL-3: RF3R into the left-bus input, −79 dB | Probably the −79.4 dB "from another channel" in the author's own table. The place and the −76 dB open-input case are new. |
| CL-4: HPT 47.8 mm across the stack | **New.** It results from moving U709 to the jack. |
| CL-5: raw −12 V runs 53.6 mm | **New.** The mixer review measured 4.7 mm at the older commit. |
| CL-6: NEG_L 72 mm, 14 vias | **New**, minor. |
| CL-7: 0.20 mm ring on stack pads | Measured by the mixer review, not raised. |
| CL-9: few references | Raised by the neon review. |
| CL-15: no test pads, no ESD parts | **New.** |

### Earlier claims I think are wrong

1. **Neon review, CL-1, "blocker": a two-design panel may be refused for Economic assembly.** JLCPCB's fee table prices it: $8.18 per extra design under Economic PCBA (`web/pcb-assembly-price.html`). It is a fee, not a blocker. Only the bare-board surcharge is unquoted.
2. **Neon review, MX-4 and CL-5: U712 dissipates 0.7 to 1.0 W.** I get 0.27 W idle and 0.38 W with all LEDs, the same as the mixer review. The 1 W figure would need about 140 mA at 5 V.
3. **Neon review, CL-3: rear tracks crossing splits in the supply planes need stitching capacitors.** A split crossing matters for fast edges, not at 20 kHz. The real cost of rear tracks over supply planes is their capacitance to the rails, which is CL-1.
4. **Neon review, MX-6: `Net-(C705-Pad1)` beside POST2R is a should-fix.** That net has 47 nF to ground and POST2R is an op-amp output. Neither can disturb the other.
5. **Neon review, CL-6: Claude's side-by-side LED pairs are the deviation.** The brief puts all four output LEDs on y = 106.40 mm, which is side by side. P4 is the one that departs, by 0.54 mm.
6. **Claude's review, crosstalk table.** It leaves out the supply rails as a source, and so misses the largest path on its own layout (CL-1). Its −98.5 dB "from meter lines" for P4 no longer holds (MX-5).
7. **Mixer and neon reviews: Claude's VCA inputs are 1.4 to 6.3 mm and its raw supply runs 3 to 5 mm.** True at `75894f0`, not at `41bf2fa`: 18.5 mm and 53.6 mm.

### One earlier point I had missed

The neon review said P4's break-off stubs stand outside the finished edge. I re-measured. Most rows are now 0.20 mm inside. Two rows on the Engine's left edge, at panel y = 49 to 100 mm, are centred 0.50 mm outside the board edge, which is 0.30 mm beyond the panel's own edge. They must be filed flush, as P4's README says. Nice to have. Claude's rows are all 0.15 mm outside the board edge and stay inside the panel width.

### Two caveats on my own figures

- **Parity.** Neither layout has a schematic file per board, so KiCad cannot run parity on the committed board files directly, as two earlier reviews said. I ran it on copies of the schematic with the other board's parts marked "not on board".
- **Fees.** Claude's review quoted $116 for five P4 mixers by assuming JLCPCB's preferred extended parts carry no $3.07 fee. My part records have no such flag, so my $134.14 and $111.12 are upper limits. The gap between the layouts would shrink with them.

### The picks

| Review | Looked at | Pick |
|---|---|---|
| mixer | Claude's (old) and neon | Claude's |
| Claude's | P4 (old) and neon | mixer P4 |
| neon | P4 (old) and Claude's (old) | mixer P4 |
| mine | P4 and Claude's at the current commits | Claude's |

The two votes for P4 counted six hand-soldered TLV9064s, a distant headphone amplifier and an "unverified" panel against Claude's layout. The first two are fixed and the third is a published fee. What remains against it is CL-1, which no earlier review had.
