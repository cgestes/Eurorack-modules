# B:MIX A2.0  ·  Stereo mixer and linked sends

These three editable schematic projects form one row of a modular stereo mixer. Each board gets its own rack supply. Open the `.kicad_pro` file for a module, then open its root schematic in the Schematic Editor. The first page indexes the child sheets. Use the hierarchy navigator to enter a sheet. Each project includes its own A2 symbol library, library table and embedded symbols. Keep the module folders intact.

| Module | Open in KiCad | Review PDF | Sheets | Parts per module |
|---|---|---|---:|---:|
| 10 HP stereo mixer | [B-MIX](B-MIX/B-MIX.kicad_pro) | [Mixer](B-MIX/B-MIX.pdf) | 14 | 480 |
| 14 HP stereo sends | [B-SEND](B-SEND/B-SEND.kicad_pro) | [Sends](B-SEND/B-SEND.pdf) | 10 | 242 |
| 8 HP control expander | [B-CV](B-CV/B-CV.kicad_pro) | [Balance and VCA](B-CV/B-CV.pdf) | 10 | 281 |

The counts include panel parts, passives and headers. Panel widths are targets. This revision covers circuit capture only. No PCB placement, routing or fabrication files are included.

## Start with one channel

On B-MIX sheet 2, the L jack feeds R through its normal until R is patched. Each side is AC coupled. A buffer and inverter supply opposite phases for the detector. The dual level pot feeds the negative phase to an [SSI2164](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) gain cell. Its inverting current-to-voltage stage restores the input polarity. Three quad VCAs cover all 12 audio paths. There is no master level pot.

The switch connects either maintained ON or momentary TEMP to ground. Releasing TEMP returns to OFF. The switch chooses a DC control signal for both gain cells. With B-CV disconnected, each command has a 100 kΩ pull-down. OFF overrides the commands and selects the local 5 V rail. The 10 kΩ, 19.6 kΩ and 220 nF network smooths the control.

The input indicator on sheet 8 senses the louder rectified input before level, VCA and mute. Two adjacent emitters share one window and one envelope. Green means ON or TEMP, red means OFF. Brightness follows signal amplitude in either state. There is no intentional light at silence. The passive detector has a threshold. Check low-level visibility, idle glow and colour matching.

