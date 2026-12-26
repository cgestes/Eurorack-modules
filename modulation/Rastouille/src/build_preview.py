"""Embed the portable voice engine in a standalone local HTML page."""
import base64
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).parent.resolve()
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
        (here.parent / output).write_text(source.replace('@WASM@', binary).replace('@SHAPES@',(here/'shape-names.js').read_text()))
    player=(here.parent / 'Rastouille.html').read_text()
    assert player.count('preset(7);')==1
    expander = here.parents[1] / 'Rastouille-X'
    if (expander / 'hardware').is_dir():
        player = player.replace('href="Rastouille-', 'href="../Rastouille/Rastouille-')
    else:
        expander = here.parent  # Standalone editable archive keeps the players together.
    (expander / 'Rastouille-X.html').write_text(player.replace('preset(7);','preset(10);'))
