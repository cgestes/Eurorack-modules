"""Independently match factory CSVs to native pads and the purchasing manifest.

This detects missing/duplicate/unexpected placements, stale inputs, wrong
origins/sides and changed rotation translations. Vendor-specific orientation
and actual DFM still require the final engineering preview.
"""
from collections import Counter
from pathlib import Path
from production_files import assembly_file
import csv,hashlib,json,math,sys
from assembly_data import load
from assembly_parts import selection

ROOT=Path(__file__).resolve().parents[1]
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def rows(file):
    with file.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))

def require(root,slug):
    record=json.loads((root/'validation/pcba-readiness.json').read_text())
    check=json.loads((root/'validation/pcba-file-checks.json').read_text())
    assert check['passed'] and check['board_sha256']==record['board_sha256']==sha(root/'electronics'/(slug+'.kicad_pcb'))
    assert record['parts_specification_sha256']==sha(ROOT/'assembly-parts.json')
    assert check['readiness_sha256']==sha(root/'validation/pcba-readiness.json')
    for name,digest in record['files'].items():assert sha(assembly_file(root,slug,name))==digest,(slug,name,'stale PCBA file')

def check(slug,root=None,write=True):
    import pcbnew as p
    root=root or ROOT/'modules'/slug;source=root/'electronics'/(slug+'.kicad_pcb')
    board=p.LoadBoard(str(source));data=load(slug);dest=root/'output/pcba'
    fitted={};manual=set();bare=set();dnp=set()
    for f in board.GetFootprints():
        ref=f.GetReference();part=data['parts'][ref]
        if part.get('dnp'):assert f.IsDNP();dnp.add(ref);continue
        if part['kind']=='TP':bare.add(ref);continue
        if part.get('manual_smd'):manual.add(ref);continue
        if all(a.GetAttribute()==p.PAD_ATTRIB_SMD for a in f.Pads()):fitted[ref]=f
        else:manual.add(ref)
    cpl=rows(assembly_file(root,slug,slug+'-CPL.csv'));bom=rows(assembly_file(root,slug,slug+'-BOM.csv'))
    assert Counter(r['Designator'] for r in cpl)==Counter(fitted.keys()),'CPL placement coverage'
    assert Counter(ref for r in bom for ref in r['Designator'].split(','))==Counter(fitted.keys()),'BOM placement coverage'
    assert Counter(r['Reference'] for r in rows(dest/'manual-assembly.csv'))==Counter(manual),'Manual assembly coverage'
    audit={r['reference']:r for r in json.loads((dest/'placement-audit.json').read_text())}
    assert set(audit)==set(fitted),'Placement audit coverage'
    for row in bom:
        refs=row['Designator'].split(',');assert int(row['Quantity'])==len(refs)
        for ref in refs:
            part=data['parts'][ref];chosen=selection(part)
            assert row['Comment']==part['value']==fitted[ref].GetValue(),(ref,'value')
            assert row['MPN']==chosen['mpn'] and row['Manufacturer']==chosen['manufacturer']
            assert row['LCSC Part #']==chosen['lcsc'] and row['Footprint']==chosen['package']
            receipt=ROOT/chosen['catalog_receipt'];assert sha(receipt)==chosen['catalog_receipt_sha256']
            entries=json.loads(receipt.read_text())['response']['data']['componentPageInfo']['list']
            assert any(r['componentCode']==chosen['lcsc'] and r['componentModelEn']==chosen['mpn'] for r in entries)
    offsets={'SOIC':270,'TSSOP':270,'SOT':180,'R_0805':0,'R_1206':0,'C_0805':0,'D_MiniMELF':0,'D_SOD':0,'D_SMA':0}
    for row in cpl:
        ref=row['Designator'];fp=fitted[ref];a=audit[ref]
        assert row['Layer']=='Bottom' and fp.IsFlipped(),(ref,'side')
        expected=(p.ToMM(fp.GetPosition().x),-p.ToMM(fp.GetPosition().y))
        assert math.dist((float(row['Mid X']),float(row['Mid Y'])),expected)<.000002,(ref,'origin or centre')
        name=str(fp.GetFPID().GetLibItemName())
        families=[family for family in offsets if name.startswith(family)]
        assert len(families)==1,(ref,name)
        family=families[0]
        angle=(180-fp.GetOrientationDegrees()+offsets[family])%360
        assert abs(float(row['Rotation'])-angle)<.00001,(ref,'rotation')
        pad=next(pad for pad in fp.Pads() if pad.GetNumber()=='1')
        assert math.dist(a['native_pad_1_mm'],[p.ToMM(pad.GetPosition().x),-p.ToMM(pad.GetPosition().y)])<.000002
        assert a['pad_1_net']==pad.GetNetname() and abs(a['cpl_rotation_degrees']-angle)<.00001
    ready=json.loads((root/'validation/pcba-readiness.json').read_text())
    assert ready['board_sha256']==sha(source) and ready['parts_specification_sha256']==sha(ROOT/'assembly-parts.json')
    assert ready['smt_placements']==len(fitted) and ready['manual_placements']==len(manual)
    assert set(ready['dnp'])==dnp
    for name,digest in ready['files'].items():assert sha(assembly_file(root,slug,name))==digest,(slug,name,'stale PCBA file')
    result={'passed':True,'board_sha256':sha(source),'readiness_sha256':sha(root/'validation/pcba-readiness.json'),
            'bottom_smt_placements':len(fitted),'manual_placements':len(manual),'excluded_bare_pads':sorted(bare),
            'excluded_dnp':sorted(dnp),'vendor_placement_approved':False,'vendor_dfm_passed':False}
    if write:(root/'validation/pcba-file-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,len(fitted),'native bottom placements match locked BOM, CPL and pad-1 audit',flush=True)
    return result

if __name__=='__main__':
    for slug in sys.argv[1:]:check(slug)
