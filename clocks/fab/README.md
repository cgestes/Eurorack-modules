# Fabrication export and review

[Four JLCPCB uploads and assembly CSVs](../production/README.md) · [Verification report](verification.json) · [Parts snapshot](stock-2026-12-26.csv)

From the repository root, `python3 clocks/fab/build.py` runs the source ERC, KiCad schematic parity, zone refill, PCB and panel DRC, component, via, drill and layout checks in a temporary copy. It compares those results to the saved layouts before exporting. It needs KiCad 10 and matching footprint libraries, Python 3, uv and pdfunite. The defaults use KiCad on macOS. KICAD_CLI, KICAD_PYTHON and KICAD10_FOOTPRINT_DIR override those paths.

For a quick integrity check without replots, run `cd clocks/fab && python3 -c 'from build import verify; verify()'`. Gerber creation dates change on full builds. Each published set has its own file hashes.

## What gets compared

- **Tapage M2** has a 115 × 110 mm breakaway panel. Both boards retain their native orientation, with Engine at X = 7 and Face at X = 58.5 mm. The tooling is separate from the circuits. The panel has 12 tabs with five 0.6 mm nonplated holes per board edge at each tab on 0.9 mm pitch. The middle tabs break on both sides. Copper pours keep their original setback across all break lines. The panel project restores the same design rules as the two source boards before refilling. The minimum tab-to-SMD-pad distance is 2.93 mm.
- **Nocturne N1** is exported as a single PCB. A temporary copy gives the plots, position file and drills a common bottom-left origin.
- **Electronics** get a native integer-coordinate comparison of all original pads, traces, vias, nets and zone boundaries with the export jobs. Each layout must have a current hash, approved clearance method, no offenders and at least 0.15 mm drilled-hole to SMD-pad clearance. Gerbonara reads the resulting output independently. The mask and paste flashes, outline, slot directions, plated and nonplated drills must match the native data. KLayout compares filled inner-plane geometry against each original fill, with a symmetric difference below 0.01 mm² per layer. Copper may not reach the 0.30 mm break-line exclusion. The area comparison permits tiny polygon rounding changes.
- **Faceplates** get independent checks for both rail positions, all holes and routed profiles, and minimum plated artwork, mask and silkscreen features. The two SVG proofs are reconstructed from the Gerber regions, Excellon holes and Tapage's actual display contour.

## Assembly evidence

The 26 December 2026 JLCPCB product-page snapshot covers the 21 distinct order codes. Check the linked product pages and cart quantities again before ordering. The two stock columns may overlap. No parts are reserved.

For polarized semiconductors and J103, [lands.json](lands.json) records the package identifier and numbered land centres from the public EasyEDA product library, retrieved by JLC part code using `https://easyeda.com/api/products/{code}/components?version=6.4.19.5`. For example, see the [74AHCT595](https://easyeda.com/api/products/C554707/components?version=6.4.19.5) and [Hirose FH12A](https://easyeda.com/api/products/C596811/components?version=6.4.19.5). The exporter fits rotations in quarter turns, with Y pointing up. J103 includes both anchor pads. The two-terminal nonpolar passives keep their native axis. The LED exception and all pad-1 positions are documented in the upload folder. Always check the actual vendor rotations and offsets.

These checks cover file integrity and geometric agreement. Complete the [Tapage](../modules/tapage/hardware/CHECKLIST.md) and [Nocturne](../modules/nocturne/hardware/CHECKLIST.md) open checks before ordering. No physical panel test, vendor quote, live placer approval or hardware qualification is implied.
