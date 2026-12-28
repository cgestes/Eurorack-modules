"""Generate the Rastouille S7.5 KiCad projects (D1-Compact 18-jack + LED buttons + I2C + 74HCS165 + 74HC595). Use a fresh destination."""
from pathlib import Path
import sys, json, shutil, re

ROOT=Path(__file__).resolve().parent/'support'
if not ROOT.exists():ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'mixers/tools'))
import schematic as sch
from schematic import Board, Page, DB, reg, pin, rect, poly, circ, diode, libitem

ECO = '--eco' in sys.argv
sch.REV='S7.8' if ECO else 'S7.5'
sch.K='Rastouille'
SENSE_UP, SENSE_DOWN, TRIP = ('2M','4M7','1.904 V') if ECO else ('1M2','3M3','2.12 V')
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
       '@S0','@S1','@S2','@SR_LATCH','@LED1','@LED2','@LED3','@LED4','@SR_DATA',G,'@ADC_A','@ADC_B',G,V]
lower=[n for sig in (
    'TRIG1','TRIG2','TRIG3','TRIG4',
    'OUT1','OUT2','OUT3','OUT4',
    'CV1','CV2','CV3','CV4',
    'CLK_IN','RST_IN',
    'EOR1','EOR2','EOR3','EOR4') for n in ('@'+sig, G)]
assert len(upper)==26 and len(lower)==36

def block(name,pre,foot,left,right,w=10,dy=4,src=''):
    h=(max(len(left),len(right))-1)*dy//2+3
    ps=[]
    for side,rows in [(-1,left),(1,right)]:
        for j,r in enumerate(rows):
            if r:
                num,label,*kind=r
                ps.append(pin(num,label,side*(w+3),j*dy-(h-3),0 if side<0 else 180,kind[0] if kind else 'passive',3))
    reg(name,pre,[(rect(-w,-h,w,h),ps)],foot,False,True,(0,-h-4.9),(0,-h-2.7),src)

IN,OUT,PI,PO,BI='input','output','power_in','power_out','bidirectional'
gp={0:'EDGE1_N',1:'EDGE2_N',2:'EDGE3_N',3:'EDGE4_N',4:'I2C_SDA',5:'I2C_SCL',6:'SR_LATCH',7:'CAP_DATA',
    8:'LCD_DC',9:'CS_DRV',10:'CLK_DRV',11:'DIN_DRV',12:'ENC_A',13:'ENC_B',14:'ADC_SEL_N',15:'ENC_SW',
    16:'SPI_RX',17:'DAC_SEL_N',18:'SCK_SRC',19:'SDI_SRC',20:'S0_DRV',21:'S1',22:'S2',26:'ADC0',27:'ADC1',28:'LCD_RST_N'}
gpins=[1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]
def gp_kind(k):
    if k in (4,5): return BI
    if k in (0,1,2,3,7,12,13,15,16,26,27): return IN
    return OUT
pico={p:('GP'+str(k),gp_kind(k),'@'+gp[k]) for k,p in zip(gp,gpins)}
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
block('LV4T125','U',TSSOP14,[(2,'1A',IN),(5,'2A',IN),(9,'3A',IN),(12,'4A',IN),(1,'1OE_N',IN),(4,'2OE_N',IN),(10,'3OE_N',IN),(13,'4OE_N',IN)],
      [(3,'1Y',OUT),(6,'2Y',OUT),(8,'3Y',OUT),(11,'4Y',OUT),None,(14,'VCC',PI),(7,'GND',PI)],10,5,TI+'sn74lv4t125.pdf')
block('LVC1G125','U',SM+'-5',[(2,'A',IN),(1,'OE_N',IN)],[(4,'Y',OUT),(5,'VCC',PI),(3,'GND',PI)],9,6,TI+'sn74lvc1g125.pdf')
block('HC595','U',SO+'16_3.9x9.9mm_P1.27mm',
      [(14,'SER',IN),(11,'SRCLK',IN),(12,'RCLK',IN),(10,'SRCLR_N',IN),(13,'OE_N',IN),(16,'VCC',PI),(8,'GND',PI)],
      [(15,'QA',OUT),(1,'QB',OUT),(2,'QC',OUT),(3,'QD',OUT),(4,'QE',OUT),(5,'QF',OUT),(6,'QG',OUT),(7,'QH',OUT),(9,'QHp',OUT)],
      11,5,'https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf')
block('HCS165','U',SO+'16_3.9x9.9mm_P1.27mm',
      [(11,'D0',IN),(12,'D1',IN),(13,'D2',IN),(14,'D3',IN),(3,'D4',IN),(4,'D5',IN),(5,'D6',IN),(6,'D7',IN)],
      [(1,'PL_N',IN),(2,'CP',IN),(15,'CE_N',IN),(10,'DS',IN),(9,'Q7',OUT),(7,'Q7_N',OUT),(16,'VCC',PI),(8,'GND',PI)],
      11,5,'https://assets.nexperia.com/documents/data-sheet/74HCS165.pdf')
block('TCA9517A','U','Package_SO:VSSOP-8_3x3mm_P0.65mm',
      [(1,'VCCA',PI),(3,'SDAA',BI),(2,'SCLA',BI),(4,'GND',PI)],
      [(8,'VCCB',PI),(6,'SDAB',BI),(7,'SCLB',BI),(5,'EN',IN)],
      10,6,TI+'tca9517a.pdf')
block('I2C_hdr','J','Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
      [(1,'PWR'),(2,'GND'),(3,'SDA'),(4,'SCL')],[],7,5,'https://github.com/BelaPlatform/gliss-hardware')
reg('Inductor','L',[(rect(-2,-1,2,1)+poly((-2,0),(2,0)),
    [pin(1,'~',-4,0,0,leng=2),pin(2,'~',4,0,180,leng=2)])],
    'Inductor_SMD:L_Bourns-SRN4018',True,False,(0,-3.3),(0,-1.7),'https://www.bourns.com/docs/Product-Datasheets/srn4018.pdf')
reg('Jumper','JP',[(rect(-1.8,-.9,1.8,.9)+poly((-.6,-.9),(-.6,.9))+poly((.6,-.9),(.6,.9)),
    [pin(1,'1',-4,0,0,leng=2.2),pin(2,'2',4,0,180,leng=2.2)])],
    'Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm',True,False,(0,-3.2),(0,-1.6))

# ADS8688A: 8-channel pin-compatible TSSOP-38 (AIN2/3/4/5 reversed on package)
ADC='ADS8688' if ECO else 'ADS8688A'
block(ADC,'U','Package_SO:TSSOP-38_4.4x9.7mm_P0.5mm',
      [(16,'AIN0P',IN),(17,'AIN0GND',IN),(18,'AIN1P',IN),(19,'AIN1GND',IN),
       (21,'AIN2P',IN),(20,'AIN2GND',IN),(23,'AIN3P',IN),(22,'AIN3GND',IN),
       (25,'AIN4P',IN),(24,'AIN4GND',IN),(27,'AIN5P',IN),(26,'AIN5GND',IN),
       (12,'AIN6P',IN),(13,'AIN6GND',IN),(14,'AIN7P',IN),(15,'AIN7GND',IN),
       (10,'AUX_IN',IN),(11,'AUX_GND',IN),(4,'REFSEL',IN),(5,'REFIO'),(6,'REFGND',PI),(7,'REFCAP',OUT)],
      [(38,'CS_N',IN),(37,'SCLK',IN),(1,'SDI',IN),(36,'SDO','tri_state'),(2,'RST_PD_N',IN),(3,'DAISY',IN),(35,'ALARM',OUT),
       (9,'AVDD',PI),(8,'AGND',PI),(30,'AVDD',PI),(31,'AGND',PI),(32,'AGND',PI),
       (34,'DVDD',PI),(33,'DGND',PI),(28,'AGND',PI),(29,'AGND',PI)],16,4,TI+ADC.lower()+'.pdf')
block('DAC81404','U','Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm',
      [(12,'SYNC_N',IN),(10,'SCLK',IN),(11,'SDIN',IN),(9,'SDO','tri_state'),(13,'LDAC_N',IN),(16,'CLR_N',IN),
       (32,'RST_N',IN),(31,'FAULT_N','open_collector'),(26,'REFIO'),(25,'REFGND',PI),(28,'AVDD',PI),(27,'AVSS',PI),
       (29,'AGND',PI),(30,'DVDD',PI),(15,'IOVDD',PI),(14,'GND',PI),(33,'EP',PI)],
      [(n,k+letter,t) for letter,bank4 in zip('ABCD',[(1,3,4,2),(8,6,5,7),(17,19,20,18),(24,22,21,23)])
       for n,k,t in zip(bank4,('OUT','SENSEP','SENSEN','CCOMP'),(OUT,IN,IN,'passive'))],16,5,TI+'dac81404.pdf')

comparators=[]
for inv,pos,out in ((2,3,1),(6,5,7),(9,10,8),(13,12,14)):
    drawing,pins=sch.opunit(inv,pos,out)
    comparators.append((drawing,pins[:2]+[pin(out,'OD',8,0,180,'open_collector',3)]))
reg('TLV7044','U',comparators+[sch.powunit(4,11)],TSSOP14,False,True,(0,-8.2),(0,-6.6),TI+'tlv7044.pdf')
reg('OPA4991','U',sch.quad,TSSOP14,False,True,(0,-8.2),(0,-6.6),TI+'opa4991.pdf')
reg('OPA4197','U',sch.quad,TSSOP14,False,True,(0,-8.2),(0,-6.6),TI+'opa4197.pdf')
ypins=[13,14,15,12,1,5,2,4]
block('HC4051','U',SO+'16_3.9x9.9mm_P1.27mm',[(n,'Y'+str(i)) for i,n in enumerate(ypins)],
      [(16,'VCC',PI),(3,'Z'),(11,'S0',IN),(10,'S1',IN),(9,'S2',IN),(6,'EN_N',IN),(7,'VEE',PI),(8,'GND',PI)],
      11,5,'https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf')
