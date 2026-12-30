# Forge · 54 HP

[Play the four toggles](../../prototypes/forge.html#panel) · [Print the 1:1 fit sheets](output/pdf/Forge-fit.pdf) · [Control map](control-map.csv) · [Sound guide](../../FORGE.md)

Forge is a 54 HP, 3U complex oscillator at the mechanical study stage. The standalone instrument plays the sound. Rackapp shows the front at scale and locates every control in the Panel tab. The drawing follows the [panel guide](../../../PANEL-DESIGN.md), [house style](../../../PANEL-STYLE.md) and [shared parts](../../../hardware/README.md). Dimensions below are nominal millimetres in front view.

## What stays on the plate

[Look up the panel, harmony and modulation settings](docs/parameters.md) · [Search the current patch](../../prototypes/forge.html#guide)

The nine faders, fourteen knobs and four levers give direct access to 27 settings. The five push encoders cover another 31. Press **SHIFT + PATH encoder 1** for Harmony, four CV inputs, envelopes and LFOs. Turning the same encoder still controls Unison. Press WAVE encoder 5 to switch between the two [phase distortion depths](../../prototypes/forge.html#pd). Hold **SHIFT** to use the second row, or tap to lock it and tap again to release. The LCD shows the alternate labels below the current values.

| Key | Main row | With SHIFT |
|---|---|---|
| WAVE | Banks, PM waveform, B fine tuning and PD A/B | Pitch, bend, phase and sync |
| BODY | Noise and resonator controls | Damping, EQ and upper trim |
| PATH | Five mutes and bypasses | Unison, spread, oscillator mix and B mute |
| PLAY | Five user assignments | Fine adjustment |

**VIEW**, **LEVELS** and **CV** select displays and keep the encoder assignments. **CHOKE** clears both delay memories. All nine keys use the same momentary LED switches. SHIFT latching happens in the controller.

Four maintained toggles sit between the faders and the display. Move a lever or tap the printed position in the player. **Path** shows the effective wiring. **PM 1** always controls B into A. **PM 2** changes source and destination with MOD. **C Ratio** is idle in the bottom position. **Bands** controls both EQ bands when linked and the low band alone when split.

| Lever | MOD | RING | DRIVE | NOISE | Assumed closed contacts |
|---|---|---|---|---|---|
| Up | C to B | Parallel | Before delays | Audio | 2 and 3 |
| Centre | C to A | Series | Before EQ | A phase | Both open |
| Down | A to B | Cross feedback | After EQ | Wet only | 2 and 1 |

Use the [Dailywell DW2 drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf) with pin 1 toward the top in front view. Orient the shared DW9 land pattern 180° for that pad order. DW9 has a momentary end. Specify DW2 for three maintained positions. Confirm the table on a loose part with a meter. Read both throws with pull-ups and common to ground. Debounce in the controller before changing the DSP route. Reject both contacts active. Check centre dwell during a fast throw and test the 5 ms audio crossfade separately.

**CV 1–4** reuse the B Fine, Spread, Gap and Bands jack positions. The other nine dedicated CV inputs stay in place. All four displaced destinations remain available in the routing menu. Tap any numbered jack, then **Patch Rastouille 1–4** to connect [the two players](../../prototypes/forge.html?rastouille=1#four-hands). The ±5 V range models Rastouille’s outputs. The analog input circuits, calibration and protection still need a hardware design.

**Recall** moves the simulated controls to the patch. Enable **Pickup** to leave physical positions unchanged. A stored patch immediately controls the audio. Move a pot or fader through its saved value to take over. The display shows the direction during pickup. A star beside a route means the lever differs from the patch. The next change of detent takes over. The player’s Align button simulates matching the remaining controls by hand. Direct entry and the browser’s position selectors simulate manual adjustments. The nine channel meters live on the Levels screen.

## Parts for a first fit

| Qty | Candidate | Trial opening | What to check |
|---:|---|---|---|
| 14 | [Alpha 9 mm T18](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) single B10K with [Stubby](https://www.thonk.co.uk/shop/stubby-knobs-t18/) Ø9.85 | Ø7.2 | Alpha_T18_single with 9.60 bracket pitch, pins to the left. Check shaft length, pointer index and 280° simulated sweep against the stops. |
| 9 | [Alpha RA2045F-20](https://www.thonk.co.uk/wp-content/uploads/2019/05/RA_c3_a2_c2_96_c2_a1_c3_a2_c2_96_c2_a145F-2303679.pdf) linear, 20 travel, with [black Sifam soft-touch 3/02/LK070 02](https://www.thonk.co.uk/wp-content/uploads/2019/06/sifam-slider-cap-datasheet.pdf) | 2.8 × 27.6 | Trial the [clickless B50K version](https://www.thonk.co.uk/shop/alpha-sliders/) and [push-on cap](https://www.thonk.co.uk/shop/sifam-slider-caps/) on a 6 × 2 blade, long side along the slot. Check the lever length, cap seating, diffused LED and ADC settling on a sample. |
| 4 | [Dailywell DW2](https://www.thonk.co.uk/shop/sub-mini-toggle-switches/) SPDT ON–OFF–ON | Ø5.2 | Two nuts, washer and anti-rotation trial. The supplier shows a keyed cutout. The trial round opening follows Doseur. Check rotation under load. |
| 5 | [Bourns PEC12R-3220F-S0024](https://www.bourns.com/docs/product-datasheets/pec12r.pdf) push encoder with [Sifam Ø10 D knob](https://www.thonk.co.uk/shop/sifam-soft-touch-encoder-knobs/) | Ø9.5 | Follow [Tapage](../../../clocks/modules/tapage/hardware/README.md). Check M9 bushing, support, push stroke and shaft depth. |
| 9 | [Thonk low-profile LED switch](https://www.thonk.co.uk/shop/low-profile-led-buttons/) yellow, Ø5.5 actuator | Ø6.1 | Use the Tapage footprint including reliefs. Check travel with cables in place. |
| 21 | [PJ301M12 Thonkiconn](https://www.thonk.co.uk/shop/thonkiconn/) switched mono | Ø6.4 | Sleeve toward the top rail. Verify tip, normal, barrel relief and nut. Allow Ø10 plug heads. |
| 1 | [Newhaven NHD-4.3-480272EF-ASXP](https://newhavendisplay.com/content/specs/NHD-4.3-480272EF-ASXP.pdf#page=4) | 95.04 × 53.86 | The proposed window follows the active area. Check bezel tolerances, flex exit, viewing angle and cradle. Screen expansion is a browser aid. |

## Full-size test

Print A4 landscape at 100% and check the 50 mm bar. The 274.02 × 128.50 face uses four horizontal 5 × 3.25 rail slots at X 7.50 and 266.58, Y 3 and 125.5. Reserve the rear top band at X 20–51, Y 2–6 for the future faceplate ID and revision. The illustrated 1.6 mm plate uses black mask, white lettering and gold marks. The openings are provisional.

1. The nine faders sit on 12 mm centres, from X 10.5 to 106.5. The 6.4 mm cap bodies leave 5.6 mm between them. The 7.4 mm centre bands leave 4.6 mm when aligned. Place three caps at mid travel and sweep only the middle one with a fingertip. Repeat at each stop and with the other caps staggered. The 10 mm rear reserves leave 2 mm between adjacent faders.
2. Place the actual knobs and plugs on the assembled sheet. The 14 pots use a 23.2 mm square grid, with 13.35 mm between knob edges. The closest encoder caps have 9.01 mm between edges. Try the Drive and Noise toggles while holding the knobs below. Plug edges have 2.75 mm between them.
3. Start with a 10 mm PCB-to-panel gap as on Tapage. The fader case is 7 mm high. A 15 mm lever projects about 10.4 mm through a 1.6 mm plate. Check the cap socket against the resulting height and try a support under the panel before committing to one PCB plane.
4. Check the 105.5 × 67.2 display case above the push encoders. The drawing allows just 0.95 mm to their reserved rectangles and 0.50 mm to the top of the centred 110 mm card. Route a real flex mockup before fixing the connector location.

The checks cover the nominal front and rear projections. No electronic layout, native DRC, tolerance stack, measured fit or fabrication release exists yet.

## Rebuild

Run from the repository root with Chrome, Playwright, Python 3.11+, Pillow, ReportLab and pypdf. The player defines all axes. The CSV records each centre (x, y), front envelope (w, h), cutout (cw, ch) and rear reserve (rw, rh) shifted by (dx, dy). All entries use millimetres. Fader envelopes include the full stroke. The first command also rebuilds the parameter tables from the player, starting at the Faders heading. Omit `--write` to check both maps.

```sh
node voices/modules/forge/panel.cjs --write
python3 voices/modules/forge/fit.py
node voices/prototypes/tests/forge-panel.cjs
node voices/prototypes/tests/forge-routing.cjs
python3 rack/tools/panels.py forge
python3 rack/tools/catalog.py
python3 rack/tools/docs.py forge
```
