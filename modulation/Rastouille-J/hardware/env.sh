set -eu
K=${K:-/Applications/KiCad/KiCad.app/Contents/MacOS}
export PATH="$K:$PATH"
export KP=${KP:-"$K/../Frameworks/Python.framework/Versions/Current/bin/python3"}
export FP=${FP:-"$K/../SharedSupport/footprints"}
export KICAD10_FOOTPRINT_DIR="$FP"
export PY=${PY:-python3}
mkdir -p tmp/pdfs host-68R review ../JLCPCB_UPLOAD
E=Rastouille-J/Rastouille-J
P=Rastouille-J-Face/Rastouille-J-Face
C=host-68R/Rastouille-Core/Rastouille-Core
