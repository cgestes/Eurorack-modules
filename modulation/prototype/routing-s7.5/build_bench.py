"""Rebuild the offline timing experiment using the same nominal ngspice model as the tests."""
from pathlib import Path
import base64, json, os, subprocess, tempfile
from test_capture import spice
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as work:
    folder=Path(work)
    wasm=folder/'panel.wasm'
    subprocess.run([os.environ.get('CXX','clang++'),'--target=wasm32','-std=c++17','-Os',
         '-ffreestanding','-nostdlib','-fno-exceptions','-fno-rtti','-Isupport/screen','bench/preview.cpp',
         '-Wl,--no-entry,--export=reset,--export=step,--export=count,--export=render,--export-memory,--allow-undefined',
         '-o',str(wasm)],cwd=here,check=True)
    data=[]
    for mask in [15,48,192]:
        for low,high in [(0,3.3),(0,5),(0,9),(0,10),(-5,5)]:
            for src in [0,1000,2000]:
                adc=[]
                edges=spice(folder,mask,low,high,src,0,adc)
                assert len(adc)>=699
                data.append([edges,adc])
    html=(here/'bench/preview.in.html').read_text()
    html=html.replace('@BINARY@',base64.b64encode(wasm.read_bytes()).decode())
    html=html.replace('@DATA@',json.dumps(data,separators=(',',':')))
    (here/'review/Rastouille-capture.html').write_text(html)
