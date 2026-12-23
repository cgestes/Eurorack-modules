"""Validate and export native KiCad prototype files. Refuses failing designs."""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
from zipfile import ZipFile,ZIP_DEFLATED
from via_rules import require_clear,require_rule
from check_manufacturing import require as require_manufacturing
ROOT=Path(__file__).resolve().parents[1]
CLI='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'

def run(*args):
    r=subprocess.run([CLI,*map(str,args)],capture_output=True,text=True)
    if r.returncode:raise RuntimeError(' '.join(map(str,args))+'\n'+r.stdout+r.stderr[-2000:])
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def check(slug):
    r=ROOT/slug;v=r/'validation';e=r/'electronics'/slug
    require_rule(r/'electronics',slug) # Without it, DRC silently accepts vias in solder pads.
    run('sch','erc','--format','json','-o',v/'erc.json',e.with_suffix('.kicad_sch'))
    run('pcb','drc','--format','json','--schematic-parity','--refill-zones','--save-board','-o',v/'pcb-drc.json',e.with_suffix('.kicad_pcb'))
    run('pcb','drc','--format','json','-o',v/'panel-drc.json',r/'panel'/(slug+'-panel.kicad_pcb'))
    for kind in ('erc','pcb-drc','panel-drc'):
        d=json.loads((v/(kind+'.json')).read_text())
        errors=[q for sh in d['sheets'] for q in sh['violations']] if kind=='erc' else sum((d[k] for k in ('violations','unconnected_items','schematic_parity')),[])
        print(slug,kind,len(errors),flush=True)
        if errors:print([(x['type'],x['description']) for x in errors[:20]]);raise RuntimeError('Check failed')

def check_panel(slug):
    root=ROOT/slug;report=root/'validation/panel-drc.json'
    run('pcb','drc','--format','json','-o',report,root/'panel'/(slug+'-panel.kicad_pcb'))
    d=json.loads(report.read_text());errors=sum((d[k] for k in ('violations','unconnected_items','schematic_parity')),[])
    assert not errors,errors
    print(slug,'panel-drc',len(errors),flush=True)

def assembly_drawings(file,out):
    """Fabrication outlines with the references printed on the board, not a second set on the Fab layers."""
    with tempfile.TemporaryDirectory() as folder:
        copy=Path(folder)/file.name
        copy.write_text(re.sub(r'\n\t\t\(fp_text user "\$\{REFERENCE\}".*?\n\t\t\)','',file.read_text(),flags=re.S))
        for side in ('F','B'):
            run('pcb','export','pdf','--mode-single','--black-and-white','--scale','0','--sketch-pads-on-fab-layers',*(['--mirror'] if side=='B' else []),'-l',side+'.Fab,'+side+'.CrtYd,'+side+'.Silkscreen,Edge.Cuts','-o',out/('assembly-'+side+'.pdf'),copy)

def export(slug,only_panel=False,only_electronics=False):
    root=ROOT/slug;v=root/'validation'
    if not only_panel:require_clear(root,slug);require_manufacturing(root,slug)
    for kind in ('erc','pcb-drc','panel-drc'):
        d=json.loads((v/(kind+'.json')).read_text())
        assert not ([q for sh in d['sheets'] for q in sh['violations']] if kind=='erc' else sum((d[k] for k in ('violations','unconnected_items','schematic_parity')),[])),kind
    geo=json.loads((v/'panel-geometry.json').read_text())
    for k in ('copper_defects_153um','mask_defects_150um','silk_defects_150um','silk_mask_clearance_150um'):assert geo[k]==0,(slug,k)
    assert geo['mask_without_copper_area_mm2']<.001 # 1um polygon quantization at repaired edges
    record=json.loads((v/'fabrication-files.json').read_text()) if only_panel or only_electronics else {}
    for kind,file in [('electronics',root/'electronics'/(slug+'.kicad_pcb')),('panel',root/'panel'/(slug+'-panel.kicad_pcb'))]:
        if only_panel and kind!='panel':continue
        if only_electronics and kind!='electronics':continue
        out=root/'output/fabrication'/kind;out.mkdir(parents=True,exist_ok=True)
        layers='F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts' if kind=='electronics' else 'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
        run('pcb','export','gerbers','-l',layers,'-o',str(out)+os.sep,file)
        run('pcb','export','drill','--excellon-separate-th','--excellon-oval-format','alternate','--generate-map','--map-format','pdf','-o',str(out)+os.sep,file)
        zpath=out.parent/(slug+'-'+kind+'-A0-PROTOTYPE.zip')
        exts=('.gtl','.gbl','.gts','.gbs','.gtp','.gbp','.gto','.gbo','.gm1','.drl','.gbr') if kind=='electronics' else ('.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gm1','.drl','.gbr')
        files=[f for f in out.iterdir() if f.suffix in exts];assert len(files)>=8
        with ZipFile(zpath,'w',ZIP_DEFLATED) as z:
            for f in sorted(files):z.write(f,f.name)
        with ZipFile(zpath) as z:assert z.testzip() is None
        record[kind]={'board_sha256':digest(file),'zip_sha256':digest(zpath),'files':{f.name:digest(f) for f in files}}
    (v/'fabrication-files.json').write_text(json.dumps(record,indent=2)+'\n')
    if only_panel:
        print(slug,'panel exports complete',flush=True);return
    file=root/'electronics'/(slug+'.kicad_pcb')
    run('pcb','export','svg','--mode-single','--page-size-mode','2','-l','F.Cu,B.Cu,Edge.Cuts','-o',root/'preview/pcb-copper.svg',file)
    assembly_drawings(file,root/'output/pdf')
    run('pcb','export','pos','--format','csv','--units','mm','--exclude-dnp','-o',root/'output'/('component-positions.csv'),file)
    schematic_pdf='schematic.pdf' if slug=='bongo-fury' else slug+'-schematic.pdf'
    run('sch','export','pdf','-o',root/'output/pdf'/schematic_pdf,root/'electronics'/(slug+'.kicad_sch'))
    (v/'fabrication-files.json').write_text(json.dumps(record,indent=2)+'\n');print(slug,'exports complete',flush=True)

def export_panel(slug):export(slug,only_panel=True)
def export_electronics(slug):export(slug,only_electronics=True)

if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
