"""Generate the BAMBAM A0 bench schematics. Regeneration replaces both CAD trees.
The editable schematics include their own symbol cache. Use verify.py afterwards.
"""
from pathlib import Path
import csv, json, sys
from bambam_paths import HERE, ROOT, project
TOOLS = ROOT / 'mixers/shared/tools'
sys.path.insert(0, str(TOOLS))
import schematic as s
from schematic import Board, Page, DB, G, M, V, pin, reg, rect, poly, circ
from generate_kicad import jack, note

# Reuse the Doseur canvas and symbols, with a local library and project identity.
s.K = 'BB0'
s.KEEP_0603 += ('2n C0G','10n C0G')
s.footprints = lambda _: None
DB['Pot']['foot']='Panel:Alpha_T18_single'
DB['Jack']['foot']='Panel:PJ301M12'
DB['Probe']['foot']='TestPoint:TestPoint_Pad_D1.5mm'
s.passive('Si','D',s.diode,'Diode_SMD:D_SOD-123',nums=(2,1))
s.passive('Rev','D',lambda t:s.diode(lambda x,y:t(-x,y)),'Diode_SMD:D_SOD-123',nums=(1,2))
reg('Key','SW',[(poly((-3,0),(2,-2))+circ(-3,0,.4)+circ(3,0,.4),
    [pin(1,'~',-6,0,leng=3),pin(2,'~',6,0,180,leng=3)])],
    'Button_Switch_THT:SW_PUSH_6mm_H13mm',True,False,(0,-5.7),(0,-3.8))
reg('Encoder','EN',[(rect(-6,-7,6,7),[pin('A','A',-9,-5,leng=3),pin('C','C',-9,0,leng=3),
    pin('B','B',-9,5,leng=3),pin('S1','PUSH',9,-5,180,leng=3),
    pin('S2','COM',9,0,180,leng=3),pin('MP','CASE',9,5,180,leng=3)])],
    'Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm',False,True,(0,-10.5),(0,-8.7))
OP='OPA1679'
D='1N4148W'
UI='@UI_3V3'
C1206='Capacitor_SMD:C_1206_3216Metric'
R1206='Resistor_SMD:R_1206_3216Metric'
log=[]
def write(name,rows):
    with (HERE/name).open('w',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)
def page(b,name,title,legend):
    return Page(b,name,title,legend)
def board(name,title,legend):
    s.COMMON=1 if name=='Core' else 5
    s.DISPLAY[name]='BAMBAM   /   '+name.upper()
    s.REVISIONS[name]='A0.1'
    b=Board(name,title,legend)
    b.small_passives=True
    return b
