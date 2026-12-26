# 1k output resistor revision — 2026-12-23

**Use C4410 for the 77 applicable output resistors, and plan for it in future designs.**
The selected part is UNI-ROYAL **1206W4F1001T5E**, **1 kΩ, 1%, 1206, 0.25 W**.
The [current module order packages](output/jlcpcb/README.md) include revised
native footprints, routing, Gerbers and matching assembly BOM/CPL files.
Extract a module package before uploading its inner electronics Gerber ZIP.
These remain unbuilt A0 engineering prototypes.

## Why this part

A 1k series output resistor is a common Eurorack choice: for example,
[Doepfer documents 1k output resistance on the A-147-5](https://doepfer.de/a100_man/A147_5_pins.pdf).
The exact package and manufacturer are our purchasing decision, not a Eurorack
standard. [NLC's DIY guidance](https://www.nonlinearcircuits.com/diy) generally
uses 0805 parts. This deliberate 1206 exception provides the needed power
rating with a Basic-library part.

[JLCPCB C4410](https://jlcpcb.com/partdetail/C4410) was observed as **Basic**, with
1,532,087 in stock on 2026-12-23. The [saved catalogue receipt](validation/output-1206-2026-12-23/C4410-catalog.json)
records the actual API response; stock and assembly class must be rechecked
when placing an order. The earlier estimate is **$27.63 less loading fees**
across nine separate orders, before any unit-price difference. No new live
assembly quote or order was submitted for this revision.

The default is recorded in [the owner's checklist](../DESIGN-CHECKLIST.md) and
[shared PCB rules](../PCB-DESIGN.md#output-series-resistors). Reserve the 1206
footprint before routing. Select a higher rating where the fault or thermal
calculation requires it; this rule does not apply to every resistor.

## Power check

For a sustained short to ground, using a ±5% envelope around the nominal 12 V
rail and the low end of a 1% 1k resistor:

```
P = 12.6² / (1000 × 0.99) = 0.1604 W
```

This exceeds the 0.125 W rating of an ordinary Basic 0805. It is below the
selected 1206's 0.25 W rating. The [manufacturer datasheet, section 8](validation/output-1206-2026-12-23/C4410-datasheet.pdf)
permits full rated power through 70°C ambient and derates linearly to zero at
155°C. At an 85°C review envelope, allowable power is **0.2059 W**, still above
0.1604 W. The review envelope is not a measured enclosure temperature.

The calculation ignores beneficial driver/protection voltage drops. It covers
shorts to ground, not arbitrary opposite-rail or output-to-output faults.
Measure actual resistor, driver and board temperatures on the prototype.
Other resistor values, rails, loads and faults need their own calculation.

## Changed boards

| Module | 1k output footprints converted | Components moved |
|---|---:|---:|
| Bindubba | 21 | 19 |
| Bongo Fury | 3 | 0 |
| Choral Generator | 4 | 4 |
| Divide & Conquer | 14 | 27 |
| Hypster | 8 | 8 |
| Let's Splosh | 16 | 14 |
| Razors | 2 | 2 |
| Triple Sloth | 7 | 6 |
| Valmorification | 2 | 2 |
| **Total** | **77** | **82** |

Divide & Conquer also moves fourteen nearby ordinary resistors to make room.
Every other moved component is one of the selected output resistors. Reference
lists and before/after positions are in the [scope audit](validation/output-1206-2026-12-23/scope-audit.json).
All resistor values and captured pin-to-net connections are unchanged.
Beat Freqs retains its sixteen 2k2 outputs; Sloth retains four 4k7 outputs.
All ten front panels and Beat Freqs' PCB geometry are unchanged.

Bongo, Sloth, Splosh and Valmorification retained local routing edits. Bindubba,
Choral, Divide & Conquer, Hypster and Razors needed new general routing around
the revised placement. Reviewed bypass and critical routing constraints remain
in force. Choral's C105 ground return was shortened by 0.04 mm, and an unused
0.7883 mm tail of the fixed U34.5 clock-buffer escape was removed. Clearances
were corrected without changing the saved project or DRC rules.

## Checked deliverables

- All nine revised native boards pass ERC, DRC and schematic parity, with zero
  unconnected items. Native pad/value/footprint audits, bypass/critical-route
  checks, power-width checks, printed-reference checks and mechanical-envelope
  checks pass.
- Conservative via-hole-to-SMD-pad checks pass independently of ordinary DRC.
  The 17 shared via-rule tests and 10 manufacturing/placement/replay tests pass,
  including rejection of an old 0805 output footprint and a disconnected
  bypass-plane override.
- All nine complete saved sessions reproduce the final track/via copper exactly;
  the replayed boards pass native DRC with the delivered rules and libraries.
  Receipts are in [the revision evidence directory](validation/output-1206-2026-12-23/).
- The native-netlist/BOM check covers all **97 output paths**, including the
  **77 C4410 parts**, and checks the 85°C derating calculation. The native logic
  regression passes for all twenty local divider starting states.
- Electronics Gerbers, drills/paste, assembly PDFs and BOM/CPL files are rebuilt
  and independently checked. Power-geometry evidence, combined shopping lists,
  previews and the ten order packages are refreshed. Collection checks bind
  reports, exports and package contents to the final native boards.

CAD consistency and the simple power bound do not qualify physical fit, audio,
timing, current, crosstalk or fault temperatures. Use the existing prototype
bring-up and vendor placement-review procedure before a repeat batch.

## Reproduction

Follow [BUILD.md](BUILD.md) for the full native check/export sequence. From `NLC/`:

```
python3 validation/output-1206-2026-12-23/audit_revision.py
python3 scripts/check_rhythm_logic.py
python3 scripts/check_rhythm_output_ratings.py
python3 scripts/check_collection.py
```

Use KiCad's bundled Python for `scripts/test_manufacturing.py` and
`scripts/test_via_rules.py`. The dated `capture_session.py <slug>` in the evidence
directory records final routing and independently checks its replay; it also
preserves pad-zone overrides needed after fresh placement. It writes DSN/SES
and constraint metadata, so run it before the final collection/package check.
