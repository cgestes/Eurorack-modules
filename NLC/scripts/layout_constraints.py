"""Apply reviewed placement and fixed local routing to a newly placed board."""
from pathlib import Path
import json
import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]


def point(q):
    return p.VECTOR2I(p.FromMM(q[0]+60), p.FromMM(q[1]+40))


def apply_constraints(board, slug):
    file = ROOT/'modules'/slug / 'layout-constraints.json'
    if not file.exists():
        return False
    spec = json.loads(file.read_text())
    fps = {f.GetReference():f for f in board.GetFootprints()}
    assert set(fps)==set(spec['positions']), 'Placement constraints do not match the schematic component set'
    assert not list(board.GetTracks()), 'Apply placement constraints before routing'
    for ref,(x,y,angle) in spec['positions'].items():
        f=fps[ref];f.SetOrientationDegrees(angle);f.SetPosition(point((x,y)))
        for pad in f.Pads():
            pad.SetLocalZoneConnection(p.ZONE_CONNECTION_INHERITED)
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH,p.PAD_ATTRIB_NPTH):
                layers=pad.GetLayerSet();layers.AddLayer(p.F_Mask);layers.AddLayer(p.B_Mask);pad.SetLayerSet(layers)
    nets={a.GetNetname():a.GetNetCode() for f in fps.values() for a in f.Pads()}
    for route in spec['local_routes']+spec.get('critical_routes',[]):
        for start,end in zip(route['points'],route['points'][1:]):
            t=p.PCB_TRACK(board);t.SetStart(point(start));t.SetEnd(point(end));t.SetWidth(p.FromMM(route['width']))
            t.SetLayer(p.B_Cu if route['layer']=='B.Cu' else p.F_Cu);t.SetNetCode(nets[route['net']]);t.SetLocked(True);board.Add(t)
    for via in spec['ground_vias']+spec.get('critical_vias',[]):
        t=p.PCB_VIA(board);t.SetPosition(point(via['at']));t.SetWidth(p.FromMM(.6));t.SetDrill(p.FromMM(.3))
        t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(p.F_Cu,p.B_Cu);t.SetNetCode(nets[via['net']]);t.SetLocked(True);board.Add(t)
    for cap in spec['bypass_connections']:
        for pad in fps[cap['capacitor']].Pads():
            if pad.GetNetname()=='GND':pad.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
    # Keep reviewed, redundant-thermal corrections through fresh placement.
    # Required bypass returns must keep their direct plane connection.
    protected={cap['capacitor'] for cap in spec['bypass_connections']}
    for ref,overrides in spec.get('pad_zone_connections',{}).items():
        assert set(overrides)<=set(pad.GetNumber() for pad in fps[ref].Pads()), (ref,'Unknown pad override')
        for pad in fps[ref].Pads():
            if pad.GetNumber() not in overrides:continue
            mode=overrides[pad.GetNumber()]
            assert mode in (p.ZONE_CONNECTION_FULL,p.ZONE_CONNECTION_THERMAL,p.ZONE_CONNECTION_NONE)
            assert not (ref in protected and pad.GetNetname()=='GND') or mode==p.ZONE_CONNECTION_FULL, 'Keep bypass ground directly connected to its plane'
            pad.SetLocalZoneConnection(mode)
    board.BuildConnectivity()
    return True
