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
from artwork import region, U, lettering, font
from geometry import offset, repair, clean

TITLES = {
    'hypster': ('HYPSTER', 'LIKED CHAOS BEFORE IT WAS COOL'),
    'triple-sloth': ('TRIPLE SLOTH', 'DOES NOTHING. THREE TIMES.'),
    'bongo-fury': ('BONGO FURY', 'HIT / RING / REPEAT'),
    'lets-splosh': ("LET’S SPLOSH", 'MIX IT UP'),
    'choral-generator': ('CHORAL GENERATOR', 'NINE SINGERS, NO REHEARSAL'),
    'razors': ('RAZORS', 'CUT THE SIGNAL'),
    'valmorification': ('VALMORIFICATION', ''),
    'beat-freqs': ('BEAT FREQS', 'CLOCKWORK COLLISIONS'),
    'bindubba': ('BINDUBBA', 'THE SEQUENCE LOOM'),
    'divide-and-conquer': ('DIVIDE & CONQUER', 'TIME IN PIECES'),
}

MOTIFS = {
    'hypster': 'A bearded face woven from orbital ribbons',
    'triple-sloth': 'A sleepy sloth with three contour-line arms',
    'bongo-fury': 'Three struck resonator chambers',
    'lets-splosh': 'Liquid mixing vessels and ripples',
    'choral-generator': 'Nine singers in three resonant stalls',
    'razors': 'Twin serrated blades',
    'valmorification': 'Folded rise and fall contours',
    'beat-freqs': 'Four mechanical escapements',
    'bindubba': 'Woven rows and columns with gate rollers',
    'divide-and-conquer': 'A branching clock-splitting machine',
}

# Line creatures: their longer taglines keep each letter's own width.
CREATURES = ('hypster', 'triple-sloth', 'choral-generator')


def steps(a, b, n):
    return [a+(b-a)*i/(n-1) for i in range(n)]


def smooth(points, close=False, k=14):
    """Catmull-Rom curve through the points."""
    n=len(points)
    def at(i):
        if close:return points[i%n]
        if i<0:return tuple(2*a-b for a,b in zip(points[0],points[1]))
        if i>=n:return tuple(2*a-b for a,b in zip(points[-1],points[-2]))
        return points[i]
    out=[]
    for i in range(n if close else n-1):
        q=[at(i+j) for j in (-1,0,1,2)]
        for j in range(k):
            u=j/k
            out.append(tuple(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-e)*u*u+(3*b-a-3*c+e)*u**3)
                             for a,b,c,e in zip(*q)))
    return out+[tuple(points[0] if close else points[-1])]


def mirror(points, cx):
    return [(2*cx-x,y) for x,y in points]


def arc_points(x, y, rx, ry, start, end, n=40):
    return [(x+rx*math.cos(math.radians(a)),y+ry*math.sin(math.radians(a)))
            for a in steps(start,end,n+1)]


def ribbon(points, n, width):
    """n nested lines along a path. width is a function of 0..1 along it."""
    normals=[]
    for i in range(len(points)):
        (ax,ay),(bx,by)=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        size=math.hypot(bx-ax,by-ay) or 1
        normals.append((-(by-ay)/size,(bx-ax)/size))
    widths=[width(i/(len(points)-1)) for i in range(len(points))]
    return [[(x+nx*w*(k/(n-1)-.5),y+ny*w*(k/(n-1)-.5))
             for (x,y),(nx,ny),w in zip(points,normals,widths)] for k in range(n)]


def band(lines):
    """The area between the outer lines of a ribbon."""
    return Polygon(lines[0]+lines[-1][::-1]).buffer(0)


