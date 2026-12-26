. ./env.sh
kicad-cli sch erc "$C.kicad_sch" --severity-all --exit-code-violations -o review/Core-erc.txt 2> tmp/host.log
kicad-cli sch export netlist "$C.kicad_sch" --format kicadxml -o tmp/Core.xml 2>>tmp/host.log
kicad-cli pcb drc "$C.kicad_pcb" --schematic-parity --refill-zones --severity-all --exit-code-violations -o review/Core-drc.txt 2>> tmp/host.log
