# Drawing and checking a MODUL.ARCORE panel

Start with the [panel style and logo master](PANEL-STYLE.md) and the [rack mounting rules](PCB-DESIGN.md#panel-mounting). This guide shows how existing panels translate those rules into artwork and how to check the result. Dimensions are in millimetres, viewed from the front with the origin at the upper left.

## Start with the hardware

Reserve space for the [PCB design ID and revision](PCB-DESIGN.md#pcb-design-id-and-revision) on the faceplate itself. Check it on the final plot with the mounting hardware in place.

Use the same control coordinates for the PCB, holes, assembled preview and print template. The [Doseur control map](mixers/shared/circuits/Panel-map.csv) records the function and circuit reference at each position. The [Razors map](NLC/modules/razors/control-map.csv) also gives the hole size and rotation.

**Count the rack screws by nominal HP.** Below 8 HP use one per rail. From 8 HP up use two per rail. The [module generator](NLC/scripts/panel.py) uses Ø3.4 round holes on 1–2 HP and horizontal 5 × 3.25 slots on wider panels. Check the exported drills against the fixed rail grid. Overlay the screw heads and washers on the artwork and leave room for a tool beside the logo.

Control openings depend on the fitted part. These examples come from the [Hypster design](NLC/modules/hypster/design.json) and the [Doseur generator](mixers/shared/tools/panel_lines.py).

| Panel | Pot | Jack | Toggle | LED opening |
| --- | ---: | ---: | ---: | ---: |
| Hypster | Ø7.5 | Ø6.4 | Ø6.5 | Ø5.2 |
| Doseur | Ø7.2 | Ø6.4 | Ø5.2 | Ø2.5 |

Check the [selected hardware](hardware/README.md), nut and washer sizes, shaft height and PCB spacing before copying a hole pattern. For a replacement panel, measure the original centres and apertures. For a moving control, draw its full travel. [Rastouille J](modulation/modules/rastouille-j/hardware/README.md#mechanical-stack) has a Ø41 routed opening, four separate stick fixings and a grip that can extend beyond the panel at full tilt. Try the [J1 fit sheet](modulation/modules/rastouille-j/hardware/review/Rastouille-J-build.pdf) between two patched modules.

## Playing, patching and recall

Design every module so a player can patch it and play a whole set without opening a preset browser. Before laying out pages, give each control one owner. A setting reached with an encoder can belong to the player's setup or to the sound.

| What the player changes | Examples | What sound recall and Init do |
|---|---|---|
| Physical panel and patch | Pots, faders, maintained switches, plugged cables and incoming signals | Read the panel and keep the connections. A moved control acts immediately. Never restore a hidden value behind a fixed control. |
| Player configuration | Assignable jack destinations, signed depths, macro assignments and favourite encoder layouts | Leave these alone. Remember explicit edits across power cycles. Give each group its own deliberate reset. Never save a sampled voltage as configuration. |
| Digital sound | Wave banks, synthesis parameters, contour shapes and internal processing | Recall or initialise only the selected sound or block. Leave unrelated layers and their settings alone. |

### Assignable inputs

- Give each jack a useful default and print it beside the jack number. Reserve the shifted action for reassignment. Make the everyday adjustment, usually signed depth, available on the first row.
- Show the actual destination, polarity and signal even when a jack is reassigned. Give a direct way to restore one printed destination while keeping the amount and cable. Only an explicit setup reset should restore all assignments and depths.
- A jack keeps its job across a sound change. For example, a Rastouille cable controlling Forge Drive keeps controlling Drive. An internal LFO in a sound must not silently take over a physical input. Keep internal routing simple and leave the external jacks available.

### Sound libraries and performance

Prefer a few playable starting points per independent block. For example, changing BAMBAM's C material should leave the punch, bass and groove intact. Author these on a neutral starting sound. Protect live tuning, timing, level and routing when loading a timbre. Distinguish pitch bend from transposing the instrument. Keep personal sounds as self-contained, versioned digital settings with a clear scope.

Where recall is offered, let the player browse without changing audio, audition, commit at an appropriate musical boundary and return to the previous sound. Provide an immediate option for a sustained gate or an absent clock. Keep saving deliberate. Use existing keys and encoders. When a block is silent, show the one or two relevant actions, such as raising C Level or opening Wet and a return.

The browser can offer complete listening examples with simulated positions, modulation and sequences. Label that action explicitly. Keep detailed reproduction recipes there. A large demonstration library need not become a hardware program list.

### Shared four-encoder convention

Shift plus the first page key opens Recall. That is Shift + Travel on BAMBAM 64 HP and Shift + Voice on Forge. Use this convention where the existing controls allow it. Turn 1 for scope and 2 for sound. Hold 2 while playing to audition, release to restore or press to commit. Turn and press 3 to choose immediate or trigger timing and review protections. Press 4 to cancel a cue or compare with the previous state. Turn 4 for the local destination, hold and press again to save. A load should be reversible without rewinding a live performance.

Keep the gesture that makes a sound distinctive inside the synthesis block where possible. For example, Forge's Fall drives four destinations from one internal LFO. This leaves every jack available. Distinguish the base value protected at recall from the movement a player can apply to it. Keep detailed reproduction instructions, including any external modulation still needed, in the companion patch book.

### How to check it

Try the same digital sound on several panels, including muted layers and fully dry effects. Check for sudden level changes and for useful hints when a path is inaudible. Patch a moving voltage, set a negative depth, reassign another jack, then recall a sound, initialise and power-cycle. Verify each assignment and depth, the live cable response and the independent reset. Test a saved custom macro layout too.

When comparing starter banks, exclude the starters themselves from every baseline. Compare against one good starting sound, count active settings separately and report repeated non-default settings separately from untouched defaults. Confirm the results by listening with different panel positions.

### Lessons from BAMBAM and Forge

The January 2027 study of the banks at `193f7fb3` compared 204 BAMBAM and 180 Forge examples. After excluding all eight candidate starters from each test set, the median number of different stored fields was the same with one starter and with the nearest of eight. BAMBAM needed 14 and Forge needed 8. The comparison counted even inactive fields. Judging audible similarity requires a listening test. On Forge, 134 examples shared the default Motion settings and the other 46 each had a distinct configuration. A common default alone gives little evidence for reusable presets.

The follow-up compared the current Init with independent blocks on the same 196 and 172 targets. With protected fields and likely inactive controls excluded, both strategies gave medians of nine BAMBAM edits and five Forge edits. The number needing four or fewer changes rose from 35 to 37 and 68 to 75 respectively. These estimates omit controls such as detune on a single voice or settings on an unused envelope. They use target panel settings and cannot predict every live CV or tail. A useful test for a new block is whether the player can change one musical part without disrupting the rest of the patch.

For exact reproduction, keep three separate lists in the companion guide. Record digital settings, physical positions and the performance inputs that make the patch work. For instance, Forge's Power Cut uses one two-bar ramp at four signed depths. One internal LFO can supply that movement in the simulator, but using the four assignable inputs for it would displace four live cables. Check where each signal comes from and how many destinations it needs before allocating jacks.

## Lettering and control marks

Place the title, [bottom mark](PANEL-STYLE.md#bottom-mark) and functional legends before drawing the illustration. Use DIN Condensed Bold capitals. New active modules omit taglines. On a narrow face, a two-line title can preserve legibility, as on [Valmorification](NLC/modules/valmorification/preview/panel-assembled.png).

The [lettering function](tools/boardkit/artwork.py) converts glyphs to polygons. Its `size` sets the font size, `width` fits the line horizontally and `gap` reserves space between character outlines. Set `DIN_DIR` if the fonts are outside the macOS supplemental fonts folder. Inspect the spaces around full stops and the openings inside letters after plotting.

These [NLC control marks](NLC/scripts/panel.py) are starting points. Check them against the actual caps, nuts and inserted plugs.

| Feature | Example geometry |
| --- | --- |
| Pot scale | Ten gold ticks at 30° intervals over 270°, each 0.24 wide. The ticks run from radius 7.00 to 7.70 for a Ø12.5 knob and 5.65 to 6.35 for a Ø10 knob. |
| Pot legend | Font size 2.1 with the baseline 8.3 above centre. The 4 HP examples use size 1.9 with the baseline 7.8 above centre. The usual gap between outlines is 0.18. |
| Toggle | A 4 mm bar on each side, 5 mm from centre. Place the legends beside the corresponding lever positions. |
| LED | The usual ring is 0.26 wide with its centreline 0.65 outside the hole. Divide & Conquer uses 0.20 wide rings around paired LEDs. |
| Output | A 0.26 wide gold square, typically 9.8 across its centreline or 8.4 on 4 HP. Open the frame around the whole label. |

Use one output convention across a panel. [Doseur](mixers/docs/panels/Assembled.png) uses black labels in gold tabs with double rings. The [Rastouille study](modulation/modules/rastouille/README.md#panel-drawing) places jack legends below the nuts to clear the row above. Test both readability and finger access with the neighbouring jacks patched.

## Leave space for the illustration

Keep important information visible on black mask even when covered copper relief disappears in the light. The [Blanks hatch](blanks/jlcpcb_fab.py) shades broad areas with 0.22 wide gold stripes on a 0.64 pitch. In the [illustrated NLC family](NLC/PANEL-ARTWORK.md), the front shapes interrupt the lines behind them.

The [NLC illustration generator](NLC/scripts/panel_illustrations.py) clips decorative lines to the remaining space. These clearances apply to the drawing only. Check mechanical access separately.

| Around | Space reserved in the NLC drawing |
| --- | --- |
| Knob | Knob radius plus 0.75 |
| Jack or toggle | Radius 4.7 from the centre |
| LED | Hole radius plus 0.8 |
| Output frame | The complete square, including the interior |
| Legend | 0.65 around the whole label, including the spaces between letters |
| Gold ticks, rings and outlines | 0.38 beyond the mark |

Clip the line centres before adding stroke width so the ends stay round. The NLC generator removes decorative fragments smaller than 0.25 mm². Recheck clearances after widening or repairing polygons.

## Check the finished panel

1. **Compare bare and assembled views.** Look for clipped lines, covered legends, ambiguous switch positions and crowded output labels. [Bare Doseur](mixers/docs/panels/Bare.png) and [assembled Doseur](mixers/docs/panels/Assembled.png) show the same layout.
2. **Print at 100%.** Measure a known dimension first. The J1 sheet includes a 50 mm ruler. Put knobs, washers and plugs on the print. Try turning the most crowded knob without disturbing its neighbours.
3. **Check the exported files.** Run native KiCad DRC. Reopen the Gerber and drill ZIP, compare the outline and holes with the control map and check that every decorative mask opening has copper underneath. Check [feature sizes and edge clearance](PANEL-STYLE.md#artwork-to-hardware) on the final layers.
4. **Read the plotted text.** Inspect multi-digit labels and the full `MODUL.ARCORE` mark. Count twelve separate characters including the full stop and six open counters. Measure at least 0.20 mm between adjacent glyphs. Check the three dots and the open terminal of the trace. The [Doseur checks](mixers/shared/tools/panel_fab.py) also read the cutouts in output labels. The [reversible blank checks](blanks/verify.py) account for mirrored rear artwork.
5. **Dry-fit the assembly.** Fit the actual parts and PCB stack to threaded rails. Check control travel, finger clearance, cable routing and case depth. Record which parts were fitted and which checks remain open.

### Reproduce the rail checks

From the repository root, use the [panel Python environment](NLC/BUILD.md) with `kicad-cli` on PATH. The first command exports temporary 1–9 HP test panels and rejects a case with both holes on the top rail. The audit reads the ten existing NLC panel plots and writes a temporary report.

```sh
python3 NLC/scripts/test_panel_rails.py
report=$(mktemp)
python3 NLC/scripts/audit_panel_rails.py "$report"
printf 'Rail report in %s\n' "$report"
```

For a particular design, follow its own export and verification steps in [NLC](NLC/BUILD.md), [Doseur](mixers/docs/panels/PREPARATION.md#rebuild-and-verify), [Rastouille J](modulation/modules/rastouille-j/hardware/README.md#rebuild-and-checks) or [Blanks](blanks/jlcpcb/README.md#verification-and-rebuilding).
