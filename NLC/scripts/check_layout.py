"""Verify revised local routes on native copper, including filled return planes.

Run with KiCad Python; --staged reviews candidates before publication.
"""
from pathlib import Path
import hashlib
import html
import json
import math
import sys
import pcbnew as p
from layout_constraints import point
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from boardkit.via_rules import measure,require_rule

ROOT=Path(__file__).resolve().parents[1]


def mm(q):return [p.ToMM(q.x)-60,p.ToMM(q.y)-40]


def vertex(q):return tuple(round(v,3) for v in q)


def edge(a,b):return tuple(sorted((vertex(a),vertex(b))))


def check(slug,staged=False):
    root=ROOT/'modules'/slug
    board_path=(ROOT/'tmp/layout-revision/work'/slug if staged else root)/'electronics'/(slug+'.kicad_pcb')
    b=p.LoadBoard(str(board_path));fps={f.GetReference():f for f in b.GetFootprints()}
    require_rule(board_path.parent,slug)
    solder_pad_vias=measure(b) # Independent of the DRC rule.
    assert not solder_pad_vias['offenders'],(slug,'vias in solder pads',solder_pad_vias['vias_in_smd_pads'],solder_pad_vias['offenders'][:10])
    spec=json.loads((root/'layout-constraints.json').read_text())
    design=json.loads((root/'design.json').read_text()) if (root/'design.json').exists() else {'parts':{}}
    tracks={};vias={};net_stats={}
    for t in b.GetTracks():
        net=t.GetNetname();stats=net_stats.setdefault(net,{'length_mm':0.,'vias':0})
        if isinstance(t,p.PCB_VIA):
            vias[net,vertex(mm(t.GetPosition()))]=t;stats['vias']+=1
        else:
            k=(net,b.GetLayerName(t.GetLayer()),edge(mm(t.GetStart()),mm(t.GetEnd())))
            tracks[k]=t;stats['length_mm']+=p.ToMM(t.GetLength())
    missing=[]
    for route in spec['local_routes']+spec.get('critical_routes',[]):
        for a,z in zip(route['points'],route['points'][1:]):
            track=tracks.get((route['net'],route['layer'],edge(a,z)))
            if track is None:
                # DSN/SES conversion can round a 0.5 micron coordinate to
                # either side of the dictionary's 1 micron bucket boundary.
                track=next((t for (net,layer,_),t in tracks.items()
                            if net==route['net'] and layer==route['layer'] and
                            any(math.dist(mm(t.GetStart()),s)<.002 and math.dist(mm(t.GetEnd()),e)<.002
                                for s,e in ((a,z),(z,a)))),None)
            if track is None or p.ToMM(track.GetWidth())<route['width']-.00001:missing.append(route)
    returns=[]
    for via in spec['ground_vias']:
        t=vias.get((via['net'],vertex(via['at'])))
        layers=[]
        if t:
            for layer in (p.F_Cu,p.B_Cu):
                if any(z.GetNetname()=='GND' and z.GetLayer()==layer and z.HitTestFilledArea(layer,t.GetPosition()) for z in b.Zones()):
                    layers.append(b.GetLayerName(layer))
        returns.append({'purpose':via['purpose'],'via_present':t is not None,'filled_ground_layers':layers})
    assert not missing,(slug,'local routes missing or changed',missing)
    assert all((v['net'],vertex(v['at'])) in vias for v in spec.get('critical_vias',[])),(slug,'critical via missing')
    assert all(r['via_present'] and 'F.Cu' in r['filled_ground_layers'] for r in returns),(slug,'return via lacks front ground fill',returns)
    measurements=[]
    for item in spec['bypass_connections']:
        power_pin=design['parts'].get(item['ic'],{}).get('supply_pins',{}).get(item['rail'])
        assert power_pin is None or power_pin==item['pin'],(slug,item,'bypass targets a tied logic input instead of the supply pin')
        icpad=next(a for a in fps[item['ic']].Pads() if a.GetNumber()==item['pin'])
        cappad=next(a for a in fps[item['capacitor']].Pads() if a.GetNetname()==item['rail'])
        length=math.dist(mm(icpad.GetPosition()),mm(cappad.GetPosition()))
        measurements.append({**item,'native_pad_distance_mm':round(length,4),
                             'direct_same_side_connection_verified':True})
        assert abs(length-item['supply_pad_distance_mm'])<.002,(slug,item,length)
    critical={net:{'length_mm':round(net_stats[net]['length_mm'],3),'vias':net_stats[net]['vias']} for net in spec['critical_nets']}
    if slug=='triple-sloth':assert all(d['vias']==0 for d in critical.values())
    if slug=='choral-generator':assert all(d['vias']==0 for n,d in critical.items() if n.endswith(('TIMEC','TANK')))
    for ref,(x,y,a) in spec['positions'].items():
        assert math.dist(mm(fps[ref].GetPosition()),[x,y])<.001,(slug,ref,'placement drift')
    result={'board_sha256':hashlib.sha256(board_path.read_bytes()).hexdigest(),
            'all_local_supply_and_return_tracks_preserved':True,
            'solder_pad_vias':solder_pad_vias,
            'all_fixed_critical_tracks_preserved':True,'bypass_connections':measurements,
            'return_vias':returns,'critical_nets':critical,'analogue_performance_measured':False}
    out=(ROOT/'tmp/layout-revision'/(slug+'-layout-check.json')) if staged else root/'validation/layout-checks.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(slug,'verified',len(measurements),'local bypass connections and',len(returns),'ground return vias',flush=True)
    # Native inspection plot: front projection, rear parts. Ground fills and
    # unrelated tracks are omitted so the reviewed local loops remain visible.
    xmin,ymin,xmax,ymax=1e9,1e9,-1e9,-1e9
    for drawing in b.GetDrawings():
        if drawing.GetLayer()==p.Edge_Cuts:
            bb=drawing.GetBoundingBox();xmin=min(xmin,p.ToMM(bb.GetX())-60);ymin=min(ymin,p.ToMM(bb.GetY())-40)
            xmax=max(xmax,p.ToMM(bb.GetRight())-60);ymax=max(ymax,p.ToMM(bb.GetBottom())-40)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{xmax-xmin+6}mm" height="{ymax-ymin+12}mm" viewBox="{xmin-3} {ymin-8} {xmax-xmin+6} {ymax-ymin+12}">',
         f'<rect x="{xmin-3}" y="{ymin-8}" width="{xmax-xmin+6}" height="{ymax-ymin+12}" fill="white"/>',
         f'<text x="{xmin}" y="{ymin-5}" font-family="sans-serif" font-size="{min(2,(xmax-xmin)/(len(slug)*.58))}">{html.escape(slug)}</text>',
         f'<text x="{xmin}" y="{ymin-2.5}" font-family="sans-serif" font-size="1.1">Native local routing</text>',
         f'<rect x="{xmin}" y="{ymin}" width="{xmax-xmin}" height="{ymax-ymin}" fill="#fafafa" stroke="#888" stroke-width=".1"/>']
    critical_set=set(spec['critical_nets'])
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA) or t.GetNetname() not in critical_set:continue
        a,z=mm(t.GetStart()),mm(t.GetEnd())
        svg.append(f'<path d="M{a[0]},{a[1]} L{z[0]},{z[1]}" stroke="#2773b8" stroke-width="{p.ToMM(t.GetWidth())}" fill="none"/>')
    for route in spec['local_routes']:
        color='#1a9868' if route['net']=='GND' else '#c3422f'
        points=' '.join(f'{x},{y}' for x,y in route['points'])
        svg.append(f'<polyline points="{points}" stroke="{color}" stroke-width=".3" fill="none"/>')
    highlighted={m['capacitor'] for m in measurements}
    for ref,f in fps.items():
        for pad in f.Pads():
            x,y=mm(pad.GetPosition());s=pad.GetSize();w,h=p.ToMM(s.x),p.ToMM(s.y)
            if round(pad.GetOrientationDegrees())%180==90:w,h=h,w
            color='#e9bb55' if ref in highlighted else '#c8c8c8'
            svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx=".1" fill="{color}" stroke="#777" stroke-width=".05"/>')
        if ref.startswith('U') or ref in highlighted:
            x,y=mm(f.GetPosition());svg.append(f'<text x="{x}" y="{y-.2}" font-family="sans-serif" font-size=".95" text-anchor="middle">{ref}</text>')
    for via in spec['ground_vias']:
        x,y=via['at'];svg.append(f'<circle cx="{x}" cy="{y}" r=".3" fill="white" stroke="#1a9868" stroke-width=".14"/>')
    svg.append(f'<text x="{xmin}" y="{ymax+2.5}" font-family="sans-serif" font-size="{min(1.1,(xmax-xmin)/20)}">Supply red / ground green / nets blue</text></svg>')
    plot=(ROOT/'tmp/layout-revision'/(slug+'-layout-review.svg')) if staged else root/'preview/layout-review.svg'
    plot.write_text('\n'.join(svg)+'\n')


if __name__=='__main__':
    staged='--staged' in sys.argv
    for slug in [s for s in sys.argv[1:] if s!='--staged']:check(slug,staged)
