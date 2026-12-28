"""Run with KiCad's bundled Python. Place from verified schematic XML netlist."""
from pathlib import Path
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
import pcbnew as p
from design import *

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'electronics'
SHARE=Path(os.environ.get('KICAD_SHARE','/Applications/KiCad/KiCad.app/Contents/SharedSupport'))
ORIGIN=(60,40)

def v(x,y): return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def pos(x,y): return v(ORIGIN[0]+x,ORIGIN[1]+y)

def customs():
    dest=OUT/'Bongo.pretty';dest.mkdir(exist_ok=True)
    diode=p.FootprintLoad(str(SHARE/'footprints/Diode_SMD.pretty'),'D_SOD-123')
    diode.SetFPID(p.LIB_ID('Bongo','D_SOD-123_NoPaste'))
    diode.SetLibDescription('DNP option: standard SOD-123 copper and mask, no stencil apertures.')
    for a in diode.Pads():
        layers=a.GetLayerSet();layers.RemoveLayer(p.F_Paste);layers.RemoveLayer(p.B_Paste);a.SetLayerSet(layers)
    p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),diode)
    for kind in ('pot','jack'):
        name='Alpha_RD901F_A1848' if kind=='pot' else 'Thonkiconn_PJ301M12'
        f=p.FOOTPRINT(None)
        f.SetFPID(p.LIB_ID('Bongo',name));f.SetAttributes(p.FP_THROUGH_HOLE)
        f.SetReference('REF**');f.SetValue(name)
        def line(a,b,layer,width=.12):
            s=p.PCB_SHAPE(f);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(v(*a));s.SetEnd(v(*b));s.SetWidth(p.FromMM(width));s.SetLayer(layer);f.Add(s)
        def rect(x0,y0,x1,y1,layer):
            for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]: line(a,b,layer,.05 if layer==p.F_CrtYd else .12)
        def pad(n,x,y,w,h,dx,dy,npth=False):
            a=p.PAD(f);a.SetNumber(n);a.SetPosition(v(x,y));a.SetSize(v(w,h));a.SetDrillSize(v(dx,dy));a.SetDrillShape(p.PAD_DRILL_SHAPE_CIRCLE if dx==dy else p.PAD_DRILL_SHAPE_OBLONG)
            a.SetShape(p.PAD_SHAPE_CIRCLE if w==h else p.PAD_SHAPE_OVAL);a.SetAttribute(p.PAD_ATTRIB_NPTH if npth else p.PAD_ATTRIB_PTH)
            layers=p.LSET.AllCuMask();layers.AddLayer(p.F_Mask);layers.AddLayer(p.B_Mask);a.SetLayerSet(layers);f.Add(a)
        if kind=='pot':
            f.SetLibDescription('Alpha RD901F-40-15R1-B100K-00D / Tayda A-1848 drawing SLH-21-433. Origin = shaft. Pin 1 CCW, 3 CW.')
            rect(-4.75,-4.85,4.75,6.5,p.F_Fab);rect(-6.3,-5.1,6.3,8.7,p.F_CrtYd)
            for n,x in enumerate((-2.5,0,2.5),1):pad(str(n),x,7.5,1.8,1.8,1,1)
            # 11.4 mm is the OUTSIDE span of the 1.8 mm slots in Alpha's
            # drawing; the bracket centres are 9.6 mm apart. Use 2.2 x 1.1 mm
            # slots (JLCPCB >=2:1 plated-slot ratio) with 2.6 x 1.8 mm pads
            # (0.20 mm end annular ring, above JLCPCB's 0.18 mm minimum).
            for x in (-4.8,4.8):pad('',x,0,2.6,1.8,2.2,1.1)
        else:
            f.SetLibDescription('Thonk PJ301M-12 datasheet top view. T=-4.92, TN=+3.38, S=+6.48; 3mm barrel clearance NPTH. Check purchased jack variant.')
            rect(-4.5,-6,4.5,4.5,p.F_Fab);rect(-4.75,-6.25,4.75,7.6,p.F_CrtYd)
            for n,y in [('T',-4.92),('TN',3.38),('S',6.48)]:pad(n,0,y,2.6,1.7,1.8,.9)
            pad('',0,0,3,3,3,3,True)
        f.Reference().SetPosition(v(0,-6.8));f.Reference().SetTextSize(v(.8,.8));f.Reference().SetTextThickness(p.FromMM(.15))
        f.Value().SetVisible(False)
        sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
        from pcb import control_fab_label
        control_fab_label(f)
        p.PCB_IO_KICAD_SEXPR().FootprintSave(str(dest),f)
        # Explicit solder-mask apertures are required on all control pads.
        saved=dest/(name+'.kicad_mod')
        saved.write_text(saved.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))

