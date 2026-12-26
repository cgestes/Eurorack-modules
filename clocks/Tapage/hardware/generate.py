"""Generate two independent, connected, three-sheet KiCad projects."""
from drawing import Page,save,exports,root,manifest
import csv
G,V,L='GND','+5V','+3V3'
I,O,PI,PO,B,Z='input','output','power_in','power_out','bidirectional','tri_state'
jacks='A B C RUN RESET D E F BAR PTN'.split()
gateorder='A B C D E F RUN RESET BAR PTN'.split()
keys='BEAT BAR PTN RAMP PLAY OUT MINUS PLUS'.split()
stack_a=[G,'LCD_SCK','LCD_TX',G,'LCD_DC','LCD_CS_N','LCD_RST_N',L,'ENC_A','ENC_B','ENC_SW',G,'UI_SCK','UI_TX','KEY_RX','KEY_LD_N']
stack_b=[G,'LED_LAT','BLANK_N',V,G]+['TIP_'+n for n in gateorder]+[G]
bus=[G,'X0',G,'X1',G,'X2',G,'X3',G,'X4',G,'X5',V,G,'IO0','IO1','IO2','IO3','IO4','IO5',G,L,'ADC0',G,'ADC1','ADC2']
gp=['IO'+str(i)+'_P' for i in range(6)]+['TFT_SCK','TFT_TX','LCD_DC','LCD_CS_N','LCD_RST_N','ENC_A','ENC_B','ENC_SW',
    'GATE_TX','GATE_SCK','GATE_LAT','ARM','PANEL_SCK','PANEL_TX','KEY_RX','KEY_LD_N','LED_LAT']
gp+=['ADC'+str(i)+'_P' for i in range(3)]
gp=dict(zip([*range(23),26,27,28],gp))
def stack(p,face,x,y,spacing):
    for i,signals in enumerate([stack_a,stack_b]):
        key='plug' if face else 'socket'
        left=[];right=[]
        for pin,net in enumerate(signals,1):
            t='passive'
            if face:t=PO if net in [L,V,G] and ((i==0 and pin in (1,8)) or (i==1 and pin==4)) else 'passive'
            row=(pin,str(pin),net,t)
            (left if pin%2 else right).append(row)
        p.block('J'+str((101 if face else 3)+i),key,x+i*spacing,y,left,right,w=15,step=4,name=key+str(i))
def shifts(p,ref,x,y,tx,sck,lat,q,more=None,step=4):
    left=[(14,'DS',tx,I),(11,'SHCP',sck,I),(12,'STCP',lat,I),(13,'OE_N','BLANK_N',I),(10,'MR_N',V,I),None,(16,'VCC',V,PI),(8,'GND',G,PI)]
    right=[(n,'Q'+str(i),q[i],Z) for i,n in enumerate([15,1,2,3,4,5,6,7])]+[(9,'Q7S',more,O)]
    p.block(ref,'74AHCT595',x,y,left,right,w=26,step=step,name='AHCT595_'+str(step))
def pair(p,r,x,y,kind,a,b):
    return p.inline('R'+str(r),kind,x,y,a,b)
def cap(p,r,x,y,kind,v):
    p.inline('C'+str(r),kind,x,y,v,G)
def row(p,lead,x,y,start,items):
    """Series resistors or caps in an aligned bank."""
    for i,(kind,net_a,net_b) in enumerate(items):
        p.inline(lead+str(start+i),kind,x,y+9*i,net_a,net_b)

