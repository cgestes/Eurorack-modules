"""Build the standalone voltage and modulation listening test."""
import base64
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).parent
with tempfile.TemporaryDirectory() as work:
    wasm = Path(work) / 'ranges.wasm'
    subprocess.run([
        'clang++', '--target=wasm32', '-std=c++17', '-Os', '-ffreestanding',
        '-nostdlib', '-fno-exceptions', '-fno-rtti', 'ranges.cpp',
        '-Wl,--no-entry,--export=render,--export-memory', '-o', str(wasm)
    ], cwd=here, check=True)
    source = (here / 'ranges.in.html').read_text()
    source = source.replace('@WASM@', base64.b64encode(wasm.read_bytes()).decode())
    (here / 'Rastouille-ranges.html').write_text(source.replace('@SHAPES@', (here.parents[1] / 'src/shape-names.js').read_text()))
