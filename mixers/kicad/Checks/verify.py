#!/usr/bin/env python3
"""Check the three KiCad projects. Run with Python 3, KiCad 10 and ngspice.

Reads fresh netlists, so it tests what KiCad sees and not what the generator meant.
  1. ERC, part numbers, values, pins and footprints against baseline.json
  2. Every signal path from jack to jack, supply pins, meters and cable headers
  3. Phase margin of every op-amp stage
  4. The B:CV law, simulated from its own netlist into the B:MIX input, and its op-amp inputs against the rails
"""
import cmath, collections, csv, json, math, os, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
assert __debug__, "Do not disable assertions."
HERE = Path(__file__).resolve().parent
DEST = HERE.parent
sys.path.insert(0, str(DEST.parent/'tools'))
sys.dont_write_bytecode = True
import values as v
CLI = os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
LIBBASE = Path(os.environ.get('KICAD10_FOOTPRINT_DIR','/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'))
MODULES = ('B-MIX','B-SEND','B-CV')
PAIRS = [i+s for i in '123456' for s in 'LR']
BUF, CTL = 'OPA1679', 'TLV9064'
UNITS = {'OPA1688':[(3,2,1),(5,6,7)]}
QUAD = [(3,2,1),(5,6,7),(10,9,8),(12,13,14)]
PAIR = {v.D_CLAMP:('13','32'),v.D_COMK:('13','23'),v.D_COMA:('31','32')}   # anode and cathode pins

def nat(r): return re.sub(r'\d+',lambda t:t.group(0).zfill(4),r)
def eq(x,y): assert x==y,(x,y)
def one(seq):
 seq=list(seq)
 assert len(seq)==1,seq
 return seq[0]

