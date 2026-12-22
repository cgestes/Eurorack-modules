"""Generate the B:MIX, B:SEND and B:CV KiCad projects in a new directory.

Circuits only. Values live in values.py and the drawing engine in schematic.py.
"""
from pathlib import Path
import json
import sys
import values as v
from schematic import Board, DB, F, G, M, Page, V

PAIRS=[i+s for i in '123456' for s in 'LR']
BUF='OPA1679'
CTL='TLV9064'
R1206='Resistor_SMD:R_1206_3216Metric'
C1206='Capacitor_SMD:C_1206_3216Metric'
C1210='Capacitor_SMD:C_1210_3225Metric'

def note(p,x,y,title,*lines):
 p.heading(x,y,title)
 for i,t in enumerate(lines):p.txt(x,y+5+i*4,t,1.05)

def jack(p,x,y,key,val,tip,tn):
 p.b.mechanic[key]=p.obj('Jack',x,y,val)
 p.right(x+8,y-4,tip);p.right(x+8,y,tn);p.right(x+8,y+4,G)

def chip_power(p,x,y,chip,pitch=12):
 """Supply pins and 100 nF per rail for one chip."""
 k=chip['kind'];count=len(DB[k]['units'])
 assert chip['used']==count-1,chip
 single=k in ('TLV9064','74HC14','LM2903B')
 rails=[F] if single else [V,M]
 p.obj(k,x,y,ref=chip['ref'],u=count,rp=(0,-8),vp=(0,-6.4))
 p.left(x-7,y-3,rails[0]);p.left(x-7,y+3,G if single else M)
 if k=='SSI2164':
  p.right(x+7,y-3,G,2);p.nc(x+7,y+3)
 for e,s in enumerate(rails):
  X=x+(19 if k=='SSI2164' else 14)+pitch*e
  p.C(X,y,v.C_BYP,True,rp=(2,-1),vp=(2,1))
  p.wire((X,y-4),(X,y-6));p.label(X,y-6,s)
  p.wire((X,y+4),(X,y+6));p.label(X,y+6,G)

def tile_power(p,*places,pitch=12):
 """chip_power for every chip that lives entirely on this sheet."""
 chips=[c for c in p.b.packages if c['tile']==p.tile]
 assert len(chips)==len(places)
 for c,(x,y) in zip(chips,places):chip_power(p,x,y,c,pitch)

def led(p,x,y,signals,key,colours,r_in,at,attack=None,peak=None,name='LVL',env=None):
 """Peak detector and LED driver. (x,y) is the first signal, at is the op-amp centre.

 r_in isolates the audio from each diode. With a peak tap, attack sets the envelope after it.
 env names the envelope when it crosses to the control board.
 The emitter resistor sets the LED current, so the LEDs need no resistor of their own."""
 for j,s in enumerate(signals):
  h=y+7*j
  p.left(x,h,s);p.R(x+4,h,r_in);p.wire((x+8,h),(x+9,h))
  if j%2:continue
  p.obj('PairK',x+13,h,v.D_COMK);p.wire((x+17,h),(x+20,h))
  if j:p.wire((x+20,h-14),(x+20,h))
 n=x+24
 if attack:
  p.wire((x+20,y),(x+20,y-5));p.label(x+20,y-5,peak)
  p.R(x+28,y,attack);p.wire((x+20,y),(x+24,y));n=x+36;p.wire((x+32,y),(n,y))
 else:p.wire((x+20,y),(n,y))
 if env:p.wire((x+20,y),(x+20,y-5));p.label(x+20,y-5,env)
 p.shunt(n,y,'C',v.C_MET);p.wire((n,y),(n+14,y))
 p.R(n+18,y,v.R_DIVT);p.wire((n+22,y),(n+29,y));p.shunt(n+26,y,'R',v.R_DIVB);p.label(n+29,y,name)
 X,Y=at
 p.unit(CTL,X,Y,common=True);p.left(X-8,Y+3,name)
 p.R(X+15,Y,v.R_BASE);p.wire((X+8,Y),(X+11,Y));p.wire((X+19,Y),(X+23,Y))
 p.obj('MMBT3904',X+28,Y)
 p.wire((X-8,Y-3),(X-11,Y-3),(X-11,Y-11),(X+21,Y-11),(X+21,Y+9),(X+30,Y+9),(X+30,Y+6))
 p.R(X+30,Y+15,v.R_EMIT,True);p.wire((X+30,Y+9),(X+30,Y+11));p.right(X+30,Y+19,G)
 p.wire((X+30,Y+9),(X+40,Y+9));p.R(X+44,Y+9,v.R_DARK);p.right(X+48,Y+9,F)
 lamps=[]
 for j,(colour,net) in enumerate(colours):
  h=Y-13-9*j
  p.left(X+42,h,net);lamps.append(p.obj('Lamp',X+46,h,colour));p.wire((X+50,h),(X+54,h),(X+54,Y-6))
 p.wire((X+54,Y-6),(X+30,Y-6))
 p.b.mechanic[key]=' '.join(lamps)

