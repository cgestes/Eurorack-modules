"""Explicit circuit and mechanical definitions for the MODUL.ARCORE prototypes."""
from pathlib import Path
import json
import math
import cad_schema as sch
from sexp import parse, dump, children, child, Atom

ROOT = Path(__file__).resolve().parents[1]
FP = dict(sch.FP, POT='Arcore:Alpha_RD901F_A1848', JACK='Arcore:Thonkiconn_PJ301M12',
          SWITCH='Arcore:Toggle_SPDT_4.7mm', TRIM='Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical',
          BJT='Package_TO_SOT_SMD:SOT-23', JFET='Package_TO_SOT_SMD:SOT-23',
          LED3='LED_THT:LED_D3.0mm', BILED='LED_THT:LED_D5.0mm',
          TL072='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
          TL074='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
          LM13700='Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',
          CMOS='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
          BBD='Package_DIP:DIP-8_W7.62mm_Socket',
          TP='TestPoint:TestPoint_Pad_D1.0mm')
LIB = {'R':'Device:R', 'C':'Device:C', 'D':'Device:D', 'Z':'Device:D_Zener',
       'LED':'Device:LED','LED3':'Device:LED','BILED':'Device:LED_Dual_Bidirectional',
       'POT':'Device:R_Potentiometer','TRIM':'Device:R_Potentiometer',
       'JACK':'Connector_Audio:AudioJack2_SwitchT','SWITCH':'Switch:SW_SPDT',
       'POWER':'Connector_Generic:Conn_02x05_Odd_Even','SCHOTTKY':'Device:D_Schottky',
       'JFET':'Device:Q_NJFET_DSG','TP':'Connector:TestPoint'}

def output_ratings(parts, output_nets):
    """Keep the resistor value electrical; lock the short-circuit assembly rating."""
    for part in parts.values():
        nets=set(part['pins'].values())
        if part.get('kind')=='R' and part['value']=='1k' and 'GND' not in nets and nets & output_nets:
            part.update(power_rating_w=.5, manufacturer_part_number='CRCW08051K00FKEAHP')

