. ./env.sh
for base in "$P" "$E"; do
    dest=tmp/plots/$(basename "$base")
    mkdir -p "$dest"
    kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts --subtract-soldermask -o "$dest/" "$base.kicad_pcb" 2>>tmp/plots.log
    kicad-cli pcb export drill --excellon-separate-th --excellon-oval-format route -o "$dest/" "$base.kicad_pcb" 2>>tmp/plots.log
done
