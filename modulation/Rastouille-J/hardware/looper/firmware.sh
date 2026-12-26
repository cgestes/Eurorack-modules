#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${PICO_SDK_PATH:?set PICO_SDK_PATH to the Raspberry Pi Pico SDK}"
cmake -S . -B build/pico -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/pico --parallel 4
arm-none-eabi-size -A build/pico/rastouille_j.elf >build/size.txt
arm-none-eabi-nm -n build/pico/rastouille_j.elf >build/symbols.txt
picotool info -a build/pico/rastouille_j.uf2 >build/uf2.txt
python3 - <<'PY'
from pathlib import Path
lines=Path('build/symbols.txt').read_text().splitlines()
sym={v[2]:int(v[0],16) for row in lines if len(v:=row.split())==3 and v[1] in 'RrAaBbTtDd'}
end=sym['__flash_binary_end']-0x10000000
assert end<4194304-13*40*4096
gap=sym['__HeapLimit']-sym['__end__']-sym['HeapSize']
assert gap>128*1024
summary=f'Flash image {end} bytes. First slot offset 0x1f8000.\nMain RAM gap after linker heap reservation {gap} bytes.\n'
print(summary)
Path('memory.txt').write_text(summary+Path('build/size.txt').read_text().split('.ARM.attributes')[0]+Path('build/uf2.txt').read_text().split('Metadata Block')[0].rstrip()+'\n')
PY
cp build/pico/rastouille_j.uf2 Rastouille-J1-looper.uf2
