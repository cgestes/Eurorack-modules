"""Read back KiCad XML. Check pins and run ngspice from the actual captured nets.
Run with no options to export fresh XML, ERC, BOM and schematic PDFs.
--xml DIR reuses already exported Core.xml and Fracas.xml for analysis only.
"""
import argparse, csv, math, os, re, runpy, shutil, subprocess
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
import traces
from bambam_paths import HERE, ROOT, project
TEMP=ROOT/'tmp/bambam-a0'
K=os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
LIB=Path(os.environ.get('KICAD_SHARE','/Applications/KiCad/KiCad.app/Contents/SharedSupport'))/'footprints'
QUAD=[(2,3,1),(6,5,7),(9,10,8),(13,12,14)]
VCA=[(2,3,4),(7,6,5),(10,11,12),(15,14,13)]
def csvrows(f):
    with (HERE/f).open() as r:return list(csv.DictReader(r))
def save(f,rows):
    with (HERE/f).open('w',newline='') as h:csv.writer(h,lineterminator='\n').writerows(rows)
def export(name):
    src=project(name)/(name+'.kicad_sch')
    out=HERE/'output/pdf'
    out.mkdir(exist_ok=True,parents=True)
    with (TEMP/(name+'.log')).open('w') as err:
        for args in [['erc','--exit-code-violations','-o',TEMP/(name+'.rpt')],
            ['export','netlist','--format','kicadxml','-o',TEMP/(name+'.xml')],
            ['export','pdf','-o',out/(name+'.pdf')]]:
            subprocess.run([K,'sch',*args,src],check=True,stderr=err,stdout=err)
