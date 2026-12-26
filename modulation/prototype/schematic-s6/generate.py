"""Generate the Rastouille S6.1 KiCad projects. Use a fresh destination."""
from pathlib import Path
import sys, json, shutil
ROOT=Path(__file__).resolve().parent/'support'
if not ROOT.exists():ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'mixers/tools'))
import schematic as sch
from schematic import Board, Page, DB, reg, pin, rect, poly, circ, diode, libitem
sch.REV='S6.1'
sch.K='Rastouille'
G,D,V,P,N='@GND','@3V3','@REF3','@+12A','@-12A'
X='@VSYS'
H,A,L='@V15','@VA5','@VIO3'
TI='https://www.ti.com/lit/ds/symlink/'
CAP1210='Capacitor_SMD:C_1210_3225Metric'
TSSOP14='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
PICO='https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf'
SO='Package_SO:SOIC-'
SM='Package_TO_SOT_SMD:SOT-23'
CAP8='Capacitor_SMD:C_0805_2012Metric'
CAP12='Capacitor_SMD:C_1206_3216Metric'
PANEL='Rastouille:'
upper=[D,G,'@LCD_SCK',G,'@LCD_DIN','@LCD_DC','@LCD_CS_N','@LCD_RST_N','@ENC_A','@ENC_B','@ENC_SW',G,
       '@S0','@S1','@S2',G,'@LED1','@LED2','@LED3','@LED4',G,G,'@ADC_A','@ADC_B',G,V]
lower=[n for kind in ('TRIG','OUT','CV') for i in range(1,5) for n in ('@'+kind+str(i),G)]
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
    8:'LCD_DC',9:'CS_DRV',10:'CLK_DRV',11:'DIN_DRV',12:'ENC_A',13:'ENC_B',14:'ADC_SEL_N',15:'ENC_SW',
    16:'SPI_RX',17:'DAC_SEL_N',18:'SCK_SRC',19:'SDI_SRC',20:'S0',21:'S1',22:'S2',26:'ADC0',27:'ADC1',28:'LCD_RST_N'}
gpins=[1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]
pico={p:('GP'+str(k),IN if k in [0,1,2,3,12,13,15,16,26,27] else OUT,'@'+gp[k]) for k,p in zip(gp,gpins)}
for i in [3,8,13,18,23,28,33,38]:pico[i]=('AGND' if i==33 else 'GND',PI,G)
pico.update({30:('RUN',IN,None),35:('ADC_VREF','passive',V),36:('3V3',PO,D),37:('3V3_EN',IN,None),39:('VSYS',PI,X),40:('VBUS','passive',None)})
def bank(rows):return [(i,*pico[i][:2]) for i in rows]
block('Pico_2','A','Module:RaspberryPi_Pico_Common_THT',bank(range(1,21)),bank(range(40,20,-1)),16,5,PICO)
block('TEC2','U','Converter_DCDC:Converter_DCDC_TRACO_TEC2-12xxWI_24xxWI_48xxWI_THT',
      [(2,'IN+',PI),(1,'IN-',PI),(3,'REMOTE',IN)],[(6,'OUT+',PO),(7,'OUT-'),(5,'NC'),(8,'NC')],11,6,
      'https://www.tracopower.com/products/tec2wi.pdf')
block('TPS7B69','U','Package_TO_SOT_SMD:SOT-223',[(1,'IN',PI),(2,'GND',PI)],[(3,'OUT',PO),(4,'TAB',PI)],9,8,TI+'tps7b69-q1.pdf')
block('TLV803E','U',SM,[(3,'VDD',PI),(1,'GND',PI)],[(2,'RST_N','open_collector')],9,8,TI+'tlv803e.pdf')
block('LVC125','U',TSSOP14,[(2,'1A',IN),(5,'2A',IN),(9,'3A',IN),(12,'4A',IN),(1,'1OE_N',IN),(4,'2OE_N',IN),(10,'3OE_N',IN),(13,'4OE_N',IN)],
      [(3,'1Y',OUT),(6,'2Y',OUT),(8,'3Y',OUT),(11,'4Y',OUT),None,(14,'VCC',PI),(7,'GND',PI)],10,5,'https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf')
