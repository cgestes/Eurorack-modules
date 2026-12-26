"""S2 footprint courtyard boxes and visible cap spacing in millimetres."""
import itertools
import math
import os
import re
from pathlib import Path

here = Path(__file__).parent.resolve()
html = (here / 'preview.in.html').read_text()
rows = [float(v) for v in re.search(r'p=w/4,y=\[([\d.,]+)\]', html)[1].split(',')]
assert rows == [39.5, 57, 74.5, 20.75, 87.6, 99.5, 112.5]
lib = Path(os.environ.get('KICAD10_FOOTPRINT_DIR',
                          '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'))
stock = here.parents[1] / 'hardware' / 'Panel.pretty'


def bounds(path, axis=(0, 0), rotate=False):
    items = re.split(r'(?=\(fp_)',path.read_text())
    outline = ' '.join(s for s in items if s.startswith(('(fp_rect','(fp_line')) and 'F.CrtYd' in s)
    xy = re.findall(r'\((?:start|end) ([-\d.]+) ([-\d.]+)\)', outline)
    points = [(float(x)-axis[0], float(y)-axis[1]) for x,y in xy]
    if rotate:
        points = [(-y,x) for x,y in points]
    x, y = zip(*points)
    return min(x),min(y),max(x),max(y)


button = bounds(lib/'Button_Switch_THT.pretty/SW_PUSH_6mm_H13mm.kicad_mod', (3.25,2.25), True)
encoder = bounds(lib/'Rotary_Encoder.pretty/RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm.kicad_mod',
                 (7.5,2.5), True)
pot = bounds(stock/'Alpha_T18_single.kicad_mod')


def audit(hp, rotate):
    w = hp*5.08-.3
    items, caps = {}, {}
    def place(name, x, y, box, radius=None):
        l,t,r,b = box
        items[name] = x+l, y+t, x+r, y+b
        if radius:
            caps[name] = x,y,radius
    side = (w-38.5)/2
    place('display',w/2,rows[3],(-19.25,-11,19.25,11))
    place('encoder',w-side/2,rows[3],encoder,6)
    jack = bounds(stock/'PJ301M12.kicad_mod',rotate=rotate)
    for ch in range(4):
        x = w*(ch+.5)/4
        for row, y in enumerate(rows[:3]):
            place(f'pot{ch+1}.{row+1}',x,y,pot,5)
        for row, y in enumerate(rows[4:]):
            place(f'jack{ch+1}.{row+1}',x,y,jack)
        place(f'key{ch+1}',side*(ch%2+.5)/2,rows[3]+(-5.4 if ch<2 else 5.4),button)
        place(f'LED{ch+1}',x+7.6,rows[0]+3.6,(-1.75,-1.75,1.75,1.75))
    clearance = []
    for a,b in itertools.combinations(items,2):
        l,t,r,d = items[a]
        u,v,x,y = items[b]
        clearance.append((math.hypot(max(l-x,u-r,0), max(t-y,v-d,0)),a,b))
    margin = min(min(l-.3,w-.3-r,t-9.25,119.25-b) for l,t,r,b in items.values())
    x,y,r = caps['encoder']
    gap = min(math.hypot(x-u,y-v)-r-d for k,(u,v,d) in caps.items() if k!='encoder')
    return min(clearance),margin,gap


for hp in (16,18):
    assert audit(hp,False)[0][0] == 0
    (gap,a,b), margin, grip = audit(hp,True)
    print(f'{hp} HP · nearest boxes {a} / {b} {gap:.2f} mm · outline margin {margin:.2f} mm · encoder to nearest cap {grip:.2f} mm')
    assert gap > .5 and margin >= .35 and grip >= 7.5


