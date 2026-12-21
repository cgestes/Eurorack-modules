"""Correct specific native-DRC router artefacts, then require another DRC.

No exclusions or weaker rules are introduced. Supply bypass connections stay
fixed. Reported redundant stubs and stranded thermals may be removed only when
the board has no unrouted connections; every change is recorded for review.
"""
from pathlib import Path
import json
import hashlib
import sys
import pcbnew as p
from apply_layout import directory, restore_rules, REMOVED, ROOT


def key(v):return (v.x,v.y)


def main(slug,native=False):
    file=(ROOT/slug/'electronics' if native else directory(slug))/(slug+'.kicad_pcb')
    project_bytes=file.with_suffix('.kicad_pro').read_bytes()
    report=ROOT/slug/'validation/pcb-drc.json' if native else ROOT/'tmp/layout-revision'/(slug+'-drc.json')
    d=json.loads(report.read_text());b=p.LoadBoard(str(file));log=[]
    spec=json.loads((ROOT/slug/'layout-constraints.json').read_text())
    protected_caps={x['capacitor'] for x in spec['bypass_connections']}
    pads={a.m_Uuid.AsString():(f,a) for f in b.GetFootprints() for a in f.Pads()}
    tracks={t.m_Uuid.AsString():t for t in b.GetTracks()}
    for violation in d['violations']:
        if violation['type']=='starved_thermal':
            assert not d['unconnected_items'],'Check complete routing before removing redundant thermals'
            for item in violation['items']:
                if item['uuid'] not in pads:continue
                f,a=pads[item['uuid']]
                assert f.GetReference() not in protected_caps,'Never disconnect a bypass ground pad from its plane'
                a.SetLocalZoneConnection(p.ZONE_CONNECTION_NONE)
                log.append({'action':'remove_stranded_thermal','reference':f.GetReference(),'pad':a.GetNumber()})
        elif violation['type']=='track_dangling':
            assert not d['unconnected_items'],'Inspect an incompletely routed board manually'
            for item in violation['items']:
                t=tracks.get(item['uuid'])
                if t is None:continue
                assert not t.IsLocked() and p.ToMM(t.GetLength())<2,'Inspect substantial/fixed dangling tracks manually'
                log.append({'action':'remove_router_stub','net':t.GetNetname(),
                            'from_mm':[p.ToMM(v) for v in key(t.GetStart())],
                            'to_mm':[p.ToMM(v) for v in key(t.GetEnd())]})
                REMOVED.append(t);b.Remove(t)
    if any(v['type']=='copper_edge_clearance' for v in d['violations']):
        bounds=b.GetBoardEdgesBoundingBox()
        x,y,w,h=[p.ToMM(v) for v in (bounds.GetX(),bounds.GetY(),bounds.GetWidth(),bounds.GetHeight())]
        radius={}
        for t in b.GetTracks():
            for q in ([t.GetPosition()] if isinstance(t,p.PCB_VIA) else [t.GetStart(),t.GetEnd()]):
                radius[key(q)]=max(radius.get(key(q),0),p.ToMM(t.GetWidth())/2)
        moved={}
        for old,r in radius.items():
            xx,yy=map(p.ToMM,old)
            nx=min(max(xx,x+r+.31),x+w-r-.31);ny=min(max(yy,y+r+.31),y+h-r-.31)
            if abs(nx-xx)>1e-6 or abs(ny-yy)>1e-6:
                moved[old]=p.VECTOR2I(p.FromMM(nx),p.FromMM(ny))
                log.append({'action':'move_edge_vertex','from_mm':[xx,yy],'to_mm':[nx,ny]})
        for t in b.GetTracks():
            endpoints=[t.GetPosition()] if isinstance(t,p.PCB_VIA) else [t.GetStart(),t.GetEnd()]
            if any(key(q) in moved for q in endpoints):
                assert not t.IsLocked(),'Review an edge correction that would change a fixed local connection'
            if isinstance(t,p.PCB_VIA):
                if key(t.GetPosition()) in moved:t.SetPosition(moved[key(t.GetPosition())])
            else:
                for get,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                    if key(get()) in moved:setter(moved[key(get())])
    corrections=ROOT/slug/'layout-route-fixes.json'
    if corrections.exists():
        fixes=json.loads(corrections.read_text())
        assert hashlib.sha256(file.with_suffix('.ses').read_bytes()).hexdigest()==fixes['ses_sha256'],'Review coordinate corrections for this new router session'
        for correction in fixes.get('track_widths',[]):
            for t in b.GetTracks():
                if isinstance(t,p.PCB_VIA) or t.GetNetname()!=correction['net'] or b.GetLayerName(t.GetLayer())!=correction['layer']:continue
                if abs(p.ToMM(t.GetWidth())-correction['width_mm'])<1e-6:continue
                assert not t.IsLocked()
                t.SetWidth(p.FromMM(correction['width_mm']));log.append({'action':'reviewed_trace_width',**correction})
        for correction in fixes.get('vertices',[]):
            old=tuple(p.FromMM(v) for v in correction['from_mm']);new=p.VECTOR2I(*[p.FromMM(v) for v in correction['to_mm']])
            count=0
            for t in b.GetTracks():
                if t.GetNetname()!=correction['net'] or isinstance(t,p.PCB_VIA):continue
                for get,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                    if key(get())==old:
                        assert not t.IsLocked();setter(new);count+=1
            if count:log.append({'action':'reviewed_vertex','endpoints_updated':count,**correction})
    p.SaveBoard(str(file),b)
    if native:file.with_suffix('.kicad_pro').write_bytes(project_bytes)
    else:restore_rules(slug)
    out=ROOT/slug/'validation/layout-cleanup.json' if native else ROOT/'tmp/layout-revision'/(slug+'-cleanup.json')
    previous=json.loads(out.read_text()) if out.exists() else []
    out.write_text(json.dumps(previous+log,indent=2)+'\n')
    print(slug,'applied',len(log),'specific DRC corrections; recheck required')


if __name__=='__main__':
    for slug in [s for s in sys.argv[1:] if s!='--native']:main(slug,'--native' in sys.argv)