def header(p,x,y,name,nets,idc=False):
    """Connector columns are pin 1,3,... on left and 2,4,... on right."""
    n=len(nets)//2
    assert len(nets)==2*n
    typ=('Link' if idc else 'Header')+str(n)
    if typ not in DB:
        a=2*(n-1)
        pins=[pin(j+1,'~',6 if j%2 else -6,j//2*4-a,180 if j%2 else 0,leng=3) for j in range(2*n)]
        fp=f'Connector_IDC:IDC-Header_2x{n:02d}_P2.54mm_Vertical' if idc else f'Connector_PinHeader_2.54mm:PinHeader_2x{n:02d}_P2.54mm_Vertical'
        reg(typ,'J',[(rect(-3,-a-2,3,a+2),pins)],fp,False,False,(0,-a-6),(0,-a-4))
    ref=p.obj(typ,x,y,name)
    for i,net in enumerate(nets):
        (p.right if i%2 else p.left)(x+(6 if i%2 else -6),y-2*(n-1)+4*(i//2),net,2)
        log.append([p.b.name,ref,name,i+1,net[1:] if net else 'NC'])
    return ref
def shield(p,x,y,name,nets,idc=False):
    return header(p,x,y,name,[t for net in nets for t in (net,G)],idc)
def between(p,x,y,a,b,r='10k',**kw):
    p.R(x,y,r,**kw);p.left(x-4,y,a);p.right(x+4,y,b)
def cap(p,x,y,a,b,c='100n',**kw):
    p.C(x,y,c,**kw);p.left(x-4,y,a);p.right(x+4,y,b)
def pot(p,x,y,key,v,top,wiper,bottom=G):
    ref=p.obj('Pot',x,y,v)
    p.b.mechanic['POT_'+key]=ref
    p.left(x,y-6,top);p.left(x,y+6,bottom);p.right(x+7,y,wiper)
def inv(p,x,y,src,dst,rin='20k',rf='20k',cf='22p C0G'):
    p.invert(x,y,rin,rf,OP,cf)
    p.left(x-27,y-3,src);p.right(x+12,y,dst)
def summer(p,x,y,nets,dst,rf='10k',cf='22p C0G',plus=G):
    p.unit(OP,x,y);p.feedback(x,y,rf,cf)
    p.left(x-8,y+3,plus,2);p.right(x+12,y,dst)
    for i,(net,r) in enumerate(nets):
        yy=y-3+9*i
        p.R(x-26,yy,r);p.left(x-30,yy,net)
        p.wire((x-22,yy),(x-16,yy))
    p.wire((x-16,y-3),(x-13,y-3))
    if len(nets)>1:p.wire((x-16,y-3),(x-16,yy))
def diff(p,x,y,positive,negative,out,r='20k'):
    p.unit(OP,x,y);p.feedback(x,y,r,'10p C0G')
    p.R(x-23,y-3,r);p.wire((x-19,y-3),(x-13,y-3));p.left(x-27,y-3,negative)
    p.R(x-23,y+5,r);p.left(x-27,y+5,positive)
    p.wire((x-19,y+5),(x-12,y+5),(x-12,y+3),(x-8,y+3))
    p.shunt(x-12,y+5,'R',r,rp=(-6,-1),vp=(-6,1))
    p.wire((x-12,y+5),(x-4,y+5));p.shunt(x-4,y+5,'C','10p C0G')
    p.right(x+12,y,out)
def channel(p,x,y,src,cv,dst):
    # Shared 20k / 220R + 1n2 / 20k || 68p Doseur cell. The I/V stage inverts.
    vca(p,x,y,src,cv,dst,'20k','68p C0G')
def cvrc(p,x,y,name):
    between(p,x,y,'@D_'+name,'@'+name,'100R')
    cap(p,x,y+9,'@'+name,G,'10n')
def output(p,x,y,src,name,normal=None):
    p.R(x,y,'1k',fp=R1206);p.left(x-4,y,src)
    # The jack symbol faces right. Loop the isolated tip to its T pin.
    jack(p,x+35,y+4,name,name,'@TIP_'+name,normal)
    p.right(x+4,y,'@TIP_'+name)
def power(b):
    p=page(b,'Power','Protected Eurorack supply', 'Keyed 2 x 5. Pins 1 and 2 are -12 V. Keep both raw runs short. Fit both FETs. No power travels on the audio link.')
    header(p,38,61,'EURO 10',['@RAW_N']*2+[G]*6+['@RAW_P']*2,True)
    p.obj('Feed',34,92);p.left(34,92,G)
    for y,pol,fet,rail in [(49,'P','SI2307CDS',V),(102,'N','SI2304DDS',M)]:
        p.obj(fet,94,y);p.left(88,y,'@RAW_'+pol);p.left(94,y+5,G)
        p.wire((100,y),(118,y));p.label(106,y,'PROT_'+pol)
        p.obj('FB',122,y,'600R@100MHz')
        p.wire((126,y),(227,y));p.right(227,y,rail)
        p.obj('Feed',146,y)
        for x,t,v,fp in [(164,'CPV' if pol=='P' else 'CPVN','47u/25V Elec',None),
            (192,'CV','10u/25V','Capacitor_SMD:C_1210_3225Metric'),(219,'CV','100n',None)]:
            p.obj(t,x,y+10,v,fp=fp);p.wire((x,y),(x,y+6));p.left(x,y+14,G)
    note(p,16,136,'01   Before insertion','Mark the rear cable exit and pin 1. Measure the raw rail groups first.','3 = raw drain, 2 = protected source, 1 = gate at 0 V.','On the negative bulk capacitor pin 1 faces ground.')
    note(p,159,136,'02   Bench boundary','The controller supplies UI_3V3 and ground. Do not feed +12 V into control headers.','Power off all assemblies before patching the internal ribbon or bench harness.', 'Start muted. Confirm both rails and the DC command voltages before applying audio.')
    for j,key in enumerate([V,G,M]):
        x=45+j*61;p.obj('Probe',x,170,key[1:]);p.left(x-3,170,key)
def finish(b):
    # Terminate any spare amplifier section as a grounded voltage follower.
    spares=[a for a in b.packages if a['used']<len(DB[a['kind']]['units'])-1]
    if spares:
        p=page(b,'Spare','Unused amplifier sections','Grounded unity followers. No floating signal inputs.')
        for j,t in enumerate(spares):
            assert t['kind']==OP
            for i in range(4-t['used']):p.follow(51+75*i,63+45*j,src=G)
    for i,t in enumerate(b.packages):
        if i%20==0:p=page(b,'Bypass'+str(i//20+1),'Local rail bypass   /   '+str(i//20+1),'Fit both ceramics at the corresponding supply pins. SSI2164 pin 1 open selects class AB. Keep each supply loop short.')
        k=t['kind'];x=34+(i%4)*76;y=47+(i%20//4)*33
        assert t['used']==len(DB[k]['units'])-1
        p.obj(k,x,y,ref=t['ref'],u=t['used']+1)
        p.left(x-7,y-3,V);p.left(x-7,y+3,G if k=='LM2903B' else M)
        if k=='SSI2164':p.right(x+7,y-3,G,2);p.nc(x+7,y+3)
        for j,net in enumerate([V] if k=='LM2903B' else [V,M]):
            X=x+21+16*j
            p.C(X,y,'100n',True,rp=(2,-1),vp=(2,1))
            p.wire((X,y-4),(X,y-7));p.label(X,y-7,net)
            p.wire((X,y+4),(X,y+7));p.label(X,y+7,G)
    for i,p in enumerate(b.pages[1:]):
        b.root.sheet(p,15+153*(i%2),36+16*(i//2),144)
    assert len(b.pages)<=21
    assert len(b.mechanic)==(58 if b.name=='Core' else 34)
    b.root.txt(15,199,'A0.1     /     BENCH DEVELOPMENT     /     External gain control required. No PCB release.',1.28,True)
    folder=project(b.name)
    folder.mkdir(parents=True, exist_ok=True)
    for t in b.pages:
        data=t.render([t]).replace('Doseur family','MODUL.ARCORE')
        (folder/(t.file+'.kicad_sch')).write_text(data)
    lib=sorted({k for t in b.pages for k in t.lib})
    (folder/'BB0.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(s.libitem(k) for k in lib)+')\n')
    (folder/'sym-lib-table').write_text('(sym_lib_table (version 7)\n(lib (name "BB0")(type "KiCad")(uri "${KIPRJMOD}/BB0.kicad_sym")(options "")(descr "BAMBAM bench")))\n')
    (folder/'fp-lib-table').write_text('(fp_lib_table (version 7)\n(lib (name "Panel")(type "KiCad")(uri "${KIPRJMOD}/../../../../../hardware/Panel.pretty")(options "")(descr "Shared panel parts")))\n')
    (folder/(b.name+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':b.name+'.kicad_pro','version':1},'schematic':{'annotate_start_num':0},'sheets':[[t.u,'Root'] if t.page==1 else [t.link,t.name] for t in b.pages]},indent=2))
    print(b.name,len(b.pages),'sheets,',len(b.parts),'parts')

# Panel wiring and controller boundary. P and K prefixes identify wipers and keys.
corepots=['A_FALL','A_LENGTH','A_POS','A_DRIVE','A_LEVEL','B_RISE','B_LENGTH','B_POS','B_DRIVE','B_LEVEL',
          'C_RING','C_NOISE','C_LENGTH','C_PREFOLD','C_DRIVE','C_LEVEL','WIDTH','FX_DET','M1','M2','M3','M4']
fxpots=['F_FOLD','F_MOTION','F_BIAS','F_FOCUS','F_DRIVE','G_PUSH','G_PEAK']
corekeys=['DRY_A','EDIT_A','DRY_B','EDIT_B','DRY_C','EDIT_C','SUB','HIT','VIEW','PLAY','TUNE','VOICE','SHAPE','SCAN','SIDE']
fxkeys=['F_A','F_B','F_C','G_A','G_B','G_C']
corecv=['VOCT','GAP','A_SWP','B_RISE','A_POS','B_POS','B_DET','C_RING','WIDTH']
fxcv=['FOLD','MOTION','FOCUS','PUSH','PEAK']
def controls(b,pots,keys,iscore):
    p=page(b,'Wipers','Panel   /   fixed controls and performance pots','Single B10k. Pin 3 clockwise, pin 1 counterclockwise. Use ADC inputs at the remote end. M1-M4 use pickup in firmware.' if iscore else 'B10k controls read by the Fracas command card. The eleven other Fracas pots carry audio and are drawn in the signal path.')
    for i,k in enumerate(pots):
        x=34+i%6*50;y=44+i//6*31
        pot(p,x,y,k,'B10k',UI,'@P_'+k)
        p.txt(x-13,y+11,k,1,True)
    p.txt(15,159,'Panel reference and wipers     /     scan relative to UI_3V3. Controller provides the reference.',1.2,True)
    signals=['@P_'+t for t in pots]
    for n in range(0,len(pots),12):shield(p,62+96*(n//12),189,'POTS '+str(1+n//12),signals[n:n+12])
    header(p,266,173,'UI REF',[UI,G,UI,G])
    cap(p,263,189,UI,G)
    p=page(b,'Keys','Panel   /   momentary switches and status LEDs','Active low. Provide 10k pull-ups on the controller. LED lines source from 3.3 V through local resistors. HIT is the manual trigger.')
    for i,k in enumerate(keys):
        x=35+(i%5)*60;y=43+34*(i//5)
        p.b.mechanic['SW_'+k]=p.obj('Key',x,y,k)
        p.left(x-6,y,G);p.right(x+6,y,'@K_'+k)
        p.R(x-2,y+12,'1k');p.left(x-6,y+12,'@L_'+k)
        p.obj('Lamp',x+11,y+12,'GREEN')
        p.wire((x+2,y+12),(x+7,y+12));p.right(x+15,y+12,G)
    for j,(pref,name) in enumerate([('K','KEYS'),('L','LEDS')]):
        shield(p,64+110*j,166,name,['@'+pref+'_'+k for k in keys])
    note(p,217,152,'Controller contract','One input and one LED driver per key.','Sample and debounce the switch contacts.','A0 uses a separate LED per key.','Test light guides and actuator height on a coupon.')
    if not iscore:return
    p=page(b,'Encoders','Panel   /   five relative push encoders','A and B are quadrature contacts. The switch is separate. All commons return to ground. Detent count and bushing stack need a coupon.')
    signals=[]
    for i in range(5):
        x=47+i%3*98;y=54+i//3*51;k='E'+str(i+1)
        p.b.mechanic[k]=p.obj('Encoder',x,y,'EC11E')
        a,bb,sw=['@'+k+'_'+t for t in ['A','B','PUSH']]
        signals.extend([a,bb,sw])
        for off,net in [(-5,a),(0,G),(5,bb)]:p.left(x-9,y+off,net)
        for off,net in [(-5,sw),(0,G),(5,G)]:p.right(x+9,y+off,net)
    shield(p,254,144,'ENCODERS',signals)
    note(p,22,148,'M1 through M4 have no push contacts or dedicated displays.',
         'Hold a silver encoder for 550 ms, release, then press 1 through 4. Press 5 to cancel.',
         'Read ten quadrature signals and five switches. Fit pull-ups at the controller.',
         'Read the four M wipers continuously and wait for pickup before writing a value.')
def inputs(b,names):
    p=page(b,'Inputs','Modulation   /   bipolar inputs','External ADC front end required. These outputs are bipolar. Never connect them directly to MCU pins. Jack normal returns to zero.')
    for i,name in enumerate(names):
        x=27+97*(i%3);y=54+37*(i//3)
        jack(p,x,y,name,name,'@IN_'+name,G)
        between(p,x+48,y-4,'@IN_'+name,'@CV_'+name,'1k')
        cap(p,x+48,y+7,'@CV_'+name,G,'1n C0G')
    shield(p,51,172,'BIPOLAR CV',['@CV_'+t for t in names])
    note(p,108,160,'Bipolar input card','Design range +/-10 V. The 1k and 1n pair is an RF filter.','A0 uses the input impedance of the external ADC front end.',
        'Calibrate gain and zero for V/OCT on Core. Allow settling between multiplexed channels.')
def logic(b):
    p=page(b,'Timing','Trigger and clock   /   Schmitt receivers','Open collectors pull up to the controller reference. Clock measures a quarter note. Trigger restarts all three envelopes.')
    for j,k in enumerate(['TRIG','CLOCK']):
        y=65+69*j
        jack(p,32,y+7,k,k,'@IN_'+k,G)
        x=161
        p.unit('LM2903B',x,y)
        p.R(x-38,y+3,'100k');p.left(x-42,y+3,'@IN_'+k)
        p.wire((x-34,y+3),(x-8,y+3))
        for dx,r,net in [(-30,'82k',V),(-16,'20k',G)]:p.shunt(x+dx,y+3,'R',r,net)
        p.R(x+4,y+22,'1M')
        p.wire((x-10,y+3),(x-10,y+22),(x,y+22))
        p.wire((x+8,y+22),(x+17,y+22),(x+17,y),(x+8,y))
        p.right(x+17,y,'@D_'+k)
        p.R(x+17,y-12,'10k',True);p.wire((x+17,y-8),(x+17,y));p.left(x+17,y-16,UI)
        p.left(x-8,y-3,'@THRESH')
    between(p,249,50,V,'@THRESH','88k7')
    between(p,249,62,'@THRESH',G,'20k');cap(p,249,74,'@THRESH',G)
    shield(p,256,117,'EDGES',['@D_TRIG','@D_CLOCK'])
    note(p,32,180,'Test at both rail limits','Threshold follows +12A. Check a slow ramp and both polarities up to 10 V. Keep the 3.3 V pull-up rail present during testing.')
def link(b,core):
    p=page(b,'Ribbon','Core to Fracas   /   interleaved grounds','Keyed 2 x 10 ribbon. Every even pin is a return. Pins 7 and 17 carry dedicated source references. Use separate protected power entries.')
    local=['@TX_'+k for k in 'ABC']+[G,'@TX_EA','@TX_EB','@RX_F','@RX_G','@FX_REF',None] if core else [
           '@RX_A','@RX_B','@RX_C','@CORE_REF','@RX_EA','@RX_EB','@TX_F','@TX_G',G,None]
    shield(p,42,66,'LINK 20',local,True)
    tx=[('TAP_'+k,k) for k in 'ABC']+[('ENV_A','EA'),('ENV_B','EB')] if core else [('F_RET','F'),('G_RET','G')]
    for j,(src,k) in enumerate(tx):between(p,105,47+12*j,'@'+src,'@TX_'+k,'100R')
    ref='@FX_REF' if core else '@CORE_REF'
    between(p,180,48,ref,G,'100R')
    for j,k in enumerate(['F','G'] if core else ['A','B','C','EA','EB']):
        x=58+(j%4)*75;y=138 if j<4 else 191
        diff(p,x,y,'@RX_'+k,ref,'@LINK_'+k)
    if core:
        note(p,182,116,'Unplugged fan-in','The 20k network gives each positive input a DC path.','The 100R resistor holds the common reference at zero.','Check one-end power loss before connecting two racks.')
        shield(p,60,182,'SWEEPS',['@ENV_A','@ENV_B'])
    else:
        shield(p,167,184,'SWEEP ADC',['@LINK_EA','@LINK_EB'])
    note(p,221,47,'Harness convention','1 / 3 / 5    A, B and C audio','7    Core reference','9 / 11    A and B sweep commands','13 / 15    Fold and Grind returns','17    Fracas reference','19    spare, open at both ends')

def resonators(b):
    p=page(b,'Strike','Analog source selection   /   two pings or two converter outputs',
        'Fit two vertical shunts per selector. Never bridge the columns. Change only with power off. C, CLEAN and SIDE use the voice card.')
    header(p,51,59,'HIT SEL',['@D_TRIG','@D_TRIG','@PING_A','@PING_B','@TIMER_A','@TIMER_B'])
    header(p,158,59,'SOURCE SEL',['@RING_A','@RING_B','@SRC_A','@SRC_B','@DAC_A','@DAC_B'])
    shield(p,263,59,'TIMERS',['@TIMER_A','@TIMER_B'])
    note(p,20,91,'Default    /    analog proof',
         'Bridge 1-3 and 2-4 on both selectors. Feed a 2 ms positive pulse to TRIG.',
         'The two resonators ring together. Use the envelope VCAs to shorten either voice.',
         'The panel Hit key is scanned separately. A0 has no automatic pulse shaper.',
         'A long gate excites both edges. It can overdrive the integrators.')
    note(p,169,91,'Controller    /    delayed bass',
         'HIT SEL     3-5 or 4-6 selects a 3.3 V timer pulse per layer.',
         'SOURCE SEL     3-5 or 4-6 selects a voice card DAC per layer.',
         'A uses odd pins. B uses even pins. Each selector has two columns.',
         'Never patch negative signals into the TIMERS header.')
    for j,k in enumerate('AB'):
        x=50+135*j
        between(p,x,141,'@PING_'+k,G,'1M')
        p.follow(x+46,138,src='@PING_'+k,dest='@EXC_'+k)
        between(p,x,168,'@SRC_'+k,G,'1M')
    p.txt(16,190,'Use four shorting links on the 2 x 3 headers. Do not fit a link across either output. Open inputs have a 1M hold to ground.')
    p=page(b,'Rings','Pulse-excited quadrature resonators   /   fixed bench pitches',
        'Three amplifiers per layer. Two inverting leaky integrators and one inverter. Q and phase depend on part tolerance. No pitch tracking on this source.')
    for i,(k,r,feed,leak) in enumerate([('A','100k','162k','2M2'),('B','324k','200k','10M')]):
        y=65+i*84
        p.heading(16,y-34,'A    /    Punch    159 Hz    22 ms' if i==0 else 'B    /    Bass    49.1 Hz    100 ms')
        summer(p,66,y,[('@EXC_'+k,feed),('@BACK_'+k,r)],'@QUAD_'+k,leak,'10n C0G')
        inv(p,163,y,'@QUAD_'+k,'@SINE_'+k,r,leak,'10n C0G')
        inv(p,260,y,'@SINE_'+k,'@BACK_'+k,'20k','20k','10p C0G')
        between(p,150,y+21,'@SINE_'+k,'@RING_'+k,'100R')
        p.obj('Probe',216,y+21,'RING_'+k);p.left(213,y+21,'@RING_'+k)
    note(p,17,192,'Measure before changing values',
         'Use matched 10 nF C0G pairs. Nominal frequency = 1 / (2 pi R C). Amplitude time constant = Rbleed C.',
         'Check the first peak before connecting Fracas. The resonator keeps its phase between hits. No reset or pitch sweep is implied.')


def core():
    b=board('Core','Core   /   front end and analog mix','A0.1     Pulse-excited A and B or external sources. Eight gain commands and two sweep references. See Strike for the source selectors.')
    power(b);controls(b,corepots,corekeys,True);inputs(b,corecv);logic(b);link(b,True)
    p=page(b,'VoicePort','Voice card   /   analog and control ports','Buffered bipolar stems, nominal 4 V peak. Positive gain commands attenuate. The controller and audio converters are external to this capture.')
    shield(p,39,58,'SOURCES',['@DAC_A','@DAC_B','@SRC_C','@SRC_CLEAN','@SRC_SIDE'])
    shield(p,131,58,'MONITOR',['@ADC_'+k for k in ['A','B','C','M','WET','SIDE']])
    commands=['ENV'+k for k in 'ABC']+['DRY'+k for k in 'ABC']+['CLEAN','WIDTH']
    shield(p,240,58,'GAIN CV',['@D_'+k for k in commands])
    for j,key in enumerate(commands):cvrc(p,44+j%4*77,94+30*(j//4),key)
    for j,(k,net) in enumerate(zip(['A','B','C','M','WET','SIDE'],['TAP_A','TAP_B','TAP_C','MID','WET_N','SIDE_N'])):
        between(p,55+j%3*98,158+14*(j//3),'@'+net,'@ADC_'+k,'1k')
    note(p,16,191,'Analog boundary','MONITOR needs attenuation, DC bias and anti-aliasing on the codec board. WET and SIDE taps are inverted. Keep audio absent until the CV card has booted.')
    p=page(b,'Stems','A / B / C   /   source buffers and envelope VCAs','Invert each centered source once before the inverting VCA. TAP outputs have positive polarity. Envelope and Level multiply in the command card.')
    for j,k in enumerate('ABC'):
        y=63+56*j
        p.heading(15,y-21,k+'     '+['PUNCH','BASS','TEXTURE'][j])
        inv(p,65,y,'@SRC_'+k,'@INV_'+k)
        channel(p,140,y,'@INV_'+k,'@ENV'+k,'@TAP_'+k)
        output(p,242,y,'@TAP_'+k,k+'_OUT')
    p=page(b,'Direct','Direct   /   dry sends, clean correction and Side','Send the clean-minus-processed correction only to Direct. Side must already be high-passed. No clipper follows the stereo matrix.')
    for i,k in enumerate('ABC'):
        channel(p,51,59+i*54,'@TAP_'+k,'@DRY'+k,'@DRY_'+k+'_N')
    channel(p,200,59,'@SRC_CLEAN','@CLEAN','@CLEAN_N')
    channel(p,200,113,'@SRC_SIDE','@WIDTH','@SIDE_N')
    note(p,165,161,'External command contract','SSI2164 pin 1 stays open. Use 0 V for unity and about +3.3 V for mute.',
         'The B dry switch must mute CLEAN as well as DRYB.','Width scales the isolated, band-limited difference signal only.')
    p=page(b,'Matrix','Stereo matrix   /   wet sum, center and difference','Design limit 4 V peak per stem at the mix inputs. 40k2 legs set a conservative center gain. Test with coincident peaks before changing gain.')
    summer(p,66,61,[('@LINK_F','10k'),('@LINK_G','10k')],'@WET_N')
    summer(p,176,61,[(n,'40k2') for n in ('@DRY_A_N','@DRY_B_N','@DRY_C_N','@CLEAN_N','@WET_N')],'@MID')
    inv(p,270,61,'@MID','@MID_N')
    inv(p,66,146,'@SIDE_N','@SIDE_P')
    for j,k in enumerate(['L','R']):
        summer(p,171+100*j,146,[('@MID_N','10k'),('@SIDE_'+('N' if not j else 'P'),'20k')],'@'+k+'_RAW')
    note(p,16,185,'Null test','L = MID + 0.5 x SIDE_P. R = MID - 0.5 x SIDE_P. Measure the two legs into equal loads, sum, then subtract MID. Check with external audio and Fracas muted.')
    p=page(b,'Outputs','L / Mono and R   /   switched analog average','With R empty the normal supplies the second half of a passive average. With a plug fitted, the L buffer follows L_RAW alone.')
    output(p,54,60,'@R_RAW','R','@R_NORM')
    p.R(153,60,'100k');p.left(149,60,'@R_NORM');p.wire((157,60),(175,60),(175,88))
    p.R(133,88,'1k');p.left(129,88,'@L_RAW');p.wire((137,88),(149,88))
    p.R(153,88,'100k');p.wire((157,88),(198,88))
    p.follow(206,85,dest='@L_BUF')
    output(p,252,85,'@L_BUF','L_M')
    note(p,18,123,'Check with actual switching jacks','Both branches are 101k including the R output resistor. Verify T to TN continuity at rest and isolation with a plug.',
         'L/M has its own unity buffer and series resistor. A mismatched leg leaks Side into the mono output.',
         'A0 uses 1206 output resistors. Protect all five outputs against a sustained short to ground.')
    for j,k in enumerate(['TAP_B','MID','WET_N','SIDE_N','L_BUF','R_RAW']):
        x=44+j%3*98;y=161+20*(j//3);p.obj('Probe',x,y,k);p.left(x-3,y,'@'+k)
    resonators(b)
    finish(b)
    return b

def return_bus(p,x,y,name,feedback):
    stage='@'+name
    # Fixed send pot -> gate VCA -> I/V. Both inversions cancel.
    for j,k in enumerate('ABC'):
        yy=y+j*53
        w='@W_'+name+k
        pot(p,x,yy,name+'_SEND_'+k,'A10k','@BUF_'+k,w)
        channel(p,x+62,yy,w,'@'+name+k,stage+'_'+k+'_N')
    summer(p,243,76,[(stage+'_'+k+'_N','20k') for k in 'ABC'],stage+'_SUM',feedback)
    note(p,181,125,'Controller law','Open gates must be ramped. Increase VC for less signal.',
        'Each independent pot stays in circuit when its route is muted.',
        'Fold gates also include common pre-drive attenuation.' if name=='F' else 'Push sets the gain after the resonant lift.')
def excess(p,x,y,src,t,dst):
    # The upper branch is the active feedback path. The lower diode
    # prevents the amplifier from railing on the blocked half-cycle.
    p.unit(OP,x,y)
    p.R(x-26,y-3,'20k');p.left(x-30,y-3,src)
    p.wire((x-22,y-3),(x-8,y-3))
    if t:
        p.R(x-26,y+7,'20k');p.left(x-30,y+7,t)
        p.wire((x-22,y+7),(x-16,y+7),(x-16,y-3))
    p.left(x-8,y+3,G,2)
    p.C(x,y-23,'10p C0G')
    p.wire((x-16,y-15),(x-16,y-23),(x-4,y-23))
    p.wire((x+4,y-23),(x+31,y-23),(x+31,y-15))
    p.R(x,y-15,'20k')
    p.wire((x-4,y-15),(x-16,y-15),(x-16,y-3))
    p.wire((x+4,y-15),(x+31,y-15),(x+31,y))
    p.obj('Rev',x+21,y,D)
    p.wire((x+8,y),(x+17,y));p.wire((x+25,y),(x+31,y));p.right(x+31,y,dst)
    p.obj('Rev',x,y+15,D,rp=(0,3),vp=(0,4.7))
    p.wire((x+12,y),(x+12,y+15),(x+4,y+15))
    p.wire((x-4,y+15),(x-16,y+15),(x-16,y-3))
def f_controls(b):
    p=page(b,'Actuation','Fracas   /   gain, tuning and four precision commands','External command card. Two low-impedance tuning outputs drive the matched integrator pairs. Leave the remaining two channels unconnected.')
    names=['FA','FB','FC','GA','GB','GC','F_DR','G_DR','F_HZ','G_HZ','NT1','NT2','NT3','BIAS']
    shield(p,44,74,'DAC 1-8',['@D_'+k for k in names[:8]])
    shield(p,44,138,'DAC 9-16',['@D_'+k for k in names[8:]]+[None,None])
    for j,n in enumerate(names):
        x=108+75*(j%3);y=44+29*(j//3)
        cvrc(p,x,y,n)
    note(p,16,184,'Threshold commands in volts. Always apply all four together.',
         'NT1 = -0.30 - 0.096 m      /      NT2 = -0.90 + 0.180 m      /      NT3 = -1.50 - 0.210 m      /      BIAS = +/-0.150 V',
         'm = -1 to +1. Drive D_NT at 1.010 x NT and D_BIAS at 1.005 x BIAS to allow for the 100R feeds. Mute before connecting audio.')
def folder(b):
    p=page(b,'Knees','Reanimator   /   six active steering cells','Input and threshold resistors are equal. H = -max(0, signed input + NT). Both diode cathodes are on the left. The upper diode drives the output.')
    for j,src in enumerate(['@U_POS','@U_NEG']):
        for i in range(3):
            excess(p,68+j*148,55+57*i,src,'@NT'+str(i+1),'@'+('P' if not j else 'N')+str(i+1))
    p=page(b,'Fold','Reanimator   /   bias and signed reconstruction','0.30 V per model unit. Drive the dry leg from F_SUM before adding bias. The 4k99 resistors are a matched ratio pair.')
    summer(p,64,61,[('@F_SUM','20k'),('@BIAS','20k')],'@U_NEG','20k','10p C0G')
    inv(p,170,61,'@U_NEG','@U_POS',cf='10p C0G')
    summer(p,67,133,[('@F_SUM','20k'),('@P1','10k'),('@N2','10k'),('@P3','10k')],'@PART','4k99','22p C0G')
    summer(p,171,133,[('@PART','4k99'),('@N1','10k'),('@P2','10k'),('@N3','10k')],'@F_RAW','20k','10p C0G')
    for i,k in enumerate(['F_SUM','U_POS','NT1','P1','N1','PART','F_RAW']):
        x=261;y=47+i*18;p.obj('Probe',x,y,k);p.left(x-3,y,'@'+k)
    note(p,18,184,'Bench acceptance','F_RAW = F_SUM + 2(P1 - N1 - P2 + N2 + P3 - N3). Use a slow triangle first.','Match the six resistor ratios before trimming sweep depth. Verify fast recovery near all six knees.')
def rectify(b):
    p=page(b,'Rectifier','Grind   /   full-wave branch and DC removal','RECT is a crossfade between the signed sum and its absolute value. The high-pass removes the rectification offset before resonance.')
    excess(p,63,59,'@G_SUM',None,'@G_HALF')
    summer(p,199,62,[('@G_SUM','20k'),('@G_HALF','10k')],'@ABS','20k','10p C0G')
    pot(p,42,122,'G_RECTIFY','B10k','@ABS','@RECT','@G_SUM')
    p.follow(112,122,src='@RECT',dest='@RECT_BUF')
    p.C(182,125,'100n');p.left(178,125,'@RECT_BUF')
    p.wire((186,125),(218,125));p.shunt(195,125,'R','20k')
    p.follow(226,122,dest='@G_IN')
    note(p,17,173,'Check using a 100 Hz centered sine','The counterclockwise end carries 100 Hz. The clockwise end carries a doubled waveform.','Scope the signal after the nominal 79.6 Hz high-pass. Check recovery after long asymmetrical hits.')
def integrator(p,x,y,src,cv,dest):
    vca(p,x,y,src,cv,dest,'20M','2n C0G')
def vca(p,x,y,src,cv,dest,rf,cf):
    # Keep the control label clear of the input compensation leg.
    p.unit('SSI2164',x+8,y+3)
    p.R(x-21,y,'20k');p.wire((x-17,y),(x,y));p.left(x-25,y,src)
    p.R(x-15,y+7,'220R',True,rp=(-6,-1),vp=(-6,1))
    p.C(x-15,y+17,'1n2 C0G',True,rp=(-6,-1),vp=(-6,1))
    p.wire((x-15,y),(x-15,y+3));p.wire((x-15,y+11),(x-15,y+13));p.left(x-15,y+21,G)
    p.left(x,y+6,cv,2)
    a=x+44;p.unit(OP,a,y+6);p.feedback(a,y+6,rf,cf)
    p.wire((x+16,y+3),(a-13,y+3));p.left(a-8,y+9,G);p.right(a+12,y+6,dest)
def svf(b,k):
    p=page(b,k+'Filter',('Focus' if k=='F' else 'Peak')+'   /   two-integrator filter','Inverting integrators. HP = input + damped BP - LP. BP has negative sign at resonance. Tune the pair from one low-impedance CV.')
    n='@'+k+'_'
    if k=='F':
        between(p,47,45,'@F_RAW','@F_PAD','30k');between(p,47,57,'@F_PAD',G)
        p.follow(121,49,src='@F_PAD',dest='@F_IN')
    else:
        pot(p,39,50,'G_RES','B10k','@RES_LOW','@RES_W','@G_BP')
        between(p,111,52,'@RES_LOW',G,'1k5')
        p.follow(194,49,src='@RES_W',dest='@DAMP')
    x=69;y=105
    p.unit(OP,x,y);p.feedback(x,y,'20k','10p C0G')
    p.R(x-26,y-3,'20k');p.left(x-30,y-3,n+'LP');p.wire((x-22,y-3),(x-13,y-3))
    p.R(x-26,y+6,'20k');p.left(x-30,y+6,n+'IN')
    p.wire((x-22,y+6),(x-12,y+6),(x-12,y+3),(x-8,y+3))
    p.R(x-26,y+16,'20k');p.left(x-30,y+16,n+'BP' if k=='F' else '@DAMP')
    p.wire((x-22,y+16),(x-12,y+16),(x-12,y+6))
    p.right(x+12,y,n+'HP')
    integrator(p,133,98,n+'HP',n+'HZ',n+'BP')
    integrator(p,238,98,n+'BP',n+'HZ',n+'LP')
    # Lift the resonant band with conservative attenuation before the hard gain.
    p.unit(OP,70,169);p.feedback(70,169,'14k3' if k=='F' else '17k8','10p C0G')
    p.R(45,166,'20k');p.left(41,166,n+'BP');p.wire((49,166),(57,166))
    p.R(45,174,'75k' if k=='F' else '84k5');p.left(41,174,n+'IN')
    p.wire((49,174),(58,174),(58,172),(62,172));p.shunt(58,174,'R','10k')
    p.right(82,169,n+'LIFT')
    note(p,121,154,'Initial tuning','C = 2 nF. R = 20k. Ideal f = 3979 Hz x VCA gain. The 20M bleeds set a 3.98 Hz leak.',
        'Use 120 to 3800 Hz for the first sweep. Recalibrate for the VCA scale and capacitor tolerance.',
        'Fixed damping on Focus. Check peak headroom before increasing the resonance on Grind.')
def clipper(b):
    p=page(b,'Overdrive','Drive and Push   /   two distortion laws','F uses steering diodes inside the feedback loop. G overdrives an amplifier into a resistively isolated clamp. Both VCAs invert before the gain stage.')
    for j,k in enumerate('FG'):
        n='@'+k+'_';y=58+84*j
        channel(p,47,y,n+'LIFT',n+'DR',n+'ATT_N')
        inv(p,179,y+6,n+'ATT_N',n+'AMP','10k','100k')
        if j==0:
            for i,t in enumerate(['Si','Rev']):
                yy=y+21+i*10
                p.obj(t,179,yy,D)
                p.wire((166,y+3),(166,yy),(175,yy));p.wire((183,yy),(191,yy),(191,y+6))
            between(p,257,y+6,'@F_AMP','@F_CLIP','1k')
            cap(p,257,y+20,'@F_CLIP',G,'10n')
        else:
            p.R(240,y+6,'2k2');p.left(236,y+6,'@G_AMP')
            p.wire((244,y+6),(265,y+6));p.right(265,y+6,'@G_CLIP')
            for i,t in enumerate(['SiV','RevV']):
                x=249+i*14;p.obj(t,x,y+18,D,rp=(3,-1),vp=(3,1))
                p.wire((x,y+6),(x,y+14));p.left(x,y+22,G,2)
    p.txt(15,195,'Set both commands high before patching. Lower VC to increase drive. Check the op-amp outputs for unexpected rail saturation before the diodes conduct.')
def returns(b):
    p=page(b,'Returns','Post-clip tone and return levels','A0 uses two buffered first-order high-pass sections on each return. This is a hardware audition of the low cut. The software filters are steeper.')
    p.follow(43,50,src='@G_CLIP',dest='@G_LPD')
    pot(p,105,50,'G_TONE','B10k','@G_LPD','@G_W','@G_W')
    p.R(170,50,'620R');p.left(166,50,'@G_W');p.wire((174,50),(202,50))
    p.shunt(184,50,'C','18n');p.follow(210,47,dest='@G_TONE')
    for j,k in enumerate('FG'):
        n='@'+k+'_';y=97+62*j;r='13k3' if j==0 else '11k'
        for i in range(2):
            x=36+i*77;src=('@F_CLIP' if not j else '@G_TONE') if not i else n+'HP1'
            p.C(x,y,'100n');p.left(x-4,y,src);p.shunt(x+11,y,'R',r);p.wire((x+4,y),(x+26,y))
            if not i:p.follow(x+34,y-3,dest=n+'HP1')
            else:
                a=x+34;p.unit(OP,a,y-3);p.feedback(a,y-3,'51k','10p C0G')
                p.R(a-24,y-6,'10k');p.left(a-28,y-6,G);p.wire((a-20,y-6),(a-13,y-6))
                p.right(a+12,y-3,n+'POST')
        pot(p,201,y,k+'_LEVEL','A10k',n+'POST',n+'LEVEL')
        p.follow(261,y,src=n+'LEVEL',dest=n+'RET')
        output(p,228,y+23,n+'RET',k+'_OUT')
    p.txt(16,202,'The level wiper is buffered before the two independent outputs. The rear link stays active with a front cable installed.')
def fracas():
    b=board('Fracas','Fracas   /   two independent analog effects','A0.1     Normalled A, B and C inputs. Six analog sends. Moving folder and rectifying clipper. External command card required.')
    power(b);controls(b,fxpots,fxkeys,False);inputs(b,fxcv);link(b,False);f_controls(b)
    p=page(b,'Normals','Front inputs   /   rear feed substitution','Each jack breaks one rear normal before both sends. Buffer the two pot loads. Jacks use T for tip, TN for normal and S for sleeve.')
    for i,k in enumerate('ABC'):
        y=51+54*i
        jack(p,35,y,k+'_IN',k+'_IN','@J_'+k,'@LINK_'+k)
        p.R(78,y,'1k');p.left(74,y,'@J_'+k)
        p.wire((82,y),(105,y));p.shunt(91,y,'C','150p C0G')
        p.C(109,y,'4u7/50V X7R',fp=C1206)
        p.wire((113,y),(155,y));p.shunt(127,y,'R','100k')
        p.follow(163,y-3,dest='@BUF_'+k)
    note(p,217,58,'First tests','Use 4 V peak centered signals.','Patch B IN with A and C left normalled.','Check both sends receive the new B signal.','Check DC settling on insertion.')
    for k in 'FG':
        p=page(b,k+'Sends',('Fold' if k=='F' else 'Grind')+'   /   three sends','The A10k wipers set the send levels. The command card supplies three independent ramped gate voltages.')
        return_bus(p,34,53,k,'12k' if k=='F' else '2k')
    folder(b);rectify(b);svf(b,'F');svf(b,'G');clipper(b);returns(b)
    finish(b)
    return b
if __name__=='__main__':
    boards=[core(),fracas()]
    write('Headers.csv',[['Module','Ref','Header','Pin','Net']]+log)
    write('Controls.csv',[['Module','Function','Ref','Value']]+[[b.name,k,ref,b.parts[ref]['value']] for b in boards for k,ref in b.mechanic.items()])
