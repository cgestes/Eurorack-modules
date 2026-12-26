"""Generate the Rastouille S5 KiCad projects. Use a fresh destination."""
from pathlib import Path
import sys, json, shutil
ROOT=Path(__file__).resolve().parent/'support'
if not ROOT.exists():ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'mixers/tools'))
import schematic as sch
from schematic import Board, Page, DB, reg, pin, rect, poly, circ, diode, libitem
sch.REV='S5.1'
sch.K='Rastouille'
G,D,V,P,N='@GND','@3V3','@REF3','@+12A','@-12A'
X='@VSYS'
PICO='https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf'
SO='Package_SO:SOIC-'
SM='Package_TO_SOT_SMD:SOT-23'
CAP8='Capacitor_SMD:C_0805_2012Metric'
CAP12='Capacitor_SMD:C_1206_3216Metric'
PANEL='Rastouille:'
upper=[D,G,'@LCD_SCK',G,'@LCD_DIN','@LCD_DC','@LCD_CS_N','@LCD_RST_N','@ENC_A','@ENC_B','@ENC_SW',G,
       '@S0','@S1','@S2','@KEY_N','@LED1','@LED2','@LED3','@LED4',G,G,'@ADC_A','@ADC_B',G,V]
lower=[n for kind in ('TRIG','OUT') for i in range(1,5) for n in ('@'+kind+str(i),G)]
def block(name,pre,foot,left,right,w=10,dy=4,src=''):
    h=(max(len(left),len(right))-1)*dy//2+3
    ps=[]
    for side,rows in [(-1,left),(1,right)]:
        for j,r in enumerate(rows):
            if r:
                num,label,*kind=r
                ps.append(pin(num,label,side*(w+3),j*dy-(h-3),0 if side<0 else 180,kind[0] if kind else 'passive',3))
    reg(name,pre,[(rect(-w,-h,w,h),ps)],foot,False,True,(0,-h-4.9),(0,-h-2.7),src)

IN,OUT,PI,PO='input','output','power_in','power_out'
gp={0:'EDGE1_N',1:'EDGE2_N',2:'EDGE3_N',3:'EDGE4_N',4:'LED1',5:'LED2',6:'LED3',7:'LED4',
    8:'LCD_DC',9:'CS_DRV',10:'CLK_DRV',11:'DIN_DRV',12:'ENC_A',13:'ENC_B',14:'KEY_N',15:'ENC_SW',
    16:'DAC34_N',17:'DAC12_N',18:'SCK_SRC',19:'SDI_SRC',20:'S0',21:'S1',22:'S2',26:'ADC0',27:'ADC1',28:'LCD_RST_N'}
gpins=[1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]
pico={p:('GP'+str(k),IN if k in [0,1,2,3,12,13,14,15,26,27] else OUT,'@'+gp[k]) for k,p in zip(gp,gpins)}
for i in [3,8,13,18,23,28,33,38]:pico[i]=('AGND' if i==33 else 'GND',PI,G)
pico.update({30:('RUN',IN,None),35:('ADC_VREF','passive',V),36:('3V3',PO,D),37:('3V3_EN',IN,None),39:('VSYS',PI,X),40:('VBUS','passive',None)})
def bank(rows):return [(i,*pico[i][:2]) for i in rows]
block('Pico_2','A','Module:RaspberryPi_Pico_Common_THT',bank(range(1,21)),bank(range(40,20,-1)),16,5,PICO)
block('MCP4822','U',SO+'8_3.9x4.9mm_P1.27mm',[(1,'VDD',PI),(2,'CS_N',IN),(3,'SCK',IN),(4,'SDI',IN)],
      [(8,'OUT_A',OUT),(6,'OUT_B',OUT),(5,'LDAC_N',IN),(7,'VSS',PI)],11,5,'https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf')
ypins=[13,14,15,12,1,5,2,4]
block('HC4051','U',SO+'16_3.9x9.9mm_P1.27mm',[(n,'Y'+str(i)) for i,n in enumerate(ypins)],
      [(16,'VCC',PI),(3,'Z'),(11,'S0',IN),(10,'S1',IN),(9,'S2',IN),(6,'EN_N',IN),(7,'VEE',PI),(8,'GND',PI)],
      11,5,'https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf')
