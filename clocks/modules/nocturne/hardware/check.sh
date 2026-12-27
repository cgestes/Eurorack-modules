#!/bin/sh
set -eu
cd "$(dirname "$0")"
k=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
mkdir -p ../output/pdf checks
"$k" sch export netlist --format kicadxml -o checks/Nocturne.xml Nocturne/Nocturne.kicad_sch
python3 - <<'PY'
from pathlib import Path
import re
p=Path('checks/Nocturne.xml')
p.write_text(re.sub('<source>.*?</source>','<source>Nocturne/Nocturne.kicad_sch</source>',p.read_text(),count=1))
PY
"$k" sch export pdf --exclude-pdf-property-popups --exclude-pdf-hierarchical-links --no-background-color -o ../output/pdf/Nocturne-N1.pdf Nocturne/Nocturne.kicad_sch
"$k" sch erc --exit-code-violations -o checks/Nocturne.rpt Nocturne/Nocturne.kicad_sch
python3 verify.py
python3 operating_points.py
