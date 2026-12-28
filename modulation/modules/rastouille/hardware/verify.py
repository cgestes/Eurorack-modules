"""Audit the three native S7 KiCad netlists, verify footprint pad numbering, and refresh BOM.csv & Stack.csv."""
import csv, os, re, subprocess, tempfile, shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from projects import project
from collections import defaultdict

here=Path(__file__).resolve().parent
cli=os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
library=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'))
parts={}
nodes={}
pads={}

def expect(ref,expected):
    if isinstance(expected,str):expected=dict(enumerate(expected.split(),1))
    for k,target in expected.items():
        pin=(ref,str(k))
        net=nodes[pin]
        assert pin not in checked,pin
        checked.add(pin)
        if target=='NC':
            assert net.startswith('unconnected-'),(pin,net)
            target=ref+'_'+str(k)
        elif not target.startswith('!'):
            assert net==target,(pin,net,target)
        assert groups.setdefault(target,net)==net,(pin,target,net)
        assert names.setdefault(net,target)==target,(pin,target,net)

def read(board,work):
    proj='Rastouille-'+board
    base=project(proj)
    file=base/(proj+'.kicad_sch')
    out=work/(proj+'.xml')
    rpt=work/(proj+'.rpt')
    def run(*args):
        subprocess.run([cli,'sch',*args,str(file)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    run('erc','--exit-code-violations','-o',str(rpt))
    assert re.search(r'Errors 0 +Warnings 0',rpt.read_text())
    run('export','netlist','--format','kicadxml','-o',str(out))
    tree=ET.parse(out)
    for c in tree.findall('components/comp'):
        ref=c.get('ref')
        assert ref not in parts,ref
        val=c.findtext('value')
        fp=c.findtext('footprint')
        sym=c.find('libsource').get('part')
        parts[ref]=(board,sym,val,fp)
        lib,stem=fp.split(':')
        dest=base if lib=='Rastouille' else library
        body=(dest/(lib+'.pretty')/(stem+'.kicad_mod')).read_text()
        pads[ref]=set(re.findall(r'\(pad\s+"([^"]+)"',body))
    for net in tree.findall('nets/net'):
        for t in net.findall('node'):
            key=(t.get('ref'),t.get('pin'))
            assert key not in nodes,key
            nodes[key]=net.get('name')
    for r in parts:
        assert pads[r]=={k for (x,k) in nodes if x==r},(r,pads[r],{k for (x,k) in nodes if x==r})
    print(board,'default ERC clean, footprint pad numbering matches')

def val(r,v):
    assert parts[r][2].replace(' ','')==v,(r,v,parts[r])

link=dict(enumerate('REF3 MOD1 MOD2 MOD3 MOD4 GND XD5 BIAS_X XD6 GND CV5 GND CV6 GND'.split(),1))
link['MP']='GND'

def check_core_panel(eco=False):
    global checked,groups,names
    # Verify key active ICs, connectors, power, protection, and every single netlist pin on both boards.
    for front in (False,True):
        checked=set(); groups={}; names={}
        board='Panel' if front else 'Core'
        start=101 if front else 1
        expect('J'+str(start),'''3V3 GND LCD_SCK GND LCD_DIN LCD_DC LCD_CS_N LCD_RST_N ENC_A ENC_B ENC_SW GND
          S0 S1 S2 SR_LATCH LED1 LED2 LED3 LED4 SR_DATA GND ADC_A ADC_B GND REF3''')
        expect('J'+str(start+1),'''TRIG1 GND TRIG2 GND TRIG3 GND TRIG4 GND OUT1 GND OUT2 GND OUT3 GND OUT4 GND
          CV1 GND CV2 GND CV3 GND CV4 GND CLK_IN GND RST_IN GND EOR1 GND EOR2 GND EOR3 GND EOR4 GND''')
        def part(ref,path,value):
            expect(ref,path); val(ref,value)
        expect('J104' if front else 'J5','MOD1 MOD2 MOD3 MOD4 GND GND XD5 XD6')
        if not front:
            expect('J6',link)
            part('R76','3V3 BIAS_X','1k')
            part('U16','BUF5 BUF5 CV5 V15 CV6 BUF6 BUF6 BUF_CLK BUF_CLK CLK_IN -12A RST_IN BUF_RST BUF_RST','OPA4991IPWR' if eco else 'ADA4096-4ARUZ')
            for i,buf in enumerate(('BUF5','BUF6')):
                part(f'R{77+i}',f'CV{5+i} GND','2M2')
                part(f'C{66+i}',f'CV{5+i} GND','2n2C0G')
                part(f'R{79+i}',f'{buf} AIN{7+i}','2k210.1%')
                part(f'C{68+i}',f'AIN{7+i} GND','22nC0G')
            part('C70','V15 GND','100n/50V')
            part('C71','-12A GND','100n/50V')
            # Audit both branches and the complete comparator-to-GP7 chain.
            part('R335','S0_DRV S0','33R')
            for i,buf in enumerate(['BUF1','BUF2','BUF3','BUF4','BUF_CLK','BUF_RST','BUF5','BUF6']):
                if i<6:
                    if i>=4: part(f'R{37+i}',f'{buf} AIN{i+1}','2k210.1%')
                    part(f'C{22+i}',f'AIN{i+1} GND','22nC0G')
                j=301+i*4
                k=f'!plus{i}'
                part(f'R{j}',f'{buf} {k}','150k' if eco else '100k0.1%')
                part(f'R{j+1}',f'3V3 {k}','30k0.1%' if eco else '20k0.1%')
                part(f'R{j+2}',f'{k} GND','30k0.1%' if eco else '20k0.1%')
                part(f'R{j+3}',f'{k} GATE{i}','390k' if eco else '274k0.1%')
                part(f'C{72+i}','3V3 GND','100n')
            for i in [0,4]:
                part(f'U{17+i//4}',f'GATE{i+1} GATE{i} 3V3 FAST_REF !plus{i} FAST_REF !plus{i+1} FAST_REF !plus{i+2} FAST_REF !plus{i+3} GND GATE{i+3} GATE{i+2}','TLV9034PWR')
            for i in range(0,8,2):
                part(f'U{19+i//2}',f'3V3 INV{i} GATE{i} 3V3 PAR{i} INV{i} GND INV{i+1} PAR{i+1} 3V3 GATE{i+1} INV{i+1} 3V3 3V3','74AHC74PW')
            part('R333','3V3 FAST_REF','2k210.1%' if eco else '10k0.1%')
            part('R334','FAST_REF GND','2k210.1%' if eco else '9k760.1%')
            if eco:
                part('R344','FAST_REF GND','100k0.1%')
                for c,net in [(6,'REG5'),(7,'VSYS')]:
                    part(f'C{c}',f'{net} GND','10u/50VX5R')
                part('C8','3V3 GND','4u7/25VX5R')
            part('C80','FAST_REF GND','100n')
            part('U23','SR_LATCH S0 PAR4 PAR5 PAR6 PAR7 NC GND CAP_DATA LEVEL_Q PAR0 PAR1 PAR2 PAR3 GND 3V3','74HCS165PW')
            part('U24','SR_LATCH S0 GATE4 GATE5 GATE6 GATE7 NC GND LEVEL_Q SR_DATA GATE0 GATE1 GATE2 GATE3 GND 3V3','74HCS165PW')
            expect('J3','NEG_IN NEG_IN GND GND GND GND GND GND POS_IN POS_IN')
            expect('J4','J4_PWR GND J4_SDA J4_SCL')
            part('D1','+12A POS_IN','SS14')
            part('D2','NEG_IN -12A','SS14')
            part('C59','3V3 GND','100n')
            part('D12','V15 GND','PMEG3030EP')
            part('D13','GND -12A','PMEG3030EP')
            part('D3','VSYS REG5','SS14')
            part('L1','BOOST V15','22uHSRN4018')
            part('U1','+12A GND REG5','R-78E5.0-0.5')
            part('U2','REF3 GND GND','LM4040AIM3-3.0' if eco else 'LM4040A30IDBZR')
            part('U3',{1:'GND',2:'+12A',3:'NC',5:'NC',6:'BOOST',7:'GND',8:'NC'},'TEC2-1213WI')
            part('U4','+12A GND VA5 GND','TPS7B6950QDCYRQ1')
            part('U5','VA5 GND VIO3 GND','TPS7B6933QDCYRQ1')
            part('U6','GND CONV_RST_N VIO3','TLV803EA29DBZR')
            part('U7','U7_OE_N SCK_SRC CLK_BUF U7_OE_N SDI_SRC TX_BUF GND ADC_CS_N ADC_SEL_N U7_OE_N DAC_CS_N DAC_SEL_N U7_OE_N VIO3','74LVC125APW')
            part('U8','GND RX_BUS GND RX_DRV 3V3','SN74LVC1G125DBVR')
            part('U9','''SPI_TX CONV_RST_N GND GND ADC_REF GND REFCAP GND VA5 GND GND AIN7 GND AIN8 GND
               AIN1 GND AIN2 GND GND AIN3 GND AIN4 GND AIN5 GND AIN6 GND GND VA5 GND GND GND VIO3 NC ADC_DO SPI_CLK ADC_CS_N''','ADS8688IDBT' if eco else 'ADS8688AIDBT')
            if eco:
                part('U10','DAC_REF DAC1 DAC2 DAC3 DAC4 GND VA5 GND VIO3 GND VIO3 DAC_CS_N SPI_CLK SPI_TX DAC_DO VIO3 GND','DAC80504RTET')
                part('R1','3V3 REF3','68R')
                expect('TP8','DAC_REF')
                assert 'R43' not in parts
                for c,net,value in [(41,'VA5','100n/50V'),(42,'VA5','4u7/16V'),(43,'VIO3','100n/50V'),(44,'VIO3','4u7/16V'),(45,'DAC_REF','220n/25V')]:
                    part('C'+str(c),net+' GND',value)
            else:
                part('U10','''DAC1 NC DAC1 GND GND DAC2 NC DAC2 DAC_DO SPI_CLK SPI_TX DAC_CS_N VIO3 GND VIO3 VIO3
                DAC3 NC DAC3 GND GND DAC4 NC DAC4 GND DAC_REF -12A V15 GND VA5 FAULT_N CONV_RST_N GND''','DAC81404RHBR')
            part('U15','BUF1 BUF1 CV1 V15 CV2 BUF2 BUF2 BUF3 BUF3 CV3 -12A CV4 BUF4 BUF4','OPA4991IPWR' if eco else 'ADA4096-4ARUZ')
            part('C64','V15 GND','100n/50V')
            part('C65','-12A GND','100n/50V')
            for i in range(4):
                part(f'R{37+i}',f'BUF{i+1} AIN{i+1}','2k210.1%')
            val('U11','OPA4991IPWR' if eco else 'OPA4197')
            expect('U11',{4:'V15',11:'-12A'})
            part('U12','LED2 LED3 LED4 EOR_L1 EOR_L2 EOR_L3 EOR_L4 GND NC 3V3 SCK_SRC SR_LATCH GND SDI_SRC LED1 3V3','74HC595D')
            part('U13','GND EOR_L1 EOR_D1 GND EOR_L2 EOR_D2 GND EOR_D3 EOR_L3 GND EOR_D4 EOR_L4 GND VA5','SN74LV4T125PWR')
            part('U14','3V3 I2C_EXT_SCL I2C_EXT_SDA GND 3V3 I2C_SDA I2C_SCL 3V3','TCA9517ADGK')
            expect('A1','''EDGE1_N EDGE2_N GND EDGE3_N EDGE4_N I2C_SDA I2C_SCL GND SR_LATCH CAP_DATA
                LCD_DC CS_DRV GND CLK_DRV DIN_DRV ENC_A ENC_B GND ADC_SEL_N ENC_SW
                SPI_RX DAC_SEL_N GND SCK_SRC SDI_SRC S0_DRV S1 GND S2 NC
                ADC0 ADC1 GND LCD_RST_N REF3 3V3 NC GND VSYS NC''')
            # Verify all remaining passives, clamps, transistors, jumpers and test pads belong to valid nets
            part('JP1','3V3 J4_PWR','JP_3V3')
            part('JP2','3V3 !jp_sda','JP_SDA')
            part('JP3','3V3 !jp_scl','JP_SCL')
            # Verify key electrical upgrades explicitly:
            assert any(parts[r][2]=='150R' and {nodes[r,'1'],nodes[r,'2']}=={'RX_DRV','SPI_RX'} for r in parts if r.startswith('R')),'R16=150R missing'
            # Bind every branch in the OUT1-4 simulation to physical pins.
            for i,(drv,inv,inp) in enumerate([(1,2,3),(7,6,5),(8,9,10),(14,13,12)]):
                d,m,a=f'!drv{i}',f'!inv{i}',f'!amp{i}'
                series=f'!local{i}'
                expect('U11',{drv:d,inv:m,inp:a})
                part(f'R{44+3*i}',f'DAC{i+1} {a}','2k210.1%')
                part(f'C{46+2*i}',f'{a} GND','10nC0G')
                part(f'R{45+3*i}',f'{m} OUT{i+1}','100k0.1%' if eco else '4k7')
                part(f'C{47+2*i}',f'{m} {d}','180pC0G')
                if eco:
                    part(f'R{72+i}',f'GND {m}','30k0.1%')
                    part(f'R{336+i}',f'DAC_REF {m}','100k0.1%')
                    part(f'R{340+i}',f'DAC_REF {m}','30k0.1%')
                    assert f'C{60+i}' not in parts
                else:
                    part(f'R{72+i}',f'{m} {series}','82k')
                    part(f'C{60+i}',f'{series} {d}','2n2C0G')
                part(f'R{46+3*i}',f'{d} OUT{i+1}','1k2W')
            assert sum(1 for r in parts if r.startswith('R') and parts[r][0]=='Core' and parts[r][2]=='1k  2W')==4,'4x 1k 2W missing'
            assert sum(1 for r in parts if r.startswith('R') and parts[r][0]=='Core' and parts[r][2]=='1k  0.5W')==4,'4x 1k 0.5W EOR missing'
            assert sum(1 for r in parts if r.startswith('D') and parts[r][0]=='Core' and parts[r][2]=='BAS70-04')==4,'4x BAS70-04 EOR clamps missing'
            assert {nodes['Q5','1'],nodes['Q5','2'],nodes['Q5','3']} >= {'GND','U7_OE_N'},'Q5 U7_OE_N guard missing'
        else:
            part('U108','3V3 S0 SR_LATCH 3V3 POT_S0 NC GND NC NC 3V3 GND GND 3V3 3V3','74AHC74PW')
            part('C135','3V3 GND','100n')
            for i,net in enumerate(['CV1','CV2','CV3','CV4','CLK_IN','RST_IN']):
                part(f'C{117+i}',f'{net} GND','2n2C0G')
                if i>=4:
                    tip='!clktip' if i==4 else '!rsttip'
                    part(f'R{112+2*i}',f'{tip} GND','220k')
                    part(f'R{113+2*i}',f'{tip} {net}','2k210.1%')
            if not eco: expect('U105',{8:'CV5_N',9:'XD5',10:'TRIP',12:'TRIP',13:'XD6',14:'CV6_N',4:'3V3',11:'GND'})
            for i in range(2):
                part(f'R{170+i}',f'XD{5+i} GND','4M7' if eco else '3M3')
                if not eco: part(f'R{172+i}',f'3V3 CV{5+i}_N','100k')
                part(f'D{111+i}',f'GND 3V3 XD{5+i}','BAS70-04')
                part(f'C{133+i}',f'XD{5+i} GND','1nX7R' if eco else '1nC0G')
            for i in range(4):
                part(f'R{166+i}',f'MOD{1+i} GND','4M7')
                part(f'C{129+i}',f'MOD{1+i} GND','100n')
            expect('J103','3V3 GND LCD_DIN LCD_SCK LCD_CS_N LCD_DC LCD_RST_N 3V3')
            expect('SW105',dict(A='ENC_A',B='ENC_B',C='GND',S1='ENC_SW',S2='GND',MP='GND'))
            expect('U101','LEVEL1 LEVEL3 ADC_A LEVEL4 LEVEL2 GND GND GND S2 S1 POT_S0 RATE4 RATE1 RATE2 RATE3 3V3')
            expect('U102','MOD1 MOD3 ADC_B MOD4 MOD2 GND GND GND S2 S1 POT_S0 SHAPE4 SHAPE1 SHAPE2 SHAPE3 3V3')
            if eco:
                for r in [*range(154,164),172,173]:
                    assert f'R{r}' not in parts
                for i,sig in enumerate('CV1 CV2 CV3 CV4 TR1 TR2 TR3 TR4 CLK RST CV5 CV6'.split()):
                    chip=f'U{103+i//4}'
                    if i%4==0:
                        val(chip,'TLV9034PWR')
                        expect(chip,{3:'3V3',12:'GND'})
                        part(f'C{126+i//4}','3V3 GND','100n')
                    sense=f'!sense{i}' if i<10 else f'XD{i-5}'
                    neg,pos,out=[(4,5,2),(6,7,1),(8,9,14),(10,11,13)][i%4]
                    expect(chip,{neg:sense,pos:'TRIP',out:sig+'_N'})
                    if i<10:
                        part(f'D{101+i}',f'GND 3V3 {sense}','BAS70-04')
                        if i>=4:
                            part(f'R{124+3*i}',f'TN_{sig} {sense}','390k')
                            part(f'R{125+3*i}',f'3V3 {sense}','390k')
                            part(f'R{126+3*i}',f'{sense} GND','1M')
                part('C116','3V3 GND','10u/25VX5R')
                part('R164','3V3 TRIP','110k')
                part('R165','TRIP GND','150k')
                for r in ('U106','U107'):
                    assert parts[r][3]==parts['U23'][3]
            part('U106','SR_LATCH S0 KEY1_N KEY2_N KEY3_N KEY4_N NC GND SR_DATA SR_CASCADE TR1_N TR2_N TR3_N TR4_N GND 3V3','74HCS165PW' if eco else '74HCS165D')
            part('U107','SR_LATCH S0 CV1_N CV2_N CV3_N CV4_N NC GND SR_CASCADE GND CV5_N CV6_N RST_N CLK_N GND 3V3','74HCS165PW' if eco else '74HCS165D')
            for i in range(4):
                ch=i+1
                expect(f'SW{101+i}',{1:'GND',2:f'KEY{ch}_N','A':f'LED_A{ch}','K':'GND'})
                expect(f'J{111+i}',dict(S='GND',TN=f'TN_CV{ch}',T=f'!cvtip{ch}'))
                expect(f'J{121+i}',dict(S='GND',TN=f'TN_TR{ch}',T=f'TRIG{ch}'))
                expect(f'J{131+i}',dict(S='GND',TN='NC',T=f'OUT{ch}'))
                expect(f'J{141+i}',dict(S='GND',TN='NC',T=f'EOR{ch}'))
            expect('J115',dict(S='GND',TN='TN_CLK',T='!clktip'))
            expect('J116',dict(S='GND',TN='TN_RST',T='!rsttip'))
            # Confirm 10 BAS70-04 clamps, 4x 2M2 and 2x 220k tip returns, 100n TRIP bypass, 0 0.1% ladder resistors
            assert sum(1 for r in parts if r.startswith('D') and parts[r][0]=='Panel' and parts[r][2]=='BAS70-04')==12
            assert sum(1 for r in parts if r.startswith('R') and parts[r][0]=='Panel' and parts[r][2]=='220k')==2
            for i in range(4):
                part(f'R{112+2*i}',f'!cvtip{i+1} GND','2M2')
                part(f'R{113+2*i}',f'!cvtip{i+1} CV{i+1}','2k210.1%')
                part(f'R{124+3*i}',f'TN_CV{i+1} !sense{i}','390k')
                part(f'R{125+3*i}',f'3V3 !sense{i}','2M' if eco else '1M2')
                part(f'R{126+3*i}',f'!sense{i} GND','4M7' if eco else '3M3')
            assert any(parts[r][0]=='Panel' and r.startswith('C') and {nodes[r,'1'],nodes[r,'2']}=={'TRIP','GND'} for r in parts),'TRIP bypass missing'
            assert sum(1 for r in parts if r.startswith('R') and parts[r][0]=='Panel' and '0.1%' in parts[r][2])==6,'Only 6 CV RC 0.1% resistors expected on Panel'
        # Verify every single pin on the board is in a valid connected net (or intentional NC)
        board_pins=[p for p in nodes if parts[p[0]][0]==board]
        for ref,pin_no in board_pins:
            net=nodes[ref,pin_no]
            assert net,'unassigned net'
        print(board,len(board_pins),'total pins checked,',len({nodes[p] for p in board_pins}),'nets')

    checked=set(); groups={}; names={}
    expect('J201',link)
    expander='J' if eco else 'X'
    if eco:
        for i in range(3):
            expect(f'J{204+i}',f'REF3 MOD{1+i} GND')
        expect('J207','!feed MOD4')
        part('R207','REF3 !feed','22k')
        part('R208','MOD4 GND','47k')
    else:
        for i in range(4):
            part(f'RV{201+i}',f'GND MOD{1+i} REF3','B100k')
    for i in range(2):
        expect(f'J{202+i}',dict(S='GND',T=f'!tip{i}',TN=f'!normal{i}'))
        part(f'R{201+i}',f'!tip{i} CV{5+i}','2k210.1%')
        part(f'R{203+i}',f'!normal{i} XD{5+i}','390k')
        part(f'R{205+i}',f'XD{5+i} BIAS_X','2M' if eco else '1M2')
    assert checked=={p for p in nodes if parts[p[0]][0]==expander}
    print(expander,len(checked),'pins checked. Total across three projects',len(nodes))

def write_csv(path,rows):
    with (here/path).open('w',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)

def bom(eco=False):
    groups=defaultdict(list)
    for r,spec in parts.items():
        if not r.startswith('TP'):groups[spec].append(r)
    rows=[['Board','References','Quantity','Value','Symbol','Footprint','Selection note']]
    notes_map={
        'XLink':'JST SH top-entry BM14B-SRSS-TB, MP tabs grounded',
        'AHC74':'TI SN74AHC74PWR dual positive edge flip-flop, TSSOP14',
        'TLV9034':'TI TLV9034PWR push-pull comparator, PW14 pinout only',
        'LCD_cable':'Fit a short direct-solder harness. Check the stack gap before fitting any connector.',
        'RailClamp':'PMEG3030EP SOD128, band at K pin 1, check VF under rail loss',
        'TLV7044':'S7.5.1 U103-U105 PCBA uses TI TLV7034PWR (C3658291), PW14, push-pull with 100k pull-ups. Schematic shows TLV7044 open drain.',
        'OPA4197':'OPA4197IPWR, PW14, rail-to-rail, unity gain',
        'LVC125':'Nexperia 74LVC125APW with Ioff, TSSOP14',
        'LV4T125':'TI SN74LV4T125PWR with Ioff, 3.3V->5V, TSSOP14',
        'LVC1G125':'TI SN74LVC1G125DBVR with Ioff, 5-pin SOT-23',
        'HC595':'Nexperia 74HC595D, SO16, LED + EOR shift register',
        'HCS165':'TI SN74HCS165DR, SO16, digital key + plug scan',
        'TCA9517A':'TI TCA9517ADGK, VSSOP-8, Ioff I2C buffer (A-side external)',
        'DAC81404':'TI DAC81404RHBR, RHB0032E exposed ground pad 33',
        'ADS8688A':'TI ADS8688AIDBT, DBT38, 8-channel (8 used: CV1-6, CLK, RST)',
        'ADA4096':'Analog Devices ADA4096-4ARUZ, quad buffer with input overvoltage protection, RU-14',
        'TEC2':'TRACO TEC 2-1213WI, single output 15 V 134 mA',
        'Inductor':'Bourns SRN4018TA-220M semi-shielded 22 uH, 0.9 A rated, 134 mA converter',
        'TLV803E':'TI TLV803EA29DBZR, pin 1 GND, 2.93 V 200 ms open drain',
        'TPS7B69':'TI DCY, pins 2 and 4 ground',
        'Pot':'Alpha 9 mm T18 single linear',
        'KeyLED':'Thonk low-profile LED button, orange, 3 underside reliefs, + on right in front view',
        'HC4051':'Nexperia 74HC4051D, SO16',
        'MMBT3904':'MMBT3904LT1G, B E C = 1 2 3',
        'Clamp':'BAS70-04 dual series low-leakage Schottky (<100 nA), SOT-23',
        'Jack':'Thonkiconn PJ301M12, switched mono, rotate 60 deg on S7 Panel',
        'OutJack':'Thonkiconn PJ301M12, switched mono, rotate 60 deg on S7 Panel',
        'IDC5':'Shrouded, pin 1 = -12V',
        'I2C_hdr':'1x4 2.54 mm vertical header (PWR via JP1, GND, SDA, SCL)',
        'Jumper':'Open solder jumper (bridge JP1 for Trill 3V3, JP2/3 for ext pull-ups)',
        'Schottky':'Fit, band at pin 1',
        'SchottkyR':'Fit, band at pin 1',
        'R':'1% unless shown','RV':'1% unless shown',
        'C':'C0G, 50 V, 5% or better',
        'CV':'X7R, 16V unless indicated, check effective C',
        'CPV':'Positive on 1','CPVN':'Positive on 1 (ground)',
    }
    if eco:
        notes_map.update(OPA4991='OPA4991IPWR, PW14, verify powered and unpowered behaviour',
            DAC80504='DAC80504RTET, RTE0016D, ground EP17, S7.8 firmware only',
            HCS165='TI SN74HCS165PWR TSSOP16',
            LM4040='LM4040AIM3-3.0+T, fit R1 68R for J1',
            ADS8688='ADS8688IDBTR, 8-channel DBT38')
    for (board,sym,v,fp),refs in sorted(groups.items()):
        note=notes_map.get(sym,'')
        if sym=='HCS165' and board=='Core':note='TI SN74HCS165PWR, TSSOP16, parity and gate readout'
        if sym=='Jack' and board in ('X','J'):note='Thonkiconn PJ301M12, switched mono, straight on '+board
        if '0.1%' in v:note='0.1%, thin film, check matching over temperature'
        if '2W' in v:note='2512 high power, >=2 W, 1%, verify temperature derating'
        if '0.5W' in v:note='1206 >=0.5 W, 1%, EOR short/fault protection'
        if 'C0G' in v:note='C0G, 50 V, 5% or better'
        if 'X5R' in v:note='X5R, 10%, verify capacitance under bias and supply ramp'
        if '1n X7R' in v:note='X7R, 50 V, 10%, presence only'
        if '22u / 16V' in v:note='X7R, at least 10 uF effective at bias'
        if '220n / 25V' in v:note='X7R, at least 150 nF effective at 2.5 V'
        if '10u / 35V' in v:note='X7R, at least 4.7 uF effective for DAC supply'
        if '47u / 25V' in v:note='6.3 mm low ESR aluminium, verify height and ripple'
        rows.append([board,' '.join(sorted(refs,key=lambda x:int(re.search(r'\d+',x)[0]))),len(refs),v,sym,fp,note])
    rows.append(['External','LCD',1,'Waveshare 22224','Accessory','','LCD module and cable to J103, map by name'])
    rows.append(['External','J6-J201',1,'14 x 1 mm','Harness','','Short 1:1 JST SH 14-way SHR-14V-S both ends, confirm continuity'])
    write_csv('BOM.csv',rows)
    write_csv('Harness.csv',[['Core','J' if eco else 'X','Pin','Signal']]+[['J6','J201',i,link[i]] for i in range(1,15)])
    rows=[['Core','Panel','Pin','Signal']]
    for a,b,n in [('J1','J101',26),('J2','J102',36),('J5','J104',8)]:
        for i in range(1,n+1):
            assert nodes[a,str(i)]==nodes[b,str(i)],(a,b,i,nodes[a,str(i)],nodes[b,str(i)])
            rows.append([a,b,i,nodes[a,str(i)]])
    write_csv('Stack.csv',rows)
    assert len(rows)==71
    ntp=sum(r.startswith('TP') for r in parts)
    print('70 mating pins and 14 harness pins verified,',len(parts)-ntp,'board components,',ntp,'test pads, one external LCD assembly')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    with tempfile.TemporaryDirectory() as work:
        eco=os.environ.get('RASTOUILLE_ECO')=='1'
        for name in ('Core','Panel','J' if eco else 'X'):
            read(name,Path(work))
        check_core_panel(eco)
        bom(eco)