# B:MIX

def cell(p,x,y,ctrl):
 """SSI2164 cell and its current-to-voltage op-amp. (x,y) is the signal input pin."""
 p.unit('SSI2164',x+8,y+3,common=True)
 p.R(x-16,y,v.R_VCA);p.wire((x-12,y),(x,y))
 p.R(x-10,y+7,v.R_SNUB,True,rp=(-6,-1),vp=(-6,1))
 p.C(x-10,y+17,v.C_SNUB,True,rp=(-6,-1),vp=(-6,1))
 p.wire((x-10,y),(x-10,y+3));p.wire((x-10,y+11),(x-10,y+13));p.left(x-10,y+21,G)
 p.left(x,y+6,ctrl)
 xo=x+44;yo=y+6
 p.unit(BUF,xo,yo);p.feedback(xo,yo,v.R_VCA,v.C_IV)
 p.wire((x+16,y+3),(xo-13,y+3));p.left(xo-8,yo+3,G)
 return xo+12,yo

def channel(b,i):
 p=Page(b,'Channel_'+i,'Stereo channel    /    Input buffer, VCA, level, mute and meter','One sheet, six copies. L normals to R. The level knob, the mute ramp and B:CV add up as decibels of attenuation.',file='Channel',tile=int(i),left=('CV',))
 p.heading(15,30,'01     AC input and inverting buffer');p.heading(112,30,'02     SSI2164 Class AB VCA')
 for j,s in enumerate('LR'):
  y=55+42*j;t=i+s
  b.mechanic['in'+t]=p.obj('Jack',21,y+4,'IN '+s)
  p.right(29,y+4,G if not j else 'MONO');p.right(29,y+8,G)
  p.wire((29,y),(38,y))
  if not j:p.label(30,y,'MONO')
  p.R(42,y,v.R_RF);p.wire((46,y),(54,y))
  p.shunt(50,y,'C',v.C_RF,dist=7)
  p.wire((50,y),(50,y-5));p.label(50,y-5,f'>RF_{s}=RF{t}')
  p.C(58,y,v.C_AC,fp=C1206);p.wire((62,y),(64,y))
  p.invert(91,y+3,v.R_IN,v.R_IN,cf=v.C_IN)
  p.wire((103,y+3),(118,y+3));p.label(105,y+3,'N_'+s)
  o,h=cell(p,138,y+3,f'>VC_{s}=VC{t}');p.right(o,h,f'>POST_{s}=POST{t}')

 p.heading(224,30,'03     Input meter, before level and mute')
 led(p,236,40,['N_L','N_R'],'sig'+i,[('GREEN','LIVE'),('RED',f'>MUTE=MUTE{i}')],v.R_MIN,(246,82),env=f'>PEAK=PEAK{i}')
 p.line(14,122,315,122)

 p.heading(15,128,'04     ON / OFF / (TEMP) switch and level knob')
 # The debounce capacitor presets the logic. The analog ramp must still charge.
 b.mechanic['mode'+i]=p.obj('SP3',35,144,'ON-OFF-(ON)')
 p.right(41,141,G);p.right(41,147,G)
 p.wire((29,144),(21,144),(21,158),(28,158))
 p.R(21,135,v.R_PULL,True);p.wire((21,139),(21,144));p.left(21,131,F)
 p.R(32,158,v.R_DEB);p.wire((36,158),(54,158));p.shunt(42,158,'C',v.C_DEB,end=F,dist=7)
 p.unit('74HC14',60,158,common=True);p.unit('74HC14',84,158,common=True)
 p.wire((66,158),(78,158));p.wire((71,158),(71,151));p.label(71,151,'LIVE')
 p.right(90,158,f'>MUTE=MUTE{i}')
 b.mechanic['vol'+i]=p.obj('Pot',27,188,v.POT_LEVEL)
 p.left(27,182,G);p.left(27,194,F)
 p.wire((34,188),(48,188));p.shunt(41,188,'R',v.R_TAPER,dist=7)
 p.wire((48,188),(48,182));p.label(48,182,f'>KNOB=KNOB{i}')
 p.R(52,188,v.R_LVL);p.wire((56,188),(74,188));p.shunt(62,188,'C',v.C_LVL,dist=7)
 p.follow(82,185,CTL,dest='V_LVL')

 p.heading(115,128,'05     Click-free mute ramp and B:CV input')
 p.R(144,154,v.R_CLOSE);p.left(132,154,f'>MUTE=MUTE{i}');p.wire((132,154),(140,154));p.wire((148,154),(176,154))
 # Half of a pair, so that every Schottky diode comes from one family.
 p.wire((134,154),(134,144),(135,144));p.obj('PairKL',139,144,v.D_COMK);p.nc(143,137);p.wire((143,144),(147,144))
 p.R(151,144,v.R_OPEN);p.wire((155,144),(160,144),(160,154))
 p.shunt(162,154,'C',v.C_SLEW,dist=6)
 p.follow(184,151,CTL,dest='V_MUTE')
 for j,s in enumerate('LR'):
  yd=178+j*20
  p.left(128,yd,f'<CV_{s}=CV{i}{s}');p.wire((128,yd),(142,yd));p.shunt(134,yd,'R',v.R_CVPD,dist=6)
  p.R(146,yd,v.R_CVF);p.wire((150,yd),(168,yd));p.shunt(158,yd,'C',v.C_CVF,dist=6)
  p.label(168,yd,'FCV_'+s)

 p.heading(222,128,'06     Gain control sum')
 for j,s in enumerate('LR'):
  ys=147+j*35
  for h,net in [(-2,'FCV_'+s),(6,'V_LVL'),(14,'V_MUTE')]:
   p.R(237,ys+h,v.R_LEG);p.left(233,ys+h,net);p.wire((241,ys+h),(245,ys+h),(245,ys+6))
  p.wire((245,ys+6),(279,ys+6))
  p.unit(CTL,287,ys+3);p.feedback(287,ys+3,v.R_SUMG,v.C_SUMG)
  p.R(266,ys,v.R_SUMG);p.left(262,ys,G);p.wire((270,ys),(274,ys))
  p.right(299,ys+3,f'>VC_{s}=VC{i}{s}')
 p.txt(16,214,'Use 0.1% resistors in the 68k, 20k and gain-sum positions. They set the left/right match.',.95)
 tile_power(p,(241,112),(290,112),pitch=9)

