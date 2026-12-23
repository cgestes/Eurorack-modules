# B:MIX A2.9 cross-review, round 1

**Reviewer — mixer.** I reviewed `mixer-claude-routing` at `75894f0` (CL) and `mixer-neon-routing` at `3bec3e2` (NE) against the A2.9 schematic at `f6d910d`. I used the supplied comparison manifest for P1–P4 figures only. No layout was changed.

**Both circuits check out. I would hold the fabrication order until the plated slots are cleared.** CL has the shorter audio routes and a defined mechanical stack. NE puts the headphone amplifier in a better place and needs six fewer hand-fitted ICs. Its channel feedback routing and local ground returns need work. I would stay with one machine side per board for both prototypes.

## What passed

I used Git archives outside the workspaces and verified the five PCB file hashes against the pinned commits after testing. Paths below are relative to the named commit. Coordinates in findings are native KiCad millimetres unless marked panel or CPL. The panel origins are (100, 40) for CL and (60, 40) for NE.

| Check | CL | NE |
|---|---|---|
| Parent schematic | Fresh KiCad XML matches all 576 reference, value and footprint tuples and 367 named pin groups. ERC clean. | Same. Both split sheets also pass ERC. |
| Routed pads vs A2.9 | 576 parts, 1,676 numbered pads, all 367 groups including stack exact. Four additional mounting holes. The flipped control and translated main on the production panel also match all 1,676 pad centres and nets after undoing the panel transforms and prefixes. | All 572 non-stack parts, values and footprint IDs match. All 354 multi-pin groups plus 13 singletons match by endpoints after removing connectors. H1–H4 on each board replace J709–J712. Local net names and where signals cross change. |
| Mating | Control B to main F. J709 ↔ J710 and J711 ↔ J712, 72/72 coincident contacts, same net, 40 nets including 31 GND contacts. | Control B to main F. H1–H4 to like-numbered sockets, 64/64 coincident contacts, same net, 40 nets including 22 GND contacts. Neither layout has a shared net missing from its stack. |
| KiCad 10.0.5, refill and all track errors | Control, main and production panel each have 0 violations and 0 opens. **Native parity skipped** on the two individual boards. See CL-6. | Control and main each have 0 violations, 0 opens and 0 native schematic parity differences. |
| Panel | All 36 sites match `mixers/kicad/Panel-map.csv`. J703 (28.05, 112.58). D702/D705 at x 11.14/12.18 and D704/D706 at 22.96/24.00, all y 106.40. | Same 36 sites and jack. The two apertures are centred at (11.66, 106.40) and (23.48, 106.40). Each pair is vertical at y 105.85 and 106.95. See NE-7. |

Both retain straight Alpha T18 B100k singles, dual A10k RV701, DW9 ON–OFF–(ON), PJ301M12 and PJ366ST footprints. Pin positions and nominal envelopes do not establish nut, lens, solder-tail or cable fit. The two stack systems are mutually incompatible. In the findings, CL board paths start at `mixers/kicad/B-MIX/` and NE board and output paths at `mixers/pcb/B-MIX/` unless given in full.

### Board measurements

| Layout and board | mm | Layers | Track | Vias (GND) | Via OD / drill | Min track / clearance rule | Closest via drill edge to SMD | Machine / hand |
|---|---|---:|---:|---:|---:|---:|---:|---|
| CL control | 49.28 × 110 | 4 | 1,790.6 mm | 419 (279) | 0.50 / 0.30 | 0.20 / 0.15 | 0.169 mm | 140 B / 46 |
| CL main | 49.28 × 110 | 4 | 3,800.3 mm | 732 (292) | 0.50 / 0.30 | 0.20 / 0.15 | 0.171 mm | 374 F / 16 |
| NE control | 49.08 × 110 | 4 | 3,029.4 mm | 256 (53) | 0.60 / 0.30 | 0.15 / 0.15 | 0.150 mm | 168 B / 48 |
| NE main | 49.08 × 110 | 4 | 6,569.2 mm | 433 (59) | 0.60 / 0.30 | 0.15 / 0.15 | 0.150 mm | 352 F / 12 |

