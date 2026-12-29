# Fracas · earlier effects study for BAMBAM

[Play the current 64 HP BAMBAM](../../prototypes/bambam-widths.html). Both processors are part of that instrument. The separate front and ribbon below belong to the earlier bench design.

[Play Core + Fracas](../../prototypes/bambam-fracas.html#sag-bite) · [Edit both processors](../../prototypes/bambam-plus.html#twin-bus) · [Explore the signal path](../../prototypes/bambam-signal-flow.html)

Press **Loop** on demo 33. Use the three-way switch under the SAG and Time knobs to move SAG from before Fold to after Fold, then to the Bite boost alone. [Demo 32](../../prototypes/bambam-fracas.html#sag-chain) puts both returns in the mix. The [SAG guide](../bambam/docs/SAG.md) covers the different settings.

The proposed rear ribbon brings the punch, bass and texture from [BAMBAM Core](../bambam/README.md). Each front input replaces one feed. Send each layer to Fold, Grind or both. The two returns have separate levels. The [circuit guide](../bambam/docs/CIRCUITS.md) compares Classic with Fonderie and Split Grind.

The [panel study](../bambam/panels/README.md) includes the 28 HP front and earlier 24 HP layout. The [A0.1 KiCad project](hardware/A0/Fracas.kicad_pro) covers the analog bench circuit. It predates the 28 HP controls and three-way SAG. Both projects share the [generator and connector tables](../../shared/bambam/A0/README.md) and [bench checks](../../shared/bambam/A0/BENCH.md).

## Can Fracas be narrower?

[Play the 64 HP Matrix](../../prototypes/bambam-widths.html?layout=matrix) · [Paper test](../bambam/panels/output/pdf/BAMBAM-Matrix.pdf)

The 64 HP Matrix has the voices, Fold and Grind on one panel. White labels apply to Classic. Gold after a slash applies to Fonderie or Split. The Band position applies SAG to Focus or Bite alone. Two new CV inputs address SAG amount and time across both effects. Front audio jacks and the five existing CV inputs stay in place on the instrument, with new spacing for the seven CV inputs.

[Compare three layouts](../../prototypes/fracas-widths.html) · [Print the six A4 fit sheets](panels/output/pdf/Fracas-widths.pdf) · [View the drawings together](panels/output/Fracas-widths.png)

[Try the 64 HP pair](../../prototypes/bambam-widths.html?layout=blocks&fx=22) · [Compare the three voice layouts](../../prototypes/bambam-widths.html?layout=compare)

Bite and Teeth use the same caps as Heat and Tone. The staggered Matrix uses 10 mm caps and the original grid and standalone width studies use 11 mm. Classic keeps those caps for Bias and Res. The only 8 mm Fracas pots are the six sends on the 18 HP study.

Choose **Pair sends by voice** on the comparison page to put Fold and Grind side by side for A, B and C on the 22 and 18 HP panels. The F and G keys below each pair keep separate routing and gain settings. The 24 and 28 HP panels retain separate banks around SAG. Pages 5 and 6 show the paired sends at full size.

The new 24, 22 and 18 HP proposals keep the two SAG pots, three switches, six independent sends and all ten jacks. The silent comparison moves the same controls on every panel. The playable pair above still uses the original 28 HP and earlier 24 HP fronts.

| Front | With Scope / Compact | Minimum cap gap | What to try |
|---|---|---|---|
| 24 HP | 78 / 64 HP | 6.50 mm | Keep the centre switches and one patch row. Pull a plug from between two others with only 2 mm between heads. |
| 22 HP | 76 / 62 HP | 8.00 mm | Start here. The top strip makes room for 13 mm SAG and Time caps. Try hitting the route keys over a full row of CV cables. |
| 18 HP | 72 / 58 HP | 7.19 mm | Check the 8 mm sends and the central switches. The closest switch edges are 3.10 mm apart. |
| 28 HP | 82 / 68 HP | 9.00 mm | Use the current front as a reference for grip and reach. |

Print at 100% and check the 50 mm bars. Gaps assume 10 mm plugs and 8.5 mm switch envelopes. The two-row layouts use sideways jacks with all five lower jacks facing the same way. The preliminary fit check uses a centred 110 mm window, Alpha single, PJ301M12 and DW9 footprint bounds and provisional 9 mm square key bodies. Check actual parts, wiring, grip, dual legends and rail clearance before committing to a width.

To reproduce the drawings from the repository root, run `node percussion/modules/fracas/panels/check.cjs` with Chrome and playwright-core, then `python3 percussion/modules/fracas/panels/fit.py` with Pillow, ReportLab and pypdf.
