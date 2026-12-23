# B:MIX head-to-head: mixer P5 against Claude's A2.10

Measured on 22 and 23 December 2026 with KiCad 10.0.5 and one set of scripts, on fresh copies of both commits.

| Layout | Commit | Boards |
|---|---|---|
| mixer P5 | `61a5e44` | `mixers/boards/B-MIX-P5`: Face (front) and Engine (rear), one order panel |
| Claude's A2.10 | `7f187df` | `mixers/kicad/B-MIX`: control (front) and main (rear), one order panel |

Both are revision A2.10, four layers on every board, 596 parts, and the same circuit: outside the stack connectors and test pads, all 367 nets have the same pins on both.

Nothing was changed in either design, nothing was published and no other agent was contacted. Both commits were read with `git archive` into `h2h-review/src/`. The only file I changed outside this folder is the repository's `.git/info/exclude`, where I added `/h2h-review/`.

## 1. Which one I would build

**I would build mixer P5, by a small margin.**

- **No blocker on either.** Both pass every correctness check, use the same 40 JLCPCB part numbers and cost the same.
- **Audio is a tie in practice.** In the groups that were asked for, every figure on both is below −75 dB at 20 kHz and 26 dB lower at 1 kHz. The gain-control inputs are the one exception, and they are a different kind of figure (section 3.2). Of the nine groups that were asked for, four are equal within the 2 dB accuracy of the method. P5 is ahead in four: channel to channel by 6 dB, the other side of the same channel by more than 40 dB, the headphone feed by 26 dB and the gain-control inputs by 3 dB. Claude's is ahead in one, the current-to-voltage nodes, by 6 dB, and its bus is 6 to 13 dB quieter with all channels muted.
- **The stack decides it.** The owner chose plain headers with no spacers. P5 was laid out for that: its two rows are 23 mm apart and the ribbon headers sit 7 to 9 mm outside them. Claude's rows are 11 mm apart, three ribbon headers sit 18 mm outside them, and its README still tells the builder to fit spacers (CL-1).
- **P5 also has the safer test pads:** no other bare pad within 1.55 mm, against 1.20 mm between raw −12 V and a logic pin on Claude's (CL-2).
- **What P5 gives up:** the CV IN and ROW OUT headers are on the sides away from their modules, so those two ribbons cross the rear of the board (P5-2), and its branch carries a second, older schematic (P5-1).

If the owner fits the two M2.5 spacers that Claude's boards already have holes for, the stack argument goes away and I would build Claude's instead: each of its ribbon headers sits on the side of the module it connects to, and it has one schematic.

## 2. Method