class Circuit:
    def __init__(self,name,path):
        self.name=name
        t=ET.parse(path/(name+'.xml'))
        self.parts={c.get('ref'):(c.findtext('value'),c.findtext('footprint'),c.find('sheetpath').get('names').strip('/')) for c in t.findall('.//comp')}
        self.nets=defaultdict(dict)
        for node in t.findall('.//net'):
            net=node.get('name')
            assert len(node)>1 or net.startswith('unconnected-'),net
            for contact in node:
                r,pin=contact.get('ref'),contact.get('pin')
                assert pin not in self.nets[r]
                self.nets[r][pin]=net
        self.amps=[(r,*[self.nets[r][str(i)] for i in pins]) for r,(v,_,_) in self.parts.items() if v=='OPA1679' for pins in QUAD]
    def pins(self,ref,*nums):return tuple(self.nets[ref][str(n)] for n in nums)
    def fixed(self):
        for r,(v,fp,pg) in self.parts.items():
            n=self.nets[r]
            lib,foot=fp.split(':')
            file=(ROOT/'hardware' if lib=='Panel' else LIB)/(lib+'.pretty')/(foot+'.kicad_mod')
            pads=set(re.findall(r'\(pad\s+"([^"]+)"',file.read_text()))
            assert pads==set(n),(r,v,pads,set(n))
            if v in ['OPA1679','SSI2164','LM2903B']:
                hi,lo={'OPA1679':(4,11),'SSI2164':(16,9),'LM2903B':(8,4)}[v]
                assert self.pins(r,hi,lo)==('+12A','GND' if lo==4 else '-12A')
                if v=='SSI2164':
                    assert n['8']=='GND' and n['1'].startswith('unconnected-')
                    for i,c,o in VCA:
                        assert any(neg==n[str(o)] and pos=='GND' for _,neg,pos,out in self.amps)
                        assert any(w=='220R' and n[str(i)] in self.nets[t].values() for t,(w,*_) in self.parts.items())
                        assert any(w=='100R' and set(self.nets[t].values())=={n[str(c)],'D_'+n[str(c)]} for t,(w,*_) in self.parts.items())
            if v=='EURO 10':assert list(self.pins(r,*range(1,11)))==['RAW_N']*2+['GND']*6+['RAW_P']*2
            if v in ['SI2307CDS','SI2304DDS']:
                sign='P' if v=='SI2307CDS' else 'N'
                assert self.pins(r,1,2,3)==('GND','/Power/PROT_'+sign,'RAW_'+sign)
            if v=='47u/25V Elec':assert self.pins(r,1,2) in [('+12A','GND'),('GND','-12A')]
            if v=='600R@100MHz':
                assert self.pins(r,1,2) in [('/Power/PROT_P','+12A'),('/Power/PROT_N','-12A')]
            if 'PJ301M12' in fp:
                assert n['S']=='GND'
                if v in ['A_IN','B_IN','C_IN']:assert n['TN']=='LINK_'+v[0]
                elif v=='R':assert n['TN']=='R_NORM'
                elif v.endswith('_OUT') or v=='L_M':assert n['TN'].startswith('unconnected')
                else:assert n['TN']=='GND'
                if n['T'].startswith('TIP_'):
                    assert any(w=='1k' and '1206' in f and n['T'] in self.nets[t].values() for t,(w,f,_) in self.parts.items())
            if v=='B10k' and pg=='Wipers':assert self.pins(r,1,3)==('GND','UI_3V3') and n['2'].startswith('P_')
        for side in ['+12A','-12A']:
            required=sum(v in ['OPA1679','SSI2164'] or (side=='+12A' and v=='LM2903B') for v,_,_ in self.parts.values())
            assert sum(v=='100n' and pg.startswith('Bypass') and self.pins(r,1,2)==(side,'GND') for r,(v,_,pg) in self.parts.items())==required
        seen=set()
        for line in csvrows('Headers.csv'):
            if line['Module']==self.name:
                seen.add((line['Ref'],line['Pin']))
                val=self.nets[line['Ref']][line['Pin']]
                assert line['Net']==('NC' if val.startswith('unconnected-') else val),line
        assert seen=={(r,p) for r,(_,fp,_) in self.parts.items() if fp.startswith('Connector_') for p in self.nets[r]}
        print(self.name, len(self.parts),'references. Footprint pads, power, bypass count, VCA endpoints, jacks and headers checked.')
    def spice(self,sheets,drivers):
        # Include every passive on the specified sheets. Derive each amplifier
        # section from its three physical pin numbers, even for split packages.
        selected={r:v for r,(v,fp,pg) in self.parts.items() if pg in sheets and r[0] in 'RCD' and not r.startswith('RV')}
        nodes=set(x for r in selected for x in self.nets[r].values())
        rows=['BAMBAM A0 extracted network','.model steerd D(Is=3n N=1.8 Rs=1)']
        names={n:'X'+str(j) for j,n in enumerate(sorted(set(n for pins in self.nets.values() for n in pins.values())))}
        names['GND']='0'
        def N(n):return names[n]
        for r,v in selected.items():
            a,b=self.pins(r,1,2)
            if r[0]=='D':rows.append(f'{r} {N(b)} {N(a)} steerd')
            else:
                value=re.sub(r'([Mknp])([0-9]+)$',r'.\2\1',v.split()[0]).replace('M','meg').rstrip('R')
                rows.append(f'{r} {N(a)} {N(b)} {value}')
        for j,(r,neg,pos,out) in enumerate(self.amps):
            if out in drivers or not (out in nodes or neg in nodes):continue
            if out==neg: # Only include followers driven by the extracted network.
                if pos not in nodes:continue
            rows.append(f'B{j} {N(out)} 0 V=9*tanh(100000*(V({N(pos)})-V({N(neg)}))/9)')
        for k,v in drivers.items():rows.append(f'V{k} {N(k)} 0 {v}')
        return rows,N
def run_spice(name,rows,control):
    (TEMP/(name+'.txt')).unlink(missing_ok=True)
    dest=TEMP/(name+'.cir')
    dest.write_text('\n'.join(rows+['.control','set noaskquit','set numdgt=12','set wr_singlescale']+control+['quit','.endc','.end'])+'\n')
    logfile=TEMP/(name+'.log')
    with logfile.open('w') as log:
        subprocess.run(['ngspice','-b',dest],cwd=TEMP,check=True,stdout=log,stderr=log)
    assert 'Error' not in logfile.read_text(),logfile
    return [[float(v) for v in row.split()] for row in (TEMP/(name+'.txt')).read_text().splitlines()]