I measured via holes against outward-rounded polygons including same-net pads. No drilled via enters a solder pad. All four boards have one connected In1 GND fill, no signal track on In1, and every GND via centre in the fill. CL uses In2 for +5C on control and three supply regions on main. NE routes 1,406.6 and 2,728.2 mm on In2. Its B.Cu signals therefore lack a continuous adjacent reference layer. GND stitching accounts for 571 of CL’s 1,151 vias versus 112 of NE’s 689. This explains nearly the entire via-count gap.

**Fabrication margins.** For ordinary multilayer 1 oz, [JLCPCB’s capability table](https://jlcpcb.com/capabilities/pcb-capabilities) lists 0.09/0.09 mm track/space, 0.15/0.25 mm via drill/diameter, 0.20 mm via drill separation, 0.15 mm minimum PTH annulus and 0.15 mm SMD pad spacing on different nets. Measured minima across the four boards are 0.371 mm via-to-via hole gap, 0.20 mm plated pad ring, 0.15 mm between U710 pads and ≥0.40 mm between different SMD components’ pads. [Component spacing guidance](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) distinguishes packages. A common KiCad 0.25 mm hole-clearance setting alone cannot enforce JLCPCB’s 0.28 mm PTH-to-track and 0.30 mm inner PTH-hole-to-copper figures. Measured unrelated track gaps at plated holes are ≥0.370 mm and inner-layer gaps ≥0.400 mm. Slots, mixed drill spacing, same-net gaps and legends merit separate checks below.

### Audio paths

Lengths below are total routed copper on each named net, including branches, excluding vertical barrels, pads and pours. Entries give **mm / vias**. Wiper and amplifier output rows include their shunt or feedback branches.

| Net or family | CL | NE |
|---|---:|---:|
| 12 SSI2164 IN nets | 33.02 / 13 | 113.93 / 15 |
| 12 series compensation R–C links | 13.30 / 0 | 50.40 / 4 |
| 12 SSI outputs into channel B/D inverting inputs | 157.35 / 24 | 241.90 / 23 |
| 12 channel A/C input summing nodes | 61.77 / 4 | 241.42 / 18 |
| U708.2 L and U708.9 R main sums | 12.42 / 0 and 11.50 / 0 | 18.41 / 0 and 20.79 / 2 |
| U708.6 and .13 second stages | 4.27 / 0 and 5.16 / 0 | 10.09 / 0 and 9.72 / 0 |
| Twelve POST nets | 699.56 / 89 | 1,104.32 / 62 |
| BUS L + R, both boards | 230.94 / 13 | 108.49 / 9 |
| RV701 wipers L and R | 43.14 / 4 and 45.44 / 1 | 9.01 / 0 and 18.31 / 0 |
| U709 outputs to the 22 Ω resistors, L and R nets | 18.88 / 0 and 29.65 / 0 | 6.76 / 0 and 9.79 / 0 |
| R747/R750 to J703 L and R | 18.32 / 3 and 4.80 / 0 | 7.18 / 0 and 7.42 / 1 |

Parallel lengths below are individual same-layer straight overlaps, with edge-to-edge gaps. These identify places to test. PK and PEAK are detector signals. The comparator’s open collector is a separate switching source. They do not predict a measured isolation figure or prove oscillation. The [SSI2164 application circuits](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) and [OPA1679 layout guidance](https://www.ti.com/lit/ds/symlink/opa1679.pdf#page=25) inform the priority given to the current inputs, feedback and bypass loops.

## CL findings · mixer-claude-routing

| ID | Severity | Board and location | Evidence and consequence | Suggested fix |
|---|---|---|---|---|
| CL-1 | should fix | Control and order panel, J101–J703 jack slots and RV101–RV701 tabs | `mixers/kicad/B-MIX/pcba/B-MIX-gerbers.zip` contains 59 G85 plated slots. Fifteen are 1.85 × 1.00, thirty 1.95 × 1.00 and fourteen 1.80 × 1.10 mm. All fall below the [published 2× length guidance](https://jlcpcb.com/help/article/instructions-for-ordering). DRC has no such ratio check. This needs a fabrication decision before release. | Get written acceptance of those exact routed slots or extend the jack and tab slots to at least 2.00 and 2.20 mm, respectively. Preserve centres, verify lug fit, ring and surrounding copper, then regenerate the panel. |
| CL-2 | should fix | Main, U401.4/.11, C419/C420 and U706 C730 | C419 is 3.50 mm away in projection. C420 is only 1.76 mm away but its explicit connection takes two vias at (115.50, 87.65) and (119.10, 87.15), about 6.02 mm in plan. C730.2 has 3.67 mm to the nearest ground via and about 4.0 mm of surface return. | Reserve a short front-side pair of connections for C419/C420 before routing the rest. Add a GND stitch next to C730.2 at (118.50, 127.28). Check the complete loop, including the plane connections. |
| CL-3 | should fix | Control, RV701, U709, R747/R750, J703 | The two wiper nets total 88.57 mm with five vias. The driven outputs run side by side for 12.70 mm at 0.20 mm gap on B.Cu, x 132.4, y 118.05–130.75. The L wiper also follows PH_L for 4.0 mm at 0.40 mm. Local follower feedback itself is short, about 2.6 mm per side. The concern is pickup and coupling before the isolation resistors. | Shift U709 and its bypass pair towards RV701, place both 22 Ω parts at the output pins and route the wipers apart from the driven traces. Keep the dedicated rail contacts near this block. |
| CL-4 | should fix | Main, U601D, U201B/D, PEAK5 and RF6R | U601D is 19.77 mm, U201D 19.03 mm/4 vias and U201B 18.53 mm/4 vias. RF6R follows PEAK5 for 3.90 mm at 0.20 mm gap on B.Cu near (115.2, 119.35). The two U601 I/V nodes also run together for 2.26 mm at 0.224 mm. | Prioritize the B/D feedback pairs and SSI output escapes before POST. Route the rectifier take-off away from the adjacent channel’s input. Keep the compact U708 layout. |
| CL-5 | nice to have | Main B.Cu BUS_L and POST2L/R, control OUT_R | BUS_L is 134.12 mm/7 vias. It crosses the In2 supply boundaries near (116.8, 148.45) and (124.0, 147.15). In1 remains continuous but is farther away. POST2L/R parallel for 8.50 mm at 0.20 mm. U710.7 open collector parallels OUT_R on control F.Cu for 2.83 mm at 0.366 mm. | Put the longer bus segments on F.Cu beside GND where practical. Separate the stereo run and switch U710.7 away from OUT_R. Test meter transitions with the other channel silent. |
| CL-6 | should fix | Control and main, `mixers/kicad/B-MIX/B-MIX-{control,main}.kicad_pcb` | With `--schematic-parity`, KiCad reported “Failed to fetch schematic netlist for parity tests.” No same-stem schematic exists. The independent combined checker passed. `mixers/tools/board/make.py` lines 58–78 generate this result, but `export.py` lines 20–27 validate only PCB hashes and the saved DRC log. A schematic-only edit can leave a stale pass. | Rerun the combined checker on fresh XML at export or bind its result to a digest of all schematic sources. Label native parity unavailable for a split without matching sheets. |
| CL-7 | nice to have | Control J709.30 and front G/R marks, main U202/U402/U602 | The GND via at (123.40, 126.65) is 0.436 mm drill-edge to the GND header hole. This sits between JLCPCB’s 0.20 via and 0.45 pad-hole figures. Mixed classification needs confirmation. The 16 colour marks are 0.8 mm high with 0.12 mm strokes. U202.2 has 0.70 mm to J712.8. | Move that stitch slightly for ≥0.45 mm margin, enlarge marks to 1.0/0.15 mm and keep the rear ICs first in the assembly sequence. |

**Build and mechanical assessment.** The 114.56 × 110 mm panel flips control so all 514 machine placements face up. The 40-code BOM and CPL designator sets agree. The orientation-sensitive entries agree with the stored numbered-pad transforms. The 62 hand parts comprise 37 through-hole parts, 16 tiny LEDs, three SSI2164s and six SOIC-14 TLV9064s. The 25 manual SMD parts exceed the rough 20-part preference. Install LEDs before panel hardware, rear ICs before headers. U704 has 2.745 mm to the nearest other same-side component pad. The smallest measured hand joint to SMD gap on control is 0.605 mm at RV201.3/R119.1. Use magnification.

The two 36-way 2.54 mm rows and 2.7 mm spacer holes at panel (29, 25.9) and (29, 89.9) align. The specified 8.5 + 2.5 mm connector bodies give an 11 mm nominal gap with matching M2.5 spacers. The 5.4 mm C712/C715 envelopes face RV501 tabs, leaving 5.6 mm nominal before solder, tolerance and board flex. Check actual insertion depth, screw heads, jack tails near U712 and IDC cable exits with real parts. See `mixers/kicad/README.md` lines 27–30, 48–68.

**What I would copy into P4.** The matched spacer pair, interleaved return contacts and panel transform check are useful. The short U708 nets and generous rear VCA solder access are worth preserving in any re-placement. The supplied P4 comparison reports only 0.59 mm around its closest VCA pad.

## NE findings · mixer-neon-routing

| ID | Severity | Board and location | Evidence and consequence | Suggested fix |
|---|---|---|---|---|
| NE-1 | should fix | Main, U601.9/.13, U401D, U704.15 and R111–C109 | U601C inverting net is 47.13 mm/5 vias, including about 35 mm from U601.9 to C608.1. U601D is 31.64 mm/4 vias, U401D 30.08 mm/2. U704D IN is 24.61 mm/3. R111.2–C109.1 takes 23.81 mm/2 to span 6.32 mm directly. This adds avoidable capacitance and loop area at the most sensitive nodes. | Place each feedback R/C at its amplifier pins and keep the SSI input network together. Route these first, one channel pair at a time. Try moving the OPA row relative to the SSI pins, then reroute POST and control nets around those routes. |
| NE-2 | should fix | Main U701.16/.9, C722/C723, C519.2, U502.11 | Both U701 caps project just 1.02 mm from the pins. C722 reaches pin 16 via (78.838, 73.414) in about 8.46 mm of planar travel. C723 takes 4.71 mm. C519.2 at (76.72, 126.612) is 2.16 mm from a GND hole but its surface return winds about 7.35 mm. U502.11 takes about 10.78 mm to a grounded hole. | Give each SSI rail its own short transition by the pin. Add local ground vias at C519.2 and U502.11, then check copper continuity after refill. Include routed path and accessible ground return in the proximity check in addition to XY distance. |
| NE-3 | should fix | Control, 15 jacks and seven pots, `output/fabrication/B-MIX-control-A2.9-PROTOTYPE.zip` | Its PTH drill file has the same 59 undersized slot ratios as CL-1, including J703.S and both RV701 tabs. KiCad accepts these shapes. | Clear the exact 1.85/1.95 × 1.00 and 1.80 × 1.10 mm G85 cuts with the fab or revise them as in CL-1. Recheck all repeated sites and regenerate the ZIP. |
| NE-4 | should fix | Main and control CPLs, especially U712, Q703/Q704, U101 and U710 | `mixers/tools/finish_and_verify_bmix.py` lines 593–600 pass through KiCad positions and rotations. Main CPL line 353 gives U712 (104.05, −123.50), 0°. A numbered-pad fit against CL’s C55509 template gives (102.00, −123.50), 270°, a 2.05 mm shift. Q703/Q704 differ by 180° and U101 by 90°. These are library-convention discrepancies, with no evidence yet of actual incorrect placement. | Check the package origin, tab and pin 1 against the production drawing. Validate transforms on both faces and request [Confirm Parts Placement](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly). Never apply a blanket rotation. |
| NE-5 | should fix | Main In2, J706 UPML/UPMR, PK_R and U601D, B.Cu channel 6 input | UPML/UPMR run in parallel for 63.32 mm at 0.282 mm near x 108.37, y 65.44–128.76. UPML also follows UP_REF for 65.62 mm. More concerning, the rectified PK_R hugs U601D for 7.19 mm at 0.152 mm near (74.84, 129.50). C602.2 input and POST4R run together for 14.22 mm at 0.173 mm on B.Cu. | Break the detector/summing-node parallel run first. Move the link termination or lead it across the board on a GND-referenced layer and separate channels. Keep the upstream reference quiet. |
| NE-6 | should fix | H1–H4, C712/C715 and rear mounting | The stack uses unspecified 2 mm parts. `mixers/pcb/B-MIX/README.md` line 50 suggests ≥8.5 mm or 10 mm standoffs. Neither PCB has a matched spacer-hole pair. The C712 Fab projection meets U707’s, and C715 faces R747 and the J703/RV701 solder area. At 8.5 mm the cans leave only 3.1 mm before opposing parts and tolerances. | Specify the actual 16-way male/female pair, pin insertion range and verified assembled gap. Provide real standoff holes and keepouts or qualify a connector-supported stack. Dry-fit with trimmed tails, IDC plugs and panel hardware. |
| NE-7 | nice to have | Control OUT apertures, U709 rails and H1 | Individual LED positions differ from literal y 106.40 by ±0.55 mm, although both pair centres pass. There are no colour labels on the controller. U709 sits well by J703, but the shortest H1 feeds are 83.64 mm to pin 8 and 86.55 mm to pin 4. OUT_L/R also run together for 15.51 mm at 0.363 mm on In2. | Confirm lens illumination or rotate pairs onto the common y line. Add G/R and polarity cues. At the next pinout change take ±12A and a return across near U709, preserving local bypass and the short wipers. |
| NE-8 | nice to have | Main F.Cu Channel_1_N_R near R108.2, hand labels on both boards | The 0.15 mm tracks at x 79.65 and 79.91 double back with 0.11 mm edge gap for 0.50 mm. The pad covers some of this notch. [JLCPCB lists 0.25 mm same-net spacing and 1.0/0.15 mm legend dimensions](https://jlcpcb.com/capabilities/pcb-capabilities). Several labels are 0.8–0.85 mm high. | Merge the branches into a clean tee at the pad, enlarge essential assembly text and check pin 1 markings on the plotted silk. |

**Build and mechanical assessment.** Both BOMs and CPLs match by designator, with 18 control and 28 main part codes. A separate bottom-side control and top-side main order fits the Economic process in principle. Hand work is 41 through-hole parts and 19 SMD parts, including the three SSI2164s and 16 front LEDs. The SSI pads have at least 1.915 mm to other same-side part pads, with H1.8 near U701.3. C201.1 is only 0.59 mm from J201.TN. Fit the LEDs and SSI parts before panel parts and headers. Pin alignment alone cannot qualify the stack.

**What I would copy into P4.** U709, its local feedback and the isolation resistors form a compact group by the pot. The three SSI sites have better soldering access than the P4 figure. NE also gives U712 eight useful ground vias outside the tab and places the SOIC-14s by machine while preserving single-side assembly.

## Power, bypass and heat

Both J708 pin 1 marks are on the negative end. Raw rails enter Q703/Q704 at the drains with grounded gates, then leave the sources through FB701/FB702. C712.1 is positive and C715.1 is GND on the negative rail. This matches A2.9 reverse-polarity protection. No fault test was performed.

- **CL** uses 0.50 mm raw runs of 3.17/4.68 mm (+/−) and 1 mm source-to-ferrite links. The main feeds to the positive and negative In2 regions are 26/33 mm per `mixers/kicad/README.md` line 28. Supplies use 0.50 mm runs and 0.30 mm branches. Control has a +5C plane and 0.50 mm headphone feeds of 13.6/13.1 mm of explicit track.
- **NE** uses 0.60 mm raw runs of 6.13/6.09 mm and 0.45/0.50 mm links to the beads. Main has 197.8/222.8/178.9 mm on +12A/−12A/+5C, mostly 0.50 mm with 0.30 mm drops. One +12A segment near U708.4 is 0.25 mm wide for 0.445 mm at (75.65, 146.335). This is a local escape. Control has 0.50 mm trunks, 0.30 mm drops and a short 0.375 mm transition. The priority is local loop area.
- **U712 thermal estimate for both.** Using the assumptions in `mixers/kicad/Checks/operating_points.py` lines 109–118 gives about 28 mA of 5 V load before active LEDs. At 12 V in and a 6 mA regulator allowance, dissipation is about 0.27 W. Adding eight 2 mA LED loads gives about 0.38 W. The [ST L78M DPAK reference of 100 °C/W](https://www.st.com/resource/en/datasheet/l78m.pdf#page=5) would imply about 27–38 °C rise. Actual copper and airflow matter. CL has four ground stitches within 0.40 mm of the tab edge, NE eight at 0.70 mm. Within a 3 mm expansion of the pad I get about 119/60 mm² respectively of connected front copper including the pad. Both connect to In1. Test in the closed stack with meters active. Neither estimate certifies junction temperature.
- **Audio stress test.** Drive one input hard, mute it, switch the other mutes, cross the meter thresholds and measure residue on the silent L/R channels and chained bus at 1 and 20 kHz. Scope the VCA I/V nodes and supply pins for ringing. Load both headphone channels with 32 Ω dummy resistors and measure U709 and U712 temperatures together. The CL notes at `mixers/kicad/README.md` lines 177–183 estimate 0.681 W in U709 for sustained full-level square waves. CL’s calculated −93 dB is a model, with no board measurements in this review.

### All 36 supply connections

Entries give approximate mm of explicit routed path from IC pad centre to the assigned capacitor’s supply pad centre. A slash separates pins in the order shown. For repeated channels, each space separates one IC in ascending channel order. The graph follows track centrelines and connects at pad/via centres. It excludes barrel length and possible parallel shortcuts through pours. Ground return estimates use a 0.04–0.06 mm grid over the connected outer copper to a grounded hole. They are geometry checks, not inductance measurements.

| IC and pin → capacitor | CL | NE |
|---|---|---|
| U101…601, 4/11 → Cx19/20 | 1.77/1.77 · 1.82/1.82 · 1.79/1.77 · 4.74/6.02 · 1.77/1.79 · 1.82/1.77 | 1.75/1.75 on all six |
| U102…602, 4 → Cx21 | 3.87 · 2.75 · 3.14 · 2.62 · 2.65 · 4.02 | 2.00 on all six |
| U701, 16/9 → C722/723 | 2.41/2.74 | 8.46/4.71 |
| U704, 16/9 → C726/727 | 2.71/1.38 | 2.88/2.60 |
| U706, 16/9 → C729/730 | 2.41/2.22 | 3.37/2.34 |
| U708, 4/11 → C732/733 | 1.77/1.79 | 1.75/1.75 |
| U712, 1/3 → C719/720 | 3.44/3.30 | 2.00/2.00 |
| U702, U707, 4 → C724, C731 | 2.25 · 2.25 | 2.00 · 2.00 |
| U703, U705, U711, 14 → C725, C728, C737 | 1.72 · 1.72 · 1.72 | 1.52 · 1.52 · 1.52 |
| U709, 8/4 → C734/735 | 2.06/1.80 | 1.52/1.50 |
| U710, 8 → C736 | 1.68 | 1.52 |

## Assembly decision and costs

**Parts.** The same supplier map is in `mixers/tools/board/parts.py`. JLCPCB lists [OPA1679 C2057264](https://jlcpcb.com/partdetail/TexasInstruments-OPA1679IPWR/C2057264), [TLV9064 C388176](https://jlcpcb.com/partdetail/TexasInstruments-TLV9064IDR/C388176) and [5.4 mm high C970677](https://jlcpcb.com/partdetail/Dmbj-RVT1E470M0605/C970677) for Economic and Standard. [LCSC lists LM2903BIDGKR C2868210](https://www.lcsc.com/product-detail/C2868210.html). Check JLCPCB assembly stock separately. [JLCPCB’s SSI2164 entry](https://jlcpcb.com/partdetail/JLCPCBAssembly-SSI2164/C9900088938) showed zero in the search snapshot, while [Thonk listed the SOIC-16 in stock](https://www.thonk.co.uk/shop/ssi2164/). Keep those three manual. Retain the specified 0.1% sum/gain parts, 0.5 W R714/R728 and low-forward-voltage yellow-green LEDs. No full BOM stock reservation or factory placement approval was obtained.

**Estimate for five mixers, USD.** The [posted assembly rates](https://jlcpcb.com/help/article/pcb-assembly-price) give Economic $8.18 setup + $1.53 stencil = $9.71 per separate job. Standard one side is $25.56 + $8.21 = $33.77. Both sides are $51.12 + $16.42 = $67.54. A second design on one panel adds $8.18 Economic or $51.12 double-sided Standard. Budget another $16.42 for two rigid fixtures and at least $14.93 handling if charged. Small-batch machine joints are $0.0016 each. Feeder pricing shifts from $3.07 per extended code to $1.53 per basic or extended code, so net cost depends on the loaded reels and any duplicated side setups.

| Scenario | Setup, stencil and extra design | Change vs its Economic baseline | Change per mixer at five, including illustrative $31.35 Standard extras |
|---|---:|---:|---:|
| CL mixed Economic panel | $17.89 | — | — |
| CL split, Economic control + Standard two-sided main | $77.25 | +$59.36 | +$18.14 |
| CL combined two-design, two-sided Standard | $118.66 | +$100.77 | +$26.42 |
| NE separate Economic jobs | $19.42 | — | — |
| NE Economic control + Standard two-sided main | $77.25 | +$57.83 | +$17.84 |

These are comparisons of process fees. PCB area, fabrication design surcharges, reels, parts, attrition, packing, shipping and tax are excluded. [JLCPCB’s process limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) allow 4 layers and 0402 for Economic. Standard requires rails, fiducials and a minimum 70 × 70 mm working size, so budget a frame or panel for either standalone main. Declare both designs on CL’s [separable panel](https://jlcpcb.com/help/article/different-design-in-your-pcb-files) and confirm its quote. The four-layer boards, amplifier and precision parts, feeder loads and manual work matter more here than saving ordinary 0.30 mm drills.

**CL — keep Economic.** Machine-loading the six rear TLV9064s as placed saves 84 hand joints per mixer, about $0.67 in additional automated joint fees for five. It saves zero track or vias by itself. Hand SMD falls from 25 to 19. A combined two-sided panel could also place the 16 LEDs, leaving three manual SMD parts if available. A modest re-placement could put the 12 opposite-face bypass parts and selected SSI resistors on the rear, trading space near the headers for perhaps 10–25 fewer transitions and tens of mm of track. This estimate is based on 12 cross-face bypass paths and 13 input vias. Some supply vias must stay. The 3.80 m main is already shorter than the supplied 4.88 m P1/P2 reference. I would spend the effort on CL-2 and CL-3 first.

**NE — keep Economic for the first reroute.** The main already has all factory-available ICs on one face. A second pass saves zero hand parts with the current sourcing. A rear-side SSI network could free front space and shorten the 164.33 mm of input and compensation nets toward CL’s 46.32 mm, with 19 existing vias on those nets available to target. Preserve access for the three hand-soldered SOICs. The supplied 6.37 m/540-via P3 and 6.06 m/480-via P4 versus 4.88 m/408-via P1/P2 Engine comparison spans 19–23% less track and 15–24% fewer vias. Applied mechanically to NE main this gives an optimistic 5.0–5.3 m and roughly 327–368 vias. That is a sensitivity estimate across different placements and routing methods. No alternative board was routed. First shorten the feedback and detector runs and add ground vias even if the total climbs. Trial Standard only if the single-side re-placement still leaves the long high-impedance paths.

## How to reproduce the checks

Use `git archive` at each named commit. Export `mixers/kicad/B-MIX/B-MIX.kicad_sch` with `kicad-cli sch export netlist --format kicadxml` and run `kicad-cli sch erc`. Run `kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --format json` on both CL boards in `mixers/kicad/B-MIX` and both NE boards under `mixers/pcb/B-MIX/{control,main}`. Inspect stderr as well as JSON. Repeat CL geometric DRC without parity including the order panel. Run CL’s `mixers/tools/board/check.py REF.xml mixers/kicad/B-MIX REPORT.json` with KiCad Python. For NE, match connector contacts by XY and net before comparing the remaining sets of (reference, pin) endpoints. Sum Euclidean segment lengths per net and count vias separately. For placement, compare CPL rows by pad number using `mixers/tools/board/pcba.py` lines 232–276 and the CL template file `jlc-pads.json`. Its C55509 entry is a body-aligned approximation. The supplied manifest’s extra checks report 4/6 CL and 3/16 NE off-centre track-to-via warnings on control/main. None is an open circuit.

## Which I would build today

**I would prototype CL after slot acceptance and a dry fit.** Its compact VCA inputs, short main sums, dense return stitching and positive spacer mounting outweigh six extra hand-soldered SOICs for a first audio test. P4 is the lower-handwork alternative with a two-layer face and a reported 15.7 mm worst VCA output. NE has the best headphone placement of the two reviewed boards, but I would shorten its feedback and bypass paths before ordering.
