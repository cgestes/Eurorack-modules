"""Original MODUL.ARCORE illustrations fitted around real panel hardware.

Black mask, exposed ENIG and white ink share the same polygon pipeline as
the functional legends. Covered copper supplies the subtle black relief;
there is no simulated orange copper in the manufacturing artwork.
"""
import math
from klayout import db
from shapely import LineString, Point, Polygon, box
from shapely.affinity import scale
from shapely.ops import unary_union
from artwork import region, U, lettering
from geometry import offset, repair, clean

TITLES = {
    'hypster': ('HYPSTER', 'ORBITS OUT OF ORDER'),
    'triple-sloth': ('TRIPLE SLOTH', 'TAKE THE LONG WAY'),
    'bongo-fury': ('BONGO FURY', 'HIT / RING / REPEAT'),
    'lets-splosh': ("LET’S SPLOSH", 'MIX IT UP'),
    'choral-generator': ('CHORAL GENERATOR', 'THREE VOICES / ONE MACHINE'),
    'razors': ('RAZORS', 'CUT THE SIGNAL'),
    'valmorification': ('VALMORIFICATION', ''),
    'beat-freqs': ('BEAT FREQS', 'CLOCKWORK COLLISIONS'),
    'bindubba': ('BINDUBBA', 'THE SEQUENCE LOOM'),
    'divide-and-conquer': ('DIVIDE & CONQUER', 'TIME IN PIECES'),
}

MOTIFS = {
    'hypster': 'Interlocked orbital ribbons',
    'triple-sloth': 'Three wandering contour fields',
    'bongo-fury': 'Three struck resonator chambers',
    'lets-splosh': 'Liquid mixing vessels and ripples',
    'choral-generator': 'Three coupled resonant chambers',
    'razors': 'Twin serrated blades',
    'valmorification': 'Folded rise and fall contours',
    'beat-freqs': 'Four mechanical escapements',
    'bindubba': 'Woven rows and columns with gate rollers',
    'divide-and-conquer': 'A branching clock-splitting machine',
}


class Drawing:
    def __init__(self):
        self.shapes = {'gold': [], 'white': [], 'relief': []}
        self.strokes = []

    def add(self, shape, ink='gold'):
        if not shape.is_empty:
            self.shapes[ink].append(shape)

    def line(self, points, width=.26, ink='gold'):
        if len(points) > 1:
            self.strokes.append((LineString(points),width,ink))

    def rect(self, x, y, w, h, width=.3, ink='gold', radius=0):
        shape = box(x+radius, y+radius, x+w-radius, y+h-radius)
        if radius:
            shape = shape.buffer(radius, quad_segs=12)
        self.strokes.append((shape.boundary,width,ink))

    def ellipse(self, x, y, rx, ry=None, width=.26, ink='gold'):
        ry = rx if ry is None else ry
        shape = scale(Point(x, y).buffer(1, quad_segs=64), rx, ry)
        self.strokes.append((shape.boundary,width,ink))

    def arc(self, x, y, rx, ry, start, end, width=.26, ink='gold'):
        n = max(24, int(abs(end-start)/2))
        self.line([(x+rx*math.cos(math.radians(start+(end-start)*i/n)),
                    y+ry*math.sin(math.radians(start+(end-start)*i/n)))
                   for i in range(n+1)], width, ink)

    def hatch(self, shape, step=1.1, width=.24, slope=-1):
        x0,y0,x1,y1=shape.bounds
        span=(x1-x0)+(y1-y0)+2
        for i in range(int(span/step)+3):
            a=x0-(y1-y0)-1+i*step
            cut=LineString([(a,y1),(a+(y1-y0)*(-slope),y0)]).intersection(shape.buffer(-width/2))
            if not cut.is_empty:self.strokes.append((cut,width,'gold'))

    def screw(self, x, y, r=.9):
        self.ellipse(x,y,r,width=.24)
        self.line([(x-r*.45,y+r*.45),(x+r*.45,y-r*.45)],.23,'white')

    def wave(self, x0, x1, y, amplitude, period, phase=0, width=.24, ink='gold'):
        self.line([(x0+(x1-x0)*i/160,
                    y+amplitude*math.sin((x0+(x1-x0)*i/160)/period+phase))
                   for i in range(161)],width,ink)

    def regions(self, clip):
        # Clip centre lines before buffering. This keeps round, constant-width
        # ends beside controls instead of acute fragments repaired into blobs,
        # and drops tiny clipped dust fragments from longer background strokes.
        caches={}
        def keep_parts(geom, min_len):
            if geom.is_empty:return []
            if isinstance(geom, LineString):
                return [geom] if geom.length>=min_len else []
            if hasattr(geom, 'geoms'):
                out=[]
                for g in geom.geoms:out.extend(keep_parts(g, min_len))
                return out
            return []
        for line,width,ink in self.strokes:
            if width not in caches:caches[width]=clip.buffer(-width/2-.06)
            min_len=1.4 if line.length>=2.0 else 0.0
            parts=keep_parts(line.intersection(caches[width]), min_len)
            if parts:
                self.add(unary_union(parts).buffer(width/2,quad_segs=8),ink)
        return {key:region(unary_union(shapes)) if shapes else db.Region()
                for key,shapes in self.shapes.items()}


