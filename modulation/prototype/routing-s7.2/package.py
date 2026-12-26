"""Bundle the editable project and evidence. This does not generate production files."""
from pathlib import Path
import json, hashlib, zipfile

if not __debug__:
    raise SystemExit('Run with assertions enabled')
base = Path(__file__).parent.resolve()
manifest = json.loads((base/'review/layout-checks.json').read_text())
for k in ('Core','Panel'):
    case=manifest[k]
    board=base/f'Rastouille-{k}'/f'Rastouille-{k}.kicad_pcb'
    assert hashlib.sha256(board.read_bytes()).hexdigest()==case['board_sha256']
    assert not any(case['drc'].values())
    assert case['solder_pad_vias']['offenders']==[] and case['solder_pad_vias']['tightest_hole_to_smd_pad_mm']>=.2
    assert case['in1_filled_regions']==1
files = [x for x in base.rglob('*') if x.is_file()
         and not any(i.startswith('.') or i=='__pycache__' for i in x.relative_to(base).parts)
         and x.suffix.lower() not in {'.lib','.zip','.kicad_prl','.pyc','.bak','.lck'}
         and not x.name.startswith('~')]
for name in ('review/Rastouille-S7.2.pdf','review/Rastouille-simulation.html','review/Rastouille-routing.html',
             'review/simulation/repeat.csv','review/simulation/clock.csv','review/simulation/rails.csv',
             'bench/Rastouille-S7.2-diagnostic.uf2'):
    assert base/name in files,name
prefix='Rastouille-S7.2'
dest=base/(prefix+'-editable.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as archive:
    for source in sorted(files):
        archive.write(source,prefix+'/'+source.relative_to(base).as_posix())
with zipfile.ZipFile(dest) as archive:
    assert archive.testzip() is None
    for source in files:
        assert archive.read(prefix+'/'+source.relative_to(base).as_posix())==source.read_bytes()
    print(dest.name,len(files),'files verified')
