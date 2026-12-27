#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
cxx=${CXX:-clang++}
"$cxx" -std=c++17 -O2 -Wall -fsanitize=address,undefined test.cpp -o build/test
build/test >tests.txt
cat tests.txt
"$cxx" -std=c++17 -Wall -fsanitize=address,undefined -I../../../rastouille/hardware/support/screen lcd-preview.cpp -o build/preview
build/preview >build/screen.rgb
"${PYTHON:-python3}" - <<'PY'
from PIL import Image
from pathlib import Path
pixels=Path("build/screen.rgb").read_bytes()
assert len(pixels)==320*172*3
image=Image.frombytes("RGB",(320,172),pixels)
image.save("LCD.png")
PY