def main():
    customs()
    manifest=json.loads((ROOT/'components.json').read_text())
    netlist=ET.parse(OUT/'bongo-fury.net').getroot()
    b=p.BOARD();b.SetCopperLayerCount(2)
    b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    b.SetFileName(str(OUT/'bongo-fury.kicad_pcb'))
    title=p.TITLE_BLOCK();title.SetTitle('BONGO FURY / MODUL.ARCORE');title.SetRevision('A0 prototype');b.SetTitleBlock(title)
    pads={}
    for net in netlist.findall('./nets/net'):
        n=p.NETINFO_ITEM(b,net.attrib['name']);b.Add(n)
        for node in net.findall('node'):pads[(node.attrib['ref'],node.attrib['pin'])]=n
    comps={c.attrib['ref']:c for c in netlist.findall('./components/comp')}
    placements={'J1':(20.15,15.6,90,'B'),'D1':(4.5,14.5,0,'B'),'D2':(35.8,14.5,0,'B'),'C1':(4.5,18.0,0,'B'),'C2':(35.8,18.0,0,'B')}
    small={
      'R1':(4,-6),'R2':(9,-6),'C1':(4,-2),'C2':(9,-2),
      'D1':(11,2),'D2':(11,5),'R3':(15,10),'R4':(20,-5),
      'R5':(28,-6),'R6':(34,-6),'C3':(28,-2),'C4':(34,-2),
      'C5':(28,2),'R7':(34,3),'R8':(34,10),'R9':(25,10),
      'R10':(20,11),'R11':(21,21),'R12':(29,21),
      'D4':(20,25),'D5':(29,25),'C6':(20,-1),'C7':(28,5),
      'U1':(20.15,5),
    }
    for i,py in enumerate(POT_Y,1):
        for key,(x,dy) in small.items():
            prefix=''.join(c for c in key if c.isalpha());number=int(''.join(c for c in key if c.isdigit()))
            placements[f'{prefix}{i*100+number}']=(x,py+dy,0,'B')
        for j,x in enumerate(POT_X,1):placements[f'RV{i*100+j}']=(x,py,0,'F')
        for j,x in enumerate(JACK_X,1):placements[f'J{i*100+j}']=(x,JACK_Y[i-1],0,'F')
        placements[f'D{i*100+3}']=(LED_X-1.27,JACK_Y[i-1],0,'F')
    for ref,info in manifest.items():
        lib,name=info['footprint'].split(':')
        f=p.FootprintLoad(str(OUT/'Bongo.pretty' if lib=='Bongo' else SHARE/'footprints'/f'{lib}.pretty'),name)
        if f is None:raise ValueError(info['footprint'])
        b.Add(f);f.SetFPID(p.LIB_ID(lib,name));f.SetReference(ref);f.SetValue(info['value'])
        f.GetField(p.FIELD_T_DESCRIPTION).SetText(info.get('description',''))
        path=comps[ref].find('sheetpath').attrib['tstamps']
        stamp=comps[ref].findtext('tstamps').split()[0]
        # XML omits the root UUID; modern board paths include it.
        rootid=manifest['J1']['path'].strip('/')
        f.SetPath(p.KIID_PATH('/'+rootid+path+stamp))
        x,y,a,side=placements[ref]
        if side=='B':f.Flip(v(0,0),p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(a)
        if ref=='J1':
            # Centre the ten electrical pins; body extends equally around them.
            ps=list(f.Pads());cx=sum(z.GetPosition().x for z in ps)/len(ps);cy=sum(z.GetPosition().y for z in ps)/len(ps)
            f.SetPosition(pos(x-p.ToMM(round(cx)),y-p.ToMM(round(cy))))
        else:f.SetPosition(pos(x,y))
        f.Reference().SetTextSize(v(.7,.7));f.Reference().SetTextThickness(p.FromMM(.15));f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        if info['dnp']:
            f.SetAttributes(f.GetAttributes()|p.FP_DNP)
            for a in f.Pads():
                layers=a.GetLayerSet();layers.RemoveLayer(p.F_Paste);layers.RemoveLayer(p.B_Paste);a.SetLayerSet(layers)
        for pad in f.Pads():
            n=pads.get((ref,pad.GetNumber()))
            if n:pad.SetNet(n)
        info['pcb_placement']={'x':x,'y':y,'rotation':a,'side':side}
    # Outline uses the same front-view coordinates as the panel.
    x,y,w,h=BOARD
    e=p.PCB_SHAPE(b);e.SetShape(p.SHAPE_T_RECT);e.SetStart(pos(x,y));e.SetEnd(pos(x+w,y+h));e.SetLayer(p.Edge_Cuts);e.SetWidth(p.FromMM(.05));b.Add(e)
    def text(t,x,y,size,layer):
        a=p.PCB_TEXT(b);a.SetText(t);a.SetPosition(pos(x,y));a.SetTextSize(v(size,size));a.SetTextThickness(p.FromMM(.15));a.SetLayer(layer);a.SetMirrored(layer==p.B_SilkS);b.Add(a)
    text('BONGO FURY / A0',25.1,116.3,.8,p.F_SilkS)
    text('MODUL.ARCORE',25.1,117.6,.8,p.F_SilkS)
    text('-12V RED',25.23,10.9,.8,p.F_SilkS)
    for i,y in enumerate(POT_Y,1):text(str(i),20.15,y-4,1.2,p.F_SilkS)
    b.BuildListOfNets();b.BuildConnectivity()
    sys.path[:0]=[str(ROOT.parents[1]/'scripts'),str(ROOT.parents[2]/'tools')]
    from layout_constraints import apply_constraints
    from boardkit.via_rules import write_rule
    write_rule(OUT,'bongo-fury')
    if apply_constraints(b,'bongo-fury'):
        spec=json.loads((ROOT/'layout-constraints.json').read_text())
        for ref,(x,y,a) in spec['positions'].items():
            if ref!='J1':manifest[ref]['pcb_placement']={'x':x,'y':y,'rotation':a,'side':'F' if ref.startswith(('RV','J')) or ref in ('D103','D203','D303') else 'B'}
    p.SaveBoard(str(OUT/'bongo-fury.kicad_pcb'),b)
    if (ROOT/'layout-constraints.json').exists():
        pro=OUT/'bongo-fury.kicad_pro';settings=json.loads(pro.read_text())
        settings.setdefault('board',{}).setdefault('design_settings',{})['rules']=spec['native_design_rules']
        pro.write_text(json.dumps(settings,indent=2)+'\n')
    assert p.ExportSpecctraDSN(b,str(OUT/'bongo-fury.dsn'))
    dsn=OUT/'bongo-fury.dsn'
    dsn.write_text(dsn.read_text().replace('(width 200)','(width 250)').replace('(clearance 50 (type smd_smd))','(clearance 200 (type smd_smd))'))
    (ROOT/'components.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Placed {len(manifest)} components; exported router input.')

if __name__=='__main__':main()
