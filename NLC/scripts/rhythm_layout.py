"""Fresh rhythm-board routing: explicit 0.50 mm supply classes and rear labels.

Run with KiCad Python. 'prepare' consumes the pin-local placement plan and
exports DSN. 'finish' imports the matching SES and adds the ground fills.
"""
from pathlib import Path
import hashlib,json,math,sys
from collections import defaultdict
import pcbnew as p
from pcb import rules,route,finalize
from apply_layout import prepare as stage,directory
from power_layout import labels,save,POWER_LABEL
from sexp import parse,dump,children,child,Atom
from via_rules import write_rule

ROOT=Path(__file__).resolve().parents[1]
RAILS=('+12V','-12V','+5V','RAW_P','RAW_N','/RAW_P','/RAW_N')

SERVICE_LABELS={
    'choral-generator':[
        ('RV104','BAL1'),('RV105','DC1'),('RV106','GN1'),('TP1','TP1'),
        ('RV204','BAL2'),('RV205','DC2'),('RV206','GN2'),('TP2','TP2'),
        ('RV304','BAL3'),('RV305','DC3'),('RV306','GN3'),('TP3','TP3'),
        ('U15','U15'),('U25','U25'),('U35','U35'),('U90','78L05'),
        ('D901','D901'),('D902','D902'),
    ],
    'valmorification':[
        ('Q1','Q1:857'),('Q2','Q2:847'),('Q3','Q3:857'),('Q4','Q4:847'),
        ('U1','U1'),('D2','D2'),('D901','D901'),('D902','D902'),
    ],
    'razors':[
        ('D103','D103'),('D104','D104'),('D203','D203'),('D204','D204'),
        ('D101','D101'),('D102','D102'),('D201','D201'),('D202','D202'),
        ('U1','U1'),('U2','U2'),('D901','D901'),('D902','D902'),
    ],
    'hypster':[
        ('D101','D101'),('D102','D102'),('D103','D103'),('D104','D104'),('D105','D105'),('D106','D106'),
        ('Q1','Q1'),('Q2','Q2'),('Q3','Q3'),('Q4','Q4'),
        ('U1','U1'),('U2','U2'),('U3','U3'),('U4','U4'),('U5','U5'),('U6','U6'),('U7','U7'),('U8','U8'),
        ('D901','D901'),('D902','D902'),
    ],
    'bongo-fury':[
        ('U101','U101'),('U201','U201'),('U301','U301'),
        ('D104','D104'),('D105','D105'),('D204','D204'),('D205','D205'),
        ('D304','DNP'),('D305','DNP'),('D1','D1'),('D2','D2'),
    ],
    'triple-sloth':[
        ('U1','U1'),('U2','U2'),('U3','U3'),('U4','U4'),('U5','U5'),
        ('D1','D1'),('D2','D2'),('D901','D901'),('D902','D902'),
    ],
    'lets-splosh':[
        ('U1','U1'),('U2','U2'),('U3','U3'),('U4','U4'),('D901','D901'),('D902','D902'),
    ],
}

