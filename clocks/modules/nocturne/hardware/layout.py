"""Nocturne N1 board generation. Placement helpers derived from Rastouille S7.5."""

import os, sys, re, math, json
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
here = Path(__file__).resolve()
if len(here.parents) > 4:  # The order build runs a copy and sets PYTHONPATH.
    sys.path.insert(0, str(here.parents[4] / "tools"))
from boardkit import via_rules

from geometry_n import jacks,leds,header
K = "Nocturne"
T=Path(os.environ["T"])
name=K
D = Path(name)
project = D / name
b = p.BOARD()
b.SetCopperLayerCount(4)
b.SetFileName(str(project.absolute()) + ".kicad_pcb")
title = p.TITLE_BLOCK()
title.SetTitle("MODUL.ARCORE   /   " + K + "   /   8 HP")
title.SetRevision("N1.0")
b.SetTitleBlock(title)
W, H = 39.3, 110
v = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
pos = lambda x, y: v(60 + x, 40 + y)
xy = lambda pt: (p.ToMM(pt.x) - 60, p.ToMM(pt.y) - 40)
root = ET.parse(Path("checks") / (K + ".xml"))
uid = re.search(r'\(uuid "?([a-f0-9-]+)', project.with_suffix(".kicad_sch").read_text())[1]
net = {}
pins = {}
for n in root.findall("nets/net"):
    s = n.get("name")
    net[s] = p.NETINFO_ITEM(b, s)
    b.Add(net[s])
    for node in n.findall("node"):
        pins[node.get("ref"), node.get("pin")] = s
F = {}


def side(r):
    # Rear is F.Cu. Jacks and lamps face the player.
    return "B" if r in jacks or r in leds else "F"


for c in root.findall("components/comp"):
    r = c.get("ref")
    lib, model = c.findtext("footprint").split(":")
    folder = Path(".") if lib == "Nocturne" else Path(os.environ["FP"])
    f = p.FootprintLoad(str(folder / (lib + ".pretty")), model)
    b.Add(f)
    F[r] = f
    f.SetFPID(p.LIB_ID(lib, model))
    f.SetReference(r)
    f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM & ~p.FP_EXCLUDE_FROM_POS_FILES)
    for field in f.GetFields():
        if field.GetName() == "Datasheet":
            field.SetText(c.findtext("datasheet") or "")
    f.SetValue(c.findtext("value"))
    for key in ["MPN","JLCPCB"]:
        f.SetField(key,c.findtext(f"fields/field[@name='{key}']") or "")
        f.GetField(key).SetVisible(False)
    f.SetPath(
        p.KIID_PATH("/" + uid + c.find("sheetpath").get("tstamps") + c.findtext("tstamps").split()[0])
    )
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for pad in f.Pads():
        s = pins.get((r, pad.GetNumber()))
        if s:
            pad.SetNet(net[s])
    if side(r) == "B":
        f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(0)
    f.SetPosition(pos(0, 0))


def rect(g):
    a = g.GetBoundingBox()
    return (
        p.ToMM(a.GetX()) - 60,
        p.ToMM(a.GetY()) - 40,
        p.ToMM(a.GetRight()) - 60,
        p.ToMM(a.GetBottom()) - 40,
    )


