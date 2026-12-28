"""Fresh rhythm-board routing: explicit 0.50 mm supply classes and rear labels.

Run with KiCad Python. 'prepare' consumes the pin-local placement plan and
exports DSN. 'finish' imports the matching SES, adds the ground fills and
prints the part references.
"""
from pathlib import Path
import hashlib,json,math,sys
from collections import defaultdict
import pcbnew as p
from pcb import rules,route,finalize
from apply_layout import prepare as stage,directory
from power_layout import labels,save,POWER_LABEL
from sexp import parse,dump,children,child,Atom
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from boardkit.via_rules import write_rule
from print_references import clear as clear_references,place as print_references

ROOT=Path(__file__).resolve().parents[1]
RAILS=('+12V','-12V','+5V','RAW_P','RAW_N','/RAW_P','/RAW_N')

def project_config(slug,raw):
    project=json.loads(raw)
    if slug=='divide-and-conquer':
        next(c for c in project['net_settings']['classes'] if c['name']=='Default')['track_width']=.20
    return json.dumps(project).encode()

def prepare(slug):
    stage(slug)
    file=directory(slug)/(slug+'.kicad_pcb');pro=project_config(slug,file.with_suffix('.kicad_pro').read_bytes())
    b=p.LoadBoard(str(file));markings=labels(b);save(file,b,pro)
    spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text());spec['rear_power_labels']=markings
    (ROOT/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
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
    source=ROOT/'modules'/slug/'electronics'
    import shutil
    for ext in ('.kicad_pcb','.kicad_pro','.dsn'):shutil.copyfile(file.with_suffix(ext),source/(slug+ext))
    write_rule(source,slug)
    print(slug,'prepared with 0.50 mm supply classes and visible rear -12V',flush=True)

def finish(slug):
    file=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb')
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
        spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text())
        minimum=spec['native_design_rules']['min_track_width']
        for track in b.GetTracks():
            if not isinstance(track,p.PCB_VIA) and track.GetWidth()<p.FromMM(minimum):
                assert not track.IsLocked();track.SetWidth(p.FromMM(minimum))
        spec['rear_power_labels']=labels(b)
        (ROOT/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
        printed=print_references(b,slug)
        save(file,b,project_config(slug,pro))
        file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
        print(slug,'finished; printed references:',printed,flush=True)
        return
    route(slug);finalize(slug)
    pro=file.with_suffix('.kicad_pro').read_bytes()
    b=p.LoadBoard(str(file));spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text())
    from route_crossings import apply as apply_crossings
    apply_crossings(b,slug,file.with_suffix('.ses'))
    spec['rear_power_labels']=labels(b)
    (ROOT/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    printed=print_references(b,slug)
    save(file,b,project_config(slug,pro))
    print(slug,'finished; printed references:',printed,flush=True)

def relabel(slug):
    """Refresh assembly markings without touching routed copper."""
    file=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb')
    pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    if slug=='bongo-fury':
        for t in b.GetDrawings():
            if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.F_SilkS and t.GetText()=='-12V RED':
                t.SetPosition(p.VECTOR2I(p.FromMM(85.23),p.FromMM(50.9)))
    spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text())
    clear_references(b,slug) # the polarity mark has first choice of position
    spec['rear_power_labels']=labels(b)
    printed=print_references(b,slug)
    save(file,b,pro)
    (ROOT/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(slug,'refreshed the polarity mark; printed references:',printed,flush=True)

def check(slug):
    root=ROOT/'modules'/slug;file=root/'electronics'/(slug+'.kicad_pcb')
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