def add_service_labels(board,slug):
    from power_layout import bbox,overlap,point,REMOVED
    targets=SERVICE_LABELS.get(slug,[])
    if not targets:return []
    wanted={txt for _,txt in targets}|{'Z'+ref[1:] for ref,_ in targets if ref.startswith('D')}
    for t in list(board.GetDrawings()):
        if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.B_SilkS and t.GetText() in wanted:
            REMOVED.append(t);board.Remove(t)
    # Service labels must remain readable after population, including under
    # assembly-PDF overlays; never put them beneath a rear component body.
    obstacles=[]
    for f in board.GetFootprints():
        obstacles+=[bbox(a) for a in f.Pads() if a.IsOnLayer(p.B_Mask)]
        obstacles+=[bbox(g) for g in f.GraphicalItems() if g.GetLayer()==p.B_SilkS]
        if f.IsFlipped():
            courts=[bbox(g) for g in f.GraphicalItems() if g.GetLayer()==p.B_CrtYd]
            if courts:obstacles.append([min(q[0] for q in courts),min(q[1] for q in courts),max(q[2] for q in courts),max(q[3] for q in courts)])
    obstacles+=[bbox(g) for g in board.GetDrawings() if g.GetLayer()==p.B_SilkS]
    edge=board.GetBoardEdgesBoundingBox()
    bounds=[p.ToMM(v) for v in (edge.GetX(),edge.GetY(),edge.GetRight(),edge.GetBottom())]
    fps={f.GetReference():f for f in board.GetFootprints()}
    placed=[]
    for ref,txt in targets:
        f=fps.get(ref)
        if f is None:continue
        pads=list(f.Pads())
        cx=sum(point(a.GetPosition())[0] for a in pads)/len(pads)
        cy=sum(point(a.GetPosition())[1] for a in pads)/len(pads)
        t=p.PCB_TEXT(board);t.SetText(txt);t.SetLayer(p.B_SilkS);t.SetMirrored(True)
        t.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));t.SetTextThickness(p.FromMM(.15))
        cands=sorted([(cx+dx/2,cy+dy/2,ang) for ang in (0,90) for dx in range(-24,25) for dy in range(-24,25)],
                     key=lambda q:math.hypot(q[0]-cx,q[1]-cy)+(1.5 if q[2] else 0))
        chosen=None
        for x,y,ang in cands:
            t.SetTextAngle(p.EDA_ANGLE(ang,p.DEGREES_T))
            t.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));bb=bbox(t)
            if not (bb[0]>bounds[0]+.35 and bb[1]>bounds[1]+.35 and bb[2]<bounds[2]-.35 and bb[3]<bounds[3]-.35):continue
            if any(overlap(bb,o,.20) for o in obstacles):continue
            chosen=[round(x,3),round(y,3),ang];break
        if chosen:
            board.Add(t);obstacles.append(bbox(t))
            placed.append({'ref':ref,'text':txt,'at_mm':chosen[:2],'angle':chosen[2]})
        else:raise RuntimeError('No readable rear service label for '+slug+' '+ref)
    return placed

def project_config(slug,raw):
    project=json.loads(raw)
    if slug=='divide-and-conquer':
        next(c for c in project['net_settings']['classes'] if c['name']=='Default')['track_width']=.20
    return json.dumps(project).encode()

