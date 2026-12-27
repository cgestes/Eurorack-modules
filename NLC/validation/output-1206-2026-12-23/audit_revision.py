"""Verify the output-package revision against its immutable git baseline.

Run with Python 3; no KiCad module or ignored scratch snapshot is needed.
Native pad, geometry, DRC and fabrication checks remain separate in BUILD.md.
"""
from pathlib import Path
import hashlib,json,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];REPO=ROOT.parent
BASE='0fbd87d913eb834a674edf863c5a270270361423b173f8daf95146c9c681bb1f'
REV=Path(__file__).resolve().parent
migration=json.loads((REV/'migration.json').read_text())
def old(path):
 return subprocess.run(['git','show',BASE+':'+str(path.relative_to(REPO))],cwd=REPO,check=True,capture_output=True).stdout
def sha(data):return hashlib.sha256(data).hexdigest()
def netlist(data):
 doc=ET.fromstring(data)
 return ({x.attrib['ref']:(x.findtext('value'),x.findtext('footprint')) for x in doc.findall('./components/comp')},
         {(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in doc.findall('./nets/net') for n in net.findall('node')})
result={}
for slug,item in sorted(migration.items()):
 root=ROOT/slug;net=root/'electronics'/f'{slug}.net'
 before,pins_before=netlist(old(net));after,pins_after=netlist(net.read_bytes())
 assert pins_before==pins_after,(slug,'pin-to-net changes')
 assert {r:v[0] for r,v in before.items()}=={r:v[0] for r,v in after.items()},(slug,'component/value changes')
 refs=sorted(q['reference'] for q in item['converted'])
 assert sorted(r for r in before if before[r][1]!=after[r][1])==refs,(slug,'unexpected footprint change')
 assert all(before[r][1]=='Resistor_SMD:R_0805_2012Metric' and after[r][1]=='Resistor_SMD:R_1206_3216Metric' for r in refs)
 constraints=root/'layout-constraints.json';a=json.loads(old(constraints));b=json.loads(constraints.read_text())
 moved={r:{'from':a['positions'][r],'to':q} for r,q in b['positions'].items() if any(abs(x-y)>1e-5 for x,y in zip(a['positions'][r],q))}
 for suffix in ['.kicad_pro','.kicad_dru']:
  path=root/'electronics'/(slug+suffix);assert old(path)==path.read_bytes(),(slug,'project/rule changes',suffix)
 result[slug]={'output_references':refs,'output_count':len(refs),'unchanged_pin_nets_and_values':True,
  'unchanged_project_and_drc_rules':True,'native_netlist_sha256':sha(net.read_bytes()),
  'native_board_sha256':sha((root/'electronics'/f'{slug}.kicad_pcb').read_bytes()),'moved_components':moved}
assert sum(r['output_count'] for r in result.values())==77
for m in json.loads((ROOT/'collection.json').read_text())['modules']:
 path=ROOT/m['id']/'panel'/(m['id']+'-panel.kicad_pcb');assert old(path)==path.read_bytes(),('panel changed',path)
beat=ROOT/'modules/beat-freqs/electronics/beat-freqs.kicad_pcb';assert old(beat)==beat.read_bytes(),'Beat Freqs geometry changed'
report={'baseline_commit':BASE,'modules':result,'unchanged_all_ten_panels':True,'unchanged_beat_freqs_board':True}
(REV/'scope-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('77 output footprints across 9 boards; values, pin nets, project rules, all panels and Beat Freqs geometry unchanged.')
print('Moved components:',{s:len(r['moved_components']) for s,r in result.items()})
