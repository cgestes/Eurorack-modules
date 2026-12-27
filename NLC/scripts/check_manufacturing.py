"""Native pot, stencil and single-side SMT gates; run with KiCad Python.

These are fabrication preconditions, not physical or functional qualification.
The exporter consumes the hash-bound report through require().
"""
from pathlib import Path
import hashlib,json,math,sys
from assembly_data import load
from output_resistors import MPN, FOOTPRINT, RATING_W

ROOT=Path(__file__).resolve().parents[1]

def inspect(board,slug):
    import pcbnew as p
    issues=[];pots=0;dnp=[];manual_smd=[];smt=[];manual=[];bare=[];paste=[];drills=[]
    d=load(slug)
    outputs={d['parts'][c['ref']]['pins']['T'] for c in d['controls'] if c['kind']=='jack' and c.get('output')}
    rated=[]
    for f in board.GetFootprints():
        ref=f.GetReference();part=d['parts'][ref];pads=list(f.Pads())
        for a in pads:
            at=[round(p.ToMM(a.GetPosition().x),6),round(-p.ToMM(a.GetPosition().y),6)]
            if a.IsOnLayer(p.B_Paste):paste.append({'reference':ref,'pin':a.GetNumber(),'centre_mm':at})
            size=sorted(p.ToMM(v) for v in (a.GetDrillSize().x,a.GetDrillSize().y))
            if size[0]>0:drills.append({'plated':a.GetAttribute()==p.PAD_ATTRIB_PTH,'centre_mm':at,'diameter_mm':round(size[0],6),'travel_mm':round(size[1]-size[0],6)})
        if 'Alpha_RD901F' in str(f.GetFPID().GetLibItemName()):
            pots+=1;slots=[a for a in pads if a.GetNumber()=='']
            xy=sorted((round(p.ToMM(a.GetFPRelativePosition().x),4),round(p.ToMM(a.GetFPRelativePosition().y),4)) for a in slots)
            if xy!=[(-4.8,0.0),(4.8,0.0)]:issues.append([ref,'Alpha bracket centres must be +/-4.8 mm',xy])
            for a in slots:
                ds=sorted(round(p.ToMM(v),4) for v in (a.GetDrillSize().x,a.GetDrillSize().y))
                ps=sorted(round(p.ToMM(v),4) for v in (a.GetSize().x,a.GetSize().y))
                if ds[1]<2*ds[0]-1e-6 or ds!=[1.1,2.2]:issues.append([ref,'Alpha bracket slot must be 2.2 x 1.1 mm (>=2:1 plated-slot ratio)',ds])
                if (ps[0]-ds[0])/2<.18-1e-6 or (ps[1]-ds[1])/2<.18-1e-6:issues.append([ref,'Alpha bracket pad annular ring below 0.18 mm',ps,ds])
        if part.get('dnp'):
            dnp.append(ref)
            if not f.GetAttributes() & p.FP_DNP:issues.append([ref,'DNP attribute missing'])
            if any(a.IsOnLayer(p.F_Paste) or a.IsOnLayer(p.B_Paste) for a in pads):issues.append([ref,'DNP pad has a paste aperture'])
        elif part['kind']=='TP':bare.append(ref)
        elif part.get('manual_smd'):
            manual.append(ref);manual_smd.append(ref)
            if not f.IsFlipped():issues.append([ref,'Manual SMD must be bottom only'])
            if any(a.IsOnLayer(p.F_Paste) or a.IsOnLayer(p.B_Paste) for a in pads):issues.append([ref,'Manual SMD pad has a paste aperture'])
        elif all(a.GetAttribute()==p.PAD_ATTRIB_SMD for a in pads):
            smt.append(ref)
            if not f.IsFlipped() or any(a.IsOnLayer(p.F_Paste) for a in pads):issues.append([ref,'SMT must be bottom only'])
            if not all(a.IsOnLayer(p.B_Paste) for a in pads):issues.append([ref,'Fitted SMT pad lacks bottom paste'])
        else:manual.append(ref)
        if part['kind']=='R' and part['value']=='1k' and 'GND' not in part['pins'].values() and outputs & set(part['pins'].values()):
            rated.append(ref)
            native_fp=str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())
            if (part.get('power_rating_w')!=RATING_W or part.get('manufacturer_part_number')!=MPN
                    or part.get('footprint')!=FOOTPRINT or native_fp!=FOOTPRINT):
                issues.append([ref,'Output series resistor must use the specified 1206 0.25 W part and native footprint'])
    for t in board.GetTracks():
        if isinstance(t,p.PCB_VIA):drills.append({'plated':True,'centre_mm':[round(p.ToMM(t.GetPosition().x),6),round(-p.ToMM(t.GetPosition().y),6)],'diameter_mm':round(p.ToMM(t.GetDrillValue()),6),'travel_mm':0.0})
    return dict(passed=not issues,issues=issues,alpha_pots=pots,bottom_smt_references=sorted(smt),
                bottom_paste_pads=paste,drill_features=drills,
                manual_references=sorted(manual),manual_smd_no_paste_references=sorted(manual_smd),bare_test_pad_references=sorted(bare),dnp_no_paste_references=sorted(dnp),
                output_1k_1206_0_25W_references=sorted(rated),physical_fit_verified=False,hardware_qualified=False)

def check(slug):
    import pcbnew as p
    file=ROOT/'modules'/slug/'electronics'/f'{slug}.kicad_pcb'
    report=inspect(p.LoadBoard(str(file)),slug);report['board_sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
    (ROOT/'modules'/slug/'validation/manufacturing-checks.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['passed'],(slug,report['issues'])
    print(slug,report['alpha_pots'],'corrected pots,',len(report['bottom_smt_references']),'bottom SMT,',len(report['dnp_no_paste_references']),'DNP without paste',flush=True)

def require(root,slug):
    file=root/'electronics'/f'{slug}.kicad_pcb';report=json.loads((root/'validation/manufacturing-checks.json').read_text())
    assert report['board_sha256']==hashlib.sha256(file.read_bytes()).hexdigest(),(slug,'stale manufacturing evidence')
    assert report['passed'] and not report['issues'],(slug,report['issues'])

if __name__=='__main__':
    for slug in sys.argv[1:]:check(slug)
