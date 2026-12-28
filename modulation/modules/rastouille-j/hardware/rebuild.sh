#!/bin/sh
# Regeneration overwrites generated KiCad files. Work in a clean source tree.
cd "$(dirname "$0")" || exit 1
. ./env.sh
export CQ=${CQ:-"$PY"}
"$PY" schematic_j.py
"$PY" face.py
kicad-cli sch export netlist --format kicadxml -o tmp/J.xml "$E.kicad_sch" 2>tmp/schematic.log
sh route.sh
sh check.sh
sh models.sh
"$CQ" assembly.py
sh art.sh
"$PY" art.py
"$PY" guide.py
"$PY" check_release.py
