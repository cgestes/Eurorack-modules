"""Generate plots from the saved PCBs. Change only the plot origin in temporary copies."""
import hashlib, os, shutil, subprocess, sys
from pathlib import Path

here=Path(__file__).resolve().parent
clocks=here.parent
K=os.environ.get('KICAD_CLI','/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
KP=os.environ.get('KICAD_PYTHON','/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3')
jobs={'Tapage-M2':(115,110),'Nocturne-N1':(39.3,110),
      'Tapage-M2-Panel':(50.5,128.5),'Nocturne-N1-Panel':(40.3,128.5)}

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def origin(name):
    return (50,178.5) if name.endswith('Panel') else (60,150)

def run(*args):
    subprocess.run(list(map(str,args)),check=True)

def pcb(t,name):
    return t/name/(name+'.kicad_pcb')

def create(t):
    for name in jobs:
        path=pcb(t,name)
        folder=path.parent
        folder.mkdir(parents=True,exist_ok=True)
        module=name.split('-')[0]
        root=clocks/'modules'/module.lower()/'hardware'
        panel=name.endswith('Panel')
        if name=='Tapage-M2':
            run(KP,here/'carrier.py',folder)
            run(K,'pcb','drc','--refill-zones','--save-board','--severity-all','--exit-code-violations',
                '-o',t/'carrier.drc',path)
        else:
            board='Panel' if panel else module
            src=root/board/(board+'.kicad_pcb')
            x,y=origin(name)
            data=src.read_text()
            assert '(aux_axis_origin' not in data and data.count('(setup')==1
            path.write_text(data.replace('(setup',f'(setup (aux_axis_origin {x} {y})',1))
            shutil.copyfile(src.with_suffix('.kicad_pro'),path.with_suffix('.kicad_pro'))
        plots=folder/'plots'
        plots.mkdir()
        layers='F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
        if not panel:
            layers+=',In1.Cu,In2.Cu,F.Paste,B.Paste'
            run(K,'pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin',
                '-o',folder/'positions.csv',path)
        run(K,'pcb','export','gerbers','--no-x2','--use-drill-file-origin',
            '--layers',layers,'-o',str(plots)+'/',path)
        run(K,'pcb','export','drill','--excellon-separate-th','--excellon-oval-format','route',
            '--drill-origin','plot','-o',str(plots)+'/',path)

if __name__=='__main__':create(Path(sys.argv[1]))
