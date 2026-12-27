# Bongo Fury A0 circuit and assembly review

The three Twin-T voices retain the NLC build guide values and connections in [the saved source](reference/bongo-fury-build-and-bom.pdf). ENV increases clockwise, frequency-pot pin 3 is +12V and pin 1 is ground, and unpatched TRIG normals are grounded. The third voice deliberately leaves D304/D305 unpopulated, as the NLC V3 option describes.

The 2026-12-22 correction places all six Alpha bracket slots at +/-4.80 mm from the shaft (9.60 mm centre spacing) and reroutes the board. D304/D305 now use a dedicated no-paste footprint: copper and mask remain for a deliberate later hand-fitted option, but the stencil has no openings there. Front red-stripe text aligns with J1 pins 1/2; the rear label explicitly names those pins. Current J1 pin 1 is at panel (25.23, 16.87) mm.

The three output 1k resistors use UNI-ROYAL 1206W4F1001T5E, 1206, 0.25 W (C4410), with revised footprints and routing; see the [1206 revision](../../OUTPUT-RESISTORS-1206.md). The rear SMT BOM locks ST TL072CDT, C0G 10n trigger-edge coupling capacitors, 50 V X7R bypass capacitors, 25 V X5R bulk capacitors and the listed diode MPNs. Kingbright L-53HD red LEDs are hand-fitted nonlinear elements; their forward characteristic affects the voices, so audition and qualify the locked part. Do not mix the BZT52B5V1 clipping Zeners with the 1N4148W signal diodes: both are SOD-123.

Shared validation/export now supplies control-map.csv, front and rear assembly drawings, a refreshed full BOM and bottom-only JLCPCB BOM/CPL. The standalone export script delegates to the shared guarded exporter. The PCB/panel pair is our own mechanical design, not a drop-in panel for an NLC PCB.

Before a batch: dry-fit the six pots and nine jacks with nominal 1 mm insulating spacers, check the nominal 0.9 mm lead protrusion, panel seating and rack clearance. Fit controls using the panel as a jig, after reflow and board cleaning. Current-limited bring-up must check both protected rails, trigger and CV normals, ENV/FREQ sense, individual voice range and decay, output loading and the unclamped third voice. No board has been physically fitted or bench-qualified.