block('R78E','U','Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT',[(1,'IN',PI),(2,'GND',PI)],[(3,'OUT',PO)],8,6,'https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf')
block('LCD_cable','J','Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
      [(i+1,x) for i,x in enumerate(('VCC','GND','DIN','CLK','CS','DC','RST','BL'))],[],7,5,'https://www.waveshare.com/wiki/1.47inch_LCD_Module')
block('Edit','SW','Rastouille:EC11E_Controls',
      [('C','COM'),('S2','SW'),('MP','CASE')],[('A','A'),('B','B'),('S1','SW')],10,8,'https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/')
# Vertical illuminated tactile button (NO switch pins 1/2 + integrated amber LED pins A/K)
block('KeyLED','SW',PANEL+'Thonk_LP_LED',
      [('1','SW1'),('A','LED+')],
      [('2','SW2'),('K','LED-')],8,6,'https://www.thonk.co.uk/shop/low-profile-led-buttons/')

for rev in [False,True]:
    t= -1 if rev else 1
    reg('SchottkyR' if rev else 'Schottky','D',[(diode(lambda x,y:(x*t,y))+poly((t,-1.3),(1.6*t,-1.3),(1.6*t,-.9))+poly((t,1.3),(.4*t,1.3),(.4*t,.9)),
    [pin(1 if rev else 2,'~',-4,0,leng=3),pin(2 if rev else 1,'~',4,0,180,leng=3)])],
    'Diode_SMD:D_SMA',True,False,(0,-4),(0,-2.3),'https://www.vishay.com/docs/88746/ss12.pdf')
reg('Reverse','D',[(diode(lambda x,y:(-y,-x)),[pin(1,'K',0,-4,270,leng=3),pin(2,'A',0,4,90,leng=3)])],
    'Diode_SMD:D_SOD-123',False,False,(6,-1),(6,1),'https://www.diodes.com/part/view/1N4148W')
block('LM4040','U',SM,[(1,'K'),(2,'A')], [None,(3,'AUX')],7,8,TI+'lm4040.pdf')
reg('OutJack','J',[(rect(-5,-6,5,6),[pin('T','T',-8,-4,0,leng=3),pin('TN','TN',-8,0,0,leng=3),
    pin('S','S',-8,4,0,leng=3)])],PANEL+'PJ301M12',True,True,(0,-9),(0,-7.3))
DB['Jack']['foot']=PANEL+'PJ301M12'
DB['Pot']['foot']=PANEL+'Alpha_T18_single'
DB['MMBT3904']['src']='https://www.onsemi.com/download/data-sheet/pdf/mmbt3904lt1-d.pdf'

mods=[f'@MOD{i}' for i in range(1,5)]
stack_x=mods+[G,G,'@XD5','@XD6']
link_x=[V,*mods,G,'@XD5','@BIAS_X','@XD6',G,'@CV5',G,'@CV6',G]
block('XLink','J','Connector_JST:JST_SH_BM14B-SRSS-TB_1x14-1MP_P1.00mm_Vertical',
      [(i+1,net[1:]) for i,net in enumerate(link_x)]+[('MP','SHIELD')],[],10,5,'https://www.jst-mfg.com/product/pdf/eng/eSH.pdf')


for rows,nets_src in [(13,upper),(18,lower),(4,stack_x)]:
    for typ in ['PinHeader','PinSocket']:
        pins=[]
        dy = 4 if rows==18 else 5
        top_y = -(rows-1)*dy//2
        for j in range(rows):
            for side in (-1,1):
                num=2*j+(1 if side<0 else 2)
                net=nets_src[num-1]
                kind='passive'
                if typ=='PinSocket':
                    if net==D or net==G:kind=PO if num in [1,2] and rows==13 else 'passive'
                    elif net in ['@S0','@S1','@S2','@SR_LATCH']:kind=OUT
                pins.append(pin(num,'~',side*6,top_y+dy*j,0 if side<0 else 180,kind,3))
        reg(typ+str(rows),'J',[(rect(-3,top_y-3,3,top_y+dy*(rows-1)+3),pins)],
            f'Connector_{typ}_2.54mm:{typ}_2x{rows:02d}_P2.54mm_Vertical',False,False,(0,top_y-7.5),(0,top_y-5.3))

class Project(Board):
    def __init__(self,front):
        self.front=front
        role='X' if front==2 else 'Panel' if front else 'Core'
        super().__init__('Rastouille-'+role,'Rastouille    /    '+role+' board',
            'S7.5     /     16 HP main module + optional 4 HP X      •      Engineering review      /      Not for fabrication')
    def new(self,p,tile=None):
        self.seq[p]+=1
        return p+str(self.seq[p]+(100*int(self.front)))
    def write(self,base):
        folder=base/self.name
        folder.mkdir(parents=True)
        for t in self.pages:
            s=t.render([t]).replace('B:MIX family','MODUL.ARCORE    /    Rastouille').replace('Sheet index','Board interface')
            if ECO:
                s=s.replace('S7.5','S7.8').replace('ADS8688A', ADC).replace('protected follower','unity follower')
                s=s.replace('open-drain comparator','push-pull comparator')
                s=s.replace('4 HP X','12 HP J1.2')
                # Update accessory names in prose only. Keep the harness net BIAS_X.
                s=re.sub(r'^\(text "[^"]*',lambda m: re.sub(r'\bX\b','J1.2',m[0]),s,flags=re.M)
            elif self.front == 1:
                s=s.replace('(rev "S7.5")','(rev "S7.5.1")').replace('Pair only S7.5 boards.', 'S7.5.1 Controls mates with S7.5 Core.')
            (folder/(t.file+'.kicad_sch')).write_text(s)
        lib=sorted({k for t in self.pages for k in t.lib})
        (folder/'Rastouille.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(libitem(k) for k in lib)+')\n')
        (folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Rastouille")(type "KiCad")(uri "${KIPRJMOD}/Rastouille.kicad_sym")(options "")(descr "Rastouille '+sch.REV+'")))\n')
        if self.front:
            dest=folder/'Rastouille.pretty'
            dest.mkdir()
            source = ROOT / ('controls' if self.front == 1 else 'hardware/Panel.pretty')
            for f in source.glob('*.kicad_mod'):
                shutil.copyfile(f, dest/f.name)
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
def probe(p,x,y,net,label):
    p.obj('Probe',x,y,label)
    p.left(x-4,y,net,6)

reg('Probe','TP',[(circ(0,0,1.15),[pin(1,'~',-4,0,leng=2.85)])],
    'TestPoint:TestPoint_Pad_D1.5mm',True,False,(0,-4),(0,4))

def index(b):
    p=b.root
    f=b.front
    p.heading(15,32,'01     /     Upper link    •    control, shift bus, ADC')
    p.heading(114,32,'02     /     Lower link    •    18 patch jacks')
    for x,y,nets in [(56,76,upper),(150,82,lower)]:
        n=len(nets)//2
        k=('PinSocket' if f else 'PinHeader')+str(n)
        connect(p,k,x,y,dict(enumerate(nets,1)),v=('Socket' if f else 'Header')+f'    2 x {n}')
    p.line(205,29,205,186)
    p.heading(216,32,'03     /     Schematic sheets')
    for j,page in enumerate(b.pages[1:]):
        p.sheet(page,216,37+j*12.3,97)
    notes(p,15,123,'Mating view    /    2.54 mm pitch',
          'Core J1 (2x13) mates Panel J101. Core J2 (2x18) mates Panel J102.',
          'Pin numbers match across both links. Even pins of J2/J102 are GND.',
          'J2 carries TRIG1-4, OUT1-4, CV1-4, CLK, RST and EOR1-4.',
          'Pair only S7.5 boards. Header positions differ from S7.')
    notes(p,15,152,'S7.5 upgrades',
          'D1-Compact 16 HP panel: 18 jacks @ 60 deg, 4 illuminated keys.',
          'ADS8688A reads CV1-6 + CLK + RST. 74HC595 + LV4T125 drive LED/EOR.',
          '4x 74HCS165 read 8 edge bits, 8 levels, 4 keys and 12 plug states.',
          'J5 to J104 links X controls. J6 to J201 connects the 4 HP X.')
    p.txt(216,186,'Use DAC80504 firmware and J1.2 only.' if ECO else 'Use S7.5 firmware only. Never mix revisions.',1.08,True)
    p.line(15,181,192,181)
    p.txt(15,187,'Rastouille S7.5    /    16 HP D1-Compact    /    18 jacks    •    4 LED keys    •    I2C',1.18,True)

def supply(b):
    p=Page(b,'Supply','Power and reference','Protect each rack rail independently. The 3.0 V shunt is used only by the Pico ADC and up to sixteen pots.')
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
          'Pins 1 and 2 go to -12 V. Pins 9 and 10 go to +12 V.',
          'Pins 3 through 8 join the ground plane. Mark pin 1 on rack side.',
          'SS14 cathode faces load on +12 V and header on -12 V.',
          'Negative electrolytic C4 has its positive end at ground.')
    p.heading(175,72,'Power sources for ERC    /    protected side')
    for j,net in enumerate((G,P,N,X)):flag(p,182+j*32,83,net)
    p.line(14,96,315,96)
    p.heading(15,104,'02     /     Rack to VSYS     •     leave Pico VBUS open')
    p.left(34,119,P)
    p.wire((34,119),(63,119))
    p.shunt(43,119,'C','4u7 / 50V',fp=CAP12)
    p.obj('R78E',74,122,'R-78E5.0-0.5')
    p.left(63,125,G)
    p.wire((85,119),(123,119))
    p.wire((94,119),(94,113))
    p.label(94,113,'@REG5',-1)
    p.shunt(103,119,'C','10u / 50V X5R' if ECO else '10u / 16V',fp=CAP12)
    p.obj('Schottky',127,119,'SS14')
    p.wire((131,119),(163,119))
    p.shunt(144,119,'C','10u / 50V X5R' if ECO else '10u / 16V',fp=CAP12)
    p.label(163,119,X)
    notes(p,184,111,'USB and rack power',
          'Pico includes a VBUS diode. D3 isolates the rack converter.',
          'USB runs Pico, LCD, illuminated buttons, 74HCS165 and TCA9517A.',
          'U7, U8 and U13 have Ioff partial-power-down isolation.',
          'Budget LCD (~47 mA) + 4 button LEDs (~12 mA) on 3V3.')
    p.line(14,145,315,145)
    p.heading(15,153,'03     /     ADC reference    •    Pico pin 35')
    p.left(36,169,D)
    p.R(40,169,'68R' if ECO else '330R')
    p.wire((44,169),(85,169))
    p.wire((57,169),(57,163))
    p.label(57,163,V)
    p.obj('LM4040',95,173,'LM4040AIM3-3.0' if ECO else 'LM4040A30IDBZR')
    p.left(85,177,G)
    p.right(105,177,G)
    cap(p,137,173,'4u7 / 25V X5R' if ECO else '4u7 / 10V',D,fp=CAP8)
    notes(p,173,158,'Reference loading',
          'REF3 now drives up to sixteen B100k pots and Pico ADC_VREF.',
          'Plug detectors run ratiometrically from 3V3 — no REF3 buffer.',
          'Tie auxiliary pin 3 to anode. Return both near Pico AGND.',
          '68R in parallel with Pico 201R for J1.' if ECO else '330R in parallel with Pico 201R maintains shunt current.')

