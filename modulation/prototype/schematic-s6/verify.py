"""Audit the two native KiCad netlists, including unnamed analogue nodes."""
import csv, os, re, subprocess, tempfile, shutil
import xml.etree.ElementTree as ET
from pathlib import Path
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
    base=here/proj
    file=base/(proj+'.kicad_sch')
    out=work/(proj+'.xml')
    rpt=work/(proj+'.rpt')
    def run(*args):
        subprocess.run([cli,'sch',*args,str(file)],check=True,stdout=subprocess.DEVNULL)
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
        assert pads[r]=={k for (x,k) in nodes if x==r},(r,pads[r])
    print(board,'default ERC clean, footprint pad numbering matches')

def val(r,v):
    assert parts[r][2].replace(' ','')==v,(r,v,parts[r])

def pinmap(front):
    global checked,groups,names
    checked=set()
    groups={}
    names={}
    start=101 if front else 1
    expect('J'+str(start),'''3V3 GND LCD_SCK GND LCD_DIN LCD_DC LCD_CS_N LCD_RST_N ENC_A ENC_B ENC_SW GND
      S0 S1 S2 GND LED1 LED2 LED3 LED4 GND GND ADC_A ADC_B GND REF3''')
    expect('J'+str(start+1),'''TRIG1 GND TRIG2 GND TRIG3 GND TRIG4 GND OUT1 GND OUT2 GND OUT3 GND OUT4 GND
      CV1 GND CV2 GND CV3 GND CV4 GND''')
    tp=('GND 3V3 REF3 S2 CV1 CV2 CV3 CV4 ADC_A ADC_B KEY1 LCD_CS_N' if front else
        'CONV_RST_N AIN1 AIN2 AIN3 AIN4 FAULT_N GND +12A -12A REG5 V15 VA5 VIO3 VSYS DAC1 DAC2 DAC3 DAC4')
    for i,net in enumerate(tp.split(),start):expect(f'TP{i}',net)
    def part(ref,path,value):
        expect(ref,path)
        val(ref,value)
    def capacitor(n,rail,v):
        part(f'C{n}',rail+' GND' if n!=4 else 'GND -12A',v)
    if not front:
        expect('J3','NEG_IN NEG_IN GND GND GND GND GND GND POS_IN POS_IN')
        part('D1','+12A POS_IN','SS14')
        part('D2','NEG_IN -12A','SS14')
        part('D3','VSYS REG5','SS14')
        part('U1','+12A GND REG5','R-78E5.0-0.5')
        part('U2','REF3 GND GND','LM4040A30IDBZR')
        part('U3',{1:'GND',2:'+12A',3:'NC',5:'NC',6:'BOOST',7:'GND',8:'NC'},'TEC2-1213WI')
        part('U4','+12A GND VA5 GND','TPS7B6950QDCYRQ1')
        part('U5','VA5 GND VIO3 GND','TPS7B6933QDCYRQ1')
        part('U6','GND CONV_RST_N VIO3','TLV803EA29DBZR')
        part('U7','GND SCK_SRC CLK_BUF GND SDI_SRC TX_BUF GND ADC_CS_N ADC_SEL_N GND DAC_CS_N DAC_SEL_N GND VIO3','74LVC125APW')
        part('U8','GND RX_BUS GND RX_DRV 3V3','SN74LVC1G125DBVR')
        # TI ADS868xA section 6, four-channel variant. AIN2/3 are reversed on the package.
        part('U9','''SPI_TX CONV_RST_N GND GND ADC_REF GND REFCAP GND VA5 GND GND NC NC NC NC
           AIN1 GND AIN2 GND GND AIN3 GND AIN4 NC NC NC NC GND GND VA5 GND GND GND VIO3 NC ADC_DO SPI_CLK ADC_CS_N''','ADS8684AIDBT')
        # TI DACx1404 table 6-1. Local SENSEP on each buffer, EP33 to ground.
        part('U10','''DAC1 NC DAC1 GND GND DAC2 NC DAC2 DAC_DO SPI_CLK SPI_TX DAC_CS_N VIO3 GND VIO3 VIO3
            DAC3 NC DAC3 GND GND DAC4 NC DAC4 GND DAC_REF -12A V15 GND VA5 FAULT_N CONV_RST_N GND''','DAC81404RHBR')
        val('U11','OPA4197')
        expect('U11',{4:'V15',11:'-12A'})
        expect('A1','''EDGE1_N EDGE2_N GND EDGE3_N EDGE4_N LED1 LED2 GND LED3 LED4
            LCD_DC CS_DRV GND CLK_DRV DIN_DRV ENC_A ENC_B GND ADC_SEL_N ENC_SW
            SPI_RX DAC_SEL_N GND SCK_SRC SDI_SRC S0 S1 GND S2 NC
            ADC0 ADC1 GND LCD_RST_N REF3 3V3 NC GND VSYS NC''')
        for n,entry in enumerate(['3V3 REF3 330R','BOOST V15 4R70.25W','VA5 GND 10k','VIO3 GND 2k2','VIO3 CONV_RST_N 10k',
           'CLK_BUF SPI_CLK 33R','TX_BUF SPI_TX 33R','3V3 ADC_SEL_N 10k','3V3 DAC_SEL_N 10k','GND SCK_SRC 47k',
           'GND SDI_SRC 47k','RX_BUS GND 47k','ADC_DO RX_BUS 100R','DAC_DO RX_BUS 100R',
           'CLK_DRV LCD_SCK 33R','DIN_DRV LCD_DIN 33R','CS_DRV LCD_CS_N 33R','3V3 CS_DRV 10k','3V3 LCD_RST_N 10k',
           'S0 GND 100k','S1 GND 100k','S2 GND 100k','ADC_A ADC0 100R','ADC_B ADC1 100R'],1):
            part(f'R{n}',*entry.rsplit(' ',1))
        part('R29','VIO3 FAULT_N','10k')
        part('R54','RX_DRV SPI_RX','470R')
        for n,entry in enumerate(['+12A 100n/50V','+12A 22u/25V','-12A 100n/50V','-12A 22u/25V','+12A 4u7/50V',
            'REG5 10u/16V','VSYS 10u/16V','3V3 4u7/10V','+12A 4u7/50V','BOOST 10u/35V','V15 47u/25V',
            '+12A 4u7/50V','VA5 4u7/16V','VA5 1u/16V','VIO3 4u7/16V','VIO3 100n','VIO3 100n','3V3 100n'],1):
            capacitor(n,*entry.split())
        for n,rail in [(23,'VA5'),(25,'VA5'),(27,'VIO3')]:
            capacitor(n,rail,'1u/16V')
            capacitor(n+1,rail,'22u/16V')
        capacitor(29,'ADC_REF','22u/16V')
        capacitor(30,'REFCAP','22u/16V')
        capacitor(31,'REFCAP','1u/16V')
        for n,rail in [(32,'V15'),(34,'-12A'),(36,'VA5'),(38,'VIO3'),(49,'V15'),(51,'-12A')]:
            capacitor(n,rail,'100n/50V')
            capacitor(n+1,rail,'10u/35V' if rail in ('V15','-12A') else '4u7/16V')
        capacitor(40,'DAC_REF','220n/25V')
        for i,(o,m,p) in enumerate([(1,2,3),(7,6,5),(8,9,10),(14,13,12)]):
            ch=i+1
            base,neg,pos,drv=[f'!{name}{ch}' for name in ('base','inv','noninv','drive')]
            part(f'R{25+i}',f'CV{ch} AIN{ch}','2k210.1%')
            capacitor(19+i,f'AIN{ch}','15nC0G')
            expect('U11',{o:drv,m:neg,p:pos})
            part(f'R{30+3*i}',f'DAC{ch} '+pos,'2k210.1%')
            capacitor(41+2*i,pos,'10nC0G')
            part(f'R{31+3*i}',neg+f' OUT{ch}','10k')
            part(f'C{42+2*i}',neg+' '+drv,'220pC0G')
            part(f'R{32+3*i}',drv+f' OUT{ch}','1k2W')
            assert parts[f'R{32+3*i}'][3]=='Resistor_SMD:R_2512_6332Metric'
            part(f'Q{ch}',base+f' GND EDGE{ch}_N','MMBT3904')
            part(f'D{i+4}',base+' GND','1N4148W')
            part(f'R{42+3*i}',f'TRIG{ch} '+base,'100k')
            part(f'R{43+3*i}',base+' GND','100k')
            part(f'R{44+3*i}',f'3V3 EDGE{ch}_N','10k')
    else:
        expect('J103','3V3 GND LCD_DIN LCD_SCK LCD_CS_N LCD_DC LCD_RST_N 3V3')
        expect('SW105',dict(A='ENC_A',B='ENC_B',C='GND',S1='ENC_SW',S2='GND',MP='GND'))
        for i,line in enumerate(('ENC_A','ENC_B','ENC_SW'),109):part(f'R{i}','3V3 '+line,'2k2')
        expect('U101','LEVEL1 LEVEL3 ADC_A LEVEL4 LEVEL2 GND GND GND S2 S1 S0 RATE4 RATE1 RATE2 RATE3 3V3')
        expect('U102','KEY1 KEY3 ADC_B KEY4 KEY2 GND GND GND S2 S1 S0 SHAPE4 SHAPE1 SHAPE2 SHAPE3 3V3')
        for i in (113,114,115):capacitor(i,'3V3','100n')
        capacitor(116,'3V3','10u/10V')
        for ic,prefix in [(103,'CV'),(104,'TR')]:
            part('U'+str(ic),f'''{prefix}1_N !{prefix}1 TRIP 3V3 TRIP !{prefix}2 {prefix}2_N
                {prefix}3_N !{prefix}3 TRIP GND TRIP !{prefix}4 {prefix}4_N''','TLV7044')
        part('U105','SCAN3 GND REF3 SCAN3 3V3','TLV9001')
        for n in (121,122,123):capacitor(n,'3V3','100n')
        part('R136','SCAN3 TRIP','100k0.1%')
        part('R137','TRIP GND','140k0.1%')
        expect('TP121','SCAN3')
        expect('TP122','TRIP')
        for j,sig in enumerate(('CV1','CV2','CV3','CV4','TR1','TR2','TR3','TR4')):
            part(f'R{138+3*j}',f'TN_{sig} !{sig}','560k0.1%')
            part(f'R{139+3*j}',f'SCAN3 !{sig}','100k0.1%')
            part(f'R{140+3*j}',f'!{sig} GND','150k0.1%')
            expect(f'TP{113+j}',f'!{sig}')
        for i in range(4):
            ch=i+1
            expect(f'SW{101+i}',f'GND !key{ch}')
            part(f'R{124+i}',f'!key{ch} KEY{ch}','8k250.1%')
            part(f'R{101+i*2}',f'SCAN3 KEY{ch}','4k990.1%')
            part(f'R{102+i*2}',f'KEY{ch} GND','49k90.1%')
            part(f'R{128+2*i}',f'CV{ch}_N KEY{ch}','33k20.1%')
            part(f'R{129+2*i}',f'TR{ch}_N KEY{ch}','16k50.1%')
            part(f'R{120+i}',f'!jack{ch} GND','120k')
            part(f'R{112+i}',f'LED{ch} !led{ch}','1k')
            expect(f'D{101+i}',f'GND !led{ch}')
            for j,sig in enumerate(['RATE','SHAPE','LEVEL']):
                n=101+4*j+i
                part(f'RV{n}',f'GND {sig}{ch} REF3','B100k')
                capacitor(n,f'{sig}{ch}','100n')
            expect(f'J{121+i}',dict(S='GND',TN=f'TN_TR{ch}',T=f'TRIG{ch}'))
            expect(f'J{131+i}',dict(S='GND',TN='NC',T=f'OUT{ch}'))
            expect(f'J{111+i}',dict(S='GND',TN=f'TN_CV{ch}',T=f'!jack{ch}'))
            part(f'R{116+i}',f'!jack{ch} CV{ch}','2k210.1%')
            capacitor(117+i,f'CV{ch}','15nC0G')
    board='Panel' if front else 'Core'
    actual={p for p in nodes if parts[p[0]][0]==board}
    assert checked==actual,(actual-checked,checked-actual)
    print(board,len(checked),'pin connections verified,',len(names),'nets including NC')

