#!/bin/sh
set -eu
cd "$(dirname "$0")"
k=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
mkdir -p ../output/pdf checks
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
"$k" fp upgrade --force -o "$scratch/Tapage.pretty" Tapage.pretty
for b in Engine Face;do
  "$k" sch erc --exit-code-violations -o "checks/$b.rpt" "$b/$b.kicad_sch"
  "$k" sch export netlist --format kicadxml -o "checks/$b.xml" "$b/$b.kicad_sch"
  "$k" sch export pdf --exclude-pdf-property-popups --exclude-pdf-hierarchical-links --no-background-color -o "$scratch/$b.pdf" "$b/$b.kicad_sch"
done
# Retain a project-relative source reference in the exported evidence.
python3 - <<'PORTABLE'
from pathlib import Path
import re
for name in ('Face','Engine'):
    path = Path('checks')/(name+'.xml')
    path.write_text(re.sub(r'<source>.*?</source>',f'<source>{name}/{name}.kicad_sch</source>',path.read_text(),count=1))
PORTABLE
python3 verify.py
pdfunite "$scratch/Engine.pdf" "$scratch/Face.pdf" ../output/pdf/Tapage-M2.pdf
