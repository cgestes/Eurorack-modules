"""Export prototype manufacturing files only after all KiCad checks pass."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'scripts'))
from via_rules import require_clear
CLI=os.environ.get('KICAD_CLI','/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')

def run(*args):
    r=subprocess.run([CLI,*args],capture_output=True,text=True)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    print(r.stdout.strip())

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    require_clear(ROOT,'bongo-fury')
    for kind in ('erc','pcb-drc','panel-drc'):
        r=json.loads((ROOT/'validation'/f'{kind}.json').read_text())
        if kind=='erc':assert not any(s['violations'] for s in r['sheets'])
        else:assert not any(r[k] for k in ('violations','unconnected_items','schematic_parity'))
    result={}
    for name,file in [('electronics',ROOT/'electronics/bongo-fury.kicad_pcb'),('panel',ROOT/'panel/bongo-fury-panel.kicad_pcb')]:
        out=ROOT/'output/fabrication'/name;out.mkdir(parents=True,exist_ok=True)
        layers='F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts' if name=='electronics' else 'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
        run('pcb','export','gerbers','-l',layers,'-o',str(out)+os.sep,str(file))
        run('pcb','export','drill','--excellon-separate-th','--excellon-oval-format','alternate','--generate-map','--map-format','pdf','-o',str(out)+os.sep,str(file))
        zpath=out.parent/f'bongo-fury-{name}-A0-PROTOTYPE.zip'
        exts=('.gtl','.gbl','.gts','.gbs','.gtp','.gbp','.gto','.gbo','.gm1','.drl','.gbr') if name=='electronics' else ('.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gm1','.drl','.gbr')
        files=[p for p in out.iterdir() if p.suffix in exts]
        assert len(files)>=8
        with ZipFile(zpath,'w',ZIP_DEFLATED) as z:
            for f in sorted(files):z.write(f,f.name)
        with ZipFile(zpath) as z:assert z.testzip() is None
        result[name]={'board_sha256':digest(file),'zip_sha256':digest(zpath),'files':{f.name:digest(f) for f in files}}
    (ROOT/'validation/fabrication-files.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
