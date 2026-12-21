"""Generate the three KiCad projects (A2.3) in a new directory without touching hand-edited files."""
from pathlib import Path
import json, uuid, collections, sys
if len(sys.argv)!=2:
 raise SystemExit("Usage: python3 generate_kicad.py NEW_DIRECTORY")
DEST=Path(sys.argv[1]).resolve()
DEST.mkdir(parents=True,exist_ok=False)
TMP=DEST/'metadata'
TMP.mkdir()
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
 a+=' (exclude_from_sim no)(in_bom yes)(on_board yes)'
 for k,v,pos,h in [('Reference',pfx,d['r'],False),('Value',name,d['v'],False),('Footprint',d['foot'],(0,0),True),('Datasheet',d['src'],(0,0),True)]:
  a+=prop(k,v,pos[0],-pos[1],h)
 for u,(g,ps) in enumerate(d['units'],1):
  a+=f'(symbol "{name}_{u}_1" {g} '+''.join(pspec(p) for p in ps)+')'
 return a+')'
RFP='Resistor_SMD:R_0603_1608Metric'
CFP='Capacitor_SMD:C_0603_1608Metric'
DFP='Diode_SMD:D_SOD-323'
SO='Package_SO:SOIC-'
def passive(st,typ,shape,fp,nums=(1,2),extent=4,leng=2,side=''):
 for vert in [False,True]:
  ort=lambda x,y:(-y,x) if vert else (x,y)
  geom=shape(ort)
  reg(st+('V' if vert else ''),typ,[(geom,[pin(nums[0],'~',*ort(-extent,0),270 if vert else 0,leng=leng),pin(nums[1],'~',*ort(extent,0),90 if vert else 180,leng=leng)])],fp,True,False,(4,-1)if vert else(0,-3.3),(4,1)if vert else(0,-1.7))
passive('R','R',lambda t:rect(*t(-2,-.76),*t(2,.76)),RFP)
passive('FB','FB',lambda t:rect(*t(-2,-.9),*t(2,.9))+poly(t(-1.6,.9),t(1.6,-.9),w=.26),'Inductor_SMD:L_0805_2012Metric')
for pol in [False,True]:
 passive('CP' if pol else 'C','C',lambda t:poly(t(-1,-1.5),t(-1,1.5),w=.38)+poly(t(1,-1.5),t(1,1.5),w=.38)+(poly(t(-2.6,-1.35),t(-1.6,-1.35))+poly(t(-2.1,-1.85),t(-2.1,-.85)) if pol else ''),'Capacitor_SMD:CP_Elec_6.3x5.4' if pol else CFP,leng=3)
# Polarized electrolytic with pin 2 (-) at top and pin 1 (+) at bottom, for -12V shunt to GND.
def _cpn_geom():
 t=lambda x,y:(-y,x)
 return poly(t(-1,-1.5),t(-1,1.5),w=.38)+poly(t(1,-1.5),t(1,1.5),w=.38)+poly(t(1.6,-1.35),t(2.6,-1.35))+poly(t(2.1,-1.85),t(2.1,-.85))
reg('CPVN','C',[(_cpn_geom(),[pin(2,'~',0,-4,270,leng=3),pin(1,'~',0,4,90,leng=3)])],'Capacitor_SMD:CP_Elec_6.3x5.4',True,False,(4,-1),(4,1))
def diode(t):return poly(t(-1,-1.18),t(1,0),t(-1,1.18),t(-1,-1.18),f='outline')+poly(t(1,-1.3),t(1,1.3),w=.34)
passive('D','D',diode,DFP,(2,1),leng=3)
# Reversed horizontal diode (K left pin 1, A right pin 2) and upward vertical diode (K top pin 1, A bottom pin 2).
reg('DR','D',[(diode(lambda x,y:(-x,y)),[pin(1,'~',-4,0,0,leng=3),pin(2,'~',4,0,180,leng=3)])],DFP,True,False,(0,-3.3),(0,-1.7))
reg('DVU','D',[(diode(lambda x,y:(y,-x)),[pin(1,'~',0,-4,270,leng=3),pin(2,'~',0,4,90,leng=3)])],DFP,True,False,(4,-1),(4,1))
reg('Lamp','D',[(diode(lambda a,b:(a,b))+poly((-.6,-1.4),(.7,-2.7),(.15,-2.62))+poly((.7,-1.2),(2,-2.5),(1.4,-2.45)),[pin(2,'A',-4,0,leng=3),pin(1,'K',4,0,180,leng=3)])],'LED_SMD:LED_0402_1005Metric',True,False,(0,2.1),(0,3.8))
def opunit(a,b,c):
 return (poly((-5,-5.7),(-5,5.7),(5,0),(-5,-5.7),w=.25,f='background'),[pin(a,'−',-8,-3,0,'input',3),pin(b,'+',-8,3,0,'input',3),pin(c,'~',8,0,180,'output',3)])
def powunit(p,m,extras=[]):
 pins=[pin(p,'V+',-7,-3,0,'power_in'),pin(m,'V−',-7,3,0,'power_in')]
 for no,lab,y,typ in extras:pins.append(pin(no,lab,7,y,180,typ))
 return rect(-5,-5,5,5),pins
quad=[opunit(*v)for v in [(2,3,1),(6,5,7),(9,10,8),(13,12,14)]]+[powunit(4,11)]
# OPA1688 WSON-8 (DRG) pinout differs from SOIC-8: 1=+INA, 2=V+, 3=V-, 4=+INB, 5=-INB, 6=OUTB, 7=OUTA, 8=-INA, 9=EP(V-)
dual_wson=[opunit(8,1,7),opunit(5,4,6),powunit(2,3,[(9,'EP',3,'power_in')])]
reg('OPA1679','U',quad,'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',False,True,(0,-7.2),(0,-5.6),'https://www.ti.com/product/OPA1679')
reg('TLV9064','U',quad,SO+'14_3.9x8.7mm_P1.27mm',False,True,(0,-7.2),(0,-5.6),'https://www.ti.com/lit/ds/symlink/tlv9064.pdf')
reg('OPA1688','U',dual_wson,'Package_SON:WSON-8-1EP_3x3mm_P0.5mm_EP1.45x2.4mm',False,True,(0,-7.2),(0,-5.6),'https://www.ti.com/product/OPA1688')
def vca(inp,ctl,out):
 return rect(-6,-5,6,5),[pin(inp,'IN',-8,-3,0,'input'),pin(ctl,'VC',-8,3,0,'input'),pin(out,'IO',8,0,180,'output')]
for name,vs,pow,fp in [('SSI2164',[(2,3,4),(7,6,5),(10,11,12),(15,14,13)],(16,9,8),SO+'16_3.9x9.9mm_P1.27mm'),('SSI2162',[(2,3,4),(9,8,7)],(10,6,5),'Package_SO:SSOP-10_3.9x4.9mm_P1.00mm')]:
 reg(name,'U',[vca(*v) for v in vs]+[powunit(pow[0],pow[1],[(pow[2],'G',-3,'power_in'),(1,'AB',3,'passive')])],fp,False,True,(0,-8),(0,-6.4),'https://www.soundsemiconductor.com/downloads/'+name.lower()+'datasheet.pdf')
# One TMUX per stereo row. SEL and active-low enable are shared across its four poles.
def ic(name,xw,yh,left,right,fp,source,pfx='U'):
 ps=[]
 for side,items in [(-1,left),(1,right)]:
  for no,lab,y,kind in items:ps.append(pin(no,lab,side*(xw+3),y,0 if side==-1 else 180,kind,3))
 reg(name,pfx,[(rect(-xw,-yh,xw,yh),ps)],fp,False,True,(0,-yh-3.4),(0,-yh-1.7),source)
