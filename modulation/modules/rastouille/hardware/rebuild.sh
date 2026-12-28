#!/bin/sh
# Regenerate in a new directory so an edited KiCad design can never be overwritten.
set -eu
cd "$(dirname "$0")"
: "${1:?Provide a new, unused output directory}"
mkdir "$1"
dest=$(cd "$1" && pwd)
export PYTHONPATH="$(cd ../../../../tools && pwd)${PYTHONPATH:+:$PYTHONPATH}"
app=/Applications/KiCad/KiCad.app/Contents
export KICAD_CLI=${KICAD_CLI:-"$app/MacOS/kicad-cli"}
export KP=${KP:-"$app/Frameworks/Python.framework/Versions/Current/bin/python3"}
export FP=${KICAD10_FOOTPRINT_DIR:-"$app/SharedSupport/footprints"}
export KICAD10_FOOTPRINT_DIR="$FP"
export T="$dest/work"
mkdir "$T"
cp projects.py layout.py route.cpp verify.py review_board.py check_layout.py faceplate.py viewer.in.html "$dest"
python3 generate.py "$dest"
cd "$dest"
python3 verify.py
"${CXX:-clang++}" -std=c++17 -O3 route.cpp -o "$T/route"
for k in Core Panel X;do
    w=80.38; if [ "$k" = X ];then w=19.42;fi
    project="Rastouille-$k/Rastouille-$k"
    "$KICAD_CLI" sch export netlist --format kicadxml -o "$T/$k.xml" "$project.kicad_sch"
    "$KP" layout.py "$k" blank
    "$T/route" 3 65 "$T/$k.final" "$w" < "$T/$k.pads"
    "$KP" layout.py "$k" reuse
    "$KICAD_CLI" pcb drc --refill-zones --save-board --schematic-parity --severity-all --exit-code-violations -o "$T/$k.drc" "$project.kicad_pcb"
done
"$KP" check_layout.py
"$KP" review_board.py
"$KP" faceplate.py
