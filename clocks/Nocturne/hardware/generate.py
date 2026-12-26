"""Generate N1 schematics, BOM and nominal centres. See README for the bus contract."""
import csv
from drawing import Page,save,exports,root
from geometry_n import names,jacks,leds
G,H,L='GND','V5','V3'
I,O,PI='input','output','power_in'
a=[1,3,5,9,11,13]
b=[2,4,6,8,10,12]
def hexgate(p,i,x,y,ins,outs,v):
    p.block('U'+str(i),'hex',x,y,
        [(n,str(k+1)+'A',ins[k],I) for k,n in enumerate(a)]+[None,(14,'VCC',v,PI)],
        [(n,str(k+1)+'Y',outs[k],O) for k,n in enumerate(b)]+[None,(7,'GND',G,PI)],w=21,step=5)
def jack(p,i,x,y,signal):
    p.block(f'J{i+2}','jack',x,y,[('T','TIP',signal),('TN','NORM',None)],[('S','SLEEVE',G)],w=17,step=4)
def clamp(p,i,x,y,n):
    p.block(f'D{i}','clamp',x,y,[(3,'K1/A2',n)],[(2,'K2',L),(1,'A1',G)],w=15,step=4)
def resistor(p,i,x,y,v,start,end):
    return p.inline('R'+str(i),v,x,y,start,end)
def net(prefix):return [prefix+str(k) for k in range(6)]
p=Page('Nocturne','01    Tapage interface and power')
bus={int(pin):name for _,pin,name,_ in list(csv.reader(open(root/'EXP-26.csv')))[1:]}
for pin in (5,14):bus[pin]=None
p.text(13,25,'01A    EXP-26    /    J1 TO TAPAGE J2    /    STRAIGHT IDC',1.55)
sides=[[],[]]
for n,sig in bus.items():
    role='power_out' if n==1 else O if sig and sig.startswith('X') else 'passive'
    sides[(n-1)%2].append((n,str(n),sig,role))
p.block('J1','idc',40,40,*sides,w=21,step=5)
for i,s in enumerate(['1 = GND stripe. Power off before mating.','X0-X5 are simultaneous with the ten main outputs.',
 'IO0-5 return six positive logic gates.','ADC0-2 return three filtered control voltages.',
 'Pins 5 and 14 are redundant ground returns on Tapage.',
 'Leave both open here so a reversed cable does not',
 'short either supply directly to a ground return.',
 'A reversed or offset cable can still damage signal pins.',
 'Use one keyed, straight ribbon up to 100 mm.']):
    p.text(92,43+i*7,s,1.14)
p.text(192,25,'01B    LOCAL SUPPLIES    /    NO RACK HEADER',1.55)
for i,(rail,orig) in enumerate([(H,'+5V'),(L,'+3V3')]):
    y=42+36*i
    p.inline('D'+str(i+1),'D',212,y,orig,rail)
    p.inline('C'+str(i+1),'1u',252,y,rail,G)
    resistor(p,i+1,289,y,'2k2',rail,G)
    p.text(196,y+12,'Tapage budget    '+('50 mA at +5 V' if i==0 else '25 mA at +3V3'),1.13)
p.rule(12,115,317,115)
p.text(13,125,'01C    LOCAL BYPASS    /    ONE AT EACH SUPPLY PIN',1.55)
for i,v in enumerate([L,H,H,L]):
    x=33+42*i
    p.inline('C'+str(3+i),'100n',x,143,v,G)
    p.text(x-7,153,f'U{i+1}.'+('4' if i==3 else '14'),1.1)