block('LVC1G125','U',SM+'-5',[(2,'A',IN),(1,'OE_N',IN)],[(4,'Y',OUT),(5,'VCC',PI),(3,'GND',PI)],9,6,TI+'sn74lvc1g125.pdf')
block('ADS8684A','U','Package_SO:TSSOP-38_4.4x9.7mm_P0.5mm',
      [(16,'AIN0P',IN),(17,'AIN0GND',IN),(18,'AIN1P',IN),(19,'AIN1GND',IN),
       (21,'AIN2P',IN),(20,'AIN2GND',IN),(23,'AIN3P',IN),(22,'AIN3GND',IN),
       (10,'AUX_IN',IN),(11,'AUX_GND',IN),(4,'REFSEL',IN),(5,'REFIO'),(6,'REFGND',PI),(7,'REFCAP',OUT),
       (9,'AVDD',PI),(8,'AGND',PI),(30,'AVDD',PI),(31,'AGND',PI),(32,'AGND',PI)],
      [(38,'CS_N',IN),(37,'SCLK',IN),(1,'SDI',IN),(36,'SDO','tri_state'),(2,'RST_PD_N',IN),(3,'DAISY',IN),(35,'ALARM',OUT),
       (34,'DVDD',PI),(33,'DGND',PI),(28,'AGND',PI),(29,'AGND',PI)]+[(i,'NC') for i in (12,13,14,15,24,25,26,27)],16,5,TI+'ads8684a.pdf')
block('DAC81404','U','Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm',
      [(12,'SYNC_N',IN),(10,'SCLK',IN),(11,'SDIN',IN),(9,'SDO','tri_state'),(13,'LDAC_N',IN),(16,'CLR_N',IN),
       (32,'RST_N',IN),(31,'FAULT_N','open_collector'),(26,'REFIO'),(25,'REFGND',PI),(28,'AVDD',PI),(27,'AVSS',PI),
       (29,'AGND',PI),(30,'DVDD',PI),(15,'IOVDD',PI),(14,'GND',PI),(33,'EP',PI)],
      [(n,k+letter,t) for letter,bank4 in zip('ABCD',[(1,3,4,2),(8,6,5,7),(17,19,20,18),(24,22,21,23)])
       for n,k,t in zip(bank4,('OUT','SENSEP','SENSEN','CCOMP'),(OUT,IN,IN,'passive'))],16,5,TI+'dac81404.pdf')
# TLV7044 PW is pin-compatible with a standard quad but has open-drain outputs.
comparators=[]
for inv,pos,out in ((2,3,1),(6,5,7),(9,10,8),(13,12,14)):
    drawing,pins=sch.opunit(inv,pos,out)
    comparators.append((drawing,pins[:2]+[pin(out,'OD',8,0,180,'open_collector',3)]))