def hypster(p, d):
    w=d['width']
    # One continuous knot, with nested lines instead of unrelated decorations.
    for i in range(7):
        phase=i*.05
        pts=[]
        for j in range(361):
            t=2*math.pi*j/360
            x=w/2+(w*.41-i*.60)*math.sin(2*t+phase)
            y=62+(45-i*1.1)*math.sin(3*t-.25)+2*math.sin(7*t+phase)
            pts.append((x,y))
        p.line(pts,.24,'white' if i in (0,6,12) else 'gold' if i%3 else 'relief')
    for x in (2.1,w-2.1):
        p.line([(x,18),(x,114)],.3)
        for y in (19.5,83.5):p.screw(x,y,.65)


def sloth(p, d):
    w=d['width']
    for channel,cx in enumerate((7.3,w/2,w-7.3)):
        for band in range(7):
            pts=[]
            for j in range(221):
                y=16+j*101/220
                x=cx+3.0*math.sin(y/(10+channel*3)+channel*1.6)+.45*math.sin(y/3)
                x+=(band-3)*.65
                pts.append((x,y))
            p.line(pts,.24,'white' if band in (0,6) else 'gold')
    for y in (34.7,71.5,88,103.7):
        p.arc(w/2,y,16,2.7,15,165,.3)


def bongo(p, d):
    w=d['width']
    for py,jy in zip((24,58,92),(41,75,109)):
        # A pair of drum heads sits in a common riveted resonator body.
        p.rect(2.4,py-5.0,w-4.8,24,.4,radius=2.1)
        p.rect(3.8,py-3.6,w-7.6,21.2,.25,radius=1.3)
        for x in (10.15,30.15):
            for r in (8.5,9.3):p.ellipse(x,py,r,r*.75,.25)
            for k in range(5):
                p.line([(x-6+k*3,py+6.6),(x-4+k*2,py+13)],.25)
        for x in (3.4,w-3.4):
            p.screw(x,py+13.5,.75)
        for i in range(7):
            pts=[]
            for j in range(101):
                x=3+j*(w-6)/100
                y=jy+7.6+i*.64+1.25*math.sin((x-5)*1.6)*math.exp(-(x-3)/10)
                pts.append((x,y))
            p.line(pts,.24,'white' if i==3 else 'gold')


def splosh(p, d):
    w=d['width']
    for row,y in enumerate((28,53,78,103)):
        p.rect(2,y-8,w-4,19,.3,radius=2.7)
        for i in range(9):
            pts=[]
            for j in range(171):
                x=3+(w-6)*j/170
                yy=y+9.4+i*.62+1.5*math.sin(x/5.5+row*.9)+.7*math.sin(x/2.5+row)
                pts.append((x,yy))
            p.line(pts,.24,'white' if i in (2,7) else 'gold')
        for x in (18.45,30.3,42.15,54):
            p.arc(x,y+11,3.8,2.8,10,170,.26)
        p.screw(3.2,y+7,.65)


def choral(p, d):
    w=d['width']
    for row,y in enumerate((24,44,64)):
        p.rect(3.8,y-7.8,w-7.6,16.3,.4,radius=2.2)
        p.rect(4.9,y-6.7,w-9.8,14.1,.24,radius=1.5)
        for x in (13,35,57):
            p.ellipse(x,y,9.3,8.0,.3)
            for dx in (-9.8,-8.6,8.6,9.8):p.line([(x+dx,y-4),(x+dx,y+4)],.24)
        for x in (5.7,w-5.7):p.screw(x,y+6.0,.65)
    # A fluted return manifold and the three wave bands below the chambers.
    for i in range(10):
        p.wave(4,w-4,73.4+i*.55,1.1,4.4,i*.08,.23,'white' if i in (0,5) else 'gold')
    for x in (13,35,57):
        for off in (-7.2,-6.2,6.2,7.2):
            p.line([(x+off,83),(x+off,116)],.24)
    p.rect(71.5,81,15.2,36.3,.35,radius=2)


