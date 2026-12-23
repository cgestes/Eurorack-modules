"""Verify delivered CAD reports and every order archive against the native files."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,io,json
from via_rules import require_clear
from check_manufacturing import require as require_manufacturing
from check_pcba import require as require_pcba

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def order_archive(slug):return ROOT/'output/jlcpcb'/(slug+'-JLCPCB-A0.zip')
def gerber_zip(slug,kind):return f'{slug}-{kind}-A0-PROTOTYPE.zip'

def require_archive(slug):
    """The order archive holds exactly the current Gerbers, BOM and CPL."""
    root=ROOT/slug;record=json.loads((root/'validation/fabrication-files.json').read_text())
    tables=[f'{slug}-BOM.csv',f'{slug}-CPL.csv']
    with ZipFile(order_archive(slug)) as z:
        assert z.testzip() is None
        assert set(z.namelist())=={*tables,*(gerber_zip(slug,k) for k in ('electronics','panel'))},(slug,'archive member set')
        for name in tables:assert z.read(name)==(root/'output/pcba'/name).read_bytes(),(slug,name,'stale order archive')
        for kind in ('electronics','panel'):
            with ZipFile(io.BytesIO(z.read(gerber_zip(slug,kind)))) as g:
                assert g.testzip() is None
                assert {n:hashlib.sha256(g.read(n)).hexdigest() for n in g.namelist()}==record[kind]['files'],(slug,kind,'stale order archive')

def main(archives=True):
    collection=json.loads((ROOT/'collection.json').read_text());result={}
    assert collection['total_hp']==sum(m['width_hp'] for m in collection['modules'])
    for m in collection['modules']:
        slug=m['id'];root=ROOT/slug;v=root/'validation';reports={}
        for kind in ('erc','pcb-drc','panel-drc'):
            d=json.loads((v/(kind+'.json')).read_text())
            errors=[q for sh in d['sheets'] for q in sh['violations']] if kind=='erc' else sum((d[k] for k in ('violations','unconnected_items','schematic_parity')),[])
            assert not errors,(slug,kind);reports[kind]=0
        record=json.loads((v/'fabrication-files.json').read_text())
        for kind,filename in [('electronics',slug),('panel',slug+'-panel')]:
            item=record[kind];board=root/kind/(filename+'.kicad_pcb')
            assert sha(board)==item['board_sha256'],(slug,kind,'stale export')
            for name,digest in item['files'].items():assert sha(root/'output/fabrication'/kind/name)==digest,(slug,kind,name)
        if archives:require_archive(slug)
        board=root/'electronics'/(slug+'.kicad_pcb')
        for filename in ('layout-checks.json','power-layout-checks.json','mechanical-envelope.json','printed-references.json'):
            d=json.loads((v/filename).read_text());assert d['board_sha256']==sha(board),(slug,filename,'stale measurement')
            if filename=='mechanical-envelope.json':
                assert d['passed'] and not d['outside_envelope'] and d['outline_mm'][3]<=110,(slug,'mechanical envelope')
            if filename=='printed-references.json':assert d['passed'] and not d['issues'],(slug,'printed references')
        require_clear(root,slug)
        require_manufacturing(root,slug)
        require_pcba(root,slug)
        for filename in ('plotted-pcb.json','power-resistance.json'):
            d=json.loads((v/filename).read_text());assert d['board_sha256']==sha(board),(slug,filename,'stale measurement')
        plotted=json.loads((v/'plotted-pcb.json').read_text())
        for name,digest in plotted['files'].items():assert sha(root/'output/fabrication/electronics'/name)==digest
        geometry=json.loads((v/'panel-geometry.json').read_text())
        assert geometry['front_credit']=='NLC'
        assert geometry['size_mm'][1]==collection['constraints']['panel_height_mm']
        checks=json.loads((v/'board-checks.json').read_text())
        documents=['README.md','bom.csv','output/pdf/panel-fit-check.pdf','output/pdf/assembly-F.pdf','output/pdf/assembly-B.pdf']
        documents+=['circuit-review.md','control-map.csv']
        for rel in documents:
            assert (root/rel).is_file(),(slug,rel)
        result[slug]={'reports':reports,'fabrication_hashes_match':True,'front_panel_credit':'NLC',
                      'board_checks':checks,'native_board_sha256':sha(board)}
    (ROOT/'validation/collection-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(len(result),'modules /',collection['total_hp'],'HP: native reports, measured-board hashes and fabrication files'+(' and order archives' if archives else '')+' verified.')

if __name__=='__main__':main()
