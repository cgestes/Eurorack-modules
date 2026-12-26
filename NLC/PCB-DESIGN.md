# NLC PCB design notes

**2026-12-22 correction:** all 50 Alpha bracket pairs now have 9.60 mm centres. Native CAD, drill/paste exports and bottom-side JLC assembly files pass the documented checks. These remain unbuilt A0 prototypes. See [manufacturing readiness and corrected factory files](MANUFACTURING-READINESS-2026-12-22.md).

These notes apply to the ten NLC-based modules in this directory. Follow the [shared PCB design guidelines](../PCB-DESIGN.md), including electrical reverse-polarity protection on both Eurorack supply rails, bypass placement and return-path review, and the prohibition on ordinary vias in SMD solder pads.

## Board and panel dimensions

Keep each module's original NLC HP width. All panels are 128.5 mm tall; the [collection index](README.md) lists individual widths and projects.

| Electronics boards | Height | Panel-relative Y envelope |
|---|---:|---|
| Beat Freqs, Bindubba, Divide & Conquer | 110 mm | 9.25–119.25 mm |
| Hypster, Triple Sloth, Bongo Fury, Let's Splosh, Choral Generator, Razors, Valmorification | 108.5 mm | 10.00–118.50 mm |

The 110 mm boards leave 1.25 mm at each end of a 112.5 mm rail opening. The [rhythm design review](RHYTHM-DESIGN-REVIEW.md) records the height corrections and Bindubba's NLC control spacing. Check the actual case and assembled hardware before treating fit as verified.

Inspect Divide & Conquer's `64`, `128` and `256` labels in the plotted panel and on a 1:1 print. Distinct glyphs and spacing are required after width fitting; geometry checks alone do not establish legibility.

## Departures from the design checklist

These boards were first laid out before the shared [design checklist](../DESIGN-CHECKLIST.md) was added on 2026-12-22. They differ from it in these ways:

| Checklist | NLC A0 boards | Reason |
|---|---|---|
| 0402 ordinary passives | 0805 ordinary passives; the 1 kΩ output series resistors use the shared 1206 exception | The layouts predate the checklist. Changing the size would mean placing and routing all ten boards again. |
| One panel and one order for all the boards of a module | The electronics board and front panel are separate orders | The electronics board is assembled by JLCPCB. The front panel is a bare board with a different finish: black mask and ENIG gold. |
| Basic or Preferred parts | 31 of the 70 factory-fitted part choices are Basic, 16 are Preferred and 23 are other Extended parts | The common resistors, capacitors and diodes were moved to Basic. The rest are mostly ICs, transistors and less common values. |
| References in one reading direction, each beside its part | All 1,392 references are printed. 98 of them are turned 90°, and 81 sit further away with a short line to their part. | These parts are too close together for an upright label beside each one. |

This covers the checklist's defaults and printed references only. Work through the rest of it before ordering.

## Collection checks

Run commands from this `NLC/` directory using the interpreters and sequence in [BUILD.md](BUILD.md).

- Run `scripts/check_mechanical_envelope.py` with KiCad Python after the final board save. It measures the native outline, pad and body envelope and records evidence tied to the board hash.
- Run `scripts/print_references.py check <slug>` with KiCad Python after the final board save. It confirms that every reference is printed at JLCPCB's 1.0 mm minimum height, is clear of pads and parts, and is either nearest its own part or joined to it by a line.
- Run `scripts/check_collection.py` to verify the collection's native reports, measured-board hashes, fabrication files and order archives.
- Keep each module's `.kicad_dru`, final layout measurements and export evidence together. The shared via guard and exporters enforce the method and clearance requirements described in the repository's PCB design guidelines.

The [initial design review](DESIGN-REVIEW.md), [review follow-up](REVIEW-FOLLOWUP.md) and [rhythm design review](RHYTHM-DESIGN-REVIEW.md) record the source comparisons, corrections and remaining prototype checks. CAD validation does not establish physical fit or measured hardware performance.
