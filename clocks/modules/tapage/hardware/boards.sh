#!/bin/sh
# Read saved boards without overwriting any hand edits.
set -eu
cd "$(dirname "$0")"
k=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
kp=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
for b in Engine Face;do
  pcb="$b/$b.kicad_pcb"
  "$k" pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations -o "checks/$b.drc" "$pcb"
  "$k" pcb export pdf --mode-multipage --no-property-popups --black-and-white -l F.Cu,In1.Cu,In2.Cu,B.Cu --common-layers Edge.Cuts -o "$t/$b.pdf" "$pcb"
done
"$k" pcb drc --severity-all --exit-code-violations -o checks/Panel.drc Panel/Panel.kicad_pcb
"$k" pcb export drill --excellon-separate-th --excellon-oval-format alternate -o "$t/" Panel/Panel.kicad_pcb
"$kp" board_check.py "$t"
uv run review.py "$t"
