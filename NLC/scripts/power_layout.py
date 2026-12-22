"""Widen power distribution where native clearance allows; add rear rail labels.

Stage candidates before publication. Fixed bypass tracks remain 0.30 mm. Native
DRC identifies exceptions to the 0.50 mm trunk target, recorded against the SES.
Run with KiCad Python: prepare/reject/apply <slug>.
"""
from pathlib import Path
import hashlib
import json
import math
import shutil
import subprocess
import sys
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'tmp/review-response/work'
POWER={'+12V','-12V','+5V','RAW_P','RAW_N','/RAW_P','/RAW_N'}
POWER_LABEL='1/2:-12V'
REMOVED=[]


def point(v):return [p.ToMM(v.x),p.ToMM(v.y)]
def bbox(item):
    b=item.GetBoundingBox()
    return [p.ToMM(v) for v in (b.GetX(),b.GetY(),b.GetRight(),b.GetBottom())]
def overlap(a,b,gap=.20):return a[0]<b[2]+gap and b[0]<a[2]+gap and a[1]<b[3]+gap and b[1]<a[3]+gap
def descriptor(t):
    return {'net':t.GetNetname(),'layer':int(t.GetLayer()),'start_mm':point(t.GetStart()),
            'end_mm':point(t.GetEnd()),'width_mm':p.ToMM(t.GetWidth())}


def labels(board,locations=None):
    for t in list(board.GetDrawings()):
        if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.B_SilkS and t.GetText() in ('-12V','+12V',POWER_LABEL):
            REMOVED.append(t);board.Remove(t)
    bodies=[]
    for f in board.GetFootprints():
        if f.IsFlipped():
            court=[bbox(g) for g in f.GraphicalItems() if isinstance(g,p.PCB_SHAPE) and g.GetLayer()==p.B_CrtYd]
            if court:bodies.append([min(q[0] for q in court),min(q[1] for q in court),max(q[2] for q in court),max(q[3] for q in court)])
        bodies += [bbox(a) for a in f.Pads() if a.IsOnLayer(p.B_Mask)]
        bodies += [bbox(g) for g in f.GraphicalItems() if g.GetLayer()==p.B_SilkS]
    bodies += [bbox(g) for g in board.GetDrawings() if g.GetLayer()==p.B_SilkS]
    edge=board.GetBoardEdgesBoundingBox();bounds=[p.ToMM(v) for v in (edge.GetX(),edge.GetY(),edge.GetRight(),edge.GetBottom())]
    header=next(f for f in board.GetFootprints() if f.GetReference()=='J1')
    angles=(90,) if bounds[2]-bounds[0]<25 else (0,90)
    result=[]
    for text,pin in [(POWER_LABEL,'1')]:
        pad=next(a for a in header.Pads() if a.GetNumber()==pin);px,py=point(pad.GetPosition())
        t=p.PCB_TEXT(board);t.SetText(text);t.SetLayer(p.B_SilkS);t.SetMirrored(True)
        t.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));t.SetTextThickness(p.FromMM(.15))
        candidates=([(*r['at_mm'],r.get('angle_degrees',0)) for r in locations if r.get('pin')==pin] if locations else
                    sorted([(px+dx/4,py+dy/4,angle) for angle in angles for dx in range(-64,65) for dy in range(-64,65)],
                           key=lambda q:(abs(q[0]-px)+4*abs(q[1]-py) if len(angles)==1 else 4*abs(q[0]-px)+abs(q[1]-py))+(3 if q[2] else 0)))
        chosen=None
        for x,y,angle in candidates:
            t.SetTextAngle(p.EDA_ANGLE(angle,p.DEGREES_T))
            t.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));bb=bbox(t)
            if not (bb[0]>bounds[0]+.3 and bb[1]>bounds[1]+.3 and bb[2]<bounds[2]-.3 and bb[3]<bounds[3]-.3):continue
            if any(overlap(bb,b) for b in bodies):continue
            chosen=[x,y];break
        assert chosen,('No visible rear power label position',text)
        board.Add(t);bodies.append(bbox(t));result.append({'text':text,'pin':pin,'at_mm':chosen,'angle_degrees':angle,'side':'B.Silkscreen','mirrored_for_rear_view':True})
    return result


def save(file,board,project_bytes):
    p.SaveBoard(str(file),board)
    project=json.loads(project_bytes);settings=project['net_settings']
    default=next(c for c in settings['classes'] if c['name']=='Default')
    settings['classes']=[c for c in settings['classes'] if c['name']!='Power']+[{**default,'name':'Power','track_width':.5}]
    settings['netclass_patterns']=[v for v in settings.get('netclass_patterns',[]) if v.get('netclass')!='Power']+[
        {'netclass':'Power','pattern':net} for net in sorted(POWER)]
    file.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')