pa='passive';pi='power_in';inp='input'
ic('TMUX1574',9,18,[(1,'SEL',-15,inp),(2,'S1A',-10,pa),(3,'S1B',-6,pa),(5,'S2A',0,pa),(6,'S2B',4,pa),(16,'VDD',10,pi),(8,'GND',15,pi)],
 [(15,'EN_L',-15,inp),(4,'D1',-10,pa),(7,'D2',0,pa),(11,'S3A',4,pa),(10,'S3B',6,pa),(9,'D3',8,pa),(14,'S4A',11,pa),(13,'S4B',13,pa),(12,'D4',15,pa)],
 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm','https://www.ti.com/lit/ds/symlink/tmux1574.pdf')
ic('LTC2909ITS8-5',9,12,[(1,'ADJ1',-9,inp),(2,'ADJ2',-3,inp),(3,'REF',3,'output'),(4,'GND',9,pi)],
 [(6,'VCC',-9,pi),(8,'SEL',-3,pa),(7,'TMR',3,pa),(5,'RST_L',9,'open_collector')],
 'Package_TO_SOT_SMD:TSOT-23-8','https://www.analog.com/media/en/technical-documentation/data-sheets/2909fb.pdf')
# Omron G6K-2F-Y exact datasheet pinout: 1=Coil+, 8=Coil-, 3=COM1, 4=NO1, 2=NC1, 6=COM2, 5=NO2, 7=NC2
ic('G6K-2F-Y',9,15,[(1,'K+',-6,pa),(8,'K−',6,pa)],
 [(4,'NO1',-12,pa),(3,'C1',-8,pa),(2,'NC1',-4,pa),(5,'NO2',4,pa),(6,'C2',8,pa),(7,'NC2',12,pa)],
 'Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y','https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf',pfx='K')
def comp(a,b,c):
 g,ps=opunit(a,b,c)
 ps[-1]=pin(c,'OC',8,0,180,'open_collector',3)
 return g,ps
reg('TLV1702','U',[comp(2,3,1),comp(6,5,7),powunit(8,4)],'Package_SO:VSSOP-8_3x3mm_P0.65mm',False,True,(0,-7.2),(0,-5.6),'https://www.ti.com/lit/ds/symlink/tlv1702.pdf')
def inv(i,o):
 return poly((-3,-3),(-3,3),(2,0),(-3,-3),f='background')+circ(2.5,0,.5)+poly((-2.5,.9),(-1,.9),(-1,-.9),(0,-.9))+poly((-2.5,.9),(-1.8,.9),(-1.8,-.9),(0,-.9)),[pin(i,'~',-6,0,0,'input',3),pin(o,'~',6,0,180,'output',3)]
reg('74HC14','U',[inv(*p) for p in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]]+[powunit(14,7)],SO+'14_3.9x8.7mm_P1.27mm',False,True,(0,-5.5),(0,-3.9),'https://www.ti.com/product/SN74HC14')
def pot(off):
 return rect(-1,-3,1,3)+poly((4,0),(1.2,0),(2,-.6),(2,.6),(1.2,0),f='outline'),[pin(off+3,'CW',0,-6,270,leng=3),pin(off+1,'CCW',0,6,90,leng=3),pin(off+2,'W',7,0,180,leng=3)]
for du in [False,True]:reg('Dual' if du else 'Pot','RV',[pot(0),pot(3)] if du else [pot(0)],'MixerLocal:Alpha_T18_'+('dual' if du else 'single'),False,False,(-5,-1),(-5,1))
reg('Jack','J',[(rect(-5,-6,5,6),[pin('T','T',8,-4,180,leng=3),pin('TN','TN',8,0,180,leng=3),pin('S','S',8,4,180,leng=3)])],'MixerLocal:PJ301M12',False,True,(0,-9),(0,-7.3))
reg('TRS','J',[(rect(-5,-6,5,6),[pin('T','L',-8,-4,leng=3),pin('R','R',-8,0,leng=3),pin('S','S',-8,4,leng=3)])],'MixerLocal:PJ366ST',False,True,(0,-9),(0,-7.3))
reg('SP3','SW',[(poly((-4,0),(3,-3))+circ(3,-3,.4)+circ(3,3,.4)+circ(-4,0,.4),[pin(1,'ON',6,-3,180,leng=3),pin(3,'TEMP',6,3,180,leng=3),pin(2,'COM',-6,0)])],'MixerLocal:DW9',False,False,(0,-6),(0,-4.5))
reg('MMBT3904','Q',[(poly((-1.5,-3),(-1.5,3),w=.5)+poly((-1.5,-1),(2,-3))+poly((-1.5,1),(2,3),(.5,2.85),(1.15,1.74),(2,3),f='outline'),[pin(1,'B',-5,0,leng=3.5),pin(2,'E',2,6,90,leng=3),pin(3,'C',2,-6,270,leng=3)])],'Package_TO_SOT_SMD:SOT-23',False,False,(8,-1),(8,1))
reg('2N7002','Q',[(poly((-1.5,-3),(-1.5,3),w=.35)+poly((-5,0),(-1.5,0))+poly((-.6,-3),(-.6,-1.6))+poly((-.6,-.8),(-.6,.8))+poly((-.6,1.6),(-.6,3))+poly((-.6,-2.4),(2,-2.4),(2,-3))+poly((-.6,2.4),(2,2.4),(2,3))+poly((2,2.4),(2,0),(-.6,0),(.7,-.6),(.7,.6),(-.6,0)),[pin(1,'G',-5,0,leng=2),pin(2,'S',2,6,90,leng=3),pin(3,'D',2,-6,270,leng=3)])],'Package_TO_SOT_SMD:SOT-23',False,False,(8,-1),(8,1))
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
class Page:
 def __init__(self,b,name,caption,info):
  self.b=b;self.name=name;self.title=caption; self.info=info;self.page=len(b.pages)+1
  self.u=uid(b.name+'/'+name);self.path='/'+(self.u if self.page==1 else b.pages[0].u+'/'+uid(self.u+'/link'))
  b.pages.append(self);self.lib={};self.items=[]; self.edges=[];self.seq=0;self.ports=[]
  self.txt(14,15,caption,2.1,True);self.txt(14,20,info,1.14)
  self.txt(315,15,b.name+'    /    '+str(self.page).zfill(2),1.55,True,'right')
  self.line(14,24,315,24)
 def id(self):self.seq+=1;return uid(self.u+str(self.seq))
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
  if net==None:self.nc(x,y);return
  gl=net[0]=='@'
  prefix='global_label' if gl else 'label'
  data='(shape bidirectional)' if gl else ''
  self.ports.append((x,y))
  self.items.append(f'({prefix} {q(net.lstrip("@"))} {data}(at {pt(x,y)} {0 if side>0 else 180}){fx(.94,"left" if side>0 else "right")}(uuid "{self.id()}"))')
 def left(self,x,y,net,l=4):
  if net==None:self.nc(x,y);return
  self.wire((x,y),(x-l,y));self.label(x-l,y,net,-1)
 def right(self,x,y,net,l=4):
  if net==None:self.nc(x,y);return
  self.wire((x,y),(x+l,y));self.label(x+l,y,net,1)
 def obj(self,k,x,y,v=None,ref=None,u=1,fp=None,rp=None,vp=None,hide=False,dnp=False):
  d=DB[k];self.lib[k]=True
  if ref is None:ref=self.b.new(d['pfx'])
  if v is None:v=k
  if fp==None:fp=d['foot']
  f=ref.startswith('PWR')
  if f:ref='#'+ref
  inst=self.id()
  a=f'(symbol (lib_id "{K}:{k}") (at {pt(x,y)} 0)(unit {u})(exclude_from_sim no)(in_bom {"no" if (f or dnp) else "yes"})(on_board yes)(dnp {"yes" if dnp else "no"})(uuid "{inst}")'
  for key,val,off in [('Reference',ref,rp or d['r']),('Value',v,vp or d['v'])]:
   a+=prop(key,val,x+off[0],y+off[1],hide or f,'left' if (k in ['RV','CV','CPV','CPVN','DV','DVU','MMBT3904'] and off[0]>0) else 'right' if k in ['Pot','Dual'] else '',.93 if key=='Value' else .96)
  a+=prop('Footprint',fp,x,y,True)+prop('Datasheet',d['src'],x,y,True)
  for no,lab,ox,oy,ang,e,z in d['units'][u-1][1]:
   self.ports.append((x+ox,y+oy))
   a+=f'(pin "{no}"(uuid "{self.id()}"))'
   if not f:
    assert no not in self.b.parts[ref]['pins'],(k,ref,u,no)
    self.b.parts[ref]['pins'].append(no)
  if not f:self.b.parts[ref].update(symbol=k,value=v,fp=fp)
  a+=f'(instances (project "{self.b.name}"(path "{self.path}"(reference "{ref}")(unit {u})))) )'
  self.items.append(a)
  return ref
 def unit(self,k,x,y,**kwargs):
  ref,u=self.b.slot(k)
  return self.obj(k,x,y,ref=ref,u=u,**kwargs)
 def passive(self,k,x,y,v,vert=False,**kw):
  return self.obj(k+('V' if vert else ''),x,y,v,**kw)
 def R(self,x,y,v,vert=False,**kw):return self.passive('R',x,y,v,vert,**kw)
 def C(self,x,y,v,vert=False,**kw):return self.passive('C',x,y,v,vert,**kw)
 def shunt(self,x,y,typ,val,end=G,dist=8,**kw):
  self.wire((x,y),(x,y+dist-4));self.passive(typ,x,y+dist,val,True,**kw);self.wire((x,y+dist+4),(x,y+dist+7));self.label(x,y+dist+7,end)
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
 def invert(self,x,y,rin='10k',rf='10k',k='OPA1679',src='',dest='',cf=None):
  self.unit(k,x,y);self.feedback(x,y,rf,cf);self.R(x-23,y-3,rin)
  self.wire((x-19,y-3),(x-13,y-3));self.left(x-8,y+3,G)
  if src:self.left(x-27,y-3,src)
  if dest:self.right(x+12,y,dest)
 def diff(self,x,y,sig,ref,r='22k',k='OPA1679',dest='',cf='10p C0G'):
  # Unity-gain differential receiver with per-receiver 100R matching + balanced C0G feedback/shunt caps for HF CMRR & stability.
  self.unit(k,x,y);self.feedback(x,y,r,cf)
  self.R(x-35,y-3,'100R');self.left(x-39,y-3,ref);self.wire((x-31,y-3),(x-27,y-3))
  self.R(x-23,y-3,r);self.wire((x-19,y-3),(x-13,y-3))
  self.R(x-23,y+3,r);self.wire((x-19,y+3),(x-8,y+3));self.left(x-27,y+3,sig)
  self.shunt(x-16,y+3,'R',r,dist=9)
  if cf:
   self.wire((x-10,y+3),(x-10,y+8));self.passive('C',x-10,y+12,cf,True,rp=(3,-1),vp=(3,1))
   self.wire((x-10,y+16),(x-10,y+19),(x-16,y+19))
  if dest:self.right(x+12,y,dest)
 def sheet(self,child,x,y):
  self.items.append(f'(sheet (at {pt(x,y)})(size {pt(130,12)})(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(stroke(width 0.28)(type default))(fill(color 224 238 236 0.5))(uuid "{uid(child.u+"/link")}")'+prop('Sheetname',child.name,x,y-1.6,False,'left')+prop('Sheetfile',child.name+'.kicad_sch',x,y+14,True,'left')+f'(instances(project "{self.b.name}"(path "{self.path}"(page "{child.page}")))))')
  self.txt(x+4,y+6,str(child.page).zfill(2)+'    '+child.title,1.18,True)
 def render(self):
  points=set(self.ports+[t for seg in self.edges for t in seg])
  edges=set();deg=collections.Counter()
  for a,b in self.edges:
   (x,y),(X,Y)=sorted((a,b))
   pp=sorted(t for t in points if x<=t[0]<=X and y<=t[1]<=Y)
   for e in zip(pp,pp[1:]):edges.add(e)
  for a,b in sorted(edges):
   self.items.append(f'(wire(pts(xy {pt(*a)})(xy {pt(*b)}))(stroke(width 0)(type default))(uuid "{self.id()}"))')
   deg[a]+=1;deg[b]+=1
  for a,c in deg.items():
   if c>=3:self.items.append(f'(junction(at {pt(*a)})(diameter 0)(color 0 0 0 0)(uuid "{self.id()}"))')
  s=f'''(kicad_sch(version 20250114)(generator "eeschema")(generator_version "9.0")(uuid "{self.u}")(paper "A3")(title_block(title "{self.b.name}   /   {self.name.replace(chr(95),chr(32)) if self.page>1 else 'Sheet index'}")(rev "A2.3.2")(company "B:MIX   /   A2")(comment 1 "OPA1679 + SSI2164 AB + TLV9064"))\n(lib_symbols\n'''
  s+='\n'.join(libitem(k,True) for k in self.lib)+')\n'+'\n'.join(self.items)
  if self.page==1:s+='\n(sheet_instances (path "/"(page "1")))'
  return s+')\n'

