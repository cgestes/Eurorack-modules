# Mini X for Mini Rastouille D9X.1

**[JLCPCB prototype uploads](../../JLCPCB.md)** · [4 HP fit plate only](../../production/faceplates/mini-rastouille-x) · R01 electronics are routed for review. Only the fit plate has a fabrication job.

**4 HP next to the 8 HP Duo.** One shared bipolar input, two independent depth knobs and two assignable 5 V gate outputs. Both original analogue channels and all nine host jacks stay in place. The pair occupies 12 HP with 12 jacks. No added IC or rack power connector is needed.

[Play offline](../../prototypes/Mini-Rastouille-X.html) · [Panel view](Mini-Rastouille-X.png) · [All jacks patched](Mini-Rastouille-X-patched.png) · [Validation summary](../mini-duo/hardware/CAD/Checks.txt)

**Use D9X.1 Core, Panel and X together.** D9.0 has no J4 and its lower connector is shorter. S7 expanders have a different harness. Match all three R01 boards using the silkscreen IDs below. These files are for engineering review only. Do not send this archive to a factory.

## Try it

1. On the default Ping pair, drag MOD 1 vertically. CV X changes the first envelope's shape, which moves the second channel's start. MOD 2 changes the second channel's rate. The default +2.50 V test signal can be swept from −5 V to +5 V.
2. Select a different CV target for either channel. RATE, SHAPE and LEVEL take a scaled contribution from the shared input. CV processor mode sums it into the source. Depth runs from zero fully counterclockwise to unity fully clockwise.
3. Click the CV X jack to unplug the simulated signal. The blue dot indicates a simulated plug. The hardware uses a plain jack. Both depths become inactive. Gate assignments stay active. Show plugs only overlays a barrel size for the fit check.
4. Both gates default to 10 ms **end-of-fall** pulses, complementing the existing EOR pair. Each can instead follow end of rise, the shared clock, or stay high while its output magnitude exceeds 2.5 V. Rise and fall are envelope events, including for inverted envelopes. For LFO, random and CV processing, use clock or threshold. A retriggered envelope can skip its end of fall.

The interactive study uses an 8 kHz software model and ideal events. It projects four beats from reset after warmup. The C++ [input and gate logic](mini_x.h) is portable. Pico firmware, electrical timing, analogue response and physical contact detection still need implementation or bench verification.

## Hardware files

| Project | Review sheet | Function |
| --- | --- | --- |
| [X](hardware/Mini-D9X-X/Mini-D9X-X.kicad_pro) | [Passive circuit](hardware/X-Expansion.svg) | Two Alpha T18 B100k pots, three PJ301M12 jacks, three resistors and J201 |
| [Core](../mini-duo/hardware/CAD/Mini-D9X-Core/Mini-D9X-Core.kicad_pro) | [Cable, ADC and gate stages](../mini-duo/hardware/CAD/Core-Expansion.svg) | Pico 2, converters, rack protection, new J4 and protected drivers |
| [Panel](../mini-duo/hardware/CAD/Mini-D9X-Panel/Mini-D9X-Panel.kicad_pro) | [Sense and control filters](../mini-duo/hardware/CAD/Panel-Expansion.svg) | Eight wiper slots, plug detection and control surface |
| [XFace](hardware/Mini-D9X-XFace/Mini-D9X-XFace.kicad_pro) | [4 HP plot](hardware/XFace.svg) | [Trial openings](hardware/XAxes.csv) |
| [Face](../mini-duo/hardware/CAD/Mini-D9X-Face/Mini-D9X-Face.kicad_pro) | [8 HP plot](../mini-duo/hardware/CAD/Face.svg) | [Original openings](../mini-duo/hardware/CAD/Axes.csv) |

[Grouped BOM](../mini-duo/hardware/CAD/BOM.csv) · [Cable map](../mini-duo/hardware/CAD/Harness.csv) · [Stack pins and coordinates](../mini-duo/hardware/CAD/Stack.csv) · [Bypass distances](../mini-duo/hardware/CAD/Bypasses.csv)

