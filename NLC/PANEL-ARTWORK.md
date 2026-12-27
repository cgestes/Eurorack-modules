# MODUL.ARCORE illustrated panel family

The [shared panel guide](../PANEL-STYLE.md) includes the full circuit logo for new modules. The existing NLC fronts keep their original three dots, wordmark and NLC credit.

The panels extend the mechanical drawings and flowing signal patterns of [Blanks de dingue](../blanks/README.md). They use opaque black solder mask, exposed ENIG gold and white DIN lettering. The drawings are original vector geometry in [panel_illustrations.py](scripts/panel_illustrations.py), exported into native KiCad polygons and manufacturing layers. Dark copper relief in the preview is illustrative; its visibility depends on the fabricator's black mask.

| Module | Drawing |
| --- | --- |
| Hypster | A bearded face: knitted beanie, round glasses and a beard woven from orbital ribbons |
| Triple Sloth | A sleepy sloth whose three hanging arms are the wandering contour fields |
| Bongo Fury | Three struck resonator chambers |
| Let's Splosh | One giant splat in gold ripples, its arms running behind the output frames |
| Choral Generator | Nine singers in three resonant stalls, over the robes of the front row |
| Razors | Twin serrated blades |
| Valmorification | Folded rise and fall contours |
| Beat Freqs | Two clock rulers, 12 marks against 13, and a centre column that fills where they drift apart |
| Bindubba | Sixteen steps as a contour landscape, one hill per step |
| Divide & Conquer | Fourteen dashed pulse trains, one per output, at the real divider ratios |

Hypster, Triple Sloth and Choral Generator are line creatures: the controls become the anatomy, drawn in the same gold line work as the rest of the family. Shapes in front stop the lines behind them, which gives the woven beard and the overlapping hair. The only filled shapes on these three are the sloth's nose, the moustache and one singer's pupils.

Let's Splosh, Beat Freqs, Bindubba and Divide & Conquer draw what each circuit does. The splat is a distance field contoured every 0.72 mm, with three of its drops centred on LEDs. The Beat Freqs rulers line up every 22 mm; gold is where only one of the two stripe patterns is on, and gaps under 0.2 mm are filled. Bindubba's hills stand beside the pots and on the gate jacks, with invented heights rather than a real sequence. Each Divide & Conquer line is on for half of its output's period, at one input clock per 0.805 mm; it shows the ratios, not the duty cycles or phase of the outputs. `contourpy` traces the contours of the splat and the landscape.

The taglines of these seven panels use one horizontal scale for the whole line, so each letter keeps its own width. Bongo Fury and Razors keep the fixed-width tagline.

White legends, control scales, output frames, NLC credit and the MODUL.ARCORE wordmark remain functional landmarks. Decorations leave quiet areas around lettering and hardware. Line centre paths are clipped before they are thickened, preserving round ends beside controls. Output outlines open in one straight gap around a whole label, ornament stays outside those outlines, and specks smaller than 0.25 mm² are dropped. Minimum-feature cleanup is followed by a hard aperture-clearance boundary and native panel DRC. This avoids treating a passing feature-width check as proof of hole clearance or readable glyphs.

All HP widths and rail slots are retained. The nine panels other than Bindubba keep their previous control-hole centres. Bindubba keeps its 28 HP, 142.0 × 128.5 mm panel and follows the saved [NLC template](modules/bindubba/reference/panel-template.pdf): a 22 mm square pot grid, gate columns at x = 97 / 115 mm on 12 mm pitch, paired X/Y inputs below, and a separate slew/CV strip at x = 133 mm. The left pot/input grid is shifted 0.95 mm inward from the rounded source coordinates so the selected Alpha bracket lands clear our PCB edge. Its electronics are 110 mm tall. This is a matched MODUL.ARCORE PCB/panel pair, not a replacement panel for an NLC PCB.

The [offline preview](preview/index.html) switches between assembled, bare and copper views. [The PNG overview](preview/collection-panels.png) is available without an interactive viewer. Previews and 1:1 fit sheets are generated from the same control coordinates as the panel holes. Print Bindubba's fit sheet on A3 landscape at 100%; the other sheets use A4 landscape. Actual controls, washers, cables and the chosen case still require a physical dry fit.

Rebuild with the artwork-only workflow in [BUILD.md](BUILD.md). Inspect both the finished preview and exported native/Gerber geometry, particularly the `64`, `128` and `256` divider legends and the letters/digits beside Beat Freqs outputs. Re-run panel DRC, geometry, drill/rail and collection checks before committing exports.
