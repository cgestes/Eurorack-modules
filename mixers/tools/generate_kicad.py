"""Generate the three KiCad projects in a new directory without touching hand-edited files."""
from pathlib import Path
import json, uuid, collections, sys
if len(sys.argv)!=2:
 raise SystemExit("Usage: python3 generate_kicad.py NEW_DIRECTORY")
DEST=Path(sys.argv[1]).resolve()
DEST.mkdir(parents=True,exist_ok=False)
TMP=DEST/'metadata'
TMP.mkdir()
K='A2'
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/A2/r01/'+k))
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
POT='Potentiometer_THT:Potentiometer_Alpha_'
def passive(st,typ,shape,fp,nums=(1,2),extent=4,leng=2,side=''):
 for vert in [False,True]:
  ort=lambda x,y:(-y,x) if vert else (x,y)
  geom=shape(ort)
  reg(st+('V' if vert else ''),typ,[(geom,[pin(nums[0],'~',*ort(-extent,0),270 if vert else 0,leng=leng),pin(nums[1],'~',*ort(extent,0),90 if vert else 180,leng=leng)])],fp,True,False,(4,-1)if vert else(0,-3.3),(4,1)if vert else(0,-1.7))
passive('R','R',lambda t:rect(*t(-2,-.76),*t(2,.76)),RFP)
for pol in [False,True]:
 passive('CP' if pol else 'C','C',lambda t:poly(t(-1,-1.5),t(-1,1.5),w=.38)+poly(t(1,-1.5),t(1,1.5),w=.38)+(poly(t(-2.6,-1.35),t(-1.6,-1.35))+poly(t(-2.1,-1.85),t(-2.1,-.85)) if pol else ''),'Capacitor_SMD:CP_Elec_6.3x7.7' if pol else CFP,leng=3)
def diode(t):return poly(t(-1,-1.18),t(1,0),t(-1,1.18),t(-1,-1.18),f='outline')+poly(t(1,-1.3),t(1,1.3),w=.34)
passive('D','D',diode,DFP,(2,1),leng=3)
reg('Lamp','D',[(diode(lambda a,b:(a,b))+poly((-.6,-1.4),(.7,-2.7),(.15,-2.62))+poly((.7,-1.2),(2,-2.5),(1.4,-2.45)),[pin(2,'A',-4,0,leng=3),pin(1,'K',4,0,180,leng=3)])],'LED_SMD:LED_0402_1005Metric',True,False,(0,2.1),(0,3.8))
def opunit(a,b,c):
 return (poly((-5,-5.7),(-5,5.7),(5,0),(-5,-5.7),w=.25,f='background'),[pin(a,'−',-8,-3,0,'input',3),pin(b,'+',-8,3,0,'input',3),pin(c,'~',8,0,180,'output',3)])
def powunit(p,m,extras=[]):
 pins=[pin(p,'V+',-7,-3,0,'power_in'),pin(m,'V−',-7,3,0,'power_in')]
 for no,lab,y,typ in extras:pins.append(pin(no,lab,7,y,180,typ))
 return rect(-5,-5,5,5),pins
quad=[opunit(*v)for v in [(2,3,1),(6,5,7),(9,10,8),(13,12,14)]]+[powunit(4,11)]
dual=[opunit(2,3,1),opunit(6,5,7),powunit(8,4)]
for a in ['OPA4991','OPA1679','MCP6004','OPA1688']:
 reg(a,'U',dual if a=='OPA1688'else quad,SO+'8_3.9x4.9mm_P1.27mm' if a=='OPA1688'else SO+'14_3.9x8.7mm_P1.27mm' if a=='MCP6004' else 'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',False,True,(0,-7.2),(0,-5.6),'https://www.microchip.com/en-us/product/mcp6004'if a=='MCP6004' else 'https://www.ti.com/product/'+a)
def vca(inp,ctl,out):
 return rect(-6,-5,6,5),[pin(inp,'IN',-8,-3,0,'input'),pin(ctl,'VC',-8,3,0,'input'),pin(out,'IO',8,0,180,'output')]
for name,vs,pow,fp in [('SSI2164',[(2,3,4),(7,6,5),(10,11,12),(15,14,13)],(16,9,8),SO+'16_3.9x9.9mm_P1.27mm'),('SSI2162',[(2,3,4),(9,8,7)],(10,6,5),'')]:
 reg(name,'U',[vca(*v) for v in vs]+[powunit(pow[0],pow[1],[(pow[2],'G',-3,'power_in'),(1,'AB',3,'passive')])],fp,False,True,(0,-8),(0,-6.4),'https://www.soundsemiconductor.com/downloads/'+name.lower()+'datasheet.pdf')
# One TMUX per stereo row. SEL and active-low enable are shared across its four poles.
def ic(name,xw,yh,left,right,fp,source):
 ps=[]
 for side,items in [(-1,left),(1,right)]:
  for no,lab,y,kind in items:ps.append(pin(no,lab,side*(xw+3),y,0 if side==-1 else 180,kind,3))
 reg(name,'U',[(rect(-xw,-yh,xw,yh),ps)],fp,False,True,(0,-yh-3.4),(0,-yh-1.7),source)