def razors(p, d):
    w=d['width']
    for side in (-1,1):
        edge=1.25 if side==-1 else w-1.25
        pts=[(edge,16.5)]
        for n in range(18):
            y=17+n*3.1
            pts.extend([(edge,y),(edge-side*2.7,y+1.2),(edge-side*.75,y+2.7)])
        pts.append((edge,75.2))
        p.line(pts,.32)
        p.line([(edge-side*1.0,17),(edge-side*1.0,74)],.85,'relief')
    for y in (75.2,89.7,103.7,116.8):
        for i in range(4):
            p.line([(1.6,y+i*.55),(7.1,y+i*.55-1.2),(12.8,y+i*.55+1.2),(w-1.6,y+i*.55)],.23,'white' if i==1 else 'gold')


def valmor(p, d):
    w=d['width']
    for i in range(5):
        pts=[]
        for j in range(241):
            y=15.0+j*101/240
            wave=2*abs(((y/28+.12)%1)-.5)-.5
            x=w/2+wave*14+(i-2)*.85
            pts.append((x,y))
        p.line(pts,.25,'white' if i in (0,5) else 'gold')
    for y in (75.8,90.0,104.0,117):
        p.line([(1.3,y),(5,y),(10,y-2.1),(14.8,y+1.5),(w-1.3,y)],.3)


def escapement(p, x, y, r):
    p.ellipse(x,y,r,r,.4)
    p.ellipse(x,y,r-1.05,r-1.05,.25)
    for i in range(24):
        a=i*math.pi/12
        p.line([(x+(r-.7)*math.cos(a),y+(r-.7)*math.sin(a)),
                (x+(r+.75)*math.cos(a),y+(r+.75)*math.sin(a))],.28)
    for i in range(4):
        a=i*math.pi/2+math.pi/4
        p.line([(x+4.4*math.cos(a),y+4.4*math.sin(a)),
                (x+(r-1.7)*math.cos(a),y+(r-1.7)*math.sin(a))],.38,'white')


def beat(p, d):
    w=d['width']
    p.rect(2.2,16.5,w-4.4,90.5,.45,radius=1.6)
    for row,y in enumerate((29.5,51.5,73.5,95.5)):
        escapement(p,w/2,y,9.25)
        for side in (-1,1):
            p.line([(w/2+side*7.7,y-5.5),(w/2+side*11,y-5.5),
                    (w/2+side*11,y+5.5),(w/2+side*7.7,y+5.5)],.35)
        p.hatch(box(w/2-7.0,y-1.0,w/2+7.0,y+1.0),step=1.1,width=.25)
    for x in (2.9,w-2.9):
        p.screw(x,18,.65)


def divide(p, d):
    w=d['width'];cx=w/2
    p.rect(2.0,17.1,w-4,99.5,.42,radius=1.3)
    p.rect(3.1,18.2,w-6.2,97.3,.24,radius=.8)
    for x in (cx-1.0,cx+1.0):p.line([(x,18),(x,116)],.32)
    for y in (29.5,62.5,95.5):
        p.line([(cx-6,y-2),(cx-2,y+2),(cx+2,y-2),(cx+6,y+2)],.42,'white')
        p.line([(cx-6,y),(cx-2,y+4),(cx+2,y),(cx+6,y+4)],.28)
    for y in (40.5,51.5,73.5,84.5,106.5):
        p.line([(cx,y-2.0),(cx-6.0,y+1.9),(5.5,y+1.9)],.28)
        p.line([(cx,y-2.0),(cx+6.0,y+1.9),(w-5.5,y+1.9)],.28)
    for y in (19.5,114.3):
        for x in (3.7,w-3.7):p.screw(x,y,.65)


def bindubba(p, d):
    pots=[c for c in d['controls'] if c['ref'].startswith('RV') and int(c['ref'][2:])<=16]
    xs=sorted({c['x'] for c in pots});ys=sorted({c['y'] for c in pots})
    # Woven warp and weft between the actual 4x4 controls. The crossings
    # alternate relief and gold instead of drawing false electrical links.
    for row,y in enumerate(ys):
        for k in range(7):
            pts=[]
            for j in range(201):
                x=2+j*85/200
                yy=y+9.0+k*.55+1.3*math.sin((x-xs[0])*math.pi/11+row*math.pi)
                pts.append((x,yy))
            p.line(pts,.24,'white' if k==3 else 'gold')
    for col,x in enumerate(xs):
        for k in range(5):
            pts=[]
            for j in range(201):
                y=14+j*81/200
                xx=x+10+(k-2)*.6+1.4*math.sin((y-ys[0])*math.pi/11+col*math.pi)
                pts.append((xx,y))
            p.line(pts,.25,'white' if k==2 else 'relief' if k%2 else 'gold')
    # Gate bank rollers and an outer return shaft frame the woven field.
    for x in (97,115):
        p.rect(x-6.1,18.0,12.2,97.0,.4,radius=4.8)
        for xx in (x-7.0,x+7.0):p.line([(xx,20),(xx,114)],.23)
        p.ellipse(x,18,3.5,1.3,.27)
        p.ellipse(x,115,3.5,1.3,.27)
    p.line([(89,14.7),(89,116.3)],.4)
    for y in (16.1,92.9,115.2):p.screw(89,y,.8)
    p.rect(125.1,12.0,15.8,103.2,.4,radius=2.5)
    for y in (18.55,48.55):
        p.arc(133,y,8.2,8.2,15,345,.26)
        p.arc(133,y,9.1,9.1,15,345,.25)
    for x in sorted({c['x'] for c in d['controls'] if c['ref'] in ('J10','J11','J12','J31')}):
        p.rect(x-5.7,96.7,11.4,20.8,.3,radius=2.4)