reg('TLV7044','U',comparators+[sch.powunit(4,11)],TSSOP14,False,True,(0,-8.2),(0,-6.6),TI+'tlv7044.pdf')
reg('TLV9001','U',[sch.opunit(4,3,1),sch.powunit(5,2)],SM+'-5',False,True,(0,7.3),(0,9),TI+'tlv9001.pdf')
reg('OPA4197','U',sch.quad,TSSOP14,False,True,(0,-8.2),(0,-6.6),TI+'opa4197.pdf')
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
for rows in (12,13):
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
            'S6.1     /     Four-channel Pico 2 modulator      •      16 HP study      /      Engineering review      /      Not for fabrication')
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
        (folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Rastouille")(type "KiCad")(uri "${KIPRJMOD}/Rastouille.kicad_sym")(options "")(descr "Rastouille S6.1")))\n')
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
def index(b):
    p=b.root
    f=b.front
    p.heading(15,32,'01     /     Upper link    •    digital control and ADC')
    p.heading(114,32,'02     /     Lower link    •    patch voltages')
    for x,y,nets in [(56,76,upper),(150,73,lower)]:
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
    if f:
        notes(p,216,168,'Panel board',
              'Each KEY voltage carries two plug bits and one button.',
              'Use S6.1 firmware. Normalisation runs in software.')
    else:
        p.txt(216,186,'Use S6.1 firmware only. Never mix revisions.',1.08,True)
    p.line(15,181,192,181)
    p.txt(15,187,'Rastouille    /    RATE    •    SHAPE    •    LEVEL    /    four channels    /    one EDIT encoder',1.22,True)

def supply(b):
    p=Page(b,'Supply','Power and reference','Protect each rack rail independently. The 3.0 V shunt is used only by the Pico ADC and twelve controls.')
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
          'USB can run the panel. U7 and U8 isolate the rack-only SPI domain.',
          'Leave jacks empty until both USB power orders have been tested.',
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

def rails(b):
    p=Page(b,'Rails','Converter supplies and reset','The converter domain runs from rack power only. The 15 V converter return joins circuit ground. VA5 and VIO3 are independent of Pico USB power.')
    p.heading(15,32,'01     /     Output headroom     •     single-output SIP8')
    connect(p,'TEC2',59,52,{1:G,2:P,3:None,5:None,6:'@BOOST',7:G,8:None},v='TEC 2-1213WI')
    cap(p,23,58,'4u7 / 50V',P,fp=CAP12)
    cap(p,107,55,'10u / 35V','@BOOST',fp=CAP1210)
    bridge(p,160,50,'4R7  0.25W','@BOOST',H,fp='Resistor_SMD:R_1206_3216Metric')
    cap(p,192,55,'47u / 25V',H,kind='CPV')
    flag(p,154,65,H)
    notes(p,218,40,'U3     /     15 V at up to 134 mA',
          'Leave REMOTE open. Pins 5 and 8 stay open.',
          'Pin 7 returns directly to ground. Keep U3 away',
          'from the reference pins. Probe both sides of R2.',
          'V15 feeds U10 AVDD and U11 V+ only.')
    p.line(14,73,315,73)
    p.heading(15,81,'02     /     Quiet analogue rail and converter logic')
    for i,(net,rail,v) in enumerate([(P,A,'TPS7B6950QDCYRQ1'),(A,L,'TPS7B6933QDCYRQ1')]):
        x=60+149*i
        connect(p,'TPS7B69',x,102,{1:net,2:G,3:rail,4:G},v=v)
        cap(p,x-37,105,'4u7 / 50V' if not i else '1u / 16V',net,fp=CAP12 if not i else CAP8)
        cap(p,x+36,105,'4u7 / 16V',rail,fp=CAP12)
        bridge(p,x+65,103,'10k' if not i else '2k2',rail,G)
    p.txt(15,120,'R3 holds VA5 below 30k to ground with the rack off. R4 bleeds VIO3. Both regulator tabs are ground. Check effective bulk capacitance at bias.',1.08)
    p.line(14,127,315,127)
    p.heading(15,136,'03     /     Hold both converters in reset during VIO3 startup')
    connect(p,'TLV803E',60,160,{1:G,2:'@CONV_RST_N',3:L},v='TLV803EA29DBZR')
    cap(p,23,161,'100n',L)
    bridge(p,127,158,'10k',L,'@CONV_RST_N')
    notes(p,179,145,'Reset release',
          'U6 has an open-drain output, 2.93 V threshold and 200 ms nominal delay.',
          'Wait for reset release and both references before enabling any DAC output.',
          'The supervisor watches VIO3 only. Verify V15 and -12A separately.',
          'U10 defaults to grounded outputs. Use individual power-down bits while',
          'changing ranges. Verify restart after USB-only operation and brownout.')
    probe(p,128,178,'@CONV_RST_N','Reset')

def probe(p,x,y,net,label):
    p.obj('Probe',x,y,label)
    p.left(x-4,y,net,6)

def logic(b):
    p=Page(b,'Control','Pico 2 and serial buses','A1 is the non-wireless 40-pin Pico 2. U7 and U8 use partial power-down buffers to separate the rack-only and USB-capable domains.')
    p.heading(15,32,'01     /     Controller')
    connect(p,'Pico_2',63,96,{i:r[2] for i,r in pico.items()},v='Raspberry Pi Pico 2')
    p.line(115,28,115,187)
    p.heading(126,32,'02     /     SPI0     •     mode 1, MSB first')
    connect(p,'LVC125',160,62,{1:G,2:'@SCK_SRC',3:'@CLK_BUF',4:G,5:'@SDI_SRC',6:'@TX_BUF',7:G,
                              8:'@ADC_CS_N',9:'@ADC_SEL_N',10:G,11:'@DAC_CS_N',12:'@DAC_SEL_N',13:G,14:L},v='74LVC125APW')
    cap(p,203,74,'100n',L)
    for n,(net,out) in enumerate([('CLK_BUF','SPI_CLK'),('TX_BUF','SPI_TX')]):
        bridge(p,231,44+12*n,'33R','@'+net,'@'+out)
    for n,net in enumerate(['ADC_SEL_N','DAC_SEL_N','SCK_SRC','SDI_SRC']):
        bridge(p,285,44+12*n,'10k' if n<2 else '47k',D if n<2 else G,'@'+net)
    connect(p,'LVC1G125',160,109,{1:G,2:'@RX_BUS',3:G,4:'@RX_DRV',5:D},v='SN74LVC1G125DBVR')
    cap(p,196,109,'100n',D)
    bridge(p,230,88,'470R','@RX_DRV','@SPI_RX',ref='R54')
    bridge(p,230,102,'47k','@RX_BUS',G)
    for n,net in enumerate(['ADC_DO','DAC_DO']):
        bridge(p,285,98+n*14,'100R','@'+net,'@RX_BUS')
    p.txt(213,121,'One select low at a time. Leave at least 100 ns between devices.',1.02)
    p.line(125,130,315,130)
    p.heading(126,138,'03     /     Panel drive and idle levels')
    for n,(net,out) in enumerate([('CLK_DRV','LCD_SCK'),('DIN_DRV','LCD_DIN'),('CS_DRV','LCD_CS_N')]):
        bridge(p,157,150+13*n,'33R','@'+net,'@'+out)
    for n,net in enumerate(['CS_DRV','LCD_RST_N']):
        bridge(p,229,150+n*13,'10k',D,'@'+net)
    for n,net in enumerate(['S0','S1','S2']):
        bridge(p,287,150+n*13,'100k','@'+net,G)
    for j in [0,1]:
        bridge(p,38+55*j,164,'100R','@ADC_'+'AB'[j],'@ADC'+str(j))
    notes(p,15,175,'ADC0 and ADC1',
          'Place 100R by the Pico. Keep the two lines short.',
          'RUN, VBUS and 3V3_EN are intentionally unused.')

def adc(b):
    p=Page(b,'ADC','16-bit CV acquisition','Four sequential bipolar inputs. Select the input window per channel. Auto-scan in ascending order at 32 k conversions/s aggregate.')
    p.heading(15,32,'01     /     U9     •     TSSOP-38')
    nets={1:'@SPI_TX',2:'@CONV_RST_N',3:G,4:G,5:'@ADC_REF',6:G,7:'@REFCAP',8:G,9:A,10:G,11:G,
          16:'@AIN1',17:G,18:'@AIN2',19:G,20:G,21:'@AIN3',22:G,23:'@AIN4',
          28:G,29:G,30:A,31:G,32:G,33:G,34:L,35:None,36:'@ADC_DO',37:'@SPI_CLK',38:'@ADC_CS_N'}
    connect(p,'ADS8684A',60,95,{i:nets.get(i) for i in range(1,39)},v='ADS8684AIDBT')
    notes(p,15,155,'Grounding',
          'REFSEL low enables the internal 4.096 V reference.',
          'Join each AIN ground to the quiet plane at U9.',
          'The unused channels are NC on the four-input part.',
          'Tie AUX and DAISY low. ALARM is unused.')
    p.line(112,29,112,187)
    p.heading(122,32,'02     /     Second low-pass section     •     first section at the jacks')
    for i in range(4):
        x=148+98*(i%2);y=44+32*(i//2)
        p.left(x-4,y,f'@CV{i+1}',8)
        p.R(x,y,'2k21  0.1%')
        p.wire((x+4,y),(x+31,y))
        p.shunt(x+14,y,'C','15n C0G',fp=CAP12)
        p.label(x+31,y,f'@AIN{i+1}')
        probe(p,x+45,y+12,f'@AIN{i+1}',f'Input {i+1}')
    p.line(121,98,315,98)
    p.heading(122,106,'03     /     Pin-local bypass and reference capacitors')
    for x,net,pair in [(131,A,'9 / 8'),(197,A,'30 / 31'),(263,L,'34 / 33')]:
        p.txt(x,114,'Supply pair '+pair,1.05,True)
        cap(p,x,126,'1u / 16V',net,fp=CAP8)
        cap(p,x+26,126,'22u / 16V',net,fp=CAP1210)
    cap(p,131,157,'22u / 16V','@ADC_REF',fp=CAP1210)
    cap(p,175,157,'22u / 16V','@REFCAP',fp=CAP1210)
    cap(p,210,157,'1u / 16V','@REFCAP',fp=CAP8)
    notes(p,239,149,'Pins 5 and 7 to pin 6',
          'Keep both returns short.',
          'Verify at least 10 uF effective',
          'per bulk capacitor at bias.',
          'No external reference loads.')
    p.txt(122,182,'Input codes before series loss     /     156.25 uV per count on either 10.24 V window.',1.12,True)

def dac(b):
    p=Page(b,'DAC','16-bit programmable outputs','DAC81404 in RHB0032E. Tie SENSEP directly to OUT at each pin. U11 handles patch faults and senses the protected outputs.')
    p.heading(15,32,'01     /     U10     •     synchronous update')
    nets={9:'@DAC_DO',10:'@SPI_CLK',11:'@SPI_TX',12:'@DAC_CS_N',13:L,14:G,15:L,16:L,
          25:G,26:'@DAC_REF',27:N,28:H,29:G,30:A,31:'@FAULT_N',32:'@CONV_RST_N',33:G}
    for i,(out,sense,ground,comp) in enumerate([(1,3,4,2),(8,6,5,7),(17,19,20,18),(24,22,21,23)]):
        nets.update({out:f'@DAC{i+1}',sense:f'@DAC{i+1}',ground:G,comp:None})
    connect(p,'DAC81404',61,90,nets,v='DAC81404RHBR')
    bridge(p,43,151,'10k',L,'@FAULT_N')
    probe(p,91,151,'@FAULT_N','Fault')
    notes(p,15,166,'Thermal pad 33',
          'Connect to the ground plane. Keep exposed holes out',
          'of solderable pads. Review the stencil before assembly.')
    p.line(114,29,114,186)
    p.heading(125,32,'02     /     Decoupling     •     one pair per supply')
    for j,(net,pair) in enumerate([(H,'28 / 29'),(N,'27 / 29'),(A,'30 / 14'),(L,'15 / 14')]):
        x=141+96*(j%2);y=54+36*(j//2)
        p.txt(x,y-12,'Supply pair '+pair,1.08,True)
        cap(p,x,y,'100n / 50V',net,fp=CAP8)
        cap(p,x+35,y,'10u / 35V' if j<2 else '4u7 / 16V',net,fp=CAP1210 if j<2 else CAP12)
    cap(p,142,121,'220n / 25V','@DAC_REF',fp=CAP8)
    p.txt(178,117,'REFIO to REFGND. Keep at least 150 nF effective at 2.5 V.',1.08)
    p.txt(178,124,'CCOMP floats. Keep each DAC pin load under 2 nF.',1.08)
    p.line(123,135,315,135)
    notes(p,125,144,'03     /     Start muted     •     never change a live range',
          'Keep each channel powered down while setting its range. Enable the internal reference first.',
          'Use range 1 for 0 to 10 V and range 5 for -5 to +5 V. Write the matching zero code.',
          'Commit all four registers with SOFT-LDAC before releasing power-down. LDAC and CLR stay high.',
          'The open-drain fault pin is available for probing. Read the status register in firmware.',
          'Confirm mixed ranges, reset glitches and settling with the LCD refreshing at full rate.')

def outputs(b):
    p=Page(b,'Outputs','Protected jack drivers','U11 senses each DC output after its series resistor. Local capacitive feedback closes the high-frequency loop at the amplifier pin.')
    for i in range(4):
        x=79+156*(i%2); y=65+61*(i//2)
        p.heading(x-63,y-33,f'0{i+1}     /     Channel {i+1}')
        p.obj('OPA4197',x,y,ref='U11',u=i+1)
        p.R(x-38,y+3,'2k21  0.1%')
        p.left(x-42,y+3,f'@DAC{i+1}',6)
        p.wire((x-34,y+3),(x-8,y+3))
        p.shunt(x-24,y+3,'C','10n C0G',fp=CAP12)
        p.wire((x-8,y-3),(x-14,y-3),(x-14,y-23),(x+9,y-23))
        p.R(x+13,y-23,'10k')
        p.wire((x+17,y-23),(x+41,y-23),(x+41,y))
        p.C(x,y-14,'220p C0G')
        p.wire((x-14,y-14),(x-4,y-14))
        p.wire((x+4,y-14),(x+13,y-14),(x+13,y))
        p.wire((x+8,y),(x+24,y))
        p.R(x+28,y,'1k  2W',fp='Resistor_SMD:R_2512_6332Metric')
        p.wire((x+32,y),(x+49,y))
        p.label(x+49,y,f'@OUT{i+1}')
    p.line(14,150,315,150)
    p.heading(15,158,'05     /     U11 bypass')
    p.obj('OPA4197',42,177,ref='U11',u=5,rp=(0,-9),vp=(0,-7))
    p.left(35,174,H)
    p.left(35,180,N)
    for i,net in enumerate((H,N)):
        cap(p,65+61*i,175,'100n / 50V',net,fp=CAP8)
        cap(p,92+61*i,175,'10u / 35V',net,fp=CAP1210)
    notes(p,194,158,'Bench checks',
          'The input filter pole is about 7.2 kHz. Return DC feedback',
          'from the core side of J2. Never route feedback through the stack.',
          'Test cable capacitance, short recovery and opposing voltages.',
          'Check resistor temperature and derating before fault testing.')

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
          'Each TRIG tip has its own receiver. S6.1 firmware forwards edges to empty jacks.',
          'The reverse diode limits negative base voltage. Check the threshold and empty-jack bias.')
    notes(p,176,169,'Timing limit',
          'Target tick is 31.25 us. Use latched edges for short triggers.',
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
    for n,(y,first,second) in enumerate([(62,'RATE','LEVEL'),(127,'SHAPE','KEY')]):
        p.heading(205,y-30,f'0{n+4}     /     ADC{n}      •      '+first+' and '+second)
        mux(p,247,y,n,['@'+kind+str(i) for kind in (first,second) for i in range(1,5)],'@ADC_'+'AB'[n])
    notes(p,205,163,'Readout',
          'Pin 3 is clockwise. Pin 1 returns to ground.',
          'Pin 2 feeds a local charge reservoir for the mux.',
          'Check settling after a full-scale change of address.',
          'Both 4051s run from 3V3 with VEE at ground.')

def interface(b):
    p=Page(b,'Interface','Keys, encoder and display','U102 slots 4 to 7 read KEY1 to KEY4 on GP27. Each voltage encodes one key plus two plugs. See Detect and Codes.')
    p.heading(15,32,'01     /     Channel select')
    for i in range(4):
        y=46+14*i
        p.obj('Key',40,y,f'KEY {i+1}')
        p.left(35,y,G)
        key='@KEY'+str(i+1)
        p.wire((45,y),(56,y))
        p.R(60,y,'8k25  0.1%',ref=f'R{124+i}')
        p.right(64,y,key)
        bridge(p,108,y,'4k99  0.1%','@SCAN3',key)
        bridge(p,153,y,'49k9  0.1%',key,G)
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
    p=Page(b,'CV','CV jack inputs','The first passive section limits current and filters patch signals. The second section is at U9 on the core board. TN opens on insertion. Empty channels read as zero in software.')
    for i in range(4):
        x=43+152*(i%2);y=55+49*(i//2)
        p.heading(x-26,y-21,f'0{i+1}     /     CV {i+1}    to    J102 pin {17+2*i}')
        p.obj('Jack',x,y+4,f'CV IN {i+1}',ref=f'J{111+i}')
        p.right(x+8,y+4,f'@TN_CV{i+1}')
        p.right(x+8,y+8,G)
        p.wire((x+8,y),(x+38,y))
        p.shunt(x+29,y,'R','120k',ref=f'R{120+i}',rp=(2,-1),vp=(2,1))
        p.R(x+42,y,'2k21  0.1%')
        p.wire((x+46,y),(x+84,y))
        p.shunt(x+62,y,'C','15n C0G',fp=CAP12)
        p.label(x+84,y,f'@CV{i+1}')
    p.line(14,133,315,133)
    notes(p,15,144,'05     /     Input windows',
          'Each CV tip can feed either the -5.12 to +5.12 V or 0 to 10.24 V ADC window.',
          'A wider +/-10.24 V window accepts both signs with a larger voltage step.',
          'Calibrate gain and zero for each input and range at the front jack.',
          'The 120k tip return gives about 107k total DC load. Measure source resistance errors.')
    notes(p,172,144,'06     /     Stack compatibility',
          'Use the S6.1 firmware for plug sensing. Never mate this panel to an S5.1 core.',
          'Pins 17, 19, 21 and 23 carry patch voltages. Even pins return to ground.',
          'Keep the input traces clear of LED returns and LCD drive signals.',
          'Test crosstalk while an adjacent output swings through its full range.')

def patch(b):
    p=Page(b,'Patch','Trigger plugs and outputs','The lower link carries trigger voltages to the core board and protected programmable outputs back to the panel.')
    p.heading(15,34,'01     /     Independent tips     •     software forwards TRIG 1 until the next plug')
    for i in range(4):
        x=32+75*i
        p.obj('Jack',x,59,'TRIG '+str(i+1),ref=f'J{121+i}')
        p.right(x+8,63,G)
        p.right(x+8,55,f'@TRIG{i+1}',24)
        p.right(x+8,59,f'@TN_TR{i+1}',10)
        p.txt(x-12,80,f'TN to U104{chr(65+i)} on Detect',1.08,True)
    p.line(14,93,315,93)
    p.heading(15,103,'02     /     0 to 10 V or -5 to +5 V     •     tip normals open')
    for i in range(4):
        x=56+75*i
        p.obj('OutJack',x,126,'OUT '+str(i+1),ref=f'J{131+i}')
        p.left(x-8,122,f'@OUT{i+1}',14)
        p.nc(x-8,126)
        p.left(x-8,130,G)
    p.line(14,144,315,144)
    notes(p,15,155,'Trigger path',
          'T is the tip. TN is the normally closed contact. S is the sleeve.',
          'A plug disconnects its own TN sensor even with 0 V at the tip.',
          'A gate or clock fed into TRIG 3 also reaches TRIG 4 when its jack is empty.',
          'The Pico forwards edges in firmware. There is no copper link between tips.')
    notes(p,169,155,'Jack hardware',
          'Use switched mono PJ301M12 sockets with a barrel relief hole.',
          'Verify T, TN and S by continuity before routing the panel.',
          'The output sockets have no connection on TN. Their 1k resistors are on the core.',
          'The separate CV sheet shows the four independently sensed CV inputs.')

def detection(b):
    p=Page(b,'Detect','Eight independent plug detectors','An inserted TS plug opens TN. The inverting input rises above TRIP and the open-drain output sinks through its code resistor. A grounded cable still counts as a plug.')
    for bank,kind in enumerate(('CV','TR')):
        x=15+154*bank
        p.heading(x,31,'0'+str(bank+1)+'     /     '+('CV     •     J111 to J114' if not bank else 'TRIG     •     J121 to J124'))
        for i in range(4):
            j=bank*4+i
            n=138+3*j
            y=52+37*i
            sig=kind+str(i+1)
            p.R(x+30,y,'560k  0.1%',ref=f'R{n}')
            p.left(x+26,y,'@TN_'+sig,5)
            p.wire((x+34,y),(x+91,y))
            p.R(x+51,y-8,'100k  0.1%',True,ref=f'R{n+1}',rp=(2,-1),vp=(2,1))
            p.wire((x+51,y-4),(x+51,y))
            p.wire((x+51,y-12),(x+51,y-15))
            p.label(x+51,y-15,'@SCAN3')
            p.shunt(x+51,y,'R','150k  0.1%',ref=f'R{n+2}',rp=(2,-1),vp=(2,1))
            p.obj('TLV7044',x+99,y+3,'TLV7044',ref=f'U{103+bank}',u=i+1)
            p.left(x+91,y+6,'@TRIP',5)
            p.right(x+107,y+3,'@'+sig+'_N',6)
            p.wire((x+75,y),(x+75,y-9))
            p.obj('Probe',x+79,y-9,sig,ref=f'TP{113+j}',rp=(0,-5),vp=(0,-3))
    p.line(163,29,163,180)
    p.txt(15,186,'TP113 to TP120     /     Nominal 1.80 V with a plug. Expect less than 1.75 V with the jack empty. Use a high-impedance probe. See Codes for the threshold, bypass and output loads.',1.08,True)

def codes(b):
    p=Page(b,'Codes','Plug and key readout','U102 slots 4 to 7 read one eight-level voltage per channel. A key and both plugs can be active together. ADC reference and SCAN3 track the same 3.0 V node.')
    p.heading(15,32,'01     /     Contact weights     •     open drain to KEY')
    for i in range(4):
        y=47+15*i
        key=f'@KEY{i+1}'
        bridge(p,48,y,'33k2  0.1%',f'@CV{i+1}_N',key,ref=f'R{128+2*i}')
        bridge(p,123,y,'16k5  0.1%',f'@TR{i+1}_N',key,ref=f'R{129+2*i}')
    p.line(163,29,163,101)
    p.heading(173,32,'02     /     Expected ADC1 readings     •     12 bit')
    for i,label in enumerate(('No plugs','CV only','TRIG only','Both plugs')):
        y=51+10*i
        if not i:
            for x,h in [(173,'Connection'),(225,'Released'),(265,'Held')]:p.txt(x,42,h,1.14,True)
        p.txt(173,y,label)
        p.txt(225,y,str((3723,3275,2920,2637)[i]))
        p.txt(265,y,str((2402,2207,2040,1898)[i]))
    p.txt(173,92,'Reject codes outside the eight windows. Confirm stable changes over 15 scans.',1.03)
    p.line(15,102,315,102)
    p.heading(15,111,'03     /     Ratiometric bias     •     TLV9001 in DBV')
    p.obj('TLV9001',57,138,'TLV9001',ref='U105')
    p.left(49,141,V,8)
    p.wire((49,135),(44,135),(44,124),(71,124),(71,138),(65,138))
    p.right(71,138,'@SCAN3',6)
    p.obj('Probe',104,127,'3.00 V',ref='TP121')
    p.left(100,127,'@SCAN3',4)
    p.R(134,126,'100k  0.1%',True,ref='R136',rp=(2,-1),vp=(2,1))
    p.wire((134,122),(134,117));p.label(134,117,'@SCAN3')
    p.wire((134,130),(134,137))
    p.shunt(134,137,'R','140k  0.1%',ref='R137',rp=(2,-1),vp=(2,1))
    p.right(134,137,'@TRIP',6)
    p.obj('Probe',104,147,'1.75 V',ref='TP122')
    p.left(100,147,'@TRIP',4)
    notes(p,15,160,'Placement',
          'Keep SCAN3 compact. Place R101, R103, R105 and R107 close to the buffer.',
          'Separate KEY traces from SPI and return all three bypass capacitors locally.',
          'Comparator outputs are open drain. Use TLV7044PWR, never the push-pull variant.',
          'Test actual ADC codes while all four keys are down and the screen is refreshing.')
    p.line(163,106,163,186)
    p.heading(173,111,'04     /     Detector supplies     •     3V3')
    for i in range(3):
        y=125+25*i
        k='TLV7044' if i<2 else 'TLV9001'
        p.obj(k,211,y,k,ref=f'U{103+i}',u=5 if i<2 else 2,rp=(0,-9),vp=(0,-7))
        p.left(204,y-3,D)
        p.left(204,y+3,G)
        cap(p,249,y,'100n',D,ref=f'C{121+i}')
        p.txt(273,y,'Pin 4 / 11' if i<2 else 'Pin 5 / 2',1.14,True)

reg('Probe','TP',[(circ(0,0,1.15),[pin(1,'~',-4,0,leng=2.85)])],
    'TestPoint:TestPoint_Pad_D1.5mm',True,False,(0,-4),(0,4))
def bench(b):
    front=b.front
    p=Page(b,'Bench','Test points and first power','Nominal values only. TP footprints are exposed 1.5 mm copper pads. Keep them accessible with the boards stacked.')
    if front:
        groups=[
            ('Panel supplies and address',[(G,'Meter return'),(D,'3.30 V'),(V,'3.000 V'),('@S2','Bank select')],
             'Confirm both mating faces before seating the display. Slot 4 selects LEVEL 1 and KEY 1. S0 is the least significant bit.'),
            ('First input filter section',[(f'@CV{i}','Empty bias') for i in range(1,5)],
             'Apply +10 V from a low impedance source. With the core connected expect about 9.978 V. Check the corresponding AIN on the core.'),
            ('Scan buses and display', [('@ADC_A','Rate or level'),('@ADC_B','Shape or key'),('@KEY1','2.73 V idle'),('@LCD_CS_N','Low in transfer')],
             'Use a scope. Advance one mux address every 125 us. Compare display transfers enabled and disabled. See Codes for all KEY levels.')]
    else:
        groups=[
            ('Rack power', [(G,'Meter return'),(P,'+12 V less Vf'),(N,'-12 V plus Vf'),('@REG5','5.0 V')],
             'Use current-limited supplies. With the panel and Pico removed, check both protected rails, the converters and VSYS first.'),
            ('Converter rails and VSYS', [(H,'+15 V filtered'),(A,'5.0 V'),(L,'3.30 V'),(X,'5 V less Vf')],
             'Measure under rack power. Check ripple when switching the screen and LEDs. Confirm TP1 stays low until all converter supplies settle.'),
            ('Local DAC outputs', [(f'@DAC{i}','0 V command') for i in range(1,5)],
             'For zero use code 0 on the positive range and 32768 on the bipolar range. Check all four outputs before and after the 1k resistors.')]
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
    for front,sheets in [(False,[supply,rails,logic,adc,dac,outputs,triggers,bench]),(True,[controls,interface,inputs,patch,detection,codes,bench])]:
        b=Project(front)
        for draw in sheets:draw(b)
        index(b)
        b.write(dest)
