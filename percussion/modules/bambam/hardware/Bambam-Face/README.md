# BAMBAM · 64 HP faceplate

**BB64-FP P1.2** is a single 324.82 × 128.50 mm faceplate for the Bands layout. It uses 1.6 mm FR4, black mask, white lettering and exposed gold. The three voice bands use masked copper. The finish and physical fit need a sample.

[Print on A3](BB64-FP-P1.2-A3.pdf) · [Print on two A4 sheets](BB64-FP-P1.2-A4.pdf) · [KiCad 10](Bambam-panel.kicad_pro) · [Plate](Bambam-panel.kicad_pcb) · [STEP](BB64-FP-P1.2.step) · [DXF](BB64-FP-P1.2.dxf) · [Hole centres](Bands.csv)

## Display reference

The opening fits the [Newhaven NHD-3.5-320240JF-ASXP](https://newhavendisplay.com/content/specs/NHD-3.5-320240JF-ASXP.pdf#page=4), a 3.5-inch 320 × 240 TFT. The active area is 70.08 × 52.56 mm inside a 76.9 × 63.9 mm body. This part takes 24-bit parallel RGB on a 54-contact flex. The [Teensy bench firmware](../../firmware/README.md) drives an ILI9341 over SPI. Driving this glass requires a different interface and software. Only the mechanical envelope is selected.

## First fit

Print at **100%** with page fitting disabled. Measure the 100 mm rule before cutting. For A4, trim the inner margin of one sheet and overlap the two halves until all three red crosses coincide. Both formats show the artwork and a separate cutting template. A3 page 2 shows the parts behind the plate, viewed through the front.

1. Mount the template on card. Align all four rail slots and check both ends beside adjacent modules. Test the final material for bow across the width of the display opening.
2. Place 10 mm knobs on the two lowest rows of one voice. Try ON and FX with 10 mm plugs in both jack rows. The model leaves 9.10 mm between successive knobs in a voice column and at least 5.06 mm from a key to a plug.
3. Check the [display drawing](https://newhavendisplay.com/content/specs/NHD-3.5-320240JF-ASXP.pdf#page=4) against the sample. Centre the active pixels in the opening. The housing extends farther below the glass than above it. Check the retainer, ribbon bend behind the encoders and viewing angle with the plate fitted.
4. All **18 momentary buttons have built-in LEDs**. Use the [Thonk low-profile LED switch drawing](https://www.thonk.co.uk/wp-content/uploads/2021/12/LowProfileButton.pdf) as a fitting reference. It shows a 7.5 mm square switch with a 5.5 mm round actuator. The original playing diameters require **custom translucent caps** of 6.8 mm for pages, 8.4 mm for Shift, 9 mm for ON/FX, Edit and View, and 10 mm for Mono. These are target dimensions for samples. The switch alone does not fill the opening. The rear check reserves a square as wide as the switch or cap, whichever is larger. Check seating and the [three underside relief holes](https://www.thonk.co.uk/shop/low-profile-led-buttons/) on a future carrier with a jack, switch and cap fitted side by side. Keep the 18 LED drives independent of the key contacts.
5. Press Shift and the other keys off centre. Their proposed caps have 0.25 mm radial clearance. Check actual cap travel, bushings, washers and seating heights before committing to a guide or cutting a final plate.

## Cut geometry

| Feature | Count | Opening in mm |
|---|---:|---|
| Pot shaft | 45 | Ø7.30 |
| Push encoder | 4 | Ø7.40 |
| ON, FX, Edit and View | 10 | Ø9.50 |
| Mono | 1 | Ø10.50 |
| Shift | 1 | Ø8.90 |
| Page key | 6 | Ø7.30 |
| Toggle | 3 | Ø5.30 |
| Jack | 29 | Ø6.50 |
| M3 rail slot | 4 | 5.00 × 3.25 |
| Display | 1 | 71.28 × 53.76, R1 nominal |

In the CSV, X increases right and Y down from the top left. The display opening spans X 5.81–77.09 and Y 29.02–82.78. Each straight edge clears the nominal active area by 0.60 mm. The slot centres are X 7.45 and 317.37 at Y 3 and 125.5. The STEP and DXF use a **lower-left origin with Y up**, in millimetres. The STEP is one solid at nominal finished thickness. The DXF contains closed cut profiles without lettering.

## What was checked

- [x] KiCad faceplate design rules, exported profile, all 99 round apertures, four rails, display cutout, front and rear artwork clearances. [Measurements](fit-checks.json)
- [x] The 99 playing positions, cap sizes and display geometry agree with the 64 HP Bands player. No separate LED windows remain. The narrowest web is 3.20 mm between Shift and Play. The smallest rear gap is 1.00 mm between View and the display envelope.
- [x] STEP and DXF read back with 104 openings. The STEP solid includes the nominal finished plate thickness. KiCad's bare dielectric export alone measures 1.51 mm.
- [ ] Physical samples, part tolerances, contact with adjacent modules, real cables, retention and case fit. CAD checks use a centred 110 mm rear envelope with provisional part sizes. The tightest nominal boundary margin is 0.20 mm. Mount the three Dry / Dist pots with pins up and use sideways jacks.

This is a mechanical fit study. The package contains no electronics or supplier submission.

## Rebuild from the repository

Use KiCad 10 on PATH, Python 3.13, the repository's boardkit tools and the DIN Condensed Bold font. The generation scripts replace files in this directory. The saved KiCad, STEP, DXF and PDF files open directly without the scripts.

```sh
F=percussion/modules/bambam/hardware/Bambam-Face
python3 -m pip install klayout fonttools shapely pyclipper gerbonara reportlab ezdxf cadquery-ocp-novtk
python3 "$F/face.py"
python3 "$F/verify.py" --write
python3 "$F/mechanical.py"
python3 "$F/fit.py"
python3 "$F/verify.py"
node percussion/modules/bambam/panels/widths/check.cjs
```
