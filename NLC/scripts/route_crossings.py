"""Replay explicitly reviewed layer crossings after importing a specific SES.

Coordinates are absolute native millimetres. Reject a different router session
and unexpected geometry; never infer or move a crossing automatically.
"""
import hashlib
import json
from pathlib import Path
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]

def xy(q):return tuple(round(p.ToMM(v),6) for v in (q.x,q.y))
def point(q):return p.VECTOR2I(*[round(v*1e6) for v in q])

def apply(board,slug,ses):
    source=ROOT/'modules'/slug/'layout-route-fixes.json'
    if not source.exists():return []
    fixes=json.loads(source.read_text());crossings=fixes.get('crossings',[])
    if not crossings:return []
    assert hashlib.sha256(Path(ses).read_bytes()).hexdigest()==fixes['ses_sha256'],'Review crossings for this new router session'
    changes=[]
    for crossing in crossings:
        for item in crossing['change_layer']:
            ends={tuple(item['from_mm']),tuple(item['to_mm'])}
            matches=[t for t in board.GetTracks() if not isinstance(t,p.PCB_VIA) and
                     t.GetNetname()==item['net'] and {xy(t.GetStart()),xy(t.GetEnd())}==ends]
            assert len(matches)==1,('Crossing track no longer matches',item,len(matches))
            track=matches[0];layer=board.GetLayerName(track.GetLayer())
            assert layer in (item['old_layer'],item['new_layer']),item
            assert abs(p.ToMM(track.GetWidth())-item['width_mm'])<1e-6
            if layer!=item['new_layer']:
                track.SetLayer(board.GetLayerID(item['new_layer']));track.SetLocked(True)
                changes.append({'action':'reviewed_layer_crossing',**item})
        for item in crossing['add_vias']:
            matches=[t for t in board.GetTracks() if isinstance(t,p.PCB_VIA) and xy(t.GetPosition())==tuple(item['at_mm'])]
            if matches:
                assert len(matches)==1
                via=matches[0]
                assert via.GetNetname()==item['net'] and abs(p.ToMM(via.GetDrillValue())-item['drill_mm'])<1e-6
                assert abs(p.ToMM(via.GetWidth(p.F_Cu))-item['diameter_mm'])<1e-6
                continue
            via=p.PCB_VIA(board);via.SetPosition(point(item['at_mm']))
            via.SetWidth(p.FromMM(item['diameter_mm']));via.SetDrill(p.FromMM(item['drill_mm']))
            via.SetViaType(p.VIATYPE_THROUGH);via.SetLayerPair(p.F_Cu,p.B_Cu)
            via.SetNetCode(board.FindNet(item['net']).GetNetCode());via.SetLocked(True);board.Add(via)
            changes.append({'action':'reviewed_crossing_via',**item})
        for item in crossing['add_tracks']:
            ends={tuple(item['from_mm']),tuple(item['to_mm'])}
            matches=[t for t in board.GetTracks() if not isinstance(t,p.PCB_VIA) and
                     t.GetNetname()==item['net'] and {xy(t.GetStart()),xy(t.GetEnd())}==ends and board.GetLayerName(t.GetLayer())==item['layer']]
            if matches:
                assert len(matches)==1 and abs(p.ToMM(matches[0].GetWidth())-item['width_mm'])<1e-6
                continue
            track=p.PCB_TRACK(board);track.SetStart(point(item['from_mm']));track.SetEnd(point(item['to_mm']))
            track.SetLayer(board.GetLayerID(item['layer']));track.SetWidth(p.FromMM(item['width_mm']))
            track.SetNetCode(board.FindNet(item['net']).GetNetCode());track.SetLocked(True);board.Add(track)
            changes.append({'action':'reviewed_crossing_connection',**item})
    return changes
