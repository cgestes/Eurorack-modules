# Rastouille J  ·  12 HP  ·  J1.0

[Build guide and schematic](review/Rastouille-J-build.pdf) · [3D fit model](review/Rastouille-J1-fit.step) · [Electronics](Rastouille-J/Rastouille-J.kicad_pro) · [Faceplate](Rastouille-J-Face/Rastouille-J-Face.kicad_pro) · [Core with 68 Ω](host-68R/Rastouille-Core/Rastouille-Core.kicad_pro) · [Parts](BOM.csv) · [Cable](Harness.csv)

![12 HP panel, assembled rear PCB and back copper](review/Rastouille-J.png)

**Prototype for the 16 HP S7.5 Rastouille.** J plugs into Core J6 in place of X. A 28 HP pair gives you X, Y, twist, an isolated cap switch and CV5/CV6, retaining the host’s jack detection, 16-bit ADC inputs and hardware edge capture. No local power header or processor. Keep J4 available. A straight 14-conductor harness is the only link.

**Replace R1 on the Core with 68 Ω, 1%, 0603 before using this joystick.** The variant in [host-68R](host-68R/Core-BOM.csv) includes that change. An existing S7.5 board needs one resistor swap. The original Core project still uses 330 Ω. The Core PCB variant differs by exactly that value and leaves all copper unchanged. Use the S7.5.1 Controls and matching fit plate for new builds. The PCBA kit already specifies the 68 Ω host.

## Fabrication files

For bottom-side factory placement, quote the [combined Core, Controls and J1 panel](../../../production/README.md) first. The panel places all three boards on four layers. The separate J1 still uses two layers. J201 and R201–R208 are included. Fit the joystick, cable, leads and jacks locally.

- [Faceplate prototype plots](../../../production/faceplates/rastouille-j) contain the front-panel artwork, mill profile with the 41 mm internal cutout, and non-plated holes and slots. Use 1.6 mm FR4, 1 oz, two layers, black solder mask on both sides, white legend and ENIG. Leave visible artwork free of supplier markings. There is intentionally no back copper artwork.
- [Electronics prototype plots](../../../production/boards/rastouille-j/bare) contain both copper layers, masks, silk, profile and separate plated and non-plated drills. Use 1.6 mm FR4, 1 oz and two layers. Keep all six 2.10 × 1.00 mm jack slots plated. Populate the rear by hand, using 0603 to match the host resistors.
- [Editable KiCad archive](Rastouille-J1-editable.zip) is for design work only. The two plot ZIPs represent separate bare boards. Neither includes a factory assembly order or parts purchase. The host needs no new layout. No order has been placed.

