"""NLC rhythm collection; explicit source pin maps, not an MCU replacement.

Source PDFs live in each module's reference directory. The source mapping and
deliberate changes are documented in the corresponding circuit-review.md.
"""
from model import Circuit

SO14='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
SO16='Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'
NS16='Package_SO:SOIC-16W_5.3x10.2mm_P1.27mm'
# Header body 0.65 mm inside the board top and clear of the parts below it.
HEADER_Y=14.4

GATE_PINS={1:(1,2,3),2:(5,6,4),3:(8,9,10),4:(12,13,11)}

def logic(m,ref,part,pins,unit=1,group=None):
    ieee=part in ('40193','4555','4024')
    lib=('4xxx_IEEE:' if ieee else '4xxx:')+part
    package=NS16 if part in ('40193','4555') else SO16 if part in ('4029','4052') else SO14
    mpn='CD'+part+('BNSR' if part in ('40193','4555') else 'BM96')
    if m.slug=='beat-freqs' and part in ('40193','4555'):
        # Same TI die/pinout, smaller package to clear the front jack leads
        # in our single-board 8 HP arrangement.
        package='Package_SO:TSSOP-16_4.4x5mm_P0.65mm' if part=='40193' else SO16
        mpn='CD40193BPWR' if part=='40193' else 'CD4555BM96'
    if m.slug=='divide-and-conquer' and part=='4070':
        package='Package_SO:TSSOP-14_4.4x5mm_P0.65mm';mpn='CD4070BPWR'
    m.add('LOGIC',ref,mpn,pins,group,unit,lib=lib,fp=package,
          description='TI '+mpn+'; 4000B CMOS on protected +12V. Do not substitute 74HC logic.')
    m.parts[ref]['ground_pin']='8' if part in ('40193','4555','4029','4052') else '7'
    m.parts[ref]['supply_pins']={'+12V':'16' if part in ('40193','4555','4029','4052') else '14'}

def gate(m,ref,part,unit,a,b,out):
    logic(m,ref,part,dict(zip(GATE_PINS[unit],(a,b,out))),unit)

def ff(m,ref,unit,clock,data,q,nq):
    ps=(3,5,1,2,4,6) if unit==1 else (11,9,13,12,10,8)
    logic(m,ref,'4013',dict(zip(ps,(clock,data,q,nq,'GND','GND'))),unit)

def logic_power(m,ref,part):
    unit=3 if part=='4013' else 5
    logic(m,ref,part,{7:'GND',14:'+12V'},unit,'Power')

def output_ratings(m):
    """Specify assembly ratings separately from electrical resistor values."""
    output_nets={m.parts[c['ref']]['pins']['T'] for c in m.controls
                 if c['kind']=='jack' and c.get('output')}
    for part in m.parts.values():
        nets=set(part['pins'].values())
        if part['kind']=='R' and part['value']=='1k' and 'GND' not in nets and nets & output_nets:
            part['power_rating_w']=.5
            part['manufacturer_part_number']='CRCW08051K00FKEAHP'
    return m

def buffer(m,n,net,x,y,label,value='1k',led=None,led_value='10k'):
    """NLC NPN emitter follower, divided gate output, optional separate LED."""
    e=f'G{n}_EMIT';out=f'G{n}_OUT'
    m.bjt(n,False,net,e,'+12V')
    m.r(100+3*n,value,e,out);m.r(101+3*n,value,out,'GND')
    m.jack('J'+str(100+n),out,x,y,label,output=True)
    if m.slug in ('beat-freqs','divide-and-conquer'):
        m.controls[-1].update(x=7.6 if x<20 else 32.7,label_dx=-5.7 if x<20 else 5.7,label_dy=.7,
                             label_width=min(1.8,len(label)*.9),label_size=1.8,outline_radius=4.5,
                             rotation=90 if x<20 else 270)
    if m.slug=='beat-freqs':
        m.controls[-1].update(label_width=2.2,label_size=2.1,label_gap=.2)
    if m.slug=='divide-and-conquer':
        # Up to three digits need 2.6 mm with a real gap, more than the outer
        # margin offers: use the strip between jack outline and LED ring.
        wide=len(label)>1
        m.controls[-1].update(label_dx=6.175 if x<20 else -6.175,label_size=1.9,label_gap=.2 if wide else 0,
                             label_width=(2.2 if '.' in label else 2.35 if len(label)==3 else 1.733) if wide else .95)
    if led:
        m.r(102+3*n,led_value,e,f'G{n}_LED')
        m.led('D'+str(100+n),f'G{n}_LED',*led,bipolar=False)