def bbox(f):
    boxes = [rect(g) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
    if not boxes:
        boxes = [rect(a) for a in f.Pads()]
    return tuple(op(b[i] for b in boxes) for i, op in enumerate((min, min, max, max)))


def center(box):
    x, y, u, w = box
    return ((x + u) / 2, (y + w) / 2)


def pp(r):
    return [(a.GetNumber(), a.GetNetname(), *xy(a.GetPosition())) for a in F[r].Pads() if a.GetNumber()]


placed = {}
occupied = []
pads = {}


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inflate(box, z):
    return (box[0] - z, box[1] - z, box[2] + z, box[3] + z)


def shift(box, x, y):
    return (box[0] + x, box[1] + y, box[2] + x, box[3] + y)


def locate(r, x, y, a=0, anchor=False):
    f = F[r]
    f.SetOrientationDegrees(a)
    f.SetPosition(pos(0, 0))
    u, w = (0, 0) if anchor else center(bbox(f))
    x, y = round(x - u, 5), round(y - w, 5)
    f.SetPosition(pos(x, y))
    box = bbox(f)
    if side(r)=="B":
        for pad in f.Pads():
            occupied.append((inflate(rect(pad), .58),r))
    else:
        margin=.35 if r.startswith("U") else .09
        occupied.append((inflate(box,margin),r))
    pads[r] = dict((n, (x, y)) for n, s, x, y in pp(r))
    placed[r] = (side(r), x, y, a, *box)


def pin(r, n):
    return pads[r][str(n)]


def near(r, t, contact=None, angles=(0, 90, 180, -90), dist=0):
    # Minimise the distance from the actual supply/signal pad, including courtyard constraints.
    tx, ty = t
    f = F[r]
    candidates = []
    for a in angles:
        f.SetOrientationDegrees(a)
        f.SetPosition(pos(0, 0))
        box = bbox(f)
        cx, cy = center(box)
        px, py = next(((x, y) for n, s, x, y in pp(r) if n == str(contact)), (cx, cy))
        candidates.append((a, shift(box, -cx, -cy), cx - px, cy - py))
    best = 1e6
    nearby = [bb for bb, who in occupied if overlap(inflate(bb, 16), (tx, ty, tx, ty))]
    for i in range(0, 250):
        for u, w in (
            [(0, 0)]
            if not i
            else [(s * i, j) for s in (-1, 1) for j in range(-i, i + 1)]
            + [(j, s * i) for s in (-1, 1) for j in range(-i + 1, i)]
        ):
            score = (u * u + w * w) / 16
            if score > best + 0.2 or score < dist**2:
                continue
            for a, bo, dx, dy in candidates:
                x, y = round((tx + dx + u / 4) * 10) / 10, round((ty + dy + w / 4) * 10) / 10
                sc = (x - tx - dx) ** 2 + (y - ty - dy) ** 2 + 0.02 * ((x - tx) ** 2 + (y - ty) ** 2)
                if sc >= best:
                    continue
                box = shift(bo, x, y)
                if min(box[0], box[1], W - box[2], H - box[3]) < 0.32:
                    continue
                if any(overlap(box, bb) for bb in (nearby if i < 36 else (b for b, _ in occupied))):
                    continue
                if sc < best:
                    best, bopt = sc, (x, y, a)
        if i / 4 > math.sqrt(best) + 0.1:
            break
    assert best < 1e6, r
    locate(r, *bopt)


def cap(c, u, n, k=1):
    near("C" + str(c), pin("U" + str(u), n), k)


def attach(r, u, n, k=1):
    near(r, pin(u, n), k)



if "reuse" in sys.argv:
    for r, (l,x,y,a,*box) in json.loads((T/(K+".place")).read_text()).items():
        locate(r,x,y,a,True)
else:
    # Front dimensions from the drawing. Reflect the X axis in this rear view.
    for r,(x,y) in jacks.items():
        locate(r,39.8-x,y-9.25,180,True)
    for r,(x,y) in leds.items():
        locate(r,39.8-x+1.27,y-9.25,180,True)
    locate('J1',39.8-header[0]-1.27,header[1]-9.25-15.24,0,True)
    # Reserve the connector silkscreen, module mark and rear probes.
    occupied.extend([((20.8,53.35,31.4,56.5),'stripe'),((3,1,23,4),'title')])
    for i,netname in enumerate(('GND','V5','V3','IO0','ADC0','X0')):
        x=3.0+6.65*i
        locate('TP'+str(i+1),x,105.45)
        occupied.append(((x-2.7,106.7,x+2.7,109.8),'label'))
    # Pick a free location near each group, then lock the HF caps first.
    for i,x,y in [(1,25.9,22),(4,12.35,53),(2,12.35,71),(3,12.35,89)]:
        near('U'+str(i),(x,y),angles=(90,) if i==4 else (0,))
        cap(i+2,i,4 if i==4 else 14)
    for i,pin_no in enumerate([13,22],1):
        attach('D'+str(i),'J1',pin_no,2)
        attach('C'+str(i),'D'+str(i),1)
        attach('R'+str(i),'C'+str(i),1)
    for i in range(3):
        pospin=[3,5,10][i]
        attach('C'+str(7+i),'U4',pospin)
        attach('R'+str(40+i),'C'+str(7+i),1,2)
        attach('R'+str(43+i),'C'+str(7+i),1)
        attach('D'+str(9+i),'C'+str(7+i),1,3)
        attach('R'+str(46+i),'U4',[1,7,8][i])
    for i in range(6):
        attach('Q'+str(i+1),'J'+str(i+2),'T')
        attach('D'+str(3+i),'Q'+str(i+1),1,3)
        attach('R'+str(10+i),'Q'+str(i+1),1,2)
        attach('R'+str(16+i),'Q'+str(i+1),1)
        attach('R'+str(22+i),'Q'+str(i+1),3,2)
        attach('R'+str(28+i),'U1',[2,4,6,8,10,12][i])
    for i in range(6):
        attach('R'+str(63+2*i),'J'+str(11+i),'T',2)
        attach('R'+str(62+2*i),'R'+str(63+2*i),1,2)
    for i in range(6):
        attach('R'+str(50+i),'U2',[1,3,5,9,11,13][i])
        attach('R'+str(56+i),'D'+str(21+i),2,2)

assert len(placed) == len(F)
print(K, len(placed), "footprints")
(T / (K + ".place")).write_text(json.dumps(placed))
edge = p.PCB_SHAPE(b)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(pos(0, 0))
edge.SetEnd(pos(W, H))
edge.SetLayer(p.Edge_Cuts)
edge.SetWidth(p.FromMM(0.05))
b.Add(edge)
with (T / (K + ".pads")).open("w") as stream:
    for r, f in F.items():
        for i, pad in enumerate(f.Pads()):
            num = pad.GetNumber()
            namepin = r + "." + (num or "_")
            n = pad.GetNetname() or ("NC_" + namepin + "_" + str(i))
            mask = int(pad.IsOnLayer(p.F_Cu)) + 2 * int(pad.IsOnLayer(p.B_Cu))
            if not mask:
                continue
            shape = p.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(
                shape, p.B_Cu if mask == 2 else p.F_Cu, p.FromMM(.18) if pad.GetAttribute()==p.PAD_ATTRIB_NPTH else 0, p.FromMM(0.001), p.ERROR_OUTSIDE
            )
            for k in range(shape.OutlineCount()):
                line = shape.Outline(k)
                print(
                    n,
                    namepin,
                    mask,
                    *xy(pad.GetPosition()),
                    line.PointCount(),
                    *(s for j in range(line.PointCount()) for s in xy(line.CPoint(j))),
                    file=stream,
                )


def save():
    p.SaveBoard(str(project) + ".kicad_pcb", b)
    via_rules.write_rule(D, name)
    pro = project.with_suffix(".kicad_pro")
    opt = json.loads(pro.read_text())
    opt["board"] = {
        "design_settings": {
            "meta": {"version": 2},
            "rules": {
                "min_clearance": 0.15,
                "min_copper_edge_clearance": 0.3,
                "min_hole_clearance": 0.2,
                "min_hole_to_hole": 0.25,
                "min_track_width": 0.16,
                "min_via_diameter": 0.6,
                "min_through_hole_diameter": 0.3,
                "min_via_annular_width": 0.15,
            },
            "track_widths": [0, 0.16, 0.25, 0.5],
        }
    }
    opt["net_settings"] = {
        "meta": {"version": 5},
        "classes": [
            {
                "name": "Default",
                "clearance": 0.15,
                "track_width": 0.16,
                "via_diameter": 0.60,
                "via_drill": 0.3,
            }
        ],
    }
    pro.write_text(json.dumps(opt, indent=2) + "\n")


if "blank" in sys.argv:
    save()
    quit()


def label(s, x, y, size, back=True, angle=0):
    t = p.PCB_TEXT(b)
    t.SetLayer(p.B_SilkS if back else p.F_SilkS)
    t.SetText(s)
    t.SetMirrored(back)
    t.SetTextSize(v(size, size))
    t.SetTextThickness(p.FromMM(max(0.15, size * 0.16)))
    t.SetTextAngle(p.EDA_ANGLE(angle, p.DEGREES_T))
    t.SetPosition(pos(x, y))
    b.Add(t)


label("NOCTURNE  /  N1",12.5,2.4,1.12,False)
label("1  GND",26.1,55.65,.82,False)
label("EXP-26",26.1,54.05,.82,False)
for i,n in enumerate(("GND","V5","V3","IO0","ADC0","X0")):
    label(n,3+6.65*i,108.1,.85,False)


def segments():
    # A branch may share part of an existing trunk. Emit each atomic interval
    # once at the widest routed width, keeping endpoints at tees and vias.
    units = {}
    vias = set()
    stops = set()
    for line in (T / (K + ".final")).read_text().splitlines():
        n, *words = line.split()
        z, width, x, y, u, w = map(int, words)
        if not width:
            vias.add((n, x, y))
            continue
        if (x, y) > (u, w):
            x, y, u, w = u, w, x, y
        steps = max(u - x, abs(w - y))
        dx, dy = (u - x) // steps, (w - y) // steps
        stops.add((n, z, x, y))
        stops.add((n, z, u, w))
        for _ in range(steps):
            key = n, z, x, y, dx, dy
            units[key] = max(width, units.get(key, 0))
            x, y = x + dx, y + dy
    for n, x, y in sorted(vias):
        yield n, 0, 0, x, y, x, y
    for key in sorted(units):
        if key not in units:
            continue
        n, z, x, y, dx, dy = key
        width = units.pop(key)
        u, w = x + dx, y + dy
        while (
            (n, z, u, w) not in stops
            and (n, u, w) not in vias
            and units.get((n, z, u, w, dx, dy)) == width
        ):
            del units[n, z, u, w, dx, dy]
            u, w = u + dx, w + dy
        yield n, z, width, x, y, u, w


for n, z, width, x, y, u, w in segments():
    if not width:
        seg = p.PCB_VIA(b)
        seg.SetPosition(pos(x / 10, y / 10))
        seg.SetViaType(p.VIATYPE_THROUGH)
        seg.SetLayerPair(p.F_Cu, p.B_Cu)
        seg.SetDrill(p.FromMM(0.3))
        seg.SetWidth(p.FromMM(0.6))
    else:
        seg = p.PCB_TRACK(b)
        seg.SetLayer([p.F_Cu, p.B_Cu, p.In2_Cu][z])
        seg.SetStart(pos(x / 10, y / 10))
        seg.SetEnd(pos(u / 10, w / 10))
        seg.SetWidth(p.FromMM(width / 100))
    b.Add(seg)
    seg.SetNet(net[n])
# A regular ground stitch joins the two return layers. Avoid every pad,
# routed track and hole including same-net conductors.
def stitch():
    excluded=[inflate(rect(pad), .58) for f in F.values() for pad in f.Pads()]
    lines=[]
    for track in b.GetTracks():
        if isinstance(track,p.PCB_VIA):
            excluded.append(inflate(rect(track), .63))
            continue
        x,y=xy(track.GetStart())
        u,w=xy(track.GetEnd())
        lines.append((x,y,u-x,w-y,(u-x)**2+(w-y)**2,(.505+p.ToMM(track.GetWidth())/2)**2))
    n=0
    shifts=sorted([(a*.4,d*.4) for a in range(-4,5) for d in range(-4,5)],key=lambda p:p[0]**2+p[1]**2)
    for i in range(10):
        tx=1.65+4.0*i
        local=[(x,y,u,w) for x,y,u,w in excluded if x-2<tx<u+2]
        paths=[s for s in lines if min(s[0],s[0]+s[2])-3<tx<max(s[0],s[0]+s[2])+3]
        for j in range(24):
            for a,d in shifts:
                x,y=tx+a,2.1+4.6*j+d
                if min(x,y,W-x,H-y)<.9 or any(u<=x<=v and m<=y<=l for u,m,v,l in local):continue
                for u,m,dx,dy,len2,rr in paths:
                    t=max(0,min(1,((x-u)*dx+(y-m)*dy)/len2))
                    if (u+dx*t-x)**2+(m+dy*t-y)**2<rr:break
                else:
                    via=p.PCB_VIA(b)
                    via.SetPosition(pos(x,y))
                    via.SetViaType(p.VIATYPE_THROUGH)
                    via.SetLayerPair(p.F_Cu,p.B_Cu)
                    via.SetDrill(p.FromMM(.3))
                    via.SetWidth(p.FromMM(.6))
                    b.Add(via)
                    via.SetNet(net["GND"])
                    n+=1
                    break
    print(K,n,'extra ground vias')
stitch()
for layer in (p.In1_Cu, p.In2_Cu):
    zone = p.ZONE(b)
    zone.SetLayer(layer)
    zone.SetNet(net["GND"])
    zone.SetLocalClearance(p.FromMM(0.18))
    zone.SetMinThickness(p.FromMM(0.18))
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    zone.Outline().NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        zone.Outline().Append(pos(x, y))
    b.Add(zone)
save()