**Cable.** Fit X on the left for a short run to J4 on the left side of Core, clear of the Pico footprint. Use a keyed JST SH 12-way cable wired 1 to 1 from Core J4 to X J201. Both footprints are BM12B-SRSS-TB vertical. Test every contact for continuity and isolation before installation. Disconnect rack power and USB before mating. This cable carries REF3 and limited detector bias, with no ±12 V or I²C. Leave J4 open when using D9X.1 alone.

**Stack.** Core J1 to Panel J101 stays 2 × 13. J2 to J102 grows from 2 × 9 to 2 × 11 on 2.54 mm pitch. The two rows added at the top carry MOD1, GND, MOD2 and XD on contacts 1–4. The old lower contacts become pins 5–22 at their previous coordinates. Do not mix host revisions. The controls and trial cutouts stay put. The minimum modelled socket-to-SHAPE courtyard gap is 0.23 mm.

**Assembly.** Plan one combined panel of the three electronics boards. Place SMD parts on the rear only for JLCPCB Economic assembly. Hand-fit the through-hole controls and straight stack connectors without spacers. The flexible cable allows separate mounting on the rack rails. Use 0402 passives except where voltage, power or dielectric calls for a larger part. The BOM omits cable assembly, external hardware, display, caps for the knobs, test pads and labour. Sourcing and the complete price are open.

## Firmware and analogue handoff

| Signal | Path | Action |
| --- | --- | --- |
| CV X tip | J202 T → R201 → J201.8 → J4.8 → U15D → R403 → U9.23 | Read ADS8684A channel 3, labelled AIN4 in the netlist. Calibrate at the tip with both RC sections in place. No extra fast GPIO edge. |
| CV X insertion | J202 TN → R202 → XD → J102.4 → U104B → U106.6 | Read active-low bit 7 before the first shift clock. Debounce and ignore the biased tip while empty. |
| MOD 1 and 2 | RV201 and RV202 → J201.2 and .4 → J102.1 and .3 → U101 Y6 and Y7 | Scan slots 6 and 7. Check settling and calibrate endpoints. Existing slots 0–5 retain RATE, SHAPE and LEVEL. |
| GATE 1 and 2 | U12 bits 6 and 7 → U13 channels 3 and 4 → R406 and R407 → J4.10 and .12 | Keep GP5 high until a zero frame is latched. Preserve LED bits 0–1 and EOR bits 4–5. Shift the output byte last with both converter selects inactive. |

The detector's 1M2 pull-up sits on X. Removing X also removes the pull-up. A 3M3 return pulls XD low, 2M2 references the ADC input to ground and 4M7 returns discharge the wiper filters. A connected, unpatched jack closes TN to the tip. Against the 2.12 V nominal trip point the ideal 1% resistor corner check gives at least 284 mV empty margin and 270 mV inserted margin. Check leakage, cable pickup and hot operation. Added nominal REF3 load from the two 100k tracks is about 60 µA, plus wiper returns.

## Routed boards

The D9X.1 circuit uses a 48-contact stack and a separate 12-contact J4 cable. R01 identifies the first routed electronics. The earlier fit plates are unchanged. Keep Mini Core R1 at 330 Ω for this circuit. The 68 Ω option belongs to the full-size joystick host.

| Silkscreen | Project | Size | Build notes |
| --- | --- | --- | --- |
| MRD-CORE R01 | [Core](../mini-duo/hardware/CAD/Mini-D9X-Core/Mini-D9X-Core.kicad_pro) | 39.74 × 110 mm | Fit C9 and C10 on the stack side beside U3 before stacking. Other SMD parts face the rear. Leave space above the low components under the socketed Pico 2. |
| MRD-CTRL R01 | [Panel](../mini-duo/hardware/CAD/Mini-D9X-Panel/Mini-D9X-Panel.kicad_pro) | 39.74 × 110 mm | Use two orange Thonk low-profile LED keys with the relief pair above and the anode on the right in front view. Check the 7.6 mm square trial openings and EC11 travel against physical parts. |
| MRD-X R01 | [Mini X](hardware/Mini-D9X-X/Mini-D9X-X.kicad_pro) | 19.42 × 110 mm | Fit on the left. Confirm pin 1 on both ends with power off. |

