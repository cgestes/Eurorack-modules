"""Verify delivered CAD reports and every prototype ZIP against the native files."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json
from via_rules import require_clear
from check_manufacturing import require as require_manufacturing
from check_pcba import require as require_pcba

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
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
            archive=root/'output/fabrication'/(slug+'-'+kind+'-A0-PROTOTYPE.zip')
            assert sha(archive)==item['zip_sha256'],(slug,kind,'ZIP hash')
            with ZipFile(archive) as z:
                assert z.testzip() is None
                assert set(z.namelist())==set(item['files']),(slug,kind,'ZIP member set')
                for name,digest in item['files'].items():
                    assert hashlib.sha256(z.read(name)).hexdigest()==digest
                    assert sha(root/'output/fabrication'/kind/name)==digest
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
    print(len(result),'modules /',collection['total_hp'],'HP: native reports, measured-board hashes and all fabrication ZIP contents verified.')

if __name__=='__main__':main()
