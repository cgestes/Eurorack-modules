"""Generate an engineering fit panel directly from the final X control axes (KiCad 10)."""
from pathlib import Path
from projects import project
import csv, hashlib, json, math, os, subprocess
import pcbnew as pcb

cli=os.environ.get('KICAD_CLI','/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
out=Path('review')
src=project('Rastouille-X')/'Rastouille-X.kicad_pcb'
sums=json.loads((out/'layout-checks.json').read_text())
digest=hashlib.sha256(src.read_bytes()).hexdigest()
assert digest==sums['X']['board_sha256']
board=pcb.LoadBoard(str(src))
u=pcb.ToMM
edge=next(d for d in board.GetDrawings() if d.GetLayer()==pcb.Edge_Cuts)
origin=edge.GetStart()
W,H=map(lambda z:round(u(z),4),edge.GetEnd()-origin)
assert (W,H)==(19.42,110)
footprints={f.GetReference():f for f in board.GetFootprints()}
front=['RV201','RV202','RV203','RV204','J202','J203']
outline=(20.02,128.50)
# The blank has 0.30 mm inset on both sides. Coordinates in panel space.
def axis(r):
    a=footprints[r].GetPosition()-origin
    return (round(u(a.x)+.30,4),round(u(a.y)+9.25,4))
for r,y in zip(front,(19.25,38.25,57.25,76.25,94.25,111.25)):
    assert axis(r)==(10.01,y)
    assert not footprints[r].IsFlipped()
for f in footprints.values():
    for g in list(f.Pads())+[g for g in f.GraphicalItems() if g.GetLayer() in (pcb.F_CrtYd,pcb.B_CrtYd)]:
        q=g.GetBoundingBox()
        assert q.GetLeft()>=origin.x and q.GetTop()>=origin.y
        assert q.GetRight()<=edge.GetEnd().x and q.GetBottom()<=edge.GetEnd().y
# Mechanical drawing only. Closed Edge.Cuts contours define the candidate apertures.
base=project('Rastouille-X-Face')
base.mkdir(exist_ok=True)
path=base/(base.name+'.kicad_pcb')
b=pcb.BOARD()
b.SetCopperLayerCount(2)
b.SetFileName(str(path.absolute()))
title=pcb.TITLE_BLOCK()
title.SetTitle('Rastouille X    /    4 HP fit study')
title.SetRevision('S7.5')
b.SetTitleBlock(title)
def v(x,y):return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
def point(x,y):return v(x+110,y+35)
def shape(kind,a,c,layer=pcb.Edge_Cuts,width=.05):
    g=pcb.PCB_SHAPE(b)
    g.SetShape(kind)
    g.SetLayer(layer)
    g.SetWidth(pcb.FromMM(width))
    g.SetStart(point(*a));g.SetEnd(point(*c))
    b.Add(g)
def label(x,y,t,size=1.44):
    f=pcb.PCB_TEXT(b)
    f.SetLayer(pcb.F_SilkS);f.SetText(t)
    f.SetTextSize(v(size*.87,size));f.SetTextThickness(pcb.FromMM(.22))
    f.SetPosition(point(x,y))
    b.Add(f)
def stroke(a,c,width=.2):shape(pcb.SHAPE_T_SEGMENT,a,c,pcb.F_SilkS,width)
def dial(x,y):
    for i in range(-10,11):
        a=math.radians(15*i)
        def polar(z):return x+z*math.sin(a),y-z*math.cos(a)
        stroke(polar(6.10),polar(7.10 if i%5==0 else 6.70),.30 if i%5==0 else .18)
    for dx in [-5.9,5.9]:stroke((x+dx-.69,y+5.25),(x+dx+.69,y+5.25),.25)
    stroke((x+5.9,y+4.56),(x+5.9,y+5.94),.25)
rows=[]
def aperture(r,x,y,size,legend):
    shape(pcb.SHAPE_T_CIRCLE,(x,y),(x+size/2,y))
    rows.append([r,legend,x,y,size])
shape(pcb.SHAPE_T_RECT,(0,0),outline)
for y in (3.0,125.5):aperture('Rail',7.50,y,3.4,'M3')
for i,r in enumerate(front):
    x,y=axis(r)
    legend=('MOD ' if i<4 else 'CV ')+str(i+1)
    aperture(r,x,y,7.50 if i<4 else 6.40,legend)
    if i<4:dial(x,y)
    else:shape(pcb.SHAPE_T_CIRCLE,(x,y),(x+5.62,y),pcb.F_SilkS,.30)
    label(x,y+7.86 if i<4 else y+7.5,legend,1.56)
for sign in [-1,1]:stroke((14-1.6*sign,2.4),(14+1.6*sign,6.1),.6)
label(14.55,125,'4 HP',1.22)
stroke((3.0,87),(17.02,87),.25)
# Notes, rulers and the clearance diagram are on User.Drawings only.
def note(x,y,t,size=1.65):
    f=pcb.PCB_TEXT(b)
    f.SetLayer(pcb.Dwgs_User)
    f.SetText(t)
    f.SetTextSize(v(size*.87,size))
    f.SetTextThickness(pcb.FromMM(size*.13))
    f.SetPosition(point(x,y))
    b.Add(f)
def line(a,c,width=.2):shape(pcb.SHAPE_T_SEGMENT,a,c,pcb.Dwgs_User,width)
note(-43,6,'RASTOUILLE   /   X',3.7)
note(-43,15,'S7.5     +     4 HP     /     FIT STUDY',1.8)
line((-78,22),(-8,22))
for i,text in enumerate(['Front view    /    mm','20.02 wide   x   128.50 high','M3 centres at x 7.50','y 3.00 and 125.50','Four B100k Alpha T18 controls','Two PJ301M12 switched jacks']):
    note(-43,31+7*i,text)
note(-43,84,'PRINT AT ACTUAL SIZE',2.2)
note(-43,92,'Check both 50 mm scales before use.')
line((-68,105),(-18,105))
for i in range(11):
    x=-68+5*i
    line((x,105),(x,105-(4 if i%2==0 else 2)))
note(-43,111,'50 mm')
note(-43,124,'Check hardware before drilling.',1.8)
for r,name,x,y,d in rows:
    line((23,y),(30,y))
    note(54,y,f'{name}    /    y {y:.2f}    /    D {d:.1f}',1.55)
note(54,85,'All controls at x 10.01',1.6)
line((90,40),(90,90))
for i in range(11):
    y=40+5*i
    line((90,y),(90+(4 if i%2==0 else 2),y))
note(90,34,'50 mm')
note(127,10,'GRIP CHECK',2.2)
note(127,18,'10 mm caps   /   19 mm pitch')
for i in range(4):
    y=35+19*i
    shape(pcb.SHAPE_T_CIRCLE,(127,y),(132,y),pcb.Dwgs_User,.3)
    note(127,y,str(i+1))
note(127,108,'9 mm clear between caps')
note(127,116,'Test reach with plugs fitted.')
pcb.SaveBoard(str(path),b)
# Re-read the saved physical layers, independent of the drawing commands.
saved=pcb.LoadBoard(str(path))
cuts=[item for item in saved.GetDrawings() if item.GetLayer()==pcb.Edge_Cuts]
assert len(cuts)==9
outer=next(g for g in cuts if g.GetShape()==pcb.SHAPE_T_RECT)
assert tuple(round(u(j),4) for j in outer.GetEnd()-outer.GetStart())==outline
holes=[]
for item in cuts:
    if item.GetShape()!=pcb.SHAPE_T_CIRCLE:continue
    pt=item.GetCenter()-outer.GetStart()
    holes.append((round(u(pt.x),4),round(u(pt.y),4),round(2*u(item.GetRadius()),4)))
assert sorted(holes)==sorted(tuple(row[2:]) for row in rows)
assert sorted(c for c in holes if c[2]==3.4)==[(7.5,3.0,3.4),(7.5,125.5,3.4)]
with (out/'axes.csv').open('w',newline='') as f:
    csv.writer(f).writerows([['Ref','Legend','Axis X (mm)','Axis Y (mm)','Trial diameter (mm)'],*rows])
subprocess.run([cli,'pcb','drc','--severity-all','--exit-code-violations','--format','json','-o',str(out/'Face-drc.json'),str(path)],check=True)
subprocess.run([cli,'pcb','export','pdf','--layers','F.Silkscreen,Edge.Cuts,User.Drawings','--mode-single','--scale','1','--black-and-white','-o',str(out/'X-fit.pdf'),str(path)],check=True)
(out/'fit.json').write_text(json.dumps(dict(x_sha256=digest,face_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
   x_mm=W,y_mm=H,panel_mm=outline,holes=holes,nominal_knob_mm=10,grip_gap_mm=9),indent=2)+'\n')
print('PASS X axes, footprint envelopes, saved outline and cutouts on the 4 HP rail grid')
