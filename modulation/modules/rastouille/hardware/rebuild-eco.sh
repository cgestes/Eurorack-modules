#!/bin/sh
# Audit checked-in S7.7 + J1.1 in a fresh directory, or regenerate from source.
set -eu
: "${1:?Provide a new, unused output directory}"
mode=${2:---check}
case "$mode" in --check|--route) ;; *) echo "Use --check or --route" >&2; exit 2 ;; esac
mkdir "$1"
dest=$(cd "$1" && pwd)
cd "$(dirname "$0")"
host=$PWD
joystick=$(cd ../../rastouille-j/hardware && pwd)
export PYTHONPATH="$(cd ../../../../tools && pwd)${PYTHONPATH:+:$PYTHONPATH}"
app=/Applications/KiCad/KiCad.app/Contents
export KICAD_CLI=${KICAD_CLI:-"$app/MacOS/kicad-cli"}
export KP=${KP:-"$app/Frameworks/Python.framework/Versions/Current/bin/python3"}
export FP=${KICAD10_FOOTPRINT_DIR:-"$app/SharedSupport/footprints"}
export KICAD10_FOOTPRINT_DIR="$FP"
export RASTOUILLE_ECO=1 T="$dest/work"
mkdir "$T"
cp projects.py verify.py check_layout.py "$dest"
if [ "$mode" = --route ]; then
    python3 generate.py "$dest" --eco
    "$KP" "$joystick/set_board.py" "$dest/Rastouille-J"
    "${CXX:-clang++}" -std=c++17 -O3 route.cpp -o "$T/route"
else
    for k in Core Panel; do cp -R "Rastouille-Eco-$k" "$dest/Rastouille-$k"; done
    cp -R "$joystick/Rastouille-J-Set" "$dest/Rastouille-J"
fi
cd "$dest"
python3 verify.py
if [ "$mode" = --route ]; then
    for k in Core Panel; do
        p="Rastouille-$k/Rastouille-$k"
        "$KICAD_CLI" sch export netlist --format kicadxml -o "$T/$k.xml" "$p.kicad_sch"
        "$KP" "$host/layout.py" "$k" blank --eco
        "$T/route" 3 65 "$T/$k.final" 80.38 < "$T/$k.pads"
        "$KP" "$host/layout.py" "$k" reuse --eco
        "$KICAD_CLI" pcb drc --refill-zones --save-board --schematic-parity --severity-all --exit-code-violations -o "$T/$k.drc" "$p.kicad_pcb"
    done
fi
"$KP" check_layout.py