def audit_s7_d1_compact():
    """S7 D1-Compact: 16 HP, 18 PJ301M12 jacks @ 60 deg (6x3), 4 illuminated PB61303_LED keys, full 17.5 mm pots."""
    w = 16*5.08 - .3
    side = (w - 38.5) / 2
    j_crtyd = [
        [(-4.75,-4.75),(4.75,-4.75),(4.75,6.25),(-4.75,6.25)],
        [(-1.6,-7.8),(1.6,-7.8),(1.6,-4.75),(-1.6,-4.75)],
    ]
    j_phys = [
        [(-4.5,-4.5),(4.5,-4.5),(4.5,6.0),(-4.5,6.0)],
        [(-1.25,-7.31),(1.25,-7.31),(1.25,-5.65),(-1.25,-5.65)],
    ]
    def xform(poly, x, y, deg):
        r = math.radians(deg); c, s = math.cos(r), math.sin(r)
        return [(x + px*c - py*s, y + px*s + py*c) for px, py in poly]
    def box(l, t, r, b): return [[(l,t),(r,t),(r,b),(l,b)]]
    def pt_seg(px, py, ax, ay, bx, by):
        vx, vy = bx-ax, by-ay; l2 = vx*vx+vy*vy
        t = max(0.0, min(1.0, ((px-ax)*vx+(py-ay)*vy)/l2)) if l2 else 0.0
        return math.hypot(px-(ax+t*vx), py-(ay+t*vy))
    def cdist(p1, p2):
        def sep(a, b):
            for i in range(len(a)):
                x1,y1 = a[i]; x2,y2 = a[(i+1)%len(a)]
                nx,ny = -(y2-y1), x2-x1; l = math.hypot(nx,ny); nx/=l; ny/=l
                pa = [x*nx+y*ny for x,y in a]; pb = [x*nx+y*ny for x,y in b]
                if max(pa)<min(pb) or max(pb)<min(pa): return True
            return False
        if not sep(p1,p2) and not sep(p2,p1): return 0.0
        return min(pt_seg(px,py,b[i][0],b[i][1],b[(i+1)%len(b)][0],b[(i+1)%len(b)][1])
                   for a,b in ((p1,p2),(p2,p1)) for px,py in a for i in range(len(b)))
    def pdist(pa, pb): return min(cdist(a,b) for a in pa for b in pb)

    led_sw = bounds(here / 'schematic-s7' / 'PB61303_LED.kicad_mod')
    deg = 60.0
    jc0 = [xform(r, 0, 0, deg) for r in j_crtyd]
    xs0 = [p[0] for r in jc0 for p in r]
    x0 = 0.3 + 0.36 - min(xs0); x5 = w - 0.3 - 0.36 - max(xs0)
    jxs = [x0 + i*(x5-x0)/5 for i in range(6)]
    jys = [88.6, 100.1, 111.6]
    items = {
        'display': box(w/2-19.25, 9.75, w/2+19.25, 31.75),
        'encoder': box(w-side/2+encoder[0], rows[3]+encoder[1], w-side/2+encoder[2], rows[3]+encoder[3]),
    }
    for ch in range(4):
        x = w*(ch+.5)/4
        for row, y in enumerate(rows[:3]):
            items[f'pot{ch+1}.{row+1}'] = box(x+pot[0], y+pot[1], x+pot[2], y+pot[3])
        kx, ky = side*(ch%2+.5)/2, rows[3]+(-5.4 if ch<2 else 5.4)
        items[f'key{ch+1}'] = box(kx+led_sw[0], ky+led_sw[1], kx+led_sw[2], ky+led_sw[3])
    for r, jy in enumerate(jys):
        for c, jx in enumerate(jxs):
            items[f'jack{r+1}.{c+1}'] = [xform(poly, jx, jy, deg) for poly in j_crtyd]
    min_gap = min((pdist(items[a], items[b]), a, b) for a,b in itertools.combinations(items, 2))
    margin = min(min(x-.3, w-.3-x, y-9.25, 119.25-y) for ps in items.values() for poly in ps for x,y in poly)
    jp0 = [xform(r, 0, 0, deg) for r in j_phys]
    dx, dy = jxs[1]-jxs[0], jys[1]-jys[0]
    phys_h = pdist(jp0, [[(x+dx,y) for x,y in r] for r in jp0])
    phys_v = pdist(jp0, [[(x,y+dy) for x,y in r] for r in jp0])
    pot_to_plug = (jys[0] - 4.6) - (rows[2] + 5.0)
    print(f'S7 D1-Compact 16 HP (18j @ 60°) · min crtyd {min_gap[0]:.2f} mm ({min_gap[1]}/{min_gap[2]}) · phys jack gap {phys_h:.2f}H/{phys_v:.2f}V mm · margin {margin:.2f} mm · LEVEL->plug {pot_to_plug:.2f} mm')
    assert min_gap[0] >= .05 and phys_h >= .60 and phys_v >= .90 and margin >= .35 and pot_to_plug >= 4.4

if (here / 'schematic-s7' / 'PB61303_LED.kicad_mod').exists():
    audit_s7_d1_compact()
