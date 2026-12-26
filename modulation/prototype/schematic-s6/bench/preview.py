"""Build the standalone S6.1 patch monitor from the Pico's scan and LCD code."""
import base64
from pathlib import Path
import subprocess
import tempfile

here=Path(__file__).parent.resolve()
support=here.parent/'support/screen'
with tempfile.TemporaryDirectory() as work:
    wasm=Path(work)/'preview.wasm'
    subprocess.run(['clang++','--target=wasm32','-std=c++17','-Os','-ffreestanding',
        '-fno-exceptions','-fno-rtti','-nostdlib','-I',str(support if support.is_dir() else here.parents[1]),
        'preview.cpp','-Wl,--no-entry,--export=reset,--export=connectJack,--export=advance,--export=state,--export=render,--export-memory',
        '-o',str(wasm)],cwd=here,check=True)
    source=(here/'preview.in.html').read_text()
    out=here.parent/'output/Rastouille-Patch.html'
    out.write_text(source.replace('@WASM@',base64.b64encode(wasm.read_bytes()).decode()))
    print(out)