def summer(b,c):
 """One stereo bus. Used for the B:MIX main bus and, as a shared sheet, for the three B:SEND banks."""
 mix=c=='M'
 r,cf=(v.R_MAIN,v.C_MAIN) if mix else (v.R_SEND,v.C_SEND)
 def io(way,inner,outer):return '@'+outer if mix else f'{way}{inner}={outer}'
 if mix:p=Page(b,'Main_sum','Main bus    /    Local sum, link from the row above, outputs','The second op-amp adds UP minus UP_REF, so ground noise between rows cancels without a separate receiver.')
 else:p=Page(b,'Bank_'+c,'Send bus    /    Local sum, link from the row above, outputs','One sheet, three copies. The second op-amp adds UP minus UP_REF, so ground noise between rows cancels without a separate receiver.',file='Bank',tile=4+'ABC'.index(c),left=('S',))
 for j,s in enumerate('LR'):
  x=154*j;t=c+s;bus='@BUS_'+s if mix else 'BUS_'+s;neg='NEG_'+s
  p.heading(x+16,31,'LEFT' if not j else 'RIGHT')
  for i in range(6):
   y=48+i*8
   p.left(x+36,y,io('<',f'S{i+1}{s}',f'POST{i+1}{s}' if mix else f'S{i+1}{t}'))
   p.R(x+40,y,r);p.wire((x+44,y),(x+62,y))
  p.wire((x+62,48),(x+62,88))
  p.unit(BUF,x+75,71);p.feedback(x+75,71,r,cf)
  p.wire((x+67,74),(x+65,74),(x+65,80));p.label(x+65,80,G)
  p.wire((x+87,71),(x+103,71));p.label(x+90,71,neg)
  p.unit(BUF,x+128,74);p.feedback(x+128,74,v.R_BUS,v.C_BUS)
  p.R(x+107,71,v.R_BUS);p.wire((x+111,71),(x+115,71))
  p.R(x+107,64,v.R_BUS);p.left(x+103,64,'@UP_REF',3);p.wire((x+111,64),(x+115,64),(x+115,71))
  p.R(x+107,77,v.R_UP);p.left(x+103,77,io('<','UP_'+s,'UP'+t),3);p.wire((x+111,77),(x+120,77))
  p.shunt(x+115,77,'R',v.R_UPG)
  p.right(x+140,74,bus)
  p.R(x+44,108,v.R_LINK);p.left(x+40,108,bus);p.right(x+48,108,io('>','DN_'+s,'DN'+t))
  p.R(x+86,108,v.R_OUT,fp=R1206);p.left(x+82,108,bus);out=('@' if mix else '')+'OUT_'+s;p.right(x+90,108,out)
  jack(p,x+122,112,('main'+s if mix else 'out'+t),'OUT '+s,out,None)
 p.line(14,124,315,124)
 if mix:
  for j,s in enumerate('LR'):
   p.heading(154*j+16,130,'METER   '+s)
   led(p,154*j+30,142,['NEG_'+s,'@BUS_'+s],'meter'+s,[('GREEN','@OK_'+s)],v.R_MOUT,(154*j+94,172),v.R_MATT,'@PK_'+s,'LVL_'+s)
 else:
  p.heading(16,130,'METER')
  led(p,30,142,['NEG_L','BUS_L','NEG_R','BUS_R'],'meter'+c,[('GREEN',f'<OK=OK_{c}')],v.R_MOUT,(94,172),v.R_MATT,f'>PK=PK_{c}')
  note(p,176,130,'Notes','One window per stereo bus. The louder side sets it.','On a lower row, BUS includes the row above. NEG shows this row only.')
  tile_power(p,(196,165))
 p.txt(16,204,'Use 0.1% resistors in the sum and in both 10k legs of the second op-amp.',.95)