def beat_freqs():
    m=Circuit('beat-freqs','BEAT FREQS',8,40.3)
    m.power_connector={'x':20.15,'y':HEADER_Y,'rotation':90}
    m.group='Input comparators';m.centres[m.group]=[20,107]
    m.r(1,'100k','+12V','REF');m.r(2,'10k','REF','GND')
    for i,x in ((1,7.6),(2,32.7)):
        m.jack('J'+str(10+i),f'IN{i}',x,113,'IN '+str(i))
        m.controls[-1]['rotation']=90 if x<20 else 270
        m.controls[-1].update(label='IN'+str(i),label_dx=8.2 if x<20 else -8.2,label_dy=.7,label_width=3.0,label_size=1.8)
        m.r(2+i*4,'10k',f'IN{i}',f'IN{i}_P')
        m.r(3+i*4,'100k',f'IN{i}_P','GND')
        m.r(4+i*4,'2M2',f'AMP{i}',f'IN{i}_P')
        m.op('U1',i,f'IN{i}_P','REF',f'AMP{i}')
        m.d(i,f'AMP{i}',f'CLK{i}');m.r(5+i*4,'100k',f'CLK{i}','GND')
    m.group='Edge pulses and up-down counter';m.centres[m.group]=[20,87]
    for i,u,v in ((1,1,2),(2,3,4)):
        gate(m,'U2','4070',u,'+12V' if i==1 else f'CLK{i}',f'CLK{i}' if i==1 else '+12V',f'INV{i}')
        m.r(20+i,'220',f'INV{i}',f'DELAY{i}');m.c(i,'220p C0G',f'DELAY{i}','GND')
        gate(m,'U2','4070',v,f'DELAY{i}' if i==1 else f'CLK{i}',f'CLK{i}' if i==1 else f'DELAY{i}',f'COUNT{i}')
    logic_power(m,'U2','4070')
    # Unused preset data inputs are tied low, rather than left floating as in
    # the abbreviated source drawing; /LOAD remains high, MR remains low.
    logic(m,'U3','40193',{1:'GND',2:'BIT1',3:'BIT0',4:'COUNT2',5:'COUNT1',
        6:'BIT2',7:'BIT3',8:'GND',9:'GND',10:'GND',11:'+12V',12:None,
        13:None,14:'GND',15:'GND',16:'+12V'})
    m.group='Four decoder banks';m.centres[m.group]=[20,57]
    for ref,unit,enable,a,b,bank in [('U4',1,0,1,2,0),('U4',2,1,2,3,1),
                                    ('U5',1,2,3,0,2),('U5',2,3,0,1,3)]:
        inp=(1,2,3) if unit==1 else (15,14,13)
        outs=(4,5,6,7) if unit==1 else (12,11,10,9)
        pins={8:'GND',16:'+12V',**dict(zip(inp,(f'BIT{enable}',f'BIT{a}',f'BIT{b}')))}
        pins.update({p:f'BANK{bank+1}_{j}' for j,p in enumerate(outs)})
        logic(m,ref,'4555',pins,unit)
    for bank in range(4):
        m.group=f'Bank {bank+1} outputs';m.centres[m.group]=[20,29+22*bank]
        # A clockwise diamond corresponds to Q0,Q1,Q2,Q3. Jack legends use
        # the same A1...D4 identifiers, avoiding an implied spatial pin order.
        ledxy=[(20.15,24+22*bank),(22.6,29.5+22*bank),
               (20.15,35+22*bank),(17.7,29.5+22*bank)]
        for j in range(4):
            buffer(m,bank*4+j+1,f'BANK{bank+1}_{j}',8 if j<2 else 32.3,
                   24+22*bank+11*(j%2),chr(65+bank)+str(j+1),
                   value='2k2',led=ledxy[j],led_value='2k2')
    m.notes=['October 2022 BEAT FREQS, not the older Beat Freq circuit.',
      'CD40193BPWR TSSOP-16; CD4555BM96 narrow SOIC-16.',
      '220pF C0G pulse capacitors; 2k2 gate dividers and LED resistors.',
      'Series SS14 protection on both rails; local bypass at each supply pin.',
      'Power-on counter state and closely coincident inputs remain hardware tests.']
    m.finish();return output_ratings(m)