block('R78E','U','Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT',[(1,'IN',PI),(2,'GND',PI)],[(3,'OUT',PO)],8,6,'https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf')
block('LCD_cable','J','Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
      [(i+1,x) for i,x in enumerate(('VCC','GND','DIN','CLK','CS','DC','RST','BL'))],[],7,5,'https://www.waveshare.com/wiki/1.47inch_LCD_Module')
block('Edit','SW','Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm',
      [('C','COM'),('S2','SW'),('MP','CASE')],[('A','A'),('B','B'),('S1','SW')],10,8,'https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/')
reg('Key','SW',[(circ(-2,0,.42)+circ(2,0,.42)+poly((-2,-1),(2,-1))+poly((0,-1),(0,-2.4)),
    [pin(1,'~',-5,0,leng=3),pin(2,'~',5,0,180,leng=3)])],'Button_Switch_THT:SW_PUSH_6mm_H13mm',True,False,(0,-5),(0,2.4))
for rev in [False,True]:
    t= -1 if rev else 1
    reg('SchottkyR' if rev else 'Schottky','D',[(diode(lambda x,y:(x*t,y))+poly((t,-1.3),(1.6*t,-1.3),(1.6*t,-.9))+poly((t,1.3),(.4*t,1.3),(.4*t,.9)),
    [pin(1 if rev else 2,'~',-4,0,leng=3),pin(2 if rev else 1,'~',4,0,180,leng=3)])],
    'Diode_SMD:D_SMA',True,False,(0,-4),(0,-2.3),'https://www.vishay.com/docs/88746/ss12.pdf')
reg('Reverse','D',[(diode(lambda x,y:(-y,-x)),[pin(1,'K',0,-4,270,leng=3),pin(2,'A',0,4,90,leng=3)])],
    'Diode_SMD:D_SOD-123',False,False,(6,-1),(6,1),'https://www.diodes.com/part/view/1N4148W')
block('LM4040','U',SM,[(1,'K'),(2,'A')], [None,(3,'AUX')],7,8,'https://www.ti.com/lit/ds/symlink/lm4040.pdf')
reg('OutJack','J',[(rect(-5,-6,5,6),[pin('T','T',-8,-4,0,leng=3),pin('TN','TN',-8,0,0,leng=3),
    pin('S','S',-8,4,0,leng=3)])],PANEL+'PJ301M12',True,True,(0,-9),(0,-7.3))
DB['Jack']['foot']=PANEL+'PJ301M12'
DB['Pot']['foot']=PANEL+'Alpha_T18_single'
DB['Lamp']['foot']='LED_THT:LED_D3.0mm'
DB['MMBT3904']['src']='https://www.onsemi.com/download/data-sheet/pdf/mmbt3904lt1-d.pdf'
for rows in (8,13):
    for typ in ['PinHeader','PinSocket']:
        pins=[]
        for j in range(rows):
            for side in (-1,1):
                num=2*j+(1 if side<0 else 2)
                net=(upper if rows==13 else lower)[num-1]
                kind='passive'
                if typ=='PinSocket':
                    if net==D or net==G:kind=PO if num in [1,2] and rows==13 else 'passive'
                    elif net in ['@S0','@S1','@S2']:kind=OUT
                pins.append(pin(num,'~',side*6,5*j-(rows-1)*2,0 if side<0 else 180,kind,3))
        y=-(rows-1)*2
        reg(typ+str(rows),'J',[(rect(-3,y-3,3,y+5*(rows-1)+3),pins)],
            f'Connector_{typ}_2.54mm:{typ}_2x{rows:02d}_P2.54mm_Vertical',False,False,(0,y-8),(0,y-5.7))