def folder_test(c):
    rows,N=c.spice(['Knees','Fold','Actuation'],dict.fromkeys(['F_SUM','D_NT1','D_NT2','D_NT3','D_BIAS'],0))
    assert sum(r.startswith('B') for r in rows[1:])==10
    # Park the ten other CV inputs on the same actuation sheet.
    for i,k in enumerate(['FA','FB','FC','GA','GB','GC','F_DR','G_DR','F_HZ','G_HZ']):
        rows.append(f'Vpark{i} {N("D_"+k)} 0 3.3')
    ctrl=[];corners=[]
    for motion in [-1,0,1]:
        t=[.3*(1+.32*motion),.3*(3-.60*motion),.3*(5+.70*motion)]
        for bias in [-.15,0,.15]:
            ctrl.extend([f'alter VD_NT{j+1} {-v*1.01}' for j,v in enumerate(t)])
            ctrl += [f'alter VD_BIAS {bias*1.005}','dc VF_SUM -7.2 7.2 .005',f'wrdata Folder.txt v({N("F_RAW")}) v({N("PART")})','set appendwrite','destroy all']
            corners.append((t,bias))
    data=run_spice('Folder',rows,ctrl)
    assert len(data)==9*2881,len(data)
    err=peak=0
    for i,(x,y,part) in enumerate(data):
        t,b=corners[i//2881]
        def H(k):return max(0,x+b-k)-max(0,-x-b-k)
        err=max(err,abs(y-(x-2*H(t[0])+2*H(t[1])-2*H(t[2]))))
        peak=max(peak,abs(part))
    assert err<.005 and peak<8,(err,peak)
    print(f'Folder: {len(data)} DC points, worst error {1000*err:.3f} mV, intermediate peak {peak:.3f} V.')
def matrix_test(c):
    src={'DRY_A_N':-1.8,'DRY_B_N':-2.6,'DRY_C_N':1.2,'CLEAN_N':-.5,'LINK_F':.8,'LINK_G':.2,'SIDE_N':0}
    mid=(1.8+2.6-1.2+.5+.8+.2)*10/40.2
    for mono in [False,True]:
        rows,N=c.spice(['Matrix','Outputs'],src)
        name='FoldDown' if mono else 'Stereo'
        if mono:rows.append('Rcontact '+N('TIP_R')+' '+N('R_NORM')+' 0.01')
        rows.append('Rload '+N('TIP_L_M')+' 0 100k')
        if not mono:rows.append('Rright '+N('TIP_R')+' 0 100k')
        ctrl=['dc VSIDE_N -4 4 .05','wrdata '+name+'.txt '+' '.join('v('+N(n)+')' for n in ['MID','TIP_L_M','TIP_R'])]
        data=run_spice(name,rows,ctrl)
        assert len(data)==161
        err=0
        for x,m,l,r in data:
            err=max(err,abs(m-mid),abs(l*1.01-(mid if mono else mid-.5*x)))
            if not mono:err=max(err,abs(r*1.01-(mid+.5*x)))
        assert err<.002,err
        print(f'{name}: 161 points into 100k, max error corrected for output divider {err*1000:.3f} mV.')
def harness(core,fx):
    for c,expected in [(core,['TX_A','TX_B','TX_C','GND','TX_EA','TX_EB','RX_F','RX_G','FX_REF']),
                       (fx,['RX_A','RX_B','RX_C','CORE_REF','RX_EA','RX_EB','TX_F','TX_G','GND'])]:
        link=next(r for r,(v,*_) in c.parts.items() if v=='LINK 20')
        assert c.pins(link,*range(1,18,2))==tuple(expected)
        assert c.pins(link,*range(2,21,2))==('GND',)*10 and c.nets[link]['19'].startswith('unconnected')
        print(c.name,link,'rear 2x10 pin map verified')
def strike_test(c):
    # Extract the selected signal path including both pulse buffers, six
    # resonator amplifiers and first input loads. Model the default shunts.
    assert c.pins('J131',*range(1,7))==('D_TRIG','D_TRIG','PING_A','PING_B','TIMER_A','TIMER_B')
    assert c.pins('J132',*range(1,7))==('RING_A','RING_B','SRC_A','SRC_B','DAC_A','DAC_B')
    rows,N=c.spice(['Strike','Rings'],{'D_TRIG':'PULSE(0 3.3 1m 2u 2u 2m 1)'})
    assert sum(r.startswith('B') for r in rows[1:])==8
    for j in ('J131','J132'):
        for i in [1,2]:
            a,b=c.pins(j,i,i+2)
            rows.append(f'R{j}_{i} {N(a)} {N(b)} 0.01')
    for k in 'AB':
        [(r,v)]=[(r,v) for r,(v,_,pg) in c.parts.items() if pg=='Stems' and 'SRC_'+k in c.nets[r].values()]
        assert v=='20k'
        rows.append(f'{r} {N("SRC_"+k)} 0 {v}')
    data=run_spice('Strike',rows,['tran 10u 300m','wrdata Strike.txt '+' '.join('v('+N(n)+')' for n in ('SRC_A','SRC_B','QUAD_A','QUAD_B'))])
    assert len(data)>29000 and max(abs(v) for row in data for v in row[1:])<5
    for i,(k,f,tau) in enumerate([('A',159.15,22),('B',49.12,100)],1):
        up=[t for (t,*x),(u,*y) in zip(data,data[1:]) if t>.004 and x[i-1]<0<=y[i-1] and t<.001*tau*3]
        hz=(len(up)-1)/(up[-1]-up[0])
        peak=max(row[i] for row in data)
        a,b=[max(r[i] for r in data if up[j]<=r[0]<up[j+1]) for j in [0,-2]]
        decay=1000*(up[-2]-up[0])/math.log(a/b)
        print(f'Strike {k}: {hz:.2f} Hz, {peak:.3f} V first peak, {decay:.2f} ms decay constant.')
        assert abs(hz/f-1)<.01 and abs(decay/tau-1)<.03 and 2<peak<4

def bom(circuits):
    candidates=runpy.run_path(str(ROOT/'mixers/shared/tools/board/parts.py'))['JLC']
    # The shared order uses other devices at the LM2903B and SI2304DDS sites.
    # Require explicit candidates for this build instead of copying those substitutions.
    fixed={
        'SI2304DDS':('C56372','SI2304DDS-T1-GE3','N-channel. Check rail reversal at both polarity extremes'),
        'LM2903B':('C2868210','LM2903BIDGKR','VSSOP-8. B grade'),
        'SSI2164':('','SSI2164S','Class AB. Fit by hand'),
        '1N4148W':('','1N4148W-7-F','Diodes Inc. Pin 1 cathode'),
        'EC11E':('','Alps EC11E15244G1','Push encoder. Check detents, case tabs, shaft and panel height'),
        '6mm push':('C51927206','CAX TS-6645DD6x6x13','Momentary NO. Validate height and LED guide'),
        'PJ301M12':('','Thonkiconn WQP518MA','Switched mono. Check sleeve, tip and normal'),
        '20M':('','RC0402JR-0720ML','5% integrator leak. Keep clean'),
        '10n C0G':('','C0603C103F3GACTU','1% C0G 25 V. Match resonator pairs'),
        '2n C0G':('','C0603C202G1GACTU','2% C0G 100 V. Measure and pair by filter'),
        '18n':('','CC0402KRX7R8BB183','25 V X7R. Check tone response'),
        '1n C0G':('','CC0402JRNPO9BN102','50 V C0G'),
    }
    groups=defaultdict(lambda:defaultdict(list))
    for c in circuits:
        for r,(v,fp,pg) in c.parts.items():
            if r.startswith('TP'):continue
            if r.startswith('SW'):v='6mm push'
            if 'PJ301M12' in fp:v='PJ301M12'
            if 'PinHeader_' in fp:v=fp.split('_2x')[1][:2]+' pairs'
            groups[v,fp][c.name].append(r)
    rows=[['Value','Candidate or selection rule','JLC candidate','Assembly','Core','Fracas','Total','Footprint','Notes','Core refs','Fracas refs']]
    for (v,fp),refs in sorted(groups.items(),key=lambda x:(x[0][1],x[0][0])):
        part=fp.split(':')[1]
        method='SMD candidate'
        code,mpn=candidates.get((v,part),('',''))
        note=''
        if v in fixed:code,mpn,note=fixed[v]
        if part.startswith('PinHeader_'):
            mpn='Samtec TSW-1'+v[:2]+'-07-G-D'
            note='2.54 mm. Select mating socket and stack after coupon'
        if part.startswith('IDC-'):
            mpn='Keyed 2x'+part.split('_2x')[1][:2]+' vertical IDC 2.54 mm'
            note='Mark pin 1. Check shroud and cable exit'
        if part=='Alpha_T18_single':
            mpn='Alpha RD901F-40 T18 '+v
            note='9 mm vertical. Check 9.60 mm bracket spacing and taper'
        if part.startswith('R_1206'):
            assert v=='1k'
            code,mpn,note='C4410','1206W4F1001T5E','1% 0.25 W output. Check hot derating'
        if part.startswith('R_0402') and v!='20M':
            precise=v in ['4k99','10k','20k','40k2','100k','88k7','82k']
            if not mpn:mpn=('Yageo RT0402B ' if precise else 'Yageo RC0402F ')+v
            note='0.1% thin film' if precise else '1% or better'
        if part.startswith(('PinHeader','IDC-','Alpha','Rotary','PJ301','SW_PUSH')):method='Hand THT'
        if v=='SSI2164':method='Hand SMD'
        assert mpn,(v,fp)
        a,b=[refs[m] for m in ['Core','Fracas']]
        rows.append([v,mpn,code,method,len(a),len(b),len(a+b),fp,note,' '.join(a),' '.join(b)])
    save('BOM.csv',rows)
    for i,c in enumerate(circuits):
        assert sum(row[4+i] for row in rows[1:])==sum(not r.startswith('TP') for r in c.parts)
    print('BOM',len(rows)-1,'lines',sum(row[6] for row in rows[1:]),'fitted parts excluding bare test pads')
    controls=csvrows('Controls.csv')
    assert len(controls)==len({(r['Module'],r['Function']) for r in controls})==92
    for c in circuits:
        devices={r for r,(v,fp,_) in c.parts.items() if r.startswith(('SW','RV','EN')) or 'PJ301M12' in fp}
        assert devices=={row['Ref'] for row in controls if row['Module']==c.name}

def allocation():
    # Order within each named header is the converter or controller channel order.
    # Use the same wiring file as the electrical readback.
    pins=csvrows('Headers.csv')
    rows=[['Module','Header','Pin','Net','Candidate','Channel','Interface at header']]
    def assign(module,connectors,device,count,spec,first=0):
        nets=[p for j in connectors.split() for p in pins if p['Module']==module and p['Ref']==j and p['Net'] not in ['GND','NC']]
        assert len(nets)==count,(module,connectors)
        for i,p in enumerate(nets):
            # Keep the manual strike off the I2C bus and avoid output-only GPA7/GPB7.
            target=('Teensy 4.1 direct Hit',0) if p['Net']=='K_HIT' else (device,i+first)
            if device.startswith('MCP23017') and p['Net'].startswith('K_'):
                assert not target[0].startswith('MCP23017') or target[1] not in (7,15)
            rows.append([module,p['Ref'],p['Pin'],p['Net'],*target,spec(i) if callable(spec) else spec])
    for m,n,pots,wipers,keys,leds in [('Core',15,'J102 J103',22,'J105','J106'),('Fracas',6,'J502',7,'J504','J505')]:
        assign(m,pots,'MCP3208 bank',wipers,'Wiper 0..3.3 V. Bank index = channel // 8')
        assign(m,keys,'MCP23017 #1',n,'Input pull-up. Active low')
        assign(m,leds,'MCP23017 #2' if n>8 else 'MCP23017 #1',n,'Output active high',0 if n>8 else 8)
    assign('Core','J133','Teensy 4.1 output timer',2,'3.3 V positive pulse 2 ms. Logical index only')
    assign('Core','J107','Teensy 4.1 GPIO group',15,'Input pull-up. Logical index only')
    assign('Core','J120','Teensy 4.1 timer group',2,'3.3 V rising edge. Logical index only')
    assign('Core','J117','ADS8688A bank',9,'Bipolar +/-10 V. Bank index = channel // 8')
    assign('Fracas','J511 J513','ADS8688A',7,lambda i:'Bipolar +/-10 V' if i<5 else '0..3.3 V timing reference')
    assign('Core','J123','PCM3168A DAC',5,'Via differential receiver and reconstruction filter. +/-4 V peak',1)
    assign('Core','J124','PCM3168A ADC',6,'Bipolar monitor via attenuator, bias and ADC filter',1)
    assign('Core','J125 J122','DAC81416',10,lambda i:'0..3.3 V increasing attenuation' if i<8 else '0..3.3 V timing reference')
    assign('Fracas','J514 J515','DAC81416',14,lambda i:'0..3.3 V gain or tuning' if i<10 else 'Bipolar command. Use +/-2.5 V range')
    assert {tuple(row[0:3]) for row in rows[1:]}=={(p['Module'],p['Ref'],p['Pin']) for p in pins if p['Header'] not in ['LINK 20','UI REF','EURO 10','HIT SEL','SOURCE SEL'] and p['Net'] not in ['GND','NC']}
    assert len({(r[0],r[4],r[5]) for r in rows[1:]})==len(rows)-1
    save('Controller.csv',rows)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--xml',type=Path)
    args=parser.parse_args()
    TEMP.mkdir(exist_ok=True,parents=True)
    circuits=[]
    for name in ['Core','Fracas']:
        if not args.xml:export(name)
        c=Circuit(name,args.xml or TEMP)
        c.fixed();circuits.append(c)
    harness(*circuits)
    folder_test(circuits[1]);matrix_test(circuits[0])
    bom(circuits);allocation()
    strike_test(circuits[0])
    traces.draw(TEMP,HERE/"output/traces.svg")
    return circuits
if __name__=='__main__':main()
