"""KiCad-native placement, router exchange and mechanical verification.

Run with KiCad's bundled Python. Coordinates are front view, in panel mm.
The deterministic placer keeps rear courtyards clear of control solder pads.
"""
from pathlib import Path
import json, math, sys, shutil, xml.etree.ElementTree as ET
import pcbnew as p
from layout_constraints import apply_constraints
from via_rules import write_rule

ROOT=Path(__file__).resolve().parents[1]
SHARE=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport')
ORIGIN=(60,40)
def v(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def pos(x,y):return v(x+60,y+40)
def xy(a):return p.ToMM(a.x)-60,p.ToMM(a.y)-40
def box(a):return (p.ToMM(a.GetX()),p.ToMM(a.GetY()),p.ToMM(a.GetRight()),p.ToMM(a.GetBottom()))
def expand(a,d):return a[0]-d,a[1]-d,a[2]+d,a[3]+d
def intersects(a,b):return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]
def translated(a,x,y):return a[0]+x,a[1]+y,a[2]+x,a[3]+y

def control_fab_label(f):
    name=str(f.GetFPID().GetLibItemName())
    if not name.startswith(('Alpha_RD901F','Thonkiconn')):return
    if any(isinstance(g,p.PCB_TEXT) and g.GetText()=='${REFERENCE}' for g in f.GraphicalItems()):return
    t=p.PCB_TEXT(f);t.SetText('${REFERENCE}');t.SetLayer(p.F_Fab)
    t.SetPosition(f.GetPosition()+v(0,-2.8 if name.startswith('Thonkiconn') else 0))
    t.SetTextSize(v(.9,.9));t.SetTextThickness(p.FromMM(.15));f.Add(t)

