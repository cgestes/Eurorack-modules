"""Drawing engine for the mixer schematics: symbol library, pages, shared sheets and part numbering.

Net names passed to label(), left() and right():
  'NAME'        local to the sheet
  '@NAME'       global
  '>PIN=NAME'   output of a shared sheet, joined to global NAME on the index sheet
  '<PIN=NAME'   input of a shared sheet

A shared sheet is drawn once per copy. The copies must come out identical apart from part numbers and
chip sections, and they are saved as a single file. Copy n numbers its parts n01, n02 and so on.
Parts that belong to no copy, or to several, start at 701.
"""
from pathlib import Path
import collections
import json
import uuid
from values import REV, MIX_REV, DISPLAY

K='A2'
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/A2/r02/'+k))
def n(v):return str(round(v*1.27,5))
def pt(x,y):return n(x)+' '+n(y)
def q(s):return json.dumps(str(s),ensure_ascii=False)
def fx(sz=1,just='',hide=False,bold=False):
 return f'(effects (font (size {pt(sz,sz)})'+(' (bold yes)'if bold else '')+')'+(f' (justify {just})' if just else '')+(' (hide yes)' if hide else '')+')'
def prop(name,value,x,y,hidden=False,just='',sz=1):
 return f'(property {q(name)} {q(value)} (at {pt(x,y)} 0) {fx(sz,just,hidden)})'
def lp(x,y):return pt(x,-y)
def poly(*xy,w=.18,f='none'):
 return '(polyline (pts '+' '.join(f'(xy {lp(x,y)})'for x,y in xy)+f') (stroke (width {w})(type default))(fill (type {f})))'
def rect(x,y,X,Y):
 return f'(rectangle (start {lp(x,y)}) (end {lp(X,Y)}) (stroke(width 0.22)(type default))(fill(type background)))'
def circ(x,y,r,fill='none'):return f'(circle (center {lp(x,y)})(radius {n(r)})(stroke(width 0.18)(type default))(fill(type {fill})))'
def pin(num,name,x,y,ang=0,e='passive',leng=2):return (str(num),name,x,y,ang,e,leng)
def pspec(p):
 num,name,x,y,ang,e,leng=p
 return f'(pin {e} line (at {lp(x,y)} {ang})(length {n(leng)})(name {q(name)} {fx(.84)})(number {q(num)} {fx(.78)}))'
DB={}
def reg(name,pfx,units,foot='',hidden=False,show=False,refpos=(0,-6),valpos=(0,6),src=''):
 DB[name]=dict(name=name,pfx=pfx,units=units,foot=foot,hidden=hidden,show=show,r=refpos,v=valpos,src=src)
def libitem(key,cached=False):
 d=DB[key];name=d['name'];pfx=d['pfx']
 nm='(pin_names (offset 0.72)'+(' (hide yes)' if not d['show'] else '')+')'
 a=f'(symbol {q((K+":" if cached else "")+name)} '+('(pin_numbers (hide yes))' if d['hidden'] else '')+nm
 a+=' (exclude_from_sim no)(in_bom '+('no' if key=='Probe' else 'yes')+')(on_board yes)'
 for k,v,pos,h in [('Reference',pfx,d['r'],False),('Value',name,d['v'],False),('Footprint',d['foot'],(0,0),True),('Datasheet',d['src'],(0,0),True)]:
  a+=prop(k,v,pos[0],-pos[1],h)
 for u,(g,ps) in enumerate(d['units'],1):
  a+=f'(symbol "{name}_{u}_1" {g} '+''.join(pspec(p) for p in ps)+')'
 return a+')'
RFP='Resistor_SMD:R_0603_1608Metric'
CFP='Capacitor_SMD:C_0603_1608Metric'
DFP='Package_TO_SOT_SMD:SOT-23'
# Doseur is machine assembled and uses 0402. The regulator capacitors stay 0603 for their value under DC bias,
# and the 470 ohm preload for its 53 mW.
SMALL={RFP:'Resistor_SMD:R_0402_1005Metric',CFP:'Capacitor_SMD:C_0402_1005Metric'}
KEEP_0603=('1u','470R')
BAS70='https://www.diodes.com/assets/Datasheets/ds11007.pdf'
SO='Package_SO:SOIC-'
def passive(st,typ,shape,fp,nums=(1,2),extent=4,leng=2,top=1.7):
 for vert in [False,True]:
  ort=lambda x,y:(-y,x) if vert else (x,y)
  geom=shape(ort)
  reg(st+('V' if vert else ''),typ,[(geom,[pin(nums[0],'~',*ort(-extent,0),270 if vert else 0,leng=leng),pin(nums[1],'~',*ort(extent,0),90 if vert else 180,leng=leng)])],fp,True,False,(4,-1)if vert else(0,-top-1.6),(4,1)if vert else(0,-top))