def engine():
    p=Page('Engine','01    Controller, protected power and panel links')
    p.text(13,23,'01A    RACK POWER     /     +12 V ONLY',1.65)
    left=[(1,'-12',None),(3,'0V',G,PO),(5,'0V',G),(7,'0V',G),(9,'+12','RAW12',PO)]
    right=[(2,'-12',None),(4,'0V',G),(6,'0V',G),(8,'0V',G),(10,'+12','RAW12')]
    p.block('J1','idc10',24,35,left,right,22)
    an,ka=p.inline('D1','D',66,47,'RAW12','VIN')
    p.join(('J1','10'),an,tap=56)
    p.block('U1','buck',83,47,[(1,'VIN','VIN'),(2,'GND',G,PI)],[(3,'OUT',V,PO)],26)
    p.join(ka,('U1','1'),tap=74)
    an,ka=p.inline('D2','D',130,47,V,'VSYS')
    p.join(('U1','3'),an,tap=114)
    p.text(14,56,'J1    Pin 1 stripe = -12 V. Both negative pins isolated. No -12 V rail on either board.',1.13)
    p.text(14,61,'D1 blocks a reversed cable. D2 blocks USB power returning to the 5 V bus.',1.13)
    for i,(x,y,k,v) in enumerate([(31,71,'10u','VIN'),(64,71,'100n','VIN'),(95,71,'10u',V),(126,71,'100n',V),(31,81,'1u','VSYS'),(64,81,'1u',L)]):
        cap(p,1+i,x,y,k,v)
    p.text(151,23,'01B    RP2350     /     USB TOWARD TOP RAIL',1.65)
    pads={1:0,2:1,4:2,5:3,6:4,7:5,9:6,10:7,11:8,12:9,14:10,15:11,16:12,17:13,19:14,20:15,
          21:16,22:17,24:18,25:19,26:20,27:21,29:22,31:26,32:27,34:28}
    fixed={30:('RUN',None,I),33:('AGND',G,PI),35:('ADC_REF',None,'passive'),36:('3V3_OUT',L,PO),37:('3V3_EN',None,I),39:('VSYS','VSYS','passive'),40:('VBUS',None,'passive')}
    def pico(n):
        if n in pads:
            g=pads[n]
            return (n,'GP'+str(g),gp[g],B)
        return (n,*fixed.get(n,('GND',G,PI)))
    p.block('A1','pico',164,35,[pico(i) for i in range(1,21)],[pico(i) for i in range(40,20,-1)],30)
    p.text(221,23,'01C    SOURCE TERMINATION     /     PANEL',1.65)
    row(p,'R',248,35,1,[('100R',a,b) for a,b in [('TFT_SCK','LCD_SCK'),('TFT_TX','LCD_TX'),('PANEL_SCK','UI_SCK'),('PANEL_TX','UI_TX')]])
    p.text(221,71,'Place R1-R4 at A1. Start SPI at 4 MHz.',1.18)
    p.text(221,77,'GP14-17 dedicated to timed edges and blanking.',1.18)
    p.text(221,83,'GP18-22 shared key and lamp transfer port.',1.18)
    p.text(221,89,'USB alone powers the Pico and 3V3 domain only.',1.18)
    p.rule(12,101,317,101)
    p.text(13,109,'01D    HARDWARE BLANK     /     ACTIVE UNTIL ARMED',1.6)
    p.block('Q1','Q',52,134,[(1,'B','BASE',I)],[(3,'C','BLANK_N','open_collector'),(2,'E',G)],17)
    _,b=pair(p,5,39,134,'10k','ARM','BASE')
    p.join(b,('Q1','1'))
    a,_=pair(p,6,88,134,'10k','BLANK_N',V)
    p.join(('Q1','3'),a,tap=71)
    pair(p,7,40,146,'2k2','ARM',G)
    p.text(14,157,'Q1 sinks all five /OE inputs. Hold ARM low until both chains contain zeros.',1.12)
    p.text(14,162,'USB service mode. GP24 high inhibits ARM. Reboot on rack power to run.',1.12)
    p.text(14,174,'01E    REAR TEST ACCESS',1.55)
    for i,n in enumerate(['VIN',V,L,G,'VSYS','BLANK_N','GATE_LAT','GATE_SCK']):
        p.tp('TP'+str(i+1),32+(i%4)*30,184+(i//4)*10,n)
    p.text(145,109,'01F    ENGINE TO FACE     /     TWO STRAIGHT 16-WAY STRIPS',1.6)
    stack(p,False,170,127,85)
    p.text(145,166,'J3 mates J101. J4 mates J102. Match pin 1 at the upper end of both rows.',1.2)
    p.text(145,172,'Solder sockets on the inward face. Keep all probes and the two IDC headers accessible from the rear.',1.2)
    p.text(145,180,'J3 carries 3V3 and user controls. J4 carries 5 V and ten already current-limited outputs.',1.2)
    p.text(145,186,'Ground joins across both strips. Never carry the raw rack supply through this stack.',1.2)

    g=Page('Engine','02    Clock latch and jack drive','Gates')
    g.text(13,24,'02A    TWO 5 V TTL-INPUT LATCHES     /     ONE COMMON RISING EDGE',1.6)
    g.text(190,24,'02B    EACH JACK     /     TWO 1k SERIES RESISTORS',1.6)
    for idx,y in enumerate([39,124]):
        outputs=['DRV_'+n for n in gateorder]+['AUX'+str(n) for n in range(6)]
        shifts(g,'U'+str(2+idx),42,y,'GATE_TX' if idx==0 else 'CH_Q7S','GATE_SCK','GATE_LAT',
               outputs[8*idx:8*idx+8],'CH_Q7S' if idx==0 else None,step=9)
        cap(g,7+idx,104,y+74,'100n',V)
        g.text(120,y+74,'U'+str(2+idx)+' pin 16',1)
        for k in range(8):
            i=k+idx*8; yy=y+9*k
            if i>=10:continue
            n=gateorder[i]
            first,mid=pair(g,10+2*i,134,yy,'tip','DRV_'+n,'MID_'+n)
            end,_=pair(g,11+2*i,164,yy,'tip','MID_'+n,'TIP_'+n)
            g.join(('U'+str(idx+2),str([15,1,2,3,4,5,6,7][k])),first,tap=89)
            g.join(mid,end)
            pair(g,30+i,232,yy,'100k','DRV_'+n,G)
            g.text(258,yy,f'{n}     /     J4 pin {6+i}    to    J{110+jacks.index(n)} tip',1.15)
    g.text(154,147,'02C    DEFINED LEVELS DURING RESET',1.58)
    row(g,'R',186,158,40,[('100k',n,G) for n in ['GATE_TX','GATE_SCK','GATE_LAT']])
    g.text(210,160,'R30-R39 hold the jack drivers low while /OE is high.',1.12)
    g.text(210,166,'R40-R42 set the serial idle state before the Pico starts.',1.12)
    g.text(210,172,'U2 Q7S feeds U3 DS. Shift U3 first, MSB first, then U2.',1.12)
    g.text(154,187,'U3 bits 2-7 continue on sheet 03. Shift and latch the full 16-bit image on every edge.',1.12)
    g.text(154,193,'The ten jacks are outputs. Normals are left open. Nominal high into 100k is 4.90 V.',1.12)
    g.text(14,208,'Timebase • GP14 data, GP15 clock, GP16 latch. Keep the PIO/DMA schedule independent of screen writes and key polling.',1.22)

    e=Page('Engine','03    Expansion bus','Expansion')
    e.text(12,25,'03A    SIX SYNCHRONOUS 5 V OUTPUTS',1.65)
    for i in range(6):
        pair(e,50+i,48,39+12*i,'1k','AUX'+str(i),'X'+str(i))
        pair(e,56+i,99,39+12*i,'100k','AUX'+str(i),G)
    e.text(12,108,'Header signals only. Buffer each X line on the expander before driving a jack.',1.15)
    e.text(12,114,'U3 provides six more outputs on the same latch edge as the main panel.',1.15)
    e.text(12,126,'03B    SPARE PICO PINS     /     3V3 ONLY',1.65)
    row(e,'R',50,139,62,[('100R',gp[i],'IO'+str(i)) for i in range(6)])
    row(e,'R',110,139,68,[('1k',gp[i],'ADC'+str(i-26)) for i in [26,27,28]])
    e.text(82,170,'GP26-28 can also serve as digital I/O.',1.14)
    e.text(82,176,'Use only with conditioned, buffered inputs.',1.14)
    e.text(155,25,'03C    J2     /     EXP-26     /     NOCTURNE     /     STRAIGHT IDC',1.65)
    sides=[[],[]]
    for i,n in enumerate(bus):sides[i%2].append((i+1,str(i+1),n))
    e.block('J2','idc26',183,40,*sides,w=19,step=5)
    e.text(225,40,'1-12    X0-X5 and returns',1.42)
    e.text(225,49,'13-14    +5 V and GND',1.42)
    e.text(225,58,'15-20    GP0-GP5',1.42)
    e.text(225,67,'21-22    GND and +3V3',1.42)
    e.text(225,76,'23-26    ADC0, GND, ADC1, ADC2',1.42)
    e.text(225,91,'STRIPE = PIN 1 = GND',1.5)
    e.text(225,98,'Internal only. Power down before patching.',1.13)
    cap(e,9,180,118,'1u',V);cap(e,10,212,118,'1u',L)
    e.text(155,133,'03D    INTERFACE CONTRACT',1.65)
    for i,line in enumerate([
        'One Nocturne expander, 100 mm maximum cable target. No external supply or hot insertion.',
        'Budget 50 mA at +5 V and 25 mA at +3V3. Common ground only.',
        'GP0/1 can run I2C0. Place one pull-up pair to +3V3 on the expander.',
        'Use PIO for a separate GP2-5 SPI port. SPI0 is already driving the LCD.',
        'Alternative: GP0-5 accept six logic triggers. Condition negative and 5 V signals first.',
        'ADC lanes take 0 to 3.3 V only. No raw CV or clocks on this ribbon.',
        'Leave unused expansion outputs low. No on-board detection or address protocol.'
    ]): e.text(155,145+i*7,line,1.18)
    save([p,g,e])

def face():
    f=Page('Face','01    Panel links, display and rotary encoder')
    f.text(12,24,'01A    BOARD LINKS     /     HEADERS ON BACK',1.65)
    stack(f,True,35,38,72)
    f.text(12,76,'J101 to Engine J3. J102 to Engine J4. Top ends marked 1.',1.15)
    cap(f,101,36,87,'10u',V);cap(f,102,100,87,'1u',L)
    f.text(153,24,'01B    EASTRISING 1.8 INCH     /     ST7735S     /     SPI0',1.65)
    names=['GND','A0','SCL','SDA','GND','CS_N','RST_N','LEDK','LEDA','VCC','VCC','GND']
    signals=[G,'LCD_DC','LCD_SCK','LCD_TX',G,'LCD_CS_N','LCD_RST_N',G,'BKL',L,L,G]
    # Top contact. Viewed from front, flex exits to the right, pin 1 uppermost.
    # Rotate J103 +90 degrees (mouth right), putting contact 12 at the top.
    left=[(12-i,'F'+str(i+1)+' '+pn,signals[i]) for i,pn in enumerate(names)]
    f.block('J103','lcd',217,36,left,[('MP','SHIELD',G)],25)
    _,b=pair(f,101,192,60,'BL',V,'BKL')
    f.join(b,('J103','4'))
    cap(f,103,263,51,'100n',L);cap(f,104,297,51,'1u',L)
    f.text(245,60,'C103 / C104 at J103 pins 2 and 3.',1.1)
    f.text(245,66,'Top contact, mouth right. Flex 1 = J103.12.',1.1)
    f.text(245,72,'F1-F12 are LCD1 flex pins. Verify fold first.',1.1)
    row(f,'R',176,77,102,[('10k','LCD_CS_N',L),('100k','LCD_RST_N',G),('100k','LCD_DC',G)])
    f.text(205,83,'Landscape    160 x 128    /    visible centre x = 25.25 mm',1.4)
    f.text(205,90,'Release reset after the 3V3 rail settles. Send only dirty rectangles.',1.1)
    f.rule(12,103,317,103)
    f.text(12,111,'01C    24-DETENT PUSH ENCODER     /     ACTIVE LOW',1.65)
    f.block('SW109','enc',36,128,[('C','COM',G),('S2','SW',G),('SH','CASE',G)],[('A','A','EA'),('B','B','EB'),('S1','PUSH','ES')],25,step=14)
    for i,(net,n) in enumerate(zip(['EA','EB','ES'],['ENC_A','ENC_B','ENC_SW'])):
        y=128+i*14
        a,b=pair(f,105+i,95,y,'1k',net,n)
        f.join(('SW109',['A','B','S1'][i]),a,tap=70)
        c,d=f.inline('C'+str(105+i),'10n',130,y,n,G)
        f.join(b,c,tap=106)
        pair(f,108+i,177,y,'10k',net,L)
    f.text(13,173,'Three identical contact filters. The common and switch return go to GND. Use Schmitt inputs and a quadrature state table.',1.14)
    f.text(13,179,'Confirm rotation sense and switch travel with the actual knob fitted. Reverse the decoder sign in firmware if necessary.',1.14)
    f.text(214,111,'01D    STARTUP BIAS',1.65)
    row(f,'R',248,126,111,[('100k',n,G) for n in ['LED_LAT','UI_SCK','UI_TX','KEY_LD_N','LCD_SCK','LCD_TX']])
    f.text(270,127,'Keep UI clocks low at startup.',1.12)
    f.text(270,133,'KEY_LD_N low loads keys.',1.12)
    f.text(270,139,'LCD_CS_N high deselects.',1.12)
    f.text(270,145,'LCD_RST_N low holds reset.',1.12)
    f.text(13,193,'Use the panel light registers for visible pulse stretching. Never lengthen an electrical gate for visibility.',1.25)

    k=Page('Face','02    Keys and serial readback','Keys')
    k.text(12,24,'02A    EIGHT INDEPENDENT CONTACTS     /     YELLOW LAMPS',1.65)
    for i,key in enumerate(keys):
        x=33+(i//4)*102;y=41+(i%4)*39
        k.text(x-18,y-10,f'{i}    {key}',1.35)
        name='K_'+key
        ref='SW'+str(101+i)
        # One diagonal always spans the NO contacts. Duplicate legs are left open.
        k.block(ref,'key',x,y,[(1,'A',name),(2,'SPARE',None),(5,'LED +','KA'+str(i))],
                [(4,'B',G),(3,'SPARE',None),(6,'LED -',G)],w=24,step=4)
        pair(k,120+i,x+34,y+16,'10k',L,name)
        _,b=pair(k,130+i,x-11,y+16,'2k2','LK'+str(i),'KA'+str(i))
        k.join(b,(ref,'5'),via=[(x-5,y+16),(x-5,y+8)])
    k.text(220,24,'02B    KEY SNAPSHOT     /     3V3',1.65)
    k.block('U101','74HC165',248,40,[(n,'D'+str(i),'K_'+keys[i],I) for i,n in enumerate([11,12,13,14,3,4,5,6])],
       [(9,'Q7','KEY_Q',O),(7,'Q7_N',None,O),(1,'PL_N','KEY_LD_N',I),(2,'CP','UI_SCK',I),(15,'CE_N',G,I),(10,'DS',G,I),(16,'VCC',L,PI),(8,'GND',G,PI)],w=25,step=5)
    a,_=pair(k,140,288,40,'100R','KEY_Q','KEY_RX')
    k.join(('U101','9'),a)
    cap(k,108,253,88,'100n',L)
    k.text(269,88,'U101 pin 16',1.08)
    k.text(220,105,'02C    POLLING ORDER',1.65)
    for i,line in enumerate([
        '1. Idle SCK low. Pulse PL low, then high.',
        '2. Sample D7 first, before the next rising edge.',
        '3. Shift 24 lamp bits, sampling D7 to D0 on bits 1 to 8.',
        '4. Strobe LED_LAT once. Debounce in firmware.',
        '5. A pressed key reads zero. Multiple keys are valid.',
        '6. Set /OE high via ARM = 0 before initialisation.'
    ]):k.text(220,116+i*7,line,1.14)
    k.text(220,170,'02D    FIT CHECK',1.65)
    k.text(220,181,'Use the three-relief Thonk footprint. Verify diagonal',1.16)
    k.text(220,187,'continuity and LED polarity before fitting all eight.',1.16)
    k.text(13,202,'The switch labels refer to the top view of the PCB footprint. Use pads 1 and 4 for the contact. Leave 2 and 3 open. Check 5 = anode and 6 = cathode on a loose sample.',1.12)

    o=Page('Face','03    Lamp latches and ten outputs','Outputs')
    o.text(13,24,'03A    UI SHIFT CHAIN     /     5 V',1.65)
    lamps=['LK'+str(i) for i in range(8)]+['L_'+n for n in gateorder]+[None]*6
    for i in range(3):
        y=38+55*i
        shifts(o,'U'+str(102+i),40,y,['UI_TX','LQ1','LQ2'][i],'UI_SCK','LED_LAT',lamps[i*8:i*8+8],['LQ1','LQ2',None][i])
        cap(o,109+i,34,y+41,'100n',V)
        o.text(50,y+41,'U'+str(102+i)+' pin 16',1.1)
    o.text(101,24,'03B    TEN YELLOW INDICATORS',1.65)
    o.text(207,24,'03C    PJ301M-12     /     TIP IS CURRENT LIMITED ON ENGINE',1.65)
    for i,n in enumerate(jacks):
        y=37+i*16
        o.text(98,y,n,1.36)
        _,mid=pair(o,150+i,132,y,'2k2','L_'+n,'LA'+str(i))
        an,_=o.inline('D'+str(101+i),'led',152,y,'LA'+str(i),G)
        o.join(mid,an)
        o.block('J'+str(110+i),'jack',230,y,[('T','TIP','TIP_'+n),('TN','NORMAL',None)],[('S','SLEEVE',G)],24)
        o.text(270,y,'OUT '+n+'     /     J102.'+str(6+gateorder.index(n)),1.28)
    o.text(13,202,'UI image order    U104 then U103 then U102, Q7 first. Send zero for the six unused lamp channels. Jack normals float individually.',1.2)
    save([f,k,o])

def mapping():
    with (root/'LCD.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['ER-TFT018-3 flex pin','J103 contact','Signal'])
        for i in range(1,13):
            w.writerow([i,13-i,manifest['J103']['pins'][str(13-i)]])
    for name,pairs in [('Stack',[('J3',stack_a),('J4',stack_b)]),('EXP-26',[('J2',bus)]),('GPIO',[('A1',list(gp.values()))])]:
        with (root/(name+'.csv')).open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['Engine','Pin','Signal','Destination'])
            for ref,signals in pairs:
                for i,n in enumerate(signals,1):
                    dest={'J3':'J101','J4':'J102','J2':'EXP','A1':'GP'+str(list(gp)[i-1]) if ref=='A1' else ''}[ref]
                    if ref=='A1': i=next(p for p,v in manifest['A1']['pins'].items() if v==n)
                    w.writerow([ref,i,n,dest])
if __name__=='__main__':
    engine()
    face()
    exports()
    mapping()
