. ./env.sh
export KICAD10_3DMODEL_DIR=${KICAD10_3DMODEL_DIR:-"$K/../SharedSupport/3dmodels"}
kicad-cli pcb render --side bottom -w 1740 -h 960 --zoom 1.66 --quality high -o review/Board-rear.png "$E.kicad_pcb" >tmp/render.log 2>&1
kicad-cli pcb export step --force --user-origin 80x80mm --cut-vias-in-body -o tmp/Board.step "$E.kicad_pcb" >tmp/step.log 2>&1
kicad-cli pcb export step --force --user-origin 50x50mm --board-only -o tmp/Panel.step "$P.kicad_pcb" >>tmp/step.log 2>&1
