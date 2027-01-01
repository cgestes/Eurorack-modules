# MODUL.ARCORE panel style

[Blanks de dingue](blanks/README.md) is the visual reference for MODUL.ARCORE. Carry the fine linework, black background, gold details and full circuit logo onto active modules. On the [Doseur family](mixers/docs/panels/Assembled.png), white names the controls and gold shows how they work together.

See the [panel design guide](PANEL-DESIGN.md) for worked examples of control marks, illustration clearances and checks on the finished panel.

## Bottom mark

<img src="hardware/MODUL.ARCORE.svg" alt="Three gold dots, white MODUL.ARCORE lettering and a gold circuit trace ending in an open pad" width="490">

Use the [1:1 vector master](hardware/MODUL.ARCORE.svg) or call `family_mark(width)` from [boardkit](tools/boardkit/panel.py). The full mark follows the [Blanks de dingue front](blanks/signals.py) and its [production lettering](blanks/jlcpcb_fab.py). Keep the full stop after the L. The three dots and the circuit trace are part of the logo.

Measure in millimetres from the upper left of the finished panel. Let **C** be half the finished width. Centre the SVG’s 28 × 6 mm page horizontally with the top at Y = 118. Hide the black preview rectangle before importing the layers.

| Element | Position and dimensions |
|---|---|
| White lettering | Centre X = C, baseline Y = 121.95, width 16.50. DIN Condensed Bold at size 3.45 with 0.22 mm between letter bounds. |
| Three gold dots | X = C − 10.35, Y = 119.45, 120.80 and 122.15. Each dot is Ø0.98. |
| Gold trace | Start at X = C + 9.55, Y = 121.10. Run 1.75 mm right, then diagonally up to the circular pad. Stroke width 0.27. |
| Terminal pad | Centre X = C + 12.85, Y = 119.54. Outer Ø1.23, inner Ø0.69. Keep the centre black. |

Use front silkscreen for the lettering. Open the front mask over copper for the dots and trace. The pad is decorative and has no drill. Keep the band from Y = 118.6 to 122.9 free of ornament. Check the actual lower screws and artwork against the rail slots. The existing NLC panels use their own dots-only variant with a circuit credit. Narrow blanks have width-specific variants.

In the exported Gerbers, check twelve separate glyphs and six open counters in O, D, A, R, O and R. Keep at least 0.20 mm clear between adjacent glyphs after plotting. Verify three separate dots and one continuous trace with an open centre at its tip. The [Doseur export check](mixers/shared/tools/panel_fab.py) reads these shapes back from each upload ZIP.

## Reading the panel

For [assignable inputs](PANEL-DESIGN.md#assignable-inputs), pair the jack number with its default function. Use the display for overrides. Leave both parts of the legend visible with a plug inserted.

- Give the module name a line of its own. Centre it in white uppercase DIN Condensed Bold between or below the rail screws. Leave clear black space before the first control labels. Omit taglines on active MODUL.ARCORE modules. All three Doseur titles share a baseline 6.55 mm from the top edge.
- Put the function where it remains visible with a plug inserted. Give repeated rows one set of column headings and large channel numbers. Label toggle positions by lever action. Pair related controls with an icon when they share one function.
- Make outputs easy to find in a patch. Doseur follows Toil’s Gargler with black lettering inside a gold tab above the jack. Two gold rings surround the nut. Check the lettering after plotting, especially the diagonal in **N** and the openings in **P**, **O** and **R**.
- Give each module one illustration that explains its layout. Doseur draws a bottle around each stereo pair, with the toggle as its stopper. Six lines flow towards the outputs. The original [A2 scales](mixers/docs/panels/A2/B-MIX-A2-rack.png) return as ticks on the level knobs, centre pointers on CV and a hatched arc on Send.
- Borrow the flowing lines from the blanks and Toil’s ChordSeq. On CV, run a band between the jack pairs and leave room for **L** and **R** under each knob. On Send, carry a narrower band across the three columns. Break the vertical lines where the wave passes. Keep the labels, LED windows and logo on clear black.
- Aim for slightly more open space than the [illustrated NLC fronts](NLC/PANEL-ARTWORK.md). On Doseur, use 0.20–0.23 mm lines for hatching and waves, 0.24–0.26 mm for scales and rings and 0.29 mm for the outer bottle contour. Space the wave lines 0.46–0.49 mm apart, centre to centre.
- Judge the assembled view next to its neighbours at rack scale. Check finger room with plugs installed. Compare the bare view for clipped lines and stray flecks. Print at actual size before cutting a new hole pattern.

## Artwork to hardware

Reserve one mounting hole on each rail for modules under 8 HP and two on each rail from 8 HP up. Lay out the title and logo around the [actual screw positions](PCB-DESIGN.md#panel-mounting). Doseur CV is 8 HP and takes four screws.

The illustrated fronts use 1.6 mm two-layer FR-4, black mask, exposed ENIG and white silkscreen. Preview colours are `#101112`, `#f2c168` and `#f7f5eb`. The amount of copper relief visible through the black depends on the finish.

Start the artwork 0.60 mm inside the edge and 0.55 mm outside the drilled openings. Extend copper about 0.11 mm beyond exposed gold, then check the repaired geometry. Keep at least 0.50 mm copper clearance to holes and edges. These generators check 0.153 mm copper features, 0.15 mm mask and silk features and 0.15 mm silk-to-mask spacing.

Compare each opening with its actual PCB footprint, including paired LED centres and slot orientation. Run KiCad DRC, read the exported outline and drills back against the fixed rail grid, then check the front layers against the vector drawing. See the [Doseur fabrication and fit notes](mixers/docs/panels/PREPARATION.md) for a worked example.