class Module:
 def __init__(self,m,project,xml,fixtures):
  self.m=m;self.panel=fixtures[m+'-map'];design=fixtures[m]
  d=ET.parse(xml)
  parts={t.get('ref'):t for t in d.findall('.//components/comp')}
  eq(set(parts),set(design))
  self.val={k:t.findtext('value') for k,t in parts.items()}
  self.pin=collections.defaultdict(dict);nets=d.findall('.//nets/net')
  for n in nets:
   name=n.get('name')
   assert len(n)>1 or name.startswith('unconnected-'),(m,name)
   for e in n:
    assert e.get('pin') not in self.pin[e.get('ref')]
    self.pin[e.get('ref')][e.get('pin')]=name
  self.adj=collections.defaultdict(list);self.diodes=[];self.spare=[];self.ops=[];self.vca={};self.inv={};self.oc={}
  group=collections.defaultdict(list);rails=collections.Counter()
  for ref,t in parts.items():
   val=self.val[ref];fp=t.findtext('footprint') or '';a=self.pin[ref]
   eq((val,fp,set(a)),(design[ref]['value'],design[ref]['fp'],set(design[ref]['pins'])))
   assert fp,(m,ref,'no footprint')
   lib,foot=fp.split(':')
   if lib=='MixerLocal' or LIBBASE.is_dir():
    land=(project if lib=='MixerLocal' else LIBBASE)/(lib+'.pretty')/(foot+'.kicad_mod')
    eq(set(re.findall(r'\(pad "([^"]+)"',land.read_text())),set(a))
   group[val,fp].append(ref)
   for x,y in PAIR.get(val,()):
    if a[x].startswith('unconnected-'):self.spare.append((val,a[y]));continue
    self.diodes.append((a[x],a[y]))
    self.adj[a[x]].append(('diode',a[y],ref,'A'));self.adj[a[y]].append(('diode',a[x],ref,'K'))
   if ref[0] in 'RCDF' and ref[1]!='V' and val not in PAIR:
    eq(len(a),2)
    for e,o in ('12','21'):self.adj[a[e]].append((val,a[o],ref,e))
   def get(*nums):return tuple(a[str(x)] for x in nums)
   if val in (BUF,CTL,'OPA1688'):
    eq(get(8,4) if val=='OPA1688' else get(4,11),('+5C','GND') if val==CTL else ('+12A','-12A'))
    self.ops+=[(*get(*u),val) for u in UNITS.get(val,QUAD)]
   if val=='SSI2164':
    eq(get(16,9,8),('+12A','-12A','GND'))
    assert a['1'].startswith('unconnected-')   # Class AB
    for i,c,o in [(2,3,4),(7,6,5),(10,11,12),(15,14,13)]:self.vca[a[str(i)]]=get(c,o)
   if val=='LM2903B':
    eq(get(8,4),('+5C','GND'))
    for i,j,k in [(2,3,1),(6,5,7)]:self.oc[a[str(i)]]=get(j,k)
   if val=='74HC14':
    eq(get(14,7),('+5C','GND'))
    for i,j in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]:self.inv[a[str(i)]]=a[str(j)]
   if ref[0]=='U' and val!='L78M05CDT':rails.update({'+5C'} if val in (CTL,'LM2903B','74HC14') else {'+12A','-12A'})
   if val=='L78M05CDT':eq(get(1,2,3),('+12A','GND','+5C'))
   if ref[0]=='J' and 'S' in a:eq(a['S'],'GND')
   if fp.endswith('T18_dual'):eq(get(1,4),('GND','GND'))
  for rail,count in rails.items():
   assert self.links(rail,v.C_BYP).count('GND')>=count,(m,rail,'one bypass capacitor per chip')
  self.probes(parts)
  self.power()
  self.bom=[[m,len(refs),val,fp,' '.join(sorted(refs,key=nat)),
   'Verify panel and pin orientation' if refs[0].startswith(('J','RV')) else ''] for (val,fp),refs in sorted(group.items(),key=lambda z:nat(z[1][0])) if not refs[0].startswith('TP')]
  self.headers(fixtures[m+'-hdr'])
  self.count=f"{len(d.findall('.//design/sheet'))} sheets, {len(parts)} parts, {len(nets)} nets including NC, {sum(map(len,self.pin.values()))} pins, {len(self.panel)} panel sites"

 # Net tracing. A part is named by its value, and pin selects its end on net x.
 def links(self,x,val,pin=None):
  return [n for a,n,ref,h in self.adj[x] if a==val and (not pin or h==str(pin))]
 def link(self,x,val,pin=None):
  return one(self.links(x,val,pin))
 def part(self,val):
  return self.pin[one(r for r,w in self.val.items() if w==val)]
 def jack(self,key,pin):return self.pin[self.panel[key]][str(pin)]
 def follow(self,src,k):
  return one(o for p,n,o,w in self.ops if p==src and n==o and w==k)
 def amp(self,neg,k,plus='GND'):
  """Output of the op-amp whose inputs are plus and neg."""
  return one(o for p,n,o,w in self.ops if (p,n,w)==(plus,neg,k))
 def feedback(self,neg,out,r,c):
  assert out in self.links(neg,r),(neg,out,r)
  eq(self.link(neg,c),out)

 def probes(self,parts):
  """The bare pads TP1 to TP22 of B:MIX. Each is alone on nothing but its own net, and is no part to buy."""
  refs=sorted((r for r in parts if r.startswith('TP')),key=nat)
  eq(refs,[f'TP{j}' for j in range(1,len(v.TEST_POINTS)+1)] if self.m=='B-MIX' else [])
  eq([self.val[r] for r in refs],v.TEST_POINTS if refs else [])
  on=collections.Counter(n for r,a in self.pin.items() if not r.startswith('TP') for n in a.values())
  for r in refs:
   eq(self.pin[r],{'1':self.val[r]});assert on[self.val[r]]>1,(r,'the net has no circuit')
  marked={t.get('ref') for t in parts.values() if any(q.get('name')=='exclude_from_bom' for q in t.findall('property'))}
  eq(marked,set(refs))

 def power(self):
  assert 'GND' in self.links('+5C',v.R_PRELOAD)
  rails=[('SI2307CDS','RAW_P','+12A',1)]+([] if self.m=='B-CV' else [('SI2304DDS','RAW_N','-12A',2)])
  for q,raw,rail,pin in rails:
   fet=self.part(q)
   eq((fet['1'],fet['3']),('GND',raw if self.m=='B-MIX' else '/Supply/'+raw))
   eq(self.link(fet['2'],v.FERRITE),rail)
   eq(self.link(rail,v.C_ELEC,pin),'GND')
   eq(self.link(rail,v.C_BULK),'GND')

 def headers(self,rows):
  ud=lambda x,b:[x+c+s for c in b for s in 'LR']
  expect={'CV IN':['CV'+x for x in PAIRS]+['GND'],'CV OUT':['CV'+x for x in PAIRS]+['GND'],
   'ROW OUT':['THRU'+x for x in PAIRS],'ROW IN':['IN'+x for x in PAIRS],
   'SUM UP':ud('UP','ABC')+['UP_REF'],'SUM DOWN':ud('DN','ABC')+['GND'],
   'MAIN UP':ud('UP','M')+['UP_REF'],'MAIN DOWN':ud('DN','M')+['GND']}
  self.harness=[]
  for ref,tag,signals in rows:
   nets=['NC' if n.startswith('unconnected-') else n.split('/')[-1] for n in (self.pin[ref][str(i+1)] for i in range(len(signals)))]
   if tag=='POWER':eq(nets,(['NC']*2 if self.m=='B-CV' else ['RAW_N']*2)+['GND']*6+['RAW_P']*2)
   else:
    eq(nets[1::2],['GND']*(len(nets)//2));eq(nets[::2],expect.pop(tag))
   self.harness+=[[self.m,ref,tag,len(nets),j,net] for j,net in enumerate(nets,1)]

 # Blocks used by more than one module
 def bus(self,c,s,local):
  """Local sum, then BUS = -NEG + UP - UP_REF. Returns the two op-amp outputs."""
  mix=c=='M';r,cf=(v.R_MAIN,v.C_MAIN) if mix else (v.R_SEND,v.C_SEND);tag=c+s
  node=one({self.link(n,r,1) for n in local})
  eq(sum(a==r for a,*_ in self.adj[node]),7)
  neg=self.amp(node,BUF);self.feedback(node,neg,r,cf)
  plus=self.link('UP'+tag,v.R_UP);eq(self.link(plus,v.R_UPG),'GND')
  minus,out=one((n,o) for p,n,o,k in self.ops if p==plus and k==BUF)
  self.feedback(minus,out,v.R_BUS,v.C_BUS)
  eq(sorted(self.links(minus,v.R_BUS)),sorted([out,neg,'UP_REF']))
  eq(len(self.adj[minus]),4);eq(len(self.adj[plus]),2)
  eq(self.link('UP_REF',v.R_REFPD),'GND')
  if mix:eq(out,'BUS_'+s)
  eq(self.link(out,v.R_LINK),'DN'+tag)
  key='main'+s if mix else 'out'+tag
  eq(self.link(out,v.R_OUT),self.jack(key,'T'))
  assert self.jack(key,'TN').startswith('unconnected-')
  return neg,out

 def meter(self,sources,site,i=None):
  """Peak detector and LED driver. i is the channel number of an input meter."""
  env=one({self.link(x,'diode','A') for n in sources for x in self.links(n,v.R_MIN if i else v.R_MOUT) if self.links(x,'diode','A')})
  eq(len(self.links(env,'diode','K')),len(sources))
  top=env if i else self.link(env,v.R_MATT)
  eq(self.link(top,v.C_MET),'GND')
  tap=self.link(top,v.R_DIVT);eq(self.link(tap,v.R_DIVB),'GND')
  emit,drive=one((n,o) for p,n,o,k in self.ops if p==tap and k==CTL)
  q=one(t for r,t in self.pin.items() if r[0]=='Q' and t['1']==self.link(drive,v.R_BASE))
  eq(q['2'],emit);eq(self.link(emit,v.R_EMIT),'GND');eq(self.link(emit,v.R_DARK),'+5C')
  green,red=self.panel[site].split()
  eq((self.val[green],self.val[red]),('GREEN','RED'))
  k,a=self.pin[green]['1'],self.pin[green]['2'];eq(k,q['3'])
  if i:
   eq(a,f'/Channel_{i}/LIVE')
   eq((self.pin[red]['1'],self.pin[red]['2']),(q['3'],'MUTE'+i))
   return
  eq((env,a),('PK_'+site[-1],'OK_'+site[-1]))
  sense=self.link(env,v.R_DIVT);eq(self.link(sense,v.R_DIVB),'GND')
  ref,oc=self.oc[sense]
  eq(self.link(ref,v.R_TRIPT),'+5C');eq(self.link(ref,v.R_TRIPB),'GND')
  hold=self.link(oc,v.R_DIS);eq(self.link(hold,v.R_HOLD),'+5C');eq(self.link(hold,v.C_HOLD),'GND')
  warn=self.inv[hold];eq(self.inv[warn],a)
  eq(self.pin[red]['1'],'GND');eq(self.link(warn,v.R_RED),self.pin[red]['2'])

 # One test per module
 def mix(self):
  count=collections.Counter(self.val.values())
  eq((count[BUF],count[CTL],count['SSI2164'],count['OPA1688']),(7,8,3,1))
  for i in '123456':
   ch=f'/Channel_{i}/';mute,live='MUTE'+i,ch+'LIVE'
   eq(self.jack(f'in{i}L','TN'),'GND');eq(self.jack(f'in{i}R','TN'),self.jack(f'in{i}L','T'))
   for j in '13':eq(self.jack('mode'+i,j),'GND')
   sw=self.jack('mode'+i,2);eq(self.link(sw,v.R_PULL),'+5C')
   deb=self.link(sw,v.R_DEB);eq(self.link(deb,v.C_DEB),'+5C')
   eq((self.inv[deb],self.inv[live]),(live,mute))
   eq(self.val[self.panel['vol'+i]],v.POT_LEVEL)
   eq((self.jack('vol'+i,3),self.jack('vol'+i,1)),('GND','+5C'))
   ends=self.links(self.jack('vol'+i,2),v.R_TAPER)   # shunt and filter resistor
   eq((len(ends),ends.count('GND')),(2,1))
   filt=one(x for x in ends if x!='GND');eq(self.link(filt,v.C_LVL),'GND')
   level=self.follow(filt,CTL)
   ramp=self.link(mute,v.R_CLOSE);eq(self.link(ramp,v.C_SLEW),'GND')
   eq(self.link(self.link(mute,'diode','K'),v.R_OPEN),ramp)
   ramp=self.follow(ramp,CTL)
   self.meter([ch+'N_L',ch+'N_R'],'sig'+i,i)
   for s in 'LR':
    t=i+s;n=ch+'N_'+s
    rf=self.link(self.jack('in'+t,'T'),v.R_RF);eq(self.link(rf,v.C_RF),'GND')
    neg=self.link(self.link(rf,v.C_AC),v.R_IN)
    eq(self.amp(neg,BUF),n);self.feedback(neg,n,v.R_IN,v.C_IN)
    cell=one(x for x in self.links(n,v.R_VCA) if x in self.vca)
    eq(self.link(self.link(cell,v.R_SNUB),v.C_SNUB),'GND')
    vc,iv=self.vca[cell];eq(vc,'VC'+t)
    eq(self.amp(iv,BUF),'POST'+t);self.feedback(iv,'POST'+t,v.R_VCA,v.C_IV)
    eq(self.link('POST'+t,v.R_LINK),'THRU'+t)
    eq(self.link('CV'+t,v.R_CVPD),'GND')
    fcv=self.link('CV'+t,v.R_CVF);eq(self.link(fcv,v.C_CVF),'GND')
    node=self.link(fcv,v.R_LEG)
    eq(sorted(self.links(node,v.R_LEG)),sorted([fcv,level,ramp]))
    neg=one(q for p,q,o,k in self.ops if p==node and o==vc and k==CTL)
    self.feedback(neg,vc,v.R_SUMG,v.C_SUMG);eq(sorted(self.links(neg,v.R_SUMG)),sorted([vc,'GND']))
  eq(sorted(self.spare),[(v.D_COMK,'MUTE'+i) for i in '123456'])
  # Both halves of the stack carry the same net on every pin.
  for tag,nets in (('A',v.STACK_A),('C',v.STACK_C)):
   for side in ('control','main'):eq([self.pin[self.panel[f'stack{tag}-{side}']][str(n)] for n in range(1,37)],nets)
  eq(self.val[self.panel['phones']],v.POT_AUDIO)
  for j,s in enumerate('LR'):
   neg,bus=self.bus('M',s,['POST'+i+s for i in '123456'])
   self.meter([neg,bus],'meter'+s)
   eq(self.link(self.link(bus,v.C_AC),v.R_PH),self.jack('phones',3+3*j))
   wiper=self.jack('phones',2+3*j);eq(self.link(wiper,v.R_PHW),'GND')
   eq(self.link(self.follow(wiper,'OPA1688'),v.R_PHO),'PH_'+s);eq(self.jack('hpjack','TR'[j]),'PH_'+s)

 def send(self):
  count=collections.Counter(self.val.values());eq((count[BUF],count[CTL]),(6,1))
  for t in PAIRS:
   i,s=t;j=3*'LR'.index(s)
   rx=self.link('IN'+t,v.R_ROW_IN)
   eq(len(self.adj['IN'+t]),1);eq(self.link(rx,v.R_ROWPD),'GND')
   buf=self.follow(rx,BUF);eq(self.link(buf,v.R_LINK),'THRU'+t)
   for c in 'ABC':
    eq(self.val[self.panel['aux'+i+c]],v.POT_AUDIO)
    eq((self.jack('aux'+i+c,3+j),self.jack('aux'+i+c,2+j)),(buf,'S'+i+c+s))
  for c in 'ABC':
   self.meter([x for s in 'LR' for x in self.bus(c,s,['S'+i+c+s for i in '123456'])],'meter'+c)

 def cv(self):
  count=collections.Counter(self.val.values());eq(count[CTL],6)
  for i in '123456':
   eq(self.val[self.panel['bal'+i]],v.POT_BAL)
   eq((self.jack('bal'+i,3),self.jack('bal'+i,1)),('+5C','GND'))
   eq(self.jack('bcv'+i,'TN'),'GND');eq(self.link(self.jack('vca'+i,'TN'),v.R_NORM),'+5C')
   vc=self.link(self.jack('vca'+i,'T'),v.R_CLAMP)
   eq(sorted(d for d in self.diodes if vc in d),sorted([('GND',vc),(vc,'+5C')]))
  return law(self)

 def margins(self):
  """Lowest phase margin per op-amp type, over every stage with gain in the netlist.

  LED drivers are left out: their loop closes through a transistor, so resistors and capacitors do not describe it."""
  worst={};drivers=0
  for p,n,o,k in self.ops:
   if k not in v.GBW or n==o:continue
   yf=[];yg=[];knee=[]
   for a,x,ref,_ in self.adj[n]:
    if a=='diode':knee+=[v.num(r) for r,_,q,_ in self.adj[x] if q[0]=='R']
    elif ref[0]=='R':(yf if x==o else yg).append(('R',v.num(a)))
    elif ref[0]=='C':(yf if x==o else yg).append(('C',v.num(a)))
   if not yf:drivers+=1;continue
   assert {'R','C'}=={x for x,_ in yf},(self.m,o,'needs a resistor and a capacitor in the feedback')
   for extra in ([],[('R',r) for r in knee]) if knee else ([],):   # diodes off, then on
    pm,fc=margin(k,yf,yg+extra)
    worst[k]=min(worst.get(k,(999,)),(pm,fc,o))
  eq(drivers,list(self.val.values()).count('MMBT3904'))
  return worst

def margin(kind,yf,yg):
 a=math.radians(90-v.PM_UNITY[kind]);gbw=v.GBW[kind];p2=gbw*math.cos(a)/math.tan(a)
 def loop(f):
  s=2j*math.pi*f
  y=lambda l:sum(1/x if t=='R' else s*x for t,x in l)
  return gbw/(1j*f)/(1+1j*f/p2)*y(yf)/(y(yf)+y(yg)+s*v.C_STRAY)
 lo,hi=1e3,1e8
 for _ in range(60):
  mid=math.sqrt(lo*hi)
  if abs(loop(mid))>1:lo=mid
  else:hi=mid
 return 180+math.degrees(cmath.phase(loop(lo))),lo

def law(t):
 """Simulate the B:CV netlist into the B:MIX input and check the result in decibels."""
 num=v.num
 # Numbered nodes: KiCad net names differ only in + and - at an op-amp, which SPICE names cannot hold.
 node={n:f'n{j}' for j,n in enumerate(sorted({n for p in t.pin.values() for n in p.values()}))}
 node.update({'GND':'0','+5C':'v5'});name=node.__getitem__
 net=['* B:CV from its exported netlist',v.spice(),'V5 v5 0 {vcc}','.global v5',
  # The inputs have diodes to both rails, like the real chip. The diode figures are typical silicon, not TI data.
  '.model Desd D(IS=1e-15 N=1 RS=20)','.subckt amp p n o','B1 o 0 V=2.5*(1+tanh((V(p)-V(n))*4000))',
  *[f'D{x}{y} {y} {x} Desd' for x,y in (('p','0'),('n','0'),('v5','p'),('v5','n'))],'.ends',
  'Vk k 0 0.5','Vvca vca 0 5','Vbal bal 0 0','.options reltol=1e-5']
 for ref,p in t.pin.items():
  val=t.val[ref]
  if ref[0]=='R' and ref[1]!='V':net.append(f'{ref} {name(p["1"])} {name(p["2"])} {num(val)}')
  if val==CTL:net+=[f'X{ref}_{o} {name(p[str(a)])} {name(p[str(b)])} {name(p[str(o)])} amp' for a,b,o in QUAD]
 net+=[f'D{j} {name(a)} {name(k)} Dsch' for j,(a,k) in enumerate(t.diodes)]
 for i in '123456':
  ccw,w,cw=(name(t.jack('bal'+i,x)) for x in '123')
  net+=[f'Rcw{i} {cw} {w} R=\'{num(v.POT_BAL)}*max(1e-4,1-V(k))\'',f'Rccw{i} {w} {ccw} R=\'{num(v.POT_BAL)}*max(1e-4,V(k))\'']
  for key,src in (('vca','vca'),('bcv','bal')):
   tip,tn=(name(t.jack(key+i,x)) for x in ('T','TN'))
   net+=[f'Rplug{key}{i} {src} {tip} 0.01',f'Rnorm{key}{i} {tip} {tn} 1e9']
  net+=[f'Rload{i}{s} {name("CV"+i+s)} 0 {{r_cvpd}}' for s in 'LR']
 points=[(k/20,0,None) for k in range(21)]+[(.5,0,x/10) for x in range(0,51)]
 points+=[(k,0,x) for k in (0,.5,.75,1) for x in (-12,-5,0,1,2.5,5,8,10,12)]+[(k,b,x) for k in (0,.25,.5,1) for b in (-5,-2.5,2.5,5) for x in (None,2.5)]
 plugged=lambda on:[f'alter Rplugvca{i} {.01 if on else 1e9}' for i in '123456']+[f'alter Rnormvca{i} {1e9 if on else .01}' for i in '123456']
 # One run per temperature. The points without a VCA cable come first.
 points.sort(key=lambda q:q[2] is not None)
 outs=' '.join(f'$&v({name("CV"+x)})' for x in PAIRS)
 inputs=' '.join(f'$&v({name(x)})' for x in sorted({x for p,n,*_ in t.ops for x in (p,n)}))
 def run(temp):
  c=['.control','set numdgt=9',*plugged(False)];on=False
  for k,b,x in points:
   if x is not None and not on:c+=plugged(True);on=True
   c+=[f'alter Vk={k}',f'alter Vbal={b}',*([f'alter Vvca={x}'] if on else []),'op',f'echo POINT {outs}',f'echo INPUT {inputs}','destroy all']
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'law.cir';f.write_text('\n'.join(net+[f'.temp {temp}',*c,'quit','.endc','.end'])+'\n')
   text=subprocess.run(['ngspice','-b',str(f)],capture_output=True,text=True).stdout
  rows,pins=([[float(x) for x in l.split()[1:]] for l in text.splitlines() if l.startswith(tag)] for tag in ('POINT','INPUT'))
  eq((len(rows),{len(r) for r in rows}),(len(points),{12}));eq((len(pins),{len(r) for r in pins}),(len(points),{len(inputs.split())}))
  # B:MIX: filter resistor, three equal legs, gain-control sum, then the SSI2164 law
  leg=num(v.R_LEG);g=(1/(leg+num(v.R_CVF)))/(1/(leg+num(v.R_CVF))+2/leg)*(1+num(v.R_SUMG)/num(v.R_SUMG))/v.VC_LAW
  return {p:[-x*g for x in r]+[min(q),max(q)] for p,r,q in zip(points,rows,pins)}
 temps=(10,27,50)
 with ThreadPoolExecutor(3) as pool:res=dict(zip(temps,pool.map(run,temps)))
 for temp,r in res.items():
  for p,row in r.items():   # all six channels agree
   assert max(row[0:12:2])-min(row[0:12:2])<.01 and max(row[1:12:2])-min(row[1:12:2])<.01,(temp,p,row)
   k,b,x=p
   if 2*v.VCC*k+b>=0:assert -.1<row[12] and row[13]<v.VCC+.1,(temp,p,row[12:],'op-amp input outside its supply')
   if x is not None and x<=0:assert max(row[:12])<-90,(temp,p,row)
  db=lambda k,b=0,x=None:r[k,b,x][:2]
  assert min(db(.5))>-.05 and min(db(.5,0,5))>-.05,(temp,db(.5))
  for x,lo,hi in ((4,-2.05,-1.35),(2.5,-5,-4.25),(1,-8,-7.1)):
   assert lo<min(db(.5,0,x))<=max(db(.5,0,x))<hi,(temp,x,db(.5,0,x))
  for off,k in ((0,1),(1,0)):       # clockwise turns left down
   for x in (5,8,10,12):
    q=db(k,0,x);assert q[off]<-90 and q[1-off]>-.2,(temp,k,x,q)
  q=db(.75);assert -5<q[0]<-4 and q[1]>-.2,q
  for i in (0,1):
   seq=[r[p][i] for p in sorted((p for p in points if p[0]==.5 and p[1]==0 and p[2] is not None),key=lambda p:p[2])]
   assert all(a<=b+.02 for a,b in zip(seq,seq[1:])),seq
  for k in range(2,19):   # 10 to 90 percent. The last tenth is steep, so wiper loading shows as a few dB.
   assert abs(db(k/20)[0]-db((20-k)/20)[1])<.4,(k,db(k/20),db((20-k)/20))
  assert max(abs(a-b) for a,b in zip(db(.5,5),db(1)))<1.5,(db(.5,5),db(1))
 r=res[27];f=lambda *p:'/'.join(f'{x+0:.1f}' for x in r[p][:2])
 return (f'B-CV law from the netlist, {3*12*len(points)} outputs at 10, 27 and 50 C. L/R in dB: rest {f(.5,0,None)}; VCA 4 V {f(.5,0,4.)}, 2.5 V {f(.5,0,2.5)}, '
  f'1 V {f(.5,0,1.)}, 0.5 V {f(.5,0,.5)}, 0 V {f(.5,0,0.)}; balance 60% {f(.6,0,None)}, 75% {f(.75,0,None)}, 90% {f(.9,0,None)}, 100% {f(1.,0,None)}; 100% with VCA 12 V {f(1,0,12)}\n'
  f'B-CV op-amp inputs: at least {min(q[12] for r in res.values() for p,q in r.items() if p[1]>=0)+0:.2f} V with VCA from -12 to +12 V. {r[0,-5,None][12]:.2f} V at GR with the knob fully left and BAL at -5 V, see the breadboard list.')

def export(m,tmp):
 """ERC and netlist from a temporary copy of one project."""
 folder=tmp/m;shutil.copytree(DEST/m,folder);root=str(folder/(m+'.kicad_sch'))
 def run(*args):subprocess.run([CLI,'sch',*args,root],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 run('erc','--exit-code-violations','-o',str(tmp/(m+'.erc')))
 run('export','netlist','--format','kicadxml','-o',str(tmp/(m+'.xml')))
 assert 'Errors 0  Warnings 0' in (tmp/(m+'.erc')).read_text()
 return folder,tmp/(m+'.xml')

def load(fixtures):
 with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(3) as pool:
  files=list(pool.map(lambda m:export(m,Path(td)),MODULES))
  return {m:Module(m,*f,fixtures) for m,f in zip(MODULES,files)}

def tables(mods,panel):
 """The three CSV files in kicad/. panel holds the rows of Panel-map.csv."""
 return {
  'Panel-map.csv':[['module','panel_id','symbol_refs','x_mm','y_mm','function']]+[[r['module'],r['panel_id'],mods[r['module']].panel[r['panel_id']],r['x_mm'],r['y_mm'],r['function']] for r in panel],
  'Connector-pinout.csv':[['module','ref','function','pins','pin','net']]+[x for m in mods.values() for x in m.harness],
  'Parts-review.csv':[['module','quantity','value','candidate footprint','refs','confirmation']]+[x for m in mods.values() for x in m.bom]}

if __name__=='__main__':
 if not LIBBASE.is_dir():print('No footprint library found. Skipping the comparison with standard footprints.')
 mods=load(json.loads((HERE/'baseline.json').read_text()))
 rows=lambda f:list(csv.DictReader(open(DEST/f,encoding='utf-8')))
 panel=rows('Panel-map.csv')
 for m,t in mods.items():eq({k for k in t.panel if not k.startswith('stack')},{r['panel_id'] for r in panel if r['module']==m})
 for f,table in tables(mods,panel).items():
  eq([list(r.values()) for r in rows(f)],[[str(x) for x in r] for r in table[1:]])
 for m,t in mods.items():print(f'{m}    {t.count}')
 notes=[getattr(t,m[2:].lower())() for m,t in mods.items()]
 for m,t in mods.items():
  w=t.margins()
  assert all(x[0]>=60 for x in w.values()),w
  print(f'{m}    lowest phase margin with gain '+', '.join(f'{k} {x[0]:.0f} deg at {x[1]/1e6:.1f} MHz ({x[2]})' for k,x in sorted(w.items())))
 for x in filter(None,notes):print(x)
 print('PASS',len(panel),'panel sites',sum(len(t.harness) for t in mods.values()),'header pins')
