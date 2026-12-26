"""Rebuild the bare WebAssembly display and inline it for offline file:// use."""
import os,subprocess,tempfile,base64,sys
from pathlib import Path
src=Path(__file__).resolve().parent
page=src.parent/'Tapage.html'
with tempfile.TemporaryDirectory() as d:
    wasm=Path(d)/'display.wasm'
    subprocess.run([os.environ.get('WASM_CXX','clang++'),'--target=wasm32','-std=c++17','-Os','-ffreestanding','-nostdlib','-fno-exceptions','-fno-rtti','-Wl,--no-entry,--export=view,--export=pixels,--export=render,--export-memory,--strip-all',str(src/'display.cpp'),'-o',str(wasm)],check=True)
    data=base64.b64encode(wasm.read_bytes()).decode('ascii')
html=page.read_text()
before,rest=html.split('/* LCD WASM */',1)
old,after=rest.split('/* END LCD WASM */',1)
if '--check' in sys.argv:
    assert old==repr(data),'Run python3 firmware/embed.py'
else:
    page.write_text(before+'/* LCD WASM */'+repr(data)+'/* END LCD WASM */'+after)
print(len(data),'base64 characters')
