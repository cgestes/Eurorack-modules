"""Embed the portable voice engine in a standalone local HTML page."""
import argparse
import base64
import re
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).parent.resolve()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--ui-only', action='store_true',
                    help='Reuse the current player engine when editing the browser interface.')
if parser.parse_args().ui_only:
    player = (here.parent / 'Rastouille.html').read_text()
    binary = re.search(r"atob\('(AGFzbQ[A-Za-z0-9+/=]+)'\)", player)[1]
else:
    with tempfile.TemporaryDirectory() as work:
        wasm = Path(work) / 'rastouille.wasm'
        subprocess.run([
            'clang++', '--target=wasm32', '-std=c++17', '-Os', '-ffreestanding',
            '-nostdlib', '-fno-exceptions', '-fno-rtti', 'browser.cpp',
            '-Wl,--no-entry,--export=__wasm_call_ctors,--export=init,--export=expansion,--export=setMod,--export=cancelKeys,--export=sample,--export=setControl,--export=pot,--export=patch,--export=encode,--export=project,--export=choose,--export=pitchControl,--export=routePage,--export=state,--export=elapsed,--export=render,--export-memory,--allow-undefined',
            '-o', str(wasm)
        ], cwd=here, check=True)
        binary = base64.b64encode(wasm.read_bytes()).decode()

for template, output in [('preview.in.html','Rastouille.html'),('modes.in.html','Rastouille-modes.html'),('shapes.in.html','Rastouille-shapes.html')]:
    source = (here / template).read_text()
    if template == 'preview.in.html':
        for ext in ('css', 'html', 'js'):
            source = source.replace(f'@fullscreen.{ext}@', (here / f'fullscreen.{ext}').read_text())
    (here.parent / output).write_text(source.replace('@WASM@', binary).replace('@SHAPES@',(here/'shape-names.js').read_text()))
player=(here.parent / 'Rastouille.html').read_text()
assert player.count('preset(7);')==1
# Rastouille.html is a link to the shared prototypes/ folder. The X page goes beside the real file.
(here.parent / 'Rastouille.html').resolve().with_name('Rastouille-X.html').write_text(player.replace('preset(7);','preset(10);'))