def rules(slug):
    # pcbnew's standalone board writer otherwise emits its default project rules.
    file=ROOT/slug/'electronics'/(slug+'.kicad_pro');d=json.loads(file.read_text())
    d.setdefault('board',{}).setdefault('design_settings',{}).setdefault('rules',{}).update({'min_clearance':.2,'min_track_width':.2,'min_copper_edge_clearance':.3,'min_hole_clearance':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_silk_clearance':.15,'min_text_thickness':.15})
    constraints=ROOT/slug/'layout-constraints.json'
    if constraints.exists():d['board']['design_settings']['rules'].update(json.loads(constraints.read_text())['native_design_rules'])
    file.write_text(json.dumps(d,indent=2)+'\n')
    write_rule(file.parent,slug)

def customs(out):
    dest=out/'Arcore.pretty';dest.mkdir(exist_ok=True)
    for name in ('Alpha_RD901F_A1848','Thonkiconn_PJ301M12'):
        shutil.copyfile(ROOT/'bongo-fury/electronics/Bongo.pretty'/(name+'.kicad_mod'),dest/(name+'.kicad_mod'))
    spline=(dest/'Alpha_RD901F_A1848.kicad_mod').read_text().replace('Alpha_RD901F_A1848','Alpha_RD901F_A4729').replace('Alpha RD901F-40-15R1-B100K-00D / Tayda A-1848 drawing SLH-21-433. Origin = shaft. Pin 1 CCW, 3 CW.','Alpha RD901F-40-15K-B100K / Tayda A-4729. Alpha series drawing RD901F-40-00D: 2.5mm signal pitch at y=7.5, bracket centres x=+/-4.8 (11.4mm outside slot span). 6mm T18 spline, 10mm seat. Origin=shaft; pin 1 CCW, 3 CW.')
    (dest/'Alpha_RD901F_A4729.kicad_mod').write_text(spline)
    for name in ('Alpha_RD901F_A1848','Alpha_RD901F_A4729','Thonkiconn_PJ301M12'):
        fp=p.FootprintLoad(str(dest),name);control_fab_label(fp);p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),fp)
    f=p.FOOTPRINT(None);f.SetFPID(p.LIB_ID('Arcore','Toggle_SPDT_4.7mm'));f.SetAttributes(p.FP_THROUGH_HOLE)
    f.SetReference('REF**');f.SetValue('MTS-102 / MTS-103')
    f.SetLibDescription('Tayda A-4567 ON-ON / A-5108 ON-OFF-ON drawing. M6 bushing; 4.7mm pitch; 2.4 x 1.2mm slots. Body height 9.5mm.')
    for layer,x0,y0,x1,y1 in [(p.F_Fab,-3.95,-6.6,3.95,6.6),(p.F_CrtYd,-4.2,-6.85,4.2,6.85)]:
        s=p.PCB_SHAPE(f);s.SetShape(p.SHAPE_T_RECT);s.SetStart(v(x0,y0));s.SetEnd(v(x1,y1));s.SetWidth(p.FromMM(.05));s.SetLayer(layer);f.Add(s)
    for n,y in enumerate((-4.7,0,4.7),1):
        a=p.PAD(f);a.SetNumber(str(n));a.SetPosition(v(0,y));a.SetSize(v(3.2,2));a.SetDrillSize(v(2.4,1.2));a.SetDrillShape(p.PAD_DRILL_SHAPE_OBLONG);a.SetShape(p.PAD_SHAPE_OVAL);a.SetAttribute(p.PAD_ATTRIB_PTH)
        ls=p.LSET.AllCuMask();ls.AddLayer(p.F_Mask);ls.AddLayer(p.B_Mask);a.SetLayerSet(ls);f.Add(a)
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),f)
    for file in dest.glob('*.kicad_mod'):file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
    diode=p.FootprintLoad(str(SHARE/'footprints/Diode_SMD.pretty'),'D_MiniMELF')
    diode.SetFPID(p.LIB_ID('Arcore','D_MiniMELF_AssemblyOnly'))
    for g in list(diode.GraphicalItems()):
        if g.GetLayer()==p.F_SilkS:diode.Remove(g)
    diode.SetLibDescription('KiCad D_MiniMELF copper/courtyard; silkscreen omitted at tight IC corner. Use fabrication drawing for polarity.')
    p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),diode)
    ns16=p.FootprintLoad(str(SHARE/'footprints/Package_SO.pretty'),'SOIC-16W_5.3x10.2mm_P1.27mm')
    ns16.SetFPID(p.LIB_ID('Arcore','SOIC-16W_5.3x10.2mm_P1.27mm_NoPaste'))
    for pad in ns16.Pads():
        ls=pad.GetLayerSet();ls.RemoveLayer(p.F_Paste);ls.RemoveLayer(p.B_Paste);pad.SetLayerSet(ls)
    ns16.SetLibDescription('TI SO-16-208mil (CD40193BNSR) without stencil paste apertures for manual hand soldering after bottom SMT reflow.')
    p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),ns16)

def courtyard(f):
    rects=[box(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd,p.B_CrtYd)]
    if not rects:rects=[box(a.GetBoundingBox()) for a in f.Pads()]
    return min(r[0] for r in rects),min(r[1] for r in rects),max(r[2] for r in rects),max(r[3] for r in rects)

