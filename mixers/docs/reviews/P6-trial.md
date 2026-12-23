# B:MIX P6 header trial against fixed P5

**Keep P5 at 6547b3a.** The swapped connectors clear the probe field. This Engine route worsens modeled pickup into the VCAs and bus. The route was rejected before panel generation. No P6 commit or order files.

## Geometry

I kept the P5 Face and all 20 rear probes. Viewed from the front, J704 now sits 4.77 mm from the left edge and J705 6.58 mm from the right, measured to each connector centre. J706 moved up 1.28 mm to 66.24 mm below the top. The next rows run into the U711 area. Only R761 and C711 moved among machine parts, each by 0.60 mm. The three left-column IDC pin-one triangles were shortened to clear stack solder joints.

With straight 1.27 mm pitch ribbons exiting to their respective edges, J704 and J705 no longer cross each other or the pads. Minimum clearances from these ideal ribbon strips to a probe edge are 14.28 and 11.86 mm. The main links would still need to leave over the left edge and fold toward their destinations. No installed cable or bend-radius test was performed.

| Engine | Track | Vias | GND vias | DRC / opens / parity | Hand |
|---|---:|---:|---:|---:|---:|
| Fixed P5 | 6.061 m | 646 | 291 | 0 / 0 / 0 | 10 |
| P6 trial | 6.879 m | 779 | 371 | 0 / 0 / 0 | 10 |

KiCad 10.0.5 passed ERC and zone-refill DRC with schematic parity on the trial Engine. All 72 mating pin positions and nets match. The P5 Face and stack pin map are unchanged. The trial uses a new Engine route from the three-signal-layer router with seed 84 plus ground stitching. This compares two complete routed Engines. It cannot isolate the effect of connector location or rule out a better route.

## Estimated capacitive pickup at 20 kHz

Worst pickup in dB per group. More negative is better. The reference review treats differences under 2 dB as inconclusive. The last column names the worst modeled path on the trial board.

| Group | Fixed P5 | P6 trial | P6 source → node |
|---|---:|---:|---|
| ±12 V to VCA input | -97.9 | -97.6 | +12A → Net-(U701D-IN) |
| Other channel or bus to VCA input | -104.4 | -90.5 | THRU5R → Net-(U704C-IN) |
| Opposite side of channel to VCA input | < −146 | -110.3 | THRU6L → Net-(U706D-IN) |
| Rails to current-to-voltage node | -86.8 | -86.7 | +5C → Net-(U301B-−) |
| Rails to input stage | -84.2 | -81.7 | +12A → Net-(U501A-−) |
| Rail to bus, six I/V paths | -82.4 | -84.8 | +12A → L |
| Rail to bus, six channels open | -79.8 | -74.7 | -12A → R |
| Rail to bus, all muted | -82.4 | -85.5 | -12A → L |
| Main bus U708A− and C− | -97.3 | -96.8 | /Channel_6/N_L → Net-(U708A-−) |
| Bus outputs U708B− and D− | -104.5 | -100.2 | Net-(C607-Pad2) → Net-(U708D-−) |
| Bus U708B+ and D+ excluding UP_REF | -87.3 | -83.1 | PK_L → Net-(U708B-+) |
| Rails to headphone feed | -139.3 | -139.3 | -12A → HPT_R |
| Other side to headphone feed | -88.9 | -88.9 | HPT_R → HPT_L |
| +5C to gain + at 66.7 kΩ | -48.2 | -45.6 | +5C → Net-(U302C-+) |
| +5C to gain + at 8.25 kΩ | -66.4 | -63.7 | +5C → Net-(U302C-+) |
| +5C to gain − | -94.5 | -95.0 | +5C → Net-(U302C-−) |
| +12A to gain + | -56.6 | -77.8 | +12A → Net-(U402D-+) |
| +12A to gain − | -74.7 | -93.1 | +12A → Net-(U202D-−) |
| Control to audio | -82.1 | -77.7 | CV6L → Net-(U401C-−) |
| Logic to audio, including RED_L/R | -78.6 | -89.2 | OK_R → Net-(U401C-−) |
| Additional check, UP_REF to B+ and D+ | -84.5 | -77.1 | UP_REF → Net-(U708B-+) |

The clearest regression is channel 5 right into channel 4 left. THRU5R to J705 pin 19 comes within 0.30 mm of U704 pin 10 on front copper near panel coordinates (17.6, 60.5) mm. Coupling there is 0.01187 pF. P5's worst other-channel path is POST3R into U706A at 0.00240 pF. The 13.9 dB difference corresponds to about 4.9 times the coupled voltage. With all six channels open, the worst signed supply sum on the right bus rises by 5.1 dB. The muted sum improves.

| Worst other-channel VCA paths | P5, POST3R → U706A | P6, THRU5R → U704C |
|---|---:|---:|
| 50 µm mesh, 2 mm margin | −104.4 dB | −90.5 dB |
| 35 µm mesh, 2 mm margin | −103.9 dB | −90.4 dB |
| 50 µm mesh, 4 mm margin | −104.8 dB | −90.8 dB |

## Method

The fixed scripts and classification netlist come from the gourami head-to-head review. I ran dump.py, h2h_batch.py and h2h_xtalk.py with the original field.py that distinguishes plus and minus inputs. All 70 cases per layout converged. The original comparison keys cl-main and cl-control held the trial Engine and the unchanged Face. All copper, pads, vias and filled zones were checked against the final trial after silkscreen edits. The [measurement data](P6-fields.json) use P5 and P6 names.

The rows follow table 3.1, including the signed supply sums. The B/D positive-input comparison lists UP_REF separately to show both the report convention and the additional pickup. RED_L and RED_R are included as logic. The VCA floor corresponds to the solver's 0.00002 pF reporting threshold with 20 kΩ. These are electrostatic estimates. They omit solder mask, component bodies, connector pins and ribbon coupling. No hardware was built or measured.