passive('R','R',lambda t:rect(*t(-2,-.76),*t(2,.76)),RFP)
passive('FB','FB',lambda t:rect(*t(-2,-.9),*t(2,.9))+poly(t(-1.6,.9),t(1.6,-.9),w=.26),'Inductor_SMD:L_0805_2012Metric',top=2)
for pol in [False,True]:
 passive('CP' if pol else 'C','C',lambda t:poly(t(-1,-1.5),t(-1,1.5),w=.38)+poly(t(1,-1.5),t(1,1.5),w=.38)+(poly(t(-2.6,-1.35),t(-1.6,-1.35))+poly(t(-2.1,-1.85),t(-2.1,-.85)) if pol else ''),'Capacitor_SMD:CP_Elec_6.3x5.4' if pol else CFP,leng=3,top=2.4)
# Polarized electrolytic with pin 2 (-) at top and pin 1 (+) at bottom, for -12V shunt to GND.
def _cpn_geom():
 t=lambda x,y:(-y,x)
 return poly(t(-1,-1.5),t(-1,1.5),w=.38)+poly(t(1,-1.5),t(1,1.5),w=.38)+poly(t(1.6,-1.35),t(2.6,-1.35))+poly(t(2.1,-1.85),t(2.1,-.85))
reg('CPVN','C',[(_cpn_geom(),[pin(2,'~',0,-4,270,leng=3),pin(1,'~',0,4,90,leng=3)])],'Capacitor_SMD:CP_Elec_6.3x5.4',True,False,(4,-1),(4,1))
def diode(t):return poly(t(-1,-1.18),t(1,0),t(-1,1.18),t(-1,-1.18),f='outline')+poly(t(1,-1.3),t(1,1.3),w=.34)
reg('Lamp','D',[(diode(lambda a,b:(a,b))+poly((-.6,-1.4),(.7,-2.7),(.15,-2.62))+poly((.7,-1.2),(2,-2.5),(1.4,-2.45)),[pin(2,'A',-4,0,leng=3),pin(1,'K',4,0,180,leng=3)])],'LED_SMD:LED_0402_1005Metric',True,False,(0,2.1),(0,3.8))
# Two diodes in series that hold pin 3 between pin 1 (left) and pin 2 (right). Same pins as BAT54S in the KiCad library.
reg('Clamp','D',[(diode(lambda x,y:(x-2.4,y))+diode(lambda x,y:(x+2.4,y))+poly((-1.4,0),(1.4,0))+circ(0,0,.25,'outline')+poly((0,0),(0,-1)),
 [pin(1,'A',-6,0,0,leng=2.6),pin(2,'K',6,0,180,leng=2.6),pin(3,'M',0,-4,270,leng=3)])],DFP,True,False,(0,3),(0,4.7),BAS70)
def pair(name,common,right,dy):
 """Two diodes with a shared cathode or anode on pin 3. right: side of pin 3, dy: row of the diode on pin 2."""
 e=1 if right else -1;d=e if common=='K' else -e
 g=''.join(diode(lambda x,y:(d*x,y+h))+poly((e,h),(2*e,h)) for h in (0,dy))+poly((2*e,0),(2*e,dy))+circ(2*e,0,.25,'outline')
 a,b=(0,180) if right else (180,0)
 top=min(0,dy)
 reg(name,'D',[(g,[pin(1,'~',-4*e,0,a,leng=3),pin(2,'~',-4*e,dy,a,leng=3),pin(3,'~',4*e,0,b)])],DFP,True,False,(0,top-3.9),(0,top-2.3),BAS70)
pair('PairK','K',True,7)
pair('PairKL','K',False,-7)
pair('PairA','A',True,-7)
def opunit(a,b,c):
 return (poly((-5,-5.7),(-5,5.7),(5,0),(-5,-5.7),w=.25,f='background'),[pin(a,'−',-8,-3,0,'input',3),pin(b,'+',-8,3,0,'input',3),pin(c,'~',8,0,180,'output',3)])
