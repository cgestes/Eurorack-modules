#!/usr/bin/env python3
"""Regression checks against the A2.2 reference mapping. Run with Python 3 and KiCad 10."""
import itertools, csv, subprocess, json, os, re, collections, tempfile, shutil
import xml.etree.ElementTree as ET
from pathlib import Path
assert __debug__, "Do not disable assertions."
HERE = Path(__file__).resolve().parent
DEST = HERE.parent
CLI = os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
LIBBASE = Path(os.environ.get('KICAD10_FOOTPRINT_DIR','/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'))
fixtures = json.loads((HERE/'baseline.json').read_text())
def jread(s):
 return fixtures[s]

def nat(r):return re.sub(r'\d+',lambda t:t.group(0).zfill(4),r)
def eq(x,y):
 assert x==y,(x,y)
def one(seq):
 seq=list(seq)
 assert len(seq)==1,seq
 return seq[0]
def ohm(s):
 return float(re.split(r'\s',s)[0].replace('k','.').replace('R','.').replace('M','.'))*(1e3 if 'k'in s else 1e6 if 'M'in s else 1.)
def norm(s):return 'NC' if s.startswith('unconnected-')else s.split('/')[-1]
panel=[['module','panel_id','symbol_refs','x_mm','y_mm','function']]
harness=[['module','ref','function','pins','pin','net']]
bom=[['module','quantity','value','candidate footprint','refs','confirmation']]
report=[]
pairs=[i+s for i in '123456'for s in 'LR']
class Test:
 def __init__(self,m):
  self.m=m
  self.panel=jread(m+'-map');self.design=jread(m)
  self.data=d=ET.parse(TMP/(m+'.xml'))
  parts={t.get('ref'):t for t in d.findall('.//components/comp')}
  eq(set(parts),set(self.design))
  self.val={k:v.findtext('value') for k,v in parts.items()}
  self.pin=p=collections.defaultdict(dict);self.adj=collections.defaultdict(list);self.ops=[];self.mux={};self.vca={};self.inv={};self.oc={}
  for n in d.findall('.//nets/net'):
   name=n.get('name')
   assert len(n)>1 or name.startswith('unconnected-'),(m,name)
   for e in n:
    ref,no=e.get('ref'),e.get('pin')
    assert no not in p[ref]
    p[ref][no]=name
  fps=set();group=collections.defaultdict(list)
  for ref,t in parts.items():
   v=self.val[ref]; fp=t.findtext('footprint')or ''
   eq(v,self.design[ref]['value']);eq(fp,self.design[ref]['fp'])
   eq(set(p[ref]),set(self.design[ref]['pins']))
   a=p[ref]
   if fp and (LIBBASE.is_dir() or fp.startswith('MixerLocal:')):
    lib,foot=fp.split(':')
    land=(DEST/m if lib=='MixerLocal' else LIBBASE)/(lib+'.pretty')/(foot+'.kicad_mod')
    eq(set(re.findall(r'\(pad "([^"]+)"',land.read_text())),set(a))
   elif not fp:fps.add(ref)
   group[v,fp].append(ref)
   typ=t.find('libsource').get('part')
   if typ in ['R','RV','C','CV','Lamp','D']:
    for e,o in [('1','2'),('2','1')]:self.adj[a[e]].append((v,a[o],ref,e))
   def get(*nums):return tuple(a[str(x)]for x in nums)
   if v in ['OPA4991','OPA1679','MCP6004','OPA1688']:
    eq(get(8,4) if v=='OPA1688'else get(4,11),('+5C','GND') if v=='MCP6004' else ('+12A','-12A'))
    for i,j,k in [(3,2,1),(5,6,7),(10,9,8),(12,13,14)][:2 if v=='OPA1688' else 4]:
     self.ops.append((*get(i,j,k),v))
   if v.startswith('SSI'):
    eq(get(16,9,8) if v=='SSI2164'else get(10,6,5),('+12A','-12A','GND'))
    eq(norm(a['1']),'NC')
    for i,j,k in ([(2,3,4),(7,6,5),(10,11,12),(15,14,13)] if v=='SSI2164'else [(2,3,4),(9,8,7)]):
     inn,ctl,out=get(i,j,k)
     self.vca[inn]=(ctl,out,v)
   if v=='TMUX1574':
    eq(get(16,8,15),('+5C','GND','DISABLE'))
    eq(get(9,10,11,12,13,14),('GND',)*6)
    for i,j,z in [(2,3,4),(5,6,7)]:self.mux[a[str(i)]]=get(j,1,z)
   if v=='TLV1702':
    eq(get(8,4),('+5C','GND'))
    for i,j,k in [(2,3,1),(6,5,7)]:self.oc[a[str(i)]]=get(j,k)
   if v=='74HC14':
    eq(get(14,7),('+5C','GND'))
    for i,j in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]:self.inv[a[str(i)]]=a[str(j)]
   if v=='L78M05CDT':eq(get(1,2,3),('+12A','GND','+5C'))
   if typ in ['Jack','TRS']:eq(a['S'],'GND')
   if typ=='Dual':eq(get(1,4),('GND','GND'))
  eq(self.link('+5C','910R'),'GND')
  eq(self.link('/Supply/RAW_P','SS14',2),'+12A')
  if m!='B-CV':eq(self.link('/Supply/RAW_N','SS14',1),'-12A')
  for (v,fp),refs in sorted(group.items(),key=lambda z:nat(z[1][0])):
   note='Select part and assign footprint' if not fp else 'Verify panel and pin orientation' if refs[0].startswith(('J','RV'))else ''
   bom.append([m,len(refs),v,fp,' '.join(sorted(refs,key=nat)),note])
  eq(fps,{'SW1','SW2','SW3','SW4','SW5','SW6',self.panel['hpjack'],one(k for k in parts if self.val[k]=='SSI2162')} if m=='B-MIX' else set())
  mechrows=[r for r in csv.DictReader(open(DEST/'Panel-map.csv',encoding='utf-8')) if r['module']==m]
  eq(set(self.panel),set(r['panel_id']for r in mechrows))
  for r in mechrows:
   refs=self.panel[r['panel_id']]
   eq(refs,r['symbol_refs'])
   assert all(k in parts for k in refs.split())
   panel.append(r)
  for ref,tag,signals in jread(m+'-hdr'):
   nets=[norm(p[ref][str(i+1)])for i in range(len(signals))]
   eq(nets,[(s or 'NC').lstrip('@')for s in signals])
   if tag!='POWER':
    eq(nets[1::2],['GND']*(len(nets)//2))
    names={'CV IN':['CV'+x for x in pairs]+['GND'],'CV OUT':['CV'+x for x in pairs]+['GND'],'ROW OUT':['THRU'+x for x in pairs],'ROW IN':['IN'+x for x in pairs],'SUM UP':['UP'+c+s for c in 'ABC' for s in 'LR']+['GND'],'SUM DOWN':['DN'+c+s for c in 'ABC'for s in 'LR']+['GND'],'MAIN UP':['UPML','UPMR','GND'],'MAIN DOWN':['DNML','DNMR','GND']}
    eq(nets[::2],names[tag])
   else:
    eq(nets,(['NC']*2 if m=='B-CV' else ['RAW_N']*2)+['GND']*6+['RAW_P']*2)
   for j,net in enumerate(nets,1):harness.append([m,ref,tag,len(nets),j,net])
  assert 'Errors 0  Warnings 0' in (TMP/(m+'.erc')).read_text()
  report.append(f"{m}    {len(d.findall('.//design/sheet'))} sheets, {len(parts)} parts, {len(d.findall('.//nets/net'))} nets including NC, {sum(map(len,p.values()))} pins, {len(mechrows)} panel sites. Unassigned footprints {', '.join(sorted(fps,key=nat))or 'none'}.")
 def link(self,x,v,pin=None):
  return one(n for a,n,ref,h in self.adj[x] if a==v and (not pin or h==str(pin)))
 def follow(self,src,k):
  return one(o for pl,m,o,v in self.ops if pl==src and m==o and v==k)
 def invert(self,src,rin,rf):
  a=self.link(src,rin,1)
  o=one(o for pl,neg,o,k in self.ops if pl=='GND' and neg==a)
  eq(self.link(a,rf,1),o)
  return o
 def jack(self,key,pin):return self.pin[self.panel[key]][str(pin)]
 def sumtest(self,c,s):
  mix=self.m=='B-MIX';tag=c+s
  eq(self.link('UP'+tag,'1M'),'GND')
  buf=self.follow('UP'+tag,'OPA4991')
  ratio='10k' if mix else '47k'
  tap=self.link(buf,ratio)
  for i in '123456':
   src='POST'+i+s if mix else 'S'+i+tag
   eq(self.link(src,ratio,1),tap)
  eq(sum(a==ratio for a,*_ in self.adj[tap]),8)
  neg=one(o for pl,m,o,k in self.ops if pl=='GND' and m==tap)
  eq(self.link(tap,ratio,1),neg)
  eq(self.link(tap,'22p' if mix else '10p'),neg)
  if mix:eq(neg,'MAIN_N'+s)
  pos=self.invert(neg,'10k','10k')
  eq(self.link(pos,'100R'),'DN'+tag)
  key='main'+s if mix else 'out'+tag
  eq(self.link(pos,'1k'),self.jack(key,'T'))
  eq(norm(self.jack(key,'TN')),'NC')
  return pos,neg
 def metertest(self,sources,site,i=None):
  env=one(set(self.link(n,'BAS70WS',2) for n in sources))
  top=self.link(env,'2k2');eq(self.link(top,'100n'),'GND')
  tap=self.link(top,'180k');eq(self.link(tap,'39k'),'GND')
  emit,drive=one((m,o)for pl,m,o,k in self.ops if pl==tap and k=='MCP6004')
  q=one(t for r,t in self.pin.items()if r.startswith('Q')and t['1']==self.link(drive,'1k'))
  eq(q['2'],emit);eq(self.link(emit,'1k'),'GND')
  eq(self.link(emit,'470k'),'+5C')
  for j,led in enumerate(self.panel[site].split()):
   eq(self.val[led],['GREEN','RED'][j])
   if i or not j:
    eq(self.pin[led]['1'],q['3'])
    eq(self.link(self.pin[led]['2'],'330R'),('MUTE' if j else 'LIVE')+i if i else 'OK_'+site[-1])
   else:
    eq(env,'PK_'+site[-1])
    sense=self.link(env,'470k')
    eq(self.link(sense,'100k'),'GND')
    ref,oc=self.oc[sense]
    eq(self.link(ref,'26k1'),'+5C');eq(self.link(ref,'10k'),'GND')
    hold=self.link(oc,'1k')
    eq(self.link(hold,'470k'),'+5C');eq(self.link(hold,'47n'),'GND')
    red=self.inv[hold]
    eq(self.inv[red],'OK_'+site[-1])
    eq(self.pin[led]['1'],'GND')
    eq(self.link(red,'1k5'),self.pin[led]['2'])
 def part(self,value):
  return self.pin[one(r for r,v in self.val.items() if v==value)]
 def protect(self):
  u=self.part('LTC2909ITS8-5')
  eq([u[x]for x in '467'],['GND','+5C','GND']);eq(norm(u['8']),'NC')
  eq(self.link(u['1'],'191k'),'+12A');eq(self.link(u['1'],'10k'),'GND')
  eq(self.link(u['2'],'210k'),'-12A');eq(self.link(u['2'],'10k'),u['3'])
  eq(self.link(u['2'],'BAT54WS',1),'GND')
  eq(self.link(u['5'],'15k'),'+5C');eq(self.link(u['5'],'470k'),'GND')
  eq(self.part('2N7002'),{'1':u['5'],'2':'GND','3':'DISABLE'})
  eq(self.link('DISABLE','10k'),'+5C')
  relay=self.part('AQW212S')
  eq(relay['2'],relay['3']);eq(relay['4'],'DISABLE')
  eq(self.link(relay['1'],'200R'),'+5C')
  eq(self.link('VMUTE','2k',2),'+5C');eq(self.link('VMUTE','2k',1),'GND')
  eq(self.link('VMUTE','22u/10V'),'GND')
  for s,a,b in [('L','8','7'),('R','6','5')]:
   eq((relay[a],relay[b]),('DRV_'+s,'PH_'+s))
   eq(self.link(relay[a],'100k'),'GND');eq(self.link(relay[b],'100k'),'GND')
   eq(relay[b],self.jack('hpjack','T'if s=='L'else'R'))
   eq(len(self.adj[relay[b]]),1)
  eq(len(self.mux),12)
  eq(len([1 for v in self.val.values()if v=='TMUX1574']),6)

 def cell(self,n,phone=False):
  vin=self.link(n,'22k'if phone else '33k',1)
  ctl,out,v=self.vca[vin]
  eq(v,'SSI2162' if phone else 'SSI2164')
  eq(self.link(self.link(vin,'110R'if phone else '220R'),'2n5'if phone else '1n2'),'GND')
  o=one(o for pl,m,o,k in self.ops if pl=='GND' and m==out)
  eq(self.link(out,'4k7' if phone else '33k'),o)
  return ctl,o
 def mix(self):
  for i in '123456':
   eq(self.jack('in'+i+'L','TN'),'GND');eq(self.jack('in'+i+'R','TN'),self.jack('in'+i+'L','T'))
   for j in ('1','3'):eq(self.jack('mode'+i,j),'GND')
   sw=self.jack('mode'+i,'2')
   eq(self.link(sw,'10k'),'+5C');eq(self.inv[sw],'LIVE'+i);eq(self.inv['LIVE'+i],'MUTE'+i)
   self.metertest([a+i+s for s in 'LR' for a in 'PN'],'sig'+i,i)
   for a,s in enumerate('LR'):
    t=i+s;src=self.jack('in'+t,'T')
    raw=self.link(self.link(src,'2k2'),'1u/25V')
    eq(self.link(raw,'100k'),'GND');eq(self.follow(raw,'OPA4991'),'P'+t)
    eq(self.invert('P'+t,'10k','10k'),'N'+t)
    eq(self.jack('vol'+i,3+3*a),'N'+t)
    vc,post=self.cell(self.follow(self.jack('vol'+i,2+3*a),'OPA4991'))
    eq(post,'POST'+t);eq(self.link(post,'100R'),'THRU'+t)
    half=self.link('CV'+t,'1k9')
    eq(self.link(half,'2k'),'GND')
    hi,sel,z=self.mux[half]
    eq((hi,sel),('VMUTE','MUTE'+i));eq(self.link(z,'2M2'),'VMUTE')
    diff=self.link(z,'43k')
    eq(self.link(diff,'33n'),'GND')
    fin=self.link(diff,'10k')
    n=one(m for pl,m,o,k in self.ops if pl==fin and o==vc and k=='MCP6004')
    eq(self.link(n,'3k32'),vc);eq(self.link(n,'10k'),'GND')
  self.protect()
  eq(self.jack('phones',3),'GND')
  span=self.jack('phones',1);pot=self.jack('phones',2)
  eq(self.link(pot,'1M'),span)
  raw=one(pl for pl,m,o,k in self.ops if m==o==span)
  eq(self.link(raw,'10k'),'+5C');eq(self.link(raw,'19k6'),'GND')
  w=self.follow(pot,'MCP6004')
  inv=self.link(span,'10k')
  knee=self.link(inv,'30k')
  assert (w,inv,knee,'MCP6004') in self.ops
  combo=self.link(knee,'10k')
  eq(self.link(w,'16k9'),combo);eq(self.link(combo,'220n'),'GND')
  phvc=self.follow(combo,'MCP6004')
  for s in 'LR':
   bus,neg=self.sumtest('M',s)
   self.metertest([bus,neg],'meter'+s)
   vc,out=self.cell(neg,True);eq(vc,phvc)
   eq(self.link(self.follow(out,'OPA1688'),'33R / 0.25W'),'DRV_'+s)
 def send(self):
  eq(sum(z=='OPA4991' for z in self.val.values()),5)
  for t in pairs:
   eq(self.link('IN'+t,'1M'),'GND')
   buf=self.follow('IN'+t,'OPA4991')
   eq(self.link(buf,'100R'),'THRU'+t)
   i,s=t;offset='LR'.index(s)*3
   for c in 'ABC':
    eq(self.jack('aux'+i+c,3+offset),buf)
    eq(self.jack('aux'+i+c,2+offset),'S'+i+c+s)
  for c in 'ABC':
   outs=[z for s in 'LR' for z in self.sumtest(c,s)]
   self.metertest(outs,'meter'+c)
 def cv(self):
  def clip(x):return min(5,max(0,x))
  def T(x):return (x+7.5*clip(5*x-20))/8.5
  def solve(node):
   if node in known:return known[node]
   if node in amap:
    pl,m=amap[node];val=solve(pl)
    if node!=m:
     other=[(r,n)for r,n in adj(m) if n!=node]
     fb=one(r for r,n in adj(m)if n==node)
     val+=fb*sum((val-solve(n))/r for r,n in other)
    val=clip(val)
   else:val=sum(solve(n)/r for r,n in adj(node))/sum(1/r for r,n in adj(node))
   known[node]=val
   return val
  def adj(key):return [(ohm(a),n)for a,n,ref,_ in self.adj[key] if ref.startswith('R')]
  amap={o:(pl,m)for pl,m,o,k in self.ops}
  ncase=0;worst=0
  for i in '123456':
   eq(self.jack('bal'+i,3),'+5C');eq(self.jack('bal'+i,1),'GND')
   eq(self.jack('bcv'+i,'TN'),'GND')
   eq(self.link(self.jack('vca'+i,'TN'),'470R'),'+5C')
   for k,bal,vca in itertools.product([0,1.25,2.5,3.75,5],[-5,-2.5,-1,0,1,2.5,5],[0,.25,.5,1,2,2.5,4,5]):
    known={'GND':0,'+5C':5,self.jack('bal'+i,2):k,self.jack('bcv'+i,'T'):bal,self.jack('vca'+i,'T'):vca}
    for s,pol in [('L',1),('R',-1)]:
     src=self.link('CV'+i+s,'100R')
     nominal=clip(T(clip(5-vca))+T(clip(pol*(2*k+bal-5))))
     diff=abs(solve(src)-nominal)
     assert diff<1e-8,(diff,i,s,k,bal,vca,nominal,solve(src))
     ncase+=1;worst=max(worst,diff)
  report.append(f'B-CV   {ncase} ideal command checks across all channels passed. Maximum difference {worst:.3g} V before the cable resistors. This is floating-point agreement only.')
if __name__=='__main__':
 if not LIBBASE.is_dir(): print('No footprint library found. Skipping physical pad-number comparisons.')
 with tempfile.TemporaryDirectory() as td:
  TMP=Path(td)
  for m in ['B-MIX','B-SEND','B-CV']:
   folder=TMP/m
   shutil.copytree(DEST/m,folder)
   root=folder/(m+'.kicad_sch')
   def run(*args):
    subprocess.run([CLI,'sch',*args,str(root)],check=True,stdout=subprocess.PIPE, stderr=subprocess.PIPE)
   run('erc','--exit-code-violations','-o',str(TMP/(m+'.erc')))
   run('export','netlist','--format','kicadxml','-o',str(TMP/(m+'.xml')))
   obj=Test(m)
   getattr(obj,m[2:].lower())()
  for line in report: print(line)
  print('PASS',len(panel)-1,'panel sites',len(harness)-1,'header pins')
