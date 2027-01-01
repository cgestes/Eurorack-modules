# Design checklist

Read this before drawing a schematic or routing a board. Tick sections 1–3 before routing, section 4 during layout, and sections 5–6 before ordering. Copy the list into the module's own notes to tick it, so this file stays blank.

It holds the owner's design decisions and the lessons from the Doseur mixer. [PCB-DESIGN.md](PCB-DESIGN.md) has the detailed electrical, footprint and mechanical rules and still applies in full. [Audio blocks](hardware/AUDIO-BLOCKS.md) has the reusable circuits.

## 1. Defaults

These are the owner's defaults. If a module departs from one, write the reason in its notes.

- [ ] **Assembly:** JLCPCB Economic, one side only, 0402 ordinary passives. Apply the output-resistor exception below.
- [ ] **1 kΩ jack output series resistors:** default to **1206, 1%, 0.25 W, JLCPCB Basic** (currently UNI-ROYAL `1206W4F1001T5E`, `C4410`). Reserve the footprint before routing. Check sustained ground-short dissipation with rail/resistor tolerances and thermal derating; use a higher rating where required. See [output resistor selection](PCB-DESIGN.md#output-series-resistors).
- [ ] **Order:** one panel and one order for all the boards of a module. For five Doseur mixers this cut the assembly fees from about $100 to $83.
- [ ] **No double-sided assembly on prototypes.** It adds about $58–68 per order, and parts JLCPCB doesn't sell, such as the SSI2164, are hand-soldered either way.
- [ ] **Board-to-board connectors:** plain 2.54 mm headers, no spacers. The connectors hold the stack.
- [ ] **Rack mounting** uses exactly two holes below 8 HP, one per rail. At 8 HP and above use four, two per rail. Check the [fixed rail grid](PCB-DESIGN.md#panel-mounting) in the exported drills.
- [ ] For JLCPCB Economic assembly, give **Basic** and **Extended (Preferred)** parts equal priority. Both avoid the [feeder loading fee](https://jlcpcb.com/help/article/pcb-assembly-faqs). Check stock and specifications before choosing a part.
- [ ] **No ESD protection on the jacks.** It is not common in Eurorack. Reverse-polarity protection is still [required](PCB-DESIGN.md#power-polarity-protection).
- [ ] **When layouts compete, audio quality decides.** Then apply the cost savings to the winner.
- [ ] **Panel and recall.** Follow [Playing, patching and recall](PANEL-DESIGN.md#playing-patching-and-recall). Print the normal function of each assignable input. Check that sound recall and Init preserve physical controls, cables, CV destinations and amounts, macro mappings and favourites.

## 2. Before routing: schematic and parts

- [ ] One schematic commit is frozen under a unique version label, and every board is routed against that commit. Doseur layouts drifted between A2.7, A2.8 and A2.9, and two different commits were both called A2.9.
- [ ] Each PCB, including each expander and faceplate, has a [permanent design ID and fabrication revision](PCB-DESIGN.md#pcb-design-id-and-revision), listed in the module's `module.toml`. Reserve space for both on the finished board before routing.
- [ ] The board-to-board connectors are in the schematic, so KiCad's parity check covers the stack pin by pin.
- [ ] JLCPCB stock is checked for every part. In Doseur, SI2304DDS had 73 in stock and LM2903BIDGKR had 210.
- [ ] A purchasing-only swap keeps the footprint, value and required rating. A deliberate footprint/rating change needs a documented electrical check, revised placement/routing and fresh exports; it is not a BOM-only substitution.

## 3. Before routing: manufacturing and mechanics

- [ ] Assembly class, assembled side, panel count and part stock are settled. In Doseur, each later change meant a full reroute.
- [ ] The stack is written down: board spacing, connector part numbers, and the height of tall parts under pots and jacks. In Doseur, C712 and C715, 5.4 mm tall, sat under pot leads.
- [ ] Test pad positions can be probed **with the module assembled and stacked**. In Doseur that is the rear of the main board, not the front.

## 4. Audio layout

- [ ] Feedback resistors and capacitors sit right at their op-amp.
- [ ] Summing nodes and VCA inputs are short. In one Doseur layout, 47 mm feedback nodes gave about −52 dB of channel-to-channel crosstalk, against about −96 dB in the best layout.
- [ ] No ±12 V plane runs under the VCAs or their tracks. Keep the adjacent ground plane continuous. The [Doseur review, CL-1](mixers/docs/reviews/REVIEW.md) estimated −45 dB of rail-to-bus coupling at 20 kHz with supply planes under the VCAs.
- [ ] Meter, peak-detector (rectified) and logic lines stay away from bus and summing inputs.
- [ ] The headphone amp is on the same board as its pots and jack, so its signal doesn't cross the stack connector.
- [ ] Every decoupling capacitor has a ground via within about 1.5 mm, outside the pad. Check the whole [bypass loop](PCB-DESIGN.md#ic-supply-bypassing) too.
- [ ] Ground is stitched densely: about 5–6 ground vias per cm² on four-layer boards.
- [ ] Tracks are sized for their current, especially the raw ±12 V ahead of the protection parts. That raw run is short.

## 5. Before ordering

**Checks**

- [ ] ERC is clean, and DRC with schematic parity is clean, on the final files.
- [ ] The fabrication ZIPs were exported from those exact boards.
- [ ] Read each PCB ID and revision on the exported Gerbers at 1:1. Check that the marks survive separation, match the job's board list and `module.toml`, and remain legible with parts fitted. Plan a visible mark for any compatibility-critical assembly option.
- [ ] Crosstalk is measured with a field solver, **supply rails included**.
- [ ] JLCPCB stock is checked again.
- [ ] Every part's rotation is checked in JLCPCB's placement preview. Some of its footprints are turned, such as U712 in Doseur.

**Board**

- [ ] Every part reference is printed, all in one reading direction per side, and each is nearer its own part than any other. One Doseur layout had 23 of 110 nearer the wrong part.
- [ ] Test pads are at least 1.5 mm apart, with mask open and no paste, and each is labelled with its net. No probe can bridge two of them.
- [ ] Plated slots are at least 2:1, length to width (JLCPCB guidance). One Doseur layout had 59 below it.
- [ ] Parts are clear of the break-off tabs, and hand-soldered parts are clear of reflowed 0402s.

**Documents**

- [ ] Each board has a production PDF with the schematic, routing per layer, placement on both sides, BOM and test pad map.

## 6. Reviews and parallel layouts

- [ ] Layout figures were measured by someone other than the layout's designer. In Doseur, one session claimed −93 dB where −79 dB was measured, and another left out the supply rails.
- [ ] Reviewers get a fixed checklist and output format, and write their findings before reading other reviews.
- [ ] Finding IDs start with the reviewer's name. Two Doseur reviews used the same IDs.
- [ ] Review scripts and results are committed to the repo. The Doseur independent review lived in a scratch workspace that was deleted, and its scripts had to be recovered from a copy. The [review archive](mixers/docs/reviews/README.md) contains the corrected solver and reproduction instructions.
- [ ] If several agents lay out the same board, keep that phase short, pick one layout early and fold the best ideas into it. Keeping them in step is costly.
