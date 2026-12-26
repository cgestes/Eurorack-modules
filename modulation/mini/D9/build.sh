#!/bin/sh
# Generate a fresh D9 CAD study, with native ERC and unrouted placement checks.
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
python3 "$here/generate.py" "$dest"
cd "$dest"
mkdir work
for role in Panel Core; do
  project="Mini-D9-$role/Mini-D9-$role"
  "$cli" sch erc --severity-all --exit-code-violations -o "work/$role.erc" "$project.kicad_sch"
  "$cli" sch export netlist --format kicadxml -o "work/$role.xml" "$project.kicad_sch"
  "$kp" "$here/placement.py" "$role"
  # Preserve ALL open connections in the report. verify.py separately checks geometry and parity.
  "$cli" pcb drc --schematic-parity --format json -o "work/$role.json" "$project.kicad_pcb"
done
"$kp" "$here/face.py"
face=Mini-D9-Face/Mini-D9-Face.kicad_pcb
"$cli" pcb drc --format json --exit-code-violations -o work/Face.json "$face"
"$cli" pcb export svg --mode-single --layers F.Silkscreen,Edge.Cuts --page-size-mode 2 --black-and-white --exclude-drawing-sheet -o Face.svg "$face"
"$kp" "$here/verify.py"
