"""Native KiCad evidence for the independent plot reader. Run with KiCad Python."""
import json, math, sys
from collections import Counter
from pathlib import Path
import pcbnew as p

from plot import clocks, here, jobs, origin, pcb, sha
from carrier import LEFT, STATIONS, SETBACK
sys.path.insert(0,str(clocks.parent/'tools'))
from boardkit import via_rules as via

def via_gate(board,result):
    for key,value in via.METHOD.items():
        assert result[key]==value,key
    assert result['offenders']==[] and result['vias_in_smd_pads']==0
    smallest=result['tightest_hole_to_smd_pad_mm']
    assert math.isfinite(smallest) and smallest>=via.MIN_HOLE_TO_PAD_MM
    actual=via.measure(board)
    for k,v in actual.items():
        assert result[k]==v,(k,result[k],v)
    return actual

def features(board,tag='',shift=0):
    """Compare native footprints, named pads, tracks, vias and zone outlines by exact integer units."""
    def pt(q):return (q.x+p.FromMM(shift),q.y)
    def net(t):
        n=t.GetNetname()
        return tag+n.replace('/','__') if n else ''
    for f in board.GetFootprints():
        ref=f.GetReference()
        if ref=='MH1':continue
        yield 'ref',ref,f.GetValue(),str(f.GetFPID().GetLibItemName()),pt(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer()
        for a in f.Pads():
            yield ('pad',ref,a.GetNumber(),net(a),pt(a.GetPosition()),a.GetShape(),a.GetOrientationDegrees(),
                   tuple(a.GetSize()),tuple(a.GetDrillSize()),tuple(a.GetLayerSet().Seq()))
    for t in board.GetTracks():
        if isinstance(t,p.PCB_VIA):
            yield 'via',net(t),pt(t.GetPosition()),t.GetWidth(p.F_Cu),t.GetDrillValue()
        else:
            yield 'track',net(t),pt(t.GetStart()),pt(t.GetEnd()),t.GetWidth(),t.GetLayer()
    for z in board.Zones():
        assert z.IsFilled()
        path=z.Outline().Outline(0)
        points=[pt(path.CPoint(i)) for i in range(path.PointCount())]
        if shift:
            # The only zone-outline change is the panel break-line setback.
            assert len(points)==4 and (max(x for x,y in points)-min(x for x,y in points))==p.FromMM(49.5)
            middle=sum(x for x,y in points)/4
            points=[(x+p.FromMM(SETBACK)*(1 if x<middle else -1),y) for x,y in points]
        yield 'zone',net(z),z.GetLayer(),tuple(sorted(points))

def audit(name,t):
    b=p.LoadBoard(str(pcb(t,name)))
    panel=name.endswith('Panel')
    mod=name.split('-')[0]
    root=clocks/'modules'/mod.lower()/'hardware'
    layout=json.loads((root/'checks/layout.json').read_text())
    for file,h in layout['sha256'].items():assert sha(root/file)==h,file
    assert b.GetCopperLayerCount()==(2 if panel else 4)
    assert p.ToMM(b.GetDesignSettings().GetBoardThickness())==1.6
    ox,oy=origin(name)
    def pos(q):return [round(p.ToMM(q.x)-ox,6),round(oy-p.ToMM(q.y),6)]
    assert pos(b.GetDesignSettings().GetAuxOrigin())==[0,0]
    summary={'sources':layout['sha256'],'size_mm':jobs[name]}
    fills={'g1':[],'g2':[]}
    if not panel:
        group=LEFT if mod=='Tapage' else {mod:0}
        expected=Counter()
        for slug,x in group.items():
            src=p.LoadBoard(str(root/slug/(slug+'.kicad_pcb')))
            via.require_rule(root/slug,slug)
            via_gate(src,layout[slug])
            for z in src.Zones():
                fillsrc=z.GetFilledPolysList(z.GetLayer())
                ext={p.In1_Cu:'g1',p.In2_Cu:'g2'}[z.GetLayer()]
                for i in range(fillsrc.OutlineCount()):
                    path=fillsrc.Outline(i)
                    pts=[pos(path.CPoint(j)) for j in range(path.PointCount())]
                    fills[ext].append([[round(a+x,6),b] for a,b in pts])
            expected.update(features(src,slug[0]+'_' if x else '',x))
        actual=Counter(features(b))
        assert actual==expected,(name,list((actual-expected).items())[:3],list((expected-actual).items())[:3])
        if mod=='Tapage':via.require_rule(pcb(t,name).parent,name)
        summary['geometry_compared']=sum(actual.values())
        summary['via_audit']=via_gate(b,via.measure(b))
    drills={'PTH':[],'NPTH':[]}
    paste=[]
    masks={'gts':[],'gbs':[]}
    parts={}
    min_gap=100
    for f in b.GetFootprints():
        r=f.GetReference()
        pins=[]
        for a in f.Pads():
            x,y=pos(a.GetPosition())
            if a.IsOnLayer(p.F_Mask):masks['gts'].append([x,y])
            if a.IsOnLayer(p.B_Mask):masks['gbs'].append([x,y])
            assert not a.IsOnLayer(p.B_Paste),r
            if a.IsOnLayer(p.F_Paste):
                assert a.GetAttribute()==p.PAD_ATTRIB_SMD and not f.IsFlipped() and not f.IsDNP(),r
                pins.append([a.GetNumber(),x,y])
                paste.append([x,y])
                if name=='Tapage-M2':
                    bb=a.GetBoundingBox()
                    l,top=pos(bb.GetOrigin())
                    u,bot=pos(bb.GetEnd())
                    for edge,sign,ys in STATIONS:
                        for cy in ys:
                            dy=110-cy
                            gap=math.hypot(max(0,l-edge,edge-u),max(0,bot-dy-2.5,dy-top-2.5))
                            min_gap=min(min_gap,gap)
            dx,dy=(p.ToMM(v) for v in a.GetDrillSize())
            if dx and dy:
                kind='NPTH' if a.GetAttribute()==p.PAD_ATTRIB_NPTH else 'PTH'
                if round(a.GetOrientationDegrees())%180:dx,dy=dy,dx
                drills[kind].append([x,y,round(dx,6),round(dy,6)])
        if pins:
            assert r not in parts
            parts[r]=dict(pads=pins,xy=pos(f.GetPosition()),angle=f.GetOrientationDegrees()%360,
                          value=f.GetValue(),footprint=str(f.GetFPID().GetLibItemName()))
    for tr in b.GetTracks():
        if isinstance(tr,p.PCB_VIA):
            d=p.ToMM(tr.GetDrillValue())
            drills['PTH'].append([*pos(tr.GetPosition()),d,d])
    if name=='Tapage-M2':
        assert min_gap>1.5,min_gap
        summary['minimum_tab_to_smd_pad_mm']=round(min_gap,4)
    cuts=[]
    for edge in b.GetDrawings():
        if edge.GetLayer()!=p.Edge_Cuts:continue
        a,c=pos(edge.GetStart()),pos(edge.GetEnd())
        if edge.GetShape()==p.SHAPE_T_RECT:
            corners=[a,[c[0],a[1]],c,[a[0],c[1]]]
            cuts.extend(zip(corners,corners[1:]+corners[:1]))
        else:
            assert edge.GetShape()==p.SHAPE_T_SEGMENT
            cuts.append([a,c])
    (t/name/'audit.json').write_text(json.dumps(dict(summary=summary,parts=parts,paste=paste,
                                             drills=drills,cuts=cuts,masks=masks,fills=fills)))
    print(name,len(parts),'placements,',len(paste),'joints,',len(cuts),'outline segments',min_gap)

if __name__=='__main__':
    for name in jobs:audit(name,Path(sys.argv[1]))
