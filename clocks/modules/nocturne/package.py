"""Bundle both sides of the EXP-26 connection, local libraries and review files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

here=Path(__file__).resolve().parent
repo=here.parents[2]
out=here/'output/Nocturne-N1-KiCad.zip'
prefix='Tapage-M2-Nocturne-N1/'
support=['DESIGN-CHECKLIST.md','PCB-DESIGN.md','PANEL-STYLE.md','blanks/artwork.py','blanks/geometry.py',
         'blanks/README.md','NLC/PANEL-ARTWORK.md']
files=[repo/name for name in support]
for base in [here,here.parent/'tapage']:
    for path in base.rglob('*'):
        if not path.is_file() or path.suffix in ('.zip','.pyc','.kicad_prl','.lck','.bak'):
            continue
        if any(s.startswith(('.', '~','__')) or s.endswith('-backups')
               for s in path.relative_to(base).parts):
            continue
        files.append(path)
readme="""MODUL.ARCORE    /    TAPAGE M2 + NOCTURNE N1    /    18 HP

Editable prototype. Do not upload this archive for production.
Keep the folder structure when extracting.

Open clocks/modules/nocturne/Nocturne.html directly in Chrome.
Start with clocks/modules/nocturne/README.md, then read hardware/README.md.
The three PDFs in clocks/modules/nocturne/output/pdf cover the panel fit, circuits and layout.
The Nocturne board BOM and EXP-26 cable BOM are separate.

Open clocks/modules/nocturne/hardware/Nocturne/Nocturne.kicad_pro in KiCad 10.
Panel is the matching 8 HP faceplate. The Tapage master projects are in
clocks/modules/tapage/hardware under Engine, Face and Panel.

The only UF2 included is a Tapage display bench test with outputs disabled.
The running clock and expander controls are simulated in the browser.
"""
with ZipFile(out,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
    z.writestr(prefix+'START-HERE.txt',readme)
    digests=[]
    for path in sorted(files):
        name=path.relative_to(repo).as_posix()
        z.write(path,prefix+name)
        digests.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+name)
    z.writestr(prefix+'SHA256SUMS','\n'.join(digests)+'\n')
with ZipFile(out) as z:
    assert z.testzip() is None
    assert len(set(z.namelist()))==len(files)+2
    for ext,n in [('.kicad_pro',5),('.kicad_pcb',5),('.kicad_sch',10),('.pdf',6),('.uf2',1)]:
        assert sum(name.endswith(ext) for name in z.namelist())==n,ext
    print(out,len(z.namelist()),'files',out.stat().st_size,'bytes')
