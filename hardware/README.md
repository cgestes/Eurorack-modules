# Panel hardware

Use [Panel.pretty](Panel.pretty/) for candidate parts. The KiCad footprints use the shaft, barrel or toggle centre as their origin. The mixer generator copies the relevant files into each project. TestPad_1.5mm and TestPad_1.0mm are bare copper pads for a probe. Keep the active schematic's resistance, taper, gang count and switch action when choosing a supplier. See [AUDIO-BLOCKS.md](AUDIO-BLOCKS.md) for reusable clean-audio circuit blocks and verified IC pinouts.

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

Stack_1x36_pins and Stack_1x36_socket are the KiCad 2.54 mm header and socket with 1.7 × 1.4 mm pads, so that two 0.2 mm tracks fit between pins. The B:MIX boards use them.

## Potentiometer bracket geometry

The drawings dimension the **outside edges** of two equal slots. Subtract one full slot length to get centre spacing. Numbers below are nominal millimetres. Confirm tab shape, plating allowance and the fabricator's finished slot tolerances on a sample.

JLCPCB wants a plated slot [at least twice as long as it is wide](https://jlcpcb.com/capabilities/pcb-capabilities). The slots in the drawings are shorter. Panel.pretty therefore keeps their width and centres and makes them longer: 2.30 × 1.10 mm for the Alpha pots, 2.50 × 1.20 mm for the Tayda pot and 2.10 × 1.00 mm for the jacks.

| Drawing | Outside span | Slot length × width | Centre spacing | Offset from shaft |
|---|---:|---:|---:|---:|
| [Alpha single, p. 2](https://www.thonk.co.uk/wp-content/uploads/2017/12/Alpha-9mm-Vertical-T18-RD901F-40-15K-B50K-0057.pdf#page=2) | 11.40 | 1.80 × 1.10 | 9.60 | ±4.80 |
| [Alpha dual, p. 2](https://www.thonk.co.uk/wp-content/uploads/2021/07/DUAL-GANG-RD902F-40-15R1-A50K-0057.pdf#page=2) | 11.30 | 1.80 × 1.10 | 9.50 | ±4.75 |
| [Tayda A-5622 and A-5623](https://www.taydaelectronics.com/datasheets/files/A-5622.pdf) | 11.30 | 1.80 × 1.20 | 9.50 | ±4.75 |

The signal terminals have 2.50 mm pitch. The first row is 7.50 mm from the shaft and the second dual row is 10 mm away. Check 1 and 4 at CCW, 2 and 5 as wipers and 3 and 6 at CW. KiCad 10's standard Alpha RD901F and RD902F slotted footprints independently give 9.60 and 9.50 mm centre spacing. The linked drawings describe representative variants. Check actual controls before committing to a PCB.

## Existing NLC fit risk

**Hold the seven affected electronics designs for a bracket fit check before ordering.** Readback of the A0 electronics PCBs found 11.40 mm between the slot centres at all 50 Alpha sites. The [Alpha A-1848 drawing](https://www.taydaelectronics.com/datasheets/files/A-1848alpha.pdf) and [RD901F family drawing, p. 5](../NLC/hardware/reference/alpha-rd901f-series.pdf#page=5) indicate 9.60 mm. Each slot is 0.90 mm too far from the shaft relative to that pattern. Tayda A-5623 would require a 0.95 mm shift per side and a different slot width. The signal pitch and 7.50 mm row offset agree.

| Existing module | B100K sites | B10K sites |
|---|---:|---:|
| Bindubba | 18 | 0 |
| Bongo Fury | 6 | 0 |
| Choral Generator | 9 | 0 |
| Hypster | 7 | 0 |
| Razors | 4 | 0 |
| Triple Sloth | 1 | 1 |
| Valmorification | 4 | 0 |

Beat Freqs, Divide & Conquer and Let's Splosh have no matching pot sites. The NLC electronics, generators, fabrication packages and BOMs remain unchanged. The issue originates in the ±5.70 mm bracket positions in [Bongo Fury's generator](../NLC/bongo-fury/scripts/build_pcb.py) and the [shared footprint copies](../NLC/scripts/pcb.py). Future corrections must include the sources, library files, embedded board footprints and regenerated drill files. Check trace clearance and run the complete CAD checks again after moving plated slots. Verify with a physical sample.

## Jacks and switches

The [mono drawing](https://www.thonk.co.uk/wp-content/uploads/2014/02/Thonkiconn_Jack_Datasheet.pdf) uses sleeve, normal and tip. The [stereo drawing](https://www.thonk.co.uk/wp-content/uploads/2017/07/Stereo-Thonkiconn-Datasheetimage.jpg) uses sleeve, ring and tip. Both candidates include a 3 mm non-plated barrel relief. Check contacts and jack height with a plug installed.

The DW9 is a candidate based on the [DW2 family land drawing](https://www.thonk.co.uk/wp-content/uploads/2017/05/DW2-SPDT-ON-OFF-ON-2MS3T1B1M2QES.pdf). Confirm the DW9 body height, 2.54 mm pin pitch, drilling and maintained end on the purchased switch. Existing NLC 4.70 mm ON–ON and ON–OFF–ON switches have different functions and land patterns.

## Read-only checks

Use KiCad 10 Python from the repository root. The first invocation checks the shared candidates and their mixer copies. The second additionally checks the embedded pot sites on every NLC electronics board and returns a failure for the A0 discrepancy. Individual board paths can also be supplied.

```sh
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$kp" hardware/check_panel_parts.py
"$kp" hardware/check_panel_parts.py --nlc
```
