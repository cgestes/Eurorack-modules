. ./env.sh
# Validate existing native files without regenerating or rewriting the copper.
kicad-cli sch erc "$E.kicad_sch" --severity-all --exit-code-violations -o review/J-erc.txt 2> tmp/erc.log
kicad-cli sch export netlist --format kicadxml -o tmp/J.xml "$E.kicad_sch" 2>>tmp/erc.log
kicad-cli sch export pdf -o review/Schematic.pdf "$E.kicad_sch" 2>>tmp/erc.log
kicad-cli pcb drc "$E.kicad_pcb" --schematic-parity --refill-zones --severity-all --exit-code-violations -o review/J-drc.txt 2>tmp/drc.log
kicad-cli pcb drc "$P.kicad_pcb" --severity-all --exit-code-violations -o review/Face-drc.txt 2>>tmp/drc.log
sh host.sh
sh plots.sh
"$KP" audit_pcb.py
"$PY" audit.py
"$PY" sim.py >review/sim.txt
cat review/sim.txt
