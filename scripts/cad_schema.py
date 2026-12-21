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
PROJECT = 'module'
CREDIT = 'Andrew Fitch / Nonlinearcircuits'
OUT = ROOT / 'electronics'
SHARE = Path(os.environ.get('KICAD_SHARE','/Applications/KiCad/KiCad.app/Contents/SharedSupport'))
PARTS = {}
LIBS = {}
CUSTOM_SYMBOLS = {}

def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/'+PROJECT+'/'+key))
def q(t): return json.dumps(str(t))

def library(name):
    if name in CUSTOM_SYMBOLS: return copy.deepcopy(CUSTOM_SYMBOLS[name])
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
 'D':'Diode_SMD:D_MiniMELF',
 'Z':'Diode_SMD:D_MiniMELF',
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

    def symbol(self,lib,ref,value,x,y,nets,footprint='',unit=1,angle=0,dnp=False,desc='',auto_labels=True,property_dx=0):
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
            if key in ('Reference','Value'):px+=property_dx
            hide=' (hide yes)' if key not in ('Reference','Value') or ref.startswith('#') else ''
            p+=f'(property {q(key)} {q(val)} (at {px} {py} {angle}){hide} (effects (font (size 1.0 1.0))'+(' (justify left)' if vertical else '')+'))\n'
        self.items.append(f'''(symbol (lib_id {q(lib)}) (at {x} {y} {angle}) (unit {unit})
          (in_bom {'no' if ref.startswith('#') else 'yes'}) (on_board yes) (dnp {'yes' if dnp else 'no'}) (uuid {q(symid)}) {p}
          (instances (project {q(PROJECT)} (path {q(self.path)} (reference {q(ref)}) (unit {unit})))) )''')
        pin_positions={}
        for sub in children(self.symbols[lib],'symbol'):
            un=int(sub[1].split('_')[-2])
            if un not in (0,unit): continue
            if int(sub[1].split('_')[-1])>1: continue  # Alternate De Morgan body.
            for pin in children(sub,'pin'):
                num=child(pin,'number')[1]
                if num not in nets: continue
                px,py,pa=map(float,child(pin,'at')[1:])
                a=math.radians(angle)
                sx=round(x+px*math.cos(a)-py*math.sin(a),5)
                sy=round(y-px*math.sin(a)-py*math.cos(a),5)
                pin_positions[num]=(sx,sy)
                net=nets[num]
                if net is None:
                    self.items.append(f'(no_connect (at {sx} {sy}) (uuid {q(self.unique())}))')
                    continue
                if not auto_labels:continue
                a=math.radians(pa+angle)
                ex,ey=round(sx-3.81*math.cos(a),5),round(sy+3.81*math.sin(a),5)
                self.items.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {q(self.unique())}))')
                globalnet=True
                tag='global_label' if globalnet else 'label'
                shape=' (shape input)' if globalnet else ''
                # Vertical pins use vertical labels, all labels point away from the pin.
                la=0
                justify='right bottom' if ex<sx-.01 else 'left bottom'
                self.items.append(f'({tag} {q(net)} (at {ex} {ey} {la}){shape} (effects (font (size 0.9 0.9)) (justify {justify})) (uuid {q(self.unique())}))')
        return pin_positions

    def save(self):
        text=f'''(kicad_sch (version 20250114) (generator "modul_arcore_generator")
        (uuid {q(self.id)}) (paper "A3")
        (title_block (title {q(self.title)}) (date "2026-12-21") (rev "A0 prototype") (company "MODUL.ARCORE")
          (comment 1 {q("Circuit: "+CREDIT+". New PCB and panel: MODUL.ARCORE.")}))
        (lib_symbols {' '.join(dump(s) for s in self.symbols.values())})
        {' '.join(self.items)}
        (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
        (OUT/f'{self.name}.kicad_sch').write_text(text)
