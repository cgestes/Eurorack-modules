"""Package checked A0 fabrication/assembly inputs, never editable project ZIPs.

This is a transport bundle. Extract it and upload one electronics Gerber ZIP
with its matching BOM/CPL; order the matching bare panel separately.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json
from check_collection import main as check_collection

ROOT=Path(__file__).resolve().parents[1]
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()

def main():
    check_collection()
    out=ROOT/'output';out.mkdir(exist_ok=True)
    archive=out/'NLC-A0-FACTORY-FILES.zip';files={};modules=[]
    for module in json.loads((ROOT/'collection.json').read_text())['modules']:
        slug=module['id'];root=ROOT/slug
        paths=list((root/'output/fabrication').glob('*-A0-PROTOTYPE.zip'))
        assert len(paths)==2,(slug,'Expected separate electronics and panel Gerber ZIPs')
        paths+=list((root/'output/pcba').iterdir())
        paths+=[root/'output/pdf'/name for name in ('assembly-F.pdf','assembly-B.pdf','panel-fit-check.pdf')]
        paths+=[root/'circuit-review.md',root/'bom.csv',root/'control-map.csv']
        paths+=[root/'validation'/name for name in ('fabrication-files.json','manufacturing-checks.json','plotted-pcb.json','pcba-readiness.json','pcba-file-checks.json')]
        for path in paths:assert path.is_file(),path;files[str(path.relative_to(ROOT))]=path
        receipt=json.loads((root/'validation/pcba-readiness.json').read_text())
        modules.append({'module':slug,'board_sha256':receipt['board_sha256'],
                        'smt_placements':receipt['smt_placements'],'sourcing_holds':receipt['sourcing_holds'],
                        'vendor_approval_complete':False,'hardware_qualified':False})
    for name in ('collection-bom.csv','collection-hardware.csv','assembly-parts.json','MANUFACTURING-READINESS-2026-12-22.md'):
        files[name]=ROOT/name
    instructions='''# A0 factory files — EXTRACT THIS BUNDLE FIRST

This outer ZIP is a transport bundle for ten different modules. Do not upload
the whole bundle as a PCB, and do not order it as a mixed panel.

For each module:
1. Upload `<module>/output/fabrication/<module>-electronics-A0-PROTOTYPE.zip`
   as the PCB Gerber ZIP. Two layers, 1.6 mm FR-4, Bottom SMT assembly.
2. Upload that same module's `<module>-BOM.csv` and `<module>-CPL.csv` from
   `<module>/output/pcba/`. Review the exact part matches, stock and attrition.
3. Check IC pin 1 and diode cathodes in the final JLC engineering placement
   preview against assembly-B.pdf and placement-audit.json. Vendor DFM and
   placement approval have not been performed.
4. Order `<module>-panel-A0-PROTOTYPE.zip` separately as a bare two-layer,
   1.6 mm panel: opaque black mask, white legend, ENIG; no front order marking.
5. Hand-fit the parts in manual-assembly.csv and hardware.csv after reflow.
   Keep NSL-32 vactrols out of reflow and board cleaning. Leave DNPs empty.

All ten modules have zero JLCPCB sourcing holds. On Beat Freqs, U3
(TI CD40193BNSR, SO-16-208mil, Mouser 595-CD40193BNSR) is excluded from
factory BOM/CPL with no stencil paste for manual soldering after reflow.
Catalogue observations are dated 2026-12-22, not reservations. Check actual
order quantities/spares and JLCPCB Basic/Extended feeder selections.

All ten are unbuilt engineering prototypes. CAD checks passed; physical fit,
power-up, current, timing/audio, thermals and repeatability remain unqualified.
Use the per-module PCBA README and manufacturing-readiness report. The bundle
contains factory inputs and assembly aids, not editable KiCad project archives.
Source CAD, complete source PDFs and further engineering reports remain in the
repository; some links in copied engineering notes point to those repository files.
'''
    manifest={'status':'A0 engineering prototypes; no production release','modules':modules,
              'files':{name:sha(path) for name,path in sorted(files.items())},
              'instructions_sha256':hashlib.sha256(instructions.encode()).hexdigest()}
    with ZipFile(archive,'w',ZIP_DEFLATED) as z:
        z.writestr('READ-ME-FIRST.md',instructions)
        z.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
        for name,path in sorted(files.items()):z.write(path,name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.endswith('-A0-PROTOTYPE.zip')])==20
        assert not any(n.endswith(('.kicad_pcb','.kicad_pro','.kicad_sch')) for n in z.namelist())
        for name,digest in manifest['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
    manifest['bundle_sha256']=sha(archive)
    (out/'factory-bundle-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(archive,len(files),'matched files; 20 separate PCB/panel Gerber ZIPs; extract before upload')

if __name__=='__main__':main()