All three use four layers with one continuous filled ground plane on In1. F.Cu, B.Cu and In2 carry routes, with a second ground pour on In2. The projects use 0.15 mm signal width and clearance, 0.50 mm supply trunks and 0.60/0.30 mm through vias. The [power report](../mini-duo/hardware/CAD/Power.csv) records the narrower rail sections. Check loaded drop and noise on VA5 and VIO3, particularly at the ADC and DAC. The 0.15 mm sections reach 5.34 mm and 3.96 mm respectively.

The [bypass report](../mini-duo/hardware/CAD/Bypasses.csv) measures actual trace paths to the supply or reference pins and ground vias. U3 pin 2 to C9 now runs 2.84 mm. Check U11 pin 4 at the scope because the 5.12 mm C46 path skirts the dense output feedback pins. [Probe coordinates](../mini-duo/hardware/CAD/Probes.csv) are in millimetres in front view from the top left. All twelve pads are on the back with no paste. The six controls probes sit inside the stack. Use a stack extender to reach them, and confirm rear Core probe clearance with the Pico and cables fitted. CV1, CV2, TR1, TR2 and CLK on the controls board are insertion detectors.

## Before fabrication

- [x] KiCad 10.0.5 reported zero ERC errors or warnings across all three projects, zero DRC violations, open connections or parity errors and clean face geometry. All 48 stack contacts and 12 harness pin numbers match. The [checks](../mini-duo/hardware/CAD/Checks.txt) cover all three boards, both fit plates and the connectors.
- [ ] Print at 100% and check the 50 mm line. X measures 20.02 × 128.50 mm. The 19.42 × 110 mm board sits 0.30 mm inboard and 9.25 mm down. With 10 mm knobs and plugs the nominal horizontal clearance from either edge is 5.01 mm, with 12 mm between knobs, 17 mm between the low knob and top plug, and 10 mm between plugs. Test grip with neighbours, actual plugs and strain reliefs. Check rail holes at x = 7.5 mm on threaded rails.
- [ ] Confirm cable bend, pin 1, socket and LED heights, cap engagement, T18 bracket spacing, trim coupon, LCD mounting and USB exit on the assembled host. Verify both stack connectors and the Pico socket clearance. Check assembled probe access. Confirm stock, actual component ratings and connector part numbers. Review the plotted legends, control footprints, BOM and assembly options before preparing a factory package.
- [ ] Measure noise on XD, the wipers and CV X with the clock, gates and converters active. Check startup and both rail sequences. Check fault current and rail injection into U13. Keep 1 kΩ 0.5 W gate resistors distinct from the host 2 W analogue output parts. A 5.25 V to −13.2 V fault gives 344 mW at 990 Ω before derating.
- [ ] Measure REF3 with all eight pots, insertion and removal transitions, CV gain and noise, gate timing under display load, power sequencing and cross-coupling with simultaneous gate edges. Complete the repository design checklist and independent review before any order.

## Reproduce from the source checkout

Run from modulation/modules/mini-duo. The KiCad build refuses an existing output directory. Set KICAD_CLI, KP and KICAD10_FOOTPRINT_DIR for nonstandard installations. The D9X generator uses the repository schematic tools, Panel.pretty, the S7.5.1 controls footprints and via rules. It compiles a C++17 router with `CXX` (default `c++`). It fails on routing, ERC, DRC, parity or copper audit errors. It checks the original 44 contact positions against `host-contacts.csv`. The editable archive contains the five projects, local symbols and footprints, the preview and review reports. Regeneration uses the source checkout.

```sh
./hardware/build.sh /tmp/mini-d9x-new
CXX=/opt/homebrew/opt/llvm/bin/clang++ python3 embed.py
node check_preview.cjs
node ../mini-x/check_demo.cjs --png
clang++ -std=c++17 ../mini-x/check_bits.cpp -o /tmp/mini-x-test
/tmp/mini-x-test
(cd hardware/CAD && shasum -a 256 -c SHA256SUMS)
(cd ../mini-x/hardware && shasum -a 256 -c SHA256SUMS)
```

With only the web page changed, run `python3 ../mini-x/demo.py` to refresh its X-first copy. The browser checks require Chrome and Playwright. The PCB build keeps native reports and intermediate netlists in the new output's work directory. To package the checked CAD already in the checkout, run `python3 hardware/package.py`.