def headphones(b):
 p=Page(b,'Headphones','Headphones    /    Volume, buffer and output','Passive volume control, OPA1688 follower and 22 ohm output resistors.')
 for j,s in enumerate('LR'):
  y=58+j*46
  p.C(34,y-6,v.C_AC,fp=C1206)
  p.left(30,y-6,'@BUS_'+s);p.wire((38,y-6),(54,y-6))
  p.R(58,y-6,v.R_PH);p.wire((62,y-6),(84,y-6));p.label(70,y-6,'@HPT_'+s)
  ref=p.obj('Dual',84,y,v.POT_AUDIO,ref=b.mechanic.get('phones'),u=j+1);b.mechanic['phones']=ref
  p.left(84,y+6,G)
  p.wire((91,y),(136,y));p.shunt(106,y,'R',v.R_PHW,dist=8)
  p.follow(144,y-3,'OPA1688')
  p.wire((155,y-3),(170,y-3));p.R(174,y-3,v.R_PHO,fp=R1206);p.right(178,y-3,'@PH_'+s)
 b.mechanic['hpjack']=p.obj('TRS',268,80,'TRS 3.5')
 for j,s in enumerate(['@PH_L','@PH_R',G]):p.left(260,76+4*j,s)
 note(p,16,144,'Before use','No relay and no limiter. Unplug the headphones before switching the rack on or off.',f'{v.R_PH} per side reduces drive. Check stereo heating at full volume with sustained signals.','Test on 32 ohm and 250 ohm dummy loads before wearing headphones.')

def indicators(b):
 p=Page(b,'Overload','Peak warning    /    Bus overload detector','A bus peak near 9.9 V turns the green window off and the red one on for a moment.')
 p.heading(16,32,'01     Common threshold')
 p.R(47,45,v.R_TRIPT);p.left(43,45,F);p.wire((51,45),(83,45));p.label(83,45,'TRIP')
 p.shunt(58,45,'R',v.R_TRIPB);p.shunt(70,45,'C',v.C_TRIP)
 note(p,105,38,'Trigger and hold','The open collector discharges the hold capacitor. The Schmitt input sets the release.','The warning is advisory. It does not measure distortion or limit the signal.')
 keys='LR' if b.name=='B-MIX' else 'ABC'
 for j,s in enumerate(keys):
  y=84+41*j
  p.heading(15,y-13,'OUTPUT   '+s)
  p.R(42,y-3,v.R_DIVT);p.left(38,y-3,'@PK_'+s)
  p.wire((46,y-3),(82,y-3));p.shunt(56,y-3,'R',v.R_DIVB)
  p.unit('LM2903B',90,y);p.left(82,y+3,'TRIP')
  p.R(112,y,v.R_DIS);p.wire((98,y),(108,y));p.wire((116,y),(152,y))
  p.R(126,y-8,v.R_HOLD,True);p.left(126,y-12,F);p.wire((126,y-4),(126,y))
  p.shunt(137,y,'C',v.C_HOLD)
  p.unit('74HC14',158,y);p.unit('74HC14',200,y);p.wire((164,y),(194,y))
  p.right(206,y,'@OK_'+s)
  p.wire((180,y),(180,y+11),(218,y+11));p.R(222,y+11,v.R_RED)
  p.wire((226,y+11),(240,y+11))
  red=p.obj('Lamp',244,y+11,'RED');p.right(248,y+11,G)
  b.mechanic['meter'+s]+=' '+red
  p.txt(260,y,'Green = bus level');p.txt(260,y+6,'Red = recent peak')
 if len(keys)==2:
  for x in (74,127):
   p.unit('74HC14',x,180);p.left(x-6,180,G);p.nc(x+6,180)
  p.txt(54,193,'Spare logic inputs held low.')
 else:
  p.unit('LM2903B',88,209);p.left(80,206,G);p.left(80,212,'TRIP');p.nc(96,209)
  p.follow(150,209,CTL,src='TRIP')
  p.txt(175,206,'Spare comparator and op-amp, parked on TRIP.')

