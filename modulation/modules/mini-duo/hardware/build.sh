#!/bin/sh
# Build the D9X.1 Duo and Mini X in a fresh directory.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
: "${1:?Pass a new directory outside the existing KiCad projects}"
mkdir "$1"
dest=$(cd "$1" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
cli=${KICAD_CLI:-"$app/MacOS/kicad-cli"}
kp=${KP:-"$app/Frameworks/Python.framework/Versions/Current/bin/python3"}
export FP=${KICAD10_FOOTPRINT_DIR:-"$app/SharedSupport/footprints"}
export KICAD10_FOOTPRINT_DIR="$FP"
python3 "$here/../check_panel.py"
python3 "$here/expander.py" "$dest"
cd "$dest"
mkdir work
"${CXX:-c++}" -std=c++17 -O3 "$here/route.cpp" -o work/route
for role in X Panel Core; do
  project="Mini-D9X-$role/Mini-D9X-$role"
  "$cli" sch erc --severity-all --exit-code-violations -o "work/$role.erc" "$project.kicad_sch"
  "$cli" sch export netlist --format kicadxml -o "work/$role.xml" "$project.kicad_sch"
  "$kp" "$here/placement.py" "$role"
  "$kp" "$here/routing.py" "$role"
  "$cli" pcb drc --schematic-parity --refill-zones --save-board --severity-all --exit-code-violations --format json -o "work/$role.json" "$project.kicad_pcb"
done
for role in XFace Face; do
  if [ "$role" = XFace ]; then
    "$kp" "$here/face.py" --sidecar
  else
    "$kp" "$here/face.py"
  fi
  face="Mini-D9X-$role/Mini-D9X-$role.kicad_pcb"
  "$cli" pcb drc --format json --exit-code-violations -o "work/$role.json" "$face"
  "$cli" pcb export svg --mode-single --layers F.Silkscreen,Edge.Cuts --page-size-mode 2 --black-and-white --exclude-drawing-sheet -o "$role.svg" "$face"
done
"$kp" "$here/verify.py"
# Plot the actual projects with the same net-class defaults that the editor uses.
mkdir work/plots
for role in X Core Panel; do
  "$cli" sch export svg -o work/plots "Mini-D9X-$role/Mini-D9X-$role.kicad_sch"
done
python3 "$here/plots.py"