def local_footprints(project):
 (project/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MixerLocal")(type "KiCad")(uri "${KIPRJMOD}/MixerLocal.pretty")(options "")(descr "Mixer prototype footprints")))\n')
 local=project/'MixerLocal.pretty'
 local.mkdir()
 wanted={
  'B-MIX':('DW9.kicad_mod','PJ366ST.kicad_mod','PJ301M12.kicad_mod','Alpha_T18_single.kicad_mod','Tayda_RV9312NO_T18.kicad_mod'),
  'B-SEND':('PJ301M12.kicad_mod','Alpha_T18_dual.kicad_mod'),
  'B-CV':('PJ301M12.kicad_mod','Alpha_T18_single.kicad_mod','Tayda_RV9312NO_T18.kicad_mod'),
 }[project.name]
 src_dir=Path(__file__).resolve().parents[2]/'hardware/Panel.pretty'
 for file in wanted:
  (local/file).write_bytes((src_dir/file).read_bytes())

class Board:
 def __init__(self,name,txt):
  self.name=name;self.pages=[];self.seq=collections.Counter();self.packages=[];self.parts=collections.defaultdict(lambda:dict(pins=[]))
  self.root=Page(self,name,txt,'A2.3   /   Pure OPA1679 + SSI2164 Class A     •     Open a child sheet in KiCad. Named ports carry signals between sheets.')
  self.jacks=[];self.mechanic={}
 def new(self,p):self.seq[p]+=1;return str(p)+str(self.seq[p])
 def slot(self,k):
  lim=len(DB[k]['units'])-1
  for t in self.packages:
   if t[0]==k and t[2]<lim:break
  else:
   t=[k,self.new('U'),0]
   self.packages.append(t)
  t[2]+=1;return t[1],t[2]
 def save(self):
  p=DEST/self.name;p.mkdir(exist_ok=True,parents=True)
  local_footprints(p)
  for i,t in enumerate(self.pages[1:]):self.root.sheet(t,16+(i%2)*155,36+(i//2)*20)
  for t in self.pages:(p/(t.name+'.kicad_sch')).write_text(t.render())
  lib=sorted(set(k for t in self.pages for k in t.lib))
  (p/'A2.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(libitem(k) for k in lib)+')\n')
  (p/'sym-lib-table').write_text('(sym_lib_table (version 7)\n(lib (name "A2")(type "KiCad")(uri "${KIPRJMOD}/A2.kicad_sym")(options "")(descr "A2 local symbols"))\n)\n')
  (p/(self.name+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':self.name+'.kicad_pro','version':1},'schematic':{'annotate_start_num':0},'sheets':[[t.u if t.page==1 else uid(t.u+'/link'),t.name if t.page>1 else 'Root'] for t in self.pages]},indent=2))
  (TMP/(self.name+'.json')).write_text(json.dumps(self.parts))
  (TMP/(self.name+'-map.json')).write_text(json.dumps(self.mechanic))
  print(self.name,len(self.pages),'sheets',len(self.parts),'parts',self.seq)
def note(p,x,y,title,*lines):
 p.heading(x,y,title)
 for i,t in enumerate(lines):p.txt(x,y+5+i*4,t,1.05)
def jack(p,x,y,key,val,tip,tn):
 p.b.mechanic[key]=p.obj('Jack',x,y,val)
 p.right(x+8,y-4,tip);p.right(x+8,y,tn);p.right(x+8,y+4,G)
def cell(p,x,y,ctrl,phone=False):
 # x,y is SSI input pin. 20k/20k on SSI2164 (Class AB default, 100 dB SNR); 22k/5k6 on SSI2162 phones (-13.1 dB @ 32R).
 p.unit('SSI2162' if phone else 'SSI2164',x+8,y+3)
 p.R(x-16,y,'22k' if phone else '20k');p.wire((x-12,y),(x,y))
 p.R(x-10,y+7,'110R' if phone else '220R',True,rp=(-6,-1),vp=(-6,1))
 p.C(x-10,y+17,'2n2 C0G' if phone else '1n2 C0G',True,rp=(-6,-1),vp=(-6,1))
 p.wire((x-10,y),(x-10,y+3));p.wire((x-10,y+11),(x-10,y+13));p.left(x-10,y+21,G)
 p.wire((x,y+6),(x-3,y+6),(x-3,y+12));p.label(x-3,y+12,ctrl)
 xo=x+44;yo=y+6
 p.unit('OPA1679',xo,yo);p.feedback(xo,yo,'5k6' if phone else '20k','82p C0G' if phone else '68p C0G')
 p.wire((x+16,y+3),(xo-13,y+3));p.left(xo-8,yo+3,G)
 return xo+12,yo

def mixrow(b,i):
 p=Page(b,'Channel_'+i,'Input '+i+'    /    Inverting OPA1679, SSI2164 VCA and single-gang CV level','L normals to R. Pure inverting OPA1679 path (zero common-mode swing). Single-gang B10k + TLV9064 drives VCA CV; clickless mute is decoupled from fast B:CV.')
 p.heading(15,30,'01     AC input & OPA1679 inverter');p.heading(125,30,'02     SSI2164 Class AB VCA & I/V');p.heading(238,30,'03     Isolated meter phase')
 for j,s in enumerate('LR'):
  y=55+42*j;t=i+s
  b.mechanic['in'+t]=p.obj('Jack',21,y+4,'IN '+t)
  p.right(29,y+4,G if not j else 'MONO');p.right(29,y+8,G)
  p.wire((29,y),(38,y))
  if not j:p.label(30,y,'MONO')
  p.R(42,y,'2k2');p.wire((46,y),(54,y))
  p.shunt(50,y,'C','150p C0G',dist=7)
  p.C(58,y,'4u7/50V X7R',fp='Capacitor_SMD:C_1206_3216Metric')
  p.wire((62,y),(72,y))
  p.invert(99,y+3,'68k','68k','OPA1679',cf='10p C0G')
  p.wire((111,y+3),(117,y+3));p.label(117,y+3,'@N'+t)
  p.wire((117,y+3),(128,y+3))
  o,h=cell(p,148,y+3,'VC_'+s);p.right(o,h,'@POST'+t)
  # Side-chain isolated 100k inverter for full-wave input meter (10p C0G for stability, zero audio path impact).
  p.invert(286,y+3,'100k','100k','OPA1679',src='@N'+t,dest='@P'+t,cf='10p C0G')
 p.line(14,122,315,122)
 p.heading(15,128,'04     ON / OFF / (TEMP) + Level pot');p.heading(115,128,'05     Protected TMUX + clickless mute slew');p.heading(222,128,'06     Log-domain VC_L / VC_R sum')
 # Debounced ON/OFF/(TEMP) switch
 b.mechanic['mode'+i]=p.obj('SP3',35,144,'ON-OFF-(ON)')
 p.right(41,141,G);p.right(41,147,G)
 p.wire((29,144),(21,144),(21,158),(28,158))
 p.R(21,135,'10k',True);p.wire((21,139),(21,144));p.left(21,131,F)
 p.R(32,158,'1k');p.wire((36,158),(54,158));p.shunt(42,158,'C','220n',dist=7)
 p.unit('74HC14',60,158);p.unit('74HC14',84,158)
 p.wire((66,158),(78,158));p.wire((71,158),(71,151));p.label(71,151,'@LIVE'+i)
 p.right(90,158,'@MUTE'+i)
 # Single-gang B10k level pot -> 1k shunt to GND -> 10k/100n LPF -> TLV9064 follower (V_LVL)
 b.mechanic['vol'+i]=p.obj('Pot',27,188,'B10k')
 p.left(27,182,G);p.left(27,194,'@VSPAN')
 p.wire((34,188),(48,188));p.shunt(41,188,'R','1k',dist=7)
 p.R(52,188,'10k');p.wire((56,188),(74,188));p.shunt(62,188,'C','100n',dist=7)
 p.follow(82,185,'TLV9064',dest='V_LVL')
 # External B-CV dividers + TMUX1574 (poles 1&2: HALF_L/R, pole 3: MUTE, pole 4: GND)
 p.obj('TMUX1574',157,158)
 for j,s in enumerate('LR'):
  yd=139+j*20
  p.R(118,yd,'1k9');p.left(114,yd,'@CV'+i+s);p.wire((122,yd),(128,yd));p.label(128,yd,'HALF_'+s)
  p.shunt(126,yd,'R','2k',dist=6)
 for dy,net in [(-15,'@MUTE'+i),(-10,'HALF_L'),(-6,G),(0,'HALF_R'),(4,G),(10,F),(15,G)]:p.left(145,158+dy,net)
 for dy,net in [(-15,'@DISABLE'),(-10,'GATED_L'),(0,'GATED_R'),(4,G),(6,'@VSPAN'),(8,'MUTE_RAW')]:p.right(169,158+dy,net)
 for dy in [11,13,15]:p.wire((169,158+dy),(174,158+dy))
 p.wire((174,169),(174,173));p.right(174,173,G)
 p.C(149,184,'100n');p.left(145,184,F);p.right(153,184,G)
 # Asymmetric clickless mute slew: 220k fast startup pull-up, 150k close (3.4ms to -20dB), BAS70WS+6k8 open (1.2ms), TLV9064 follower
 p.R(121,196,'220k',True);p.left(121,192,'@VSPAN');p.wire((121,200),(121,203),(132,203));p.left(121,203,'MUTE_RAW')
 p.R(144,203,'150k');p.wire((132,203),(140,203));p.wire((148,203),(164,203))
 p.wire((132,203),(132,193),(135,193));p.obj('DR',139,193,'BAS70WS');p.wire((143,193),(147,193))
 p.R(151,193,'6k8');p.wire((155,193),(160,193),(160,203))
 p.shunt(162,203,'C','100n',dist=6)
 p.follow(184,200,'TLV9064',dest='V_MUTE');p.wire((164,203),(176,203))
 # VC_L and VC_R log-domain summers (fast 1k+10n B:CV path + V_LVL + V_MUTE -> TLV9064 G=3.32, 10p C0G comp)
 for j,s in enumerate('LR'):
  ys=152+j*36
  p.R(220,ys-6,'1k');p.left(216,ys-6,'GATED_'+s);p.wire((224,ys-6),(233,ys-6))
  p.shunt(228,ys-6,'C','10n',dist=6)
  p.R(237,ys-6,'20k5');p.wire((241,ys-6),(247,ys-6),(247,ys+6))
  p.R(237,ys+6,'30k1');p.left(233,ys+6,'V_LVL');p.wire((241,ys+6),(271,ys+6))
  p.R(237,ys+14,'30k1');p.left(233,ys+14,'V_MUTE');p.wire((241,ys+14),(247,ys+14),(247,ys+6))
  p.unit('TLV9064',279,ys+3);p.feedback(279,ys+3,'23k2','10p C0G')
  p.R(260,ys,'10k');p.left(256,ys,G);p.wire((264,ys),(266,ys))
  p.right(291,ys+3,'VC_'+s)
 p.txt(16,214,'0.1% resistors in 68k/20k audio stages, 1k9/2k CV dividers, and 20k5/30k1/23k2/10k VC summers. TLV9064 + SSI2164 give ~0.1 dB typ L/R tracking.',.95)

def led(p,x,y,signals,key,dual=None):
 # 4k7 isolation BEFORE each BAS70WS diode limits bus transient load to <0.4mA (< -112dB THD).
 p.heading(x-12,y-19,key.upper()+'    /    '+('Input '+dual if dual else 'Output'))
 for j,s in enumerate(signals):
  h=y-9+6*j
  p.R(x-1,h,'4k7');p.left(x-5,h,s);p.wire((x+3,h),(x+5,h))
  p.passive('D',x+9,h,'BAS70WS')
  p.wire((x+13,h),(x+17,h))
  if j:p.wire((x+17,h-6),(x+17,h))
 p.wire((x+17,y-9),(x+20,y-9));p.R(x+24,y-9,'18k')
 if not dual:
  p.wire((x+17,y-9),(x+17,y-14));p.label(x+17,y-14,'@PK_'+key[-1])
 p.wire((x+28,y-9),(x+44,y-9))
 p.shunt(x+31,y-9,'C','47n',dist=12)
 p.R(x+44,y-2,'470k',True,rp=(-5,-1),vp=(-5,1))
 p.wire((x+44,y-9),(x+44,y-6));p.wire((x+44,y+2),(x+44,y+7),(x+55,y+7))
 p.shunt(x+44,y+7,'R','100k')
 p.unit('TLV9064',x+63,y+4)
 p.R(x+78,y+4,'1k');p.wire((x+71,y+4),(x+74,y+4))
 p.obj('MMBT3904',x+91,y+4);p.wire((x+82,y+4),(x+86,y+4))
 p.wire((x+55,y+1),(x+52,y+1),(x+52,y-8),(x+84,y-8),(x+84,y+12),(x+93,y+12),(x+93,y+10))
 p.R(x+93,y+18,'1k',True);p.wire((x+93,y+12),(x+93,y+14));p.right(x+93,y+22,G)
 p.wire((x+93,y+12),(x+105,y+12));p.R(x+109,y+12,'470k');p.right(x+113,y+12,F)
 leds=[]
 for j,color in enumerate(['GREEN','RED'] if dual else ['GREEN']):
  h=y-13+9*j
  p.R(x+108,h,'330R')
  p.left(x+104,h,('@MUTE' if j else '@LIVE')+dual if dual else '@OK_'+key[-1])
  leds.append(p.obj('Lamp',x+118,h,color))
  p.wire((x+112,h),(x+114,h));p.wire((x+122,h),(x+126,h))
 p.wire((x+126,y-13),(x+126,y+4),(x+107,y+4),(x+107,y-2),(x+93,y-2))
 p.b.mechanic[key]=' '.join(leds)

def indicators(b):
 p=Page(b,'Overload','Output windows    /    Peak warning','A rectified bus peak above ~8.3 V blanks the green envelope and lights red. Isolated by 4k7 before each detector diode.')
 p.heading(16,32,'01     Common threshold')
 p.R(47,45,'26k1');p.left(43,45,F);p.wire((51,45),(83,45));p.label(83,45,'TRIP')
 p.shunt(58,45,'R','10k');p.shunt(70,45,'C','100n')
 note(p,105,38,'Trigger and hold','TRIP is 1.385 V nominal. 470k / 100k maps ~7.95 V at PK to TRIP (~8.3 V on bus).','The open collector discharges the hold capacitor. The Schmitt input sets release.','A peak warning is advisory. It does not measure distortion or limit the signal.')
 keys='LR' if b.name=='B-MIX' else 'ABC'
 for j,s in enumerate(keys):
  y=84+41*j
  p.heading(15,y-13,'OUTPUT   '+s)
  p.R(42,y-3,'470k');p.left(38,y-3,'@PK_'+s)
  p.wire((46,y-3),(82,y-3));p.shunt(56,y-3,'R','100k')
  p.unit('TLV1702',90,y)
  p.left(82,y+3,'TRIP')
  p.R(112,y,'1k');p.wire((98,y),(108,y));p.wire((116,y),(152,y))
  p.R(126,y-8,'470k',True);p.left(126,y-12,F);p.wire((126,y-4),(126,y))
  p.shunt(137,y,'C','47n')
  p.unit('74HC14',158,y);p.unit('74HC14',200,y);p.wire((164,y),(194,y))
  p.right(206,y,'@OK_'+s)
  p.wire((180,y),(180,y+11),(218,y+11));p.R(222,y+11,'1k5')
  p.wire((226,y+11),(240,y+11))
  red=p.obj('Lamp',244,y+11,'RED');p.right(248,y+11,G)
  b.mechanic['meter'+s]+=' '+red
  p.txt(260,y,'Green = bus envelope')
  p.txt(260,y+6,'Red = recent peak')
 if len(keys)==2:
  for x in (74,127):
   p.unit('74HC14',x,180);p.left(x-6,180,G);p.nc(x+6,180)
  p.txt(54,193,'Spare logic inputs held low.')
 else:
  p.unit('TLV1702',88,207);p.left(80,204,G);p.left(80,210,'TRIP');p.nc(96,207)
  p.txt(110,207,'Spare comparator held inactive.')

def mixmeters(b):
 p=Page(b,'Input_meters','Input indicators    /    Pre-level, isolated full-wave detection','4k7 resistors precede every BAS70WS diode to isolate audio op-amps from nonlinear peak-charging pulses.')
 for j in range(6):
  i=str(j+1)
  led(p,28+j%2*154,51+j//2*57,['@'+a+i+s for s in 'LR' for a in 'PN'],'sig'+i,i)
 note(p,16,199,'Meter behaviour','Live and TEMP use green. Muted audio uses red. 470k emitter pull keeps the sink dark at silence.')

def summer(b,c):
 mix=c=='M'
 ratio='10k' if mix else '47k'
 dr='22k' if mix else '47k'
 p=Page(b,'Main_sum' if mix else 'Bank_'+c,('Main' if mix else 'Send '+c)+'    /    Differential UP receiver, summing and link outputs','UP uses an impedance-balanced differential receiver (OPA1679) to reject inter-row ground hum. Fixed unity main/send outputs use 470R 0.5W resistors.')
 # Shared UP_REF pulldown for unpatched top-row boards (one per sheet).
 if mix or c=='A':
  p.R(20,132,'100k',True);p.left(20,128,'@UP_REF');p.left(20,136,G)
 for j,s in enumerate('LR'):
  x=154*j;t=c+s
  p.heading(x+16,31,('LEFT' if not j else 'RIGHT')+'     /     '+('MAIN' if mix else 'BUS '+c))
  p.diff(x+54,47,'@UP'+t,'@UP_REF',r=dr,k='OPA1679')
  p.R(x+71,47,ratio);p.wire((x+66,47),(x+67,47))
  p.wire((x+75,47),(x+77,47),(x+77,109))
  for i in range(6):
   y=69+i*8
   p.R(x+55,y,ratio);p.wire((x+59,y),(x+77,y))
   p.left(x+51,y,('@POST'+str(i+1)+s) if mix else '@S'+str(i+1)+t)
  p.unit('OPA1679',x+90,89)
  p.feedback(x+90,89,ratio,'22p C0G' if mix else '10p C0G')
  p.wire((x+82,92),(x+80,92),(x+80,98));p.label(x+80,98,G)
  p.invert(x+134,92,cf='22p C0G')
  p.wire((x+102,89),(x+107,89))
  neg=('@MAIN_N'+s) if mix else 'NEG_'+s
  pos='BUS_'+s
  p.wire((x+104,89),(x+104,100));p.label(x+104,100,neg)
  p.right(x+146,92,pos)
  p.R(x+53,126,'100R');p.left(x+49,126,pos);p.right(x+57,126,'@DN'+t)
  p.R(x+109,122,'470R / 0.5W',fp='Resistor_SMD:R_1206_3216Metric')
  p.left(x+105,122,pos);p.right(x+113,122,'OUT_'+s)
  jack(p,x+136,126,('main'+s if mix else 'out'+t),'OUT '+t,'OUT_'+s,None)
  if mix:led(p,x+28,166,[neg,pos],'meter'+s)
 if not mix:
  led(p,28,166,['NEG_L','BUS_L','NEG_R','BUS_R'],'meter'+c)
  note(p,176,154,'One dual-colour window per stereo bus','The louder side sets the envelope. The indicator includes the UP contribution.','47k differential UP receivers reject inter-row bus-board ground loops.','Fit 0.1% resistors in the differential and summing networks.')
 p.txt(16,198,f'Match {dr} diff and {ratio} summing resistors to 0.1%. 470R 0.5W output resistors handle continuous shorts at +/-12 V safely.')

def phones(b):
 p=Page(b,'Headphones','Headphones    /    AC-coupled SSI2162 Class AB and low-Z OPA1688 (WSON-8) driver','Shared VSPAN (3.311 V) feeds RV1-RV7. 4u7 X7R blocks bus DC. 5k6 I/V gives -13.1 dB @ 32R (under 75 mA limit) / -12.1 dB @ 250R.')
 p.heading(16,31,'01     Shared VSPAN reference & two-slope PHONES control')
 p.R(28,45,'10k',True);p.R(28,62,'19k6',True);p.left(28,41,F);p.left(28,66,G)
 p.wire((28,49),(28,58));p.wire((28,53),(48,53));p.shunt(38,53,'C','100n',dist=7)
 p.follow(56,50,'TLV9064',dest='@VSPAN')
 b.mechanic['phones']=p.obj('Pot',92,50,'B10k')
 p.left(92,44,G);p.left(92,56,'@VSPAN')
 p.wire((99,50),(117,50));p.shunt(106,50,'R','1M','@VSPAN')
 p.follow(125,47,'TLV9064',dest='W')
 p.unit('TLV9064',184,51);p.feedback(184,51,'30k','10p C0G')
 p.R(162,48,'10k');p.left(158,48,'@VSPAN');p.wire((166,48),(171,48));p.left(176,54,'W');p.right(196,51,'KNEE')
 p.R(229,45,'16k9');p.left(225,45,'W');p.R(229,56,'10k');p.left(225,56,'KNEE')
 p.wire((233,45),(241,45),(241,56),(233,56));p.wire((241,51),(260,51))
 p.shunt(249,51,'C','220n')
 p.follow(268,48,'TLV9064',dest='PH_VC')
 p.txt(16,73,'CW increases level. Knee at 25%, midpoint -18.7 dB. 1M pull mutes open wiper. VSPAN also drives RV1-RV6 and mute reference.')

 p.line(14,79,315,79);p.heading(16,86,'02     AC coupling, SSI2162, I/V (5k6) and 4R7 OPA1688 (WSON-8 DRG) driver')
 for j,s in enumerate('LR'):
  y=110+j*47
  p.C(48,y,'4u7/50V X7R',fp='Capacitor_SMD:C_1206_3216Metric')
  p.left(44,y,'@MAIN_N'+s);p.wire((52,y),(62,y))
  x,h=cell(p,82,y,'PH_VC',True)
  p.wire((x,h),(169,h))
  p.follow(177,h-3,'OPA1688')
  p.R(206,h-3,'4R7 / 0.25W',fp='Resistor_SMD:R_1206_3216Metric')
  p.wire((188,h-3),(202,h-3));p.wire((210,h-3),(227,h-3))
  p.shunt(218,h-3,'R','100k');p.label(227,h-3,'@DRV_'+s)
 b.mechanic['hpjack']=p.obj('TRS',282,137,'TRS 3.5')
 for j,s in enumerate(['@PH_L','@PH_R',G]):p.left(274,133+4*j,s)
 for j,s in enumerate('LR'):
  x=259+j*35
  p.R(x,166,'100k',True);p.left(x,162,'@PH_'+s);p.left(x,170,G)
 p.txt(245,182,'See Protection for G6K-2F-Y contacts.')
 note(p,16,191,'Thermal & output check','OPA1688 WSON-8 (DRG) pinout: 1=+INA, 2=V+, 3=V-, 4=+INB, 5=-INB, 6=OUTB, 7=OUTA, 8=-INA, 9=EP(-12A).','5k6 I/V gives -13.1 dB @ 32R (69 mA pk @ 10 Vpk main, under 75 mA limit) and -12.1 dB @ 250R. Test dummy loads first.')

def protection(b):
 p=Page(b,'Protection','Rail supervision    /    Gold-contact relay & control isolation','Omron G6K-2F-Y grounds the headphone jack when unpowered/faulted and connects DRV_L/R after all three rails hold valid for 200 ms.')
 p.heading(16,33,'01     Audio rail thresholds');p.heading(103,33,'02     Triple supervisor');p.heading(195,33,'03     Active-low enable')
 p.R(41,49,'191k');p.left(37,49,V);p.wire((45,49),(67,49));p.label(67,49,'SNS_P')
 p.shunt(53,49,'R','10k')
 p.R(41,87,'210k');p.left(37,87,M);p.wire((45,87),(72,87));p.label(72,87,'SNS_N')
 p.shunt(53,87,'R','10k','REF_1V')
 p.passive('D',28,103,'BAT54WS');p.left(24,103,G);p.right(32,103,'SNS_N')
 p.obj('LTC2909ITS8-5',124,70)
 for dy,net in [(-9,'SNS_P'),(-3,'SNS_N'),(3,'REF_1V'),(9,G)]:p.left(112,70+dy,net)
 for dy,net in [(-9,F),(-3,None),(3,G),(9,'READY')]:p.right(136,70+dy,net)
 p.C(121,95,'100n');p.left(117,95,F);p.right(125,95,G)
 p.R(219,61,'15k',True);p.left(219,57,F);p.wire((219,65),(219,79),(244,79));p.left(219,79,'READY')
 p.shunt(219,79,'R','470k')
 p.obj('2N7002',249,79);p.right(251,85,G)
 p.R(251,52,'10k',True);p.left(251,48,F);p.wire((251,56),(251,73));p.right(251,64,'@DISABLE')
 p.txt(16,112,'Fit 0.1% sense pairs. Nominal trips +10.05 V and -10.0 V. The diode clamps ADJ2 if the negative rail arrives first.')
 p.txt(16,117,'SEL left open selects opposite polarities. TMR grounded gives 200 ms nominal. DISABLE high isolates VCA controls and drops relay.')
 p.line(14,124,315,124)
 p.heading(16,133,'04     Gold-contact DPDT headphone relay (Omron G6K-2F-Y, 5 V / 21 mA)')
 p.obj('G6K-2F-Y',106,163)
 p.left(94,157,F);p.left(94,169,'@DISABLE')
 # Flyback diode across coil (cathode to +5C, anode to @DISABLE)
 p.obj('DVU',76,163,'BAT54WS')
 p.wire((76,159),(76,157),(90,157))
 p.wire((76,167),(76,169),(90,169))
 for dy,net in [(-12,'@DRV_L'),(-8,'@PH_L'),(-4,G),(4,'@DRV_R'),(8,'@PH_R'),(12,G)]:p.right(118,163+dy,net)
 note(p,162,143,'Zero-distortion mechanical disconnect','Bifurcated gold-alloy contacts (~50 mR) eliminate PhotoMOS Ron modulation.','NC contacts short PH_L/PH_R to GND during startup, shutdown and rail faults.','BAT54WS clamps inductive coil kickback when Q9 turns off.')

def sendrows(b,start):
 p=Page(b,'Sends_'+str(start)+'_'+str(start+1),'Rows '+str(start)+' and '+str(start+1)+'    /    OPA1679 buffers and three stereo sends','Left and right stay separate. Pure OPA1679 row followers (4.5 nV/rtHz, zero crossover distortion) pass buffered row audio onward.')
 for l in range(2):
  i=str(start+l)
  p.heading(15,31+l*86,'ROW  '+i+'     /     OPA1679 buffer and repeat')
  if l:p.line(14,111,315,111)
  for j,s in enumerate('LR'):
   y=48+l*86+j*35;t=i+s
   p.follow(44,y,'OPA1679')
   p.left(36,y+3,'@IN'+t,10);p.shunt(30,y+3,'R','1M')
   p.R(74,y,'100R')
   p.wire((55,y),(70,y));p.right(78,y,'@THRU'+t)
   p.wire((61,y),(61,y+10));p.label(61,y+10,'TAP_'+s+i)
   for a,c in enumerate('ABC'):
    x=114+a*68;key='aux'+i+c
    if not j:p.heading(x-12,31+l*86,'BUS '+c)
    ref=p.obj('Dual',x,y,'A10k',ref=b.mechanic.get(key),u=j+1);b.mechanic[key]=ref
    p.left(x,y-6,'TAP_'+s+i);p.left(x,y+6,G)
    p.right(x+7,y,'@S'+i+c+s,10)
 p.txt(16,195,'Each 10k wiper feeds its own 47k summing resistor. Buffered row audio continues onward independent of send settings.')

def network(p,x,y,name,plus,minus,feedback,out,cmd=None):
 p.heading(x-57,y-26 if len(minus)==4 else y-17 if y==138 else y-22,name)
 p.unit('TLV9064',x,y);p.feedback(x,y,feedback,'10p C0G')
 for a,v in enumerate([minus,plus]):
  s=2*a-1
  if isinstance(v,str):
   p.left(x-8,y+3*s,v)
   continue
  for j,(net,r) in enumerate(v):
   h=y+s*(3+j*6)
   p.R(x-38,h,r)
   p.left(x-42,h,net)
   p.wire((x-34,h),(x-25,h))
   if j:p.wire((x-25,h),(x-25,y+s*3))
  p.wire((x-25,y+s*3),(x-(8 if a else 13),y+s*3))
 if not cmd:p.right(x+12,y,out)
 else:
  p.R(x+20,y,'100R');p.wire((x+12,y),(x+16,y));p.right(x+24,y,cmd)

def cvrow(b,i):
 p=Page(b,'Control_'+i,'Channel '+i+'    /    Balance and VCA commands','0 to +5 V logic range. BAL accepts a bipolar command centred at 0 V. VCA is normalled high. Compatible with A2.3 fast B:CV path.')
 p.heading(15,31,'01     Balance pot')
 b.mechanic['bal'+i]=p.obj('Pot',31,48,'B10k')
 p.left(31,42,F);p.left(31,54,G)
 p.follow(59,45,'TLV9064',dest='K');p.wire((38,48),(51,48))
 jack(p,99,47,'bcv'+i,'BAL '+i,'BAL',G)
 jack(p,139,47,'vca'+i,'VCA '+i,'VCA','NORM')
 p.R(150,57,'470R');p.left(146,57,F);p.right(154,57,'NORM')
 note(p,176,35,'Ideal commands, each limited between 0 and 5 V','PL = 2K + BAL − 5       PR = 5 − 2K − BAL       A = 5 − VCA','H(X) = clip(5X − 20)       T(X) = (X + 7.5 H(X)) / 8.5','L requests T(A) + T(PL). R requests T(A) + T(PR). Higher means quieter.')
 p.line(14,62,315,62)
 mid='@MID'
 network(p,76,94,'02     Common attenuation',mid,[('VCA','300k'),(F,'100k'),(G,'100k')],'300k','A')
 network(p,170,94,'03     Left attenuation',[('K','150k'),('BAL','300k'),(F,'100k'),(G,'150k')],[(F,'75k'),(G,'100k')],'300k','PL')
 network(p,268,94,'04     Right attenuation',mid,[('K','150k'),('BAL','300k'),(F,'100k'),(G,'300k')],'300k','PR')
 for j,(x,s) in enumerate([(76,'A'),(170,'PL'),(268,'PR')]):
  network(p,x,138,'0'+str(j+5)+'     Knee for '+s,s,[(F,'10k')],'40k','H'+s)
 for j,s in enumerate('LR'):
  network(p,76+j*101,181,'0'+str(j+8)+'     Command '+s,[('A','750k'),('HA','100k'),('P'+s,'750k'),('HP'+s,'100k')],[(G,'100k')],'100k','D'+s,'@CV'+i+s)
 note(p,221,167,'Interface to B:MIX','Use matched 0.1% resistor ratios in the arithmetic stages.','Each 100R output completes a 1:2 divider on B:MIX.','Check centre-detent B10k tolerance on bench.')

def hdr(p,x,y,tag,signals):
 rows=len(signals);r=p.obj('IDC'+str(rows),x,y,tag)
 nets=[]
 for i,sig in enumerate(signals):
  h=y-2*(rows-1)+4*i
  p.left(x-6,h,sig);p.right(x+6,h,G);nets.extend([sig,G])
 p.b.jacks.append((r,tag,nets))

def links(b):
 mix=b.name=='B-MIX';cv=b.name=='B-CV'
 p=Page(b,'Harness','Rear links    /    Keyed voltage & differential sum ports','Use short pin-for-pin cables with pin 1 marked. Even pins return to ground. Vertical SUM/MAIN links carry impedance-balanced AGND_REF on their final odd pin.')
 pairs=[str(i)+s for i in range(1,7)for s in 'LR']
 if mix:
  hdr(p,41,73,'CV IN',['@CV'+t for t in pairs]+[G])
  hdr(p,115,73,'ROW OUT',['@THRU'+t for t in pairs])
  for j,t in enumerate(pairs):
   x=186+(j//6)*70;y=51+j%6*10
   p.R(x,y,'100R');p.left(x-4,y,'@POST'+t);p.right(x+4,y,'@THRU'+t)
  hdr(p,41,146,'MAIN UP',['@UPML','@UPMR','@UP_REF'])
  hdr(p,115,146,'MAIN DOWN',['@DNML','@DNMR',G])
  note(p,165,128,'12 × 12   /   Two mixers, eight send tiles, up to two control boards','ROW OUT feeds the first B:SEND in this row. Only local post-fader channels travel right.','MAIN UP receives differential (UPML/R - UP_REF) with per-receiver 100R matching (< -115 dB crosstalk).','MAIN DOWN ties pin 5 directly to local GND (zero shared-resistor crosstalk).','CV IN is dedicated to one B:CV. Leave open for standalone single-gang level and clickless mutes.')
 elif cv:
  hdr(p,46,74,'CV OUT',['@CV'+t for t in pairs]+[G])
  note(p,89,43,'Local commands','Connect CV OUT directly to the adjacent B:MIX CV IN. Use one controller per group of six channels.','Each odd signal pin carries an attenuation demand. The final pair and all even pins are returns.','Use a common case supply. Check ground errors and power sequencing before testing the VCA law.')
  p.heading(89,86,'Shared midpoint     /     2.5 V nominal')
  p.R(110,104,'10k',True);p.R(110,124,'10k',True)
  p.left(110,100,F);p.left(110,128,G);p.wire((110,108),(110,120));p.wire((110,114),(146,114))
  p.shunt(128,114,'C','1u')
  p.follow(154,111,'TLV9064',dest='@MID')
  note(p,201,101,'Reference load','The midpoint drives the non-inverting inputs of the','common and right attenuation stages on all six rows.','Place the bypass at the divider, before the buffer.')
 else:
  hdr(p,41,73,'ROW IN',['@IN'+t for t in pairs])
  hdr(p,115,73,'ROW OUT',['@THRU'+t for t in pairs])
  hdr(p,41,149,'SUM UP',['@UP'+c+a for c in 'ABC' for a in 'LR']+['@UP_REF'])
  hdr(p,115,149,'SUM DOWN',['@DN'+c+a for c in 'ABC' for a in 'LR']+[G])
  note(p,168,51,'Across the rack','Patch B:MIX ROW OUT to B:SEND ROW IN. Continue right from each ROW OUT.','The OPA1679 pass-through is buffered ahead of all send pots. Terminate by leaving ROW OUT open.','One bank contributes three stereo destinations. Four banks address sends A through L.')
  note(p,168,130,'Down the rack','From the tile directly above, connect SUM DOWN to this SUM UP. Keep banks aligned.','Pin 13 ties directly to upstream GND; each receiver has its own 100R matching resistor (< -115 dB crosstalk).','An unconnected ROW IN contributes silence. UP can still pass to the front outputs.')
 p.line(14,179,315,179)
 note(p,16,184,'Cable orientation','IDC numbering is by pin, independent of panel orientation. Do not join outputs. Power off before changing internal cables.','Allow for the height and bend radius of each keyed header. Verify rear connector clearance in layout.')

def power(b):
 cv=b.name=='B-CV'
 p=Page(b,'Supply','Power entry    /    MOSFET polarity protection, ferrite + electrolytic bulk','SI2307CDS (P-FET) and SI2304DDS (N-FET) give <25 mV drop reverse protection (+/-20 V Vgs). Ferrites + 47 uF electrolytics damp SMPS hash.')
 p.heading(16,33,'01     Eurorack 2 × 5 & MOSFET protection')
 r=p.obj('IDC5',32,61,'POWER')
 for i,v in enumerate([None if cv else 'RAW_N',G,G,G,'RAW_P']):
  p.left(26,53+i*4,v);p.right(38,53+i*4,v)
 b.jacks.append((r,'POWER',[None if cv else 'RAW_N']*2+[G]*6+['RAW_P']*2))
 # Positive rail: RAW_P -> SI2307CDS (3=D, 2=S, 1=G=GND) -> FB -> +12A + 47u Elec + 10u + 100n
 p.obj('SI2307CDS',64,46)
 p.left(58,46,'RAW_P');p.wire((64,51),(64,55));p.label(64,55,G)
 p.wire((70,46),(76,46));p.passive('FB',80,46,'600R@100MHz')
 p.wire((84,46),(146,46));p.label(146,46,V)
 p.shunt(98,46,'CP','47u/25V Elec',dist=9)
 p.shunt(116,46,'C','10u/25V',dist=9,fp='Capacitor_SMD:C_1210_3225Metric')
 p.shunt(132,46,'C','100n',dist=9)
 p.obj('Feed',88,46)
 if not cv:
  # Negative rail: RAW_N -> SI2304DDS (3=D, 2=S, 1=G=GND) -> FB -> -12A + 47u Elec (pin 2 to -12A, pin 1 to GND!) + 10u + 100n
  p.obj('SI2304DDS',64,84)
  p.left(58,84,'RAW_N');p.wire((64,89),(64,93));p.label(64,93,G)
  p.wire((70,84),(76,84));p.passive('FB',80,84,'600R@100MHz')
  p.wire((84,84),(146,84));p.label(146,84,M)
  # Polarized electrolytic oriented with (-) pin 2 on -12A and (+) pin 1 on GND!
  p.wire((98,84),(98,89));p.obj('CPVN',98,93,'47u/25V Elec');p.wire((98,97),(98,100));p.label(98,100,G)
  p.shunt(116,84,'C','10u/25V',dist=9,fp='Capacitor_SMD:C_1210_3225Metric')
  p.shunt(132,84,'C','100n',dist=9)
  p.obj('Feed',88,84)
 p.obj('Feed',30,89);p.left(30,89,G)
 p.heading(160,33,'02     Local regulated rail')
 p.obj('L78M05',211,52,'L78M05CDT');p.wire((176,52),(202,52));p.label(176,52,V,-1)
 p.wire((220,52),(252,52));p.label(252,52,F);p.right(211,60,G)
 for a,val in [(183,'1u'),(195,'100n'),(230,'100n'),(243,'1u')]:p.shunt(a,52,'C',val)
 p.R(274,59,'910R',True);p.left(274,55,F);p.left(274,63,G)
 p.txt(261,71,'5 V minimum load, 1%')
 note(p,163,85,'Layout check','Verify -12A electrolytic polarity (+ to GND, - to -12A). Allow copper for L78M05 dissipation.','Keep relay coil, LED and headphone returns separated from summing and SSI2164 ground nodes.' if b.name=='B-MIX' else 'Route shared ground with low impedance. Keep local 5 V loops compact.')
 if cv:note(p,16,103,'Single positive feed','The negative supply pins are intentionally open. Derive all commands locally.')
 p.line(14,117,315,117)
 note(p,16,125,'03     Unused amplifier sections','Dual-rail followers idle at ground. Single-rail followers idle near mid-supply.')
 idle=[]
 for k,r,count in b.packages:
  idle.extend([k]*(len(DB[k]['units'])-1-count))
 if 'TLV9064' in idle and not cv:
  p.R(41,152,'10k',True);p.R(41,169,'10k',True);p.left(41,148,F);p.left(41,173,G)
  p.wire((41,156),(41,165));p.right(41,160,'HALF')
 for a,k in enumerate(idle):
  assert k in ['TLV9064','OPA1679','OPA1688']
  p.follow(87+a%5*49,158+a//5*32,k,src=('@MID' if cv else 'HALF') if k=='TLV9064' else G)
 if not idle:p.txt(16,146,'Every signal section is in use.')
 for idx in range(0,len(b.packages),30):
  p=Page(b,'Bypass_'+str(1+idx//30),'Supply pins, optional mode bias (DNP) & local bypass    /    Group '+str(1+idx//30),'Place 100 nF at each rail pin pair. SSI pin 1 (AB) mode resistors are DNP by default (Class AB = ~100 dB bus SNR). OPA1688 WSON-8 EP ties to -12A.')
  for a,(k,r,count) in enumerate(b.packages[idx:idx+30]):
   assert count==len(DB[k]['units'])-1
   x=31+(a%5)*60;y=40+(a//5)*28
   single=k in ['TLV9064','74HC14','TLV1702']
   pp,mm=(F,G) if single else (V,M)
   p.obj(k,x,y,ref=r,u=count+1,rp=(0,-8),vp=(0,-6.4))
   p.left(x-7,y-3,pp);p.left(x-7,y+3,mm)
   if k.startswith('SSI'):
    p.right(x+7,y-3,G,2)
    # Optional Class A/AB mode resistor footprint (DNP by default -> Class AB for lowest noise floor).
    p.wire((x+7,y+3),(x+11,y+3));p.R(x+15,y+3,'11k5 DNP',rp=(0,-3.2),vp=(0,2.5),dnp=True);p.right(x+19,y+3,V,2)
   if k=='OPA1688':
    p.right(x+7,y+3,M,2)
   for e,s in enumerate([pp]if single else [pp,mm]):
    X=x+28+10*e if k.startswith('SSI') else x+19+12*e
    p.C(X,y,'100n',True,rp=(2,-1),vp=(2,1))
    p.wire((X,y-4),(X,y-7));p.label(X,y-7,s)
    p.wire((X,y+4),(X,y+7));p.label(X,y+7,G)

def build():
 for name,title,notes in [('B-MIX','Six-channel stereo mixer    /    A2.3.2    •    10 HP',('Pure OPA1679 + SSI2164 Class AB (20k, ~100 dB SNR) + TLV9064 control + single-gang B10k pots.','Differential MAIN UP with per-receiver 100R + 10p C0G matching. Omron G6K-2F-Y relay + 4R7 OPA1688 WSON-8.')),
 ('B-SEND','Stereo send matrix    /    6 × 3    •    14 HP',('Pure OPA1679 row buffers and 47k differential SUM UP receivers (per-receiver 100R + 10p C0G matching). 470R 0.5W outputs.','Move right for more destinations. Move down for more inputs. Pin 13 ties straight to upstream GND.')),
 ('B-CV','Six-channel balance and VCA controller    /    8 HP',('Connect this board to the adjacent B:MIX. TLV9064 stages compensated with 10p C0G; B:MIX fast B:CV path (16 kHz) preserves snappy envelopes.','VCA is nominally 0 to +5 V with +5 V normal. BAL is nominally −5 to +5 V with ground normal.'))]:
  b=Board(name,title)
  if name=='B-MIX':
   for i in '123456':mixrow(b,i)
   mixmeters(b);summer(b,'M');phones(b);protection(b);indicators(b)
  if name=='B-SEND':
   for j in [1,3,5]:sendrows(b,j)
   for c in 'ABC':summer(b,c)
   indicators(b)
  if name=='B-CV':
   for i in '123456':cvrow(b,i)
  links(b);power(b)
  note(b.root,16,195 if name=='B-MIX' else 177,'LINKING     /     '+name,*notes)
  b.root.txt(16,213 if name=='B-MIX' else 195,'A2.3.2    •    All OPA1679 and TLV9064 gain stages compensated with C0G feedback capacitors (>=74 deg PM).',1.1)
  b.save()
  (TMP/(b.name+'-hdr.json')).write_text(json.dumps(b.jacks))
if __name__=='__main__':build()
