"""Generate four editable KiCad sheets and an explicit component manifest.

Circuit transcription: Andrew Fitch / Nonlinearcircuits Bongo Fury, PDF p.3.
Local labels identify every node; the exported KiCad netlist drives the PCB.
"""
from pathlib import Path
import copy
import json
import math
import os
import uuid
from sexp import parse, dump, child, children, Atom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'electronics'
SHARE = Path(os.environ.get('KICAD_SHARE','/Applications/KiCad/KiCad.app/Contents/SharedSupport'))
PARTS = {}
LIBS = {}

def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/bongo-fury/'+key))
def q(t): return json.dumps(str(t))

def library(name):
    lib, part = name.split(':')
    if lib not in LIBS:
        LIBS[lib] = {n[1]:n for n in children(parse((SHARE/'symbols'/f'{lib}.kicad_sym').read_text()),'symbol')}
    node = copy.deepcopy(LIBS[lib][part])
    ext = child(node,'extends')
    if ext:
        parent = copy.deepcopy(LIBS[lib][ext[1]])
        props = {p[1]:p for p in children(parent,'property')}
        props.update({p[1]:p for p in children(node,'property')})
        node = [Atom('symbol'),part] + [n for n in parent[2:] if not (isinstance(n,list) and n[0]=='property')] + list(props.values())
        for unit in children(node,'symbol'): unit[1] = unit[1].replace(ext[1]+'_',part+'_')
    node[1] = name
    return node

FP = {
 'R':'Resistor_SMD:R_0805_2012Metric',
 'C':'Capacitor_SMD:C_0805_2012Metric',
 'D':'Diode_SMD:D_SOD-123',
 'Z':'Diode_SMD:D_SOD-123',
 'LED':'LED_THT:LED_D5.0mm',
 'POT':'Bongo:Alpha_RD901F_A1848',
 'JACK':'Bongo:Thonkiconn_PJ301M12',
 'U':'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
 'POWER':'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',
 'SCHOTTKY':'Diode_SMD:D_SMA',
}