def prepare(slug):
    stage(slug)
    file=directory(slug)/(slug+'.kicad_pcb');pro=project_config(slug,file.with_suffix('.kicad_pro').read_bytes())
    b=p.LoadBoard(str(file));add_service_labels(b,slug);markings=labels(b);save(file,b,pro)
    spec=json.loads((ROOT/slug/'layout-constraints.json').read_text());spec['rear_power_labels']=markings
    (ROOT/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    dsn=file.with_suffix('.dsn')
    # Specctra's bare quote declaration is not a quoted S-expression string.
    doc=parse(dsn.read_text().replace('(string_quote ")',''));network=child(doc,'network')
    present_rails=[]
    for c in children(network,'class'):
        for v in c:
            if not isinstance(v,list) and str(v) in RAILS and str(v) not in present_rails:
                present_rails.append(str(v))
        c[:]=[v for v in c if isinstance(v,list) or str(v) not in RAILS]
    template=children(network,'class')[0];via=child(child(template,'circuit'),'use_via')[1]
    if slug=='divide-and-conquer':child(child(template,'rule'),'width')[1]=Atom('200')
    if present_rails:
        network.append([Atom('class'),Atom('Power'),*[Atom(n) for n in present_rails],
            [Atom('circuit'),[Atom('use_via'),via]],
            [Atom('rule'),[Atom('width'),Atom('500')],[Atom('clearance'),Atom('200')]]])
    dsn.write_text(dump(doc).replace('(parser ', '(parser (string_quote ") ')+'\n')
    # Native project settings and the router exchange must describe the same
    # preferred widths. Local fixed bypass traces are intentionally 0.30 mm.
    source=ROOT/slug/'electronics'
    import shutil
    for ext in ('.kicad_pcb','.kicad_pro','.dsn'):shutil.copyfile(file.with_suffix(ext),source/(slug+ext))
    write_rule(source,slug)
    print(slug,'prepared with 0.50 mm supply classes and visible rear -12V',flush=True)

def finish(slug):
    file=ROOT/slug/'electronics'/(slug+'.kicad_pcb')
    if slug=='bongo-fury':
        from layout_constraints import point
        pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
        assert p.ImportSpecctraSES(b,str(file.with_suffix('.ses')))
        ground_code=next(a.GetNetCode() for f in b.GetFootprints() for a in f.Pads() if a.GetNetname()=='GND')
        existing={z.GetLayer() for z in b.Zones()}
        bounds=b.GetBoardEdgesBoundingBox()
        x,y,w,h=[p.ToMM(v) for v in (bounds.GetX(),bounds.GetY(),bounds.GetWidth(),bounds.GetHeight())]
        x-=60;y-=40
        for layer in (p.F_Cu,p.B_Cu):
            if layer in existing:continue
            z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(ground_code);z.SetLocalClearance(p.FromMM(.25))
            z.SetThermalReliefGap(p.FromMM(.3));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetMinThickness(p.FromMM(.25))
            poly=z.Outline();poly.NewOutline()
            for q in ((x+.4,y+.4),(x+w-.4,y+.4),(x+w-.4,y+h-.4),(x+.4,y+h-.4)):poly.Append(point(q).x,point(q).y)
            b.Add(z)
        spec=json.loads((ROOT/slug/'layout-constraints.json').read_text())
        minimum=spec['native_design_rules']['min_track_width']
        for track in b.GetTracks():
            if not isinstance(track,p.PCB_VIA) and track.GetWidth()<p.FromMM(minimum):
                assert not track.IsLocked();track.SetWidth(p.FromMM(minimum))
        spec['rear_power_labels']=labels(b)
        (ROOT/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
        svc=add_service_labels(b,slug)
        save(file,b,project_config(slug,pro))
        file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
        print(slug,'finished with',len(svc),'rear service labels',flush=True)
        return
    route(slug);finalize(slug)
    pro=file.with_suffix('.kicad_pro').read_bytes()
    b=p.LoadBoard(str(file));spec=json.loads((ROOT/slug/'layout-constraints.json').read_text())
    from route_crossings import apply as apply_crossings
    apply_crossings(b,slug,file.with_suffix('.ses'))
    spec['rear_power_labels']=labels(b)
    (ROOT/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    svc=add_service_labels(b,slug)
    save(file,b,project_config(slug,pro))
    print(slug,'finished with',len(svc),'rear service labels',flush=True)

def relabel(slug):
    """Refresh assembly markings without touching routed copper."""
    file=ROOT/slug/'electronics'/(slug+'.kicad_pcb')
    pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    if slug=='bongo-fury':
        for t in b.GetDrawings():
            if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.F_SilkS and t.GetText()=='-12V RED':
                t.SetPosition(p.VECTOR2I(p.FromMM(85.23),p.FromMM(50.9)))
    spec=json.loads((ROOT/slug/'layout-constraints.json').read_text())
    spec['rear_power_labels']=labels(b)
    svc=add_service_labels(b,slug)
    save(file,b,pro)
    (ROOT/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(slug,'refreshed power and',len(svc),'service markings',flush=True)

def check(slug):
    root=ROOT/slug;file=root/'electronics'/(slug+'.kicad_pcb')
    b=p.LoadBoard(str(file));spec=json.loads((root/'layout-constraints.json').read_text())
    project=json.loads(file.with_suffix('.kicad_pro').read_text())
    power=next(c for c in project['net_settings']['classes'] if c['name']=='Power')
    assert abs(power['track_width']-.5)<1e-6
    texts=[t for t in b.GetDrawings() if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.B_SilkS and t.GetText()==POWER_LABEL]
    assert len(texts)==1 and texts[0].IsMirrored()
    label=spec['rear_power_labels'][0];t=texts[0]
    assert math.dist([p.ToMM(t.GetPosition().x),p.ToMM(t.GetPosition().y)],label['at_mm'])<.002
    labels(b,spec['rear_power_labels']) # Verify bounds against actual pads, bodies, silk and edges; do not save.
    widths=defaultdict(float);necks=[];ground_vias=0
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA):ground_vias+=t.GetNetname()=='GND';continue
        if t.GetNetname() not in RAILS:continue
        width=p.ToMM(t.GetWidth());length=p.ToMM(t.GetLength());widths[str(round(width,3))]+=length
        if width<.499 and not t.IsLocked():
            necks.append({'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer()),'width_mm':round(width,4),'length_mm':round(length,4),
                          'from_mm':[p.ToMM(t.GetStart().x),p.ToMM(t.GetStart().y)],'to_mm':[p.ToMM(t.GetEnd().x),p.ToMM(t.GetEnd().y)]})
    result={'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'preferred_power_width_mm':.5,
            'power_length_mm_by_width':{k:round(v,3) for k,v in sorted(widths.items())},
            'unlocked_narrow_segments':sorted(necks,key=lambda n:-n['length_mm']),
            'ground_via_count':ground_vias,'rear_minus12_label_visible_in_native_geometry':label,
            'physical_connector_and_cable_fit_verified':False}
    (root/'validation/power-layout-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,'power width lengths',dict(widths),'ground vias',ground_vias,'longest narrow segment',max([n['length_mm'] for n in necks],default=0),flush=True)

if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