def place(slug):
    root=ROOT/slug;out=root/'electronics';d=json.loads((root/'design.json').read_text());customs(out)
    nl=ET.parse(out/(slug+'.net')).getroot();comps={c.attrib['ref']:c for c in nl.findall('./components/comp')}
    b=p.BOARD();b.SetCopperLayerCount(2);b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6));b.SetFileName(str(out/(slug+'.kicad_pcb')))
    tb=p.TITLE_BLOCK();tb.SetTitle(d['name']+' / MODUL.ARCORE');tb.SetRevision('A0 engineering prototype');b.SetTitleBlock(tb)
    pads={};netrefs={}
    for net in nl.findall('./nets/net'):
        n=p.NETINFO_ITEM(b,net.attrib['name']);b.Add(n);netrefs[n.GetNetname()]=[]
        for node in net.findall('node'):
            pads[(node.attrib['ref'],node.attrib['pin'])]=n;netrefs[n.GetNetname()].append(node.attrib['ref'])
    fps={};ctrl={c['ref']:c for c in d['controls']}
    for ref,info in d['parts'].items():
        lib,name=info['footprint'].split(':');f=p.FootprintLoad(str(out/'Arcore.pretty' if lib=='Arcore' else SHARE/'footprints'/(lib+'.pretty')),name)
        if f is None:raise ValueError(info['footprint'])
        b.Add(f);fps[ref]=f;f.SetFPID(p.LIB_ID(lib,name));f.SetReference(ref);f.SetValue(info['value'])
        for field in f.GetFields():
            if field.GetName()=='Description':field.SetText(info.get('description',''))
        f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM & ~p.FP_EXCLUDE_FROM_POS_FILES)
        path=comps[ref].find('sheetpath').attrib['tstamps'];stamp=comps[ref].findtext('tstamps').split()[0]
        f.SetPath(p.KIID_PATH('/'+info['path'].split('/')[1]+path+stamp))
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        for pad in f.Pads():
            if (ref,pad.GetNumber()) in pads:pad.SetNet(pads[(ref,pad.GetNumber())])
        if ref not in ctrl:f.Flip(v(0,0),p.FLIP_DIRECTION_LEFT_RIGHT)
        if info.get('manual_smd'):
            for pad in f.Pads():
                layers=pad.GetLayerSet();layers.RemoveLayer(p.F_Paste);layers.RemoveLayer(p.B_Paste);pad.SetLayerSet(layers)
    occupied=[];front=[];placed={};placements={}
    def locate(ref,x,y,angle):
        f=fps[ref];f.SetOrientationDegrees(angle);f.SetPosition(pos(x,y));placed[ref]=(x,y)
        placements[ref]={'x':x,'y':y,'rotation':angle,'side':'F' if ref in ctrl else 'B'}
    for ref,c in ctrl.items():
        x,y=c['x'],c['y'];angle=c.get('rotation',0)
        if c['kind']=='led':x-=1.27
        locate(ref,x,y,angle)
        cb=courtyard(fps[ref]);front.append((cb[0]-60,cb[1]-40,cb[2]-60,cb[3]-40))
        for pad in fps[ref].Pads():
            z=box(pad.GetBoundingBox());occupied.append(expand((z[0]-60,z[1]-40,z[2]-60,z[3]-40),.28))
    # Header's electrical pin centroid is the specified centre.
    hc=d.get('power_connector',{'x':d['width']/2,'y':12.5,'rotation':90})
    h=fps['J1'];h.SetOrientationDegrees(hc['rotation']);ps=list(h.Pads());cx=sum(z.GetPosition().x for z in ps)/len(ps);cy=sum(z.GetPosition().y for z in ps)/len(ps)
    locate('J1',hc['x']-p.ToMM(round(cx)),hc['y']-p.ToMM(round(cy)),hc['rotation'])
    hr=[courtyard(h)]+[box(g.GetBoundingBox()) for g in h.GraphicalItems() if g.GetLayer()==p.B_SilkS]
    hb=min(r[0] for r in hr),min(r[1] for r in hr),max(r[2] for r in hr),max(r[3] for r in hr)
    if d.get('power_connector'):
        rear_header=expand((hb[0]-60,hb[1]-40,hb[2]-60,hb[3]-40),.25)
        assert not any(intersects(rear_header,o) for o in occupied),'Header overlaps a front control solder pad'
        for pad in h.Pads():
            a=box(pad.GetBoundingBox());a=expand((a[0]-60,a[1]-40,a[2]-60,a[3]-40),.25)
            assert not any(intersects(a,o) for o in front),'Header lead enters front control body'
    occupied.append(expand((hb[0]-60,hb[1]-40,hb[2]-60,hb[3]-40),.25))
    # Largest footprints first. Each candidate is checked against every occupied
    # rear courtyard and front control's solder pad / barrel clearance hole.
    rest=[r for r in fps if r not in placed]
    sizes={}
    for ref in rest:
        f=fps[ref];f.SetPosition(v(0,0));f.SetOrientationDegrees(0);r=courtyard(f);sizes[ref]=(r[2]-r[0])*(r[3]-r[1])
    rest.sort(key=lambda r:(0 if d['parts'][r]['kind'] in ('BBD','TRIM') else 1 if r.startswith('U') else 2 if 'near' in d['parts'][r] else 3,-sizes[r],r))
    bx,by,bw,bh=d['board'];bounds=(bx+.6,by+.6,bx+bw-.6,by+bh-.6)
    grid=[(round(bx+.75+i*.75,3),round(by+.75+j*.75,3)) for i in range(int((bw-1.5)/.75)+1) for j in range(int((bh-1.5)/.75)+1)]
    for ref in rest:
        info=d['parts'][ref];f=fps[ref];group=d['groups'].get(info['group'],[d['width']/2,16]);target=group
        if info.get('near') in placed:target=placed[info['near']]
        peers=set()
        for net in info['pins'].values():
            if net and net not in ('GND','+12V','-12V','+5V'):
                peers.update(r for r in netrefs.get(net,[]) if r in placed and r!=ref)
        near=[placed[r] for r in peers]
        # Local bypassing dominates net-length cost; keep it beside its IC.
        weight=5 if info.get('near') else 1
        def score(q):
            return weight*(abs(q[0]-target[0])+abs(q[1]-target[1]))+(.3*sum(abs(q[0]-x)+abs(q[1]-y) for x,y in near)/max(1,len(near)))
        candidates=sorted(grid,key=score);best=None
        for angle in (0,90):
            f.SetPosition(v(0,0));f.SetOrientationDegrees(angle);shape=expand(courtyard(f),.12)
            th=[box(a.GetBoundingBox()) for a in f.Pads() if a.GetAttribute()==p.PAD_ATTRIB_PTH]
            for x,y in candidates:
                s=score((x,y))
                if best and s>=best[0]:break
                bb=translated(shape,x,y)
                if bb[0]<bounds[0] or bb[1]<bounds[1] or bb[2]>bounds[2] or bb[3]>bounds[3]:continue
                if any(intersects(bb,o) for o in occupied):continue
                if any(intersects(translated(pad,x,y),o) for pad in th for o in front):continue
                best=(s,x,y,angle,bb);break
        if best is None:raise RuntimeError('No placement for '+ref)
        _,x,y,a,bb=best;locate(ref,x,y,a);occupied.append(bb)
    e=p.PCB_SHAPE(b);e.SetShape(p.SHAPE_T_RECT);e.SetStart(pos(bx,by));e.SetEnd(pos(bx+bw,by+bh));e.SetLayer(p.Edge_Cuts);e.SetWidth(p.FromMM(.05));b.Add(e)
    def text(t,x,y,size,layer):
        a=p.PCB_TEXT(b);a.SetText(t);a.SetPosition(pos(x,y));a.SetTextSize(v(size,size));a.SetTextThickness(p.FromMM(.15));a.SetLayer(layer);a.SetMirrored(layer==p.B_SilkS);b.Add(a)
    title_x=12.2 if d['hp']==4 else d['width']/2
    title_y=19.2 if d['hp']==4 else by+1.0 if slug=='bindubba' else by+bh-1.2
    text((d['name'][:3] if d['hp']==4 else d['name'])+' / A0',title_x,title_y,.8,p.F_SilkS)
    pin=next(a for a in h.Pads() if a.GetNumber()=='1');px,py=xy(pin.GetPosition())
    label_y=py+2.6 if d['hp']==4 else by+1.0
    text('-12' if d['hp']==4 else '-12V RED',px,label_y,.8,p.F_SilkS)
    b.BuildListOfNets();b.BuildConnectivity()
    if apply_constraints(b,slug):
        positions=json.loads((root/'layout-constraints.json').read_text())['positions']
        placements={ref:{'x':q[0],'y':q[1],'rotation':q[2],'side':'F' if ref in ctrl else 'B'} for ref,q in positions.items()}
    file=out/(slug+'.kicad_pcb');p.SaveBoard(str(file),b)
    file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
    assert p.ExportSpecctraDSN(b,str(file.with_suffix('.dsn')))
    ds=file.with_suffix('.dsn');ds.write_text(ds.read_text().replace('(width 200)','(width 250)').replace('(clearance 50 (type smd_smd))','(clearance 200 (type smd_smd))'))
    (root/'placements.json').write_text(json.dumps(placements,indent=2)+'\n')
    rules(slug)
    print(slug,'placed',len(fps),'footprints; DSN exported',flush=True)