def powunit(p,m,extras=[]):
 pins=[pin(p,'V+',-7,-3,0,'power_in'),pin(m,'V−',-7,3,0,'power_in')]
 for no,lab,y,typ in extras:pins.append(pin(no,lab,7,y,180,typ))
 return rect(-5,-5,5,5),pins
quad=[opunit(*v)for v in [(2,3,1),(6,5,7),(9,10,8),(13,12,14)]]+[powunit(4,11)]
# Standard SOIC-8 dual op-amp pinout: 1=OUTA, 2=-INA, 3=+INA, 4=V-, 5=+INB, 6=-INB, 7=OUTB, 8=V+
dual=[opunit(2,3,1),opunit(6,5,7),powunit(8,4)]
reg('OPA1679','U',quad,'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',False,True,(0,-8.2),(0,-6.6),'https://www.ti.com/product/OPA1679')
reg('TLV9064','U',quad,SO+'14_3.9x8.7mm_P1.27mm',False,True,(0,-8.2),(0,-6.6),'https://www.ti.com/lit/ds/symlink/tlv9064.pdf')
reg('OPA1688','U',dual,SO+'8_3.9x4.9mm_P1.27mm',False,True,(0,-8.2),(0,-6.6),'https://www.ti.com/product/OPA1688')
def vca(inp,ctl,out):
 return rect(-6,-5,6,5),[pin(inp,'IN',-8,-3,0,'input'),pin(ctl,'VC',-8,3,0,'input'),pin(out,'IO',8,0,180,'output')]
reg('SSI2164','U',[vca(*v) for v in [(2,3,4),(7,6,5),(10,11,12),(15,14,13)]]+[powunit(16,9,[(8,'G',-3,'power_in'),(1,'AB',3,'passive')])],SO+'16_3.9x9.9mm_P1.27mm',False,True,(0,-8),(0,-6.4),'https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf')
pa='passive';pi='power_in';inp='input'
def comp(a,b,c):
 g,ps=opunit(a,b,c)
 ps[-1]=pin(c,'OC',8,0,180,'open_collector',3)
 return g,ps
reg('LM2903B','U',[comp(2,3,1),comp(6,5,7),powunit(8,4)],'Package_SO:VSSOP-8_3x3mm_P0.65mm',False,True,(0,-8.2),(0,-6.6),'https://www.ti.com/lit/ds/symlink/lm2903b.pdf')
def inv(i,o):
 return poly((-3,-3),(-3,3),(2,0),(-3,-3),f='background')+circ(2.5,0,.5)+poly((-2.5,.9),(-1,.9),(-1,-.9),(0,-.9))+poly((-2.5,.9),(-1.8,.9),(-1.8,-.9),(0,-.9)),[pin(i,'~',-6,0,0,'input',3),pin(o,'~',6,0,180,'output',3)]
reg('74HC14','U',[inv(*p) for p in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]]+[powunit(14,7)],SO+'14_3.9x8.7mm_P1.27mm',False,True,(0,-5.5),(0,-3.9),'https://www.ti.com/product/SN74HC14')
def pot(off):
 return rect(-1,-3,1,3)+poly((4,0),(1.2,0),(2,-.6),(2,.6),(1.2,0),f='outline'),[pin(off+3,'CW',0,-6,270,leng=3),pin(off+1,'CCW',0,6,90,leng=3),pin(off+2,'W',7,0,180,leng=3)]
