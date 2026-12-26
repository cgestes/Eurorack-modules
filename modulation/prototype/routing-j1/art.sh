. ./env.sh
for side in F B; do
    kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet -l "$side.Cu,Edge.Cuts" --black-and-white -o "tmp/$side.svg" "$E.kicad_pcb" 2>> tmp/svg.log
done