class Sheet:
    def __init__(self,name,title,path):
        self.name,self.title,self.path = name,title,path
        self.id=uid(name)
        self.items=[]
        self.symbols={}
        self.n=0

    def unique(self):
        self.n+=1
        return uid(f'{self.name}/{self.n}')

    def note(self,text,x,y,size=1.27):
        self.items.append(f'(text {q(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left)) (uuid {q(self.unique())}))')

    def line(self,x,y,x2,y2):
        self.items.append(f'(polyline (pts (xy {x} {y}) (xy {x2} {y2})) (stroke (width 0.254) (type default)) (uuid {q(self.unique())}))')

    def symbol(self,lib,ref,value,x,y,nets,footprint='',unit=1,angle=0,dnp=False,desc=''):
        x,y=round(round(x/1.27)*1.27,5),round(round(y/1.27)*1.27,5)
        self.symbols[lib]=library(lib)
        symid=uid(ref+':'+str(unit))
        if not ref.startswith('#'):
            if ref not in PARTS:
                PARTS[ref]={'value':value,'footprint':footprint,'pins':{},'dnp':dnp,'description':desc,'uuid':symid,'path':self.path}
            PARTS[ref]['pins'].update(nets)
        p=''
        vertical=(lib in ('Device:R','Device:C','Device:R_Potentiometer') and angle==0) or (lib in ('Device:D','Device:D_Zener','Device:LED') and angle==90)
        positions=[('Reference',ref,x+5 if vertical else x,y-1.6 if vertical else y-4.8),('Value',value,x+5 if vertical else x,y+1.6 if vertical else y+4.8),('Footprint',footprint,x,y),('Datasheet','',x,y),('Description',desc,x,y)]
        for key,val,px,py in positions:
            hide=' (hide yes)' if key not in ('Reference','Value') or ref.startswith('#') else ''
            p+=f'(property {q(key)} {q(val)} (at {px} {py} {angle}){hide} (effects (font (size 1.0 1.0))'+(' (justify left)' if vertical else '')+'))\n'
        self.items.append(f'''(symbol (lib_id {q(lib)}) (at {x} {y} {angle}) (unit {unit})
          (in_bom {'no' if ref.startswith('#') else 'yes'}) (on_board yes) (dnp {'yes' if dnp else 'no'}) (uuid {q(symid)}) {p}
          (instances (project "bongo-fury" (path {q(self.path)} (reference {q(ref)}) (unit {unit})))) )''')
        for sub in children(self.symbols[lib],'symbol'):
            un=int(sub[1].split('_')[-2])
            if un not in (0,unit): continue
            for pin in children(sub,'pin'):
                num=child(pin,'number')[1]
                if num not in nets: continue
                px,py,pa=map(float,child(pin,'at')[1:])
                a=math.radians(angle)
                sx=round(x+px*math.cos(a)-py*math.sin(a),5)
                sy=round(y-px*math.sin(a)-py*math.cos(a),5)
                net=nets[num]
                if net is None:
                    self.items.append(f'(no_connect (at {sx} {sy}) (uuid {q(self.unique())}))')
                    continue
                a=math.radians(pa+angle)
                ex,ey=round(sx-3.81*math.cos(a),5),round(sy+3.81*math.sin(a),5)
                self.items.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {q(self.unique())}))')
                globalnet=net in ('GND','+12V','-12V')
                tag='global_label' if globalnet else 'label'
                shape=' (shape input)' if globalnet else ''
                # Vertical pins use vertical labels, all labels point away from the pin.
                la=0
                justify='right bottom' if ex<sx-.01 else 'left bottom'
                self.items.append(f'({tag} {q(net)} (at {ex} {ey} {la}){shape} (effects (font (size 0.9 0.9)) (justify {justify})) (uuid {q(self.unique())}))')

    def save(self):
        text=f'''(kicad_sch (version 20250114) (generator "bongo_fury_generator")
        (uuid {q(self.id)}) (paper "A3")
        (title_block (title {q(self.title)}) (date "2026-12-21") (rev "A0 prototype") (company "MODUL.ARCORE")
          (comment 1 "Circuit: Andrew Fitch / Nonlinearcircuits. New PCB and panel: MODUL.ARCORE."))
        (lib_symbols {' '.join(dump(s) for s in self.symbols.values())})
        {' '.join(self.items)}
        (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
        (OUT/f'{self.name}.kicad_sch').write_text(text)

def voice(i,root):
    sheetuuid=uid('sheet'+str(i))
    s=Sheet(f'voice-{i}',f'BONGO FURY / VOICE {i}',f'/{root.id}/{sheetuuid}')
    def add(kind,n,val,x,y,nets,angle=0):
        prefix={'R':'R','C':'C','D':'D','Z':'D','LED':'D','POT':'RV','JACK':'J','U':'U'}[kind]
        lib={'R':'Device:R','C':'Device:C','D':'Device:D','Z':'Device:D_Zener','LED':'Device:LED','POT':'Device:R_Potentiometer','JACK':'Connector_Audio:AudioJack2_SwitchT','U':'Amplifier_Operational:TL072'}[kind]
        ref=f'{prefix}{i*100+n}'
        fp='Resistor_SMD:R_1206_3216Metric' if kind=='R' and n==12 else 'Bongo:D_SOD-123_NoPaste' if kind=='Z' and i==3 else FP[kind]
        s.symbol(lib,ref,val,x,y,nets,fp,angle=angle,dnp=kind=='Z' and i==3)
        return ref
    s.note(f'{i:02} / THREE IDENTICAL TWIN-T VOICES',18,17,2)
    s.note('Every named node connects within this sheet. Power labels connect across sheets.',18,23,1)
    for text,x,y in [('TRIGGER / EDGE SHAPER',18,33),('RESONATOR / FEEDBACK',115,33),('OUTPUT / OPTIONAL LIMITER',218,33),('MANUAL FREQUENCY + CV',18,118),('TIMING NETWORK',115,118)]:
        s.note(text,x,y,1.3);s.line(x,y+3,x+68,y+3)
    add('JACK',1,'TRIG',24,51,{'T':'TRIG','TN':'GND','S':'GND'})
    add('R',1,'10k',65,51,{'1':'TRIG','2':'LP'},90)
    add('R',2,'100k',24,78,{'1':'LP','2':'GND'})
    add('C',1,'100n',60,78,{'1':'LP','2':'GND'})
    add('C',2,'10n',87,51,{'1':'LP','2':'EDGE'},90)
    add('D',1,'1N4148W',87,78,{'1':'EDGE','2':'GND'},90)
    add('D',2,'1N4148W',60,101,{'1':'RECT','2':'EDGE'})
    add('R',3,'100k',125,51,{'1':'RECT','2':'SUM'},90)
    ref=add('U',1,'TL072',156,75,{'1':'OSC','2':'SUM','3':'GND'})
    s.symbol('Amplifier_Operational:TL072',ref,'TL072',241,75,{'5':'GND','6':'AMP_IN','7':'AMP_OUT'},FP['U'],unit=2)
    add('R',4,'75k',155,51,{'1':'SUM','2':'ENV'},90)
    add('POT',1,'B100k ENV',191,51,{'1':'ENV','2':'OSC','3':'OSC'})
    add('R',5,'100k',125,137,{'1':'SUM','2':'T_R'},90)
    add('R',6,'100k',174,137,{'1':'T_R','2':'OSC'},90)
    add('C',3,'100n',151,160,{'1':'T_R','2':'GND'})
    add('C',4,'100n',125,178,{'1':'SUM','2':'T_C'})
    add('C',5,'100n',191,178,{'1':'OSC','2':'T_C'})
    add('LED',3,'5mm RED',157,178,{'1':'GND','2':'T_C'},90)
    add('POT',2,'B100k FREQ',25,140,{'1':'GND','2':'FREQ_W','3':'+12V'})
    add('R',7,'100k',77,140,{'1':'FREQ_W','2':'T_C'},90)
    add('JACK',2,'CV',24,174,{'T':'CV','TN':None,'S':'GND'})
    add('R',8,'100k',77,174,{'1':'CV','2':'T_C'},90)
    add('R',9,'100k',193,78,{'1':'OSC','2':'AMP_IN'},90)
    add('R',10,'470k',241,51,{'1':'AMP_IN','2':'AMP_OUT'},90)
    add('R',11,'1k',224,101,{'1':'AMP_OUT','2':'CLIP'},90)
    add('R',12,'1k',266,101,{'1':'CLIP','2':'OUT'},90)
    add('Z',4,'BZT52B5V1',224,128,{'1':'Z_MID','2':'CLIP'},90)
    add('Z',5,'BZT52B5V1',254,128,{'1':'Z_MID','2':'GND'},90)
    add('JACK',3,'OUT',254,156,{'T':'OUT','TN':None,'S':'GND'})
    s.symbol('Amplifier_Operational:TL072',ref,'TL072',191,102,{'4':'-12V','8':'+12V'},FP['U'],unit=3)
    s.note('C103/104/105 equivalent: fit all three 100n.\nLED is part of the oscillator, not a status buffer.\nENV wiper is strapped to terminal 3 (CW = longer decay).',18,193,0.95)
    s.note('5V1 pair: ~+/-5.8 V typical.\n'+('DNP on voice 3 by default.' if i==3 else 'Fitted by default.'),218,180,1)
    s.save()
    root.items.append(f'''(sheet (at 25 {44+i*28}) (size 68 19) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0))
      (uuid {q(sheetuuid)}) (property "Sheetname" "Voice{i}" (at 25 {43+i*28} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
      (property "Sheetfile" "voice-{i}.kicad_sch" (at 25 {64+i*28} 0) (effects (font (size 1.27 1.27)) (justify left top)))
      (instances (project "bongo-fury" (path "/{root.id}" (page "{i+1}")))))''')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    root=Sheet('bongo-fury','BONGO FURY / POWER + OVERVIEW','')
    root.path='/'+root.id
    root.note('BONGO FURY',20,21,4)
    root.note('MODUL.ARCORE / 8 HP / REV A0',20,30,1.5)
    root.note('Three voices. ENV / FREQ / TRIG / CV / OUT.\nNLC twin-T circuit; new component placement and panel.\nEngineering prototype: physical fit and sound are unverified.',20,46,1.25)
    root.note('EURORACK +/-12 V / KEYED 10-PIN',119,24,1.5)
    root.symbol('Connector_Generic:Conn_02x05_Odd_Even','J1','EURORACK 10',140,49,{str(p):'RAW_N' if p<3 else 'RAW_P' if p>8 else 'GND' for p in range(1,11)},FP['POWER'])
    root.symbol('Device:D_Schottky','D1','SS14',187,43,{'1':'+12V','2':'RAW_P'},FP['SCHOTTKY'])
    root.symbol('Device:D_Schottky','D2','SS14',187,68,{'1':'RAW_N','2':'-12V'},FP['SCHOTTKY'])
    root.symbol('Device:C','C1','10u 25V',235,43,{'1':'+12V','2':'GND'},FP['C'])
    root.symbol('Device:C','C2','10u 25V',267,68,{'1':'GND','2':'-12V'},FP['C'])
    for k,net in enumerate(('+12V','GND','-12V')):
        root.symbol('power:PWR_FLAG',f'#FLG0{k+1}','PWR_FLAG',213+25*k,92,{'1':net})
    root.note('Pin 1/2 = -12 V / red stripe. Pin 9/10 = +12 V.\nSS14 series protection on both rails.\nNo 5 V rail. 100n at each IC supply pin.',120,109,1.15)
    for i in range(1,4):
        for k,net in enumerate(('+12V','-12V')):
            ref=f'C{i*100+6+k}'
            root.symbol('Device:C',ref,'100n',136+50*(i-1),140+30*k,{'1':net,'2':'GND'},FP['C'],desc=f'Local bypass for U{i*100+1}')
        voice(i,root)
    root.note('C1/C2: >=25 V 0805 MLCC (e.g. X5R/X7R), nonpolar.\nUse regulated +/-12 V Eurorack power.\nPrototype bring-up with current limiting.',20,181,1.05)
    root.save()
    (ROOT/'components.json').write_text(json.dumps(PARTS,indent=2)+'\n')
    rules={'min_clearance':0.2,'min_track_width':0.2,'min_copper_edge_clearance':0.3,'min_hole_clearance':0.25,'min_via_diameter':0.6,'min_through_hole_diameter':0.3,'min_silk_clearance':0.15,'min_text_thickness':0.15}
    pro={'meta':{'filename':'bongo-fury.kicad_pro','version':1},'board':{'design_settings':{'rules':rules,'meta':{'version':2}}},'net_settings':{'classes':[{'name':'Default','clearance':0.2,'track_width':0.25,'via_diameter':0.65,'via_drill':0.3,'microvia_diameter':0.3,'microvia_drill':0.1,'diff_pair_width':0.25,'diff_pair_gap':0.2,'diff_pair_via_gap':0.25}],'meta':{'version':3}}}
    (OUT/'bongo-fury.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')
    libs=set(k.split(':')[0] for k in FP.values() if not k.startswith('Bongo:'))
    (OUT/'fp-lib-table').write_text('(fp_lib_table (version 7)\n(lib (name "Bongo") (type "KiCad") (uri "${KIPRJMOD}/Bongo.pretty") (options "") (descr "Datasheet-derived panel controls"))\n'+''.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty") (options "") (descr ""))\n' for lib in sorted(libs))+')\n')
    symnames={k.split(':')[0] for k in root.symbols}|{'Connector_Audio','Device','Amplifier_Operational'}
    (OUT/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+''.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym") (options "") (descr ""))\n' for lib in sorted(symnames))+')\n')
    print(f'Generated 4 sheets, {len(PARTS)} components')

if __name__=='__main__': main()
