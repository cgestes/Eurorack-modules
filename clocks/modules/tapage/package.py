"""Bundle the editable Tapage design, its local dependencies and review artifacts."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base = Path(__file__).resolve().parent
repo = base.parents[2]
destination = base / 'output/Tapage-M2-KiCad.zip'
support = ('DESIGN-CHECKLIST.md', 'PCB-DESIGN.md', 'PANEL-STYLE.md', 'blanks/artwork.py',
           'blanks/geometry.py', 'blanks/README.md', 'NLC/PANEL-ARTWORK.md')
sources = [repo / s for s in support]
for folder in (base,base/'hardware',base/'firmware',base/'output'):
    for path in (folder.glob('*') if folder==base else folder.rglob('*')):
        if not path.is_file() or path.suffix in {'.zip','.pyc','.kicad_prl','.lck'}:
            continue
        if any(s.startswith(('.', '~','__')) or s.endswith('-backups')
               for s in path.relative_to(base).parts):
            continue
        sources.append(path)

with ZipFile(destination,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
    z.writestr('Tapage-M2/START-HERE.txt',
               'TAPAGE   /   M2.0   /   10 HP\n\nEditable prototype. Do not upload this archive for production.\n\n'
               'Open clocks/modules/tapage/Tapage.html in a browser. Click the LCD to inspect the pixels.\n'
               'Read clocks/modules/tapage/README.md and the three documents under clocks/modules/tapage/output/pdf.\n'
               'The UF2 is a display test with all outputs disabled. Nocturne N1 is available in the separate paired design archive.\n\n'
               'Open Engine, Face and Panel under clocks/modules/tapage/hardware in KiCad 10.\n'
               'Keep both local libraries alongside the projects. Read hardware/README.md before testing.\n')
    for path in sorted(sources):
        z.write(path,'Tapage-M2/'+str(path.relative_to(repo)))
with ZipFile(destination) as z:
    assert z.testzip() is None
    for ext,count in [('.kicad_pro',3),('.kicad_sch',6),('.kicad_pcb',3),('.pdf',3),('.uf2',1)]:
        assert sum(name.endswith(ext) for name in z.namelist())==count
    print(destination, len(z.namelist()),'files',destination.stat().st_size,'bytes')
