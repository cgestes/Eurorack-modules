"""Circuit transcriptions. NLC source PDFs are saved in each reference folder."""
from model import Circuit,FP,bbd_symbol

def standardize_first7(m,header_y=15.6):
    """Keep PCB height <=108.5 mm (10 mm top/bottom rail clearance) and stockable 25V 0805 bulk caps."""
    m.board=[0.7,10.0,round(m.width-1.4,2),108.5]
    for ref in ('C901','C902'):
        if ref in m.parts:m.parts[ref]['value']='10u 25V'
    if not m.power_connector:
        m.power_connector={'x':round(m.width/2,2),'y':header_y,'rotation':90}

def splosh():
    m=Circuit('lets-splosh',"LET'S SPLOSH",12,60.6)
    combos=[('CT','NB'),('CN','TB'),('CB','TN'),('CTN','B'),('CTB','N'),('CNB','T'),('TNB','C'),('CTNB','')]
    for row,(letter,label) in enumerate(zip('CTNB',('CUSTARD','TREACLE','NATTO','BATTER'))):
        m.jack('J'+str(10+row),letter,6.6,28+25*row,label,group='Inputs')
    for i,(plus,minus) in enumerate(combos):
        n=100*(i+1);g=f'{plus}/{minus}' if minus else plus
        m.group=g;m.centres[g]=[20 if i%2==0 else 44,25+(i//2)*25]
        inv=f'N{i+1}';non=f'P{i+1}';op=f'A{i+1}';pos=f'POS{i+1}';neg=f'NEG{i+1}'
        rn=n
        for letter in plus:rn+=1;m.r(rn,'100k',letter,non)
        for letter in minus:rn+=1;m.r(rn,'100k',letter,inv)
        # 2/2 uses one + input grounding resistor; 3/1 moves it to -.
        # The 4-input summing section has five grounding resistors, matching
        # the 60 x 100k source BOM and its PCB drawing.
        if len(plus) in (2,4):rn+=1;m.r(rn,'100k',non,'GND')
        for _ in range(1 if len(plus)==3 else 4 if len(plus)==4 else 0):
            rn+=1;m.r(rn,'100k',inv,'GND')
        rn+=1;m.r(rn,'100k',inv,pos);rn+=1;m.r(rn,'100k',inv,neg)
        m.op(f'U{i//2+1}',i%2+1,non,inv,op)
        m.d(n+1,op,pos);m.d(n+2,neg,op)
        row=i//2;cols=(18.45,30.3) if i%2==0 else (42.15,54.0)
        for k,(node,sgn,x) in enumerate(zip((pos,neg),('+','-'),cols)):
            rn+=1;out=f'O{i+1}{k}';m.r(rn,'1k',node,out)
            m.jack(f'J{n+k+1}',out,x,28+row*25,g+sgn,output=True)
            rn+=1;led=f'L{i+1}{k}';m.r(rn,'10k',node,led)
            m.led(f'D{n+3+k}',led,x,39+row*25,bipolar=False,negative=k==1)
    m.notes=['Eight differential rectifiers, sixteen outputs.','60 x 100k mixing / feedback resistors as source BOM.','Use superbright 3 mm LEDs for 10k drive; local 100n bypasses added.']
    m.finish();standardize_first7(m);return m

def sloth():
    m=Circuit('triple-sloth','TRIPLE SLOTH',8,40.3)
    # Match NLC panel column order: APATHY (left), INERTIA (centre), TORPOR (right),
    # so each pot and CV jack sits directly above its own column.
    definitions=[
      dict(label='INERTIA',p='I',u='U1',buf=('U2',1),R=(1,2,3,6,7,8,9),val=('10M','10M','10M','100k','220k','68M','100M'),caps=(1,3,2),bank=range(4,8),rx=4,ry=5,rg=11,rz=37,rzz=46,ledr=10,x=20.15),
      dict(label='APATHY',p='A',u='U3',buf=('U5',1),R=(13,14,16,17,20,21,22),val=('1M','1M','1M','100k','100k','6M8','10M'),caps=(9,10,11),bank=range(12,17),rx=15,ry=19,rg=18,rz=36,rzz=47,ledr=23,x=8),
      dict(label='TORPOR',p='T',u='U4',buf=('U5',2),R=(24,25,26,28,29,30,31),val=('100k','100k','100k','100k','100k','1M','4M7'),caps=(17,18,19),bank=range(20,25),rx=27,ry=32,rg=None,rz=35,rzz=None,ledr=33,x=32.3),
    ]
    for d in definitions:
        p=d['p'];g=d['label'];m.group=g;m.centres[g]=[20.15,88 if p=='I' else 58 if p=='A' else 30]
        net=lambda s:p+'_'+s
        a,b,c,ri,rf,rn,rl=d['R'];vals=d['val']
        m.r(a,vals[0],net('SUM1'),net('FB') if p!='I' else net('SLOW'))
        if p!='I':
            x=10.15 if p=='A' else 30.15;rv='RV1' if p=='A' else 'RV2'
            # Wiper tied to the CCW end, as on NLC's version 22: clockwise lowers resistance.
            m.pot(rv,'B100k' if p=='A' else 'B10k',net('FB'),net('FB'),net('SLOW'),x,25,g)
            rcv=12 if p=='A' else 34;m.r(rcv,'470k',net('CV'),net('SUM3'))
            m.jack('J'+str(rcv),net('CV'),x,43,g+' CV')
            m.controls[-1]['rotation']=90 if p=='A' else 270
        m.r(b,vals[1],net('XRAW'),net('SLOW'));m.r(c,vals[2],net('SLOW'),net('SUM2'))
        m.r(ri,vals[3],net('YRAW'),net('SUM3'));m.r(rf,vals[4],net('SUM3'),net('ZRAW'))
        m.r(rn,vals[5],net('ZRAW'),net('SUM1'))
        m.r(rl,vals[6],net('SAT'),net('LIMIT') if p=='A' else net('SUM1'))
        if p=='A':m.r(48,'4M7',net('LIMIT'),net('SUM1'))
        for cnum in d['caps'][:2]:m.c(cnum,'1u 25V',net('SUM1'),net('XRAW'))
        m.c(d['caps'][2],'1u 25V',net('SUM2'),net('YRAW'))
        for cnum in d['bank']:m.c(cnum,'10u 25V',net('SLOW'),'GND')
        for unit,minus,out in [(1,'SUM1','XRAW'),(2,'SUM2','YRAW'),(3,'SUM3','ZRAW'),(4,'ZRAW','SAT')]:
            m.op(d['u'],unit,'GND',net(minus),net(out),'TL074')
        m.op(*d['buf'],net('ZRAW'),net('ZBUF'),net('ZBUF'))
        m.r(d['rx'],'1k',net('XRAW'),net('X'))
        m.r(d['ry'],'4k7' if d['rg'] else '1k',net('YRAW'),net('Y'))
        if d['rg']:m.r(d['rg'],'4k7',net('Y'),'GND')
        m.r(d['rz'],'4k7' if d['rzz'] else '1k',net('ZBUF'),net('Z'))
        if d['rzz']:m.r(d['rzz'],'4k7',net('Z'),'GND')
        m.r(d['ledr'],'1k',net('ZBUF'),net('LED'))
        m.led('D'+str(d['ledr']),net('LED'),d['x'],53)
        for k,(label,y) in enumerate(zip('XYZ',(64,80,96))):m.jack(f'J{100+ord(p)+k*10}',net(label),d['x'],y,label,output=True)
    m.group='Difference rectifier';m.centres[m.group]=[20.15,108]
    for n,a,b in [(40,'I_Z','DIFF_N'),(41,'A_Z','DIFF_N'),(42,'T_Z','DIFF_P'),(45,'DIFF_P','GND'),(38,'DIFF_N','POS'),(39,'DIFF_N','NEG')]:m.r(n,'100k',a,b)
    m.op('U2',2,'DIFF_P','DIFF_N','DIFF_AMP')
    # Current build-guide correction: these two orientations are opposite
    # the old v2 PCB / schematic output labels.
    m.d(1,'DIFF_AMP','POS');m.d(2,'NEG','DIFF_AMP')
    m.r(43,'1k','POS','PLUS');m.r(44,'1k','NEG','MINUS')
    m.jack('J44','MINUS',8,112,'-',output=True);m.controls[-1]['rotation']=90
    m.jack('J43','PLUS',32.3,112,'+',output=True);m.controls[-1]['rotation']=270
    m.notes=['R7 = 220k per current source correction.','Apathy (L) / Inertia (C) / Torpor (R) panel order matches NLC.','Rectifier diode correction applied; 1k LED resistors.','100n bypass at each IC rail; 2 x 10u 25V power bulk.']
    m.finish();standardize_first7(m);return m

def hypster():
    m=Circuit('hypster','HYPSTER',12,60.6,'Ian Fritz / Nonlinearcircuits Eurorack adaptation')
    m.group='CV and current control';m.centres[m.group]=[28,30]
    for ref,ccw,w,cw,x,y,label in [
      ('RV23','GND','GAIN_W','+12V',10.3,24,'GAIN'),('RV25','GND','GAIN_CVW','GAIN_CV',10.3,44,'GAIN CV'),
      ('RV27','GND','FINE_W','+12V',30.3,24,'GAIN FINE'),('RV34','GND','DAMP_W','+12V',50.3,24,'DAMP'),
      ('RV36','GND','DAMP_CVW','DAMP_CV',50.3,44,'DAMP CV'),('RV43','-12V','RATE_W','GND',30.3,44,'RATE'),
      ('RV45','GND','RATE_CVW','RATE_CV',30.3,64,'RATE CV')]:m.pot(ref,'B100k',ccw,w,cw,x,y,label)
    for ref,net,x,label in [('J10','GAIN_CV',10.3,'GAIN'),('J11','RATE_CV',30.3,'RATE'),('J12','DAMP_CV',50.3,'DAMP')]:
        m.jack(ref,net,x,78.5,label);m.controls[-1]['rotation']=90 if x<30 else 270
    rows=[(24,'220k','GAIN_W','GS'),(26,'220k','GAIN_CVW','GS'),(28,'1M','FINE_W','GS'),(29,'1M','+12V','GS'),(30,'100k','GAMP','GS'),
          (31,'120k','GB','-12V'),(32,'18k','GE','GND'),(33,'4k7','GC','GCUR'),
          (35,'270k','DAMP_W','DS'),(37,'270k','DAMP_CVW','DS'),(38,'560k','+12V','DS'),(39,'100k','DAMP','DS'),
          (40,'120k','DB','-12V'),(41,'18k','DE','GND'),(42,'4k7','DC','DCUR'),
          (44,'68k','RATE_W','RS'),(46,'68k','RATE_CVW','RS'),(47,'270k','+12V','RS'),(48,'2k','RAMP','RS'),(49,'120k','EXPO','-12V')]
    for row in rows:m.r(*row)
    m.op('U1',1,'GND','GS','GAMP','TL074');m.op('U1',2,'GND','DS','DAMP','TL074');m.op('U1',3,'GND','RS','RAMP','TL074')
    m.d(1,'GAMP','GB');m.d(5,'DAMP','DB')
    m.bjt(1,True,'GB','GE','GC');m.bjt(2,True,'DB','DE','DC')
    m.bjt(3,False,'RAMP','EXPO','+12V');m.bjt(4,True,'EXPO','GND','RCUR')
    m.d(2,'GCUR','LIM1');m.d(3,'LIM1','LIM2');m.d(4,'LIM2','DCUR')
    m.group='U resonator';m.centres[m.group]=[14,50]
    for row in [(1,'82k','X_INV','G_PLUS'),(2,'220','G_PLUS','GND'),(3,'220','G_MINUS','GND'),(4,'10k','GCUR','G_BIAS'),
                (5,'220k','G_SUM','G_RAW'),(6,'2k2','U_ZNODE','GND'),(7,'33k','U_ZNODE','U_NLM'),(8,'100k','U_NL','U_NLM'),
                (9,'220k','G_RAW','U_NLP'),(10,'100k','U_NLP','GND'),(11,'82k','U_NL','U_RM'),(12,'220','U_RM','GND'),(13,'220','U_RP','GND'),
                (14,'10k','RCUR','U_RBIAS'),(19,'180k','U_RAW','D_PLUS'),(20,'220','D_PLUS','GND'),(21,'220','D_MINUS','GND'),(22,'10k','DCUR','D_BIAS')]:m.r(*row)
    m.ota('U6','A','G_PLUS','G_MINUS','G_SUM','G_BIAS')
    m.op('U1',4,'GND','G_SUM','G_RAW','TL074')
    m.d(101,'G_RAW','U_ZMID','ZMM4V7');m.d(102,'U_ZNODE','U_ZMID','ZMM4V7')
    m.op('U2',1,'U_NLP','U_NLM','U_NL','TL074')
    m.ota('U6','B','D_PLUS','D_MINUS','U_RP','D_BIAS')
    m.ota('U7','A','U_RP','U_RM','U_INT','U_RBIAS')
    m.group='Z resonator';m.centres[m.group]=[44,53]
    for row in [(50,'2k2','Z_ZNODE','GND'),(51,'33k','Z_ZNODE','Z_NLM'),(52,'330k','U_RAW','Z_NLP'),(53,'100k','Z_NLP','GND'),
                (54,'100k','Z_NL','Z_NLM'),(55,'82k','Z_NL','Z_RM'),(56,'220','Z_RM','GND'),(57,'220','Z_RP','GND'),(58,'10k','RCUR','Z_RBIAS'),(59,'82k','Z_RAW','Z_RP')]:m.r(*row)
    m.d(103,'U_RAW','Z_ZMID','ZMM4V7');m.d(104,'Z_ZNODE','Z_ZMID','ZMM4V7')
    m.op('U3',1,'Z_NLP','Z_NLM','Z_NL','TL074');m.ota('U7','B','Z_RP','Z_RM','Z_INT','Z_RBIAS')
    m.group='Y resonator';m.centres[m.group]=[14,83]
    for row in [(62,'1k','Z_RAW','Y_HALF'),(63,'1k','Y_HALF','GND'),(66,'2k2','Y_NLP','GND'),(67,'180k','Y_HALF','Y_NLM'),
                (68,'100k','Y_NL','Y_NLM'),(69,'39k','Y_NLM','GND'),(70,'47k','Y_NL','Y_RM'),(71,'220','Y_RM','GND'),(72,'220','Y_RP','GND'),
                (73,'10k','RCUR','Y_RBIAS'),(74,'220k','Y_RAW','Y_RP')]:m.r(*row)
    m.d(6,'Y_DMID','Y_HALF');m.d(105,'Y_DMID','Y_NLP','ZMM4V7')
    m.op('U4',1,'Y_NLP','Y_NLM','Y_NL','TL074');m.ota('U8','A','Y_RP','Y_RM','Y_INT','Y_RBIAS')
    m.group='X resonator';m.centres[m.group]=[44,84]
    for row in [(77,'1k','Y_RAW','X_HALF'),(78,'1k','X_HALF','GND'),(81,'2k2','X_ZNODE','GND'),(82,'100k','X_ZNODE','X_NLM'),
                (83,'220k','X_HALF','X_NLM'),(84,'100k','X_NL','X_NLM'),(85,'47k','X_NL','X_RM'),(86,'220','X_RM','GND'),
                (87,'220','X_RP','GND'),(88,'10k','RCUR','X_RBIAS'),(89,'330k','X_RAW','X_RP')]:m.r(*row)
    m.d(7,'X_HALF','X_DMID');m.d(106,'X_ZNODE','X_DMID','ZMM4V7')
    m.op('U5',1,'GND','X_NLM','X_NL','TL074');m.ota('U8','B','X_RP','X_RM','X_INT','X_RBIAS')
    # Each resonator's integrator, inverted output and independent LED buffer.
    for i,(p,u,rx,rin,rf,rneg,x) in enumerate([('U','U2',15,16,17,18,8),('Z','U3',60,61,64,65,22.6),('Y','U4',75,76,79,80,38),('X','U5',90,91,92,93,52.6)],1):
        m.group=p+' resonator'
        m.op(u,2,'GND',p+'_INT',p+'_RAW','TL074');m.c(i,'1n C0G',p+'_INT',p+'_RAW')
        m.r(rx,'1k',p+'_RAW',p+'_OUT');m.r(rin,'100k',p+'_RAW',p+'_INVM');m.r(rf,'100k',p+'_INV',p+'_INVM')
        m.op(u,3,'GND',p+'_INVM',p+'_INV','TL074');m.r(rneg,'1k',p+'_INV',p+'_NEG')
        m.op(u,4,p+'_RAW',p+'_LEDBUF',p+'_LEDBUF','TL074');m.r(100+i,'1k',p+'_LEDBUF',p+'_LED')
        m.led(f'D{110+i}',p+'_LED',x,91)
        m.jack(f'J{100+i}',p+'_OUT',x,99,p,output=True);m.controls[-1]['rotation']=90 if x<30 else 270
        m.jack(f'J{110+i}',p+'_NEG',x,112,'-'+p,output=True);m.controls[-1]['rotation']=90 if x<30 else 270
    m.group='Shape switches';m.centres[m.group]=[30,65]
    for row in [(94,'220k','X_RP','SHAPE_A'),(95,'100k','SHAPE_A','SHAPE_B'),(96,'82k','Y_RP','SHAPE_B'),
                (97,'470k','SHAPE_COMMON','WILD_R'),(98,'82k','WILD_R','X_INV')]:m.r(*row)
    m.d(8,'WILD','WILD_R');m.d(9,'WILD_R','WILD')
    # Opposite-throw MTS-102: lever UP closes 2-3, lever DOWN closes 1-2.
    # Match NLC panel throw directions: SW1 UP=SQUIRRELY (SHAPE_A), DOWN=CURLY (SHAPE_B);
    # SW2 UP=WILD, DOWN=MILD (disconnected).
    m.switch('SW1','SHAPE_B','SHAPE_COMMON','SHAPE_A',10.3,64,'SHAPE')
    m.controls[-1].update(up_label='SQUIR',down_label='CURLY')
    m.switch('SW2',None,'SHAPE_COMMON','WILD',50.3,64,'WILD')
    m.controls[-1].update(up_label='WILD',down_label='MILD')
    m.notes=['NLC two-switch shape option; optional limiter fitted.','Author paper resolves repeated R61/R65 labels.','All pots B100k; LEDs bipolar, two pins.','Local 100n bypass at every IC supply pin.']
    m.parts['D106']['footprint']='Arcore:D_MiniMELF_AssemblyOnly'
    m.finish();standardize_first7(m);return m

def choral():
    bbd_symbol()
    m=Circuit('choral-generator','CHORAL GENERATOR',18,91.1)
    for i in range(1,4):
        n=i*100;net=lambda s:f'CH{i}_{s}'
        g=f'Channel {i} clock';m.group=g;m.centres[g]=[18,25+(i-1)*31]
        y=24+20*(i-1)
        m.pot(f'RV{n+1}','B100k','-12V',net('DELAY_W'),'+12V',13, y, 'DELAY')
        m.pot(f'RV{n+2}','B100k','GND',net('CV_W'),net('CV'),35,y,'CV')
        for k,(label,s,x) in enumerate([('IN','IN',13),('CV','CV',35),('1V','VPO',57),('OUT','OUT',79)]):
            normal=(f'CH{i-1}_{s}' if i>1 and s in ('IN','CV','VPO') else 'GND')
            m.jack(f'J{n+k+1}',net(s),x,88+(i-1)*12,f'{label} {i}',normal=normal,output=s=='OUT')
            m.controls[-1]['rotation']=90
        def r(k,val,a,b):return m.r(n+k,val,net(a) if a not in ('GND','+12V','-12V','+5V') else a,net(b) if b not in ('GND','+12V','-12V','+5V') else b)
        for row in [(1,'33k','CV_W','CSUM'),(2,'150k','DELAY_W','CSUM'),(3,'1M','-12V','CSUM'),(4,'100k','VPO','CSUM'),
                    (5,'1k8','CAMP','CSUM'),(6,'1k8','CPLUS','GND'),(7,'100k','EXPO','-12V'),(8,'15k','VCUR','VBIAS'),(9,'15k','FCUR','FBIAS'),
                    (10,'10k','VMINUS','GND'),(11,'100k','SQUARE','VMINUS'),(12,'30k','TANK','TIMEC'),(13,'15k','FETS','-12V'),
                    (14,'100k','FETS','SP'),(15,'300k','SQUARE','SP'),(16,'12k','CLKD','CLKIN'),(17,'10k','CLKIN','GND')]:r(*row)
        m.op(f'U{i*10+1}',1,net('CPLUS'),net('CSUM'),net('CAMP'))
        m.op(f'U{i*10+1}',2,net('SP'),'GND',net('SQUARE'))
        m.bjt(n+1,False,net('CAMP'),net('EXPO'),'+12V')
        m.bjt(n+2,True,net('EXPO'),'GND',net('VCUR'));m.bjt(n+3,True,net('EXPO'),'GND',net('FCUR'))
        m.ota(f'U{i*10+3}','A','GND',net('VMINUS'),net('TANK'),net('VBIAS'))
        m.add('JFET',f'Q{n+4}','MMBFJ309LT1G',{'1':'+12V','2':net('FETS'),'3':net('TANK')})
        m.c(n+1,'47p C0G',net('TIMEC'),'GND');m.d(n+1,net('SQUARE'),net('CLKD'))
        u=f'U{i*10+4}'
        for unit,pin_in,pin_out,inn,out in [(6,13,12,'CLKIN','CLKBUF'),(3,5,6,'CLKBUF','C2A'),(4,9,8,'CLKBUF','C2B'),(5,11,10,'CLKBUF','C2C'),(1,1,2,'CLK2','C1A'),(2,3,4,'CLK2','C1B')]:
            m.add('CMOS',u,'CD40106B',{str(pin_in):net(inn),str(pin_out):net(out)},unit=unit,lib='4xxx:40106')
        # Isolate each paralleled driver with 22 ohms. Clock phase topology
        # is unchanged; direct CMOS output-to-output connections are avoided.
        for k,(a,b) in enumerate([('C1A','CLK1'),('C1B','CLK1'),('C2A','CLK2'),('C2B','CLK2'),('C2C','CLK2')],50):r(k,'22',a,b)
        m.group=f'Channel {i} delay';m.centres[m.group]=[46,25+(i-1)*31]
        m.add('BBD',f'U{i*10+5}','V3207D',{'1':'GND','2':net('CLK1'),'3':net('SAMPLE'),'4':net('VGG'),'5':'+5V','6':net('CLK2'),'7':net('BBD1'),'8':net('BBD2')},lib='Arcore:V3207')
        for row in [(18,'3k3','+5V','VGG'),(19,'47k','VGG','GND'),(20,'100k','IN','AINM'),(21,'15k','AINAMP','AINM'),(22,'18k','AINP','GND'),
                    (23,'82k','-12V','AINM'),(24,'1k','AINAMP','SAMPLE'),(25,'100k','BBD1','GND'),(26,'100k','BBD2','GND'),
                    (27,'10k','BAL','OUTSUM'),(28,'47k','DC_W','OUTSUM'),(29,'22k','GAIN_END','GAINAMP')]:r(*row)
        m.op(f'U{i*10+2}',1,net('AINP'),net('AINM'),net('AINAMP'))
        m.d(n+2,'GND',net('SAMPLE'));m.d(n+3,net('SAMPLE'),'+5V')
        m.trim(f'RV{n+4}','10k BAL',net('BBD1'),net('BAL'),net('BBD2'))
        m.trim(f'RV{n+5}','100k DC','-12V',net('DC_W'),'+12V')
        m.trim(f'RV{n+6}','100k GAIN',net('OUTSUM'),net('OUTSUM'),net('GAIN_END'))
        m.add('TP',f'TP{i}',f'BAL{i}',{'1':net('BAL')})
        m.op(f'U{i*10+2}',2,'GND',net('OUTSUM'),net('GAINAMP'))
        m.c(n+5,'100n','+5V','GND');m.parts[f'C{n+5}']['near']=f'U{i*10+5}'
        m.c(n+6,'10u 25V','+5V','GND')
        m.group=f'Channel {i} filter';m.centres[m.group]=[73,25+(i-1)*31]
        for row in [(30,'100k','GAINAMP','FMINUS'),(31,'220','FMINUS','GND'),(32,'220','FPLUS','GND'),(33,'100k','RAW','FPLUS'),
                    (34,'1k','RAW','OUT'),(35,'22k','REGEN_W','REGEN_COM'),(36,'100k','REGEN_POS','AINM'),(37,'100k','REGEN_NEG','AINP')]:r(*row)
        m.ota(f'U{i*10+3}','B',net('FPLUS'),net('FMINUS'),net('FINT'),net('FBIAS'))
        opref,opunit=('U71',i) if i<3 else ('U72',1)
        m.op(opref,opunit,'GND',net('FINT'),net('RAW'));m.c(n+2,'1n C0G',net('FINT'),net('RAW'))
        m.pot(f'RV{n+3}','B100k','GND',net('REGEN_W'),net('RAW'),57,y,'REGEN')
        m.switch(f'SW{i}',net('REGEN_POS'),net('REGEN_COM'),net('REGEN_NEG'),79,y,'UP - / DOWN +',three=True)
        m.controls[-1].update(up_label='-',down_label='+',centre_label='OFF')
    m.group='Mix and 5V supply';m.centres[m.group]=[45.5,48]
    for i in range(1,4):m.r(400+i,'100k',f'CH{i}_RAW','MIXSUM')
    m.r(404,'47k','MIXRAW','MIXSUM');m.r(405,'1k','MIXRAW','MIXOUT');m.op('U72',2,'GND','MIXSUM','MIXRAW')
    m.jack('J400','MIXOUT',79,76,'OUT ALL',output=True);m.controls[-1]['rotation']=90
    m.add('REG','U90','L78L05_SO8',{'1':'+5V','2':'GND','3':'GND','4':None,'5':None,'6':'GND','7':'GND','8':'+12V'},lib='Regulator_Linear:L78L05_SO8',fp=FP['TL072'])
    m.c(401,'10u 25V','+12V','GND');m.c(402,'10u 25V','+5V','GND');m.c(403,'100n','+5V','GND')
    m.notes=['15k input feedback / 82k bias per corrected BOM.','Three regen switches; IN, CV and 1V normal 1->2->3.','22R isolation at five parallel clock drivers/channel.','V3207: pin 1 GND, pin 5 +5V. Socket on rear.','Three trimmers/channel: BAL, DC and GAIN.']
    m.finish();standardize_first7(m);return m

def compact_power(m,header_y=13.2):
    """The source's unshrouded 2x5 fits 4 HP; a boxed IDC header does not."""
    m.power_connector={'x':m.width/2,'y':header_y,'rotation':90,'unshrouded':True}
    m.parts['J1'].update(value='EURORACK 10 UNSHROUDED',footprint='Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical')
    for ref in ('D901','D902'):
        m.parts[ref].update(value='MBR0540',footprint='Diode_SMD:D_SOD-123')
    # The corrected Alpha bracket holes leave insufficient cross-side
    # courtyard clearance for a SOIC-14 below the 4 HP pot column.
    # TI PW is the same 14-pin circuit in TSSOP, mounted transverse to it.
    m.parts['U1'].update(footprint='Package_SO:TSSOP-14_4.4x5mm_P0.65mm',
                         manufacturer_part_number='TL074CPWR',
                         description='TI TL074CPWR, TSSOP-14 PW. Same pin map; do not fit a SOIC or substitute TL074H.')
    for control in m.controls:
        if control['kind']=='pot':
            control['knob_diameter']=10
            m.parts[control['ref']].update(footprint='Arcore:Alpha_RD901F_A4729',description='Alpha RD901F-40-15K-B100K, Tayda A-4729; 6 mm T18 spline; 10 mm maximum knob diameter.')

def razors():
    m=Circuit('razors','RAZORS',4,19.9)
    for i in (1,2):
        n=i*100;net=lambda s:f'RAZ{i}_'+s
        m.group=f'Razor {i}';m.centres[m.group]=[9.95,35 if i==1 else 68]
        m.pot(f'RV{i*2-1}','B100k',net('BIAS_N'),net('OFFSET'),net('BIAS_P'),9.95,25.0 if i==1 else 53.4,f'RAZOR {i}')
        m.pot(f'RV{i*2}','B100k','GND',net('CV_W'),net('CV'),9.95,39.2 if i==1 else 67.6,f'CV {i}')
        for r,v,a,b in [(1,'10k','+12V',net('BIAS_P')),(2,'10k','-12V',net('BIAS_N')),
          (3,'10k',net('CV_W'),net('OFFSET')),(4,'10k',net('DIODE'),net('TOP_N')),
          (5,'10k',net('IN'),net('TOP_P')),(6,'10k',net('IN'),net('BOTTOM_N')),
          (7,'10k',net('OFFSET'),net('BOTTOM_P')),(8,'47k',net('TOP'),net('SUM')),
          (9,'22k',net('BOTTOM'),net('SUM')),(10,'10k',net('IN'),net('SUM')),
          (11,'10k',net('SUM'),net('MIX')),(12,'1k',net('MIX'),net('CLIP')),
          (13,'1k',net('CLIP'),net('OUT'))]:m.r(n+r,v,a,b)
        m.d(n+1,net('OFFSET'),net('DIODE'));m.d(n+2,net('DIODE'),net('OFFSET'))
        m.op('U1',2*i-1,net('TOP_P'),net('TOP_N'),net('TOP'),'TL074')
        m.op('U1',2*i,net('BOTTOM_P'),net('BOTTOM_N'),net('BOTTOM'),'TL074')
        m.op('U2',i,'GND',net('SUM'),net('MIX'))
        # Back-to-back cathodes, as the source drawing's 5V1 limiter pair.
        m.d(n+3,net('CLIP'),net('ZENER_K'),'ZMM5V1')
        m.d(n+4,'GND',net('ZENER_K'),'ZMM5V1')
        x=5 if i==1 else 14.9
        m.jack(f'J{i*10}',net('IN'),x,82.7,f'IN {i}',normal=None if i==1 else 'IN2_NORMAL')
        m.jack(f'J{i*10+1}',net('CV'),x,96.7,f'CV {i}',normal=None if i==1 else 'CV2_NORMAL')
        m.jack(f'J{i*10+2}',net('OUT'),x,110.7,f'OUT {i}',output=True)
    m.r(301,'1k','RAZ1_CLIP','IN2_NORMAL','Normal connections')
    m.r(302,'1k','RAZ1_CV','CV2_NORMAL','Normal connections')
    m.notes=['Two Razor stages; OUT 1 -> IN 2 and CV 1 -> CV 2 normals.',
      '5V1 MiniMELF zeners; LL4148 diodes are separate parts.',
      'All source signal resistor values and quantities preserved.',
      'Four local 100n IC rail bypass capacitors added.',
      'Unshrouded power header: check -12V stripe orientation.']
    m.finish();compact_power(m,13.5);standardize_first7(m);return m

def valmorification():
    m=Circuit('valmorification','VALMORIFICATION',4,19.9)
    m.group='Rate and slope controls';m.centres[m.group]=[9.95,42]
    m.pot('RV1','B100k','-12V','FREQ_W','+12V',9.95,25.4,'FREQ')
    m.pot('RV2','B100k','GND','FREQ_CVW','FREQ_CV',9.95,39.5,'FREQ CV')
    m.pot('RV3','B100k','GND','RISE_W','RISE_CV',9.95,53.6,'RISE')
    m.pot('RV4','B100k','GND','FALL_W','FALL_CV',9.95,67.7,'FALL')
    # 100k normal-bias resistors follow the source PCB and BOM; the old
    # schematic shows 10k here. The other ten-kilohm resistor is R12.
    for row in [(1,'100k','+12V','RISE_NORMAL'),(2,'100k','+12V','FALL_NORMAL'),
      (3,'100k','RISE_W','RISE_B'),(4,'3k3','RISE_B','GND'),
      (5,'100k','FALL_W','FALL_B'),(6,'3k3','FALL_B','GND'),
      (7,'100k','FREQ_W','RATE_B'),(8,'100k','FREQ_CVW','RATE_B'),(9,'1k8','RATE_B','GND')]:m.r(*row)
    m.jack('J10','GATE',5,82.8,'GATE',normal='CYCLE')
    m.jack('J11','FREQ_CV',14.9,82.8,'FREQ')
    m.jack('J12','RISE_CV',5,96.8,'RISE',normal='RISE_NORMAL')
    m.jack('J13','FALL_CV',14.9,96.8,'FALL',normal='FALL_NORMAL')
    m.group='Slope core';m.centres[m.group]=[9.95,66]
    for row in [(10,'100k','GATE','GND'),(11,'100k','GATE','SERVO_N'),
      (12,'10k','SERVO','DRIVE'),(13,'10M','SERVO_N','COMPENSATION'),
      (14,'220k','ENV','SERVO_P')]:m.r(*row)
    m.c(1,'22p C0G','COMPENSATION','SERVO')
    m.op('U1',1,'SERVO_P','SERVO_N','SERVO','TL074')
    # Follow the labelled PCB on source page 5 and current-steering function;
    # the hollow arrowheads on page 4 led to the reversed A0 interpretation.
    # Q2/Q4 sink current during rise; Q1/Q3 source current during fall.
    # All emitters join DRIVE; Q1/Q2 shunt to GND, Q3/Q4 feed INT_SUM.
    m.bjt(1,True,'RATE_B','DRIVE','GND')
    m.bjt(2,False,'RISE_B','DRIVE','GND')
    m.bjt(3,True,'FALL_B','DRIVE','INT_SUM')
    m.bjt(4,False,'RATE_B','DRIVE','INT_SUM')
    m.op('U1',2,'GND','INT_SUM','ENV','TL074');m.c(2,'22n C0G','INT_SUM','ENV')
    m.group='Cycle and outputs';m.centres[m.group]=[9.95,96]
    for row in [(15,'100k','ENV','THRESHOLD'),(16,'100k','THRESHOLD','GND'),
      (17,'100k','HYSTERESIS','GND'),(18,'220k','SCHMITT','HYSTERESIS'),
      (19,'1k','SCHMITT','CYCLE'),(20,'100k','ENV','INV_SUM'),
      (21,'100k','INV_SUM','INV'),(22,'1k','ENV','OUT'),(23,'1k','INV','INV_OUT'),
      (24,'3k3','ENV','LED')]:m.r(*row)
    m.op('U1',3,'HYSTERESIS','THRESHOLD','SCHMITT','TL074')
    m.op('U1',4,'GND','INV_SUM','INV','TL074')
    m.jack('J14','OUT',5,110.8,'OUT',output=True)
    m.jack('J15','INV_OUT',14.9,110.8,'INV',output=True)
    m.led('D1','LED',3.5,18.0,bipolar=False)
    m.add('D','D2','1N4148W',{'1':'LED','2':'GND'},
          fp='Diode_SMD:D_SOD-123',
          description='Antiparallel protection for D1; limits reverse LED voltage during negative ENV swings.')
    m.notes=['Unpatched GATE cycles; external gate or slew signal breaks normal.',
      'Rise/fall jacks switch respective pots to CV attenuation.',
      'R1/R2 = 100k per source PCB/BOM (old schematic: 10k).',
      '22n integrator / 22p compensation / 3k3 LED resistor; D2 protects the indicator against reverse voltage.',
      'Two 100n bypass capacitors added; unshrouded power header.']
    m.finish();compact_power(m,13.0);standardize_first7(m);return m

BUILDERS={'hypster':hypster,'triple-sloth':sloth,'lets-splosh':splosh,'choral-generator':choral,'razors':razors,'valmorification':valmorification}

if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or BUILDERS:
        BUILDERS[name]().write()