def write_csv(path,rows):
    with (here/path).open('w',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)

def bom():
    groups=defaultdict(list)
    for r,spec in parts.items():
        if not r.startswith('TP'):groups[spec].append(r)
    rows=[['Board','References','Quantity','Value','Symbol','Footprint','Selection note']]
    for (board,sym,v,fp),refs in sorted(groups.items()):
        note={'TLV7044':'TI TLV7044PWR, PW14, open-drain only',
              'TLV9001':'TI TLV9001IDBVR, DBV5, output pin 1',
              'OPA4197':'OPA4197IPWR, PW14, rail-to-rail, unity gain',
              'LVC125':'Nexperia 74LVC125APW with IOFF, TSSOP14',
              'LVC1G125':'TI SN74LVC1G125DBVR with Ioff, 5-pin SOT-23',
              'DAC81404':'TI DAC81404RHBR, RHB0032E exposed ground pad 33',
              'ADS8684A':'TI ADS8684AIDBT, DBT38, four channels',
              'TEC2':'TRACO TEC 2-1213WI, single output 15 V 134 mA',
              'TLV803E':'TI TLV803EA29DBZR, pin 1 GND, 2.93 V 200 ms open drain',
              'TPS7B69':'TI DCY, pins 2 and 4 ground','Pot':'Alpha 9 mm T18 single linear',
              'Lamp':'Amber 3 mm high efficiency, K = pad 1','Key':'6 mm momentary NO, check cap height',
              'HC4051':'Nexperia 74HC4051D, SO16','MMBT3904':'MMBT3904LT1G, B E C = 1 2 3',
              'Jack':'Thonkiconn, switched mono','OutJack':'Thonkiconn, switched mono',
              'IDC5':'Shrouded, pin 1 = -12V','Schottky':'Fit, band at pin 1','SchottkyR':'Fit, band at pin 1',
              'R':'1% unless shown, check dissipation','RV':'1% unless shown',
              'C':'C0G 25V or higher','CV':'X7R, 16V unless indicated, check effective C',
              'CPV':'Positive on 1','CPVN':'Positive on 1 (ground)'}.get(sym,'')
        if '0.1%' in v:note='0.1%, thin film, check matching over temperature'
        if '2W' in v:note='2512 high power, >=2 W, 1%, verify temperature derating'
        if 'C0G' in v:note='C0G, 50 V, 5% or better'
        if '22u / 16V' in v:note='X7R, at least 10 uF effective at bias incl. tolerance and temperature'
        if '220n / 25V' in v:note='X7R, at least 150 nF effective at 2.5 V'
        if '10u / 35V' in v:note='X7R, at least 4.7 uF effective for DAC supply'
        if '47u / 25V' in v:note='6.3 mm low ESR aluminium, verify height and ripple'
        rows.append([board,' '.join(sorted(refs,key=lambda x:int(re.search(r'\d+',x)[0]))),len(refs),v,sym,fp,note])
    rows.append(['External','LCD',1,'Waveshare 22224','Accessory','','LCD module and cable to J103, map by name'])
    write_csv('BOM.csv',rows)
    rows=[['Core','Panel','Pin','Signal']]
    for a,b,n in [('J1','J101',26),('J2','J102',24)]:
        for i in range(1,n+1):
            assert nodes[a,str(i)]==nodes[b,str(i)]
            rows.append([a,b,i,nodes[a,str(i)]])
    write_csv('Stack.csv',rows)
    assert len(rows)==51
    ntp=sum(r.startswith('TP') for r in parts)
    print('50 mating pins verified,',len(parts)-ntp,'board components,',ntp,'test pads, one external LCD assembly')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    with tempfile.TemporaryDirectory() as work:
        for name in ('Core','Panel'):
            read(name,Path(work))
            pinmap(name=='Panel')
        bom()