for du in [False,True]:reg('Dual' if du else 'Pot','RV',[pot(0),pot(3)] if du else [pot(0)],'MixerLocal:Alpha_T18_'+('dual' if du else 'single'),False,False,(-5,-1),(-5,1))
reg('Jack','J',[(rect(-5,-6,5,6),[pin('T','T',8,-4,180,leng=3),pin('TN','TN',8,0,180,leng=3),pin('S','S',8,4,180,leng=3)])],'MixerLocal:PJ301M12',True,True,(0,-9),(0,-7.3))
reg('TRS','J',[(rect(-5,-6,5,6),[pin('T','L',-8,-4,leng=3),pin('R','R',-8,0,leng=3),pin('S','S',-8,4,leng=3)])],'MixerLocal:PJ366ST',True,True,(0,-9),(0,-7.3))
reg('SP3','SW',[(poly((-4,0),(3,-3))+circ(3,-3,.4)+circ(3,3,.4)+circ(-4,0,.4),[pin(1,'ON',6,-3,180,leng=3),pin(3,'TEMP',6,3,180,leng=3),pin(2,'COM',-6,0)])],'MixerLocal:DW9',False,False,(0,-7.6),(0,-6))
reg('MMBT3904','Q',[(poly((-1.5,-3),(-1.5,3),w=.5)+poly((-1.5,-1),(2,-3))+poly((-1.5,1),(2,3),(.5,2.85),(1.15,1.74),(2,3),f='outline'),[pin(1,'B',-5,0,leng=3.5),pin(2,'E',2,6,90,leng=3),pin(3,'C',2,-6,270,leng=3)])],'Package_TO_SOT_SMD:SOT-23',False,False,(8,-1),(8,1))
# Horizontal SOT-23 series reverse-polarity MOSFETs: pin 3=D left (RAW), pin 2=S right (PROT), pin 1=G bottom (GND).
for name,src in [('SI2307CDS','https://www.vishay.com/docs/68768/si2307cds.pdf'),('SI2304DDS','https://www.vishay.com/docs/65175/si2304dds.pdf')]:
 reg(name,'Q',[(rect(-3,-2.2,3,2.2),[pin(3,'D',-6,0,0,pa,3),pin(2,'S',6,0,180,pa,3),pin(1,'G',0,5,90,pa,2.8)])],'Package_TO_SOT_SMD:SOT-23',False,True,(0,-5.4),(0,-3.8),src)
reg('L78M05','U',[(rect(-6,-5,6,5),[pin(1,'IN',-9,0,0,'power_in',3),pin(2,'G',0,8,90,'power_in',3),pin(3,'OUT',9,0,180,'power_out',3)])],'Package_TO_SOT_SMD:TO-252-2',False,True,(0,-8),(0,-6.4),'https://www.st.com/resource/en/datasheet/l78m.pdf')
reg('Feed','PWR',[(poly((0,0),(-1.8,-1),(0,-2),(1.8,-1),(0,0)),[pin(1,'~',0,0,90,'power_out',0)])],'',True,False,(0,-5),(0,-3.5))
for rows in [3,5,7,12,13]:
 a=2*(rows-1)
 ps=[]
 for i in range(rows):ps.extend([pin(2*i+1,'~',-6,i*4-a,leng=3),pin(2*i+2,'~',6,i*4-a,180,leng=3)])
 reg('IDC'+str(rows),'J',[(rect(-3,-a-2,3,a+2),ps)],f'Connector_IDC:IDC-Header_2x{rows:02d}_P2.54mm_Vertical',False,False,(0,-a-6),(0,-a-4))
V='@+12A';M='@-12A';G='@GND';F='@+5C'
reg('Probe','TP',[(circ(0,0,.85),[pin(1,'~',-3,0,leng=2.15)])],
    'MixerLocal:TestPad_1.5mm',True,False,(0,-2.5),(0,2.5))
COMMON=7

