# Rebuilding the six shared-generator A0 projects

The native CAD files are the deliverables and can be edited directly in KiCad 10. Generators overwrite them, including manual edits. Keep a copy before regeneration. Bongo Fury has its own existing [build instructions](bongo-fury/BUILD.md); the root generators do not rebuild it.

Review generated placement before routing and the final routed board against the [shared PCB design checks](PCB-DESIGN.md) before fabrication. In particular, verify bypass capacitors at the actual IC supply pins, their return loops and sensitive timing/clock routes. The generators and automated CAD checks do not complete this manual review.

On this Mac, use KiCad CLI at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` and KiCad Python at `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`. Panel/review tools use `.venv` with [requirements](bongo-fury/requirements.txt), Cairo and the system DIN Condensed/Alternate fonts. Set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` for Cairo here. No font installation is needed to open the existing polygon artwork.

For `hypster`, `triple-sloth`, `lets-splosh`, `choral-generator`, `razors` and `valmorification`, in order:

1. `python3 scripts/circuits.py <slug>` generates the schematic, project and `design.json`. Source definitions are in `scripts/circuits.py`; mechanical coordinates live with the controls in each definition.
2. Export a KiCad XML netlist: `kicad-cli sch export netlist --format kicadxml -o <slug>/electronics/<slug>.net <slug>/electronics/<slug>.kicad_sch`.
3. Use KiCad Python to run `scripts/pcb.py place <slug>`. This resets the board and exports DSN. It includes the source-derived control footprints and deterministic rear placement.
4. Route the DSN locally with Freerouting 2.6.0; the checked-in SES records this A0 run. Never import an old SES after changing placement or connectivity. The run used `java -Djava.awt.headless=true -jar <freerouting.jar> -de <input.dsn> -do <output.ses> -mp 30 -mt 2`.
5. Use KiCad Python for `scripts/pcb.py route <slug>`, then `scripts/pcb.py finalize <slug>`. Finishing sets minimum 0.20 mm pin escapes, moves edge tracks inside the copper margin, and applies the saved A0 routing vertex adjustments where present.
6. With the venv, run `scripts/panel.py <slug>`. This emits the panel project, bare/assembled previews and artwork geometry report.
7. `python3 scripts/artifacts.py check <slug>` runs ERC and both DRCs, refills zones, saves the board and checks schematic parity. Correct any reported errors. Where a fully routed pad has only an isolated fill island, a subsequent `pcb.py finalize` removes that pad's unnecessary zone contact; rerun the checks. No DRC exclusions are generated. Inspect any clearance correction in KiCad.
8. Use KiCad Python for `scripts/pcb.py verify <slug>`. Then `python3 scripts/artifacts.py export <slug>` produces Gerbers, Excellon drills/maps, assembly PDFs, schematic PDF, placement CSV and prototype ZIPs. Export refuses failing validation reports or artwork geometry.
9. Run `scripts/verify_plots.py <slug>` with the venv to independently re-read panel Gerbers and holes, including M3 fit on the fixed rail grid. `scripts/audit_panel_rails.py` also checks the exported mounting holes across all seven modules, including Bongo Fury. Finally `scripts/review.py` creates the shared offline HTML, PNG, BOMs and 1:1 fit drawings for all seven modules.

For artwork-only changes, run the panel generator, then `scripts/artifacts.py check_panel <slug>` and `scripts/artifacts.py export_panel <slug>`, followed by panel plot verification and review generation. This refreshes only the panel fabrication package and keeps the existing electronics package. Bongo Fury uses its own panel/preview/verification generators; the shared `check_panel` and `export_panel` commands support it. All seven front panels include an NLC credit beside the MODUL.ARCORE footer.

Native PCB/SCH files and reports are authoritative for the delivered A0. Router results require KiCad finishing and independent checks: router “0 violations” alone is not sufficient. The saved source BOM reviews explain deliberate electrical changes; bench verification remains outstanding.