DB['RailClamp']=dict(DB['Schottky'],name='RailClamp',foot='Diode_SMD:D_SOD-128',src='https://assets.nexperia.com/documents/data-sheet/PMEG3030EP.pdf')

def rails(b):
    p=Page(b,'Rails','Converter supplies and reset','TEC 2-1213WI + LC pi-filter for 16-bit V15 headroom. VA5 and VIO3 run from rack power only.')
    p.heading(15,32,'01     /     Output headroom     •     LC pi-filtered +15 V')
    connect(p,'TEC2',59,52,{1:G,2:P,3:None,5:None,6:'@BOOST',7:G,8:None},v='TEC 2-1213WI')
    cap(p,23,58,'4u7 / 50V',P,fp=CAP12)
    cap(p,107,55,'10u / 35V','@BOOST',fp=CAP1210)
    p.obj('Inductor',150,50,'22uH  SRN4018')
    p.left(146,50,'@BOOST')
    p.right(154,50,H)
    cap(p,182,55,'47u / 25V',H,kind='CPV')
    cap(p,206,55,'100n / 50V',H,fp=CAP8)
    flag(p,154,65,H)
    for y,anode,cathode,ref in [(44,G,H,'D12'),(59,N,G,'D13')]:
        p.obj('RailClamp',269,y,'PMEG3030EP',ref=ref)
        p.left(265,y,anode,7)
        p.right(273,y,cathode,7)
    p.txt(225,33,'D12 / D13    •    place by U10. Scope both rails at startup.',1.08,True)
    p.txt(225,69,'Verify reverse excursions below 0.30 V with either rail absent.',1.02)
    p.line(14,73,315,73)
    p.heading(15,81,'02     /     Quiet analogue rail and converter logic')
    for i,(net,rail,v) in enumerate([(P,A,'TPS7B6950QDCYRQ1'),(A,L,'TPS7B6933QDCYRQ1')]):
        x=60+149*i
        connect(p,'TPS7B69',x,102,{1:net,2:G,3:rail,4:G},v=v)
        cap(p,x-37,105,'4u7 / 50V' if not i else '1u / 16V',net,fp=CAP12 if not i else CAP8)
        cap(p,x+36,105,'4u7 / 16V',rail,fp=CAP12)
        bridge(p,x+65,103,'10k' if not i else '2k2',rail,G)
    p.txt(15,120,'R2 holds VA5 below 30k to ground with rack off (ADS8688A protection). R3 bleeds VIO3. Both regulator tabs connect to ground.',1.08)
    p.line(14,127,315,127)
    p.heading(15,136,'03     /     Hold ADC in reset during VIO3 startup' if ECO else '03     /     Hold converters in reset during VIO3 startup')
    connect(p,'TLV803E',60,160,{1:G,2:'@CONV_RST_N',3:L},v='TLV803EA29DBZR')
    cap(p,23,161,'100n',L)
    bridge(p,127,158,'10k',L,'@CONV_RST_N')
    notes(p,179,145,'Reset release',
          'U6 open-drain 2.93 V threshold and 200 ms nominal delay.',
          'Wait for reset release and internal refs before enabling DAC.',
          'U6 watches VIO3 only; verify V15 and -12A separately on bring-up.',
          'Periodically verify DAC DEVICEID/STATUS in instrument firmware',
          'to detect rack power cycling while USB keeps Pico alive.')
    probe(p,128,178,'@CONV_RST_N','Reset')

def logic(b):
    p=Page(b,'Control','Pico 2, SPI0, shift bus and I2C','GP4/5 drive rear 4-pin I2C0 via TCA9517A. GP6 loads the chain and latches LED/EOR. GP7 reads U23. GP20 shifts all four input bytes.')
    p.heading(15,31,'01     /     Controller')
    connect(p,'Pico_2',60,95,{i:r[2] for i,r in pico.items()},v='Raspberry Pi Pico 2')
    p.line(108,28,108,188)

    # Section 02: SPI0 with Pico-present U7 OE gating and VIO3 CS pull-ups
    p.heading(115,31,'02     /     SPI0 (mode 1) + Pico-present CS guard')
    connect(p,'LVC125',147,56,{1:'@U7_OE_N',2:'@SCK_SRC',3:'@CLK_BUF',4:'@U7_OE_N',5:'@SDI_SRC',6:'@TX_BUF',7:G,
                              8:'@ADC_CS_N',9:'@ADC_SEL_N',10:'@U7_OE_N',11:'@DAC_CS_N',12:'@DAC_SEL_N',13:'@U7_OE_N',14:L},v='74LVC125APW')
    cap(p,183,68,'100n',L)
    # Q5 senses 3V3 so U7 is Hi-Z when Pico is unpopulated; VIO3 pull-ups keep CS high.
    p.obj('MMBT3904',222,66,'MMBT3904',ref='Q5',rp=(4,-1),vp=(4,1))
    p.R(208,66,'100k')
    p.left(204,66,D)
    p.wire((212,66),(217,66))
    p.shunt(214,66,'R','100k',dist=7)
    p.wire((224,72),(224,77));p.label(224,77,G)
    p.R(224,52,'10k',True,rp=(2,-1),vp=(2,1))
    p.wire((224,48),(224,45));p.label(224,45,L)
    p.wire((224,56),(224,60))
    p.right(224,58,'@U7_OE_N',5)

    for n,(net,out) in enumerate([('CLK_BUF','SPI_CLK'),('TX_BUF','SPI_TX')]):
        bridge(p,252,39+9*n,'33R','@'+net,'@'+out)
    for n,net in enumerate(['ADC_CS_N','DAC_CS_N']):
        bridge(p,296,39+9*n,'10k',L,'@'+net)
    for n,net in enumerate(['ADC_SEL_N','DAC_SEL_N','SCK_SRC','SDI_SRC']):
        bridge(p,296,57+9*n,'10k' if n<2 else '47k',D if n<2 else G,'@'+net)

    connect(p,'LVC1G125',147,94,{1:G,2:'@RX_BUS',3:G,4:'@RX_DRV',5:D},v='SN74LVC1G125DBVR')
    cap(p,180,94,'100n',D)
    bridge(p,213,88,'150R','@RX_DRV','@SPI_RX')
    bridge(p,213,100,'47k','@RX_BUS',G)
    for n,net in enumerate(['ADC_DO','DAC_DO']):
        bridge(p,258,88+n*12,'100R','@'+net,'@RX_BUS')

    p.line(113,110,315,110)

    # Section 03: 74HC595 output shift register (LED1-4 + EOR1-4)
    p.heading(115,115,'03     /     Output expander (LED1-4 + EOR1-4)')
    connect(p,'HC595',148,147,{14:'@SDI_SRC',11:'@SCK_SRC',12:'@SR_LATCH',10:D,13:G,16:D,8:G,
                               15:'@LED1',1:'@LED2',2:'@LED3',3:'@LED4',
                               4:'@EOR_L1',5:'@EOR_L2',6:'@EOR_L3',7:'@EOR_L4',9:None},v='74HC595D',ref='U12')
    cap(p,183,166,'100n',D)
    bridge(p,183,124,'10k',D,'@SR_LATCH')

    p.line(201,112,201,188)

    # Section 04: Rear 4-pin I2C0 header for Bela Gliss / Trill via TCA9517A
    p.heading(206,115,'04     /     Rear I2C0 (Gliss / Trill)')
    # B-side on Pico (GP4/GP5), A-side on external J4 (no static offset on external bus, full Ioff!)
    connect(p,'TCA9517A',234,136,{1:D,2:'@I2C_EXT_SCL',3:'@I2C_EXT_SDA',4:G,
                                  5:D,6:'@I2C_SDA',7:'@I2C_SCL',8:D},v='TCA9517ADGK',ref='U14')
    cap(p,209,154,'100n',D)
    cap(p,262,154,'100n',D,ref='C59')
    bridge(p,288,123,'4k7',D,'@I2C_SDA')
    bridge(p,288,131,'4k7',D,'@I2C_SCL')
    # Solder-jumpered external pull-ups + 100R series protection + 3V3 power jumper
    p.obj('Jumper',276,143,'JP_SDA',ref='JP2')
    p.left(272,143,D)
    p.wire((280,143),(284,143))
    p.R(288,143,'4k7')
    p.right(292,143,'@I2C_EXT_SDA')

    p.obj('Jumper',276,152,'JP_SCL',ref='JP3')
    p.left(272,152,D)
    p.wire((280,152),(284,152))
    p.R(288,152,'4k7')
    p.right(292,152,'@I2C_EXT_SCL')

    bridge(p,232,165,'100R','@I2C_EXT_SDA','@J4_SDA')
    bridge(p,232,173,'100R','@I2C_EXT_SCL','@J4_SCL')
    p.obj('Jumper',232,181,'JP_3V3',ref='JP1')
    p.left(228,181,D)
    p.right(236,181,'@J4_PWR')

    connect(p,'I2C_hdr',297,172,{1:'@J4_PWR',2:G,3:'@J4_SDA',4:'@J4_SCL'},v='I2C  1x4',ref='J4')

    # LCD & ADC series/pull resistors bottom-left under Pico
    for n,(net,out) in enumerate([('CLK_DRV','LCD_SCK'),('DIN_DRV','LCD_DIN'),('CS_DRV','LCD_CS_N')]):
        bridge(p,30,156+8*n,'33R','@'+net,'@'+out)
    for n,net in enumerate(['CS_DRV','LCD_RST_N']):
        bridge(p,66,156+8*n,'10k',D,'@'+net)
    for n,net in enumerate(['S0','S1','S2']):
        bridge(p,96,156+8*n,'100k','@'+net,G)
    bridge(p,98,182,'33R','@S0_DRV','@S0',ref='R335')
    for j in [0,1]:
        bridge(p,30+42*j,182,'100R','@ADC_'+'AB'[j],'@ADC'+str(j))

