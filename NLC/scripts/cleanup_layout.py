"""Correct specific native-DRC router artefacts, then require another DRC.

No exclusions or weaker rules are introduced. Supply bypass connections stay
fixed. Reported redundant stubs and stranded thermals may be removed only when
the board has no unrouted connections; every change is recorded for review.
"""
from pathlib import Path
import json
import hashlib
import math
import sys
import pcbnew as p
from apply_layout import directory, restore_rules, REMOVED, ROOT


def key(v):return (v.x,v.y)


def main(slug,native=False):
    file=(ROOT/'modules'/slug/'electronics' if native else directory(slug))/(slug+'.kicad_pcb')
    project_bytes=file.with_suffix('.kicad_pro').read_bytes()
    report=ROOT/'modules'/slug/'validation/pcb-drc.json' if native else ROOT/'tmp/layout-revision'/(slug+'-drc.json')
    d=json.loads(report.read_text());b=p.LoadBoard(str(file));log=[]
    from route_crossings import apply as apply_crossings
    log+=apply_crossings(b,slug,file.with_suffix('.ses'))
    spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text())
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
        edge_items={i['uuid'] for v in d['violations'] if v['type']=='copper_edge_clearance' for i in v['items']}
        affected=set()
        for t in b.GetTracks():
            if t.m_Uuid.AsString() in edge_items:
                affected.update(key(q) for q in ([t.GetPosition()] if isinstance(t,p.PCB_VIA) else [t.GetStart(),t.GetEnd()]))
        bounds=b.GetBoardEdgesBoundingBox()
        x,y,w,h=[p.ToMM(v) for v in (bounds.GetX(),bounds.GetY(),bounds.GetWidth(),bounds.GetHeight())]
        radius={}
        for t in b.GetTracks():
            width=t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth()
            for q in ([t.GetPosition()] if isinstance(t,p.PCB_VIA) else [t.GetStart(),t.GetEnd()]):
                radius[key(q)]=max(radius.get(key(q),0),p.ToMM(width)/2)
        moved={}
        for old,r in radius.items():
            if old not in affected:continue
            xx,yy=map(p.ToMM,old)
            # The edge bounding box includes the drawing stroke. Leave an
            # extra 0.03 mm beyond the 0.30 mm copper-to-outline rule.
            nx=min(max(xx,x+r+.33),x+w-r-.33);ny=min(max(yy,y+r+.33),y+h-r-.33)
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
    corrections=ROOT/'modules'/slug/'layout-route-fixes.json'
    if corrections.exists():
        fixes=json.loads(corrections.read_text())
        assert hashlib.sha256(file.with_suffix('.ses').read_bytes()).hexdigest()==fixes['ses_sha256'],'Review coordinate corrections for this new router session'
        for correction in fixes.get('ground_returns',[]):
            old_mm=correction['from_mm'];new_mm=correction['to_mm']
            assert math.dist(old_mm,new_mm)<=.25,'Review substantial return-loop changes separately'
            old=tuple(p.FromMM(v) for v in old_mm);new=p.VECTOR2I(*[p.FromMM(v) for v in new_mm])
            old_local=[round(v-o,5) for v,o in zip(old_mm,(60,40))]
            new_local=[round(v-o,5) for v,o in zip(new_mm,(60,40))]
            via=next(v for v in spec['ground_vias'] if v['purpose']==correction['purpose'])
            assert via['net']=='GND' and via['at'] in (old_local,new_local)
            local=next(r for r in spec['local_routes'] if r['purpose']==correction['purpose'])
            assert local['net']=='GND' and len(local['points'])==2
            anchor=next(q for q in local['points'] if q not in (old_local,new_local))
            assert math.dist(anchor,new_local)<=math.dist(anchor,old_local),'Do not lengthen this local ground return'
            moved=0
            for t in b.GetTracks():
                if t.GetNetname()!='GND':continue
                if isinstance(t,p.PCB_VIA):
                    if key(t.GetPosition())==old:t.SetPosition(new);moved+=1
                else:
                    for get,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                        if key(get())==old:setter(new);moved+=1
            via['at']=new_local
            local['points']=[new_local if q==old_local else q for q in local['points']]
            if moved:log.append({'action':'reviewed_shorter_ground_return','endpoints_updated':moved,**correction})
        for correction in fixes.get('track_widths',[]):
            for t in b.GetTracks():
                if isinstance(t,p.PCB_VIA) or t.GetNetname()!=correction['net'] or b.GetLayerName(t.GetLayer())!=correction['layer']:continue
                if abs(p.ToMM(t.GetWidth())-correction['width_mm'])<1e-6:continue
                assert not t.IsLocked()
                t.SetWidth(p.FromMM(correction['width_mm']));log.append({'action':'reviewed_trace_width',**correction})
        for correction in fixes.get('vertices',[]):
            # FromMM truncates: 64.6475 mm becomes 64647499 nm and silently
            # misses the vertex. Round, and refuse a correction that matches nothing.
            old=tuple(round(v*1e6) for v in correction['from_mm']);new=p.VECTOR2I(*[round(v*1e6) for v in correction['to_mm']])
            count=0
            for t in b.GetTracks():
                if t.GetNetname()!=correction['net']:continue
                if isinstance(t,p.PCB_VIA):
                    if correction.get('move_via') and key(t.GetPosition())==old:
                        assert not t.IsLocked();t.SetPosition(new);count+=1
                    continue
                for get,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                    if key(get())==old:
                        assert not t.IsLocked();setter(new);count+=1
            if not count:
                # Already applied by an earlier cleanup pass, or a wrong coordinate.
                assert any(t.GetNetname()==correction['net'] and not isinstance(t,p.PCB_VIA) and key(new) in (key(t.GetStart()),key(t.GetEnd()))
                           for t in b.GetTracks()),('Vertex correction matches no track',correction)
            if count:log.append({'action':'reviewed_vertex','endpoints_updated':count,**correction})
    p.SaveBoard(str(file),b)
    (ROOT/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    if native:file.with_suffix('.kicad_pro').write_bytes(project_bytes)
    else:restore_rules(slug)
    out=ROOT/'modules'/slug/'validation/layout-cleanup.json' if native else ROOT/'tmp/layout-revision'/(slug+'-cleanup.json')
    previous=json.loads(out.read_text()) if out.exists() else []
    out.write_text(json.dumps(previous+log,indent=2)+'\n')
    print(slug,'applied',len(log),'specific DRC corrections; recheck required')


if __name__=='__main__':
    for slug in [s for s in sys.argv[1:] if s!='--native']:main(slug,'--native' in sys.argv)
