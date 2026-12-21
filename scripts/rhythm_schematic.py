"""Connected drawings for the pulse shapers, divider feedback and slew cores."""
import math
import cad_schema as s
from sexp import children,child

class Scene:
    def __init__(self,sheet,circuit,blocks,positions):
        self.sheet=sheet;self.circuit=circuit;self.pins={};self.used=set();self.directions={}
        for u in blocks:
            ref=u['ref'];p=circuit.parts[ref];x,y,angle=positions[(ref,u['unit'])]
            pp=sheet.symbol(u['lib'],ref,p['value'],x,y,u['nets'],p['footprint'],unit=u['unit'],
                angle=angle,desc=p['description'],dnp=p['dnp'],auto_labels=False)
            for pin,at in pp.items():self.pins[ref,pin]=at
            for sub in children(s.library(u['lib']),'symbol'):
                if int(sub[1].split('_')[-2]) not in (0,u['unit']) or int(sub[1].split('_')[-1])>1:continue
                for pin in children(sub,'pin'):
                    number=child(pin,'number')[1]
                    if number in pp:self.directions[ref,number]=float(child(pin,'at')[3])+angle
    def at(self,ref,pin):return self.pins[ref,str(pin)]
    def wire(self,*points):
        for a,b in zip(points,points[1:]):
            if a==b:continue
            self.sheet.items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid {s.q(self.sheet.unique())}))')
    def label(self,net,at):
        self.sheet.items.append(f'(global_label {s.q(net)} (at {at[0]} {at[1]} 0) (shape input) (effects (font (size .9 .9)) (justify left bottom)) (uuid {s.q(self.sheet.unique())}))')
    def connect(self,keys,via=()):
        keys=[(r,str(p)) for r,p in keys]
        nets={self.circuit.parts[r]['pins'][p] for r,p in keys};assert len(nets)==1,(keys,nets)
        a,b=[self.pins[k] for k in keys];self.wire(a,*via,b);self.used.update(keys);self.label(next(iter(nets)),a)
    def finish(self):
        for key,at in self.pins.items():
            net=self.circuit.parts[key[0]]['pins'][key[1]]
            if key in self.used or net is None:continue
            a=math.radians(self.directions[key]);end=(round(at[0]-5.08*math.cos(a),5),round(at[1]+5.08*math.sin(a),5))
            self.wire(at,end);self.label(net,end)
    def toggle(self,ref,unit,x,y):
        dp,nq=(5,2) if unit==1 else (9,12)
        a=self.at(ref,nq);b=self.at(ref,dp)
        self.connect([(ref,nq),(ref,dp)],[(x+17.78,a[1]),(x+17.78,y-22.86),(x-20.32,y-22.86),(x-20.32,b[1])])
    def link(self,a,b):
        aa=self.at(*a);bb=self.at(*b);mid=round((aa[0]+bb[0])/2/1.27)*1.27
        self.connect([a,b],[(mid,aa[1]),(mid,bb[1])])

def beat(sheet,m,blocks):
    positions={('U3',1):(317.5,124.46,0)}
    for i,units in ((1,(1,2)),(2,(3,4))):
        y=76.2+(i-1)*88.9
        positions.update({('U2',units[0]):(63.5,y,0),('R'+str(20+i),1):(114.3,y,90),
                          ('C'+str(i),1):(152.4,y+22.86,0),('U2',units[1]):(215.9,y,0)})
    q=Scene(sheet,m,blocks,positions)
    for i,inv,buf,invout,bufa,bufb,bufout,counterpin in [(1,1,2,3,5,6,4,5),(2,3,4,10,13,12,11,4)]:
        y=76.2+(i-1)*88.9;r='R'+str(20+i);c='C'+str(i)
        q.link(('U2',invout),(r,1))
        a=q.at(r,2);b=q.at('U2',bufa)
        q.connect([(r,2),('U2',bufa)],[(152.4,a[1]),(152.4,b[1])])
        # A separate labelled branch names the same physical RC node without
        # relying on an ambiguous crossing/junction in the drawing.
        q.link((r,2),(c,1))
        clkpin=2 if i==1 else 8;a=q.at('U2',clkpin);b=q.at('U2',bufb)
        q.connect([('U2',clkpin),('U2',bufb)],[(43.18,a[1]),(43.18,y+40.64),(195.58,y+40.64),(195.58,b[1])])
        a=q.at('U2',bufout);b=q.at('U3',counterpin);x=266.7+12.7*i
        q.connect([('U2',bufout),('U3',counterpin)],[(x,a[1]),(x,b[1])])
    q.finish();sheet.note('220pF C0G is intentional. Short local RC and counter-clock routes are required.',25,238,1.3)