# B:SEND

def sends(b,start):
 p=Page(b,f'Sends_{start}_{start+1}','Two stereo rows    /    Buffers and three stereo sends','One sheet, three copies. Each row is buffered, passed on, and tapped by its three send knobs.',file='Sends',tile=(start+1)//2,left=('IN','THRU'))
 for l in range(2):
  i=str(start+l);k=str(l+1)
  p.heading(15,31+l*86,'ROW   '+k)
  if l:p.line(14,111,315,111)
  for j,s in enumerate('LR'):
   y=48+l*86+j*35;t=i+s
   p.follow(52,y,BUF)
   p.left(28,y+3,f'<IN_{k}{s}=IN{t}',3);p.wire((36,y+3),(44,y+3));p.shunt(40,y+3,'R',v.R_ROWPD)
   p.R(74,y,v.R_LINK)
   p.wire((63,y),(70,y));p.right(78,y,f'>THRU_{k}{s}=THRU{t}')
   p.wire((66,y),(66,y+10));p.label(66,y+10,f'TAP_{k}{s}')
   for a,c in enumerate('ABC'):
    x=118+a*56;key='aux'+i+c
    if not j:p.heading(x-12,31+l*86,'BUS '+c)
    ref=p.obj('Dual',x,y,v.POT_AUDIO,ref=b.mechanic.get(key),u=j+1);b.mechanic[key]=ref
    p.left(x,y-6,f'TAP_{k}{s}');p.left(x,y+6,G)
    p.right(x+7,y,f'>S{k}_{c}{s}=S{i}{c}{s}',8)
 # Append receiver resistors so the original pulldown and THRU designators stay stable.
 for y in (51,86,137,172):p.R(32,y,v.R_ROW_IN)
 tile_power(p,(284,64),pitch=9)

# B:CV

def network(p,x,y,name,plus,minus,feedback,out,cmd=None):
 """Op-amp with resistor inputs. Inputs written (net, r, True) come in twos, with a diode that conducts only when net is low."""
 p.heading(x-57,y-32,name)
 p.unit(CTL,x,y);p.feedback(x,y,feedback,v.C_CTL)
 for a,inputs in enumerate([minus,plus]):
  s=2*a-1
  if isinstance(inputs,str):
   p.left(x-8,y+3*s,inputs)
   continue
  for j,(net,r,*knee) in enumerate(inputs):
   h=y+s*(3+j*7);X=x-46
   p.R(X,h,r);p.left(X-4,h,net)
   if knee:
    p.wire((X+4,h),(X+6,h))
    if j%2:continue
    p.obj('PairA',X+10,h,v.D_COMA);p.wire((X+14,h),(x-25,h))
   else:p.wire((X+4,h),(x-25,h))
   if j:p.wire((x-25,h),(x-25,y+s*3))
  p.wire((x-25,y+s*3),(x-(8 if a else 13),y+s*3))
 if not cmd:p.right(x+12,y,out)
 else:
  p.R(x+20,y,v.R_LINK);p.wire((x+12,y),(x+16,y));p.right(x+24,y,cmd)

def control(b,i):
 p=Page(b,'Control_'+i,'Balance and VCA control    /    One TLV9064 per channel','One sheet, six copies. The output is an attenuation command: 0 V is unity, +5 V is off.',file='Control',tile=int(i))
 p.heading(15,31,'01     Balance knob and CV jacks')
 b.mechanic['bal'+i]=p.obj('Pot',31,48,v.POT_BAL)
 p.left(31,42,F);p.left(31,54,G);p.right(38,48,'K')
 jack(p,72,47,'bcv'+i,'BAL','BAL',G)
 jack(p,112,47,'vca'+i,'VCA','VCA','NORM')
 p.R(121,59,v.R_NORM);p.left(117,59,F);p.right(125,59,'NORM')
 # Holds VC between 0 and +5 V, so a hot envelope cannot cancel the balance and a bipolar LFO just closes the VCA.
 p.R(148,43,v.R_CLAMP);p.left(144,43,'VCA');p.wire((152,43),(172,43));p.label(172,43,'VC')
 p.wire((162,43),(162,46));p.obj('Clamp',162,50,v.D_CLAMP);p.left(156,50,G,2);p.right(168,50,F,2)
 note(p,190,35,'Law','GL = 10 - 2K - BAL and GR = 2K + BAL, both limited to 0 to +5 V. +5 V is full level.','Each command adds 2 dB per volt below +5 V on VCA and on GL or GR.','Below about 0.7 V the diode legs take over and close the VCA.','VCA: 0 to +5 V, unplugged = +5 V, safe to +/-12 V. BAL: -5 to +5 V, unplugged = centre.')
 p.line(14,66,315,66)
 network(p,92,106,'02     Left gain (GL)','@VMID',[('K',v.R_K),('BAL',v.R_BAL)],v.R_PANF,'GL')
 network(p,212,106,'03     Right gain (GR)',[('K',v.R_K),('BAL',v.R_BAL)],[(G,v.R_K)],v.R_PANF,'GR')
 for x,s,n in [(92,'L','04'),(212,'R','05')]:
  g='G'+s
  network(p,x,168,f'{n}     Command {s}','@VKNEE',[('VC',v.R_SLOPE),(g,v.R_SLOPE),('VC',v.R_KNEEV,True),(g,v.R_KNEEG,True)],v.R_CMD,'D'+s,f'>CV_{s}=CV{i}{s}')
 p.txt(16,204,'Use 0.1% resistors in the gain stages and 1% or better for the 1M legs.',.95)
 tile_power(p,(286,106))

# Common sheets

def header(p,x,y,tag,signals):
 rows=len(signals);r=p.obj('IDC'+str(rows),x,y,tag)
 nets=[]
 for i,sig in enumerate(signals):
  h=y-2*(rows-1)+4*i
  p.left(x-6,h,sig);p.right(x+6,h,G);nets.extend([sig,G])
 p.b.jacks.append((r,tag,nets))

def divider(p,x,y,top,bottom,net,trim=None):
 p.R(x,y,top,True);p.R(x,y+20,bottom,True)
 p.left(x,y-4,F);p.left(x,y+24,G);p.wire((x,y+4),(x,y+16));p.wire((x,y+10),(x+36,y+10))
 if trim:p.shunt(x+12,y+10,'R',trim)
 p.shunt(x+24,y+10,'C',v.C_REF);p.label(x+36,y+10,net)

def ref_tie(p,x,y):
 p.R(x,y,v.R_REFPD,True);p.left(x,y-4,'@UP_REF');p.left(x,y+4,G)
 p.txt(x-14,y+10,'Holds UP_REF when no cable is fitted',.95)

def links(b):
 mix=b.name=='B-MIX';cv=b.name=='B-CV'
 p=Page(b,'Harness','Rear links    /    Keyed cables between modules','Use short pin-for-pin cables with pin 1 marked. Even pins return to ground.')
 if mix:
  header(p,41,73,'CV IN',['@CV'+t for t in PAIRS]+[G])
  header(p,115,73,'ROW OUT',['@THRU'+t for t in PAIRS])
  for j,t in enumerate(PAIRS):
   x=186+(j//6)*70;y=51+j%6*10
   p.R(x,y,v.R_LINK);p.left(x-4,y,'@POST'+t);p.right(x+4,y,'@THRU'+t)
  header(p,41,146,'MAIN UP',['@UPML','@UPMR','@UP_REF'])
  header(p,115,146,'MAIN DOWN',['@DNML','@DNMR',G])
  ref_tie(p,78,146)
  note(p,165,128,'Links','ROW OUT feeds the first B:SEND of this row. It carries the channels after level, balance and mute.','MAIN UP pin 5 senses the ground of the mixer above. MAIN DOWN pin 5 is this ground.','CV IN is for one B:CV. Leave it open to use the mixer alone.')
 elif cv:
  header(p,46,74,'CV OUT',['@CV'+t for t in PAIRS]+[G])
  note(p,89,43,'Commands','Connect CV OUT to CV IN of the B:MIX beside it. One controller serves six channels.','Both modules must share the same case supply.')
  p.heading(89,72,'References')
  divider(p,110,88,v.R_MIDT,v.R_MIDB,'@VMID')
  divider(p,206,88,v.R_KNT,v.R_KNB,'@VKNEE',v.R_KNTRIM)
  note(p,89,136,'Loading','Both dividers drive op-amp inputs only, so they need no buffer.','The 1M trims VKNEE slightly low. The commands then rest firmly at 0 V at full level.')
 else:
  header(p,41,73,'ROW IN',['@IN'+t for t in PAIRS])
  header(p,115,73,'ROW OUT',['@THRU'+t for t in PAIRS])
  header(p,41,149,'SUM UP',['@UP'+c+a for c in 'ABC' for a in 'LR']+['@UP_REF'])
  header(p,115,149,'SUM DOWN',['@DN'+c+a for c in 'ABC' for a in 'LR']+[G])
  ref_tie(p,78,149)
  note(p,168,51,'Across the rack','Patch B:MIX ROW OUT to ROW IN. Continue right from each ROW OUT.','One bank adds three stereo destinations. Four banks give sends A to L.')
  note(p,168,130,'Down the rack','Connect SUM DOWN of the tile above to this SUM UP. Keep banks aligned.','SUM UP pin 13 senses the ground of the tile above. SUM DOWN pin 13 is this ground.','An open ROW IN adds silence. UP still reaches the front outputs.')
 p.line(14,179,315,179)
 note(p,16,184,'Cables','Never join two outputs. Power off before changing an internal cable.','Check the height and bend radius of each keyed header during layout.')

def supply(b):
 cv=b.name=='B-CV'
 RAW_P,RAW_N=[('@' if b.name=='B-MIX' else '')+n for n in ('RAW_P','RAW_N')]
 p=Page(b,'Supply','Power entry    /    Polarity protection, filtering and +5 V','Series MOSFETs block reversed power. Ferrites and electrolytics keep supply hash out.')
 p.heading(16,33,'01     Eurorack power and MOSFET protection')
 r=p.obj('IDC5',32,61,'POWER')
 for i,net in enumerate([None if cv else RAW_N,G,G,G,RAW_P]):
  p.left(26,53+i*4,net);p.right(38,53+i*4,net)
 b.jacks.append((r,'POWER',[None if cv else 'RAW_N']*2+[G]*6+['RAW_P']*2))
 for y,q,raw,rail in [(46,'SI2307CDS',RAW_P,V)]+([] if cv else [(84,'SI2304DDS',RAW_N,M)]):
  p.obj(q,64,y);p.left(58,y,raw);p.wire((64,y+5),(64,y+9));p.label(64,y+9,G)
  p.wire((70,y),(76,y));p.passive('FB',80,y,v.FERRITE)
  p.wire((84,y),(146,y));p.label(146,y,rail)
  if rail==V:p.shunt(98,y,'CP',v.C_ELEC,dist=9)
  else:  # + to ground, - to -12 V
   p.wire((98,y),(98,y+5));p.obj('CPVN',98,y+9,v.C_ELEC);p.wire((98,y+13),(98,y+16));p.label(98,y+16,G)
  p.shunt(116,y,'C',v.C_BULK,dist=9,fp=C1210)
  p.shunt(132,y,'C',v.C_BYP,dist=9)
  p.obj('Feed',88,y)
 p.obj('Feed',30,89);p.left(30,89,G)
 p.heading(160,33,'02     Local +5 V')
 p.obj('L78M05',211,52,'L78M05CDT');p.wire((176,52),(202,52));p.label(176,52,V,-1)
 p.wire((220,52),(252,52));p.label(252,52,F);p.right(211,60,G)
 for a,val in [(183,v.C_REG),(195,v.C_BYP),(230,v.C_BYP),(243,v.C_REG)]:p.shunt(a,52,'C',val)
 p.R(274,59,v.R_PRELOAD,True);p.left(274,55,F);p.left(274,63,G)
 p.txt(261,71,'Minimum load')
 note(p,163,85,'Layout','Check the -12 V electrolytic: + to ground, - to -12 V. Give the regulator copper.','Keep LED and headphone returns away from the summing and SSI2164 grounds.' if b.name=='B-MIX' else 'Keep the +5 V loops short.')
 if cv:note(p,16,103,'Single supply','The -12 V pins are open on purpose.')
 assert all(c['used']==len(DB[c['kind']]['units'])-1 for c in b.packages),'every chip section must be used or parked'
 chips=[c for c in b.packages if c['tile'] is None]
 if not chips:return
 p=Page(b,'Bypass','Supply pins and bypass    /    Chips shared between sheets','Place each 100 nF at its rail pin. Chips that belong to one channel or bank have theirs on that sheet.')
 for a,c in enumerate(chips):chip_power(p,31+(a%5)*60,44+(a//5)*30,c)

def stack(b):
 p=Page(b,'Stack','Board stack    /    Control board to main board','Two straight 36-pin rows, pin 1 at the top on both boards. Pins on the control board, sockets on the main board.')
 for n,(tag,nets) in enumerate([('A',v.STACK_A),('C',v.STACK_C)]):
  for m,(side,kind) in enumerate([('CONTROL','StackPin'),('MAIN','StackSocket')]):
   x=38+150*n+66*m
   b.mechanic[f'stack{tag}-{side.lower()}']=p.obj(kind,x,112,f'{side} {tag}')
   for i,net in enumerate(nets):p.left(x-6,42+4*i,'@'+net)
 p.txt(16,196,'Row A runs beside the jacks and carries audio. Row C runs beside the knobs and carries control signals and supplies.',.95)
 p.txt(16,201,'Spare pins are grounded, so each audio signal has a ground beside it. Fit both rows before soldering, so that they line up.',.95)

def test_points(b):
 p=Page(b,'Test_points','Test points    /    Bare pads for a probe','Pads only: no part, no solder paste, not in the parts list. The value is the name of the net.')
 names=v.TEST_POINTS
 for k,(title,first,last) in enumerate([('Supplies',0,6),('Buses and headphones',6,10),('Gain control voltages, channels 1 to 6',10,22)]):
  x=30+100*k;p.heading(x-14,34,f'{k+1:02d}     {title}')
  for j,net in enumerate(names[first:last]):
   y=44+10*j;p.left(x-4,y,'@'+net)
   p.obj('TestPoint',x,y,net,ref=f'TP{first+j+1}',fp='MixerLocal:TestPad_1.0mm' if net in v.SMALL_TEST_POINTS else None)
 note(p,16,176,'Use','RAW_P and RAW_N are ahead of the polarity MOSFETs. BUS is the main bus after the second op-amp.',
  'VC is the SSI2164 gain control voltage: 0 V is unity gain, 33 mV per dB of attenuation. PH is behind the 22 ohm resistors.')

INFO='Open a child sheet in KiCad. Channels, banks and sends are shared sheets: edit one copy and all copies change.'

def index(b,rows,notes):
 """Index sheet: rows of (y, column pitch, box width, pages)."""
 for y,pitch,w,pages in rows:
  for n,c in enumerate(pages):b.root.sheet(c,16+(18 if c.io else 0)+n*pitch,y,w)
 note(b.root,16,190,b.name.replace('-',':')+'    '+v.REV,*notes)

def build(dest):
 dest.mkdir(parents=True,exist_ok=False)
 meta={}
 b=Board('B-MIX','Six-channel stereo mixer    /    10 HP',INFO)
 for i in '123456':channel(b,i)
 summer(b,'M');headphones(b);indicators(b);links(b);supply(b);stack(b);test_points(b)
 q=b.pages[1:]
 index(b,[(34,104,56,q[:3]),(80,104,56,q[3:6]),(126,155,130,q[6:8]),(142,155,130,q[8:10]),(158,155,130,q[10:12]),(174,155,130,q[12:])],
  ('Class AB SSI2164 VCAs between OPA1679 stages. TLV9064 for control. No master level pot.','Everything a channel needs is on its own sheet, so its board layout can be repeated six times.'))
 b.save(dest,meta)
 b=Board('B-SEND','Stereo send matrix, 6 x 3    /    14 HP',INFO)
 for j in (1,3,5):sends(b,j)
 for c in 'ABC':summer(b,c)
 indicators(b);links(b);supply(b)
 q=b.pages[1:]
 index(b,[(36,104,56,q[:3]),(100,104,56,q[3:6]),(166,76,70,q[6:])],
  ('Move right for more destinations. Move down for more inputs.',))
 b.save(dest,meta)
 b=Board('B-CV','Six-channel balance and VCA controller    /    8 HP',INFO)
 for i in '123456':control(b,i)
 links(b);supply(b)
 q=b.pages[1:]
 index(b,[(40,104,56,q[:3]),(72,104,56,q[3:6]),(108,155,130,q[6:])],
  ('Connects to the B:MIX beside it. One TLV9064 per channel.',))
 b.save(dest,meta)
 return meta

if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python3 generate_kicad.py NEW_DIRECTORY')
 dest=Path(sys.argv[1]).resolve()
 meta=build(dest)
 (dest/'baseline.json').write_text(json.dumps(meta))
