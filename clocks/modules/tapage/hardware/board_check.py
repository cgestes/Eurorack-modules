"""Audit the saved copper, stack, controls and exported panel tools. Run via boards.sh."""
import csv
import hashlib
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
report, maps, stack, drills = {}, {}, {}, []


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


centres = {r[0]: tuple(map(float,r[1:3])) for r in rows("Centres.csv")}
for name in ('Engine', 'Face'):
    board = p.LoadBoard(f'{name}/{name}.kicad_pcb')
    edges = [g for g in board.GetDrawings() if g.GetLayer()==p.Edge_Cuts]
    assert len(edges)==1 and edges[0].GetShape()==p.SHAPE_T_RECT
    eq(point(edges[0].GetStart()),(0,0))
    eq(point(edges[0].GetEnd()),(49.5,110))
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
        if net in ("RAW12","VIN","VSYS","+5V","+3V3"):
            w = p.ToMM(t.GetWidth())
            if net in ("RAW12","VIN","VSYS"):
                assert w >= .50
            r = rails.setdefault(net,{})
            r[w] = r.get(w,0)+t.GetLength()/1e6
    objects = maps[name] = {}
    slots, probes, bypass = [], {}, {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        assert ref not in objects
        back = ref in ('J3','J4','J101','J102')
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
                eq(xy,(46.7,23+index*4.4))
                assert pad.GetNetname()==['VIN','+5V','+3V3','GND','VSYS','BLANK_N','GATE_LAT','GATE_SCK'][index]
                probes[ref]=[pad.GetNetname(),*xy]
            if pad.GetAttribute()==p.PAD_ATTRIB_SMD:
                assert pad.IsOnLayer(p.F_Cu),ref
            if back:
                x,y = xy
                stack[ref,nr]=((49.5-x if name=='Engine' else x,y),pad.GetNetname())
            if ref.startswith('C') and pad.GetNetname()=='GND':
                gap = min(math.dist(xy,v) for v in vias)
                assert gap<1.5, (ref,gap)
                bypass[ref]=round(gap,4)
        objects[ref] = dict(box=box, back=back, pads=pads, value=f.GetValue())
        if name=='Face' and ref in centres and not back:
            x,y = point(f.GetPosition())
            if ref=='J103':
                assert pads['12'][1] < pads['1'][1] and f.GetOrientationDegrees()==90
                x,y = (box[0]+box[2])/2,(box[1]+box[3])/2
            else:
                if ref=='SW109':
                    x,y = x+7.5,y+2.5
                d = 9.5 if ref=='SW109' else 6.1 if ref.startswith('SW') else 6.4 if ref.startswith('J') else 1.5
                drills.append((*centres[ref],d,d))
            eq((x+.5,y+9.25),centres[ref])
    assert set(objects)=={r for r,o in expected.items() if o['board']==name}
    stats.update(footprints=len(objects), gnd_vias=len(vias), gnd_vias_per_cm2=round(len(vias)/54.45,3),
                 cap_ground_pad_to_via_mm=bypass,
                 supply_length_mm_by_width={n:{w:round(l,2) for w,l in r.items()} for n,r in rails.items()})
    assert len(slots)==(32 if name=='Face' else 0)
    assert len(probes)==(8 if name=='Engine' else 0)
    assert 5<=stats['gnd_vias_per_cm2']<=6
    stats.update(probe_net_xy_mm=probes, plated_slots=len(slots), min_slot_ratio=min(slots,default=None))
    report[name] = stats
    print(name,len(objects),'footprints,',stats['vias'],'vias, minimum hole to SMD',stats['tightest_hole_to_smd_pad_mm'],'mm')

for a,pin,net,b in rows('Stack.csv'):
    src,s = stack[a,pin]
    dst,t = stack[b,pin]
    eq(src,dst)
    eq(dst,(centres[b][0]-.5,33.55+2.54*(int(pin)-1)))
    assert s==net==t,(a,b,pin,net,s,t)
assert len(stack)==64
report['matched_stack_pins']=32

panel = p.LoadBoard('Panel/Panel.kicad_pcb')
window = []
outlines = 0
for g in panel.GetDrawings():
    if g.GetLayer()!=p.Edge_Cuts:
        continue
    a,b = (point(x,50,50) for x in (g.GetStart(),g.GetEnd()))
    if g.GetShape()==p.SHAPE_T_RECT:
        eq(a,(0,0))
        eq(b,(50.5,128.5))
        outlines+=1
    else:
        window.extend((a,b))
assert outlines==1
xs,ys=zip(*window)
bounds = min(xs),min(ys),max(xs),max(ys)
eq(bounds,(7.25,12.15,43.25,41.15))
eq(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2),centres['AA'])
assert centres['SW109'][0]==centres['AA'][0]==25.25
assert len(drills)==29
drills.extend((x,y,5.,3.25) for x in (7.5,43.06) for y in (3.,125.5))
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
report['Panel']=dict(display_bounds_mm=bounds,matched_drills=len(actual))
print('All 32 stack connections, 29 controls and indicators, four slots and LCD alignment passed.')
report['sha256'] = {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path('.').glob('*/*.kicad_*'))
                    if f.suffix in ('.kicad_sch','.kicad_pcb','.kicad_dru','.kicad_pro')}
Path('checks/layout.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
(temp/'map.json').write_text(json.dumps(maps))