def route(slug):
    root=ROOT/slug;file=root/'electronics'/(slug+'.kicad_pcb');d=json.loads((root/'design.json').read_text());b=p.LoadBoard(str(file))
    assert p.ImportSpecctraSES(b,str(file.with_suffix('.ses')))
    ground_code=next(a.GetNetCode() for f in b.GetFootprints() for a in f.Pads() if a.GetNetname()=='GND')
    existing_layers={z.GetLayer() for z in b.Zones()}
    for layer in (p.F_Cu,p.B_Cu):
        if layer in existing_layers:continue
        z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(ground_code);z.SetLocalClearance(p.FromMM(.25));z.SetThermalReliefGap(p.FromMM(.3));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetMinThickness(p.FromMM(.25))
        x,y,w,h=d['board'];poly=z.Outline();poly.NewOutline()
        for xx,yy in ((x+.4,y+.4),(x+w-.4,y+.4),(x+w-.4,y+h-.4),(x+.4,y+h-.4)):
            q=pos(xx,yy);poly.Append(q.x,q.y)
        b.Add(z)
    p.SaveBoard(str(file),b);file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
    rules(slug)
    print(slug,'imported',len(list(b.GetTracks())),'track/via items')

def finalize(slug):
    root=ROOT/slug;file=root/'electronics'/(slug+'.kicad_pcb');b=p.LoadBoard(str(file));changed=0
    spec=json.loads((root/'design.json').read_text())
    if spec['hp']==4:customs(root/'electronics')
    for f in b.GetFootprints():
        if spec['hp']==4:control_fab_label(f)
        for field in f.GetFields():
            if field.GetName()=='Description':field.SetText(spec['parts'][f.GetReference()].get('description',''))
    for item in b.GetDrawings():
        if isinstance(item,p.PCB_TEXT) and item.GetTextSize().y<p.FromMM(.8):item.SetTextSize(v(.8,.8))
    constraints=root/'layout-constraints.json'
    if constraints.exists():
        # Revised layouts use explicit fixed routes and separate DRC-driven
        # cleanup. Do not apply coordinate edits from the original A0 router.
        minimum=json.loads(constraints.read_text())['native_design_rules']['min_track_width']
        for track in b.GetTracks():
            if not isinstance(track,p.PCB_VIA) and track.GetWidth()<p.FromMM(minimum):
                assert not track.IsLocked(),'Review an undersized fixed track'
                track.SetWidth(p.FromMM(minimum));changed+=1
        p.SaveBoard(str(file),b);rules(slug)
        print(slug,'widened',changed,'router neck segments; run native DRC and cleanup_layout next')
        return
    for t in b.GetTracks():
        if not isinstance(t,p.PCB_VIA) and t.GetWidth()<p.FromMM(.2):t.SetWidth(p.FromMM(.2));changed+=1
    # Fully routed pads do not need an additional isolated zone island.
    # Disconnect only zone thermals that the last DRC actually found starved.
    report=root/'validation/pcb-drc.json';ids=set()
    if report.exists():
        for error in json.loads(report.read_text())['violations']:
            if error['type']=='starved_thermal':ids.update(item['uuid'] for item in error['items'] if 'pad ' in item['description'].lower())
    for f in b.GetFootprints():
        for a in f.Pads():
            if a.m_Uuid.AsString() in ids:a.SetLocalZoneConnection(p.ZONE_CONNECTION_NONE)
    d=json.loads((root/'design.json').read_text());x,y,w,h=d['board'];edge_moves=0
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA):continue
        if any(min(xx-x,x+w-xx,yy-y,y+h-yy)<.44 for xx,yy in (xy(t.GetStart()),xy(t.GetEnd()))):t.SetWidth(p.FromMM(.2))
        radius=p.ToMM(t.GetWidth())/2
        for getter,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
            xx,yy=xy(getter());nx=min(max(xx,x+radius+.31),x+w-radius-.31);ny=min(max(yy,y+radius+.31),y+h-radius-.31)
            if abs(nx-xx)>1e-6 or abs(ny-yy)>1e-6:setter(pos(nx,ny));edge_moves+=1
    corrections=root/'routing-adjustments.json'
    if corrections.exists() and not (root/'layout-constraints.json').exists():
        adjustments=json.loads(corrections.read_text())
        for change in adjustments.get('vertices',[]):
            old=tuple(change['from']);new=change['to']
            for t in b.GetTracks():
                if t.GetNetname()!=change['net']:continue
                if isinstance(t,p.PCB_VIA):
                    if tuple(round(q,4) for q in xy(t.GetPosition()))==old:t.SetPosition(pos(*new))
                else:
                    for getter,setter in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                        if tuple(round(q,4) for q in xy(getter()))==old:setter(pos(*new))
    p.SaveBoard(str(file),b);file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'));rules(slug)
    print(slug,'widened',changed,'neck segments; removed',len(ids),'isolated thermal contacts; moved',edge_moves,'edge vertices')

