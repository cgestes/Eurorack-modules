"""Independent checks of the exported files and mechanical registration.

Run with KiCad Python for the board report; run with the project venv for plots.
"""
from pathlib import Path
import json
import math
import sys
ROOT=Path(__file__).resolve().parents[1]

def board():
    import pcbnew as p
    b=p.LoadBoard(str(ROOT/'electronics/bongo-fury.kicad_pcb'))
    manifest=json.loads((ROOT/'components.json').read_text())
    fps={f.GetReference():f for f in b.GetFootprints()}
    assert len(fps)==95
    def at(f): return p.ToMM(f.GetPosition().x)-60,p.ToMM(f.GetPosition().y)-40
    def close(a,b):return all(abs(x-y)<1e-5 for x,y in zip(a,b))
    # These are mechanical requirements from the panel drawing, not PCB origins.
    for i,(py,jy) in enumerate(((24,41),(58,75),(92,109)),1):
        for n,x in ((1,10.15),(2,30.15)):assert close(at(fps[f'RV{i*100+n}']),(x,py))
        for n,x in ((1,5.5),(2,15.2),(3,34.8)):
            f=fps[f'J{i*100+n}'];assert close(at(f),(x,jy))
            hole=next(a for a in f.Pads() if a.GetAttribute()==p.PAD_ATTRIB_NPTH)
            assert close((p.ToMM(hole.GetPosition().x)-60,p.ToMM(hole.GetPosition().y)-40),(x,jy))
            assert close((p.ToMM(hole.GetDrillSize().x),p.ToMM(hole.GetDrillSize().y)),(3,3))
        led=fps[f'D{i*100+3}'];assert close((at(led)[0]+1.27,at(led)[1]),(25.1,jy))
        # IC pinout and polarity-critical components independently cross-checked.
        def net(ref,num):return next(p.GetNetname() for p in fps[ref].Pads() if p.GetNumber()==num)
        u=f'U{i*100+1}';assert net(u,'8')=='+12V' and net(u,'4')=='-12V'
        assert net(u,'3')==net(u,'5')=='GND'
        assert net(f'D{i*100+1}','2')=='GND'
        assert net(f'D{i*100+3}','1')=='GND'
        assert net(f'D{i*100+4}','1')==net(f'D{i*100+5}','1')
        assert net(f'RV{i*100+1}','1')==net(f'RV{i*100+1}','2')
        assert net(f'RV{i*100+2}','3')=='+12V'
        assert net(f'RV{i*100+2}','1')=='GND'
    mask=0
    for f in fps.values():
        for a in f.Pads():
            if a.GetAttribute() in (p.PAD_ATTRIB_PTH,p.PAD_ATTRIB_NPTH):
                assert a.IsOnLayer(p.F_Mask) and a.IsOnLayer(p.B_Mask),(f.GetReference(),a.GetNumber())
                mask+=1
    assert mask==82
    assert sorted(f.GetReference() for f in fps.values() if f.IsDNP())==['D304','D305']
    j=fps['J1'];pin_nets={a.GetNumber():a.GetNetname() for a in j.Pads()}
    assert pin_nets['1']==pin_nets['2']=='/RAW_N'
    assert all(pin_nets[str(i)]=='GND' for i in range(3,9))
    assert pin_nets['9']==pin_nets['10']=='/RAW_P'
    assert len(list(b.Zones()))==2
    report={'components':95,'solder_mask_opened_through_hole_pads':mask,'controls_aligned_to_panel':18,'jack_barrel_clearance_holes':9,'DNP':['D304','D305'],'track_and_via_items':len(list(b.GetTracks())),'vias':sum(isinstance(t,p.PCB_VIA) for t in b.GetTracks()),'ground_zones':2,'power_pinout':'1/2 -12V; 3-8 GND; 9/10 +12V','polarity_and_pot_wipers_checked':True,'physical_fit_verified':False,'bench_audio_verified':False}
    (ROOT/'validation/board-checks.json').write_text(json.dumps(report,indent=2)+'\n');print(report)

def plots():
    import warnings
    from collections import Counter
    from gerbonara import GerberFile,ExcellonFile
    from gerbonara import graphic_objects as go
    from gerbonara.utils import MM
    from klayout import db
    from design import holes,WIDTH,HEIGHT
    from build_panel import artwork
    directory=ROOT/'output/fabrication/panel'
    def read(ext):return GerberFile.open(next(directory.glob('*.'+ext)))
    def pt(x,y):return db.Point(round((x-50)*1000),round((-y-50)*1000))
    actual=[]
    for obj in read('gm1').objects:
        assert isinstance(obj,go.Line)
        a,b=pt(obj.x1,obj.y1),pt(obj.x2,obj.y2)
        actual.append(tuple(sorted(((a.x,a.y),(b.x,b.y)))))
    corners=[(0,0),(40300,0),(40300,128500),(0,128500)]
    expected=[tuple(sorted((corners[i],corners[(i+1)%4]))) for i in range(4)]
    assert Counter(actual)==Counter(expected)
    def drillkey(obj):
        dia=round(obj.aperture.diameter,5)
        if isinstance(obj,go.Flash):a=b=pt(obj.x,obj.y)
        else:assert isinstance(obj,go.Line);a,b=pt(obj.x1,obj.y1),pt(obj.x2,obj.y2)
        return dia,tuple(sorted(((a.x,a.y),(b.x,b.y))))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore');drill=ExcellonFile.open(next(directory.glob('*NPTH.drl')))
    expected=[]
    for _,x,y,w,h in holes():
        expected.append((h,((round((x-(w-h)/2)*1000),round(y*1000)),(round((x+(w-h)/2)*1000),round(y*1000)))))
    assert Counter(drillkey(o) for o in drill.objects)==Counter(expected)
    measured={}
    for ext,reference in zip(('gtl','gts','gto'),artwork()):
        r=db.Region();flashes=[]
        for o in read(ext).objects:
            assert o.unit==MM and o.polarity_dark
            if isinstance(o,go.Flash):flashes.append(o);continue
            assert isinstance(o,go.Region) and not any(o.arc_centers)
            r.insert(db.Polygon([pt(x,y) for x,y in o.outline]))
        r=r.merged()
        difference=(r^reference).area()/max(reference.area(),1)
        assert difference<0.001,(ext,difference)
        if ext!='gts':assert not flashes
        else:assert len(flashes)==22
        measured[ext]={'area_mm2':r.area()/1e6,'relative_difference_from_source':difference,'aperture_flashes':len(flashes)}
    (ROOT/'validation/plotted-panel.json').write_text(json.dumps({'npth_count':len(drill.objects),'outline_matches':True,'layers':measured},indent=2)+'\n')
    print('Re-read Gerbers: correct outline, 22 NPTHs and artwork match <0.1%.')

if __name__=='__main__':
    (board if '--board' in sys.argv else plots)()