class Drawing:
    def __init__(self):
        self.shapes = {'gold': [], 'white': [], 'relief': []}
        self.solids = []
        self.strokes = []

    def solid(self, shape):
        """A filled gold shape, clipped to the free field like the lines."""
        self.solids.append(shape)

    def cover(self, shape, gap=.42):
        """Put a shape in front: lines drawn so far stop short of it."""
        front=shape.buffer(gap)
        cut=[(g.difference(front),w,ink) for g,w,ink in self.strokes]
        self.strokes=[s for s in cut if not s[0].is_empty]

    def inside(self, shape, lines, width=.24):
        for points in lines:
            part=LineString(points).intersection(shape)
            if not part.is_empty:self.strokes.append((part,width,'gold'))

    def edge(self, shape, width=.36):
        self.strokes.append((shape.exterior,width,'gold'))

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
        for shape in self.solids:self.add(shape.intersection(clip))
        return {key:region(unary_union(shapes)) if shapes else db.Region()
                for key,shapes in self.shapes.items()}


def hypster(p, d):
    """A face round the controls: beanie, glasses, moustache and a woven beard."""
    w=d['width'];c=w/2
    # The beard interlaces the orbital ribbons: each crossing goes over or under.
    def half(y):return 28.6 if y<79 else 28.6*max(0,1-((y-79)/38.4)**2)
    ribbons=[]
    for i in range(9):
        path=[(c+max(.2,half(y)-1.8)*math.sin((y-58)/60*math.pi*1.1+2*math.pi*i/9),y)
              for y in steps(58,117.2,150)]
        ribbons.append(ribbon(path,6,lambda t:3*min(1,.35+half(58+59.2*t)/12)))
    jaw=[(4.3,59.6),(4.7,65),(7.6,70.2),(15,69.6),(21.5,72)]
    jaw=smooth(jaw+[(c,73.4)]+mirror(jaw,c)[::-1])
    side=[(c-half(y)-.05,y) for y in steps(59.6,117.4,120)]
    beard=Polygon(jaw+mirror(side,c)+side[::-1]).buffer(0).buffer(-.5)
    bands=[band(r) for r in ribbons];under=[[] for _ in ribbons]
    for i in range(len(bands)):
        for j in range(i+1,len(bands)):
            crossing=bands[i].intersection(bands[j])
            for part in getattr(crossing,'geoms',[crossing]):
                if part.area<=.2:continue
                swap=(int((part.centroid.y+3)//9)+i+j)%2
                over,below=(i,j) if swap else (j,i)
                under[below].append(bands[over].intersection(part.buffer(2.2)).buffer(.45))
    for lines,hidden in zip(ribbons,under):
        p.inside(beard.difference(unary_union(hidden)),lines,.25)
    for line in (jaw,side,mirror(side,c)):p.line(line,.36)
    for s in (-1,1):p.line([(c+s*28.65,59.6),(c+s*26,59.6)],.36)
    # Knitted beanie with a ribbed cuff that leaves room for the labels.
    dome=Polygon([(c+u*28.2,32.2-17*(1-abs(u)**4.2)**(1/4.2)) for u in steps(-1,1,90)])
    for k in range(13):
        y=13.7+k*1.55
        p.inside(dome.buffer(-.55),[[(c+i*1.5,y+(1.5 if i%2 else 0)) for i in range(-20,21)]],.26)
    p.edge(dome,.4)
    cuff=box(2.6,33.2,w-2.6,34.4).buffer(1.2);p.cover(cuff,.3);p.edge(cuff,.4)
    for k in range(37):
        x=3.3+k*1.5
        if x<w-2.5 and min(abs(x-10.3)-4.9,abs(x-c)-3.4,abs(x-50.3)-4.9)>0:
            p.line([(x,32.5),(x,35.1)],.3)
    # Glasses and nose
    for dy in (0,.9):p.line(arc_points(c,43.4+dy,13,4.6,200,340),.36)
    for x in (10.3,50.3):
        p.cover(Point(x,44).buffer(9.35),.3)
        p.ellipse(x,44,9.25,width=.44);p.ellipse(x,44,8.5)
    p.arc(c,44,8.4,8.2,35,145,.32)
    # Ears, with the frame screws as earrings
    for s in (-1,1):
        p.arc(c+s*27.4,53.6,1.7,2.3,-100 if s>0 else 280,100 if s>0 else 80,.34)
        p.screw(c+s*27.3,57.3,.85)
    # Moustache: solid tips, combed with grooves that stop before they crowd.
    def thick(t):
        rise=math.sin(math.pi/2*min(1,max(0,t-.06)/.32))**1.5
        return .55+4.1*rise*(1 if t<.38 else max(0,1-(t-.38)/.42)**.9)
    path=smooth([(29.7,51.75),(26.7,51.8),(23,53.9),(19.4,56.1),(16.4,56.3),
                 (14.8,54.9),(15.3,53.4),(16.7,53.6)])
    lines=ribbon(path,61,thick);last=len(path)-1
    hair=band(lines).difference(box(25.7,52.7,35,57)).buffer(-.22).buffer(.22)
    for k,reach in ((1,2),(2,1),(3,3),(4,1),(5,2)):
        groove=[q for i,q in enumerate(lines[k*10])
                if i>len(path)*.12 and thick(i/last)*reach/6>.56]
        if len(groove)>2:hair=hair.difference(LineString(groove).buffer(.14))
    for shape in (hair,scale(hair,-1,1,origin=(c,0))):
        p.cover(shape,.45);p.solid(shape)


def sloth(p, d):
    """A sleepy face over three hanging arms, one per wandering contour field."""
    w=d['width'];c=w/2;outs=(8,20.15,32.3)
    for x in outs:
        for k in range(14):
            off=(k/13-.5)*10.6;end=104.9+(1.1 if k%2 else 0)-abs(k-6.5)*.35
            pts=[(x+off*(1-.12*max(0,(y-96)/10))+.7*math.sin(y/7.5+.4)
                  +.32*math.sin(y/2.6+k*.9),y) for y in steps(47.3,end,140)]
            outer=k in (0,13)
            p.line([q for q in pts if q[1]<101.8] if outer else pts,.36 if outer else .24)
    # The middle hand hangs free; the outer two hold their jacks.
    for dx in (-3.35,0,3.35):
        x=c+dx+.05
        claw=(smooth([(x-1.05,105.6),(x-1.2,110),(x-.65,114.4),(x+.45,117.2)])
              +smooth([(x+.45,117.2),(x+1.15,112.5),(x+1,105.6)])[1:])
        p.cover(Polygon(claw).buffer(0),.3);p.line(claw,.36)
        p.line(smooth([(x-.08,107),(x-.1,110.8),(x+.25,113.8)]),.26)
    for x in (outs[0],outs[2]):
        for s in (-1,1):
            k=.955 if (x-c)*s>0 else .93
            p.line(smooth([(x+s*5.6,103),(x+s*6.85*k,107.4),(x+s*6.8*k,112.6),(x+s*5.45,117.1)]),.36)
            p.line(smooth([(x+s*5.55,106.2),(x+s*5.75,110),(x+s*5.45,117.1)]),.26)
    p.cover(Polygon(smooth([(c,13),(w+2,13),(w+2,36),(36.4,47.2),(27,47.6),(c,48.2),
                            (13.3,47.6),(3.9,47.2),(-2,36),(-2,13)],close=True)),.4)
    for s in (-1,1):
        x=c+s*10
        # Fringe parted in the middle, following the brows
        side=box(c+.3,0,w,30) if s>0 else box(0,0,c-.3,30)
        for k in range(9):
            r=10.6+k*.66;first=18+k*2+(5 if k%2 else 0)
            p.inside(side,[[(x-s*r*math.cos(math.radians(a)),
                             25-r*math.sin(math.radians(a))*(.985-.012*k))
                            for a in steps(first,178,80)]])
        # Drooping eye stripes
        cheek=box(x+2.7,0,60,60) if s>0 else box(-9,0,x-2.7,60)
        for k in range(6):
            p.inside(cheek,[smooth([(x+s*(6-k*1.5),32.6+k*.35),(x+s*(7.4-k*.9),35+k*.55),
                                    (x+s*(8.7-k*.66),39+k*.55),(x+s*(8.75-k*.7),44.2)])])
        # Heavy lids
        p.cover(Point(x,25).buffer(8.6),.35);p.arc(x,25,8.6,8.6,0,180)
        for r in (8.6,9.2,9.8):p.arc(x,25,r,r,180,360,.36 if r==8.6 else .26)
        for q in (-1,1):p.line([(x+q*7.95,25),(x+q*(9.7 if q==s else 9.75),25)],.5)
    # Muzzle, smile, nose and chin
    muzzle=[smooth([(c-1.5-k*.62,28.6-k*.75),(c-3.9-k*.62,30.9),
                    (c-4.35-k*.75,33.2+k*.1),(c-3.3-k*.7,35.3+k*.2)]) for k in range(3)]
    p.cover(Polygon(muzzle[-1]+mirror(muzzle[-1],c)[::-1]).buffer(0),.4)
    for line in muzzle:p.line(line,.24);p.line(mirror(line,c),.24)
    smile=arc_points(c,34.9,7,4,14,166)
    p.cover(Polygon(smile+[(c-5.4,35),(c+5.4,35)]).buffer(0),.42)
    nose=Polygon(smooth([(c,29.8),(c+3.2,30.3),(c+3.1,32.2),(c,34.4),(c-3.1,32.2),
                         (c-3.2,30.3)],close=True))
    shine=Polygon(smooth([(c-2.2,30.9),(c-.6,30.6),(c-.8,31.3),(c-2.1,31.6)],close=True))
    p.cover(nose,.4);p.solid(nose.difference(shine))
    p.line([(c,34.4),(c,38.9)],.36);p.line(smile,.4)
    for k in range(3):
        p.line(arc_points(c,40.5+k*.1,6.6+k*.55,4.6+k*.72,28-k*3,152+k*3),.36 if k==2 else .24)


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


def singer(p, x, y, hair, awake=False):
    """One face round a pot, which is its open mouth."""
    def curve(a, ry):
        cx,sy=math.cos(a),math.sin(a)
        return (x+math.copysign(9*abs(cx)**.625,cx),y+math.copysign(ry*abs(sy)**.625,sy))
    face=Polygon([curve(a,8.95 if math.sin(a)<0 else 8.5) for a in steps(0,2*math.pi,121)])
    if hair=='bob':
        shape=box(x-9.7,y-9.7,x+9.7,y+6.8).buffer(.9);p.cover(shape,.35);p.edge(shape,.34)
        for s in (-1,1):p.line([(x+s*9.8,y-3),(x+s*9.8,y+7)],.26)
    elif hair=='long':
        for s in (-1,1):
            p.cover(Polygon(smooth([(x+s*3.6,y-9.2),(x+s*8.6,y-8.6),(x+s*10.6,y-3),
                                    (x+s*10.8,y+9.4)])+[(x+s*8.4,y+9.4),(x,y)]),.3)
            for k in range(2):
                p.line(smooth([(x+s*(6.3+k*.3),y-9+k*.62),(x+s*(9.2-k*.45),y-7.2+k*.4),
                               (x+s*(10.7-k*.6),y-2.5),(x+s*(10.8-k*.62),y+9.2-k*.5)]),.26 if k else .34)
    elif hair=='bun':
        for s in (-1,1):
            p.cover(Point(x+s*8.5,y-8.1).buffer(2.3),.3)
            for r in (2.3,1.6,.9):p.ellipse(x+s*8.5,y-8.1,r)
    elif hair=='curl':
        for a in range(166,375,16):
            cx,cy=x+9.3*math.cos(math.radians(a)),y-.4+9.2*math.sin(math.radians(a))
            p.cover(Point(cx,cy).buffer(1.5),.1);p.ellipse(cx,cy,1.45,width=.28)
    elif hair=='spike':
        pts=[]
        for i in range(29):
            a=math.radians(172+7*i);rx,ry=(11.3,11) if i%2 else (9.4,9.4)
            pts.append((x+rx*math.cos(a),y-.3+ry*math.sin(a)))
        p.cover(Polygon(pts),.3);p.line(pts,.3)
    elif hair=='tuft':
        for s in (-1,1):
            for k in range(3):
                p.line(smooth([(x+s*9.4,y-2.6+k*2.1),(x+s*10.6,y-3+k*2.1),(x+s*10.7,y-4.2+k*2.1)]),.32)
    elif hair=='headphones':
        for s in (-1,1):
            left=x+min(s*9,s*10.9);p.cover(box(left,y-3.4,left+1.9,y+3.4),.3)
            p.rect(left,y-3.4,1.9,6.8,.34,radius=.8);p.line([(x+s*9.95,y-2.1),(x+s*9.95,y+2.1)])
            p.line(smooth([(x+s*9.9,y-3.6),(x+s*9.6,y-6.4),(x+s*7.4,y-8.9),(x+s*3.6,y-9.9)]),.4)
    p.cover(face,.32);p.edge(face)
    for s in (-1,1):
        if awake:
            ex,ey=x+s*6.95,y-6.95
            p.cover(Point(ex,ey).buffer(1.35),.3);p.ellipse(ex,ey,1.35,width=.34)
            p.solid(Point(ex-s*.25,ey+.2).buffer(.5))
        else:p.arc(x+s*6,y-5.95,1.12,1.05,195,345,.46)
        p.ellipse(x+s*7.7,y+4.1,.55,width=.24)


def choral(p, d):
    """Three chambers as choir stalls, over the robes of the front row."""
    w=d['width'];columns=(13,35,57)
    stalls=(('long','tuft','headphones'),('bun','spike','bob'),('curl','bun','spike'))
    for row,(y,hair) in enumerate(zip((24,44,64),stalls)):
        p.rect(3.8,y-7.8,w-7.6,16.3,.4,radius=2.2)
        inner=box(6.4,y-5.2,w-6.4,y+5.9).buffer(1.5,quad_segs=12)
        p.inside(box(24,0,w,130),[inner.exterior.coords])
        p.screw(w-5.7,y+6,.65)
        for x,style in zip(columns,hair):
            singer(p,x,y,style,awake=row==1 and style=='spike')
    # The wave band now runs from the last robe into OUT ALL.
    for i in range(10):p.wave(64,w-4,73.3+i*.57,.95,1.25,i*.05,.23)
    # Robes: shoulders that fall as the paired column lines, and a collar.
    for x in columns:
        folds=[]
        for k in range(5):
            q=10.3-k*.8
            folds.append([(x-q,117)]+smooth([(x-q,86),(x-q+.1,80.5+k*.35),(x-q+1.5,76.6+k*.6),
                                              (x-6.2+k*.35,74.7+k*.72),(x-3.4,74+k*.8)]))
        p.cover(Polygon(folds[0]+mirror(folds[0],x)[::-1]),.4)
        for k,line in enumerate(folds):
            for side in (line,mirror(line,x)):p.line(side,.24 if k else .34)
        for k in range(3):
            p.line([(x-3+k*.9,73.4),(x,79.2-k*1.35),(x+3-k*.9,73.4)],.24 if k else .34)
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


def natural_tagline(text, x, y, max_width):
    """A tagline with one horizontal scale, so every letter keeps its own width."""
    size,gap,space=2.3,.25,1.3
    face=font('small');glyphs=face.getBestCmap();em=face['head'].unitsPerEm
    words=text.split();inks=[]
    for word in words:
        shapes=[face['glyf'][glyphs[ord(c)]] for c in word]
        inks.append(sum(s.xMax-s.xMin for s in shapes)/em*size)
    fixed=sum((len(w)-1)*gap for w in words)+space*(len(words)-1)
    stretch=min(1.04,(max_width-fixed)/sum(inks))
    if stretch<.8:raise ValueError('Tagline does not fit: '+text)
    widths=[ink*stretch+(len(w)-1)*gap for ink,w in zip(inks,words)]
    result=db.Region();left=x-(sum(widths)+space*(len(words)-1))/2
    for word,width in zip(words,widths):
        result+=lettering(word,left+width/2,y,size,width,face='small',gap=gap)
        left+=width+space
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