def divide_conquer():
    m=Circuit('divide-and-conquer','DIVIDE & CONQUER',8,40.3)
    m.power_connector={'x':20.15,'y':HEADER_Y,'rotation':90}
    # Nine rows per column: the complete binary chain on the left; three
    # normalled odd-divider groups on the right, with every ratio printed.
    m.group='Clock comparators';m.centres[m.group]=[20,35]
    for k in (1,2):
        m.r(k*10,'100k','+12V',f'REF{k}');m.r(k*10+1,'10k',f'REF{k}','GND')
    for i,(net,x,y,label) in enumerate([('IN2',8,24,'IN'),('IN3',32.3,24,'IN'),
                                        ('IN5',32.3,57,'IN'),('IN7',32.3,90,'IN')]):
        normal='IN2' if i else None
        m.jack('J'+str(10+i),net,x,y,label,normal=normal)
        m.controls[-1]['x']=7.6 if x<20 else 32.7
        m.controls[-1]['rotation']=90 if x<20 else 270
        if y>24:m.controls[-1].update(label_dx=-8.2,label_dy=.7,label_width=2.4,label_size=1.8)
        n=30+i*3;ref=f'REF{1+i//2}';sense=net+'_S';amp=net+'_AMP';clock=net+'_CLK'
        m.r(n,'10k',net,sense);m.r(n+1,'100k',sense,'GND')
        m.op('U'+str(1+i//2),i%2+1,ref if i==0 else sense,sense if i==0 else ref,amp)
        m.d(i+1,amp,clock);m.r(n+2,'100k',clock,'GND')
    m.group='Binary divider';m.centres[m.group]=[16,30]
    logic(m,'U3','4024',{1:'IN2_CLK',2:'GND',3:'DIV128',4:'DIV64',5:'DIV32',6:'DIV16',
                         7:'GND',9:'DIV8',11:'DIV4',12:'DIV2',14:'+12V'})
    ff(m,'U4',1,'DIV128','N256','DIV256','N256')
    ff(m,'U4',2,'GND','GND',None,None)
    m.group='Divide by three';m.centres[m.group]=[22,47]
    gate(m,'U9','4070',4,'DIV3','IN3_CLK','CLK3_XOR')
    ff(m,'U5',1,'CLK3_XOR','DIV1_5','THREE_A','DIV1_5')
    ff(m,'U5',2,'THREE_A','THREE_N','DIV3','THREE_N')
    m.group='Divide by five';m.centres[m.group]=[20,68]
    gate(m,'U9','4070',1,'DIV5','IN5_CLK','CLK5_XOR_A')
    gate(m,'U9','4070',2,'DIV5','FIVE_A','CLK5_XOR_C')
    ff(m,'U6',1,'CLK5_XOR_A','FIVE_NA','FIVE_A','FIVE_NA')
    ff(m,'U6',2,'DIV2_5','FIVE_NB','DIV5','FIVE_NB')
    ff(m,'U7',1,'CLK5_XOR_C','FIVE_NC','DIV2_5','FIVE_NC')
    m.group='Divide by seven';m.centres[m.group]=[20,94]
    gate(m,'U9','4070',3,'DIV7','IN7_CLK','CLK7_XOR')
    ff(m,'U7',2,'CLK7_XOR','SEVEN_NA','SEVEN_A','SEVEN_NA')
    ff(m,'U8',1,'SEVEN_C','SEVEN_NB','DIV7','SEVEN_NB')
    ff(m,'U8',2,'SEVEN_A','DIV3_5','SEVEN_C','DIV3_5')
    for ref in ('U4','U5','U6','U7','U8'):logic_power(m,ref,'4013')
    logic_power(m,'U9','4070')
    for i,v in enumerate((2,4,8,16,32,64,128,256),1):
        m.group='Binary outputs';m.centres[m.group]=[12,68]
        y=24+11*i
        buffer(m,i,'DIV'+str(v),8,y,str(v),led=(17.7,y) if v in (2,4,16,32,128) else None)
    m.group='Odd outputs';m.centres[m.group]=[29,83]
    for i,(net,label,y) in enumerate([('DIV1_5','/1.5',35),('DIV3','/3',46),
      ('DIV2_5','/2.5',68),('DIV5','/5',79),('DIV3_5','/3.5',101),('DIV7','/7',112)],9):
        buffer(m,i,net,32.3,y,label.lstrip('/'),led=(22.6,y) if '.' in label else None)
    m.notes=['NLC version 4 BOM; source drawing dated 24 August 2017.',
      'Two TL072 and 1k gate-divider pairs follow the BOM and PCB.',
      'Binary clock comparator inverts; odd clock comparators do not.',
      'IN normals from the first input to all three odd sections.',
      'Unused CD4013 inputs held low; all local logic supply returns stitched.']
    m.finish();return output_ratings(m)

def bindubba():
    m=Circuit('bindubba','BINDUBBA',28,142.0)
    m.power_connector={'x':114,'y':HEADER_Y,'rotation':90}
    # Six comparators replace the obsolete mixed TL074/TL072 annotation in
    # the drawing with three duals, agreeing with the six-TL072 source BOM.
    # NLC front template: 22 mm knob grid, paired X/Y inputs below,
    # two columns of gates and a separate slew/CV strip at the right.
    # Horizontal jack bodies retain the source centres while keeping the
    # solder tails inside our 110 mm electronics outline.
    m.group='Clock jump direction inputs';m.centres[m.group]=[40,101]
    for axis,base in [('X',0),('Y',1)]:
        m.r(1+base*2,'100k','+12V',axis+'_REF')
        m.r(2+base*2,'10k',axis+'_REF','GND')
        for j,fn in enumerate(('CLOCK','JUMP','DIR')):
            i=base*3+j;net=axis+'_'+fn;n=10+i*3
            m.jack('J'+str(10+i),net,8.4+22*j,102.25+10*base,axis+' '+fn)
            m.controls[-1].update(rotation=90,label_size=1.8,label_width=len(axis+' '+fn)*.8)
            m.r(n,'10k',net,net+'_S');m.r(n+1,'100k',net+'_S','GND')
            m.op('U'+str(1+i//2),i%2+1,axis+'_REF' if fn=='DIR' else net+'_S',
                 net+'_S' if fn=='DIR' else axis+'_REF',net+'_AMP')
            m.d(i+1,net+'_AMP',net+'_LOGIC');m.r(n+2,'100k',net+'_LOGIC','GND')
    m.group='Cross-coupled counters';m.centres[m.group]=[48,92]
    # Source U3 = horizontal X, U6 = vertical Y. Retain the source's
    # asymmetric preset feedback exactly: Y swaps its upper two bits.
    for axis,ref,other,low in [('X','U10','Y',(2,3)),('Y','U11','X',(3,2))]:
        logic(m,ref,'4029',{1:axis+'_JUMP_LOGIC',2:axis+'3',3:other+'1',
          4:axis+str(low[0]),5:'GND',6:axis+'0',7:None,8:'GND',9:'+12V',
          10:axis+'_DIR_LOGIC',11:axis+'1',12:axis+str(low[1]),13:other+'0',
          14:axis+'2',15:axis+'_CLOCK_LOGIC',16:'+12V'})
    m.group='Row drive and column selection';m.centres[m.group]=[41,57]
    xp=(12,14,15,11);yp=(1,5,2,4)
    # Source U4 selects a column of summed pot wipers; source U5 powers
    # one row of pots. Its second mux half supplies the independent gate row.
    for axis,ref in [('X','U12'),('Y','U13')]:
        pins={6:'GND',7:'GND',8:'GND',9:axis+'1',10:axis+'0',16:'+12V',
              3:'+12V',13:'CV_SUM' if axis=='X' else '+12V'}
        pins.update({pin:(f'COL_SUM{i}' if axis=='X' else f'ROW_DRIVE{i}') for i,pin in enumerate(xp)})
        pins.update({pin:(f'COL_GATE{i}' if axis=='X' else f'ROW_GATE{i}') for i,pin in enumerate(yp)})
        logic(m,ref,'4052',pins)
    for i in range(4):
        m.r(80+i,'100k',f'COL_GATE{i}','GND');m.r(84+i,'100k',f'ROW_GATE{i}','GND')
    for row in range(4):
        m.group=f'Step row {row+1}';m.centres[m.group]=[42,18.55+22*row]
        for col in range(4):
            # The selected Alpha bracket lands need a 0.95 mm inward shift
            # of the left matrix; all 22 mm pitches remain the NLC spacing.
            n=4*row+col+1;x=8.4+22*col;y=18.55+22*row
            m.pot('RV'+str(n),'B100k','GND',f'STEP{n}_W',f'ROW_DRIVE{row}',x,y,str(n))
            m.controls[-1].update(label_dx=11,label_dy=-5.6,label_width=len(str(n))*1.35,label_gap=.2 if n>9 else 0)
            m.r(50+n,'100k',f'STEP{n}_W',f'COL_SUM{col}')
            gate(m,'U'+str(14+row),'4081',col+1,f'ROW_GATE{row}',f'COL_GATE{col}',f'STEP{n}_G')
            buffer(m,n,f'STEP{n}_G',97 if n<=8 else 115,25+12*((n-1)%8),str(n),led=(x+11,y))
            for c in m.controls:
                if c['ref']=='J'+str(100+n):c.update(label_dx=7,label_dy=.7,label_width=len(str(n))*1.2,label_size=2,label_gap=.2 if n>9 else 0,outline_radius=4.5,rotation=90)
    for ref in ('U14','U15','U16','U17'):logic_power(m,ref,'4081')
    m.group='CV sum and outputs';m.centres[m.group]=[55,107]
    m.op('U4',1,'GND','CV_SUM','CV_INV');m.r(90,'100k','CV_INV','CV_SUM')
    m.op('U4',2,'GND','CV_REINV','CV_POS');m.r(91,'100k','CV_INV','CV_REINV');m.r(92,'100k','CV_POS','CV_REINV')
    for n,raw,net,x,y,label in [(1,'CV_INV','INV_OUT',133,109,'INV'),
                               (2,'CV_POS','CV_OUT1',133,85,'CV 1'),(3,'CV_POS','CV_OUT2',133,97,'CV 2')]:
        m.r(300+n,'1k',raw,net);m.jack('J'+str(20+n),net,x,y,label,output=True)
        m.controls[-1].update(rotation=90,label_size=1.8)
    for i in (1,2):
        m.group=f'Vactrol slew {i}';m.centres[m.group]=[125,30+30*(i-1)]
        n=310+10*i;s=f'SLEW{i}'
        m.op('U5',i,'CV_POS',s+'_DRIVE',s+'_DRIVE')
        m.r(n,'1k',s+'_DRIVE',s+'_RIN')
        m.add('VACTROL','OC'+str(i),'NSL-32',{1:'+12V',2:s+'_C',3:s+'_RIN',4:s+'_CAP'},
              lib='Isolator:NSL-32',fp='OptoDevice:Luna_NSL-32',
              description='Luna NSL-32: 1 LED anode, 2 cathode, 3/4 LDR; verify lead forming and off resistance.')
        m.c(i,'470n',s+'_CAP','GND')
        m.op('U6',i,s+'_CAP',s+'_BUF',s+'_BUF')
        m.r(n+1,'1k',s+'_BUF',s+'_OUT')
        m.jack('J'+str(23+i),s+'_OUT',133,33+30*(i-1),'SLEW '+str(i),output=True)
        m.controls[-1].update(rotation=90,label_size=1.8)
        m.pot('RV'+str(16+i),'B100k','+12V',s+'_W',s+'_LOW',133,18.55+30*(i-1),'SLEW '+str(i))
        m.d(6+i,s+'_LOW','GND')
        m.r(n+2,'47k',s+'_W',s+'_B');m.r(n+3,'22k',s+'_CV',s+'_B')
        m.r(n+4,'4k7',s+'_B','GND');m.r(n+5,'4k7',s+'_E','GND')
        m.bjt(16+i,False,s+'_B',s+'_E',s+'_C')
        # As on NLC's PCB: a grounded switch contact would load the base through 22k
        # and cut the unpatched LED current, so the fastest slew would be slower.
        m.jack('J'+str(30+i),s+'_CV',74.4,102.25+10*(i-1),'S'+str(i)+' CV',open_switch=True)
        m.controls[-1].update(rotation=90,label_size=1.8)
    m.notes=['28 HP Eurorack Bindubba, using the current linked build guide.',
      '4x4 controls, 16 gates; horizontal/vertical clock, jump and direction.',
      'NLC control layout: 22 mm knob grid, 12 mm gate pitch; 110 mm electronics height.',
      'Left control matrix shifted 0.95 mm inward for Alpha bracket-pad edge clearance.',
      'Six TL072 duals; schematic preset feedback retained, including Y bit swap.',
      'NSL-32 vactrol footprints; start with 470n and select after bench tests.',
      'SLEW clockwise increases slew; positive CV reduces slew.',
      'Own PCB/panel pair: not a drop-in panel for any NLC board revision.']
    m.finish();return output_ratings(m)

BUILDERS={'beat-freqs':beat_freqs,'bindubba':bindubba,'divide-and-conquer':divide_conquer}

if __name__=='__main__':
    import sys
    for slug in sys.argv[1:]:BUILDERS[slug]().write()
