#!/bin/sh
# Regeneration replaces the layout. Use a copy when preserving manual changes.
set -eu
cd "$(dirname "$0")"
k=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
kp=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export FP=${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}
export T=${NOCTURNE_BUILD:-$(mktemp -d)}
c++ -O3 -std=c++17 route.cpp -o "$T/route"
"$kp" layout.py blank
"$T/route" 3 65 "$T/Nocturne.final" 39.3 < "$T/Nocturne.pads"
"$kp" layout.py reuse
"$k" pcb drc --refill-zones --save-board --schematic-parity --severity-all --exit-code-violations -o checks/Nocturne.drc Nocturne/Nocturne.kicad_pcb