class Page:
 def __init__(self,b,name,caption,info,file=None,tile=None,left=()):
  """file: shared sheet this page is a copy of, tile: copy number, left: prefixes of the pins on the left."""
  self.b=b;self.name=name;self.file=file or name;self.tile=tile;self.title=caption;self.page=len(b.pages)+1
  self.u=uid(b.name+'/'+self.file);self.link=uid(uid(b.name+'/'+name)+'/link')
  self.path='/'+(self.u if self.page==1 else b.pages[0].u+'/'+self.link)
  self.io={};self.io_left=left
  b.pages.append(self);self.lib={};self.items=[];self.edges=[];self.seq=0;self.ports=[]
  self.txt(14,15,caption,2.1,True);self.txt(14,20,info,1.14)
  self.txt(315,15,DISPLAY[b.name]+'    /    ${#}',1.55,True,'right')
  self.line(14,24,315,24)
 def id(self):self.seq+=1;return uid(self.u+str(self.seq))

 # Text, wires and labels
 def line(self,x,y,X,Y):
  self.items.append(f'(polyline (pts(xy {pt(x,y)})(xy {pt(X,Y)}))(stroke(width .22)(type solid)(color 96 125 130 1))(fill(type none))(uuid "{self.id()}"))')
 def txt(self,x,y,s,sz=1.15,bold=False,just='left'):
  self.items.append(f'(text {q(s)} (exclude_from_sim no)(at {pt(x,y)} 0){fx(sz,just,False,bold)}(uuid "{self.id()}"))')
 def heading(self,x,y,t):self.txt(x,y,t,1.28,True)
 def wire(self,*pts):
  for a,b in zip(pts,pts[1:]):
   if a!=b:
    assert a[0]==b[0]or a[1]==b[1],(a,b)
    self.edges.append((a,b))
 def nc(self,x,y):
  self.items.append(f'(no_connect (at {pt(x,y)})(uuid "{self.id()}"))')
 def label(self,x,y,net,side=1):
  if net is None:self.nc(x,y);return
  kind,shape='label',''
  if net[0]=='@':kind,shape,net='global_label','(shape bidirectional)',net[1:]
  elif net[0] in '<>':
   kind,way=('hierarchical_label','input' if net[0]=='<' else 'output')
   shape=f'(shape {way})';net,outer=net[1:].split('=')
   assert self.tile and self.io.setdefault(net,(way,outer))==(way,outer),(self.name,net)
  self.ports.append((x,y))
  just=('left' if side>0 else 'right')+(' bottom' if kind=='label' else '')
  self.items.append(f'({kind} {q(net)} {shape}(at {pt(x,y)} {0 if side>0 else 180}){fx(.94,just)}(uuid "{self.id()}"))')
 def left(self,x,y,net,l=4):
  if net is None:self.nc(x,y);return
  self.wire((x,y),(x-l,y));self.label(x-l,y,net,-1)
 def right(self,x,y,net,l=4):
  if net is None:self.nc(x,y);return
  self.wire((x,y),(x+l,y));self.label(x+l,y,net,1)

 # Parts
 def obj(self,k,x,y,v=None,ref=None,u=1,fp=None,rp=None,vp=None):
  d=DB[k];self.lib[k]=True
  power=d['pfx']=='PWR'
  if ref is None:ref=self.b.new(d['pfx'],self.tile)
  if v is None:v=k
  if fp is None:fp=SMALL.get(d['foot'],d['foot']) if (self.b.name=='B-MIX' or getattr(self.b,'small_passives',False)) and v not in KEEP_0603 else d['foot']
  inst=self.id()
  a=f'(symbol (lib_id "{K}:{k}") (at {pt(x,y)} 0)(unit UNIT)(exclude_from_sim no)(in_bom {"no" if power or k=="Probe" else "yes"})(on_board yes)(dnp no)(uuid "{inst}")'
  for key,val,off in [('Reference','REF',rp or d['r']),('Value',v,vp or d['v'])]:
   a+=prop(key,val,x+off[0],y+off[1],power,'left' if (k in ['RV','CV','CPV','CPVN','MMBT3904'] and off[0]>0) else 'right' if k in ['Pot','Dual'] else '',.93 if key=='Value' else .96)
  a+=prop('Footprint',fp,x,y,True)+prop('Datasheet',d['src'],x,y,True)
  for n,(_,pins) in enumerate(d['units'],1):
   for no,lab,ox,oy,ang,e,z in pins:
    a+=f'(pin "{no}"(uuid "{self.id()}"))'
    if n==u:
     self.ports.append((x+ox,y+oy))
     if not power:
      assert no not in self.b.parts[ref]['pins'],(k,ref,u,no)
      self.b.parts[ref]['pins'].append(no)
  if not power:self.b.parts[ref].update(symbol=k,value=v,fp=fp)
  a+=f'(instances (project "{self.b.name}"INSTANCES)) )'
  self.items.append((a,('#' if power else '')+ref,u))
  return ref
 def unit(self,k,x,y,common=False):
  """Next free section of chip k. common=True shares one chip between several copies of a sheet."""
  ref,u=self.b.slot(k,None if common else self.tile)
  return self.obj(k,x,y,ref=ref,u=u)
 def passive(self,k,x,y,v,vert=False,**kw):
  return self.obj(k+('V' if vert else ''),x,y,v,**kw)
 def R(self,x,y,v,vert=False,**kw):return self.passive('R',x,y,v,vert,**kw)
 def C(self,x,y,v,vert=False,**kw):return self.passive('C',x,y,v,vert,**kw)
 def shunt(self,x,y,typ,val,end=G,dist=8,**kw):
  self.wire((x,y),(x,y+dist-4));self.passive(typ,x,y+dist,val,True,**kw);self.wire((x,y+dist+4),(x,y+dist+7));self.label(x,y+dist+7,end)

 # Op-amp stages
 def follow(self,x,y,k='OPA1679',src='',dest=''):
  r=self.unit(k,x,y)
  self.wire((x+8,y),(x+11,y),(x+11,y-11),(x-11,y-11),(x-11,y-3),(x-8,y-3))
  if src:self.left(x-8,y+3,src,6)
  if dest:self.right(x+11,y,dest)
  return r
 def feedback(self,x,y,rf,cf=None):
  self.wire((x-8,y-3),(x-13,y-3),(x-13,y-13),(x-4,y-13))
  self.wire((x+4,y-13),(x+12,y-13),(x+12,y),(x+8,y))
  self.R(x,y-13,rf)
  if cf:
   self.C(x,y-21,cf)
   self.wire((x-13,y-13),(x-13,y-21),(x-4,y-21))
   self.wire((x+12,y-13),(x+12,y-21),(x+4,y-21))
 def invert(self,x,y,rin,rf,k='OPA1679',cf=None):
  self.unit(k,x,y);self.feedback(x,y,rf,cf);self.R(x-23,y-3,rin)
  self.wire((x-19,y-3),(x-13,y-3));self.left(x-8,y+3,G)

 def sheet(self,child,x,y,w):
  """Index-sheet box for one child page, with its pins joined to the global nets."""
  l=[i for i in child.io if i.startswith(child.io_left)]
  r=[i for i in child.io if i not in l]
  h=max(12,4*max(len(l),len(r))+6)
  a=f'(sheet (at {pt(x,y)})(size {pt(w,h)})(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(stroke(width 0.28)(type default))(fill(color 224 238 236 0.5))(uuid "{child.link}")'
  a+=prop('Sheetname',child.name,x,y-1.6,False,'left')+prop('Sheetfile',child.file+'.kicad_sch',x,y+h+2,True,'left')
  for side,pins in [(-1,l),(1,r)]:
   for j,i in enumerate(pins):
    way,net=child.io[i];X=x if side<0 else x+w;Y=y+5+4*j
    a+=f'(pin {q(i)} {way} (at {pt(X,Y)} {180 if side<0 else 0})(uuid "{uid(child.link+i)}"){fx(.94,"left" if side<0 else "right")})'
    self.ports.append((X,Y));(self.left if side<0 else self.right)(X,Y,'@'+net)
  self.items.append(a+f'(instances(project "{self.b.name}"(path "{self.path}"(page "{child.page}")))))')
  if not child.io:self.txt(x+4,y+6,str(child.page).zfill(2)+'    '+child.title,1.18,True)
  return h
 def render(self,copies):
  """Save text of this page. copies are all the pages drawn from the same file, self included."""
  for c in copies:
   assert c.edges==self.edges and c.ports==self.ports and list(c.io)==list(self.io),(self.name,c.name)
   assert [i if isinstance(i,str) else i[0] for i in c.items]==[i if isinstance(i,str) else i[0] for i in self.items],(self.name,c.name)
  out=[]
  for n,item in enumerate(self.items):
   if isinstance(item,str):out.append(item);continue
   text,ref,u=item
   inst=''.join(f'(path "{c.path}"(reference "{c.items[n][1]}")(unit {c.items[n][2]}))' for c in copies)
   out.append(text.replace('"REF"',q(ref),1).replace('(unit UNIT)',f'(unit {u})',1).replace('INSTANCES',inst,1))
  points=set(self.ports+[t for seg in self.edges for t in seg])
  edges=set();deg=collections.Counter()
  for a,b in self.edges:
   (x,y),(X,Y)=sorted((a,b))
   pp=sorted(t for t in points if x<=t[0]<=X and y<=t[1]<=Y)
   for e in zip(pp,pp[1:]):edges.add(e)
  for a,b in sorted(edges):
   out.append(f'(wire(pts(xy {pt(*a)})(xy {pt(*b)}))(stroke(width 0)(type default))(uuid "{self.id()}"))')
   deg[a]+=1;deg[b]+=1
  for a,c in deg.items():
   if c>=3:out.append(f'(junction(at {pt(*a)})(diameter 0)(color 0 0 0 0)(uuid "{self.id()}"))')
  title='Sheet index' if self.page==1 else '${SHEETNAME}'
  rev=MIX_REV if self.b.name=='B-MIX' else REV
  s=f'(kicad_sch(version 20250114)(generator "eeschema")(generator_version "9.0")(uuid "{self.u}")(paper "A3")(title_block(title "{DISPLAY[self.b.name]}   /   {title}")(rev "{rev}")(company "Doseur family"))\n(lib_symbols\n'
  s+='\n'.join(libitem(k,True) for k in self.lib)+')\n'+'\n'.join(out)
  if self.page==1:s+='\n(sheet_instances (path "/"(page "1")))'
  return s+')\n'