p.text(197,125,'01D    REAR TEST PADS',1.55)
for i,v in enumerate([G,H,L,'IO0','ADC0','X0']):
    p.tp(f'TP{i+1}',222+35*(i%3),141+(i//3)*13,v)
p.text(14,180,'N1    /    8 HP    /    6 DIGITAL INPUTS    /    3 CV INPUTS    /    6 INDEPENDENT CLOCK OUTPUTS',1.4)
p.text(14,191,'Single PCB. Fit all SMD parts and J1 on the rear. Fit the fifteen jacks and six yellow LEDs toward the player.',1.2)
d=Page('Nocturne','02    Gate and trigger inputs','Inputs')
d.text(13,25,'02A    PATCH INPUTS    /    BASE CURRENT LIMIT AND CLAMPS',1.5)
d.text(214,25,'02B    SCHMITT CLEANUP    /    ACTIVE HIGH',1.5)
for i in range(6):
    y=39+i*30
    d.text(13,y,f'{i}   {names[i]}',1.35)
    tip,base,col=f'IN{i}',f'B{i}',f'N{i}'
    jack(d,i,43,y,tip)
    _,r=resistor(d,10+i,87,y,'27k',tip,base)
    d.block(f'Q{i+1}','Q',118,y,[(1,'B',base)],[(3,'C',col),(2,'E',G)],w=14,step=4)
    d.join(r,(f'Q{i+1}','1'),tap=104)
    resistor(d,16+i,87,y+12,'27k',base,G)
    clamp(d,3+i,118,y+13,base)
    resistor(d,22+i,171,y,'10k',L,col)
    resistor(d,28+i,280,y+4,'1k',f'P{i}',f'IO{i}')
hexgate(d,1,232,40,net('N'),net('P'),L)
for i,s in enumerate(['Q1-Q6 invert once. U1 restores positive logic.','Low or floating jack gives a low GPIO.','R28-R33 isolate accidental pin contention.','Configure GP0 to GP5 as inputs without pulls.','CLK and TAP use rising edges. RUN is a gate.','RESET rewinds the common transport.']):
    d.text(204,107+13*i,s,1.12)
c=Page('Nocturne','03    Tempo, length and ramp CV','Control')
c.text(13,25,'03A    UNIPOLAR 0 TO 10 V    /    PASSIVE ATTENUATION AND CLAMPING',1.55)
for i in range(3):
    y=44+47*i
    c.text(13,y,names[6+i],1.3)
    jack(c,i+6,47,y,f'CV{i}')
    _,r=resistor(c,40+i,92,y,'100k',f'CV{i}',f'S{i}')
    k,_=resistor(c,43+i,142,y,'27k',f'S{i}',G)
    c.join(r,k,tap=116)
    c.inline(f'C{7+i}','10n',92,y+16,f'S{i}',G)
    clamp(c,9+i,138,y+16,f'S{i}')
    resistor(c,46+i,286,y,'100R',f'F{i}',f'ADC{i}')
c.text(186,25,'03B    TLV9004    /    FOUR UNITY FOLLOWERS',1.55)
left=[];right=[]
for i,(pos,neg,out) in enumerate([(3,2,1),(5,6,7),(10,9,8),(12,13,14)]):
    src=f'S{i}' if i<3 else G
    left.extend([(pos,f'{i+1}+',src,I),None,None])
    right.extend([(out,f'OUT{i+1}',f'F{i}',O),(neg,f'{i+1}-',f'F{i}',I),None])
left.append((4,'V+',L,PI));right.append((11,'V-',G,PI))
c.block('U4','quad',212,50,left,right,w=23,step=7)
for i in range(4):
    y=50+21*i
    c.join(('U4',str([1,7,8,14][i])),('U4',str([2,6,9,13][i])),via=[(245,y),(245,y+7)])
    if i<3:c.label(f'F{i}',245,y)
c.text(14,182,'27 / 127 nominal gain. At 10 V, expect about 2.126 V on ADCn. Negative CV clips near zero. Input low-pass time constant 213 us.',1.2)
c.text(14,192,'The spare channel follows ground. R46-R48 isolate the cable. Tapage adds 1 k in series at each ADC pin. Calibrate at the assembled pair.',1.2)
o=Page('Nocturne','04    Six synchronous clocks','Outputs')
o.text(13,25,'04A    CLOCK INPUTS    /    LOCAL IDLE LOW',1.55)
o.text(153,25,'04B    OUTPUT PAIRS    /    2 k TOTAL PER JACK',1.55)
hexgate(o,2,40,42,net('X'),net('INV'),H)
hexgate(o,3,108,42,net('INV'),net('DRV'),H)
for i in range(6):
    y=40+27*i
    resistor(o,50+i,34,103+i*15,'100k',f'X{i}',G)
    _,a1=resistor(o,56+i,92,103+i*15,'2k2',H,f'LA{i}')
    a2,_=o.inline(f'D{21+i}','led',120,103+i*15,f'LA{i}',f'INV{i}')
    o.join(a1,a2)
    _,k=resistor(o,62+2*i,182,y,'tip',f'DRV{i}',f'MID{i}')
    h,_=resistor(o,63+2*i,217,y,'tip',f'MID{i}',f'OUT{i}')
    o.join(k,h)
    jack(o,i+9,264,y,f'OUT{i}')
    o.text(304,y,names[9+i],2.2)
o.text(13,204,'U2 sinks the lamp current. U3 restores the original polarity and drives only the jack load. Both use the protected 5 V rail.',1.2)
save([p,d,c,o])
exports()
with open(root/'Centres.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['Ref','Function','X mm','Y mm','Panel drill mm'])
    for (r,xy),n in zip(jacks.items(),names):w.writerow([r,n,*xy,6.4])
    for (r,xy),n in zip(leds.items(),names[9:]):w.writerow([r,n+' LED',*xy,3.3])
