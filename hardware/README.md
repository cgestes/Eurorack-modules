# Panel hardware

Use [Panel.pretty](Panel.pretty/) for candidate parts. The KiCad footprints use the shaft, barrel or toggle centre as their origin. The active Doseur projects share [one mixer library](../mixers/shared/footprints/MixerLocal.pretty/). Keep its six panel footprints in sync with this library. Keep the active schematic's resistance, taper, gang count and switch action when choosing a supplier. See [AUDIO-BLOCKS.md](AUDIO-BLOCKS.md) for reusable clean-audio circuit blocks and verified IC pinouts.

## Preferred stock

| Function | Part | Footprint |
|---|---|---|
| Single, linear | [Thonk Alpha 9 mm T18](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) B10K or B100K | Alpha_T18_single |
| Single, linear | Tayda 9 mm T18 [A-5622 B10K](https://www.taydaelectronics.com/potentiometer-variable-resistors/rotary-potentiometer/tayda-10k-ohm-linear-taper-potentiometer-spline-shaft-pcb-mount-9mm.html) or [A-5623 B100K](https://www.taydaelectronics.com/tayda-100k-ohm-linear-taper-potentiometer-spline-shaft-pcb-mount-9mm.html) | Tayda_RV9312NO_T18 |
| Single, audio | [Thonk Alpha 9 mm T18](https://www.thonk.co.uk/shop/alpha-9mm-pots-vertical-t18/) A10K or A100K | Alpha_T18_single |
| Dual | [Thonk Alpha 9 mm T18 dual](https://www.thonk.co.uk/shop/alpha-9mm-pots-vert-t18-dual-gang/) in the required value and taper | Alpha_T18_dual |
| Switched mono | [Thonkiconn WQP518MA](https://www.thonk.co.uk/shop/thonkiconn/) | PJ301M12 |
| Stereo | [Green Thonkiconn PJ366ST](https://www.thonk.co.uk/shop/thonkiconn/) | PJ366ST |
| Maintained, off, momentary | [Dailywell DW9](https://www.thonk.co.uk/shop/sub-mini-toggle-switches/) SPDT ON–OFF–(ON) | DW9 |

T18 describes the spline. For the Tayda RV9312NO-KQ15A6.0 family, the shaft is 6 mm across and the overall extension is 15 mm including 5 mm of thread. Use a matching knob. Many existing NLC BOM entries specify a 6.35 mm round shaft. Recheck knob fit, diameter, pointer indexing, bushing height, tab clearance and any centre detent when changing series. The 4 HP NLC panels use knobs up to 10 mm in diameter.

## Eurorack footprint references

The [4ms KiCad library](https://github.com/4ms/4ms-kicad-lib) provides a second check against the supplier drawings. Compare coordinates relative to the shaft or jack barrel after rotating the footprint into the same orientation. Check the drill shape and pin mapping separately.

| Published design | What it confirms for our boards |
|---|---|
| [4ms Alpha RD901F-40](https://github.com/4ms/4ms-kicad-lib/blob/ccc186624361e6f2e03fb4bc72cf88c13fbd4392/footprints/4ms_Potentiometer.pretty/Pot_9mm_DShaft_Alpha_RD901F-40.kicad_mod#L267-L302) | Its D-shaft version matches our single T18 pot’s 9.60 mm bracket centres, 2.50 mm pin pitch and 7.50 mm row offset. Its slots measure 1.80 × 1.10 mm. Our longer slots retain those centres. Use the RD902F drawing below for the dual pot. |
| 4ms [PJ398SM mono](https://github.com/4ms/4ms-kicad-lib/blob/ccc186624361e6f2e03fb4bc72cf88c13fbd4392/footprints/4ms_Jack.pretty/EighthInch_PJ398SM.kicad_mod#L182-L201) and [PJ366ST stereo](https://github.com/4ms/4ms-kicad-lib/blob/ccc186624361e6f2e03fb4bc72cf88c13fbd4392/footprints/4ms_Jack.pretty/EighthInch_Stereo_PJ366ST.kicad_mod#L205-L224) | [Thonk](https://www.thonk.co.uk/shop/thonkiconn/) lists PJ398SM, PJ301M-12 and WQP518MA as interchangeable mono jacks. Both 4ms footprints use round drills with 10.97 mm between the outer contact centres. Our slotted footprints use 11.40 mm. Check the middle contact against the schematic for normal (mono) or ring (stereo). |
| [CEM3340 Eurorack VCO](https://github.com/newdigate/kicad-vco3340) · [control PCB](https://github.com/newdigate/kicad-vco3340/blob/a02d15d276ff7017c93ace2f9c1f252c2ad49c62/hardware/middle/VCO-Simple-Middle.kicad.kicad_pcb#L151-L171) | All eight mono jacks match our contact centres after a 180° rotation. Measured from the barrel in our PCB coordinates, sleeve, normal and tip lie at Y = −6.48, −3.38 and +4.92 mm. The VCO uses round drills. |

## Potentiometer bracket geometry

The drawings dimension the **outside edges** of two equal slots. Subtract one full slot length to get centre spacing. Numbers below are nominal millimetres. Confirm tab shape, plating allowance and the fabricator's finished slot tolerances on a sample.

The footprints keep the centres and widths from the drawings. To exceed [JLCPCB’s 2:1 plated-slot minimum](https://jlcpcb.com/capabilities/pcb-capabilities), they use 2.30 × 1.10 mm slots on both Alpha variants, 2.50 × 1.20 mm on the Tayda alternative and 2.10 × 1.00 mm on both Thonkiconn jacks. Lengths include both rounded ends. The Alpha openings are 0.30 mm longer than the drawing’s upper limit. Dry-fit the brackets and align the controls with the panel before soldering.

| Drawing | Outside span | Slot length × width | Centre spacing | Offset from shaft |
|---|---:|---:|---:|---:|
| [Alpha single, p. 2](https://www.thonk.co.uk/wp-content/uploads/2017/12/Alpha-9mm-Vertical-T18-RD901F-40-15K-B50K-0057.pdf#page=2) | 11.40 | 1.80 × 1.10 | 9.60 | ±4.80 |
| [Alpha dual, p. 2](https://www.thonk.co.uk/wp-content/uploads/2021/07/DUAL-GANG-RD902F-40-15R1-A50K-0057.pdf#page=2) | 11.30 | 1.80 × 1.10 | 9.50 | ±4.75 |
| [Tayda A-5622 and A-5623](https://www.taydaelectronics.com/datasheets/files/A-5622.pdf) | 11.30 | 1.80 × 1.20 | 9.50 | ±4.75 |

The signal terminals have 2.50 mm pitch. The first row is 7.50 mm from the shaft and the second dual row is 10 mm away. Check 1 and 4 at CCW, 2 and 5 as wipers and 3 and 6 at CW. KiCad 10's standard Alpha RD901F and RD902F slotted footprints independently give 9.60 and 9.50 mm centre spacing. The linked drawings describe representative variants. Check actual controls before committing to a PCB.

## Existing NLC fit risk

The NLC A0 footprints use 2.20 × 1.10 mm bracket slots in 2.60 × 1.80 mm pads, at the same centres as the mixer's single pot. The slots are exactly at JLCPCB's 2:1 minimum. The copper ring is 0.20 mm at the slot ends, above JLCPCB's 0.18 mm minimum but below the 0.25 mm it recommends. The checker verifies each design against its own drill dimensions.

**Corrected in CAD on 2026-12-22; physical fit remains unverified.** Earlier readback of the A0 electronics PCBs found 11.40 mm between the slot centres at all 50 Alpha sites. The [Alpha A-1848 drawing](https://www.taydaelectronics.com/datasheets/files/A-1848alpha.pdf) and [RD901F family drawing, p. 5](../NLC/hardware/reference/alpha-rd901f-series.pdf#page=5) indicate 9.60 mm. Each old slot was 0.90 mm too far from the shaft relative to that pattern. Tayda A-5623 would require a 0.95 mm shift per side and a different slot width. The signal pitch and 7.50 mm row offset agree.

| Existing module | B100K sites | B10K sites |
|---|---:|---:|
| Bindubba | 18 | 0 |
| Bongo Fury | 6 | 0 |
| Choral Generator | 9 | 0 |
| Hypster | 7 | 0 |
| Razors | 4 | 0 |
| Triple Sloth | 1 | 1 |
| Valmorification | 4 | 0 |

Beat Freqs, Divide & Conquer and Let's Splosh have no pot sites. All 50 affected embedded footprints, generators and local libraries now use ±4.80 mm bracket centres. Copper was rerouted, native DRC/parity and the conservative via guard pass, and Gerber/Excellon packages were regenerated. `check_panel_parts.py --nlc` now passes. See [the manufacturing revision](../NLC/MANUFACTURING-READINESS-2026-12-22.md). A real pot/jack/spacer and panel dry fit is still required; CAD checks do not qualify purchased-part tolerances.

## Jacks and switches

The [mono drawing](https://www.thonk.co.uk/wp-content/uploads/2014/02/Thonkiconn_Jack_Datasheet.pdf) uses sleeve, normal and tip. The [stereo drawing](https://www.thonk.co.uk/wp-content/uploads/2017/07/Stereo-Thonkiconn-Datasheetimage.jpg) uses sleeve, ring and tip. Both candidates include a 3 mm non-plated barrel relief. Check contacts and jack height with a plug installed.

The DW9 is a candidate based on the [DW2 family land drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf). Confirm the DW9 body height, 2.54 mm pin pitch, drilling and maintained end on the purchased switch. Existing NLC 4.70 mm ON–ON and ON–OFF–ON switches have different functions and land patterns.

## Read-only checks

Use KiCad 10 Python from the repository root. The first invocation checks the shared candidates and the Doseur library. The second additionally checks the embedded pot sites on every NLC electronics board and rejects the original bracket-spacing error. Individual board paths can also be supplied.

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" hardware/check_panel_parts.py
"$kp" hardware/check_panel_parts.py --nlc
```