ARTISTS = {'hypster':hypster,'triple-sloth':sloth,'bongo-fury':bongo,
           'lets-splosh':splosh,'choral-generator':choral,'razors':razors,
           'valmorification':valmor,'beat-freqs':beat,'bindubba':bindubba,
           'divide-and-conquer':divide}


def jack_outline(d, c):
    """Half side of the square gold outline drawn round an output jack."""
    choral_mix=d['slug']=='choral-generator' and c['label']=='OUT ALL'
    return c.get('outline_radius', 4.2 if d['hp']==4 else 4.4 if choral_mix else 4.9)


def label_boxes(white, margin):
    """One box per label, words included, grown by margin micrometres."""
    boxes=db.Region()
    for word in offset(white,650).each_merged():
        boxes.insert(word.bbox().enlarged(margin-650,margin-650))
    return boxes


def tagline(text, x, y, max_width):
    words=text.split(); widths=[len(w)*1.4 for w in words]
    total=sum(widths)+1.2*(len(words)-1)
    if total>max_width:return db.Region()
    result=db.Region();left=x-total/2
    for word,width in zip(words,widths):
        result+=lettering(word,left+width/2,y,2.3,width,face='small',gap=.25)
        left+=width+1.2
    return result


def embellish(d, gold, white, allowed):
    """Keep the functional marks and hardware clear, then clean plotted shapes."""
    drawing=Drawing();ARTISTS[d['slug']](drawing,d)
    bodies=[]
    for c in d['controls']:
        radius={'pot':c.get('knob_diameter',12.5)/2+.75,'jack':4.7,
                'switch':4.7,'led':c['hole']/2+.8}[c['kind']]
        bodies.append(Point(c['x'],c['y']).buffer(radius,quad_segs=32))
        if c['kind']=='jack' and c.get('output'):
            # Ornament stops at the outline; none is left loose inside it.
            r=jack_outline(d,c);bodies.append(box(c['x']-r,c['y']-r,c['x']+r,c['y']+r))
    field=region(box(.9,14.9 if d['slug']!='bindubba' else 12.5,
                     d['width']-.9,117.7).difference(unary_union(bodies))) & allowed
    # Leave whole labels quiet: a merged offset protects counters and gaps,
    # while the slightly larger mark keepout separates ornament from scales.
    label_guard=label_boxes(white,650)
    if d['slug']=='choral-generator':
        # Keep the left chamber borders clear of the gold 1 / 2 / 3 row numerals.
        for y in (24,44,64):
            label_guard+=region(box(2.7,y-2.5,6.2,y+2.3))
    mark_guard=offset(gold,380)
    field=field-label_guard-mark_guard
    polygons=[]
    for poly in field.each_merged():
        polygons.append(Polygon([(q.x/U,q.y/U) for q in poly.each_point_hull()],
                        [[(q.x/U,q.y/U) for q in poly.each_point_hole(i)] for i in range(poly.holes())]))
    art=drawing.regions(unary_union(polygons))
    # A single exposed-metal engraving avoids fine mask slivers at crossed
    # decorative lines; white remains the functional legend colour.
    art_gold=clean(art['gold']|art['white'],170,170,153).merged()
    art_gold=art_gold.with_area(0,round(.25*U*U),True) # Drop specks left by clipping.
    gold_source=gold|art_gold
    for separation in (350,500,700,1000):
        gold=repair(gold_source-offset(white,separation),150)
        if white.separation_check(gold,150).is_empty():break
    else:raise ValueError('Illustration crosses the silk/mask clearance')
    relief=repair((art['relief'] & field)-offset(white,210),180)
    copper_source=(offset(gold,110)|gold|relief)&allowed
    try:
        copper=repair(copper_source,153)|gold
    except ValueError:
        # Hidden copper can bridge the narrow gaps between adjacent gold
        # engravings. Close those gaps rather than grow repeated local bumps.
        copper=clean(copper_source,170,220,153)|gold
    # Feature repair may expand a corner. The panel apertures remain a hard
    # boundary; never let that expansion consume the native hole clearance.
    # allowed has 0.55 mm drill clearance; retain at least 0.51 mm here,
    # including a 0.01 mm reserve over the native 0.50 mm rule.
    copper=copper & offset(allowed,40)
    return copper,gold,white
