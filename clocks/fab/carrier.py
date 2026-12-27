"""Combine the two Tapage boards without changing their side, nets or local axes.

The 2 mm channels and breakaway rails follow the Doseur carrier in
mixers/shared/tools/p5/panel.py. Both source boards already reflow on F.Cu.
"""
from pathlib import Path
import shutil
import pcbnew as p

W,H=49.5,110
LEFT={'Engine':7,'Face':58.5}
WIDTH=115
# Native edge clearance plus the 0.0005 mm offset of KiCad 10 filled planes.
SETBACK=.3005
# Four strips of perforations on the individual board edges.
STATIONS=[(7,-1,(12,27,83,100)),(56.5,1,(12,32,61,103)),
          (58.5,-1,(12,32,61,103)),(108,1,(12,32,61,103))]
FIDS=[(3,14),(112,20),(3,96)]
TOOLS=[(2.5,5),(112.5,5),(112.5,105)]
def bites():
    for x,sign,ys in STATIONS:
        for y in ys:
            for i in range(-2,3):
                yield x+sign*.32, y+.9*i
def at(x,y):
    return p.VECTOR2I(p.FromMM(x+60),p.FromMM(y+40))

def outline(b):
    def rect(x,y,u,v):
        poly=p.SHAPE_POLY_SET()
        poly.NewOutline()
        for a,c in [(x,y),(u,y),(u,v),(x,v)]:
            poly.Append(at(a,c))
        return poly
    shape=rect(0,0,5,H)
    for x,w in [(7,W),(58.5,W),(110,5)]:
        shape.BooleanAdd(rect(x,0,x+w,H))
    for x,ys in zip([5,56.5,108],[row[2] for row in STATIONS[:2]+STATIONS[3:]]):
        for y in ys:
            shape.BooleanAdd(rect(x-.01,y-2.5,x+2.01,y+2.5))
    shape.Simplify()
    assert shape.OutlineCount()==1 and shape.HoleCount(0)==9
    for chain in [shape.Outline(0)]+[shape.Hole(0,i) for i in range(shape.HoleCount(0))]:
        for i in range(chain.PointCount()):
            s=p.PCB_SHAPE(b,p.SHAPE_T_SEGMENT)
            for fn,k in [(s.SetStart,i),(s.SetEnd,(i+1)%chain.PointCount())]:
                pt=chain.CPoint(k)
                fn(p.VECTOR2I(pt.x,pt.y))
            s.SetLayer(p.Edge_Cuts)
            s.SetWidth(p.FromMM(.05))
            b.Add(s)

def tooling(b,dest):
    lib=dest/'Process.pretty'
    lib.mkdir(exist_ok=True)
    s=['(footprint "Rails" (version 20240108)(generator "pcbnew")(layer "F.Cu")',
       '(attr board_only exclude_from_pos_files exclude_from_bom)',
       '(fp_text reference "MH1" (at -5 0)(layer "F.SilkS") hide (effects (font (size 1 1)(thickness 0.15))))',
       '(fp_text value "Rails" (at -5 2)(layer "F.Fab") hide (effects (font (size 1 1)(thickness 0.15))))']
    for x,y in FIDS:
        s.append(f'(pad "" smd circle (at {x} {y})(size 1 1)(layers "F.Cu" "F.Mask")(solder_mask_margin 0.5))')
    for holes,d in [(TOOLS,2),(bites(),.6)]:
        for x,y in holes:
            s.append(f'(pad "" np_thru_hole circle (at {x:.4f} {y:.4f})(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask"))')
    (lib/'Rails.kicad_mod').write_text('\n'.join(s)+')\n')
    f=p.FootprintLoad(str(lib),'Rails')
    f.SetFPID(p.LIB_ID('Process','Rails'))
    f.SetPosition(at(0,0))
    b.Add(f)

def create(root,dest):
    dest.mkdir(exist_ok=True,parents=True)
    name=dest/'Tapage-M2.kicad_pcb'
    template=root/'Engine/Engine.kicad_pcb'
    for suffix in ['.kicad_pro','.kicad_dru']:
        shutil.copyfile(template.with_suffix(suffix), name.with_suffix(suffix))
    shutil.copytree(root/'Tapage.pretty',dest.parent/'Tapage.pretty',dirs_exist_ok=True)
    (dest/'fp-lib-table').write_text((root/'Engine/fp-lib-table').read_text().rstrip()[:-1]+
        ' (lib (name "Process")(type "KiCad")(uri "${KIPRJMOD}/Process.pretty")(options "")(descr "Tapage tooling")))\n')
    b=p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    b.GetDesignSettings().SetAuxOrigin(at(0,H))
    for board,left in LEFT.items():
        src=p.LoadBoard(str(root/board/(board+'.kicad_pcb')))
        shift=p.VECTOR2I(p.FromMM(left),0)
        def place(item):
            item.Move(shift)
            b.Add(item)
        def net(item):
            n=item.GetNetname()
            if not n:return None
            n=board[0]+'_'+n.replace('/','__')
            if not b.FindNet(n): b.Add(p.NETINFO_ITEM(b,n))
            return b.FindNet(n)
        for f in src.GetFootprints():
            g=p.FOOTPRINT(f)
            g.SetParent(b)
            for old,new in zip(f.Pads(),g.Pads()):
                assert old.GetNumber()==new.GetNumber()
                n=net(old)
                new.SetNetCode(0) if n is None else new.SetNet(n)
            place(g)
        for t in src.GetTracks():
            if isinstance(t,p.PCB_VIA):
                g=p.PCB_VIA(b)
                g.SetPosition(t.GetPosition())
                g.SetWidth(t.GetWidth(p.F_Cu))
                g.SetDrill(t.GetDrillValue())
            else:
                assert t.Type()==p.PCB_TRACE_T
                g=p.PCB_TRACK(b)
                g.SetStart(t.GetStart())
                g.SetEnd(t.GetEnd())
                g.SetWidth(t.GetWidth())
                g.SetLayer(t.GetLayer())
            g.SetNet(net(t))
            place(g)
        for z in src.Zones():
            g=p.ZONE(z)
            g.SetParent(b)
            g.SetNet(net(z))
            # The panel outline has no edge across a tab. Retain the original
            # ground clearance there, even when KiCad refills the carrier.
            assert z.GetNetname()=='GND'
            g.Outline().RemoveAllContours()
            g.Outline().NewOutline()
            for x,y in [(SETBACK,0),(W-SETBACK,0),(W-SETBACK,H),(SETBACK,H)]:
                g.Outline().Append(at(x,y))
            place(g)
        for t in src.GetDrawings():
            if t.GetLayer()==p.Edge_Cuts:continue
            assert t.Type()==p.PCB_TEXT_T,t.GetClass()
            g=p.PCB_TEXT(t)
            g.SetParent(b)
            place(g)
    outline(b)
    tooling(b,dest)
    p.SaveBoard(str(name),b)
    shutil.copyfile(template.with_suffix(".kicad_pro"),name.with_suffix(".kicad_pro"))
    return name

if __name__=='__main__':
    import sys
    create(Path(__file__).resolve().parents[1]/'modules/tapage/hardware',Path(sys.argv[1]))