def prepare(slug):
    dest=WORK/slug/'electronics'
    shutil.copytree(ROOT/slug/'electronics',dest,dirs_exist_ok=True)
    file=dest/(slug+'.kicad_pcb');pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    changed={}
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA) or t.GetNetname() not in POWER or t.IsLocked():continue
        if t.GetWidth()>=p.FromMM(.5):continue
        changed[t.m_Uuid.AsString()]=descriptor(t);t.SetWidth(p.FromMM(.5))
    spec={'baseline_commit':subprocess.run(['git','rev-parse','--short','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip(),
          'input_board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
          'ses_sha256':hashlib.sha256(file.with_suffix('.ses').read_bytes()).hexdigest(),
          'trunk_width_mm':.5,'fixed_bypass_width_mm':.3,'rear_labels':labels(b),'width_exceptions':[]}
    save(file,b,pro)
    (WORK/slug/'power-layout.json').write_text(json.dumps(spec,indent=2)+'\n')
    (WORK/slug/'original-widths.json').write_text(json.dumps(changed,indent=2)+'\n')
    print(slug,'widened',len(changed),'power segments; added visible rear rail labels',flush=True)


def reject(slug):
    root=WORK/slug;file=root/'electronics'/(slug+'.kicad_pcb');pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    spec=json.loads((root/'power-layout.json').read_text());original=json.loads((root/'original-widths.json').read_text())
    tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};report=json.loads((root/'drc.json').read_text());changed=0
    for v in report['violations']:
        if v['type'] not in ('clearance','copper_edge_clearance','shorting_items','hole_clearance'):continue
        for item in v['items']:
            uid=item['uuid'];t=tracks.get(uid)
            if uid not in original or t is None or t.GetWidth()<p.FromMM(.5):continue
            old=original[uid];t.SetWidth(p.FromMM(old['width_mm']))
            spec['width_exceptions'].append({**old,'reason':v['type']});changed+=1
    save(file,b,pro);(root/'power-layout.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(slug,'restored',changed,'clearance-constrained power segments',flush=True)


def relabel(slug):
    root=WORK/slug;file=root/'electronics'/(slug+'.kicad_pcb');pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    spec=json.loads((root/'power-layout.json').read_text());spec['rear_labels']=labels(b)
    save(file,b,pro);(root/'power-layout.json').write_text(json.dumps(spec,indent=2)+'\n')


def geometry(slug,base=None):
    root=WORK/slug;file=(base or WORK)/slug/'electronics'/(slug+'.kicad_pcb');b=p.LoadBoard(str(file))
    data={'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'tracks':[],'pads':[],'vias':[]}
    edge=b.GetBoardEdgesBoundingBox();data['bounds']=[p.ToMM(v) for v in (edge.GetX(),edge.GetY(),edge.GetRight(),edge.GetBottom())]
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA):data['vias'].append({'net':t.GetNetname(),'at':point(t.GetPosition()),'diameter':p.ToMM(t.GetWidth(p.F_Cu)),'layers':[int(p.F_Cu),int(p.B_Cu)]})
        else:data['tracks'].append({**descriptor(t),'locked':t.IsLocked()})
    for f in b.GetFootprints():
        for a in f.Pads():
            data['pads'].append({'ref':f.GetReference(),'pin':a.GetNumber(),'net':a.GetNetname(),'at':point(a.GetPosition()),'bounds':bbox(a),
                                'layers':[int(k) for k in (p.F_Cu,p.B_Cu) if a.IsOnLayer(k)]})
    (root/'power-geometry.json').write_text(json.dumps(data,indent=2)+'\n')


def find_track(tracks,ex):
    found=[]
    for t in tracks:
        if t.GetNetname()!=ex['net'] or int(t.GetLayer())!=ex['layer']:continue
        if any(math.dist(point(t.GetStart()),a)<.002 and math.dist(point(t.GetEnd()),z)<.002
               for a,z in [(ex['start_mm'],ex['end_mm']),(ex['end_mm'],ex['start_mm'])]):found.append(t)
    assert len(found)==1,('Power exception no longer matches',ex,len(found))
    return found[0]


def split_track(board,track,ex):
    for piece in ex['pieces']:
        t=p.PCB_TRACK(board);t.SetNetCode(track.GetNetCode());t.SetLayer(track.GetLayer())
        t.SetStart(p.VECTOR2I(*[p.FromMM(v) for v in piece['start_mm']]))
        t.SetEnd(p.VECTOR2I(*[p.FromMM(v) for v in piece['end_mm']]))
        t.SetWidth(p.FromMM(piece['width_mm']));board.Add(t)
    REMOVED.append(track);board.Remove(track)


def split(slug):
    root=WORK/slug;file=root/'electronics'/(slug+'.kicad_pcb');pro=file.with_suffix('.kicad_pro').read_bytes();b=p.LoadBoard(str(file))
    spec=json.loads((root/'power-layout.json').read_text());tracks=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)]
    count=0
    for ex in spec['width_exceptions']:
        if 'pieces' in ex:split_track(b,find_track(tracks,ex),ex);count+=1
    save(file,b,pro);print(slug,'widened clear portions of',count,'constrained segments',flush=True)


def apply(slug):
    file=ROOT/slug/'electronics'/(slug+'.kicad_pcb');pro=file.with_suffix('.kicad_pro').read_bytes()
    spec=json.loads((ROOT/slug/'power-layout.json').read_text())
    assert hashlib.sha256(file.with_suffix('.ses').read_bytes()).hexdigest()==spec['ses_sha256'],'Review power-width exceptions after rerouting'
    b=p.LoadBoard(str(file));tracks=[]
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA) or t.GetNetname() not in POWER or t.IsLocked():continue
        t.SetWidth(p.FromMM(spec['trunk_width_mm']));tracks.append(t)
    for ex in spec['width_exceptions']:
        t=find_track(tracks,ex)
        if 'pieces' in ex:split_track(b,t,ex)
        else:t.SetWidth(p.FromMM(ex['width_mm']))
    for item in spec.get('direct_ground_pads',[]):
        a=next(a for f in b.GetFootprints() if f.GetReference()==item['reference'] for a in f.Pads() if a.GetNumber()==item['pad'])
        assert a.GetNetname()=='GND';a.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
    labels(b,spec['rear_labels']);save(file,b,pro)
    print(slug,'applied reviewed power widths and rear labels; rerun DRC and local-route checks',flush=True)


if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