The fixed main outputs have separate L and R indicators. One linear PHONES control operates a separate [SSI2162](https://www.soundsemiconductor.com/downloads/ssi2162datasheet.pdf) pair. The [OPA1688](https://www.ti.com/product/OPA1688) buffers drive the TRS jack through 33 Ω per side. Test only with dummy loads until DC, power transients, short behaviour and maximum level are measured. No limiter, output relay or turn-on blanking is included.

## Build up to 12 × 12 stereo

A row can be just B-MIX. B-CV and every B-SEND are optional. The full example uses two mixers, eight send modules and two controllers. Each row occupies 74 HP with its controller, or 66 HP without it. A through L are stereo destinations in addition to the main pair.

```text
1–6    B:CV → B:MIX → A B C → D E F → G H I → J K L
                ↓       ↓       ↓       ↓       ↓
7–12   B:CV → B:MIX → A B C → D E F → G H I → J K L
              MAIN     A–C     D–F     G–I     J–L
```

All four B-SEND boards in a row use the same schematic. The panel names A, B and C are local to each board. Read the complete mixes from the bottom. The upper main, phones and send outputs monitor just the upper row. Every new row adds its own six local terms at 1/8 gain and the incoming sum at nominal unity. The 100 Ω and 1 MΩ link terminations give a small additional attenuation per hop. The horizontal path contains only local, post-level, post-balance, post-mute audio.

| Cable | Source | Destination | Pins | Count in full example |
|---|---|---|---:|---:|
| Control | B-CV J13 | Adjacent B-MIX J16 | 26 | 2 |
| Row audio | B-MIX J17 or previous B-SEND J8 | Next B-SEND J7 | 24 | 8 |
| Main | Upper B-MIX J19 | Lower B-MIX J18 | 6 | 1 |
| Send sums | Upper B-SEND J10 | B-SEND J9 immediately below | 14 | 4 |

Use short, keyed, straight-through IDC cables with pin 1 marked. All even signal-header pins return to ground. The final pair on the control, main and send-sum headers is also ground. Leave unused inputs and final outputs open. Power off before changing the harness. Never join two driven outputs. The independent 10-pin power headers are B-MIX J20, B-SEND J11 and B-CV J14. Only B-CV leaves the negative supply pins unused. Confirm every rail and key orientation before applying power.

## B-CV behaviour

Each pot sets K from 0 to 5 V. The BAL input is nominally −5 to +5 V with a ground normal. The VCA input is nominally 0 to 5 V with a 5 V normal through 470 Ω. Centred balance and VCA at 5 V request nominal unity. Clockwise rotation or positive BAL attenuates the left side. The two-slope network gives a steeper fade near silence. Higher output command voltage means more attenuation. There are nine amplifier sections per row, one shared midpoint buffer and one parked section in 14 quad packages. All audio stays on B-MIX.

## Review before layout

- [Panel map](Panel-map.csv) matches each front-panel site to its component references. Coordinates are in millimetres from the upper left viewed from the front. Each two-emitter site marks the optical centre. Check the actual board side, pot orientation, jack pinout, switch throw and diffuser clearance in a physical mockup.
- [Connector pinout](Connector-pinout.csv) covers every rear signal and supply header on one of each module. Check cable clearance, including the two long IDC connectors on the mixer.
- [Parts review](Parts-review.csv) lists candidate parts. B-MIX SW1–SW6, J15 and U30 have no assigned footprint. Select the ON–OFF–(ON) switch and stereo socket, and verify the exact SSI2162 package drawing. All other footprints are provisional. A pad-number match alone cannot establish electrical orientation or mechanical fit.
- Use matched 0.1% resistor ratios in the summers and CV arithmetic. Check effective capacitance, cap dielectric and rail voltage ratings. Prototype one stereo channel, meter and control pair before duplicating them. Measure centre matching, open and muted gain, control bleed, release, clipping and noise. The arithmetic relies on real op-amp saturation and recovery.
- Verify rail draw and temperature, rack power sequencing, jack and cable fault protection, ground offsets, output stability and crosstalk. The control and rear ports have limited protection. Do not treat the nominal ranges as absolute maximum ratings. Check the full rack budget before powering multiple rows.

## Verification

KiCad 10.0.5 loaded and exported all 34 sheets. Default ERC returned zero errors and zero warnings for each module. The unedited reports in [Checks](Checks/) list the default ignored categories. No custom exclusions were added. [Results](Checks/results.txt) summarises the tests.

Run `python3 Checks/verify.py` from this folder to repeat ERC and the pin-level checks on temporary copies. Set `KICAD_CLI` if needed. Set `KICAD10_FOOTPRINT_DIR` to the installed footprints directory if it is outside the macOS default. The script compares the original reference designators, pin sets, values, footprints, panel map, supply connections and cable assignments. It follows the audio, meter, switch and control paths in fresh KiCad XML netlists. Intentional edits may require updating its baseline. The B-CV test solves ideal clipped stages with resistor values from the exported circuits at 3,360 output points before the cable resistors. It assumes ideal jack voltages and ignores offsets, current limits and component variation.

Run `python3 /path/to/Checks/linked.py` in a fresh scratch directory with ngspice on the path. It writes simulation inputs and readings there. The separate 12 × 12 model checks both rows, both sides, four crosspoint settings and 25 excitations per setting. It models series and load resistances plus ideal buffers and summers. Its 5,200 comparisons check routing and gain arithmetic. They do not predict physical noise, headroom, stability or headphone performance.