pa='passive';pi='power_in';inp='input'
ic('TMUX1574',9,18,[(1,'SEL',-15,inp),(2,'S1A',-10,pa),(3,'S1B',-6,pa),(5,'S2A',0,pa),(6,'S2B',4,pa),(16,'VDD',10,pi),(8,'GND',15,pi)],
 [(15,'EN_L',-15,inp),(4,'D1',-10,pa),(7,'D2',0,pa),(11,'S3A',4,pa),(10,'S3B',6,pa),(9,'D3',8,pa),(14,'S4A',11,pa),(13,'S4B',13,pa),(12,'D4',15,pa)],
 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm','https://www.ti.com/lit/ds/symlink/tmux1574.pdf')
ic('LTC2909ITS8-5',9,12,[(1,'ADJ1',-9,inp),(2,'ADJ2',-3,inp),(3,'REF',3,'output'),(4,'GND',9,pi)],
 [(6,'VCC',-9,pi),(8,'SEL',-3,pa),(7,'TMR',3,pa),(5,'RST_L',9,'open_collector')],
 'Package_TO_SOT_SMD:TSOT-23-8','https://www.analog.com/media/en/technical-documentation/data-sheets/2909fb.pdf')
ic('AQW212S',9,12,[(1,'A1',-9,pa),(2,'K1',-3,pa),(3,'A2',3,pa),(4,'K2',9,pa)],
 [(8,'SW1',-9,pa),(7,'SW1',-3,pa),(6,'SW2',3,pa),(5,'SW2',9,pa)],
 'MixerLocal:AQW212S','https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqw212s')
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
for du in [False,True]:reg('Dual' if du else 'Pot','RV',[pot(0),pot(3)] if du else [pot(0)],POT+('RD902F-40-00D_Dual'if du else'RD901F-40-00D_Single')+'_Vertical',False,False,(-5,-1),(-5,1))
reg('Jack','J',[(rect(-5,-6,5,6),[pin('T','T',8,-4,180,leng=3),pin('TN','TN',8,0,180,leng=3),pin('S','S',8,4,180,leng=3)])],'Connector_Audio:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles',False,True,(0,-9),(0,-7.3))
reg('TRS','J',[(rect(-5,-6,5,6),[pin('T','L',-8,-4,leng=3),pin('R','R',-8,0,leng=3),pin('S','S',-8,4,leng=3)])],'',False,True,(0,-9),(0,-7.3))
reg('SP3','SW',[(poly((-4,0),(3,-3))+circ(3,-3,.4)+circ(3,3,.4)+circ(-4,0,.4),[pin(1,'ON',6,-3,180,leng=3),pin(3,'TEMP',6,3,180,leng=3),pin(2,'COM',-6,0)])],'',False,False,(0,-6),(0,-4.5))
reg('MMBT3904','Q',[(poly((-1.5,-3),(-1.5,3),w=.5)+poly((-1.5,-1),(2,-3))+poly((-1.5,1),(2,3),(.5,2.85),(1.15,1.74),(2,3),f='outline'),[pin(1,'B',-5,0,leng=3.5),pin(2,'E',2,6,90,leng=3),pin(3,'C',2,-6,270,leng=3)])],'Package_TO_SOT_SMD:SOT-23',False,False,(8,-1),(8,1))
reg('2N7002','Q',[(poly((-1.5,-3),(-1.5,3),w=.35)+poly((-5,0),(-1.5,0))+poly((-.6,-3),(-.6,-1.6))+poly((-.6,-.8),(-.6,.8))+poly((-.6,1.6),(-.6,3))+poly((-.6,-2.4),(2,-2.4),(2,-3))+poly((-.6,2.4),(2,2.4),(2,3))+poly((2,2.4),(2,0),(-.6,0),(.7,-.6),(.7,.6),(-.6,0)),[pin(1,'G',-5,0,leng=2),pin(2,'S',2,6,90,leng=3),pin(3,'D',2,-6,270,leng=3)])],'Package_TO_SOT_SMD:SOT-23',False,False,(8,-1),(8,1))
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
 def obj(self,k,x,y,v=None,ref=None,u=1,fp=None,rp=None,vp=None,hide=False):
  d=DB[k];self.lib[k]=True
  if ref is None:ref=self.b.new(d['pfx'])
  if v is None:v=k
  if fp==None:fp=d['foot']
  f=ref.startswith('PWR')
  if f:ref='#'+ref
  inst=self.id()
  a=f'(symbol (lib_id "{K}:{k}") (at {pt(x,y)} 0)(unit {u})(exclude_from_sim no)(in_bom {"no" if f else "yes"})(on_board {"no" if f else "yes"})(dnp no)(uuid "{inst}")'
  for key,val,off in [('Reference',ref,rp or d['r']),('Value',v,vp or d['v'])]:
   a+=prop(key,val,x+off[0],y+off[1],hide or f,'left' if (k in ['RV','CV','CPV','DV','MMBT3904'] and off[0]>0) else 'right' if k in ['Pot','Dual'] else '',.93 if key=='Value' else .96)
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
 def follow(self,x,y,k='OPA4991',src='',dest=''):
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
  s=f'''(kicad_sch(version 20250114)(generator "eeschema")(generator_version "9.0")(uuid "{self.u}")(paper "A3")(title_block(title "{self.b.name}   /   {self.name.replace(chr(95),chr(32)) if self.page>1 else 'Sheet index'}")(rev "A2.2")(company "B:MIX   /   A2")(comment 1 "Engineering draft  •  verify before layout"))\n(lib_symbols\n'''
  s+='\n'.join(libitem(k,True) for k in self.lib)+')\n'+'\n'.join(self.items)
  if self.page==1:s+='\n(sheet_instances (path "/"(page "1")))'
  return s+')\n'

def relay_land(project):
 # Panasonic PhotoMOS GU SOP8, recommended pad drawing, page 6.
 (project/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MixerLocal")(type "KiCad")(uri "${KIPRJMOD}/MixerLocal.pretty")(options "")(descr "Mixer relay land pattern")))\n')
 local=project/'MixerLocal.pretty'
 local.mkdir()
 lines=['(footprint "AQW212S" (version 20240108) (generator "pcbnew") (layer "F.Cu")',
        ' (descr "Panasonic AQW212S PhotoMOS GU SOP8 Form A, pad centres 6 mm apart, 2.54 mm pitch")',
        ' (attr smd)',
        ' (fp_text reference "U**" (at 0 -5.8) (layer "F.SilkS") (effects (font (size 1 1)(thickness 0.15))))',
        ' (fp_text value "AQW212S" (at 0 5.8)(layer "F.Fab")(effects (font (size 1 1)(thickness 0.15))))',
        ' (fp_rect (start -2.2 -4.685)(end 2.2 4.685)(stroke(width 0.1)(type default))(fill none)(layer "F.Fab"))',
        ' (fp_circle (center -1.4 -3.8)(end -1.1 -3.8)(stroke(width 0.12)(type default))(fill none)(layer "F.Fab"))',
        ' (fp_rect (start -3.95 -5.05)(end 3.95 5.05)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))',
        ' (fp_rect (start -1.98 -4.8)(end 1.98 4.8)(stroke(width 0.12)(type default))(fill none)(layer "F.SilkS"))',
        ' (fp_circle (center -3 -4.75)(end -2.88 -4.75)(stroke(width 0.12)(type default))(fill solid)(layer "F.SilkS"))']
 for i in range(4):
  for no,x in [(i+1,-3),(8-i,3)]:
   lines.append(f' (pad "{no}" smd rect (at {x} {(-3.81+i*2.54):.2f})(size 1.2 0.8)(layers "F.Cu" "F.Paste" "F.Mask"))')
 (local/'AQW212S.kicad_mod').write_text('\n'.join(lines+[')','']))
class Board:
 def __init__(self,name,txt):
  self.name=name;self.pages=[];self.seq=collections.Counter();self.packages=[];self.parts=collections.defaultdict(lambda:dict(pins=[]))
  self.root=Page(self,name,txt,'A2.2   /   Circuit draft     •     Open a child sheet in KiCad. Named ports carry signals between sheets.')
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
  if self.name=='B-MIX':relay_land(p)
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
 # x,y is SSI input pin
 p.unit('SSI2162' if phone else 'SSI2164',x+8,y+3)
 p.R(x-16,y,'22k' if phone else '33k');p.wire((x-12,y),(x,y))
 p.R(x-10,y+7,'110R' if phone else '220R',True,rp=(-6,-1),vp=(-6,1));p.C(x-10,y+17,'2n5' if phone else '1n2',True,rp=(-6,-1),vp=(-6,1))
 p.wire((x-10,y),(x-10,y+3));p.wire((x-10,y+11),(x-10,y+13));p.left(x-10,y+21,G)
 p.wire((x,y+6),(x-3,y+6),(x-3,y+12));p.label(x-3,y+12,ctrl)
 # maintain low impedance at SSI current output
 xo=x+44;yo=y+6
 p.unit('OPA1679',xo,yo);p.feedback(xo,yo,'4k7' if phone else '33k','100p' if phone else '47p')
 p.wire((x+16,y+3),(xo-13,y+3));p.left(xo-8,yo+3,G)
 return xo+12,yo
def mixrow(b,i):
 p=Page(b,'Channel_'+i,'Input '+i+'    /    Audio, mute and gain control','L feeds R through the R jack normal. Signal taps P and N precede the level pot. Each gain cell feeds the main mix and the row link.')
 p.heading(15,30,'01     AC inputs');p.heading(85,30,'02     Phase split and stereo level');p.heading(195,30,'03     Voltage-controlled attenuation and current conversion')
 ref=None
 for j,s in enumerate('LR'):
  y=55+40*j;t=i+s
  b.mechanic['in'+t]=p.obj('Jack',21,y+4,'IN '+t)
  p.right(29,y+4,G if not j else 'MONO');p.right(29,y+8,G)
  p.wire((29,y),(38,y))
  if not j:p.label(30,y,'MONO')
  p.R(42,y,'2k2');p.C(54,y,'1u/25V',fp='Capacitor_SMD:C_1206_3216Metric')
  p.wire((46,y),(50,y));p.wire((58,y),(69,y));p.shunt(62,y,'R','100k')
  p.follow(77,y-3);p.wire((88,y-3),(97,y-3));p.wire((89,y-3),(89,y+5));p.label(89,y+5,'@P'+t)
  p.invert(124,y)
  p.wire((136,y),(138,y),(138,y-9),(150,y-9),(150,y-6))
  p.label(150,y-9,'@N'+t)
  ref=p.obj('Dual',150,y,'A10k',ref=ref,u=j+1)
  b.mechanic['vol'+i]=ref
  p.right(150,y+6,G)
  p.follow(180,y-3);p.wire((157,y),(172,y))
  p.wire((191,y-3),(196,y-3),(196,y),(204,y))
  o,h=cell(p,224,y,'VC_'+s);p.right(o,h,'@POST'+t)
 p.line(14,122,315,122)
 p.heading(15,128,'04     ON / OFF / (TEMP)');p.heading(123,128,'05     Mute overrides both commands')
 b.mechanic['mode'+i]=p.obj('SP3',41,149,'ON-OFF-(ON)')
 p.right(47,146,G);p.right(47,152,G)
 p.wire((35,149),(23,149),(23,165),(57,165))
 p.shunt(33,165,'C','10n');p.R(23,139,'10k',True);p.wire((23,143),(23,149));p.left(23,135,F)
 p.unit('74HC14',63,165);p.unit('74HC14',90,165)
 p.wire((69,165),(84,165));p.wire((74,165),(74,157));p.label(74,157,'@LIVE'+i)
 p.right(96,165,'@MUTE'+i)
 note(p,16,185,'Switch action','Both throws pull COM low. Centre OFF selects the mute reference.','The supervisor isolates the selector during power transitions.')
 p.obj('TMUX1574',165,161)
 for dy,net in [(-15,'@MUTE'+i),(-10,'HALF_L'),(-6,'@VMUTE'),(0,'HALF_R'),(4,'@VMUTE'),(10,F),(15,G)]:p.left(153,161+dy,net)
 for dy,net in [(-15,'@DISABLE'),(-10,'SEL_L'),(0,'SEL_R')]:p.right(177,161+dy,net)
 for dy in [4,6,8,11,13,15]:p.wire((177,161+dy),(182,161+dy))
 p.wire((182,165),(182,176));p.right(182,176,G)
 p.C(155,191,'100n');p.left(151,191,F);p.right(159,191,G)
 for j,s in enumerate('LR'):
  y=145+j*29
  p.R(121,y,'1k9');p.left(117,y,'@CV'+i+s);p.wire((125,y),(130,y));p.label(130,y,'HALF_'+s)
  p.shunt(128,y,'R','2k')
  p.R(209,y-1,'2M2',True);p.left(209,y-5,'@VMUTE')
  p.wire((209,y+3),(209,y+7),(220,y+7));p.left(209,y+7,'SEL_'+s)
  p.R(224,y+7,'43k');p.wire((228,y+7),(240,y+7));p.shunt(233,y+7,'C','33n')
  p.R(244,y+7,'10k');p.wire((248,y+7),(267,y+7))
  p.unit('MCP6004',275,y+4);p.feedback(275,y+4,'3k32');p.R(253,y+1,'10k')
  p.left(249,y+1,G);p.wire((257,y+1),(262,y+1));p.right(287,y+4,'VC_'+s)
 p.txt(21,207,'B:CV adds 100R before the 1k9 / 2k divider. The buffer restores the command scale at gain 1.332.',.99)
 p.txt(21,211,'The 2M2 bias requests mute when disabled. Unused poles are grounded. Fit 0.1% divider parts.',.99)

def led(p,x,y,signals,key,dual=None):
 # extent -12 to +125, y-18 to y+23
 p.heading(x-12,y-19,key.upper()+'    /    '+('Input '+dual if dual else 'Output'))
 for j,s in enumerate(signals):
  h=y-9+6*j
  p.passive('D',x+5,h,'BAS70WS');p.left(x+1,h,s)
  p.wire((x+9,h),(x+14,h))
  if j:p.wire((x+14,h-6),(x+14,h))
 p.wire((x+14,y-9),(x+18,y-9));p.R(x+22,y-9,'2k2')
 if not dual:
  p.wire((x+14,y-9),(x+14,y-14));p.label(x+14,y-14,'@PK_'+key[-1])
 p.wire((x+26,y-9),(x+44,y-9))
 p.shunt(x+29,y-9,'C','100n',dist=12)
 p.R(x+44,y-2,'180k',True,rp=(-5,-1),vp=(-5,1))
 p.wire((x+44,y-9),(x+44,y-6));p.wire((x+44,y+2),(x+44,y+7),(x+55,y+7))
 p.shunt(x+44,y+7,'R','39k')
 p.unit('MCP6004',x+63,y+4)
 p.R(x+78,y+4,'1k');p.wire((x+71,y+4),(x+74,y+4))
 p.obj('MMBT3904',x+91,y+4);p.wire((x+82,y+4),(x+86,y+4))
 p.wire((x+55,y+1),(x+52,y+1),(x+52,y-8),(x+84,y-8),(x+84,y+12),(x+93,y+12),(x+93,y+10))
 # route emitter feedback clear of the base resistor termination
 p.R(x+93,y+18,'1k',True);p.wire((x+93,y+12),(x+93,y+14));p.right(x+93,y+22,G)
 # About 10.6 mV at the emitter with the transistor off overcomes small positive op-amp offsets.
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
 p=Page(b,'Overload','Output windows    /    Peak warning','A rectified bus peak above the threshold blanks the green envelope and lights red. Check the threshold and pulse width on actual hardware.')
 p.heading(16,32,'01     Common threshold')
 p.R(47,45,'26k1');p.left(43,45,F);p.wire((51,45),(83,45));p.label(83,45,'TRIP')
 p.shunt(58,45,'R','10k');p.shunt(70,45,'C','100n')
 note(p,105,38,'Trigger and hold','TRIP is 1.385 V nominal. A 470k / 100k divider maps 7.9 V after the detector diodes to TRIP.','The open collector discharges the hold capacitor. The Schmitt input sets the release point.','A peak warning is advisory. It does not measure distortion or limit the signal.')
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
 p=Page(b,'Input_meters','Input indicators    /    Pre-level, full-wave detection','A diode OR monitors both phases on both sides. Red and green share the same current sink. Use two emitters under one diffuser per input.')
 for j in range(6):
  i=str(j+1)
  led(p,28+j%2*154,51+j//2*57,['@'+a+i+s for s in 'LR' for a in 'PN'],'sig'+i,i)
 note(p,16,199,'Meter behaviour','Live and TEMP use green. Muted audio uses red. The 470k bias keeps the sink off near silence. Check idle glow and colour matching.')

def summer(b,c):
 mix=c=='M'
 ratio='10k' if mix else '47k'
 p=Page(b,'Main_sum' if mix else 'Bank_'+c,('Main' if mix else 'Send '+c)+'    /    Stereo summing and link outputs','UP and six local channels each sum at unity. The second inverter restores polarity. DOWN is independent of the front jack load.')
 for j,s in enumerate('LR'):
  x=154*j;t=c+s
  p.heading(x+16,31,('LEFT' if not j else 'RIGHT')+'     /     '+('MAIN' if mix else 'BUS '+c))
  p.follow(x+44,46)
  p.left(x+36,49,'@UP'+t,10);p.shunt(x+30,49,'R','1M')
  p.R(x+65,46,ratio);p.wire((x+55,46),(x+61,46))
  p.wire((x+69,46),(x+77,46),(x+77,105))
  for i in range(6):
   y=65+i*8
   p.R(x+55,y,ratio);p.wire((x+59,y),(x+77,y))
   p.left(x+51,y,('@POST'+str(i+1)+s) if mix else '@S'+str(i+1)+t)
  p.unit('OPA1679',x+90,85)
  p.feedback(x+90,85,ratio,'22p' if mix else '10p')
  p.wire((x+82,88),(x+80,88),(x+80,94));p.label(x+80,94,G)
  p.invert(x+134,88)
  p.wire((x+102,85),(x+107,85))
  neg=('@MAIN_N'+s) if mix else 'NEG_'+s
  pos='BUS_'+s
  p.wire((x+104,85),(x+104,96));p.label(x+104,96,neg)
  p.right(x+146,88,pos)
  p.R(x+53,124,'100R');p.left(x+49,124,pos);p.right(x+57,124,'@DN'+t)
  p.R(x+109,120,'1k',fp='Resistor_SMD:R_0805_2012Metric')
  p.left(x+105,120,pos);p.right(x+113,120,'OUT_'+s)
  jack(p,x+136,124,('main'+s if mix else 'out'+t),'OUT '+t,'OUT_'+s,None)
  if mix:led(p,x+28,164,[neg,pos],'meter'+s)
 if not mix:
  led(p,28,164,['NEG_L','BUS_L','NEG_R','BUS_R'],'meter'+c)
  note(p,176,154,'One dual-colour window per stereo bus','The louder side sets the envelope. The indicator includes the UP contribution.','The front pair on the lowest module carries the complete column sum.','Use matching banks for every vertical link.')
 p.txt(16,196,f'Match the {ratio} summing network to 0.1%. Set mix headroom with channel levels. Check the upper and lower sums separately for clipping.')
def phones(b):
 p=Page(b,'Headphones','Headphones    /    Independent stereo level','The pot generates a common control voltage. The negative phase of the main sum drives two separate VCA cells. The driver restores the output phase.')
 p.heading(16,31,'01     Shared two-slope control')
 p.R(28,45,'10k',True);p.R(28,62,'19k6',True);p.left(28,41,F);p.left(28,66,G)
 p.wire((28,49),(28,58));p.wire((28,53),(48,53))
 p.follow(56,50,'MCP6004',dest='SPAN')
 b.mechanic['phones']=p.obj('Pot',92,50,'B10k')
 p.left(92,44,G);p.left(92,56,'SPAN')
 p.wire((99,50),(117,50));p.shunt(106,50,'R','1M','SPAN')
 p.follow(125,47,'MCP6004',dest='W')
 p.unit('MCP6004',184,51);p.feedback(184,51,'30k')
 p.R(162,48,'10k');p.left(158,48,'SPAN');p.wire((166,48),(171,48));p.left(176,54,'W');p.right(196,51,'KNEE')
 p.R(229,45,'16k9');p.left(225,45,'W');p.R(229,56,'10k');p.left(225,56,'KNEE')
 p.wire((233,45),(241,45),(241,56),(233,56));p.wire((241,51),(260,51))
 p.shunt(249,51,'C','220n')
 p.follow(268,48,'MCP6004',dest='PH_VC')
 p.txt(16,73,'CW increases level. The knee is at 25% travel. Midpoint targets about -19 dB. A broken wiper is pulled toward mute. The main and sends remain independent.')

 p.line(14,79,315,79);p.heading(16,86,'02     Stereo attenuation, I/V and headphone buffers')
 for j,s in enumerate('LR'):
  y=110+j*47
  p.left(58,y,'@MAIN_N'+s);x,h=cell(p,78,y,'PH_VC',True)
  p.wire((x,h),(169,h))
  p.follow(177,h-3,'OPA1688')
  p.R(206,h-3,'33R / 0.25W',fp='Resistor_SMD:R_1206_3216Metric')
  p.wire((188,h-3),(202,h-3));p.wire((210,h-3),(227,h-3))
  p.shunt(218,h-3,'R','100k');p.label(227,h-3,'@DRV_'+s)
 b.mechanic['hpjack']=p.obj('TRS',282,137,'TRS 3.5')
 for j,s in enumerate(['@PH_L','@PH_R',G]):p.left(274,133+4*j,s)
 for j,s in enumerate('LR'):
  x=259+j*35
  p.R(x,166,'100k',True);p.left(x,162,'@PH_'+s);p.left(x,170,G)
 p.txt(245,182,'See Protection for both series contacts.')
 note(p,16,191,'Bench test first','Use dummy loads for DC, start-up, shutdown, short and plug-in tests. The rail monitor enables both contacts after the delay. This path has no limiter.')
def protection(b):
 p=Page(b,'Protection','Rail supervision    /    Headphone and control isolation','Both contacts are normally open. The supervisor releases RESET only after the control rail and both protected audio rails have been stable.')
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
 p.txt(16,117,'SEL left open selects opposite polarities. TMR grounded gives 200 ms nominal. DISABLE high isolates both the VCA commands and headphone loads.')
 p.line(14,124,315,124)
 p.heading(16,133,'04     Stereo PhotoMOS disconnect')
 p.obj('AQW212S',106,163)
 p.R(63,154,'200R');p.left(59,154,F);p.wire((67,154),(94,154))
 p.wire((94,160),(83,160),(83,166),(94,166));p.left(94,172,'@DISABLE')
 for dy,net in [(-9,'@DRV_L'),(-3,'@PH_L'),(3,'@DRV_R'),(9,'@PH_R')]:p.right(118,163+dy,net)
 note(p,162,143,'Independent power interlock','The series LEDs share one current. Both contacts open on loss of drive.','The 33R resistors stay on the amplifier side of the contacts.','Test DC, power ramps and fast interruptions with dummy loads before listening.')
 note(p,162,172,'Control reference','VMUTE is half of the 5 V rail. The 22 uF capacitor supports simultaneous switching.')
 p.R(38,187,'2k');p.left(34,187,F);p.wire((42,187),(74,187));p.label(74,187,'@VMUTE')
 p.shunt(50,187,'R','2k');p.shunt(63,187,'C','22u/10V',fp='Capacitor_SMD:C_1210_3225Metric')

def sendrows(b,start):
 p=Page(b,'Sends_'+str(start)+'_'+str(start+1),'Rows '+str(start)+' and '+str(start+1)+'    /    Three stereo sends each','Left and right stay separate. Each pair of wipers belongs to one dual pot. The right link always passes the original buffered row audio onward.')
 for l in range(2):
  i=str(start+l)
  p.heading(15,31+l*86,'ROW  '+i+'     /     Restore and repeat')
  if l:p.line(14,111,315,111)
  for j,s in enumerate('LR'):
   y=48+l*86+j*35;t=i+s
   p.follow(44,y)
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
 p.txt(16,195,'Each 10k wiper feeds its own 47k summing resistor. The buffered row signal continues to the next bank independent of the pot settings.')

def network(p,x,y,name,plus,minus,feedback,out,cmd=None):
 p.heading(x-57,y-26 if len(minus)==4 else y-17 if y==138 else y-22,name)
 p.unit('MCP6004',x,y);p.feedback(x,y,feedback)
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
 p=Page(b,'Control_'+i,'Channel '+i+'    /    Balance and VCA commands','0 to +5 V logic range. BAL accepts a bipolar command centred at 0 V. VCA is normalled high. All limiting in this draft relies on the output swing of the amplifiers.')
 p.heading(15,31,'01     Balance pot')
 b.mechanic['bal'+i]=p.obj('Pot',31,48,'B10k')
 p.left(31,42,F);p.left(31,54,G)
 p.follow(59,45,'MCP6004',dest='K');p.wire((38,48),(51,48))
 jack(p,99,47,'bcv'+i,'BAL '+i,'BAL',G)
 jack(p,139,47,'vca'+i,'VCA '+i,'VCA','NORM')
 p.R(150,57,'470R');p.left(146,57,F);p.right(154,57,'NORM')
 note(p,176,35,'Ideal commands, each limited between 0 and 5 V','PL = 2K + BAL − 5       PR = 5 − 2K − BAL       A = 5 − VCA','H(X) = clip(5X − 20)       T(X) = (X + 7.5 H(X)) / 8.5','L requests T(A) + T(PL). R requests T(A) + T(PR). Higher means quieter.')
 p.line(14,62,315,62)
 k='MCP6004';mid='@MID'
 network(p,76,94,'02     Common attenuation',mid,[('VCA','300k'),(F,'100k'),(G,'100k')],'300k','A')
 network(p,170,94,'03     Left attenuation',[('K','150k'),('BAL','300k'),(F,'100k'),(G,'150k')],[(F,'75k'),(G,'100k')],'300k','PL')
 network(p,268,94,'04     Right attenuation',mid,[('K','150k'),('BAL','300k'),(F,'100k'),(G,'300k')],'300k','PR')
 for j,(x,s) in enumerate([(76,'A'),(170,'PL'),(268,'PR')]):
  network(p,x,138,'0'+str(j+5)+'     Knee for '+s,s,[(F,'10k')],'40k','H'+s)
 for j,s in enumerate('LR'):
  network(p,76+j*101,181,'0'+str(j+8)+'     Command '+s,[('A','750k'),('HA','100k'),('P'+s,'750k'),('HP'+s,'100k')],[(G,'100k')],'100k','D'+s,'@CV'+i+s)
 note(p,221,167,'Interface to B:MIX','Use matched 0.1% resistor ratios in the arithmetic stages.','Each 100R output completes a 1:2 divider on B:MIX.','No audio or supply travels over this harness.','Check centre errors, saturation recovery and CV limits on the bench.')
def hdr(p,x,y,tag,signals):
 rows=len(signals);r=p.obj('IDC'+str(rows),x,y,tag)
 nets=[]
 for i,sig in enumerate(signals):
  h=y-2*(rows-1)+4*i
  p.left(x-6,h,sig);p.right(x+6,h,G);nets.extend([sig,G])
 p.b.jacks.append((r,tag,nets))
def links(b):
 mix=b.name=='B-MIX';cv=b.name=='B-CV'
 p=Page(b,'Harness','Rear links    /    Keyed voltage ports','Use short pin-for-pin cables with pin 1 marked. Even pins return to ground. Give each board its own power connection. Connect one source to one receiver.')
 pairs=[str(i)+s for i in range(1,7)for s in 'LR']
 if mix:
  hdr(p,41,73,'CV IN',['@CV'+t for t in pairs]+[G])
  hdr(p,115,73,'ROW OUT',['@THRU'+t for t in pairs])
  for j,t in enumerate(pairs):
   x=186+(j//6)*70;y=51+j%6*10
   p.R(x,y,'100R');p.left(x-4,y,'@POST'+t);p.right(x+4,y,'@THRU'+t)
  hdr(p,41,146,'MAIN UP',['@UPML','@UPMR',G])
  hdr(p,115,146,'MAIN DOWN',['@DNML','@DNMR',G])
  note(p,165,128,'12 × 12   /   Two mixers, eight send tiles, up to two control boards','ROW OUT feeds the first B:SEND in this row. Only local post-fader channels travel right.','MAIN UP accepts the main sum from above. Leave it empty at the top.','MAIN DOWN feeds MAIN UP below. The lower main jacks and phones carry the full mix.','CV IN is dedicated to one B:CV. Leave it open for normal stereo gain and switch muting.')
 elif cv:
  hdr(p,46,74,'CV OUT',['@CV'+t for t in pairs]+[G])
  note(p,89,43,'Local commands','Connect CV OUT directly to the adjacent B:MIX CV IN. Use one controller per group of six channels.','Each odd signal pin carries an attenuation demand. The final pair and all even pins are returns.','Use a common case supply. Check ground errors and power sequencing before testing the VCA law.')
  p.heading(89,86,'Shared midpoint     /     2.5 V nominal')
  p.R(110,104,'10k',True);p.R(110,124,'10k',True)
  p.left(110,100,F);p.left(110,128,G);p.wire((110,108),(110,120));p.wire((110,114),(146,114))
  p.shunt(128,114,'C','1u')
  p.follow(154,111,'MCP6004',dest='@MID')
  note(p,201,101,'Reference load','The midpoint drives the non-inverting inputs of the','common and right attenuation stages on all six rows.','Place the bypass at the divider, before the buffer.')
 else:
  hdr(p,41,73,'ROW IN',['@IN'+t for t in pairs])
  hdr(p,115,73,'ROW OUT',['@THRU'+t for t in pairs])
  for j,s in enumerate(['UP','DOWN']):
   hdr(p,41+74*j,149,'SUM '+s,[('@UP' if not j else '@DN')+c+a for c in 'ABC' for a in 'LR']+[G])
  note(p,168,51,'Across the rack','Patch B:MIX ROW OUT to B:SEND ROW IN. Continue right from each ROW OUT.','The pass-through is buffered ahead of all send pots. Terminate by leaving ROW OUT open.','One bank contributes three stereo destinations. Four banks address sends A through L.')
  note(p,168,130,'Down the rack','From the tile directly above, connect SUM DOWN to this SUM UP. Keep banks aligned.','The upper row leaves SUM UP unpatched. The lowest row supplies the cumulative outputs.','An unconnected ROW IN contributes silence. UP can still pass to the front outputs.')
 p.line(14,176,315,176)
 note(p,16,182,'Cable orientation','IDC numbering is by pin, independent of panel orientation. Do not join outputs. Power off before changing the internal cables.','Allow for the height and bend radius of each keyed header. The rear connector arrangement needs a mechanical check.')

def power(b):
 cv=b.name=='B-CV'
 p=Page(b,'Supply','Power entry    /    Rail protection and idle channels','Use the keyed 10-pin rack header. Pins 1 and 2 face the red stripe. The protected positive rail feeds a local 5 V regulator.')
 p.heading(16,33,'01     Eurorack 2 × 5')
 r=p.obj('IDC5',38,61,'POWER')
 for i,v in enumerate([None if cv else 'RAW_N',G,G,G,'RAW_P']):
  p.left(32,53+i*4,v);p.right(44,53+i*4,v)
 b.jacks.append((r,'POWER',[None if cv else 'RAW_N']*2+[G]*6+['RAW_P']*2))
 for j,s in enumerate([V] if cv else [V,M]):
  y=46+j*36
  p.passive('D',93,y,'SS14',fp='Diode_SMD:D_SMA')
  if not j:p.left(89,y,'RAW_P');p.wire((97,y),(132,y));p.label(132,y,V)
  else:p.right(97,y,'RAW_N');p.wire((89,y),(61,y));p.label(61,y,M,-1)
  for a in range(2):
   p.shunt(108+a*14 if not j else 82-a*14,y,'C','10u/25V' if not a else '100n',fp='Capacitor_SMD:C_1210_3225Metric' if not a else CFP)
  p.obj('Feed',101 if not j else 86,y)
 p.obj('Feed',35,89);p.left(35,89,G)
 p.heading(160,33,'02     Local regulated rail')
 p.obj('L78M05',211,52,'L78M05CDT');p.wire((176,52),(202,52));p.label(176,52,V,-1)
 p.wire((220,52),(252,52));p.label(252,52,F);p.right(211,60,G)
 for a,val in [(183,'1u'),(195,'100n'),(230,'100n'),(243,'1u')]:p.shunt(a,52,'C',val)
 p.R(274,59,'910R',True);p.left(274,55,F);p.left(274,63,G)
 p.txt(261,71,'5 V minimum load, 1%')
 note(p,163,85,'Layout check','Allow copper for regulator dissipation. Use 25 V or higher rail capacitors and check effective capacitance.','Keep the headphone and indicator returns away from sensitive audio nodes.' if b.name=='B-MIX' else 'Route shared ground with low impedance. Keep the local 5 V loops compact.')
 if cv:note(p,16,103,'Single positive feed','The negative supply pins are intentionally open. Derive all commands locally.')
 p.line(14,117,315,117)
 note(p,16,125,'03     Unused amplifier sections','Dual-rail followers idle at ground. Single-rail followers idle near mid-supply.')
 idle=[]
 for k,r,count in b.packages:
  idle.extend([k]*(len(DB[k]['units'])-1-count))
 if 'MCP6004' in idle and not cv:
  p.R(41,152,'10k',True);p.R(41,169,'10k',True);p.left(41,148,F);p.left(41,173,G)
  p.wire((41,156),(41,165));p.right(41,160,'HALF')
 for a,k in enumerate(idle):
  assert k in ['MCP6004','OPA4991','OPA1679','OPA1688']
  p.follow(87+a%5*49,158+a//5*32,k,src=('@MID' if cv else 'HALF') if k=='MCP6004' else G)
 if not idle:p.txt(16,146,'Every signal section is in use.')
 for idx in range(0,len(b.packages),30):
  p=Page(b,'Bypass_'+str(1+idx//30),'Supply pins and local bypass    /    Group '+str(1+idx//30),'Place 100 nF at each rail pin pair. Route short returns. SSI mode pins are open for Class AB. Comparator and logic supplies use +5C.')
  for a,(k,r,count) in enumerate(b.packages[idx:idx+30]):
   assert count==len(DB[k]['units'])-1
   x=31+(a%5)*60;y=40+(a//5)*28
   single=k in ['MCP6004','74HC14','TLV1702']
   pp,mm=(F,G) if single else (V,M)
   p.obj(k,x,y,ref=r,u=count+1,rp=(0,-8),vp=(0,-6.4))
   p.left(x-7,y-3,pp);p.left(x-7,y+3,mm)
   if k.startswith('SSI'):
    p.right(x+7,y-3,G,2);p.right(x+7,y+3,None,2)
   for e,s in enumerate([pp]if single else [pp,mm]):
    X=x+19+12*e
    p.C(X,y,'100n',True,rp=(2,-1),vp=(2,1))
    p.wire((X,y-4),(X,y-7));p.label(X,y-7,s)
    p.wire((X,y+4),(X,y+7));p.label(X,y+7,G)
def build():
 for name,title,notes in [('B-MIX','Six-channel stereo mixer    /    A2.2    •    10 HP',('ROW OUT carries only this group of six channels. MAIN DOWN and the phones include the previous main sum.','Fit B:CV for external attenuation and balance. Without it, ON and TEMP restore the gain set at the panel.')),
 ('B-SEND','Stereo send matrix    /    6 × 3    •    14 HP',('Move right for more destinations. Move down for more inputs. Use only one UP source for each matching column.','Each knob sets one stereo crosspoint. UP is added once per bank and stays out of the horizontal path.')),
 ('B-CV','Six-channel balance and VCA controller    /    8 HP',('Connect this board to the adjacent B:MIX. The B:MIX contains the actual gain cells.','VCA is nominally 0 to +5 V with +5 V normal. BAL is nominally −5 to +5 V with ground normal.'))]:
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
  b.root.txt(16,213 if name=='B-MIX' else 195,'A2.2    •    Preliminary circuits for review. Panel fit, current, noise, headroom and component choices remain open.',1.1)
  b.save()
  (TMP/(b.name+'-hdr.json')).write_text(json.dumps(b.jacks))
if __name__=='__main__':build()