reg('ADA4096','U',sch.quad,TSSOP14,False,True,(0,-8.2),(0,-6.6),
    'https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf')

def buffers(b):
    p=Page(b,'Buffers','High impedance pitch inputs','One unity-gain buffer per CV. Panel returns set the nominal 2.2 Mohm DC load. U16 on Capture and Expansion buffers CLK, RST and X.')
    for i in range(4):
        x=72+152*(i%2);y=54+46*(i//2)
        p.heading(x-54,y-21,f'0{i+1}     /     CV {i+1}     to     ADC filter {i+1}')
        p.obj('OPA4991' if ECO else 'ADA4096',x,y,'OPA4991IPWR' if ECO else 'ADA4096-4ARUZ',ref='U15',u=i+1)
        p.left(x-8,y+3,f'@CV{i+1}',22)
        p.wire((x-8,y-3),(x-16,y-3),(x-16,y-14),(x+18,y-14),(x+18,y))
        p.right(x+8,y,f'@BUF{i+1}',25)
        p.txt(x-54,y+12,'Panel 2k21 / 2.2 nF  >  U15  >  Core 2k21 / 22 nF  >  U9',1.06)
    p.line(14,122,315,122)
    p.heading(15,129,'05     /     U15 supplies')
    p.obj('OPA4991' if ECO else 'ADA4096',42,155,'OPA4991IPWR' if ECO else 'ADA4096-4ARUZ',ref='U15',u=5,rp=(0,-9),vp=(0,-7))
    p.left(35,152,H)
    p.left(35,158,N)
    cap(p,77,155,'100n / 50V',H,fp=CAP8,ref='C64')
    cap(p,111,155,'100n / 50V',N,fp=CAP8,ref='C65')
    notes(p,153,132,'Pitch calibration',
          'Measure each patched jack at zero and a reference voltage.',
          'Only the Core 2k21 carries the converter bias current.',
          'Ignore unpatched CV. TN detection biases an empty input.',
          'Verify rail sequencing with active sources before enabling outputs.',
          'Check negative full scale at low line and with the rack off.')

def adc(b):
    p=Page(b,'ADC','16-bit CV, CLK and RST acquisition','ADS8688A scans CV1-4, CLK, RST and X CV5-6. AIN6P and AIN7P filters are on the Expansion sheet.')
    p.heading(15,32,'01     /     U9     •     ADS8688A (TSSOP-38)')
    nets={1:'@SPI_TX',2:'@CONV_RST_N',3:G,4:G,5:'@ADC_REF',6:G,7:'@REFCAP',8:G,9:A,10:G,11:G,
          12:'@AIN7',13:G,14:'@AIN8',15:G,
          16:'@AIN1',17:G,18:'@AIN2',19:G,20:G,21:'@AIN3',22:G,23:'@AIN4',
          24:G,25:'@AIN5',26:G,27:'@AIN6',
          28:G,29:G,30:A,31:G,32:G,33:G,34:L,35:None,36:'@ADC_DO',37:'@SPI_CLK',38:'@ADC_CS_N'}
    connect(p,ADC,60,90,{i:nets[i] for i in range(1,39)},v='ADS8688IDBT' if ECO else 'ADS8688AIDBT')
    notes(p,15,155,'Channel map',
          'AIN0-3 = CV1-4. AIN4 = CLK_IN. AIN5 = RST_IN.',
          'AIN6 and AIN7 = CV5 and CV6. AUX_IN grounded.',
          '8-channel auto-scan @ 32 kS/s = 4 kS/s each.',
          'REFSEL low enables internal 4.096 V reference.',
          'Range 0 (+/-10.24 V). Calibrate per channel and range.')
    p.line(112,29,112,187)
    p.heading(122,32,'02     /     Second RC section (CV1-4, CLK, RST)')
    inputs_list=[('@CV1','@AIN1','CV1'),('@CV2','@AIN2','CV2'),
                 ('@CV3','@AIN3','CV3'),('@CV4','@AIN4','CV4'),
                 ('@BUF_CLK','@AIN5','CLK'),('@BUF_RST','@AIN6','RST')]
    for i,(src,dst,lbl) in enumerate(inputs_list):
        x=144+98*(i%2);y=43+24*(i//2)
        p.left(x-4,y,f'@BUF{i+1}' if i<4 else src,8)
        p.R(x,y,'2k21  0.1%')
        p.wire((x+4,y),(x+30,y))
        p.shunt(x+14,y,'C','22n C0G',fp=CAP12,dist=7)
        p.label(x+30,y,dst)
        probe(p,x+44,y+10,dst,lbl)
    p.line(121,116,315,116)
    p.heading(122,122,'03     /     Pin-local bypass and reference capacitors')
    for x,net,pair in [(131,A,'9 / 8'),(197,A,'30 / 31'),(263,L,'34 / 33')]:
        p.txt(x,129,'Supply pair '+pair,1.02,True)
        cap(p,x,141,'1u / 16V',net,fp=CAP8)
        cap(p,x+26,141,'22u / 16V',net,fp=CAP1210)
    cap(p,131,170,'22u / 16V','@ADC_REF',fp=CAP1210)
    cap(p,175,170,'22u / 16V','@REFCAP',fp=CAP1210)
    cap(p,210,170,'1u / 16V','@REFCAP',fp=CAP8)
    notes(p,239,161,'Pins 5 & 7 to pin 6',
          'Keep returns short.',
          '>=10 uF effective @ bias.',
          'No external REF load.')

block('DAC80504','U','Package_DFN_QFN:Texas_RTE0016D_WQFN-16-1EP_3x3mm_P0.5mm_EP0.8x0.8mm',
      [(12,'CS_N',IN),(13,'SCLK',IN),(14,'SDI',IN),(15,'SDO','tri_state'),
       (11,'LDAC_N',IN),(9,'RSTSEL',IN),(8,'GAIN',IN),(10,'REFDIV',IN)],
      [(2,'OUT0',OUT),(3,'OUT1',OUT),(4,'OUT2',OUT),(5,'OUT3',OUT),
       (1,'REF',OUT),(7,'VDD',PI),(16,'VIO',PI),(6,'GND',PI),(17,'EP',PI)],14,7,TI+'dac80504.pdf')

def eco_dac(b):
    p=Page(b,'DAC','16-bit centered outputs','DAC80504RTET. Midscale reset. Full reference and unity gain. U11 converts the four unipolar outputs to jack CV.')
    p.heading(15,32,'01     /     U10     •     synchronous SPI')
    connect(p,'DAC80504',64,84,dict(enumerate([
        '@DAC_REF','@DAC1','@DAC2','@DAC3','@DAC4',G,A,G,L,G,L,
        '@DAC_CS_N','@SPI_CLK','@SPI_TX','@DAC_DO',L,G],1)),v='DAC80504RTET')
    # Preserve all unrelated reference numbers. TP8 now measures REF.
    assert b.seq['R']==42 and b.seq['C']==36
    b.seq['R']=43
    b.seq['C']=40
    probe(p,67,133,'@DAC_REF','DAC REF')
    notes(p,15,149,'RTE0016D     /     Ground EP17',
          'Connect the exposed pad to the ground plane.',
          'Pin 9 high sets all four channels to code 32768 on reset.',
          'Pins 8 and 10 low select a 0 to 2.5 V DAC span.')
    p.line(120,29,120,186)
    p.heading(132,32,'02     /     Local bypass and shared reference')
    for j,(net,pair) in enumerate([(A,'7 / 6'),(L,'16 / 6')]):
        x=149+92*j
        p.txt(x,45,'Supply pair '+pair,1.08,True)
        cap(p,x,61,'100n / 50V',net,fp=CAP8)
        cap(p,x+36,61,'4u7 / 16V',net,fp=CAP12)
    cap(p,149,98,'220n / 25V','@DAC_REF',fp=CAP8)
    p.txt(181,98,'Keep at least 150 nF effective at 2.5 V.',1.08)
    notes(p,132,127,'03     /     S7.8 firmware only',
          'Read DEVICE ID before writes. Do not ground outputs with PWDWN.',
          'Use SYNC bits 0..3, write 08h..0Bh, then TRIGGER bit 4.',
          'Zero at the jack requires 1.25 V at each local output.',
          'Check reference coupling, reset transients and rail sequencing.')

def dac(b):
    if ECO:
        return eco_dac(b)
    p=Page(b,'DAC','16-bit programmable outputs','DAC81404 in RHB0032E. Local SENSEP at each pin. U11 handles patch faults and senses protected outputs.')
    p.heading(15,32,'01     /     U10     •     synchronous update')
    nets={9:'@DAC_DO',10:'@SPI_CLK',11:'@SPI_TX',12:'@DAC_CS_N',13:L,14:G,15:L,16:L,
          25:G,26:'@DAC_REF',27:N,28:H,29:G,30:A,31:'@FAULT_N',32:'@CONV_RST_N',33:G}
    for i,(out,sense,ground,comp) in enumerate([(1,3,4,2),(8,6,5,7),(17,19,20,18),(24,22,21,23)]):
        nets.update({out:f'@DAC{i+1}',sense:f'@DAC{i+1}',ground:G,comp:None})
    connect(p,'DAC81404',61,90,nets,v='DAC81404RHBR')
    bridge(p,43,151,'10k',L,'@FAULT_N')
    probe(p,91,151,'@FAULT_N','Fault')
    notes(p,15,166,'Thermal pad 33',
          'Connect to ground plane (4-layer Core recommended).',
          'Keep exposed holes out of solderable pads.')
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
          'Keep each channel powered down while setting DACRANGE.',
          'Range 1 = 0..10 V, Range 5 = -5..+5 V. Write matching zero code.',
          'Commit with SOFT-LDAC before releasing power-down.',
          'Check mixed ranges, reset glitches and V15 ripple on bench.')

def outputs(b):
    p=Page(b,'Outputs','Protected CV and EOR jack drivers',
           'U11 senses each jack after 1k. Gain 26/3 about half DAC_REF. Local 180 pF compensation.' if ECO else 'U11 senses the jack after 1k. Local 180 pF and series 82k / 2n2 feedback damp capacitive loads. U13 drives EOR1-4.')
    for i in range(4):
        x=79+156*(i%2); y=55+50*(i//2)
        p.heading(x-63,y-25,f'0{i+1}     /     OUT {i+1}')
        p.obj('OPA4991' if ECO else 'OPA4197',x,y,'OPA4991IPWR' if ECO else 'OPA4197',ref='U11',u=i+1,rp=(0,-7.5),vp=(0,-5.9))
        p.R(x-38,y+3,'2k21  0.1%')
        p.left(x-42,y+3,f'@DAC{i+1}',6)
        p.wire((x-34,y+3),(x-8,y+3))
        p.shunt(x-24,y+3,'C','10n C0G',fp=CAP12,dist=7)
        p.wire((x-8,y-3),(x-14,y-3),(x-14,y-20),(x+9,y-20))
        p.R(x+13,y-20,'100k  0.1%' if ECO else '4k7')
        p.wire((x+17,y-20),(x+41,y-20),(x+41,y))
        p.C(x+6,y-9,'180p C0G')
        p.wire((x-14,y-9),(x+2,y-9))
        p.wire((x+10,y-9),(x+13,y-9),(x+13,y))
        if ECO:
            # Three shunt legs share the inverting node at pin 2.
            for off,ref,value,target in [(-17,72+i,'30k',G),(-11,336+i,'100k','@DAC_REF'),(-5,340+i,'30k','@DAC_REF')]:
                p.wire((x-14,y+off),(x-25,y+off))
                p.R(x-29,y+off,value+'  0.1%',ref=f'R{ref}')
                p.left(x-33,y+off,target,8)
        else:
            p.R(x-7,y-15,'82k',ref=f'R{72+i}')
            p.C(x+6,y-15,'2n2 C0G',ref=f'C{60+i}')
            p.wire((x-14,y-15),(x-11,y-15))
            p.wire((x-3,y-15),(x+2,y-15))
            p.wire((x+10,y-15),(x+13,y-15),(x+13,y-9))
        p.wire((x+8,y),(x+24,y))
        p.R(x+28,y,'1k  2W',fp='Resistor_SMD:R_2512_6332Metric')
        p.wire((x+32,y),(x+49,y))
        p.label(x+49,y,f'@OUT{i+1}')
    p.line(14,122,315,122)
    p.heading(15,128,'05     /     U11 bypass')
    p.obj('OPA4991' if ECO else 'OPA4197',38,150,'OPA4991IPWR' if ECO else 'OPA4197',ref='U11',u=5,rp=(0,-9),vp=(0,-7))
    p.left(31,147,H)
    p.left(31,153,N)
    for i,net in enumerate((H,N)):
        cap(p,58+42*i,150,'100n / 50V',net,fp=CAP8)
        cap(p,77+42*i,150,'10u / 35V',net,fp=CAP1210)
    p.line(130,124,130,188)
    p.heading(138,128,'06     /     EOR1-4 gate outputs (0 to 5 V, Ioff-safe)')
    connect(p,'LV4T125',166,158,{1:G,2:'@EOR_L1',3:'@EOR_D1',4:G,5:'@EOR_L2',6:'@EOR_D2',7:G,
                                 8:'@EOR_D3',9:'@EOR_L3',10:G,11:'@EOR_D4',12:'@EOR_L4',13:G,14:A},v='SN74LV4T125PWR',ref='U13')
    cap(p,199,173,'100n',A)
    for i in range(4):
        y=137+13*i
        drv=f'@EOR_D{i+1}'
        p.left(224,y,drv)
        p.wire((224,y),(266,y))
        p.R(270,y,'1k  0.5W',fp='Resistor_SMD:R_1206_3216Metric')
        p.right(274,y,f'@EOR{i+1}',8)
        p.obj('Clamp',242,y+5,'BAS70-04')
        p.wire((242,y),(242,y+1))
        p.left(236,y+5,G,3)
        p.right(248,y+5,A,3)

def triggers(b):
    p=Page(b,'Triggers','Trigger receivers','Positive pulses at J2 turn on an NPN. Firmware detects falling edges on GP0-3.')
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
          'Each TRIG has its own receiver and digital TN plug sensor on Panel.',
          'CLK and RST use U16, U18 and U21 plus ADS8688A AIN4/5.')
    notes(p,176,169,'Timing',
          'Use GPIO IRQ edge latching in instrument firmware for sub-tick pulses.',
          'Empty-jack TN bias keeps Q1-4 base < 0.30 V in the resistor model.')

def mux(p,x,y,i,signals,dest):
    nets=dict(zip(ypins,signals))
    nets.update({16:D,3:dest,11:'@POT_S0',10:'@S1',9:'@S2',6:G,7:G,8:G})
    connect(p,'HC4051',x,y,nets,v='74HC4051D',ref='U'+str(101+i))
    cap(p,x+54,y-8,'100n',D)

def controls(b):
    p=Page(b,'Scan','Sixteen controls and two ADC buses','U101 reads RATE and LEVEL. U102 reads SHAPE on slots 0-3 (MOD1-4 on slots 4-7).')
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
    p.heading(205,32,'04     /     ADC0      •      RATE and LEVEL')
    mux(p,247,62,0,['@RATE'+str(i) for i in range(1,5)]+['@LEVEL'+str(i) for i in range(1,5)],'@ADC_A')
    p.heading(205,97,'05     /     ADC1      •      SHAPE and X MOD')
    mux(p,247,127,1,['@SHAPE'+str(i) for i in range(1,5)]+mods,'@ADC_B')
    notes(p,205,163,'Readout',
          'All 16 pots remain on REF3 with 100 nF wiper caps.',
          'Keys and plug detectors moved off ADC1 to 2x 74HCS165.',
          'No key-bounce crosstalk onto ADC or plug detection.',
          'U108 holds POT_S0 as GP20 clocks the shift chain.')

def interface(b):
    p=Page(b,'Interface','Illuminated buttons, encoder and display','Thonk low-profile orange LED keys. Relief pair at top, LED anode on right when viewed from front.')
    p.heading(15,32,'01     /     Illuminated channel keys (active-low switch + PWM LED)')
    for i in range(4):
        y=49+24*i
        connect(p,'KeyLED',52,y,{1:G,2:f'@KEY{i+1}_N','A':f'@LED_A{i+1}','K':G},v=f'KEY {i+1} LED',ref=f'SW{101+i}')
        bridge(p,106,y-3,'10k',D,f'@KEY{i+1}_N')
        bridge(p,106,y+5,'470R',f'@LED{i+1}',f'@LED_A{i+1}')
    p.line(156,29,156,145)
    p.heading(168,32,'02     /     EDIT    •    push encoder')
    connect(p,'Edit',196,64,{'A':'@ENC_A','B':'@ENC_B','C':G,'S1':'@ENC_SW','S2':G,'MP':G},v='EC11E15244B2',ref='SW105')
    for i,net in enumerate(['@ENC_A','@ENC_B','@ENC_SW']):
        bridge(p,262,56+15*i,'2k2',D,net)
    p.line(156,102,315,102)
    p.heading(168,111,'03     /     SPI1     •     1.47 inch LCD')
    connect(p,'LCD_cable',198,146,dict(enumerate([D,G,'@LCD_DIN','@LCD_SCK','@LCD_CS_N','@LCD_DC','@LCD_RST_N',D],1)),v='LCD harness',ref='J103')
    cap(p,228,134,'100n',D)
    cap(p,244,134,'10u / 25V X5R' if ECO else '10u / 10V',D,fp=CAP8)
    notes(p,226,151,'Waveshare 22224',
          'Wire J103 directly by signal name. Check stack gap.',
          'BL stays on 3V3. GP7 is CAP_DATA.',
          'LED1-4 driven by Core U12 (74HC595) @ 32 kHz BAM.',
          '470R series per orange key. Verify optical output.')
    notes(p,15,152,'Button footprint',
          'Rastouille:Thonk_LP_LED (orange, 3 relief holes per switch).',
          'Fits existing 10.62 x 10.80 mm 2x2 cluster at 16 HP.',
          'Check 5.5 mm cap in 6.4 mm opening at jack height.')

def inputs(b):
    p=Page(b,'CV','CV1-4, CLK and RST analogue inputs','Four buffered 2.2 Mohm CV inputs and two buffered 220 kOhm timing inputs. Independent normal contacts detect inserted cables.')
    items=[
        ('CV IN 1','J111','CV1','TN_CV1','17'),
        ('CV IN 2','J112','CV2','TN_CV2','19'),
        ('CV IN 3','J113','CV3','TN_CV3','21'),
        ('CV IN 4','J114','CV4','TN_CV4','23'),
        ('CLK IN','J115','CLK_IN','TN_CLK','25'),
        ('RST IN','J116','RST_IN','TN_RST','27'),
    ]
    for i,(title,jref,sig,tn,jpin) in enumerate(items):
        x=38+152*(i%2);y=47+42*(i//2)
        p.heading(x-22,y-18,f'0{i+1}     /     {title}   to   J102 pin {jpin}')
        p.obj('Jack',x,y+4,title,ref=jref)
        p.right(x+8,y+4,'@'+tn)
        p.right(x+8,y+8,G)
        p.wire((x+8,y),(x+36,y))
        p.shunt(x+26,y,'R','2M2' if i<4 else '220k',dist=7,rp=(2,-1),vp=(2,1))
        p.R(x+40,y,'2k21  0.1%')
        p.wire((x+44,y),(x+80,y))
        p.shunt(x+58,y,'C','2n2 C0G',fp=CAP12,dist=7)
        p.label(x+80,y,'@'+sig)
    p.line(14,162,315,162)
    p.txt(15,170,'CV1-4 have 2.2 Mohm returns and buffered Core inputs. CLK and RST use 220 kOhm returns and U16. See Detect for TN sensing.',1.08,True)
    p.txt(15,178,'CLK IN and RST IN feed ADS8688A AIN4/5 for dedicated clock and reset. X adds CV5 and CV6 on AIN6/7.',1.05)

def patch(b):
    p=Page(b,'Patch','TRIG1-4, OUT1-4 and EOR1-4 jacks','D1-Compact 18-jack bay (6x3 @ 60 deg PCB rotation). TRIG1-4 have TN sensing; OUT1-4 and EOR1-4 leave TN open.')
    p.heading(15,31,'01     /     TRIG 1-4     •     independent TN sensing, software normalisation')
    for i in range(4):
        x=32+74*i
        p.obj('Jack',x,51,'TRIG '+str(i+1),ref=f'J{121+i}')
        p.right(x+8,55,G)
        p.right(x+8,47,f'@TRIG{i+1}',20)
        p.right(x+8,51,f'@TN_TR{i+1}',10)
    p.line(14,68,315,68)
    p.heading(15,74,'02     /     OUT 1-4     •     16-bit programmable (0-10 V or +/-5 V)')
    for i in range(4):
        x=56+74*i
        p.obj('OutJack',x,95,'OUT '+str(i+1),ref=f'J{131+i}')
        p.left(x-8,91,f'@OUT{i+1}',14)
        p.nc(x-8,95)
        p.left(x-8,99,G)
    p.line(14,114,315,114)
    p.heading(15,120,'03     /     EOR 1-4     •     0-5 V digital gate outputs (1k protected on Core)')
    for i in range(4):
        x=56+74*i
        p.obj('OutJack',x,141,'EOR '+str(i+1),ref=f'J{141+i}')
        p.left(x-8,137,f'@EOR{i+1}',14)
        p.nc(x-8,141)
        p.left(x-8,145,G)
    p.line(14,162,315,162)
    notes(p,15,168,'D1-Compact mechanical fit',
          'Rotate all 18 PJ301M12 footprints 60 deg on Panel PCB (12.87 x 11.50 mm grid) inside 16 HP x 110 mm.',
          '60 deg orientation tucks the 3.2 mm sleeve tab into diagonal corner gaps with >= 0.64 mm physical clearance.')

def detection(b):
    p=Page(b,'Detect','Ten clamped 1% base detectors','BAS70-04 clamps protect each sense node during +/-13.2 V contact overlap. X adds two detectors on the Expansion sheet.')
    specs=[
        ('CV1','TN_CV1','U103',1),('CV2','TN_CV2','U103',2),('CV3','TN_CV3','U103',3),('CV4','TN_CV4','U103',4),
        ('TR1','TN_TR1','U104',1),('TR2','TN_TR2','U104',2),('TR3','TN_TR3','U104',3),('TR4','TN_TR4','U104',4),
        ('CLK','TN_CLK','U105',1),('RST','TN_RST','U105',2),
    ]
    for idx,(sig,tn,uref,unit) in enumerate(specs):
        col = idx // 5
        row = idx % 5
        x = 15 + 154*col
        y = 43 + 29*row
        p.R(x+22,y,'390k')
        p.left(x+18,y,'@'+tn,5)
        p.wire((x+26,y),(x+86,y))
        # High-impedance dividers on CV only
        p.R(x+40,y-7,SENSE_UP if idx<4 else '390k',True,rp=(2,-1),vp=(2,1))
        p.wire((x+40,y-3),(x+40,y))
        p.wire((x+40,y-11),(x+40,y-13));p.label(x+40,y-13,D)
        p.shunt(x+40,y,'R',SENSE_DOWN if idx<4 else '1M',dist=7,rp=(2,-1),vp=(2,1))
        # BAS70-04 clamp (Pin 1 GND, Pin 2 3V3, Pin 3 sense)
        p.obj('Clamp',x+62,y+5,'BAS70-04')
        p.wire((x+62,y),(x+62,y+1))
        p.left(x+56,y+5,G,3)
        p.right(x+68,y+5,D,3)
        p.obj('TLV9034' if ECO else 'TLV7044',x+94,y+3,'TLV9034PWR' if ECO else 'TLV7044',ref=uref,u=unit)
        p.left(x+86,y+6,'@TRIP',5)
        p.right(x+102,y+3,f'@{sig}_N',6)
        p.wire((x+76,y),(x+76,y-7))
        p.obj('Probe',x+80,y-7,sig,rp=(0,-4.5),vp=(0,-2.8))
    p.line(163,29,163,182)
    p.txt(15,186,f'TRIP = {TRIP} nominal. Check leakage on the {SENSE_UP} / {SENSE_DOWN} CV detectors, including contact overlap, unplugging and hot operation.',1.04,True)

def digital(b):
    p=Page(b,'Digital','2x 74HCS165 digital key and plug readout','Panel Q7 feeds Core U24 via SR_DATA. U108 samples the address on SR_LATCH rising, before S0 becomes a shift clock.')
    p.heading(15,31,'01     /     U106 (bits 15..8: KEY4-1, TR4-1) and U107 (bits 7..0: CV4-1, CLK, RST, CV6, CV5)')
    # U106 outputs first (MSBs) to SR_DATA; U107 cascades into U106 DS
    connect(p,'HCS165',62,65,{
        11:'@TR1_N',12:'@TR2_N',13:'@TR3_N',14:'@TR4_N',
        3:'@KEY1_N',4:'@KEY2_N',5:'@KEY3_N',6:'@KEY4_N',
        1:'@SR_LATCH',2:'@S0',15:G,10:'@SR_CASCADE',9:'@SR_DATA',7:None,16:D,8:G
    },v='74HCS165PW' if ECO else '74HCS165D',fp=DB['HCS165']['foot'] if not ECO else 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm',ref='U106')
    cap(p,104,76,'100n',D)

    connect(p,'HCS165',178,65,{
        11:'@CV5_N',12:'@CV6_N',13:'@RST_N',14:'@CLK_N',
        3:'@CV1_N',4:'@CV2_N',5:'@CV3_N',6:'@CV4_N',
        1:'@SR_LATCH',2:'@S0',15:G,10:G,9:'@SR_CASCADE',7:None,16:D,8:G
    },v='74HCS165PW' if ECO else '74HCS165D',fp=DB['HCS165']['foot'] if not ECO else 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm',ref='U107')
    cap(p,220,76,'100n',D)

    if ECO:
        # Keep R164 onwards stable after retiring the ten output pull-ups.
        assert b.seq['R']==53
        b.seq['R']+=10
        notes(p,240,31,'02     /     Plug detectors',
              'TLV9034PWR drives each D input directly.',
              'TRIP on IN+, jack sense on IN-.',
              'Inserted plug reads low.',
              'R154-163 and R172-173 removed.')
    else:
        # Pull-ups for the 10 open-drain comparator outputs
        p.heading(240,31,'02     /     OD pull-ups (100k)')
        od_nets=['TR1_N','TR2_N','TR3_N','TR4_N','CV1_N','CV2_N','CV3_N','CV4_N','CLK_N','RST_N']
        for i,net in enumerate(od_nets):
            x=256+38*(i//5); y=44+13*(i%5)
            bridge(p,x,y,'100k',D,'@'+net)

    p.line(14,112,315,112)
    p.heading(15,119,'03     /     Ratiometric TRIP threshold + 100 nF bypass')
    p.R(44,136,'110k' if ECO else '150k',True,rp=(2,-1),vp=(2,1))
    p.wire((44,132),(44,128));p.label(44,128,D)
    p.wire((44,140),(44,146))
    p.shunt(44,146,'R','150k' if ECO else '270k',dist=7,rp=(2,-1),vp=(2,1))
    p.wire((44,146),(86,146))
    p.shunt(66,146,'C','100n',dist=7)
    p.right(86,146,'@TRIP',6)
    probe(p,98,134,'@TRIP',TRIP)

    p.line(122,115,122,186)
    p.heading(130,119,'04     /     Comparator supplies & U105C/D on Expansion')
    for i in range(3):
        y=135+20*i
        p.obj('TLV9034' if ECO else 'TLV7044',154,y,'TLV9034PWR' if ECO else 'TLV7044',ref=f'U{103+i}',u=5,rp=(0,-8),vp=(0,-6.4))
        p.left(147,y-3,D)
        p.left(147,y+3,G)
        cap(p,182,y,'100n',D)
    flop(p,225,151,'U108',['@S0','@SR_LATCH','@POT_S0',None,G,G,None,None])
    cap(p,224,180,'100n',D,ref='C135')
    notes(p,265,126,'Bit order',
          'Bit15..12: KEY4..1 (0=down)',
          'Bit11..8:  TR4..1  (0=plug)',
          'Bit7..4:   CV4..1  (0=plug)',
          'Bit3..2:   CLK,RST (0=plug)',
          'Bit1..0:   CV6,CV5 (0=plug)')

def bench(b):
    front=b.front
    p=Page(b,'Bench','Test points and first power','Exposed 1.5 mm copper pads. Keep accessible with boards stacked.')
    if front:
        groups=[
            ('Panel supplies and shift bus',[(G,'Meter return'),(D,'3.30 V'),(V,'3.000 V'),('@SR_DATA','16-bit scan')],
             'Check 3V3 and REF3 before fitting LCD. Check S0, POT_S0 and U106 Q7 during a full 32-bit scan.'),
            ('First input filter section',[(f'@CV{i}','Empty bias') for i in range(1,5)],
             'CV1-4, range 0, low-Z +10 V gives +10.000 V here and +9.983 V at U9. Grounded tip gives +4.96 mV at U9 before correction.'),
            ('Scan buses and display', [('@ADC_A','Rate/Level'),('@ADC_B','Shape'),('@SR_LATCH','Load/Latch'),('@LCD_CS_N','Display CS')],
             'Verify pot settling on ADC_A/B and clean 16-bit digital frames on SR_DATA without key-bounce glitches.')]
    else:
        groups=[
            ('Rack power', [(G,'Meter return'),(P,'+12 V less Vf'),(N,'-12 V plus Vf'),('@REG5','5.0 V')],
             'Start without Pico or Panel. Confirm U7 stays Hi-Z (ADC_CS_N and DAC_CS_N high) via Q5.'),
            ('Converter rails and VSYS', [(H,'+15 V LC-filt'),(A,'5.0 V'),(L,'3.30 V'),(X,'5 V less Vf')],
             'Verify V15 ripple after L1 (22 uH) + C11 (47 uF). Confirm TP1 stays low 200 ms after VIO3 rises.'),
            ('Local DAC outputs', [(f'@DAC{i}','1.25 V' if ECO else '0 V command') for i in range(1,5)],
             'Zero = code 32768 on all four outputs. Verify startup, reference load and jack swing.' if ECO else 'Zero = code 0 (0-10 V) or 32768 (+/-5 V). Verify OUT1-4 into 50k/100nF and EOR1-4 0-5 V swing.')]
    for j,(title,points,desc) in enumerate(groups):
        y=36+j*52
        p.heading(15,y,f'0{j+1}     /     '+title)
        p.txt(15,y+6,desc,1.1)
        for i,(net,goal) in enumerate(points):
            x=53+i*73
            p.obj('Probe',x,y+24,goal)
            p.left(x-4,y+24,net,8)
        p.line(15,y+41,315,y+41)
    p.txt(15,188,'Compare each measurement to local ground. Record supply voltage, load, firmware and temperature.',1.1,True)

# PW14 pin numbers follow TI SNOSDA3H figure 4-5, NOT the op-amp or X2QFN pinout.
reg('TLV9034','U',[sch.opunit(*pins) for pins in [(4,5,2),(6,7,1),(8,9,14),(10,11,13)]]
    +[sch.powunit(3,12)],TSSOP14,False,True,(0,-8),(0,-6.4),TI+'tlv9034.pdf')
block('AHC74','U',TSSOP14,
      [(2,'1D',IN),(3,'1CP',IN),(1,'1RD_N',IN),(4,'1SD_N',IN),
       (12,'2D',IN),(11,'2CP',IN),(13,'2RD_N',IN),(10,'2SD_N',IN)],
      [(5,'1Q',OUT),(6,'1Q_N',OUT),None,(14,'VCC',PI),(9,'2Q',OUT),(8,'2Q_N',OUT),None,(7,'GND',PI)],
      9,4,'https://assets.nexperia.com/documents/data-sheet/74AHC_AHCT74.pdf')

def flop(p,x,y,ref,inputs):
    # inputs are (D, clock, Q, complementary Q) in each half.
    pins={1:D,4:D,10:D,13:D,7:G,14:D}
    pins.update(zip([2,3,5,6,12,11,9,8],inputs))
    connect(p,'AHC74',x,y,pins,v='74AHC74PW',ref=ref)

def schmitt(b):
    p=Page(b,'Schmitt','Eight positive gate detectors','Same order as U9. Each gate branches from a protected follower, before the 22 nF ADC filter. The TN contact detectors stay separate.')
    for i,src in enumerate(['BUF1','BUF2','BUF3','BUF4','BUF_CLK','BUF_RST','BUF5','BUF6']):
        x,y=120+149*(i//4),46+34*(i%4)
        n=301+i*4
        p.obj('TLV9034',x,y,'TLV9034PWR',ref='U'+str(17+i//4),u=i%4+1)
        p.left(x-8,y-3,'@FAST_REF',6)
        p.R(x-69,y+3,'150k' if ECO else '100k  0.1%',ref=f'R{n}')
        p.left(x-73,y+3,'@'+src,6)
        p.wire((x-65,y+3),(x-8,y+3))
        p.R(x-54,y-4,'30k  0.1%' if ECO else '20k  0.1%',True,ref=f'R{n+1}',rp=(2,-1),vp=(2,1))
        p.wire((x-54,y-8),(x-54,y-11))
        p.label(x-54,y-11,D)
        p.wire((x-54,y),(x-54,y+3))
        p.shunt(x-33,y+3,'R','30k  0.1%' if ECO else '20k  0.1%',dist=6,ref=f'R{n+2}',rp=(2,-1),vp=(2,1))
        p.wire((x-18,y+3),(x-18,y+14),(x-4,y+14))
        p.R(x,y+14,'390k' if ECO else '274k  0.1%',ref=f'R{n+3}')
        p.wire((x+4,y+14),(x+13,y+14),(x+13,y))
        p.right(x+8,y,f'@GATE{i}',11)
    p.line(15,167,314,167)
    if ECO:
        # Keep the threshold below half supply with existing thin-film values.
        bridge(p,32,181,'2k21  0.1%',D,'@FAST_REF',ref='R333')
        bridge(p,72,181,'2k21  0.1%','@FAST_REF',G,ref='R334')
        bridge(p,110,181,'100k  0.1%','@FAST_REF',G,ref='R344')
        cap(p,143,180,'100n','@FAST_REF',ref='C80')
    else:
        bridge(p,37,181,'10k  0.1%',D,'@FAST_REF',ref='R333')
        bridge(p,93,181,'9k76  0.1%','@FAST_REF',G,ref='R334')
        cap(p,118,180,'100n','@FAST_REF',ref='C80')
    for i in range(2):
        x=175+i*80
        p.obj('TLV9034',x,181,'TLV9034PWR',ref='U'+str(17+i),u=5)
        p.left(x-7,178,D)
        p.left(x-7,184,G)
        cap(p,x+24,181,'100n',D,ref='C'+str(72+i))

def capture(b):
    p=Page(b,'Capture','Hardware edge memory and gate levels','GP6 rising snapshots the 32-bit chain. GP20 clocks it to GP7. Read the first 16 bits at 32 kHz, all 32 at 1 kHz.')
    for i in range(4):
        x=51+i*76
        pins=[]
        for j in [2*i,2*i+1]:
            pins.extend([f'@INV{j}',f'@GATE{j}',f'@PAR{j}',f'@INV{j}'])
        flop(p,x,56,'U'+str(19+i),pins)
        cap(p,x+28,65,'100n',D,ref=f'C{74+i}')
    p.line(14,79,315,79)
    for i in range(2):
        x=54+87*i
        p.heading(x-35,88,['01    /    Edge parity    31..24','02    /    Gate level    23..16'][i])
        pins={1:'@SR_LATCH',2:'@S0',15:G,10:['@LEVEL_Q','@SR_DATA'][i],9:['@CAP_DATA','@LEVEL_Q'][i],7:None,16:D,8:G}
        for j,k in enumerate([11,12,13,14,3,4,5,6]):pins[k]=['@PAR','@GATE'][i]+str(j)
        connect(p,'HCS165',x,120,pins,v='74HCS165PW',ref=f'U{23+i}',fp='Package_SO:TSSOP-16_4.4x5mm_P0.65mm')
        cap(p,x+31,133,'100n',D,ref=f'C{78+i}')
    p.line(184,84,184,184)
    for i,k in enumerate(['CLK','RST']):
        x,y=252,111+47*i
        p.heading(195,y-22,'0'+str(3+i)+'    /    '+k+'    •    shared follower')
        p.obj('OPA4991' if ECO else 'ADA4096',x,y,'OPA4991IPWR' if ECO else 'ADA4096-4ARUZ',ref='U16',u=i+3)
        p.left(x-8,y+3,'@'+k+'_IN',18)
        p.wire((x-8,y-3),(x-16,y-3),(x-16,y-14),(x+18,y-14),(x+18,y))
        p.right(x+8,y,'@BUF_'+k,22)
    notes(p,15,151,'Order within both bytes    /    bit 7 first',
          'Bit 0..3 = CV1..4. Bit 4 = CLK. Bit 5 = RST. Bits 6..7 = X CV5..6.',
          'A rising gate toggles its parity bit, even if it falls before the next snapshot.',
          'Baseline after patching. Two rises between snapshots cancel.',
          'Panel U106 and U107 supply the last 16 bits. U108 holds the pot address.')
    notes(p,195,173,'U16 power on Expansion',
          'A and B buffer X. C and D buffer CLK and RST.')

def harness(p,x,y,ref):
    connect(p,'XLink',x,y,{**dict(enumerate(link_x,1)),'MP':G},v='BM14B-SRSS-TB',ref=ref)

def expansion_core(b):
    p=Page(b,'Expansion','X   /   Rear cable and two pitch inputs','One 14-way JST SH cable from J6 to X J201. A separate 2 x 4 stack carries wipers and contact sensing to the Panel.')
    p.heading(15,32,'01     /     Rear   •   1 to 1')
    harness(p,55,83,'J6')
    connect(p,'PinHeader4',52,147,dict(enumerate(stack_x,1)),v='Panel J104',ref='J5')
    bridge(p,49,173,'1k',D,'@BIAS_X',ref='R76')
    p.line(96,29,96,185)
    for i in range(2):
        j=5+i
        y=55+48*i
        p.heading(105,y-23,f'0{i+2}     /     X CV{j}     •     U9 channel {6+i}    /    pin {12+2*i}')
        p.left(121,y+3,f'@CV{j}',6)
        p.wire((121,y+3),(186,y+3))
        p.shunt(134,y+3,'R','2M2',dist=7,ref=f'R{77+i}',rp=(2,-1),vp=(2,1))
        p.shunt(159,y+3,'C','2n2 C0G',dist=7,ref=f'C{66+i}',fp=CAP12)
        p.obj('OPA4991' if ECO else 'ADA4096',194,y,'OPA4991IPWR' if ECO else 'ADA4096-4ARUZ',ref='U16',u=i+1)
        p.wire((186,y-3),(179,y-3),(179,y-15),(210,y-15),(210,y),(202,y))
        p.wire((210,y),(231,y))
        p.label(215,y,f'@BUF{j}')
        p.R(235,y,'2k21  0.1%',ref=f'R{79+i}')
        p.wire((239,y),(278,y))
        p.shunt(254,y,'C','22n C0G',dist=7,ref=f'C{68+i}',fp=CAP12)
        p.label(278,y,f'@AIN{7+i}')
    p.line(103,126,315,126)
    p.heading(105,134,'04     /     U16 supplies')
    p.obj('OPA4991' if ECO else 'ADA4096',126,156,'OPA4991IPWR' if ECO else 'ADA4096-4ARUZ',ref='U16',u=5,rp=(0,-9),vp=(0,-7))
    p.left(119,153,H)
    p.left(119,159,N)
    cap(p,156,156,'100n / 50V',H,fp=CAP8,ref='C70')
    cap(p,185,156,'100n / 50V',N,fp=CAP8,ref='C71')
    notes(p,211,134,'Input scaling',
          'First 2k21 on X, before 2M2. Correct that divider.',
          'Ignore both empty jacks. Never repurpose J6 as I2C.',
          'BIAS_X powers only the two contact pull-ups.',
          'J4 remains available for I2C accessories.')
    p.txt(105,181,'The 2M2 returns keep U16 referenced to ground when X is absent. Calibrate at the two jack tips.',1.05,True)

def expansion_panel(b):
    p=Page(b,'Expansion','X   /   Wipers and two cable detectors',f'The two {SENSE_UP} pull-ups are on X. Without X, the {SENSE_DOWN} pull-downs hold both comparators in the empty state.')
    p.heading(15,32,'01     /     J104 mates Core J5')
    connect(p,'PinSocket4',55,59,dict(enumerate(stack_x,1)),v='Core J5',ref='J104')
    for i in range(4):
        x=126+48*i
        p.left(x-8,55,mods[i],4)
        p.wire((x-8,55),(x+15,55))
        p.shunt(x-5,55,'R','4M7',ref=f'R{166+i}',rp=(2,-1),vp=(2,1))
        p.shunt(x+15,55,'C','100n',ref=f'C{129+i}')
    p.heading(110,32,'02     /     U102 Y4-Y7     •     local filters and idle returns')
    p.line(15,85,315,85)
    for i in range(2):
        j=5+i
        x=15+153*i
        y=122
        p.heading(x,96,f'0{i+3}     /     X CV{j}     •     U107 D{i}     •     active low')
        p.left(x+22,y,f'@XD{j}',5)
        p.wire((x+22,y),(x+88,y))
        p.shunt(x+26,y,'R',SENSE_DOWN,ref=f'R{170+i}',rp=(2,-1),vp=(2,1))
        p.shunt(x+45,y,'C','1n X7R' if ECO else '1n C0G',ref=f'C{133+i}')
        p.obj('Clamp',x+58,y+5,'BAS70-04',ref=f'D{111+i}')
        p.wire((x+58,y),(x+58,y+1))
        p.left(x+52,y+5,G,3)
        p.right(x+64,y+5,D,3)
        p.obj('TLV9034' if ECO else 'TLV7044',x+96,y+3,'TLV9034PWR' if ECO else 'TLV7044',ref='U105',u=3+i)
        p.left(x+88,y+6,'@TRIP',5)
        p.right(x+104,y+3,f'@CV{j}_N',17)
        if not ECO:
            p.R(x+114,y-5,'100k',True,ref=f'R{172+i}',rp=(2,-1),vp=(2,1))
            p.wire((x+114,y-1),(x+114,y+3))
            p.wire((x+114,y-9),(x+114,y-13))
            p.label(x+114,y-13,D)
    notes(p,15,155,f'Check against TRIP at {TRIP} nominal',
          'Plug inserted opens TN. XD rises above TRIP, pulling the corresponding 74HCS165 bit low even with a grounded tip.',
          'Empty jack connects TN to the 2M2 tip return through 390k and 2k21. Do not treat the biased tip voltage as a source.',
          'No cable to X removes BIAS_X pull-ups. XD falls to ground. MOD wipers return to zero through 4M7.')

def expander(b):
    p=b.root
    p.heading(15,32,'01     /     J201 to Core J6')
    harness(p,54,87,'J201')
    notes(p,15,144,'4 HP     /     X',
          'Passive extension, no rack header.',
          'Use straight-through 14-way JST SH.',
          'Power down before fitting the cable.',
          'S7.5 only. Never connect to J4.')
    p.line(95,29,95,186)
    p.heading(106,32,'02     /     One MOD control per channel     •     U102 channels 4 to 7 on the Panel')
    for i in range(4):
        x=120+50*i
        p.obj('Pot',x,59,'B100k',ref=f'RV{201+i}')
        p.wire((x,53),(x,47))
        p.label(x,47,V)
        p.wire((x,65),(x,71))
        p.label(x,71,G)
        p.right(x+7,59,mods[i],8)
    p.line(104,84,315,84)
    for i in range(2):
        x=122+106*i
        j=5+i
        p.heading(x-15,95,f'0{i+3}     /     CV{j}    •    switched jack')
        p.obj('Jack',x,129,f'CV{j}',ref=f'J{202+i}')
        p.right(x+8,133,G)
        p.wire((x+8,125),(x+17,125),(x+17,112),(x+35,112))
        p.R(x+39,112,'2k21  0.1%',ref=f'R{201+i}')
        p.right(x+43,112,f'@CV{j}',13)
        p.wire((x+8,129),(x+35,129))
        p.R(x+39,129,'390k',ref=f'R{203+i}')
        p.right(x+43,129,f'@XD{j}',15)
        p.R(x+50,138,'1M2',True,ref=f'R{205+i}',rp=(2,-1),vp=(2,1))
        p.wire((x+50,129),(x+50,134))
        p.wire((x+50,142),(x+50,147))
        p.label(x+50,147,'@BIAS_X')
    notes(p,106,160,'Signal path',
          'Tip goes to the Core 2M2 return and 2.2 nF filter, U16 buffer, 22 nF filter and U9 ADC. Sleeve returns to GND.',
          'Switched normal goes to the Panel 3M3 return, 1 nF filter, clamp and U105 comparator via J6 and J5.',
          'The two 1M2 pull-ups live here so the host can run without X connected.')

if __name__=='__main__':
    dest=Path(sys.argv[1])
    for front,sheets in [
        (False,[supply,rails,logic,buffers,adc,dac,outputs,triggers,expansion_core,schmitt,capture,bench]),
        (True,[controls,interface,inputs,patch,detection,digital,expansion_panel,bench]),
    ]:
        b=Project(front)
        for draw in sheets:draw(b)
        index(b)
        b.write(dest)
    if ECO:
        sys.exit(0)
    b=Project(2)
    expander(b)
    b.write(dest)
