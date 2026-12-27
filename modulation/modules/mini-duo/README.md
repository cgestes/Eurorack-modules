# Mini Rastouille

**[JLCPCB prototype uploads](../../JLCPCB.md)** · [8 HP fit plate only](../../production/faceplates/mini-rastouille) · R01 electronics are routed for review. Only the fit plate has a fabrication job.

[Module and hardware index](../../README.md) · [Play the Duo offline](../../prototypes/Mini-Rastouille.html) · [Print the selected 8 HP panel](output/pdf/Mini-Rastouille-D9-fit.pdf) · [View D9](output/images/Mini-Rastouille-D9.png) · [All nine plugged](output/images/Mini-Rastouille-D9-patched.png)

**The 8 HP Duo has nine jacks.** Each channel keeps RATE, SHAPE, a signed LEVEL trim, TRIG and CV inputs, a modulation output and its own end-of-rise (EOR) output. CLK sits between the two 6 mm trims. This gives a linked pair an external clock while leaving both local triggers available.

[D9X.1 hardware and checks](../mini-x/README.md) · [Editable KiCad archive for review](hardware/Mini-Rastouille-D9X-editable.zip) · [Cost context](Cost-and-controls.md)

The Duo and Mini X share one hardware project. The [four-layer Core, controls and expander](../mini-x/README.md#routed-boards) have [zero open connections](hardware/CAD/Checks.txt). Fit, electrical tests and fabrication approval remain open. See the [Duo faceplate](hardware/CAD/Face.svg) and [Mini X faceplate](../mini-x/hardware/XFace.svg).

## Mini X expander

[Play D9X with Mini X](../../prototypes/Mini-Rastouille-X.html) · [See the panels](../mini-x/Mini-Rastouille-X.png) · [Circuit, harness and KiCad projects](../mini-x/README.md)

Mini X adds a shared bipolar CV input, one depth knob per channel and two assignable gates. Both default to end of fall so the existing EOR pair stays useful. The 4 HP expander sits to the left of the 8 HP host. **Use the revised D9X.1 Core and Panel together.** Connect Mini X to the 12-pin J4 socket.

## Other studies

Choose **8 HP · 9 vs 10 jacks** under **Study** to see the [two layouts together](output/images/Mini-Rastouille-8HP.png). The ten-jack alternative adds a dedicated reset input by moving LEVEL to EDIT. [Print both](output/pdf/Mini-Rastouille-8HP-fit.pdf) or [compare the two fully patched](output/images/Mini-Rastouille-patched.png).

| At 40.34 × 128.50 mm | Nine jacks | Ten jacks |
| --- | ---: | ---: |
| Physical controls in addition to EDIT and keys | 4 knobs + 2 trims | 4 knobs |
| Middle column, top to bottom | CLK, EOR 1, EOR 2 | CLK, RST |
| Each outer column | TRIG, CV, OUT | TRIG, CV, EOR, OUT |
| Closest control gap within one channel | 6.02 mm | 6.50 mm |
| Nearest pot to 9.2 mm plug | 5.62 mm | 3.98 mm |
| Closest 9.2 mm plugs, edge to edge | 1.00 mm | 1.10 mm |
| Smallest checked courtyard gap | 0.23 mm | 0.53 mm |
| Original J102 study | 2 × 9 | 2 × 10 |

The [D9X.1 hardware](hardware/CAD/Stack.csv) uses a 2 × 11 J102 to carry the four extra contacts for Mini X.

**Try Show plugs** or select a barrel diameter. Red barrels overlap. The tightest pair on each panel sits in an outer column at 10.2 or 10.3 mm pitch. Even a 10 mm plug leaves only 0.2 or 0.3 mm between barrels. Those figures assume cylindrical plugs and exclude strain relief and fingers. Print at actual size, check the 50 mm line and try removing a middle CV plug with the row full. Check both outer controls against neighbouring modules and try adjusting each trim with CLK plugged in.

The nine-jack layout offsets SHAPE inward and LEVEL outward to leave grip space. The tightest board clearance is between SHAPE and J102. Both designs project the control header and LCD cable socket under the display. Carrier mounting holes, height, cabling, solder tails and trimmer geometry still need a physical check. Only the nine-jack D9X.1 version has routed electronics.

## Original Duo and Trio comparison

The **Study** menu also offers the [standard controls](output/images/Mini-Rastouille.png), a Micro cap, [6 mm LEVEL](output/images/Mini-Rastouille-trim.png) and [LEVEL on EDIT](output/images/Mini-Rastouille-edit.png) for the earlier six-jack 8 HP Duo and twelve-jack 12 HP Trio. Those versions omit global CLK and RST. Both have internal end-of-rise and end-of-fall links.

| Nominal geometry | Duo | Trio |
| --- | ---: | ---: |
| Panel width at 128.5 mm high | 40.34 mm | 60.66 mm |
| Patch points per channel | TRIG, CV, OUT | TRIG, CV, OUT, EOR |
| Pot pitch across × down | 20.17 × 17.50 mm | 20.52 × 16.25 mm |
| Free space across × down with 10 mm knobs | 10.17 × 7.50 mm | 10.52 × 6.25 mm |
| Closest LEVEL knob to a 9.2 mm plug | 4.14 mm | 3.65 mm |
| Closest plug pair, edge to edge | 2.53 mm | 1.00 mm |
| Smallest checked courtyard gap | 0.250 mm | 0.345 mm |

The table describes the standard controls. **Price breakdown** shows the parts included in each subtotal and the effect of reusing the quad DAC.

## Try a patch

- On **Ping pair**, drag SHAPE 1 up. At 120 BPM the initial peak at 250 ms triggers the inverted second envelope. Moving the peak moves the start of that envelope without changing its duration.
- On the new Duos, the dotted markers show each channel's first end-of-rise event within the window, including on an inverted envelope. For a third source, choose an original study and select **Trio** and **Contours**. The first bounce triggers a double attack. Its finish triggers the third channel's ratchet.
- **Random + slew** feeds OUT 1 to channel 2 internally. RATE 2 and SHAPE 2 set independent rise and fall slew. LEVEL 2 sets signed gain.
- Select a channel with its key. Press the selected key again to cycle modes. Drag EDIT or use its arrow keys. Press EDIT to advance fields, or use the selectors. Each panel keeps its own edits. Show plugs overlays barrel diameters without changing routing.

The preview runs the portable Rastouille voice code at 8 kHz. D9 applies a common test pulse to both unpatched trigger inputs. The earlier studies use TRIG 1 as the source. Mini X simulates CV X insertion. Host plug insertion, local overrides and physical gate drivers are outside this simulation. It projects four beats after a nine-beat warmup from reset. Edits recalculate the window. Local CV inputs are held at zero. The display shows ideal signed commands up to ±5 V. There is no physical plug scanner, EOR driver, converter, analogue model or firmware image here.

## Fit and next checks

The [geometry check](check_panel.py) reads the HTML positions in millimetres from the upper left, with positive rotation clockwise. It reads the shared Alpha and PJ301M12 footprints and models the buttons, EC11E, LCD and rear sockets. The routed D9X.1 uses the Thonk low-profile LED buttons and enlarged EC11E slots from Rastouille S7.5.1. It uses a 110 mm panel PCB centred vertically and inset 0.30 mm on each side. The Duos turn outer jack sleeves and SHAPE terminals outward. The nine-jack layout uses a preliminary RV09AF-40 keepout.

Reserve 2.54 mm rear sockets for the S7-style control link (2×13), one signal and ground per jack, and the LCD cable (1×8). The Trio puts both board links between knob columns. Each Duo puts J102 between SHAPE knobs. Only the original six-jack Duo with LEVEL on EDIT moves J101 clear of the LCD. The checker allows the projected overlap of J101 and J103 with the separate LCD carrier where applicable. D9X.1 uses a [48-contact map](hardware/CAD/Stack.csv) with 2×11 contacts on J102. The other studies have no board designs.

1. Print at actual size, check the 50 mm line and place real caps and cables with neighbouring modules on both sides. Test the Duo encoder while holding a key, LEVEL with TRIG and CV patched, and plug removal on the Trio.
2. Mock up the display, EC11 push travel, illuminated key height, pot indexing and socket stack. Then check Pico 2, power entry, converters, USB and cable access on the D9X.1 Core placement. The existing S7 boards are too wide.
3. Before releasing the boards, follow the [design checklist](../../../DESIGN-CHECKLIST.md) and [board rules](../../../PCB-DESIGN.md). Check the reduced scanner, channel routing and safe power-up on the bench. No physical fit, cost, electrical performance or manufacturing sign-off is implied by these dimensions.

## Reproduce

Run from this directory. The offline page already includes its voice engine. The four portable voice headers are pinned in [model](model) from the pico2-modulator worktree.

```sh
python3 check_panel.py
# With Playwright on the Node module path and Google Chrome installed
node check_preview.cjs --png --pdf
node ../mini-x/check_demo.cjs --png
# Optional refresh with LLVM clang++, wasm-ld and the local model snapshot
CXX=/opt/homebrew/opt/llvm/bin/clang++ python3 embed.py
```

[Browser checks](check_preview.cjs) exercise both panels, presets, modes, shape selection, the timing link, viewport widths and print dimensions. [preview.cpp](preview.cpp) uses the headers below, identified by SHA-256.

```
0efa582a011860400d4a323c2264a7aa63b50bbbb62c888fa8fe8e1ab82abb0d  voice.h
d45313a4da731ee5d06e9655c6b01895927532b009322d2f1c8cab6da6815746  pitch.h
95fc049579705d5fcf11893cec805fced60c7845ac154f7d797c2a505ada13ca  ping.h
fcc557d848270e1c7a50d8e8c6adbe7aaa46ea379a71e2dea355309159976739  shapes.h
```
