#!/bin/sh
# Generate the five Pico 2 images together, in a new directory.
set -eu
: "${1:?Provide a new, unused output directory}"
: "${PICO_SDK_PATH:?Provide an absolute path to the Pico SDK}"
mkdir "$1"
out=$(cd "$1" && pwd)
cd "$(dirname "$0")/../hardware"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
build() {
    name=$1
    source_dir=$2
    shift 2
    dir="$work/$name"
    cmake -G Ninja -S "$source_dir" -B "$dir" -DRASTOUILLE_ECO=ON -DCMAKE_BUILD_TYPE=Release "$@"
    cmake --build "$dir" --parallel 6
    arm-none-eabi-size "$dir"/*.elf
    arm-none-eabi-nm -n "$dir"/*.elf > "$dir/map.txt"
    python3 - "$dir/map.txt" <<'PY'
import sys
symbols = {}
for line in open(sys.argv[1]):
    fields = line.split()
    if len(fields) == 3:
        symbols[fields[-1]] = int(fields[0], 16)
flash = symbols['__flash_binary_end'] - 0x10000000
ram = symbols['__HeapLimit'] - symbols['__end__'] - symbols['HeapSize']
if not (0 < flash < 0x1f8000 and ram > 128*1024):
    sys.exit(f"Review storage or RAM limits, flash={flash}, free RAM={ram}")
print(f"Flash end +{flash} bytes, static RAM headroom {ram} bytes")
PY
    cp "$dir"/*-S7.8.uf2 "$out/Rastouille-S7.8-$name.uf2"
}
build diagnostic bench
build performance performance -DMETER=OFF
build env10 performance -DMETER=OFF -DRASTOUILLE_ENV10=ON
build meter performance -DMETER=ON
build J1-looper ../../rastouille-j/hardware/looper