class Circuit:
    def __init__(self,slug,title,hp,width,credit='Andrew Fitch / Nonlinearcircuits'):
        self.slug,self.title,self.hp,self.width,self.credit=slug,title,hp,width,credit
        self.parts={};self.units=[];self.controls=[];self.notes=[];self.centres={}
        self.rseq=900;self.cseq=900
        self.board=[.7,9.25,width-1.4,110] # 110 mm standard height, centred on the 128.5 mm panel.
        self.power_connector={}
        self.group='Power'

    def add(self,kind,ref,value,nets,group=None,unit=1,lib=None,fp=None,description='',dnp=False):
        group=group or self.group
        lib=lib or LIB.get(kind,'Amplifier_Operational:'+kind)
        fp=fp or FP[kind]
        nets={str(k):v for k,v in nets.items()}
        if ref not in self.parts:
            self.parts[ref]={'kind':kind,'value':value,'footprint':fp,'lib':lib,'pins':{},'group':group,'description':description,'dnp':dnp}
        part=self.parts[ref]
        for pin,net in nets.items():
            if pin in part['pins']: assert part['pins'][pin]==net,(ref,pin)
        part['pins'].update(nets)
        self.units.append({'ref':ref,'lib':lib,'unit':unit,'nets':nets,'group':group})
        return ref

    def r(self,n,value,a,b,group=None):
        return self.add('R',f'R{n}',value,{'1':a,'2':b},group)
    def c(self,n,value,a,b,group=None):
        return self.add('C',f'C{n}',value,{'1':a,'2':b},group)
    def d(self,n,a,k,value='1N4148W',group=None):
        return self.add('Z' if value.startswith('BZT') else 'D',f'D{n}',value,{'1':k,'2':a},group)
    def op(self,ref,unit,plus,minus,out,model='TL072',group=None):
        ps={1:(3,2,1),2:(5,6,7),3:(10,9,8),4:(12,13,14)}[unit]
        return self.add(model,ref,model,dict(zip(ps,(plus,minus,out))),group,unit)
    def ota(self,ref,half,plus,minus,out,bias,group=None):
        ps=(3,4,5,1,2) if half=='A' else (14,13,12,16,15)
        return self.add('LM13700',ref,'LM13700',dict(zip(ps,(plus,minus,out,bias,None))),group,3 if half=='A' else 1)
    def bjt(self,n,pnp,b,e,c,group=None):
        typ='BC857' if pnp else 'BC847'
        return self.add('BJT',f'Q{n}',typ,{'1':b,'2':e,'3':c},group,lib='Transistor_BJT:'+typ)
    def pot(self,ref,value,ccw,wiper,cw,x,y,label,group=None):
        self.add('POT',ref,value,{'1':ccw,'2':wiper,'3':cw},group)
        self.controls.append({'ref':ref,'kind':'pot','x':x,'y':y,'label':label,'hole':7.5})
    def jack(self,ref,net,x,y,label,normal=None,output=False,group=None,open_switch=False):
        # Unpatched inputs are grounded unless the source leaves the switch contact open.
        self.add('JACK',ref,label,{'T':net,'TN':None if output or open_switch else (normal or 'GND'),'S':'GND'},group)
        self.controls.append({'ref':ref,'kind':'jack','x':x,'y':y,'label':label,'hole':6.4,'output':output})
    def led(self,ref,net,x,y,bipolar=True,negative=False,group=None):
        typ='BILED' if bipolar else 'LED3'
        pins={'1':'GND','2':net} if not negative else {'1':net,'2':'GND'}
        self.add(typ,ref,'5mm RED/GREEN 2-PIN' if bipolar else '3mm RED',pins,group)
        self.controls.append({'ref':ref,'kind':'led','x':x,'y':y,'label':'','hole':5.2 if bipolar else 3.2})
    def switch(self,ref,a,common,b,x,y,label,three=False,group=None):
        self.add('SWITCH',ref,'ON-OFF-ON' if three else 'ON-ON',{'1':a,'2':common,'3':b},group)
        self.controls.append({'ref':ref,'kind':'switch','x':x,'y':y,'label':label,'hole':6.5})
    def trim(self,ref,value,ccw,wiper,cw,group=None):
        return self.add('TRIM',ref,value,{'1':ccw,'2':wiper,'3':cw},group)

    def power(self):
        self.add('POWER','J1','EURORACK 10', {i:'RAW_N' if i<3 else 'RAW_P' if i>8 else 'GND' for i in range(1,11)},'Power')
        self.add('SCHOTTKY','D901','SS14',{'1':'+12V','2':'RAW_P'},'Power')
        self.add('SCHOTTKY','D902','SS14',{'1':'RAW_N','2':'-12V'},'Power')
        self.c(901,'10u 25V','+12V','GND','Power');self.c(902,'10u 25V','-12V','GND','Power')
        self.cseq=910

    def finish(self):
        """Complete all amplifier units and provide local bypassing explicitly."""
        self.power()
        for ref,p in list(self.parts.items()):
            typ=p['kind']
            if typ in ('TL072','TL074'):
                np=2 if typ=='TL072' else 4
                for u in range(1,np+1):
                    if not any(z['ref']==ref and z['unit']==u for z in self.units):
                        self.op(ref,u,'GND',ref+'_IDLE',ref+'_IDLE',typ,'Unused amplifiers')
                pins={'4':'-12V','8':'+12V'} if typ=='TL072' else {'4':'+12V','11':'-12V'}
                self.add(typ,ref,typ,pins,'Power',np+1)
            elif typ=='LM13700':
                self.add(typ,ref,typ,{'6':'-12V','11':'+12V'},'Power',5)
                self.add(typ,ref,typ,{'7':'GND','8':None},'Power',4)
                self.add(typ,ref,typ,{'10':'GND','9':None},'Power',2)
            elif typ=='CMOS':
                self.add('CMOS',ref,'CD40106B',{'7':'GND','14':'+5V'},'Power',7,lib='4xxx:40106')
            elif typ=='LOGIC':
                # The builder supplies the exact device's power unit/pin map.
                # These 4000B-series parts run from the protected positive rail.
                assert '+12V' in p['pins'].values() and 'GND' in p['pins'].values(),ref
            else: continue
            rails=('+5V',) if typ=='CMOS' else ('+12V',) if typ=='LOGIC' else ('+12V','-12V')
            for rail in rails:
                self.cseq+=1;rr=self.c(self.cseq,'100n',rail,'GND','Power')
                self.parts[rr]['near']=ref
        output_ratings(self.parts,{self.parts[c['ref']]['pins']['T'] for c in self.controls
                                  if c['kind']=='jack' and c.get('output')})

    def write(self):
        root=ROOT/self.slug
        for folder in ('electronics','panel','preview','validation','output/pdf','output/fabrication'):(root/folder).mkdir(parents=True,exist_ok=True)
        sch.ROOT=root;sch.OUT=root/'electronics';sch.PROJECT=self.slug;sch.CREDIT=self.credit;sch.PARTS={}
        overview=sch.Sheet(self.slug,self.title+' / OVERVIEW','');overview.path='/'+overview.id
        overview.note(self.title,20,20,4)
        overview.note(f'MODUL.ARCORE / {self.hp} HP / A0 ENGINEERING PROTOTYPE',20,29,1.5)
        overview.note('Named nodes connect across sheets. Source circuits are credited below.\nFit, power-up and audio are not yet bench verified.',20,39,1.1)
        groups=list(dict.fromkeys(z['group'] for z in self.units))
        page=2
        for group in groups:
            blocks=[u for u in self.units if u['group']==group]
            for partno,start in enumerate(range(0,len(blocks),35),1):
                name='sheet-'+str(page)
                sheetid=sch.uid(name+'-instance')
                sheet=sch.Sheet(name,self.title+' / '+group.upper(),f'/{overview.id}/{sheetid}')
                sheet.note(self.title+' / '+group.upper(),20,17,2)
                connected=False
                if self.slug in ('beat-freqs','bindubba','divide-and-conquer'):
                    from rhythm_schematic import draw as draw_rhythm
                    connected=draw_rhythm(sheet,self,blocks[start:start+35],group)
                if connected:
                    sheet.note('Connected functional core. Named ports link to other sheets; references match the BOM.',20,25,1)
                elif self.slug=='valmorification' and group=='Slope core':
                    from valmor_schematic import draw
                    sheet.note('Connected current-steering core. Named nodes also connect to the control and output sheets.',20,25,1)
                    draw(sheet,self,blocks[start:start+35])
                else:
                    sheet.note('Named-node schematic. Identical net names connect on every sheet. Component references match the BOM.',20,25,1)
                    for i,u in enumerate(blocks[start:start+35]):
                        p=self.parts[u['ref']];x=50+(i%7)*52;y=48+(i//7)*43
                        sheet.symbol(u['lib'],u['ref'],p['value'],x,y,u['nets'],p['footprint'],unit=u['unit'],desc=p['description'],dnp=p['dnp'])
                sheet.save()
                x=20+((page-2)//8)*125;y=54+((page-2)%8)*24
                overview.items.append(f'''(sheet (at {x} {y}) (size 112 18) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0))
                (uuid "{sheetid}") (property "Sheetname" {sch.q(group+' '+str(partno))} (at {x} {y-1} 0) (effects (font (size 1.2 1.2)) (justify left bottom)))
                (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+19} 0) (effects (font (size 1.1 1.1)) (justify left top)))
                (instances (project "{self.slug}" (path "/{overview.id}" (page "{page}")))))''')
                page+=1
        for k,rail in enumerate(('+12V','GND','-12V')):
            overview.symbol('power:PWR_FLAG',f'#FLG{k+1}','PWR_FLAG',320+30*k,75,{'1':rail})
        overview.note(self.credit,280,105,1.15)
        for i,note in enumerate(self.notes):overview.note(note,280,120+i*13,1.0)
        overview.save()
        for ref,p in self.parts.items():
            meta=sch.PARTS[ref]
            p.update({k:meta[k] for k in ('uuid','path')})
        spec={'slug':self.slug,'name':self.title,'hp':self.hp,'width':self.width,'height':128.5,'board':self.board,'credit':self.credit,'controls':self.controls,'groups':self.centres,'notes':self.notes,'parts':self.parts,'sheet_count':page-1}
        if self.power_connector:spec['power_connector']=self.power_connector
        (root/'design.json').write_text(json.dumps(spec,indent=2)+'\n')
        pro={'meta':{'filename':self.slug+'.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.2,'min_track_width':.25,'min_copper_edge_clearance':.3,'min_hole_clearance':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_silk_clearance':.15,'min_text_thickness':.15},'meta':{'version':2}}},'net_settings':{'classes':[{'name':'Default','clearance':.2,'track_width':.25,'via_diameter':.65,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.25,'diff_pair_gap':.2,'diff_pair_via_gap':.25}],'meta':{'version':3}}}
        (root/'electronics'/f'{self.slug}.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')
        libs={p['footprint'].split(':')[0] for p in self.parts.values()}-{'Arcore'}
        (root/'electronics/fp-lib-table').write_text('(fp_lib_table (version 7)\n(lib (name "Arcore") (type "KiCad") (uri "${KIPRJMOD}/Arcore.pretty") (options "") (descr "Datasheet-derived controls"))\n'+''.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty") (options "") (descr ""))\n' for lib in sorted(libs))+')\n')
        libs={p['lib'].split(':')[0] for p in self.parts.values()}-{'Arcore'}
        custom=''
        if any(p['lib'].startswith('Arcore:') for p in self.parts.values()):
            symbols=[]
            for name in {p['lib'] for p in self.parts.values() if p['lib'].startswith('Arcore:')}:
                import copy
                symbol=copy.deepcopy(sch.CUSTOM_SYMBOLS[name]);symbol[1]=name.split(':')[1];symbols.append(dump(symbol))
            (root/'electronics/Arcore.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "modul_arcore") '+''.join(symbols)+')')
            custom='(lib (name "Arcore") (type "KiCad") (uri "${KIPRJMOD}/Arcore.kicad_sym") (options "") (descr "Datasheet-derived V3207 symbol"))\n'
        (root/'electronics/sym-lib-table').write_text('(sym_lib_table (version 7)\n'+custom+''.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym") (options "") (descr ""))\n' for lib in sorted(libs))+')\n')
        print(self.slug,len(self.parts),'components;',page-1,'sheets')

def bbd_symbol():
    """V3207 pin order from Coolaudio's manufacturer drawing."""
    s='''(symbol "Arcore:V3207" (pin_names (offset 0.5)) (in_bom yes) (on_board yes)
    (property "Reference" "U" (at 0 12.7 0) (effects (font (size 1.27 1.27))))
    (property "Value" "V3207" (at 0 -12.7 0) (effects (font (size 1.27 1.27))))
    (symbol "V3207_0_1" (rectangle (start -10.16 10.16) (end 10.16 -10.16) (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol "V3207_1_1" '''
    pins=[(1,'GND','power_in'),(2,'CP1','input'),(3,'IN','input'),(4,'VGG','input'),(5,'VDD','power_in'),(6,'CP2','input'),(7,'OUT1','output'),(8,'OUT2','output')]
    for i,(n,name,typ) in enumerate(pins):
        x=-12.7 if i<4 else 12.7;y=7.62-5.08*(i%4);a=0 if i<4 else 180
        s+=f'(pin {typ} line (at {x} {y} {a}) (length 2.54) (name "{name}" (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))'
    sch.CUSTOM_SYMBOLS['Arcore:V3207']=parse(s+'))')