**Release status** · CAD and simulation only. Before ordering, print page 1 at actual size, check the 50 mm ruler, fit the chosen joystick and jacks, verify cabling and compare the supplier preview with the drawings. Build and qualify one prototype before any batch. The [drawing](https://core-electronics.com.au/attachments/localcontent/XMS_D400X-R4_409_47110494766.pdf#page=2) leaves some mechanical details unspecified. Check the actual supplier lot, mounting thread, panel stiffness, tolerances, contact resistance and wire exits. Stock and prices have not been qualified.

## Mechanical stack

All positions below are in millimetres from the upper left viewed from the front. X increases to the right, Y down.

| Feature | Location and size |
| --- | --- |
| Face | 60.60 × 128.50 mm. Rail slots 5.0 × 3.25 at x 7.50 / 53.22, y 3.00 / 125.50 |
| Stick | JH-D400X-R4 at (30.30, 54.00), Ø41 routed opening. Four Ø2.50 clearances on a 32.50 square |
| CV5 / CV6 | Ø6.40 at (11.30, 101.00) and (49.30, 101.00) |
| PCB | 58 × 32 from (1.30, 86.00). Front surface 10 mm behind the face, carried by the two jack nuts |
| Leads | Rear entry at y 90.20. Eleven Ø1.00 plated holes and five Ø1.35 unplated cord holes |

Mount the stick directly to the face, separate from the PCB. The web between each fixing and the main bore is 1.23 mm. Check the fasteners and support the panel. Do not countersink those holes. Confirm that the grip and boot pass through the cutout and that the flange can be mounted behind it. The STEP assembly checks the fit of the KiCad substrates, rear SMD components, jack and screw gauges. The joystick, screws and jack bodies are simplified. Wires and mating cable are omitted. See [fit results](review/fit.json).

The 49.6 mm span and assumed centred 40.4 mm body suggest only **0.9 mm** to the panel boundary on the projecting side. Prefer a projection towards the top if possible. Route the leads towards the rear without straining the lugs. Even a downward 29.4 mm projection would leave only 2.6 mm to the PCB. Check the 33.5 mm rear depth plus wiring and the lid over the handle. At ±25° on a 50 mm arm the Ø35 grip can overhang the side by about 8.3 mm. Test full tilt and twist with plugs and fingers on adjacent panels.

## Wiring and assembly

1. Inspect and populate J201 and R201–R208 on the rear. Check the 1 mm header for bridges. Use the [JST SH drawing](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf). The two MP tabs are grounded. Verify an **unplugged** harness one conductor at a time against [Harness.csv](Harness.csv), including isolation between pins. Cable colours are not an identifier.
2. Meter the [three 10 kΩ tracks and switch](https://core-electronics.com.au/attachments/localcontent/XMS_D400X-R4_409_47110494766.pdf#page=3). Each constant-resistance pair is the track. The third conductor is the wiper. Feed wires from the rear and solder on the front. Square pad 1 is REF3 on J204–206. The printed order reads **G W +** from the rear. Swap only the two fixed ends if travel is reversed.
3. For the cap build connect the isolated momentary switch across J207. Neither lead is ground. Anchor leads with lacing cord and leave slack for service. No pressure pad is needed. A separate resistive sensor could replace the cap electrically at J207, with custom mounting and calibration. This panel is the cap build.
4. Align the two switched [Thonkiconn sockets](https://www.thonk.co.uk/wp-content/uploads/2014/02/Thonkiconn_Jack_Datasheet.pdf) in the face before soldering. Use the [10 mm seating height](https://www.exploding-shed.com/thonkiconn-mono-wqp518ma/100515). Each has a Ø3 PCB relief below the barrel. Confirm T to TN with no plug and open with a plug. Both sleeves go to GND.
5. Disconnect rack **and USB** power. Check the 68 Ω feed and test supplies on the main module first. Turn power off again before connecting J201 to J6. Do not share J6 with X or plug this into J4. Verify the cable clears the gimbal and the case.

| Group | Pin 1 | Pin 2 | Pin 3 | Positive direction |
| --- | --- | --- | --- | --- |
| J204 | REF3 | MOD1 | GND | Right |
| J205 | REF3 | MOD2 | GND | Up |
| J206 | REF3 | MOD3 | GND | Clockwise |
| J207 | REF3 via R207 | MOD4 | — | Cap pressed |

The MOD4 return is R208 in parallel with Panel R169 and C132. A press produces about 2.04 V. R201/R202 connect the tips to CV5/6. R203/R204 take the switched normals to XD5/6. BIAS_X feeds only the two 1.2 MΩ pull-ups. Both CV jacks retain the S7.5 input path. There is no separate gate or cable-ID connection.

## Commissioning

The 10 kΩ axes draw about 0.90 mA altogether. The [DC sweep and ngspice log](review/sim.txt) use a 3.15–3.45 V rail, REF3 at 3 V ±33 mV, 201 Ω ±5% for the [Pico 2 feed](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf#page=15), 150–250 µA ADC load, ±20% main pots, ±13% stick resistance and 1% divider resistors. [TI LM4040](https://www.ti.com/lit/ds/symlink/lm4040.pdf#page=12) shunt budget with J is −0.892 to +2.773 mA on the old 330 Ω feed and +0.460 to +8.470 mA with 68 Ω. A negative budget predicts loss of regulation. The highest calculated current is 9.257 mA with no accessory. This model assumes an otherwise regulated reference and does not establish startup, USB behaviour, ripple or thermal margins.

Use the [S7.5 bring-up checks](../../rastouille/hardware/README.md#checks-before-fabrication-release) and [diagnostic](../../rastouille/hardware/bench/README.md#testing-x) in the source tree. Scope REF3 at J204 while moving the controls, with the cap held, with the display active and during startup. Check unloaded current and temperature separately. Expect three monotonic MOD percentages and one near 0% open / 68% pressed. Record min, centre, max and spring return spread for each axis. Confirm the cap makes dependable contact at about 44 µA. Test all four jack insertion states with grounded and driven tips. Run counted 100 µs high / 100 µs low bursts in CLOCK on C5 and C6. Watch for misses and LATE under load.

The cap timing model uses ideal contacts and 100 nF ±20%. Across 32 cases, a press crosses 55% of REF3 in 1.95–3.04 ms and release crosses 20% in 4.48–6.93 ms. The J1 looper uses these thresholds, waits for an initial release and debounces the cap for 12 ms. Calibrate the axes at each startup. The sense simulation assumes a 100 pF cable and omits contact overlap, bounce and amplifier dynamics.

[Play J in the rack](https://cgestes.github.io/Eurorack-modules/#rastouille-j) · [Study](../README.md). The Pico diagnostic exposes the raw controls and CV inputs. After bring-up, the separate [Pico 2 looper](looper/README.md) supports Vector, Direct, Hold, recording and 12 flash slots. The five-mode browser engine and the diagnostic are separate from this image. The [firmware archive](looper/Rastouille-J1-looper.zip) ships separately from the CAD. Verify timing and output levels on the bench. No firmware is required on J itself.

## Rebuild and checks

The editable archive opens directly with KiCad 10. Run generators only in a clean copy of this folder in the source tree. They overwrite generated projects. The scripts use the adjacent `../../rastouille/hardware` and `..` sources. `lib/` includes the shared Blanks artwork geometry, NLC family mark conventions, jack footprint and S7.5 via rule. The generated KiCad projects open independently. Plot archives and relative links to adjacent studies are supplied separately from the editable ZIP.

Use KiCad 10.0.5 with normal footprints and 3D libraries, ngspice, Python 3.12 with the packages in `requirements.txt`, and CadQuery 2.8.0 in a separate Python environment. On macOS the defaults in `env.sh` point to the KiCad app bundle. Use `KP` for the Python with pcbnew, `FP` for the footprint folder, `PY` for the art and verification environment, `CQ` for CadQuery. DIN Condensed Bold and Arial fonts must be installed. Override `DIN_DIR` and `GUIDE_FONTS` if needed.

```sh
# From modulation/modules/rastouille-j/hardware
sh check.sh        # ERC, DRC, parity, net and plot readback, DC and ngspice
sh rebuild.sh      # regenerate CAD, check, generate STEP and guide, package
```

[Route audit](review/route.json) · [Plot audit](review/plots.json) · [J ERC](review/J-erc.txt) · [J DRC](review/J-drc.txt) · [Face DRC](review/Face-drc.txt) · [Core ERC](review/Core-erc.txt) · [Core DRC](review/Core-drc.txt)

The checks compare all 49 physical pads with the KiCad netlist, both ends of all 14 conductors, every passive node, the value-only Core PCB change, Gerber outlines, plated slots, hole locations, copper/mask/silk geometry and the wordmark. All eight vias are ground stitches. The closest via hole is at least 0.75 mm from an SMD pad against a 0.15 mm minimum. No board has been manufactured or bench-tested.
