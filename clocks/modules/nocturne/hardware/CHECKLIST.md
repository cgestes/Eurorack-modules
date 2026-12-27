# Nocturne N1.0 · review record

25 December 2026. **Routed prototype. Release remains open.** See the [build notes](README.md), [ERC](checks/Nocturne.rpt), [PCB DRC](checks/Nocturne.drc), [panel DRC](checks/Panel.drc), [via and fit audit](checks/layout.json) and [operating estimates](checks/operating_points.json). Recheck the [project defaults](../../../../DESIGN-CHECKLIST.md) at release.

One PCB carries CV and logic. The separate faceplate has a different finish and layer count. Use a single rear SMD assembly pass. The 1 µF capacitors are 0603, the output resistors are 1206 for fault power, the rest of the chip passives are 0402. U4 uses direct unity feedback. No audio, ±12 V jack power, board stack or independent parallel layout is present. The keyed external ribbon carries regulated supplies. Test the connector fit, fault response and power sequencing on the bench.

The availability check covers all 15 JLC order codes in the snapshot. Confirm the four Extended selections, supplier availability, cable and hand parts before ordering. The review maps carry part references. Full reference silkscreen, vendor panelization, placement preview, final release documentation, external review, hardware tests and firmware are still outstanding.

## 1. Defaults

These are the owner's defaults. If a module departs from one, write the reason in its notes.

- [x] **Assembly:** JLCPCB Economic, one side only, 0402 passives.
- [ ] **Order:** one panel and one order for all the boards of a module. For five Doseur mixers this cut the assembly fees from about $100 to $83.
- [x] **No double-sided assembly on prototypes.** It adds about $58–68 per order, and parts JLCPCB doesn't sell, such as the SSI2164, are hand-soldered either way.
- **N/A** **Board-to-board connectors:** plain 2.54 mm headers, no spacers. The connectors hold the stack.
- [ ] For JLCPCB Economic assembly, give **Basic** and **Extended (Preferred)** parts equal priority. Both avoid the [feeder loading fee](https://jlcpcb.com/help/article/pcb-assembly-faqs). Check stock and specifications before choosing a part.
- [x] **No ESD protection on the jacks.** It is not common in Eurorack. Reverse-polarity protection is still [required](../../../../PCB-DESIGN.md#power-polarity-protection).
- **N/A** **When layouts compete, audio quality decides.** Then apply the cost savings to the winner.

## 2. Before routing: schematic and parts

- [ ] One schematic commit is frozen under a unique version label, and every board is routed against that commit. Doseur layouts drifted between A2.7, A2.8 and A2.9, and two different commits were both called A2.9.
- [x] The board-to-board connectors are in the schematic, so KiCad's parity check covers the stack pin by pin.
- [x] JLCPCB stock is checked for every part. In Doseur, SI2304DDS had 73 in stock and LM2903BIDGKR had 210.
- **N/A** Every swapped part keeps the same footprint, value and rating.

## 3. Before routing: manufacturing and mechanics

- [ ] Assembly class, assembled side, panel count and part stock are settled. In Doseur, each later change meant a full reroute.
- [ ] The stack is written down: board spacing, connector part numbers, and the height of tall parts under pots and jacks. In Doseur, C712 and C715, 5.4 mm tall, sat under pot leads.
- [ ] Test pad positions can be probed **with the module assembled and stacked**. In Doseur that is the rear of the main board, not the front.

## 4. Audio layout

- **N/A** Feedback resistors and capacitors sit right at their op-amp.
- **N/A** Summing nodes and VCA inputs are short. In one Doseur layout, 47 mm feedback nodes gave about −52 dB of channel-to-channel crosstalk, against about −96 dB in the best layout.
- **N/A** No ±12 V plane runs under the VCAs or their tracks. Keep the adjacent ground plane continuous. The [Doseur review, CL-1](../../../../mixers/docs/reviews/REVIEW.md) estimated −45 dB of rail-to-bus coupling at 20 kHz with supply planes under the VCAs.
- **N/A** Meter, peak-detector (rectified) and logic lines stay away from bus and summing inputs.
- **N/A** The headphone amp is on the same board as its pots and jack, so its signal doesn't cross the stack connector.
- [x] Every decoupling capacitor has a ground via within about 1.5 mm, outside the pad. Check the whole [bypass loop](../../../../PCB-DESIGN.md#ic-supply-bypassing) too.
- [x] Ground is stitched densely: about 5–6 ground vias per cm² on four-layer boards.
- [x] Tracks are sized for their current, especially the raw ±12 V ahead of the protection parts. That raw run is short.

## 5. Before ordering

**Checks**

- [x] The four mounting slots meet the 5.08 mm fixed rail grid in the exported drills. Test the actual panel on threaded rails.

- [x] ERC is clean, and DRC with schematic parity is clean, on the final files.
- [x] [Prototype fabrication ZIPs](../../../production/README.md) were exported and checked against the saved source boards. Power-up, mechanical and vendor approval remain open.
- [ ] Crosstalk is measured with a field solver, **supply rails included**.
- [x] [JLCPCB stock snapshot](../../../fab/stock-2026-12-26.csv) refreshed on 26 December 2026. Recheck at order time.
- [ ] Every part's rotation is checked in JLCPCB's placement preview. Some of its footprints are turned, such as U712 in Doseur.

**Board**

- [ ] Every part reference is printed, all in one reading direction per side, and each is nearer its own part than any other. One Doseur layout had 23 of 110 nearer the wrong part.
- [x] Rear probe pads have 6.65 mm pitch, exposed mask, no paste and matching labels. Verify the physical probe body with J1 connected.
- [x] Plated slots are at least 2:1, length to width (JLCPCB guidance). One Doseur layout had 59 below it.
- [ ] Parts are clear of the break-off tabs, and hand-soldered parts are clear of reflowed 0402s.

**Documents**

- [ ] Each board has a production PDF with the schematic, routing per layer, placement on both sides, BOM and test pad map.

## 6. Reviews and parallel layouts

- [ ] Layout figures were measured by someone other than the layout's designer. In Doseur, one session claimed −93 dB where −79 dB was measured, and another left out the supply rails.
- [ ] Reviewers get a fixed checklist and output format, and write their findings before reading other reviews.
- [ ] Finding IDs start with the reviewer's name. Two Doseur reviews used the same IDs.
- [ ] Review scripts and results are committed to the repo. The Doseur independent review lived in a scratch workspace that was deleted, and its scripts had to be recovered from a copy. The [review archive](../../../../mixers/docs/reviews/README.md) contains the corrected solver and reproduction instructions.
- **N/A** If several agents lay out the same board, keep that phase short, pick one layout early and fold the best ideas into it. Keeping them in step is costly.