def odd(sheet,m,blocks,which):
    if which==3:
        positions={('U9',4):(63.5,114.3,0),('U5',1):(152.4,114.3,0),('U5',2):(279.4,114.3,0)}
        toggles=[('U5',1,152.4,114.3),('U5',2,279.4,114.3)]
        links=[(('U9',11),('U5',3)),(('U5',1),('U5',11))];feedback=[(('U5',13),('U9',12),177.8)]
    elif which==5:
        positions={('U9',1):(38.1,101.6,0),('U6',1):(114.3,101.6,0),('U9',2):(190.5,101.6,0),
                   ('U7',1):(266.7,101.6,0),('U6',2):(355.6,101.6,0)}
        toggles=[('U6',1,114.3,101.6),('U7',1,266.7,101.6),('U6',2,355.6,101.6)]
        links=[(('U9',3),('U6',3)),(('U6',1),('U9',6)),(('U9',4),('U7',3)),(('U7',1),('U6',11))]
        feedback=[(('U6',13),('U9',1),177.8),(('U6',13),('U9',5),152.4)]
    else:
        positions={('U9',3):(63.5,114.3,0),('U7',2):(152.4,114.3,0),('U8',2):(254,114.3,0),('U8',1):(355.6,114.3,0)}
        toggles=[('U7',2,152.4,114.3),('U8',2,254,114.3),('U8',1,355.6,114.3)]
        links=[(('U9',10),('U7',11)),(('U7',13),('U8',11)),(('U8',13),('U8',3))]
        feedback=[(('U8',2),('U9',8),190.5)]
    q=Scene(sheet,m,blocks,positions)
    for args in toggles:q.toggle(*args)
    for a,b in links:q.link(a,b)
    for a,b,y in feedback:
        aa=q.at(*a);bb=q.at(*b);rx=aa[0]+25.4;lx=bb[0]-12.7
        q.connect([a,b],[(rx,aa[1]),(rx,y),(lx,y),(lx,bb[1])])
    q.finish();sheet.note(f'NLC /{which} feedback divider. Each flip-flop toggles: D is connected to its own /Q.',25,228,1.3)
    sheet.note('The rational-ratio output is taken before the final divide-by-two stage.',25,239,1.2)

def slew(sheet,m,blocks,i):
    n=310+10*i;ref='OC'+str(i);r=lambda k:'R'+str(n+k)
    positions={('U5',i):(50.8,76.2,0),(r(0),1):(101.6,76.2,90),(ref,1):(190.5,101.6,0),
      ('C'+str(i),1):(241.3,134.62,0),('U6',i):(279.4,101.6,0),(r(1),1):(330.2,101.6,90),
      ('J'+str(23+i),1):(381,101.6,0),('RV'+str(16+i),1):(88.9,190.5,0),
      ('D'+str(6+i),1):(88.9,228.6,90),(r(2),1):(127,190.5,90),(r(3),1):(127,147.32,90),
      (r(4),1):(160.02,215.9,0),(r(5),1):(193.04,215.9,0),('Q'+str(16+i),1):(190.5,190.5,0),
      ('J'+str(30+i),1):(50.8,147.32,0)}
    q=Scene(sheet,m,blocks,positions);op=(3,2,1) if i==1 else (5,6,7)
    for u,x,y in [('U5',50.8,76.2),('U6',279.4,101.6)]:
        a=q.at(u,op[2]);b=q.at(u,op[1]);floor=y+40.64
        q.connect([(u,op[2]),(u,op[1])],[(x+20.32,a[1]),(x+20.32,floor),(x-17.78,floor),(x-17.78,b[1])])
    q.link(('U5',op[2]),(r(0),1))
    a=q.at(r(0),2);b=q.at(ref,3);q.connect([(r(0),2),(ref,3)],[(213.36,a[1]),(213.36,b[1])])
    q.link((ref,4),('U6',op[0]));q.link((ref,4),('C'+str(i),1))
    q.link(('U6',op[2]),(r(1),1))
    pot='RV'+str(16+i);d='D'+str(6+i);t='Q'+str(16+i)
    q.link((pot,2),(r(2),1));q.link((pot,3),(d,2));q.link((r(2),2),(t,1))
    a=q.at(ref,2);b=q.at(t,3);q.connect([(ref,2),(t,3)],[(175.26,a[1]),(175.26,172.72),(b[0],172.72)])
    q.link((t,2),(r(5),1));q.link((r(2),2),(r(4),1))
    q.link((r(3),2),(r(2),2))
    q.finish();sheet.note('Clockwise SLEW lowers LED drive and increases the time constant. Positive CV reduces slew.',25,258,1.1)

def draw(sheet,m,blocks,group):
    if m.slug=='beat-freqs' and group=='Edge pulses and up-down counter':beat(sheet,m,blocks);return True
    if m.slug=='divide-and-conquer' and group in ('Divide by three','Divide by five','Divide by seven'):
        odd(sheet,m,blocks,{'Divide by three':3,'Divide by five':5,'Divide by seven':7}[group]);return True
    if m.slug=='bindubba' and group.startswith('Vactrol slew '):slew(sheet,m,blocks,int(group[-1]));return True
    return False