def verify(slug):
    root=ROOT/slug;d=json.loads((root/'design.json').read_text());b=p.LoadBoard(str(root/'electronics'/(slug+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()}
    assert set(fps)==set(d['parts'])
    mask=0
    for ref,f in fps.items():
        for a in f.Pads():
            n=a.GetNumber()
            if n in d['parts'][ref]['pins'] and d['parts'][ref]['pins'][n] is not None:
                assert a.GetNetname()==d['parts'][ref]['pins'][n],(ref,n,a.GetNetname(),d['parts'][ref]['pins'][n])
            if a.GetAttribute() in (p.PAD_ATTRIB_PTH,p.PAD_ATTRIB_NPTH):
                assert a.IsOnLayer(p.F_Mask) and a.IsOnLayer(p.B_Mask),(ref,n);mask+=1
    panel=p.LoadBoard(str(root/'panel'/(slug+'-panel.kicad_pcb')))
    holes=[xy(a.GetPosition()) for f in panel.GetFootprints() for a in f.Pads()]
    holes=[(x+10,y-10) for x,y in holes] # Panel origin is (50,50), electronics (60,40).
    for c in d['controls']:
        f=fps[c['ref']];x,y=xy(f.GetPosition());x+=1.27 if c['kind']=='led' else 0
        assert abs(x-c['x'])<1e-5 and abs(y-c['y'])<1e-5,c['ref']
        assert any(abs(x-hx)<1e-5 and abs(y-hy)<1e-5 for hx,hy in holes),c['ref']
    result={'components':len(fps),'controls_aligned_to_panel':len(d['controls']),'all_pad_nets_match_captured_schematic':True,'solder_mask_opened_through_hole_pads':mask,'track_and_via_items':len(list(b.GetTracks())),'vias':sum(isinstance(t,p.PCB_VIA) for t in b.GetTracks()),'ground_zones':len(list(b.Zones())),'physical_fit_verified':False,'bench_audio_verified':False}
    (root/'validation/board-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(slug,result)

if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