PANEL_LIB=Path(__file__).resolve().parents[2]/'hardware/Panel.pretty'
PANEL_PARTS={
 'B-MIX':('DW9','PJ366ST','PJ301M12','Alpha_T18_single','Alpha_T18_dual','Tayda_RV9312NO_T18'),
 'B-SEND':('PJ301M12','Alpha_T18_dual'),
 'B-CV':('PJ301M12','Alpha_T18_single','Tayda_RV9312NO_T18'),
}

class Board:
 def __init__(self,name,caption,info):
  self.name=name;self.pages=[];self.seq=collections.Counter();self.packages=[]
  self.parts=collections.defaultdict(lambda:dict(pins=[]));self.jacks=[];self.mechanic={}
  self.root=Page(self,name,caption,info)
 def new(self,p,tile=None):
  """Next part number: 1xx to 6xx inside copy 1 to 6 of a shared sheet, 7xx elsewhere."""
  self.seq[p,tile]+=1
  assert tile is None or self.seq[p,tile]<100
  return p+str(100*(tile or COMMON)+self.seq[p,tile])
 def slot(self,k,tile=None):
  lim=len(DB[k]['units'])-1
  for t in self.packages:
   if t['kind']==k and t['tile']==tile and t['used']<lim:break
  else:
   t=dict(kind=k,ref=self.new('U',tile),used=0,tile=tile)
   self.packages.append(t)
  t['used']+=1;return t['ref'],t['used']
 def save(self,dest,meta):
  p=dest/self.name;p.mkdir(parents=True)
  local=p/'MixerLocal.pretty';local.mkdir()
  for part in PANEL_PARTS[self.name]:
   (local/(part+'.kicad_mod')).write_bytes((PANEL_LIB/(part+'.kicad_mod')).read_bytes())
  if self.name=='B-MIX':
   for d in ('1.0','1.5'):
    name='TestPad_'+d+'mm'
    (local/(name+'.kicad_mod')).write_text(f'''(footprint "{name}" (version 20240108) (generator "pcbnew") (layer "F.Cu")
 (attr exclude_from_pos_files exclude_from_bom)
 (fp_text reference "TP**" (at 0 -1.6) (layer "F.SilkS") (effects (font (size 0.8 0.8)(thickness 0.15))))
 (fp_text value "{name}" (at 0 1.6) (layer "F.Fab") (effects (font (size 1 1)(thickness 0.15))))
 (fp_circle (center 0 0)(end {float(d)/2+.25} 0)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))
 (pad "1" smd circle (at 0 0)(size {d} {d})(layers "F.Cu" "F.Mask"))
)
''')
  files={}
  for t in self.pages:files.setdefault(t.file,[]).append(t)
  for name,copies in files.items():(p/(name+'.kicad_sch')).write_text(copies[0].render(copies))
  lib=sorted(set(k for t in self.pages for k in t.lib))
  (p/'A2.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(libitem(k) for k in lib)+')\n')
  (p/'sym-lib-table').write_text('(sym_lib_table (version 7)\n(lib (name "A2")(type "KiCad")(uri "${KIPRJMOD}/A2.kicad_sym")(options "")(descr "A2 local symbols"))\n)\n')
  (p/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MixerLocal")(type "KiCad")(uri "${KIPRJMOD}/MixerLocal.pretty")(options "")(descr "Mixer prototype footprints")))\n')
  (p/(self.name+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':self.name+'.kicad_pro','version':1},'schematic':{'annotate_start_num':0},'sheets':[[t.u,'Root'] if t.page==1 else [t.link,t.name] for t in self.pages]},indent=2))
  meta[self.name]=self.parts;meta[self.name+'-map']=self.mechanic;meta[self.name+'-hdr']=self.jacks
  print(self.name,len(self.pages),'pages from',len(files),'files,',len(self.parts),'parts')