class Project(Board):
    def __init__(self,front):
        self.front=front
        role='Panel' if front else 'Core'
        super().__init__('Rastouille-'+role,'Rastouille    /    '+role+' board',
            'S5.1     /     Four-channel Pico 2 modulator      •      16 HP study      /      Engineering review      /      Not for fabrication')
    def new(self,p,tile=None):
        self.seq[p]+=1
        return p+str(self.seq[p]+(100 if self.front else 0))
    def write(self,base):
        folder=base/self.name
        folder.mkdir(parents=True)
        for t in self.pages:
            s=t.render([t]).replace('B:MIX family','MODUL.ARCORE    /    Rastouille').replace('Sheet index','Board interface')
            (folder/(t.file+'.kicad_sch')).write_text(s)
        lib=sorted({k for t in self.pages for k in t.lib})
        (folder/'Rastouille.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(libitem(k) for k in lib)+')\n')
        (folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Rastouille")(type "KiCad")(uri "${KIPRJMOD}/Rastouille.kicad_sym")(options "")(descr "Rastouille S5")))\n')
        if self.front:
            dest=folder/'Rastouille.pretty'
            dest.mkdir()
            for f in ('PJ301M12','Alpha_T18_single'):
                shutil.copyfile(ROOT/'hardware/Panel.pretty'/(f+'.kicad_mod'),dest/(f+'.kicad_mod'))
            (folder/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Rastouille")(type "KiCad")(uri "${KIPRJMOD}/Rastouille.pretty")(options "")(descr "Panel controls")))\n')
        name=self.name+'.kicad_pro'
        (folder/name).write_text(json.dumps({'meta':{'filename':name,'version':1},'schematic':{'annotate_start_num':0},'sheets':[[t.u,'Root'] if t.page==1 else [t.link,t.name] for t in self.pages]},indent=2))
        for ref,part in self.parts.items():
            pins=[i[0] for _,ps in DB[part['symbol']]['units'] for i in ps]
            assert sorted(part['pins'])==sorted(pins),(ref,part)
        print(self.name,len(self.pages),'sheets,',len(self.parts),'symbols including test pads')

def notes(p,x,y,title,*lines):
    p.heading(x,y,title)
    for n,line in enumerate(lines):p.txt(x,y+5+4.3*n,line,1.04)
def connect(p,k,x,y,nets,**kw):
    ref=p.obj(k,x,y,**kw)
    for no,lab,ox,oy,a,kind,_ in DB[k]['units'][0][1]:
        t=int(no) if no.isdigit() else no
        (p.left if ox<0 else p.right)(x+ox,y+oy,nets[t])
    return ref
def flag(p,x,y,net):
    p.obj('Feed',x,y)
    p.right(x,y,net)
def cap(p,x,y,v,rail,bottom=G,kind='CV',**kw):
    ref=p.obj(kind,x,y,v,rp=(2.2,-1.15),vp=(2.2,1.15),**kw)
    p.wire((x,y-4),(x,y-7));p.label(x,y-7,rail)
    p.wire((x,y+4),(x,y+7));p.label(x,y+7,bottom)
    return ref
def bridge(p,x,y,v,left,right,**kw):
    r=p.R(x,y,v,**kw)
    p.left(x-4,y,left)
    p.right(x+4,y,right)
    return r
def divider(p,x,y,top,bot,net):
    p.left(x-4,y,V)
    p.R(x,y,top)
    p.wire((x+4,y),(x+34,y))
    p.label(x+34,y,net)
    p.shunt(x+10,y,'R',bot)
    p.shunt(x+26,y,'C','100n')
def poweramp(p,x,y,k,ref,pos,neg):
    p.obj(k,x,y,ref=ref,u=5,rp=(0,-9),vp=(0,-7))
    p.left(x-7,y-3,pos)
    p.left(x-7,y+3,neg)
    cap(p,x+19,y,'100n',pos,fp=CAP8)
    if neg!=G: cap(p,x+39,y,'100n',neg,fp=CAP8)

def index(b):
    p=b.root
    f=b.front
    p.heading(15,32,'01     /     Upper link    •    digital control and ADC')
    p.heading(114,32,'02     /     Lower link    •    patch voltages')
    for x,y,nets in [(56,76,upper),(150,60,lower)]:
        n=len(nets)//2
        k=('PinSocket' if f else 'PinHeader')+str(n)
        connect(p,k,x,y,dict(enumerate(nets,1)),v=('Socket' if f else 'Header')+f'    2 x {n}')
    p.line(205,29,205,186)
    p.heading(216,32,'03     /     Schematic sheets')
    for j,page in enumerate(b.pages[1:]):
        p.sheet(page,216,41+j*18,97)
    notes(p,15,119,'Mating view    /    2.54 mm pitch',
          'Core J1 mates with panel J101. Core J2 mates with panel J102.',
          'Pin numbers match across both links. All even pins of the lower link are ground.',
          'Fit the male headers on the core front and the female sockets on the panel rear.',
          'Align pin 1 on both boards. Check the mating faces and standoff height before layout.')
    notes(p,15,148,'Keep the returns short',
          'Route LCD data and clock away from the ADC pair and REF3. Use a solid ground plane.',
          'Keep the REF3 and ADC traces clear of PWM current and the switching regulator.',
          'Place the lower link beside the jack bank. Its trigger signals are raw Eurorack voltages.',
          'OUT1 to OUT4 have already passed through their series protection resistors.')
    notes(p,216,134,'Board partition',
          *(['Twelve B100k pots, four keys and EDIT.',
             'The first two muxes feed the Pico ADC pair.',
             'The third mux scans active-low channel keys.',
             'Four input amplifiers translate bipolar CV.',
             'J103 breaks out the eight LCD connections.'] if f else
            ['Rack power, Pico 2 and the 3.0 V reference.',
             'Four inverting trigger receivers.',
             'Two DACs share SPI0. The LCD uses SPI1.',
             'Four bipolar outputs share one quad op-amp.',
             'Only this board connects to the rack supply.']))
    notes(p,216,167,'Review before building',
          'Mating height, thermal margin and boot behaviour',
          'are open. Check the panel with real hardware.',
          'S5.1 is the electrical revision for S5 firmware.')
    p.line(15,181,192,181)
    p.txt(15,187,'Rastouille    /    RATE    •    SHAPE    •    LEVEL    /    four channels    /    one EDIT encoder',1.22,True)

def supply(b):
    p=Page(b,'Supply','Power and reference','Protect each rack rail independently. The 3.0 V shunt is shared by the ADC, controls and bias dividers.')
    p.heading(15,33,'01     /     Eurorack power     •     red stripe at J3 pin 1')
    p.obj('IDC5',41,60,'RACK  2x5',ref='J3')
    for n,net in enumerate(['@NEG_IN',G,G,G,'@POS_IN']):
        p.left(35,52+4*n,net)
        p.right(47,52+4*n,net)
    for y,rev,start,end in [(46,False,'@POS_IN',P),(75,True,'@NEG_IN',N)]:
        p.left(90,y,start)
        p.obj('SchottkyR' if rev else 'Schottky',94,y,'SS14')
        p.wire((98,y),(150,y))
        p.label(150,y,end)
        p.shunt(111,y,'C','100n / 50V',fp=CAP8)
        p.obj('CPVN' if rev else 'CPV',134,y+8,'22u / 25V',rp=(2,-1),vp=(2,1))
        p.wire((134,y),(134,y+4))
        p.wire((134,y+12),(134,y+15))
        p.label(134,y+15,G)
    notes(p,175,40,'Connector polarity',
          'Pins 1 and 2 go to the negative rail. Pins 9 and 10 go to the positive rail.',
          'Pins 3 through 8 join the ground plane. Mark pin 1 on the rack side.',
          'The SS14 cathode band faces the load on +12 V and the header on -12 V.',
          'The negative rail electrolytic has its positive end at ground.')
    p.heading(175,72,'Power sources for ERC    /    protected side')
    for j,net in enumerate((G,P,N,X)):flag(p,182+j*32,83,net)
    p.line(14,96,315,96)
    p.heading(15,104,'02     /     Rack to VSYS     •     leave the Pico VBUS pin open')
    p.left(34,119,P)
    p.wire((34,119),(63,119))
    p.shunt(43,119,'C','4u7 / 50V',fp=CAP12)
    p.obj('R78E',74,122,'R-78E5.0-0.5')
    p.left(63,125,G)
    p.wire((85,119),(123,119))
    p.wire((94,119),(94,113))
    p.label(94,113,'@REG5',-1)
    p.shunt(103,119,'C','10u / 16V',fp=CAP12)
    p.obj('Schottky',127,119,'SS14')
    p.wire((131,119),(163,119))
    p.shunt(144,119,'C','10u / 16V',fp=CAP12)
    p.label(163,119,X)
    notes(p,184,111,'USB and rack power',
          'The Pico includes a VBUS diode. The third SS14 isolates the rack converter.',
          'USB can still run the panel without the analogue rails. Leave outputs unpatched.',
          'Check USB-only injection into the unpowered output stage and both power orders.',
          'Budget the LCD on 3V3. Verify current with the backlight on and the DACs active.')
    p.line(14,145,315,145)
    p.heading(15,153,'03     /     ADC reference    •    Pico pin 35')
    p.left(36,169,D)
    p.R(40,169,'330R')
    p.wire((44,169),(85,169))
    p.wire((57,169),(57,163))
    p.label(57,163,V)
    p.obj('LM4040',95,173,'LM4040A30IDBZR')
    p.left(85,177,G)
    p.right(105,177,G)
    cap(p,137,173,'4u7 / 10V',D,fp=CAP8)
    notes(p,173,158,'Reference loading',
          'The Pico already feeds ADC_VREF from 3V3 through about 201 ohms.',
          'The extra 330 ohms in parallel maintains shunt current under pot loading.',
          'Tie the auxiliary reference pin to its anode. Return both near Pico AGND.',
          'Keep the backlight off REF3. Check settling at the ADC with all pots fitted.')

def logic(b):
    p=Page(b,'Control','Pico 2 and converters','A1 is the non-wireless 40-pin Pico 2. GPIO labels are firmware numbers. Physical pad numbers are shown outside the module.')
    p.heading(15,32,'01     /     Controller')
    connect(p,'Pico_2',63,96,{i:r[2] for i,r in pico.items()},v='Raspberry Pi Pico 2')
    p.line(115,28,115,187)
    p.heading(126,32,'02     /     SPI0     •     dual 12-bit DACs')
    for n,y in enumerate([54,92]):
        c='@DAC12_N' if not n else '@DAC34_N'
        connect(p,'MCP4822',169,y,{1:D,2:c,3:'@DAC_SCK',4:'@DAC_SDI',5:G,6:f'@DAC{2*n+2}',7:G,8:f'@DAC{2*n+1}'},v='MCP4822-E/SN')
        bridge(p,241,y-3,'10k',D,c)
        cap(p,277,y,'100n',D)
        cap(p,295,y,'10u / 10V',D,fp=CAP12)
    p.line(125,112,315,112)
    p.heading(126,120,'03     /     Source termination and reset levels')
    for n,(net,out) in enumerate([('SCK_SRC','DAC_SCK'),('SDI_SRC','DAC_SDI'),('CLK_DRV','LCD_SCK'),('DIN_DRV','LCD_DIN'),('CS_DRV','LCD_CS_N')]):
        bridge(p,157,133+12*n,'33R','@'+net,'@'+out)
    for n,net in enumerate(['CS_DRV','LCD_RST_N','KEY_N']):
        bridge(p,243,133+n*12,'10k',D,'@'+net)
    for n,net in enumerate(['S0','S1','S2']):
        bridge(p,292,133+n*12,'100k','@'+net,G)
    notes(p,214,169,'At the Pico',
          'Place 33R parts at the transmitting pins.',
          'Keep both DAC selects high at reset. LDAC is low.',
          'Fit 100n and 10u within 4 mm of each DAC VDD.')
    for j in [0,1]:
        bridge(p,38+55*j,164,'100R','@ADC_'+'AB'[j],'@ADC'+str(j))
    notes(p,15,175,'ADC0 and ADC1',
          'Place 100R by the Pico. Keep the two lines short.',
          'RUN, VBUS and 3V3_EN are intentionally unused.')

def outputs(b):
    p=Page(b,'Outputs','Bipolar CV outputs','Quad OPA1679 on protected rack rails. The feedback senses the op-amp pin before the 1k fault resistor.')
    for i in range(4):
        x=80+157*(i%2); y=65+55*(i//2)
        p.heading(x-63,y-33,f'0{i+1}     /     Channel {i+1}')
        p.obj('OPA1679',x,y,ref='U5',u=i+1)
        p.feedback(x,y,'60k4  0.1%','470p C0G')
        p.R(x-30,y-3,'10k  0.1%')
        p.left(x-34,y-3,f'@DAC{i+1}')
        p.wire((x-26,y-3),(x-13,y-3))
        p.left(x-8,y+3,'@BIAS_OUT')
        p.wire((x+12,y),(x+25,y))
        p.R(x+29,y,'1k  0.5W',fp='Resistor_SMD:R_1210_3225Metric')
        p.right(x+33,y,f'@OUT{i+1}',8)
    p.line(14,138,315,138)
    p.heading(15,147,'05     /     Output bias')
    divider(p,38,161,'24k3  0.1%','10k  0.1%','@BIAS_OUT')
    p.heading(118,147,'06     /     Local bypass')
    poweramp(p,144,167,'OPA1679','U5',P,N)
    notes(p,209,147,'Nominal at unity DAC gain',
          'Vout = 7.04 x BIAS_OUT - 6.04 x Vdac',
          'Code 2039 is near 0 V. Trim all four channels.',
          'One LSB is approximately 3.02 mV before loading.',
          'A 100k destination reduces the swing by about 1%.',
          'Check startup transients before patching a VCA.')

def triggers(b):
    p=Page(b,'Triggers','Trigger receivers','Positive pulses at J2 turn on an NPN. Firmware detects a falling GPIO edge. Every input has its own collector pull-up.')
    for i in range(4):
        x=104+154*(i%2);y=68+69*(i//2)
        p.heading(x-87,y-35,f'0{i+1}     /     TRIG {i+1}     to     GP{i}')
        p.obj('MMBT3904',x,y,'MMBT3904',rp=(5,-1),vp=(5,1))
        p.R(x-56,y,'100k')
        p.left(x-60,y,f'@TRIG{i+1}')
        p.wire((x-52,y),(x-5,y))
        p.shunt(x-40,y,'R','100k')
        p.obj('Reverse',x-20,y+8,'1N4148W')
        p.wire((x-20,y),(x-20,y+4))
        p.wire((x-20,y+12),(x-20,y+15))
        p.label(x-20,y+15,G)
        p.wire((x+2,y+6),(x+2,y+15))
        p.label(x+2,y+15,G)
        p.R(x+2,y-20,'10k',True,rp=(2,-1),vp=(2,1))
        p.wire((x+2,y-24),(x+2,y-28))
        p.label(x+2,y-28,D)
        p.wire((x+2,y-16),(x+2,y-6))
        p.right(x+2,y-10,f'@EDGE{i+1}_N',12)
    p.line(15,162,315,162)
    notes(p,15,169,'Normal chain',
          'Panel jack normals share the original trigger voltage. A plug breaks the chain at that jack.',
          'The reverse diode limits negative base voltage. Confirm threshold with four loads connected.')
    notes(p,176,169,'Timing limit',
          'Poll period is 125 us. A pulse shorter than one frame can be missed.',
          'Check slow edges, chatter, cable loads and pulses close to a frame boundary.')

def mux(p,x,y,i,signals,dest):
    nets=dict(zip(ypins,signals))
    nets.update({16:D,3:dest,11:'@S0',10:'@S1',9:'@S2',6:G,7:G,8:G})
    connect(p,'HC4051',x,y,nets,v='74HC4051D',ref='U'+str(101+i))
    cap(p,x+54,y-8,'100n',D)

def controls(b):
    p=Page(b,'Scan','Twelve controls and two ADC buses','S0 is the least significant address bit. Use linear Alpha 9 mm T18 controls. Check the end stops and wiper on the purchased part.')
    for j,k in enumerate(['RATE','SHAPE','LEVEL']):
        x=34+60*j
        p.heading(x-15,33,'0'+str(j+1)+'     /     '+k)
        for i in range(4):
            y=55+37*i
            p.obj('Pot',x,y,'B100k',ref=f'RV{101+4*j+i}')
            p.wire((x,y-6),(x,y-10))
            p.label(x,y-10,V)
            p.wire((x,y+6),(x,y+10))
            p.label(x,y+10,G)
            p.wire((x+7,y),(x+18,y))
            p.label(x+18,y,'@'+k+str(i+1))
            p.shunt(x+12,y,'C','100n',dist=7,rp=(2,-1),vp=(2,1))
    p.line(193,29,193,187)
    for n,(y,first,second) in enumerate([(62,'RATE','LEVEL'),(127,'SHAPE','CV')]):
        p.heading(205,y-30,f'0{n+4}     /     ADC{n}      •      '+first+' and '+second)
        mux(p,247,y,n,['@'+kind+str(i) for kind in (first,second) for i in range(1,5)],'@ADC_'+'AB'[n])
    notes(p,205,163,'Readout',
          'Pin 3 is clockwise. Pin 1 returns to ground.',
          'Pin 2 feeds a local charge reservoir for the mux.',
          'Check settling after a full-scale change of address.',
          'All three 4051s run from 3V3 with VEE at ground.')

def interface(b):
    p=Page(b,'Interface','Keys, encoder and display','The channel keys use a separate 4051 so two keys can be held together. The key bus pull-up is on the core board.')
    p.heading(15,32,'01     /     Channel select')
    for i in range(4):
        y=46+14*i
        p.obj('Key',40,y,f'KEY {i+1}')
        p.left(35,y,G)
        p.right(45,y,'KEY'+str(i+1))
    mux(p,105,66,2,['KEY'+str(i+1) for i in range(4)]+[G]*4,'@KEY_N')
    p.line(180,29,180,99)
    p.heading(195,32,'02     /     EDIT    •    push encoder')
    connect(p,'Edit',221,64,{'A':'@ENC_A','B':'@ENC_B','C':G,'S1':'@ENC_SW','S2':G,'MP':G},v='EC11E15244B2')
    for i,net in enumerate(['@ENC_A','@ENC_B','@ENC_SW']):
        bridge(p,286,56+15*i,'2k2',D,net)
    p.line(15,102,315,102)
    p.heading(15,111,'03     /     SPI1     •     1.47 inch LCD')
    connect(p,'LCD_cable',52,146,dict(enumerate([D,G,'@LCD_DIN','@LCD_SCK','@LCD_CS_N','@LCD_DC','@LCD_RST_N',D],1)),v='LCD harness',ref='J103')
    cap(p,74,134,'100n',D)
    cap(p,90,134,'10u / 10V',D,fp=CAP8)
    notes(p,74,151,'Waveshare 22224',
          'J103 is a board-side 1 x 8 breakout.',
          'Map by signal name to the display cable.',
          'Verify both ends before applying power.',
          'BL stays high. Keep the SPI cable short.')
    p.line(180,110,180,188)
    p.heading(195,111,'04     /     Output magnitude     •     PWM')
    for i in range(4):
        y=126+i*16
        p.left(220,y,f'@LED{i+1}')
        p.R(224,y,'1k')
        p.wire((228,y),(247,y))
        p.obj('Lamp',251,y,'Amber 3mm')
        p.right(255,y,G)
        p.txt(280,y,'Channel '+str(i+1))

def inputs(b):
    p=Page(b,'CV','Bipolar CV receivers','Four TLV9064 stages run from 3V3. Each jack normal grounds the input. No external voltage is wired straight to a Pico pin.')
    for i in range(4):
        x=111+153*(i%2);y=66+55*(i//2)
        p.heading(x-95,y-34,f'0{i+1}     /     CV {i+1}    to    mux B input Y{i+4}')
        p.obj('Jack',x-82,y+1,f'CV IN {i+1}',ref=f'J{111+i}')
        p.right(x-74,y+1,G)
        p.right(x-74,y+5,G)
        p.wire((x-74,y-3),(x-48,y-3))
        p.R(x-44,y-3,'100k  0.1%')
        p.wire((x-40,y-3),(x-13,y-3))
        p.obj('TLV9064',x,y,ref='U104',u=i+1)
        p.feedback(x,y,'27k  0.1%','2n2 C0G')
        p.left(x-8,y+3,'@BIAS_IN')
        p.wire((x+12,y),(x+18,y))
        p.R(x+22,y,'100R')
        p.right(x+26,y,f'@CV{i+1}')
    p.line(14,138,315,138)
    p.heading(15,147,'05     /     Input bias')
    divider(p,37,161,'15k4  0.1%','10k  0.1%','@BIAS_IN')
    p.heading(119,147,'06     /     Supply')
    poweramp(p,144,167,'TLV9064','U104',D,G)
    cap(p,181,167,'4u7 / 10V',D,fp=CAP8)
    notes(p,207,147,'Nominal at REF3 = 3.000 V',
          'Vadc = 1.500 - 0.270 x Vjack',
          'For -5, 0 and +5 V expect 2.85, 1.50 and 0.15 V.',
          'The feedback pole is about 2.68 kHz.',
          'Check input clipping and overload recovery.',
          'Test patching while the module is unpowered.')

def patch(b):
    p=Page(b,'Patch','Trigger normals and outputs','The lower link carries trigger voltages to the core board and protected bipolar outputs back to the panel.')
    p.heading(15,34,'01     /     A clock at TRIG 1 can drive all four channels')
    for i in range(4):
        x=32+75*i
        p.obj('Jack',x,59,'TRIG '+str(i+1),ref=f'J{121+i}')
        p.right(x+8,63,G)
        p.right(x+8,55,f'@TRIG{i+1}',24)
        if i==0:p.right(x+8,59,G)
        else:
            p.wire((x-75+28,55),(x-75+28,78),(x+21,78),(x+21,59),(x+8,59))
    p.line(14,93,315,93)
    p.heading(15,103,'02     /     Bipolar outputs     •     tip normals open')
    for i in range(4):
        x=56+75*i
        p.obj('OutJack',x,126,'OUT '+str(i+1),ref=f'J{131+i}')
        p.left(x-8,122,f'@OUT{i+1}',14)
        p.nc(x-8,126)
        p.left(x-8,130,G)
    p.line(14,144,315,144)
    notes(p,15,155,'Trigger path',
          'T is the tip. TN is the normally closed contact. S is the sleeve.',
          'A plug disconnects that jack from the preceding tip.',
          'A gate or clock fed into TRIG 3 also reaches TRIG 4 when its jack is empty.',
          'Software links change envelope starts without changing this physical chain.')
    notes(p,169,155,'Jack hardware',
          'Use switched mono PJ301M12 sockets with a barrel relief hole.',
          'Verify T, TN and S by continuity before routing the panel.',
          'The output sockets have no connection on TN. Their 1k resistors are on the core.',
          'The separate CV sheet shows the four grounded-normal CV inputs.')

reg('Probe','TP',[(circ(0,0,1.15),[pin(1,'~',-4,0,leng=2.85)])],
    'TestPoint:TestPoint_Pad_D1.5mm',True,False,(0,-4),(0,4))
def bench(b):
    front=b.front
    p=Page(b,'Bench','Test points and first power','Nominal values only. TP footprints are exposed 1.5 mm copper pads. Keep them accessible with the boards stacked.')
    if front:
        groups=[
            ('Panel supplies and input bias',[(G,'Meter return'),(D,'3.30 V'),(V,'3.000 V'),('@BIAS_IN','1.181 V')],
             'Start with all CV jacks empty. Check power on J101 before connecting the LCD harness.'),
            ('Conditioned CV inputs',[(f'@CV{i}','1.50 V at 0 V') for i in range(1,5)],
             'Apply -5 V then +5 V to one input. Expect 2.85 V then 0.15 V. The other three should stay near 1.50 V.'),
            ('Scan buses and display', [('@ADC_A','Rate or level'),('@ADC_B','Shape or CV'),('@KEY_N','Low on press'),('@LCD_CS_N','Low in transfer')],
             'Use a scope. The mux address advances every 125 us. Key slots 4 to 7 read ground. Compare quiet and active display frames.')]
    else:
        groups=[
            ('Rack power', [(G,'Meter return'),(P,'+12 V less Vf'),(N,'-12 V plus Vf'),('@REG5','5.0 V')],
             'Use current-limited supplies. With the panel and Pico removed, check both protected rails, the converter and VSYS first.'),
            ('Pico 2 installed', [(X,'5 V less Vf'),(D,'3.30 V'),(V,'3.000 V'),('@BIAS_OUT','0.875 V')],
             'Measure under rack power with USB unplugged. Repeat with the panel fitted. Check REF3 during rapid pot motion.'),
            ('Raw DAC channels', [(f'@DAC{i}','1.0195 V') for i in range(1,5)],
             'At code 2039 the unloaded jacks should sit near zero. Check all four outputs before and after the 1k resistors.')]
    for j,(title,points,desc) in enumerate(groups):
        y=36+j*52
        p.heading(15,y,f'0{j+1}     /     '+title)
        p.txt(15,y+6,desc,1.1)
        for i,(net,goal) in enumerate(points):
            x=53+i*73
            p.obj('Probe',x,y+24,goal)
            p.left(x-4,y+24,net,8)
        p.line(15,y+41,315,y+41)
    p.txt(15,188,'Compare each measurement to its local ground. Record the supply voltage, load, firmware and temperature with the readings.',1.1,True)

if __name__=='__main__':
    dest=Path(sys.argv[1])
    for front,sheets in [(False,[supply,logic,outputs,triggers,bench]),(True,[controls,interface,inputs,patch,bench])]:
        b=Project(front)
        for draw in sheets:draw(b)
        index(b)
        b.write(dest)
