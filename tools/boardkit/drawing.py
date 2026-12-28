"""Line drawings for a front: curves, clipping around the controls, and label boxes."""

import math

from klayout import db
from shapely import LineString, Point, box, Polygon
from shapely.affinity import scale
from shapely.ops import unary_union

from .artwork import region
from .geometry import offset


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
        self.shortest = 1.4  # Clipping leftovers of a long line below this are dropped.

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
            min_len=self.shortest if line.length>=2.0 else 0.0
            parts=keep_parts(line.intersection(caches[width]), min_len)
            if parts:
                self.add(unary_union(parts).buffer(width/2,quad_segs=8),ink)
        for shape in self.solids:self.add(shape.intersection(clip))
        return {key:region(unary_union(shapes)) if shapes else db.Region()
                for key,shapes in self.shapes.items()}


def label_boxes(white, margin):
    """One box per label, words included, grown by margin micrometres."""
    boxes=db.Region()
    for word in offset(white,650).each_merged():
        boxes.insert(word.bbox().enlarged(margin-650,margin-650))
    return boxes
