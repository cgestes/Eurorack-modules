"""Pack the J1 UF2 with its rebuild inputs, checks and controller."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S75 = ROOT / 'Rastouille/hardware'
STUDY = ROOT / 'Rastouille-J'
OUT = HERE / 'Rastouille-J1-looper.zip'


def bundle():
    files = {}

    def add(path, data=None):
        key = path.relative_to(ROOT).as_posix()
        files[key] = data if data is not None else path.read_bytes()

    for name in (
        'README.md', 'Rastouille-J1-looper.uf2', 'tests.txt', 'memory.txt', 'LCD.png',
        'main.cpp', 'test.cpp', 'web.cpp', 'lcd-preview.cpp', 'CMakeLists.txt',
        'host.sh', 'firmware.sh', 'web.sh', 'embed.py', 'bundle.py',
        'controls.h', 'display.h', 'gesture.h', 'slots.h',
    ):
        add(HERE / name)
    for name in ('patch.h', 'protocol.h', 'README.md'):
        add(S75 / 'bench' / name)
    for header in sorted((S75 / 'support/screen').glob('*.h')):
        add(header)
    for name in ('Rastouille-J.html', 'Rastouille-J.png', 'check.cjs',
                 'check-looper.cjs', 'check-realtime.cjs'):
        add(STUDY / name)
    add(HERE.parent / 'review/Rastouille-J-build.pdf')
    add(HERE.parent / 'README.md')
    files['START.txt'] = (
        'Rastouille J1 looper for Pico 2, S7.5 Core and Panel, J6 cap build.\n'
        'Read Rastouille-J/hardware/looper/README.md before using the experimental UF2.\n'
        'Check the 68 ohm Core R1 change and read Rastouille-J/hardware/review/Rastouille-J-build.pdf.\n'
        'The separate hardware and diagnostic projects linked in the notes are in the source tree.\n'
        'Only the looper UF2 is included here. Back up flash and verify the host first.\n'
        'For the offline browser controller open Rastouille-J/Rastouille-J.html.\n'
    ).encode()
    files['SHA256SUMS.txt'] = ''.join(
        f'{hashlib.sha256(data).hexdigest()}  {name}\n'
        for name, data in sorted(files.items())
    ).encode()
    with ZipFile(OUT, 'w', compression=ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr('Rastouille-J1/' + name, data)
    with ZipFile(OUT) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(files)
        for name, data in files.items():
            assert z.read('Rastouille-J1/' + name) == data
    print(f'{OUT.name}  {len(files)} files  {OUT.stat().st_size} bytes')


if __name__ == '__main__':
    bundle()