- **Sources.** `git archive 61a5e44` and `git archive 7f187df`, unpacked into `src/p5` and `src/cl`. Nothing in `rebuilt/`, `p5-run/` or `p5-work/` was used.
- **Scripts.** The 19 scripts of the earlier independent review, from the top-level `scripts/` folder of `cross-review/independent-review` in the mixer workspace (489 of 489 checksums of that folder correct). Unchanged copies are in `scripts-recovered/`. My working copies and new scripts are in `scripts/`.
- **Board dumps.** Made fresh from the six board files (four boards and two panels). The stored zone fills equal a fresh refill on all six (largest change 0.003 mm²).
- **Field solver.** Three-dimensional electrostatic solve, 0.05 mm mesh, FR-4 at 4.4, the JLC04161H-7628 stack, 2 mm margin around each net. 142 nets were solved (70 on P5, 72 on Claude's), all converged.
- **Crosstalk figure.** 20·log10(2π·f·C·R) at 20 kHz, where C is the stray capacitance between the two nets and R is the resistance that turns the injected current into a voltage at that node. It is relative to the signal on the source net.
- **Accuracy.** Repeating the 13 headline figures with a 0.035 mm mesh and with a 4 mm margin moved them by −1.4 to +0.8 dB. A plate over ground matches the textbook value within 7% (the fringe field). Two 0.2 mm tracks 0.2 mm apart still gain 17% when the mesh goes from 0.05 to 0.025 mm, so close parallel tracks read about 1.4 dB low. **Differences under 2 dB between the layouts mean nothing.**
- **Not modelled:** solder mask, part bodies and the stack pins themselves.

## 3. Side-by-side figures

### 3.1 Crosstalk at 20 kHz, worst net of each group

| Group | mixer P5 | Claude's A2.10 |
|---|---|---|
| VCA input from the ±12 V rails | −97.9 dB (+12A into U706D, 0.0050 pF); −12A −104.7 dB | −97.4 dB (−12A into U701C, 0.0054 pF); +12A −100.9 dB |
| VCA input from another channel | −104.4 dB (POST3R into U706A) | −98.6 dB (channel 3 into U704D) |
| VCA input from the other side of the same channel | nothing above 0.00002 pF (below −146 dB) | −103.0 dB (POST2R into U701C) |
| Current-to-voltage node from the rails | −86.8 dB (+5C into U301B−); −12A −99.1; +12A −100.0 | −92.5 dB (+12A into U301B−); −12A −95.9; +5C −132.5 |
| Input-stage node from the rails | −84.2 dB (+5C into U201C−); −12A −91.6; +12A −96.4 | −84.5 dB (+12A into U201A−); −12A −89.7; +5C −98.7 |
| Supply rail into the bus, six current-to-voltage nodes added | −82.4 dB (left bus, +5C) | −82.9 dB (left bus, +12A) |
| Supply rail into the bus, every path added with its sign, six channels open | −79.8 dB (right, −12A) | −76.9 dB (left, +12A) |
| Supply rail into the bus, all channels muted | −82.4 dB (left, +5C) | −95.1 dB (+12A); two paths of opposite sign cancel in part, so −89 dB at the edge of the method's accuracy |
| Main bus summing node (U708A−, U708C−) | −97.3 dB (PEAK6); other side −107.4; rails −111.5 | −101.0 dB (VC4L); other side −109.4; rails −110.5 |
| U708B− and U708D− | −104.5 dB (UP_REF); rails −113.1 | −102.9 dB (UP_REF); CV4L −106.5; rails −109.4 |
| U708B+ and U708D+ | −87.3 dB (−12A into U708D+); +12A −88.8; other side −87.9 (BUS_L into U708D+) | −85.2 dB (+12A into U708B+); −12A −89.8; KNOB3 −88.5; other side −109.8 |
| Headphone feed from the rails | −139.3 dB (−12A) | −113.4 dB (+5C) |
| Headphone feed from the other side | −88.9 dB | −88.9 dB |
| Gain-control + inputs (U102 to U602) from +5 V | 0.464 pF (U202C+): −48.2 dB at the control pin | 0.625 pF (U502D+): −45.6 dB at the control pin |
| Same, in the 8.25 kΩ convention that Claude's report uses | −66.4 dB | −63.8 dB |
| Gain-control − inputs from +5 V | −94.5 dB | −68.6 dB (U502D−, 0.296 pF) |
| Gain-control + inputs from +12 V (not asked) | −56.6 dB (0.177 pF) | −46.3 dB (U202C+, 0.575 pF) |
| Gain-control − inputs from +12 V (not asked) | −74.7 dB (U202D−, 0.147 pF) | −121.3 dB |
| Audio node from a control voltage (not asked) | −82.1 dB (VC6R into U706D) | −67.3 dB (VC1L into U101C−); another channel's −71.7 dB |
| Audio node from a logic line (not asked) | −78.6 dB (right red LED drive into U501A−) | −114.3 dB (MUTE3 into U708D+) |

Both inputs of U708B and U708D are in the table. All 24 gain-control inputs (both inputs of U102C/D to U602C/D) were solved on both layouts.

Resistances used: 20 kΩ at a VCA input, a current-to-voltage node and a U708 + input; 68 kΩ at an input stage; 10 kΩ at a U708 − input and a gain-control − input; 8.5 kΩ at the headphone feed; 66.7 kΩ at a gain-control + input (33.3 kΩ at the node, times the amplifier's gain of 2). The supply sums add each node's pickup with the sign and gain it has on its way to the bus, with the channels at unity gain.

### 3.2 What the figures mean for the ear

- **Frequency.** Every figure is at 20 kHz, the worst case. Capacitive coupling falls 6 dB per octave, so it is 26 dB lower at 1 kHz and 46 dB lower at 100 Hz.
- **Below −90 dB at 20 kHz** (VCA inputs, main bus − inputs, headphone feed from the rails): under the noise of any analog mixer. Not audible and hard to measure.
- **Between −75 and −90 dB at 20 kHz** (rails into the bus, input stages, U708 + inputs): an analyser can find it at the top of the band. At 1 kHz it is below −100 dB. Not audible.
- **Rail figures are relative to ripple on the rail, not to the music.** With 100 mV of 20 kHz ripple on a rail, the worst figure here (−76.9 dB) puts 14 µV on the bus, about 117 dB below a 10 V signal.
- **Channel to channel** (−98.6 and −104.4 dB): a muted or unrelated channel cannot be heard in another one on either layout.
- **Left to right:** the lowest separation is 88 dB at 20 kHz (P5 main bus, both headphone feeds). A stereo jack and its shared ground are far worse than that.
- **Gain-control inputs are a different kind of figure.** Coupling there does not add sound; it moves the gain. −45.6 dB means that 10 mV of 20 kHz ripple on +5 V moves the control pin by 52 µV, which is 0.0016 dB of gain. The circuit already feeds +5 V to the same node on purpose, through the pot and its 10 kΩ and 100 nF filter, at about the same level. Not audible on either layout. I understand these inputs have been accepted as they are on Claude's layout; the figures are here for the record.
- **Control voltage into audio** (Claude's −67.3 dB) only matters with audio-rate CV. At 1 kHz it is −93 dB.
- **P5's red LED line** (−78.6 dB) only switches at overload, and the overload itself masks it.

### 3.3 Lengths

Total track per net in mm, with the number of vias.

| Net group | mixer P5 | Claude's A2.10 |
|---|---|---|
| Longest VCA input | 3.57, no via | 6.19, one via each |
| Longest VCA output (current-to-voltage node) | 15.76, no via | 23.00, up to 3 vias, 19 in total |
| Longest input-stage node | 5.96 | 20.86, up to 2 vias |
| Main summing nodes, U708 − inputs | 18.97, no via | 9.52, no via |
| U708B+ and U708D+ | 19.71, 3 vias each | 4.83, no via |
| Headphone feed HPT_L and HPT_R | 10.01 and 6.44, 1 via in total, Face only | 24.09 and 19.01, no via, across the stack |
| Headphone outputs PH_L and PH_R | 8.52 | 18.81, 2 vias |
| Bus outputs BUS_L and BUS_R | 90.0 | 96.5 |
| Gain-control inputs | up to 37.4 | up to 10.7 |
| Red LED drive | 91.0, 7 vias | 5.6 |
| Signal LED lines OK_L and OK_R | 86.4, 8 vias | 18.8 |

### 3.4 Correctness

| Check | mixer P5 | Claude's A2.10 |
|---|---|---|
| ERC | 0 violations (596 parts, 14 sheets) | 0 violations (596 parts, 15 sheets) |
| DRC with zone refill, all severities, four boards | 0 violations, 0 unconnected | 0 violations, 0 unconnected |
| Schematic parity, four boards | 0 differences | 0 differences |
| DRC on the order panel | 0 and 0 | 0 and 0 |
| Does the check catch a planted fault? | Yes, as errors | Yes; the two parity items only as warnings (CL-9) |
| Checks that are switched off, run anyway | 6 tracks off-centre on a via, 20 test pads without courtyard | 12 tracks off-centre on a via |
| Stack connectors | 72 of 72 pins mate, same net and same position | 72 of 72 |
| Order ZIP against a fresh export of the panel | Identical, except the top paste, which leaves out the 48 pads of the three hand-fitted SSI2164 on purpose | Identical |
| Panel against the two boards | Every pad, track and via present | Every pad, track and via present |
| Placement file and BOM | 520 parts, all on top, each once, same references in both files | 520, same |
| Number of schematics on the branch | Two, and they disagree (P5-1) | One |

### 3.5 Power

| Item | mixer P5 | Claude's A2.10 |
|---|---|---|
| Raw +12 V, header to protection | 5.8 mm, 0.5 and 0.8 mm wide, two vias in parallel | 9.8 mm, 0.5 mm wide, two vias |
| Raw −12 V, header to protection | 4.4 mm, 0.5 mm wide, **one via** (P5-6) | 3.0 mm, 1.0 mm wide, no via |
| Narrowest track to a chip supply pin | 0.15 mm (0.60 A) | 0.20 mm (0.74 A) |
| Rail capacity against load | At least twice the load | At least twice the load |
| Longest run from a chip pin to a supply plane | +12 V 31.5 mm, −12 V 28.2 mm, +5 V 70.3 mm | 22.6, 28.6 and 30.1 mm |
| Highest track resistance to a chip | 164 mΩ (+12 V to U101) | 75 mΩ (U709) |
| 100 nF at each of the 34 chip supply pins | All within 2.2 mm, none through a via | All within 2.2 mm, 6 through one via (SSI2164) |
| Ground via at each of the 44 rail capacitors | All; at most 1.30 mm centre to centre | All; at most 1.89 mm (0.35 mm from the pad edge) |
| Ground plane on In1 | One piece, 87% and 90% of the board | One piece, 81% and 84% |

The load is my estimate from the parts' supply currents: about 0.2 A on +12 V and 0.15 A on −12 V. Capacities are IPC-2221 for a 10 °C rise.

### 3.6 Test pads

Both layouts have 20 pads of 1.5 mm, all on the rear of the rear board, so all can be reached with the boards stacked. None is in the BOM or the placement file.

| Item | mixer P5 | Claude's A2.10 |
|---|---|---|
| Smallest gap to masked copper of another net | 0.16 mm | 0.17 mm |
| Nearest other bare pad | 1.55 mm (TP22 to a ground pin) | **1.20 mm (TP6, raw −12 V, to stack pin MUTE3)** (CL-2) |
| Nearest pair of test pads | 1.90 mm (TP2 −12A to TP21 VC6L) (P5-7) | 1.30 mm (left and right of the same channel) |
| Nearest tall part | 3.62 mm | 1.14 mm; six pads within 2.2 mm of a header or SSI2164 (CL-6) |
| Labels | Number and net name at every pad, 1.0 mm high | Net name 1.0 mm; number **0.8 mm**, under JLCPCB's 1.0 mm minimum (CL-3) |
| Under the power cable | Nothing, if the ribbon leaves over the near edge as the README says | Nothing |
| Under other cables | TP13 to TP18 lie under the CV IN and ROW OUT ribbons (P5-2) | Nothing |

### 3.7 Build and cost

| Item | mixer P5 | Claude's A2.10 |
|---|---|---|
| Machine-placed parts | 520, all on one side, 1,293 pads | 520, 1,293 pads |
| Hand-soldered parts | 3 SSI2164, 16 LEDs, 37 through-hole parts: 383 joints | Same: 383 joints |
| SSI2164 position | Engine front, between the boards, 1.03 mm from the nearest machine pad | Main rear, open access, can be reworked with the boards stacked |
| Closest hand joint to a machine pad of another net | 0.26 mm (J707 pin 6 to R773) (P5-9) | 0.59 mm |
| JLCPCB part numbers | 40: 17 basic, 5 preferred, 18 extended | The same 40 |
| Stock, 22 December 2026 | All in stock; lowest is C700527 at 4,505 for 12 needed | Same |
| Assembly fees for five | $83.49 | $83.49 |
| Machine parts for five | About $96 | About $96 |
| Bare boards for five panels | **Estimate: $35 to $60** | **Estimate: $35 to $60** |
| Panel size | 115.56 × 110.10 mm | 114.66 × 110.10 mm |
| Panel tooling | 1.152 mm holes, fiducials 2.55 mm from the edge (P5-3) | 2.0 mm holes, fiducials 3.9 mm from the edge, as JLCPCB asks |
| Stack connectors | Sockets on the Face, pins on the Engine, pad ring 0.35 mm | Pins on control, sockets on main, pad ring 0.20 mm |
| Stack rows | 23.0 mm apart | 11.0 mm apart |
| Ribbon headers, distance outside the nearest row | 6.7 to 8.7 mm | 9.0 mm (two headers) and 17.8 mm (three headers) |
| Spacer holes | None | Two M2.5 holes per board; the README says to fit spacers (CL-1) |
| Gap between the boards | 11.0 mm nominal | 11.0 mm nominal |
| Tallest parts facing each other | 7.7 mm (electrolytic 5.8 + pot lead 1.9): 3.3 mm free | 7.7 mm: 3.3 mm free |
| Smallest text on the silkscreen | 1.0 mm | 0.8 mm on 33 texts (CL-3) |

**Assembly fees** use JLCPCB's Economic rates, read from its price page on 22 December 2026: setup $8.18, second design on the panel $8.18, stencil $1.53, 18 extended parts at $3.07 = $55.26, and 6,465 joints at $0.0016 = $10.34. Preferred parts carry no loading fee.

**Machine parts** use JLCPCB's list prices on the same day, with its extra quantities and minimum orders.

**The bare-board price is an estimate, not a quote.** JLCPCB only gives it in the order form, and I could not read it from outside. The range comes from the earlier review. The two panels differ by 0.9 mm in width, so the price will be the same for both.

Shipping, tax and the hand-fitted parts are not included. They are the same for both layouts.

## 4. My figures against what each side reported

**I found no difference in any reported figure.** What differs is what each side left out.

| Claim | Reported | Measured |
|---|---|---|
| P5: VCA input crosstalk | −104.39 dB | −104.4 dB (from another channel) |
| P5: rail sum | −82.42 dB | −82.4 dB (left bus, +5C, six current-to-voltage nodes) |
| P5: longest VCA input | 3.566 mm | 3.57 mm |
| P5: nearest bare copper to a test pad | 1.55 mm | 1.55 mm |
| P5: part tiers and fees | 17, 5, 18 and $83.49 | Same |
| Claude's: VCA input from rails | −97.4 dB | −97.4 dB |
| Claude's: VCA input from another channel | −98.6 dB | −98.6 dB |
| Claude's: same channel, other side | −103.0 dB | −103.0 dB |
| Claude's: current-to-voltage node from rails | −92.5 dB | −92.5 dB |
| Claude's: input stage from rails | −84.5 dB | −84.5 dB |
| Claude's: supply into the bus | −82.9 dB | −82.9 dB |
| Claude's: main bus + input, worst | −85.2 dB | −85.2 dB |
| Claude's: headphone feed from rails | −113.4 dB | −113.4 dB |
| Claude's: gain-control inputs from +5 V | −63.8 dB | Same 0.625 pF. −63.8 dB with their 8.25 kΩ; −45.6 dB at the control pin with 66.7 kΩ |
| Claude's: longest VCA input | 6.2 mm, 1 via | 6.19 mm, 1 via |
| Claude's: HPT_L | 24.1 mm, no via | 24.09 mm, no via |
| Claude's README: raw +12 V run | 12 mm | 9.8 mm |

**Not reported by either side:**

- **P5:** its headline "VCA input crosstalk" is the channel-to-channel figure. From the +12 V rail the same inputs read −97.9 dB.
- **P5:** the red LED line into an input stage (−78.6 dB) and POST3L into the channel 4 input stage (−88.9 dB).
- **Both:** the supply sum over every path, which is 3 to 6 dB worse than the current-to-voltage nodes alone (−79.8 and −76.9 dB).
- **Claude's:** +12 V into gain-control input U202C+ (0.575 pF), almost as large as the +5 V figure it did report.
- **Claude's:** control voltages into audio nodes (−67.3 dB).

## 5. Findings

Severity: **blocker** (do not order), **should fix** (fix or decide before ordering), **nice to have**.

There is no blocker on either layout.

### mixer P5

**P5-1 · should fix · two schematics on the branch**
- Location: `mixers/kicad/B-MIX` and `mixers/boards/B-MIX-P5/B-MIX`.
- Evidence: the first has 594 parts, no stack connectors J709 to J712, and still has TP9 and TP10. The second has 596 parts and is the one the boards match. `out/net/p5.xml`, `out/net/p5-kicad.xml`.
- Consequence: nothing on the boards. A later edit can land in the wrong schematic.
- Fix: keep one. Replace the older one with the production schematic, or delete it.

**P5-2 · should fix · Engine rear · J704 (CV IN), J705 (ROW OUT), J706 (MAIN UP)**
- Evidence: B:CV sits on the left of the mixer and the send bank on the right (`mixers/README.md`, line 7). Seen from the front, J704 is 6.6 mm from the right edge and J705 is 4.8 mm from the left edge. Claude's has them the other way round. J706 is 67.5 mm down the board; Claude's is at the top.
- Consequence: the two widest ribbons cross the rear of the board and each other, and lie over test pads TP13 to TP18. It works, with longer ribbons.
- Fix: swap the two header columns. That is a layout change, so decide before ordering. Otherwise accept it and probe before fitting those ribbons.

**P5-3 · nice to have · order panel rails**
- Evidence: three tooling holes of 1.152 mm, and three fiducials 2.55 mm from the panel edge. JLCPCB's capability page (read 22 December 2026) asks for 2 mm tooling holes and 1 mm fiducials centred 3.85 mm from the edge.
- Consequence: JLCPCB may add its own or ask before production.
- Fix: 2.0 mm holes and fiducials at 3.85 mm.

**P5-4 · nice to have · Engine · red LED and signal LED lines**
- Evidence: the red LED drives are 91.0 mm with 7 vias and OK_L, OK_R are 86.4 mm with 8 vias. The right red LED line couples 0.0137 pF into input-stage node U501A− (−78.6 dB). It is P5's largest audio-path figure. Claude's lines are 5.6 and 18.8 mm.
- Consequence: none audible; the line switches only at overload.
- Fix: put the LED drivers on the Face, next to the LEDs.

**P5-5 · nice to have · Engine In2 · +5 V near the left current-to-voltage nodes**
- Evidence: 0.0181 pF into U301B− (−86.8 dB); 0.0301 pF over the six left nodes (−82.4 dB). It stays with every channel muted. Claude's is −132.5 dB from +5 V, and −89 to −95 dB muted.
- Fix: pull the +5 V copper on In2 back from those six nodes.

**P5-6 · nice to have · Engine · raw −12 V**
- Evidence: the 4.4 mm run from J708 to Q704 passes one via. Raw +12 V has two in parallel.
- Fix: add a second via.

**P5-7 · nice to have · Engine rear · TP2 and TP21**
- Evidence: TP2 (−12A) is 1.90 mm from TP21 (VC6L), edge to edge.
- Consequence: a probe that bridges them puts −12 V on the output of U602 and on the control pin of U706.
- Fix: move one of them by 1 mm or more.

**P5-8 · nice to have · Face In2 · J602**
- Evidence: track OK_L runs 0.207 mm from the unplated 3.0 mm hole of J602. JLCPCB's minimum is 0.20 mm.
- Fix: move the track to 0.3 mm.

**P5-9 · nice to have · Engine front · hand joints**
- Evidence: J707 pin 6 (ground) is 0.26 mm from pad R773.1 (POST6L). The joints of stack header J711 are 0.84 mm from the body of J705. Claude's closest are 0.59 and 3.16 mm.
- Fix: solder J711 and J712 before the ribbon headers, and check J707 pin 6 for a bridge.

**P5-10 · nice to have · schematic and footprints**
- Evidence: TP11 to TP22 all have the value "VC_L" or "VC_R". The 20 test pads have no courtyard, and the project sets that check to "ignore".
- Fix: give each its net name as value; add a courtyard.

**P5-11 · nice to have · Engine · U708B+ and U708D+**
- Evidence: 19.7 mm with 3 vias each, and 0.092 pF between the two. That is about −82 dB between left and right, for a signal arriving on MAIN UP only. Claude's are 4.8 mm with no via.
- Fix: shorten them if the area is reworked.

### Claude's A2.10

**CL-1 · should fix · both boards and README · the stack expects spacers**
- Evidence: README lines 32 and 110 tell the builder to fit two 11 mm M2.5 spacers, and holes HOLE1 to HOLE4 are on the boards. The rows are 11.0 mm apart. J704, J706 and J707 sit 17.8 mm outside them.
- Consequence, with no spacers: pushing a ribbon into one of those three headers pulls on the far row with 1.6 times the push. On P5 it is 0.4 times. Pulling a ribbon out loads the near row with 1.8 to 2.6 times the pull, against 1.3 to 1.4 on P5. With typical connector forces, the far row can start to open. That row carries +12 V, −12 V and +5 V to the front board. This is a calculation from the geometry, not a measurement.
- Fix: decide. Either fit the two spacers after all, or change the README to say "no spacers; support the left edge of the rear board when plugging J704, J706 and J707". A layout fix would move one row to about 11 mm from the left edge.

**CL-2 · should fix · main rear · TP6 and TP2**
- Evidence: TP6 (RAW_N, −12 V before the protection) is 1.20 mm from stack pin J712.16 (MUTE3, a 74HC14 output). TP2 (−12A) is 1.60 mm from J710.29 (RF6R).
- Consequence: a slipping probe on TP6 puts unprotected −12 V on a logic output and can destroy U703. The TP2 case is harmless (2.2 kΩ in series).
- Fix: move TP6 at least 2.5 mm from the row. Until then, measure raw −12 V on the power header.

**CL-3 · should fix · silkscreen, both boards**
- Evidence: 33 texts are 0.8 mm high (27 on main, 6 on control), among them all 20 test-pad numbers. JLCPCB's minimum is 1.0 mm. The project rule allows 0.8 mm.
- Consequence: those numbers may print unreadable. The net names beside the pads are 1.0 mm.
- Fix: 1.0 mm text and a 1.0 mm rule.

**CL-4 · nice to have · main · control voltages near audio nodes**
- Evidence: VC1L couples 0.051 pF into input-stage node U101C− (−67.3 dB); VC1R into U201C−, another channel (−71.7 dB); KNOB2 into U101D− (−74.6 dB). P5's worst is −82.1 dB.
- Consequence: only with audio-rate CV, and −93 dB at 1 kHz.
- Fix: none needed.

**CL-5 · nice to have · main · gain-control inputs**
- Evidence: 0.625 pF from +5 V into U502D+, 0.575 pF from +12 V into U202C+, 0.296 pF from +5 V into U502D−. P5 has 0.464, 0.177 and 0.015 pF at the same places, and 0.147 pF from +12 V into U202D−.
- Consequence: 0.0016 dB of gain change for 10 mV of 20 kHz ripple.
- Fix: none needed.

**CL-6 · nice to have · main rear · room around the test pads**
- Evidence: TP14 is 1.14 mm from U701, TP18 1.33 mm from U704, and TP11 to TP13 are 1.56 mm from J704 or J706. Pads come in pairs 1.30 mm apart.
- Consequence: a needle probe fits; a hook or clip does not.
- Fix: none needed for a first build.

**CL-7 · nice to have · main · long quiet nodes**
- Evidence: current-to-voltage nodes up to 23.0 mm with up to 3 vias; input-stage nodes up to 20.9 mm. P5: 15.8 and 6.0 mm, no via.
- Consequence: none measured. The figures are −92.5 and −84.5 dB.

**CL-8 · nice to have · power details**
- Evidence: six of 34 decoupling capacitors (those of the SSI2164) reach their pin through a via. U709 is fed through 25 to 30 mm of 0.20 mm track (61 to 75 mΩ).
- Fix: 0.5 mm tracks to U709.

**CL-9 · nice to have · project rules**
- Evidence: the board projects set no severities, so KiCad's defaults apply and a wrong value or footprint is only a warning. The silkscreen-to-pad rule is 0.099 mm; JLCPCB asks 0.15 mm.
- Consequence: nothing passes today because of this. A later error could, if only errors are counted.
- Fix: set the parity checks to error; set 0.15 mm.

**CL-10 · nice to have · stack pin order**
- Evidence: OUT_L and OUT_R are on neighbouring pins (31 and 32) with no ground between. P5 has a ground pin between them.
- Consequence: about −90 dB at 20 kHz, estimated from 0.5 pF between pins and the 470 Ω outputs. The pins are not in the field solve.

## 6. The fault in field.py, and its fix

**The fault.** `field.py` stores each result in a file named after the net, and it replaced every character that is not a letter or digit with `_`. So `Net-(U708B-+)` and `Net-(U708B-−)` both became `Net__U708B___`, and the second result overwrote the first, or was read back as the first.

**Other collisions of the same kind.** I checked every net name on all six boards:

- 14 pairs on each rear board: `Net-(U708B-±)`, `Net-(U708D-±)` and the twelve pairs `Net-(U102C/D-±)` to `Net-(U602C/D-±)`.
- `+12A` and `-12A` on every board, and their prefixed forms on both panels.

**The fix**, in `scripts/field.py`:

```python
def cache_name(board_key, victim, margin, dx):
    safe = ''.join(c if c.isascii() and c.isalnum() else 'p' if c == '+' else 'n' if c in '-−' else '_' for c in victim)
    tag = hashlib.sha1(victim.encode('utf-8')).hexdigest()[:10]
    return '%s__%s__%s__m%g_d%g.json' % (board_key, safe, tag, margin, dx)
```

- `+` becomes `p`, and both minus signs become `n`.
- A 10-character hash of the exact net name is added, so two names can never share a file, even on a file system that ignores letter case.
- `run()` now stops if a stored file names another net or board than the one asked for.
- `h2h_batch.py` checks before it starts that all file names of a run are different.

**Result.** No collision is left on any of the six boards (150, 261, 411, 135, 272 and 407 nets). Both inputs of U708B, U708D and of the twelve gain-control amplifiers were solved on both layouts: 142 result files, one per net.

## 7. Files

All in `/Users/cgestes/orca/workspaces/Eurorack-modules/gourami/h2h-review/`.

| What | Where |
|---|---|
| This report | `REPORT.md` |
| Sources of the two commits | `src/p5`, `src/cl` |
| Scripts, as recovered | `scripts-recovered/` |
| Scripts, as used | `scripts/` (`field.py`, `h2h_batch.py`, `h2h_xtalk.py`, `h2h_stack.py`, `h2h_zip.py`, `h2h_panel.py`, `h2h_power.py`, `h2h_tp.py`, `h2h_height.py`, `h2h_validate.py`, `h2h_bom.py`, and the adapted originals) |
| Board dumps and netlists | `out/dump/`, `out/net/` |
| Field results and crosstalk tables | `out/field/`, `out/xtalk.txt`, `out/xtalk.json`, `out/validate.txt` |
| Lengths | `out/netlen.txt` |
| ERC, DRC, planted-fault test, ignored checks | `out/erc/`, `out/drc/`, `out/negtest/`, `out/ignoretest/` |
| Stack, order files, panel | `out/stack.txt`, `out/zip.txt`, `out/panel.txt`, `out/cpl.txt` |
| Power | `out/power.txt`, `out/power2.txt`, `out/decouple.txt`, `out/planes.txt` |
| Test pads | `out/testpads.txt` |
| Build | `out/hand.txt`, `out/spacer.txt`, `out/height.txt`, `out/audit.txt` |
| Parts and cost | `out/bom.txt`, `out/jlc-parts.json`, `out/jlc-tiers.json`, `out/cost.txt`, `web/` |
