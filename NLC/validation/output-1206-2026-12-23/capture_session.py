"""Capture final copper in a complete replayable Specctra session.

Run with KiCad Python from any directory, passing one module slug. This dated
revision utility preserves placement, fixed bypass/critical copper and pad-zone
overrides. It replaces that module's DSN/SES after exact copper replay, then
runs independent native DRC with the delivered rules and local libraries.
It does not replace the full final validation/export procedure in BUILD.md.
"""
from pathlib import Path
from collections import defaultdict,Counter
import json,sys,copy,hashlib,shutil,subprocess
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from sexp import parse,dump,children,child,Atom
from layout_constraints import apply_constraints
slug=sys.argv[1];root=ROOT/slug;file=root/'electronics'/(slug+'.kicad_pcb')
b=p.LoadBoard(str(file));work=ROOT/'tmp/output-1206';dsn=work/f'{slug}-final.dsn'
specfile=root/'layout-constraints.json';spec=json.loads(specfile.read_text())
spec['pad_zone_connections']={f.GetReference():{a.GetNumber():int(a.GetLocalZoneConnection()) for a in f.Pads() if a.GetLocalZoneConnection()!=p.ZONE_CONNECTION_INHERITED} for f in b.GetFootprints() if any(a.GetLocalZoneConnection()!=p.ZONE_CONNECTION_INHERITED for a in f.Pads())}
specfile.write_text(json.dumps(spec,indent=2)+'\n')
assert p.ExportSpecctraDSN(b,str(dsn));doc=parse(dsn.read_text().replace('(string_quote ")',''))
placement=copy.deepcopy(child(doc,'placement'));placement.insert(1,[Atom('resolution'),Atom('um'),Atom('10')])
for c in children(placement,'component'):
    for q in children(c,'place'):
        q[2:4]=[Atom(str(float(n)*10)) for n in q[2:4]]
        q[:]=q[:6]
groups=defaultdict(list);stacks={}
def point(v):return [Atom(str(v.x)),Atom(str(-v.y))]
def signature(t):
    if isinstance(t,p.PCB_VIA):return ('via',t.GetNetname(),t.GetPosition().x,t.GetPosition().y,t.GetWidth(p.F_Cu),t.GetDrillValue())
    return ('track',t.GetNetname(),t.GetLayer(),t.GetWidth(),tuple(sorted(((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)))))
for t in b.GetTracks():
    if t.IsLocked():continue
    if isinstance(t,p.PCB_VIA):
        diameter=t.GetWidth(p.F_Cu);drill=t.GetDrillValue();name=f'Via[0-1]_{diameter//1000}:{drill//1000}_um'
        stacks[name]=[Atom('padstack'),name,*[[Atom('shape'),[Atom('circle'),layer,Atom(str(diameter)),Atom('0'),Atom('0')]] for layer in ('F.Cu','B.Cu')],[Atom('attach'),Atom('off')]]
        groups[t.GetNetname()].append([Atom('via'),name,*point(t.GetPosition())])
    else:
        groups[t.GetNetname()].append([Atom('wire'),[Atom('path'),b.GetLayerName(t.GetLayer()),Atom(str(t.GetWidth())),*point(t.GetStart()),*point(t.GetEnd())]])
ses=[Atom('session'),slug,[Atom('base_design'),slug],placement,[Atom('was_is')],
     [Atom('routes'),[Atom('resolution'),Atom('um'),Atom('1000')],
      [Atom('parser'),[Atom('host_cad'),"KiCad's Pcbnew"],[Atom('host_version'),'10.0.5']],
      [Atom('library_out'),*stacks.values()],
      [Atom('network_out'),*[[Atom('net'),net,*items] for net,items in sorted(groups.items())]]]]
candidate=work/f'{slug}-complete.ses';candidate.write_text(dump(ses)+'\n')
# Independently exercise a fresh placement + fixed local routes, as a rebuild does.
replay=p.LoadBoard(str(file));removed=list(replay.GetTracks())
for t in removed:replay.Remove(t)
apply_constraints(replay,slug)
assert p.ImportSpecctraSES(replay,str(candidate))
original=Counter(signature(t) for t in b.GetTracks());actual=Counter(signature(t) for t in replay.GetTracks())
assert actual==original,(slug,'session replay copper differs',list((original-actual).items())[:3],list((actual-original).items())[:3])
file.with_suffix('.ses').write_bytes(candidate.read_bytes());file.with_suffix('.dsn').write_bytes(dsn.read_bytes())
fixfile=root/'layout-route-fixes.json'
if fixfile.exists():
    archive=ROOT/'validation/output-1206-2026-12-23/previous-route-fixes'/f'{slug}.json'
    if not archive.exists():archive.write_bytes(fixfile.read_bytes())
    fixes={'ses_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'reason':'Complete session captured from final output-1206 copper; previous routing corrections are already included.','vertices':[]}
    if slug=='choral-generator':fixes['crossings']=json.loads(fixfile.read_text())['crossings']
    fixfile.write_text(json.dumps(fixes,indent=2)+'\n')
# Preserve the replay for an independent native DRC with the real project rules.
replaydir=work/'replay'/slug;replaydir.mkdir(parents=True,exist_ok=True)
pro=file.with_suffix('.kicad_pro').read_bytes()
p.SaveBoard(str(replaydir/(slug+'.kicad_pcb')),replay)
(replaydir/(slug+'.kicad_pro')).write_bytes(pro)
(replaydir/(slug+'.kicad_dru')).write_bytes(file.with_suffix('.kicad_dru').read_bytes())
for local in file.parent.iterdir():
    if local.is_dir() and local.suffix=='.pretty':shutil.copytree(local,replaydir/local.name,dirs_exist_ok=True)
    elif local.name=='fp-lib-table':shutil.copyfile(local,replaydir/local.name)
report={'native_board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'ses_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
        'method':'Remove every native track/via, reapply placement/fixed constraints, import the complete session; compare exact net/layer/width/endpoints and via position/diameter/drill multisets.',
        'copper_items':len(list(b.GetTracks())),'exact_copper_replay':True}
cli='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
drc=replaydir/'drc.json'
subprocess.run([cli,'pcb','drc','--format','json','--refill-zones','-o',str(drc),str(replaydir/(slug+'.kicad_pcb'))],check=True,capture_output=True)
checks=json.loads(drc.read_text());issues=sum((checks.get(k,[]) for k in ('violations','unconnected_items','schematic_parity')),[])
assert not issues,(slug,'Replay DRC failed',issues)
report['replay_native_drc_issues']=len(issues)
(ROOT/'validation/output-1206-2026-12-23'/f'{slug}-session-replay.json').write_text(json.dumps(report,indent=2)+'\n')
print(slug,'complete session reproduces',report['copper_items'],'copper items exactly')
