"""Recheck selected source corrections in KiCad XML; optionally pass an NLC root.

Export fresh native schematic netlists before use. This is a targeted audit,
not an exhaustive comparison with an upstream machine-readable netlist.
"""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
N=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
O=N/'validation/manufacturing-2026-12-22'
results={}
def read(s):
 x=ET.parse(N/s/'electronics'/f'{s}.net').getroot()
 c={v.get('ref'):v.findtext('value') for v in x.findall('./components/comp')};p={};nodes={}
 for n in x.findall('./nets/net'):
  nodes[n.get('name')]=[(v.get('ref'),v.get('pin')) for v in n.findall('node')]
  for v in n.findall('node'):p.setdefault(v.get('ref'),{})[v.get('pin')]=n.get('name')
 return c,p,nodes
def record(s,refs,checks):
 c,p,n=read(s)
 for description,test in checks:test(c,p,n)
 results[s]={'passed':True,'checks':[t[0] for t in checks],'native_components':{r:{'value':c[r],'pins':p[r]} for r in refs},'native_netlist_sha256':hashlib.sha256((N/s/'electronics'/f'{s}.net').read_bytes()).hexdigest()}
def require(v):
 if not v:raise AssertionError()
record('hypster',['R64','R80','C1','C2','C3','C4'],[
 ('Z inverter feedback and Y inverter output resolve duplicated source references',lambda c,p,n:require(c['R64']=='100k' and set(p['R64'].values())=={'Z_INV','Z_INVM'} and c['R80']=='1k' and set(p['R80'].values())=={'Y_INV','Y_NEG'})),
 ('Four 1nF C0G integrating capacitors',lambda c,p,n:require(all(c[f'C{i}']=='1n C0G' for i in range(1,5))))])
record('triple-sloth',['R7','R8','R9','R48','RV1','RV2','D1','D2'],[
 ('Current Inertia correction and Apathy limiting resistor retained',lambda c,p,n:require((c['R7'],c['R8'],c['R9'],c['R48'])==('220k','68M','100M','4M7'))),
 ('Both pot wipers tied to CCW terminal',lambda c,p,n:require(all(p[r]['1']==p[r]['2']!=p[r]['3'] for r in ('RV1','RV2')))),
 ('Corrected rectifier diode branches',lambda c,p,n:require(p['D1']=={'1':'POS','2':'DIFF_AMP'} and p['D2']=={'1':'DIFF_AMP','2':'NEG'}))])
record('choral-generator',[f'R{i}{j}' for i in range(1,4) for j in ('21','23','50','51','52','53','54')]+['J103','J203','J303'],[
 ('15k feedback and 82k negative-rail bias on all channels',lambda c,p,n:require(all(c[f'R{i}21']=='15k' and c[f'R{i}23']=='82k' and set(p[f'R{i}23'].values())=={'-12V',f'CH{i}_AINM'} for i in range(1,4)))),
 ('15 added 22 ohm clock resistors are present',lambda c,p,n:require(all(c[f'R{i}{j}']=='22' for i in range(1,4) for j in range(50,55)))),
 ('IN, CV and 1V normals chain channels 1 to 2 to 3',lambda c,p,n:require(all(p[f'J{i}0{j}']['TN']==('GND' if i==1 else f'CH{i-1}_{kind}') for i in range(1,4) for j,kind in ((1,'IN'),(2,'CV'),(3,'VPO')))))])
record('valmorification',['Q1','Q2','Q3','Q4','D1','D2','R24','R1','R2'],[
 ('Corrected PNP/NPN assignments',lambda c,p,n:require([c[f'Q{i}'] for i in range(1,5)]==['BC857','BC847','BC857','BC847'])),
 ('Rise/fall bias follows 100k PCB and BOM',lambda c,p,n:require(c['R1']==c['R2']=='100k')),
 ('Documented LED protection added without changing source 3k3 drive',lambda c,p,n:require(c['R24']=='3k3' and set(p['R24'].values())=={'ENV','LED'} and p['D1']=={'1':'GND','2':'LED'} and p['D2']=={'1':'LED','2':'GND'} and c['D2']=='1N4148W' and set(n['LED'])=={('R24','2'),('D1','2'),('D2','1')}))])
record('bindubba',['J31','J32'],[
 ('Unpatched slew-CV switch contacts are unconnected',lambda c,p,n:require(all(p[r]['TN'].startswith('unconnected-') and n[p[r]['TN']]==[(r,'TN')] for r in ('J31','J32'))))])
record('divide-and-conquer',['U8','U9'],[
 ('Divide-by-7 XOR feedback from final Q, not inverted Q',lambda c,p,n:require(p['U9']['8']==p['U8']['1']=='DIV7' and p['U8']['2']=='SEVEN_NB'))])
(O/'source-spotchecks.json').write_text(json.dumps(results,indent=2)+'\n')
print('Targeted native-netlist source checks passed for',len(results),'modules; this is not formal upstream equivalence.')
