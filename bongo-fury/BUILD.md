# Build order

Run from the repository root. Preserve manual KiCad edits first: generation is destructive to generated outputs.

1. Create a Python 3.12 virtual environment and install `bongo-fury/requirements.txt`.
2. Run `python3 bongo-fury/scripts/build_schematic.py`. Export the schematic netlist using `kicad-cli sch export netlist --format kicadxml -o bongo-fury/electronics/bongo-fury.net bongo-fury/electronics/bongo-fury.kicad_sch`.
3. With KiCad's Python, run `bongo-fury/scripts/build_pcb.py`. This resets the board, applies the reviewed `layout-constraints.json` positions and fixed local bypass/return tracks, and writes the DSN. Run the placement DRC before routing.
4. Route locally with `java -Djava.awt.headless=true -jar /path/to/freerouting-2.6.0.jar -de bongo-fury/electronics/bongo-fury.dsn -do bongo-fury/electronics/bongo-fury.ses -mp 20 -mt 2`. The bundled SES is valid only for the bundled placement/connectivity.
5. With KiCad's Python, run `import_routes.py`, then `finalize_pcb.py`. Finalization enforces the project minimum track width, explicitly opens through-hole masks, adds both ground zones and places the power legend.
6. With the project venv Python, run `build_panel.py`. On macOS, set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` if Cairo needs it.
7. Export current reports using `kicad-cli sch erc --format json -o bongo-fury/validation/erc.json bongo-fury/electronics/bongo-fury.kicad_sch`; `kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json -o bongo-fury/validation/pcb-drc.json bongo-fury/electronics/bongo-fury.kicad_pcb`; and `kicad-cli pcb drc --format json -o bongo-fury/validation/panel-drc.json bongo-fury/panel/bongo-fury-panel.kicad_pcb`.
8. Correct DRC artefacts with root `scripts/cleanup_layout.py --native bongo-fury` and rerun the checks. Run root `scripts/check_layout.py bongo-fury`, then `verify_design.py --board`, with KiCad Python. These verify the fixed bypass/return copper, filled ground at return vias, control/panel alignment, power pinout, polarity-sensitive connections, DNP parts and through-hole mask openings.
9. Run `export_artifacts.py` with ordinary Python. It refuses to export if the reports contain violations. Then run `verify_design.py` with the project venv to re-read the panel Gerbers and drilling.
10. Export the schematic PDF with `kicad-cli sch export pdf -o bongo-fury/output/pdf/schematic.pdf bongo-fury/electronics/bongo-fury.kicad_sch`. Export the combined copper SVG with `kicad-cli pcb export svg -l F.Cu,B.Cu,Edge.Cuts --mode-single --fit-page-to-board --exclude-drawing-sheet -o bongo-fury/preview/pcb-copper.svg bongo-fury/electronics/bongo-fury.kicad_pcb`.
11. Run `build_preview.py` with the project venv. This refreshes the BOM, true-size PDF and standalone HTML, embedding the current verification reports. Reopen the HTML in a real browser, verify its two panel views and hole overlay, and inspect PDF renders before delivery.

The reports record checks of specific files. Re-run the relevant checks after any manual edit; stale green reports are not validation of a changed board.

The shared [layout revision workflow](../BUILD.md#revising-placement-safely) supports staged candidates and electronics-only exports for Bongo too. Keep project design rules when saving through standalone KiCad Python. The corrected native boards retain the original schematic and panel geometry.
