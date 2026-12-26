. ./env.sh
"$KP" board.py
kicad-cli pcb drc "$E.kicad_pcb" --schematic-parity --refill-zones --save-board --severity-all --exit-code-violations -o review/J-drc.txt 2>tmp/drc.log
