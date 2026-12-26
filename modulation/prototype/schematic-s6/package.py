"""Bundle only S6.1 sources, matching outputs and the shared files for an offline rebuild."""
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

here=Path(__file__).resolve().parent
repo=here.parents[2]
support=here/'support'
output=here/'output/Rastouille-S6.1-KiCad.zip'
prefix='Rastouille-S6.1/'
files={}
def add(src,name):
    assert src.is_file() and name not in files,src
    files[name]=src.read_bytes()

for name in ['generate.py','verify.py','export_pdf.py','operating_points.py','package.py',
             'README.md','Operating-points.txt','BOM.csv','Stack.csv',
             'bench/README.md','bench/CMakeLists.txt','bench/main.cpp','bench/check.cpp','bench/protocol.h',
             'bench/patch.h','bench/panel.h','bench/preview.py','bench/preview.cpp','bench/preview.in.html',
             'output/Rastouille-Patch.html','output/Rastouille-Patch.png',
             'output/bench/rastouille_s61_bench.uf2','output/pdf/Rastouille-S6.1.pdf']:
    add(here/name,name)
for project in ['Rastouille-Core','Rastouille-Panel']:
    for path in (here/project).rglob('*'):
        if path.name.startswith(('.','~')) or not path.is_file(): continue
        if path.name in ['sym-lib-table','fp-lib-table'] or path.suffix in [
                '.kicad_pro','.kicad_sch','.kicad_sym','.kicad_mod']:
            add(path,path.relative_to(here).as_posix())
for name in ['mixers/tools/schematic.py','mixers/tools/values.py',
             'hardware/Panel.pretty/Alpha_T18_single.kicad_mod','hardware/Panel.pretty/PJ301M12.kicad_mod']:
    add((support if support.is_dir() else repo)/name,'support/'+name)
for name in ['lcd.h','screen.h','encoder.h','voice.h','shapes.h','ping.h']:
    add((support/'screen' if support.is_dir() else here.parent)/name,'support/screen/'+name)
assert sum(k.endswith('.kicad_sch') for k in files)==17
assert sum(k.endswith('.kicad_pro') for k in files)==2
files['SHA256SUMS']=''.join(f'{hashlib.sha256(files[k]).hexdigest()}  {k}\n' for k in sorted(files)).encode()
with ZipFile(output,'w',compression=ZIP_DEFLATED) as z:
    for name in sorted(files):z.writestr(prefix+name,files[name])
with ZipFile(output) as z:
    assert z.testzip() is None
print(output,len(files),'entries')
