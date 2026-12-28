"""Audit the saved copper, rear header, controls and exported panel tools. Run via boards.sh."""
import csv
import hashlib
import heapq
from collections import defaultdict
import json
import math
import re
import sys
from pathlib import Path
import pcbnew as p
here = Path(__file__).resolve()
if len(here.parents) > 4:  # The order build runs a copy and sets PYTHONPATH.
    sys.path.insert(0, str(here.parents[4] / "tools"))
from boardkit import via_rules

temp = Path(sys.argv[1])
expected = json.loads(Path("checks/expected.json").read_text())
report, maps, drills = {}, {}, []


def point(pos, x0=60, y0=40):
    return round(p.ToMM(pos.x)-x0, 5), round(p.ToMM(pos.y)-y0, 5)


def courtyard(f):
    g = [a for a in f.GraphicalItems() if a.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
    boxes = [a.GetBoundingBox() for a in (g or list(f.Pads()))]
    return [round(p.ToMM(op(getattr(a, fn)() for a in boxes))-offset, 4)
            for op, fn, offset in [(min,'GetX',60),(min,'GetY',40),
                                   (max,'GetRight',60),(max,'GetBottom',40)]]


def eq(pt, target):
    assert math.dist(pt, target) < .001, (pt, target)


def rows(file):
    with open(file) as data:
        return list(csv.reader(data))[1:]


centres = {r[0]: tuple(map(float,r[2:4])) for r in rows("Centres.csv")}
for name in ('Nocturne',):
    board = p.LoadBoard(f'{name}/{name}.kicad_pcb')
    edges = [g for g in board.GetDrawings() if g.GetLayer()==p.Edge_Cuts]
    assert len(edges)==1 and edges[0].GetShape()==p.SHAPE_T_RECT
    eq(point(edges[0].GetStart()),(0,0))
    eq(point(edges[0].GetEnd()),(39.3,110))
    assert board.GetCopperLayerCount()==4
    assert {z.GetLayer() for z in board.Zones() if z.GetNetname()=='GND' and z.IsFilled()}=={p.In1_Cu,p.In2_Cu}
    via_rules.require_rule(name, name)
    stats = via_rules.measure(board)
    assert not stats["offenders"], stats
    vias = [point(t.GetPosition()) for t in board.GetTracks()
            if isinstance(t,p.PCB_VIA) and t.GetNetname()=='GND']
    rails = {}
    for t in board.GetTracks():
        if isinstance(t,p.PCB_VIA):
            continue
        assert t.GetLayer()!=p.In1_Cu
        net = t.GetNetname()
        if net in ("V3","V5","+5V","+3V3"):
            w = p.ToMM(t.GetWidth())
            assert w>=.15
            r = rails.setdefault(net,{})
            r[w] = r.get(w,0)+t.GetLength()/1e6
    objects = maps[name] = {}
    slots, probes, bypass = [], {}, {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        assert ref not in objects
        back = ref in centres
        assert f.IsFlipped()==back,ref
        box = courtyard(f)
        pads = {}
        for pad in f.Pads():
            nr = pad.GetNumber()
            xy = point(pad.GetPosition())
            pads[nr] = xy
            dx,dy = pad.GetDrillSize().x,pad.GetDrillSize().y
            if dx!=dy and pad.GetAttribute()!=p.PAD_ATTRIB_NPTH:
                assert min(dx,dy)>0 and max(dx,dy)>=2*min(dx,dy),ref
                slots.append(max(dx,dy)/min(dx,dy))
            if ref.startswith('TP'):
                assert pad.IsOnLayer(p.F_Mask) and not pad.IsOnLayer(p.F_Paste)
                index=int(ref[2:])-1
                eq(xy,(3+6.65*index,105.45))
                assert pad.GetNetname()==['GND','V5','V3','IO0','ADC0','X0'][index]
                probes[ref]=[pad.GetNetname(),*xy]
            if pad.GetAttribute()==p.PAD_ATTRIB_SMD:
                assert pad.IsOnLayer(p.F_Cu),ref
            if ref.startswith('C') and pad.GetNetname()=='GND':
                gap = min(math.dist(xy,v) for v in vias)
                assert gap<1.5, (ref,gap)
                bypass[ref]=round(gap,4)
        objects[ref] = dict(box=box, back=back, pads=pads, value=f.GetValue())
        if ref in centres:
            x,y = point(f.GetPosition())
            if ref.startswith('J'):
                eq(pads['S'],(x,y-6.48))
                eq(pads['T'],(x,y+4.92))
                assert any(pad.GetAttribute()==p.PAD_ATTRIB_NPTH and point(pad.GetPosition())==(x,y) for pad in f.Pads())
                d=6.4
            else:
                x-=1.27
                eq(pads['1'],(x+1.27,y))
                eq(pads['2'],(x-1.27,y))
                d=3.3
            eq((39.8-x,y+9.25),centres[ref])
            drills.append((*centres[ref],d,d))
        if ref=='J1':
            for i in range(26):
                eq(pads[str(i+1)],(26.1+(i%2-.5)*2.54,77.75+(i//2-6)*2.54))
    labels = {g.GetText():point(g.GetPosition()) for g in board.GetDrawings()
              if g.GetLayer()==p.F_SilkS and isinstance(g,p.PCB_TEXT)}
    for net,x,y in probes.values():
        eq(labels[net],(x,y+2.65))
    # Follow the same-side tracks from each IC power pin to its own cap,
    # and from both ground pads to their nearest connected plane vias.
    graph=defaultdict(lambda:defaultdict(dict))
    for tr in board.GetTracks():
        if isinstance(tr,p.PCB_VIA) or tr.GetLayer()!=p.F_Cu:
            continue
        a,b=point(tr.GetStart()),point(tr.GetEnd())
        graph[tr.GetNetname()][a][b]=graph[tr.GetNetname()][b][a]=math.dist(a,b)
    def path(net,source,targets):
        adj=graph[net]
        queue=[(math.dist(source,a),a) for a in adj if math.dist(source,a)<.075]
        heapq.heapify(queue)
        seen=set()
        while queue:
            cost,a=heapq.heappop(queue)
            if a in seen:continue
            seen.add(a)
            gap=min(math.dist(a,t) for t in targets)
            if gap<.075:return round(cost+gap,4)
            for dst,d in adj[a].items():
                if dst not in seen:heapq.heappush(queue,(cost+d,dst))
        raise AssertionError((net,source,'no same-side path'))
    loops=stats['bypass_routes_mm']={}
    for i,rail in enumerate(['V3','V5','V5','V3'],1):
        ref='U'+str(i)
        cap='C'+str(i+2)
        power,ground=('4','11') if i==4 else ('14','7')
        ic=objects[ref]['pads']
        dec=objects[cap]['pads']
        lengths=[path(rail,ic[power],[dec['1']]),path('GND',dec['2'],vias),path('GND',ic[ground],vias)]
        loops[ref]=dict(rail=rail,supply_pin=power,cap=cap,supply=lengths[0],cap_return=lengths[1],ic_return=lengths[2])
        print(ref,cap,rail,lengths)
        assert lengths[0]<2.5 and lengths[1]<1.5 and lengths[2]<3,(ref,lengths)
    assert set(objects)=={r for r,o in expected.items() if o['board']==name}
    stats.update(footprints=len(objects), gnd_vias=len(vias), gnd_vias_per_cm2=round(len(vias)/43.23,3),
                 cap_ground_pad_to_via_mm=bypass,
                 supply_length_mm_by_width={n:{w:round(l,2) for w,l in r.items()} for n,r in rails.items()})
    assert len(slots)==45
    assert len(probes)==6
    assert 5<=stats['gnd_vias_per_cm2']<=6
    stats.update(probe_net_xy_mm=probes, plated_slots=len(slots), min_slot_ratio=min(slots,default=None))
    report[name] = stats
    print(name,len(objects),'footprints,',stats['vias'],'vias, minimum hole to SMD',stats['tightest_hole_to_smd_pad_mm'],'mm')

panel = p.LoadBoard('Panel/Panel.kicad_pcb')

outlines = 0
for g in panel.GetDrawings():
    if g.GetLayer()!=p.Edge_Cuts:
        continue
    a,b = (point(x,50,50) for x in (g.GetStart(),g.GetEnd()))
    if g.GetShape()==p.SHAPE_T_RECT:
        eq(a,(0,0))
        eq(b,(40.3,128.5))
        outlines+=1
    else: raise AssertionError('Unexpected cut')
assert outlines==1
assert len(drills)==21
drills.extend((x,y,5.,3.25) for x in (7.5,32.9) for y in (3.,125.5))
tools,actual={},[]
for line in (temp/'Panel-NPTH.drl').read_text().splitlines():
    if line.startswith('T'):
        tool,_,d=line.partition('C')
        if d:
            tools[tool]=float(d)
    if line.startswith('X'):
        coords = re.findall(r'X([.0-9]+)Y-([.0-9]+)',line)
        x,y=map(float,coords[0])
        u,v=map(float,coords[-1])
        actual.append(tuple(round(i,4) for i in ((x+u)/2-50,(y+v)/2-50,tools[tool]+abs(u-x),tools[tool]+abs(v-y))))
assert sorted(actual)==sorted(drills),set(actual)^set(drills)
report['Panel']=dict(matched_drills=len(actual))
print('15 jacks, 6 lamp centres, 4 panel slots and all 26 header pad positions passed.')
report['sha256'] = {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path('.').glob('*/*.kicad_*'))
                    if f.suffix in ('.kicad_sch','.kicad_pcb','.kicad_dru','.kicad_pro')}
Path('checks/layout.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
(temp/'map.json').write_text(json.dumps(maps))
