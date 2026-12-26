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
      S0 S1 S2 KEY_N LED1 LED2 LED3 LED4 GND GND ADC_A ADC_B GND REF3''')
    expect('J'+str(start+1),'TRIG1 GND TRIG2 GND TRIG3 GND TRIG4 GND OUT1 GND OUT2 GND OUT3 GND OUT4 GND')
    tp=('GND 3V3 REF3 BIAS_IN CV1 CV2 CV3 CV4 ADC_A ADC_B KEY_N LCD_CS_N' if front else
        'GND +12A -12A REG5 VSYS 3V3 REF3 BIAS_OUT DAC1 DAC2 DAC3 DAC4')
    for i,net in enumerate(tp.split(),start):expect(f'TP{i}',net)
    if not front:
        expect('J3','NEG_IN NEG_IN GND GND GND GND GND GND POS_IN POS_IN')
        expect('D1','+12A POS_IN')
        expect('D2','NEG_IN -12A')
        expect('D3','VSYS REG5')
        for n in range(1,4):val(f'D{n}','SS14')
        expect('U1','+12A GND REG5')
        expect('U2','REF3 GND GND')
        expect('R1','3V3 REF3');val('R1','330R')
        for i,v in enumerate(['+12A','+12A','-12A','-12A','+12A','REG5','VSYS','3V3','3V3','3V3','3V3','3V3'],1):
            expect(f'C{i}',v+' GND' if i!=4 else 'GND -12A')
        expect('A1','''EDGE1_N EDGE2_N GND EDGE3_N EDGE4_N LED1 LED2 GND LED3 LED4
            LCD_DC CS_DRV GND CLK_DRV DIN_DRV ENC_A ENC_B GND KEY_N ENC_SW
            DAC34_N DAC12_N GND SCK_SRC SDI_SRC S0 S1 GND S2 NC
            ADC0 ADC1 GND LCD_RST_N REF3 3V3 NC GND VSYS NC''')
        expect('U3','3V3 DAC12_N DAC_SCK DAC_SDI GND DAC2 GND DAC1')
        expect('U4','3V3 DAC34_N DAC_SCK DAC_SDI GND DAC4 GND DAC3')
        for i,path in enumerate(['3V3 DAC12_N','3V3 DAC34_N','SCK_SRC DAC_SCK','SDI_SRC DAC_SDI','CLK_DRV LCD_SCK','DIN_DRV LCD_DIN','CS_DRV LCD_CS_N','3V3 CS_DRV','3V3 LCD_RST_N','3V3 KEY_N','S0 GND','S1 GND','S2 GND','ADC_A ADC0','ADC_B ADC1'],2):
            expect(f'R{i}',path)
        for i in range(4):
            ch=i+1
            base=f'!b{ch}'
            expect(f'Q{ch}',base+f' GND EDGE{ch}_N')
            val(f'Q{ch}','MMBT3904')
            expect(f'D{i+4}',base+' GND')
            expect(f'R{31+3*i}',f'TRIG{ch} '+base)
            expect(f'R{32+3*i}',base+' GND')
            expect(f'R{33+3*i}',f'3V3 EDGE{ch}_N')
        expect('C18','+12A GND');expect('C19','-12A GND')
    else:
        expect('J103','3V3 GND LCD_DIN LCD_SCK LCD_CS_N LCD_DC LCD_RST_N 3V3')
        expect('SW105',dict(A='ENC_A',B='ENC_B',C='GND',S1='ENC_SW',S2='GND',MP='GND'))
        for i,line in enumerate(('ENC_A','ENC_B','ENC_SW'),101):
            expect(f'R{i}','3V3 '+line);val(f'R{i}','2k2')
        expect('U101','LEVEL1 LEVEL3 ADC_A LEVEL4 LEVEL2 GND GND GND S2 S1 S0 RATE4 RATE1 RATE2 RATE3 3V3')
        expect('U102','CV1 CV3 ADC_B CV4 CV2 GND GND GND S2 S1 S0 SHAPE4 SHAPE1 SHAPE2 SHAPE3 3V3')
        expect('U103','GND GND KEY_N GND GND GND GND GND S2 S1 S0 /Interface/KEY4 /Interface/KEY1 /Interface/KEY2 /Interface/KEY3 3V3')
        for i in (113,114,115,116,117,123,124):expect(f'C{i}','3V3 GND')
        for i in range(4):
            ch=i+1
            expect(f'SW{101+i}',f'GND /Interface/KEY{ch}')
            expect(f'R{104+i}',f'LED{ch} !led{ch}')
            expect(f'D{101+i}',f'GND !led{ch}')
            for j,sig in enumerate(['RATE','SHAPE','LEVEL']):
                n=101+4*j+i
                expect(f'RV{n}',f'GND {sig}{ch} REF3')
                val(f'RV{n}','B100k')
                expect(f'C{n}',f'{sig}{ch} GND')
            expect(f'J{121+i}',dict(S='GND',TN=f'TRIG{i}' if i else 'GND',T=f'TRIG{ch}'))
            expect(f'J{131+i}',dict(S='GND',TN='NC',T=f'OUT{ch}'))
            expect(f'J{111+i}',dict(S='GND',TN='GND',T=f'!jack{ch}'))
    amp='U104' if front else 'U5'
    bias='BIAS_IN' if front else 'BIAS_OUT'
    upper=120 if front else 29
    expect(f'R{upper}','REF3 '+bias);val(f'R{upper}','15k40.1%' if front else '24k30.1%')
    expect(f'R{upper+1}',bias+' GND');val(f'R{upper+1}','10k0.1%')
    expect('C122' if front else 'C17',bias+' GND')
    expect(amp,{4:'3V3' if front else '+12A',11:'GND' if front else '-12A'})
    for i,(o,m,p) in enumerate([(1,2,3),(7,6,5),(8,9,10),(14,13,12)]):
        ch=i+1
        minus,out=f'!sum{ch}',f'!drive{ch}'
        expect(amp,{o:out,m:minus,p:bias})
        rin,rf,rs=[f'R{j+3*i}' for j in ([108,109,110] if front else [18,17,19])]
        cf=f'C{(118 if front else 13)+i}'
        expect(rin,('!jack' if front else 'DAC')+str(ch)+' '+minus)
        expect(rf,minus+' '+out)
        expect(cf,minus+' '+out)
        expect(rs,out+' '+('CV' if front else 'OUT')+str(ch))
        val(rin,'100k0.1%' if front else '10k0.1%')
        val(rf,'27k0.1%' if front else '60k40.1%')
        val(cf,'2n2C0G' if front else '470pC0G')
        val(rs,'100R' if front else '1k0.5W')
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
        note={'OPA1679':'OPA1679IPWR','TLV9064':'TLV9064IDR','Pot':'Alpha 9 mm T18 single linear',
              'Lamp':'Amber 3 mm high efficiency, K = pad 1','Key':'6 mm momentary NO, check cap height',
              'HC4051':'Nexperia 74HC4051D, SO16','MMBT3904':'MMBT3904LT1G, B E C = 1 2 3',
              'Jack':'Thonkiconn, switched mono','OutJack':'Thonkiconn, switched mono',
              'IDC5':'Shrouded, pin 1 = -12V','Schottky':'Fit, band at pin 1','SchottkyR':'Fit, band at pin 1',
              'R':'1% unless shown, check dissipation','RV':'1% unless shown',
              'C':'C0G 25V or higher','CV':'X7R, 16V unless indicated, check effective C',
              'CPV':'Positive on 1','CPVN':'Positive on 1 (ground)'}.get(sym,'')
        if '0.5W' in v:note='1210 high power, at least 0.5 W, 1%, verify derating'
        rows.append([board,' '.join(sorted(refs,key=lambda x:int(re.search(r'\d+',x)[0]))),len(refs),v,sym,fp,note])
    rows.append(['External','LCD',1,'Waveshare 22224','Accessory','','LCD module and cable to J103, map by name'])
    write_csv('BOM.csv',rows)
    rows=[['Core','Panel','Pin','Signal']]
    for a,b,n in [('J1','J101',26),('J2','J102',16)]:
        for i in range(1,n+1):
            assert nodes[a,str(i)]==nodes[b,str(i)]
            rows.append([a,b,i,nodes[a,str(i)]])
    write_csv('Stack.csv',rows)
    print('42 mating pins verified,',len(parts)-24,'board components, 24 test pads, one external LCD assembly')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    with tempfile.TemporaryDirectory() as work:
        for name in ('Core','Panel'):
            read(name,Path(work))
            pinmap(name=='Panel')
        bom()
