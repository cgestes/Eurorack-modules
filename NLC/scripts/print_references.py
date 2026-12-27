"""Print every part reference on an electronics board, without touching copper.

Run with KiCad Python:
  print_references.py apply <slug>...   place the labels and save the board
  print_references.py check <slug>...   read the saved board back and verify it

Each label is upright where it fits and turned 90 degrees where it does not.
It sits nearer its own part than any other part on that side. Where no such
place exists, a short line joins the label to its part.
"""
from pathlib import Path
import collections,hashlib,heapq,json,math,random,sys
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]
# JLCPCB: legend at least 1.0 mm high with 0.15 mm strokes, 0.15 mm from pads.
HEIGHT,WIDTH,STROKE,PAD_GAP=1.0,.68,.15,.15
GAP=PAD_GAP+.005 # placement margin over the checked limit
BODY_GAP,EDGE_GAP=.05,.35
LINE_END=.55 # a line ends within 0.5 mm of its own label, and further than this from others
NEARER=.1 # a label without a line is at least this much nearer its own part

# Printed as well as the reference, beside the same part.
EXTRA={
    'choral-generator':{**{'RV%d0%d'%(c,k):n+str(c) for c in (1,2,3) for k,n in ((4,'BAL'),(5,'DC'),(6,'GN'))},'U90':'78L05'},
    'valmorification':{'Q1':'857','Q2':'847','Q3':'857','Q4':'847'},
    'bongo-fury':{'D304':'DNP','D305':'DNP'},
}

KEEP=[] # Python owners of items KiCad still refers to until the board is saved

def mm(v):return p.ToMM(v)
def vec(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def rect(b):return (mm(b.GetLeft()),mm(b.GetTop()),mm(b.GetRight()),mm(b.GetBottom()))
def box(item):return rect(item.GetBoundingBox())
def union(rs):return (min(r[0] for r in rs),min(r[1] for r in rs),max(r[2] for r in rs),max(r[3] for r in rs))
def hit(a,b,g):return a[0]<b[2]+g and b[0]<a[2]+g and a[1]<b[3]+g and b[1]<a[3]+g
def apart(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
def ink(text):
    s=p.SHAPE_POLY_SET();text.TransformTextToPolySet(s,0,1000,p.ERROR_OUTSIDE);return rect(s.BBox())
def layers(flip):
    return (p.B_SilkS,p.B_Mask,p.B_Fab,p.B_CrtYd) if flip else (p.F_SilkS,p.F_Mask,p.F_Fab,p.F_CrtYd)
def style(t):
    t.SetTextSize(vec(WIDTH,HEIGHT));t.SetTextThickness(p.FromMM(STROKE))

def shapes(f,layer):return [box(g) for g in f.GraphicalItems() if g.GetLayer()==layer and isinstance(g,p.PCB_SHAPE)]
def body(f,flip):
    _,_,fab,court=layers(flip);r=shapes(f,fab) or shapes(f,court);return [union(r)] if r else []
def parts(board,flip):return {f.GetReference():f for f in board.GetFootprints() if f.IsFlipped()==flip and f.Pads()}
def openings(board,flip):
    """Exposed pads and drilled holes on one side, including parts fitted from the other side."""
    mask=layers(flip)[1]
    return [box(a) for f in board.GetFootprints() for a in f.Pads() if a.IsOnLayer(mask) or a.GetDrillSize().x]

def clear(board,slug):
    """Remove labels from an earlier run, and the partial set they replace."""
    known={f.GetReference() for f in board.GetFootprints()}
    extra=EXTRA.get(slug,{});old=known|set(extra.values())|{r+':'+t for r,t in extra.items()}
    gone=[g for g in board.GetDrawings() if g.GetLayer() in (p.F_SilkS,p.B_SilkS) and
          (isinstance(g,p.PCB_SHAPE) or g.GetText() in old)]
    for g in gone:board.Remove(g);KEEP.append(g)

def candidates(size,own,hard,rivals,vias,limits,reach,step):
    """Free places for one label that are nearer its own part than any other."""
    cx,cy=(own[0]+own[2])/2,(own[1]+own[3])/2;found=[];spots=[]
    for angle,(w,h) in size.items():
        X,Y=(own[2]-own[0]+w)/2+reach,(own[3]-own[1]+h)/2+reach;area=(cx-X-w,cy-Y-h,cx+X+w,cy+Y+h)
        H=[(o,g) for o,g in hard if hit(area,o,g)];R=[o for o in rivals if hit(area,o,reach)]
        V=[(x-.15,y-.15,x+.15,y+.15) for x,y in vias if area[0]<x<area[2] and area[1]<y<area[3]]
        nx,ny=int(X/step),int(Y/step)
        for i in range(-nx,nx+1):
            for j in range(-ny,ny+1):
                x,y=cx+i*step,cy+j*step;z=(x-w/2,y-h/2,x+w/2,y+h/2)
                if z[0]<limits[0] or z[1]<limits[1] or z[2]>limits[2] or z[3]>limits[3]:continue
                d=apart(z,own)
                if d>reach or any(hit(z,o,g) for o,g in H):continue
                cost=d+.15*min(abs(x-cx),abs(y-cy))+(1.2 if angle else 0)+.4*sum(hit(z,v,0) for v in V)
                rival=min([apart(z,o) for o in R],default=9);margin=rival-d
                spots.append((cost+4*max(0,.6-rival),z,angle)) # a label on a line should not sit against another part
                if margin>=NEARER:found.append((cost+1.5*max(0,.5-margin),(z,),angle,None))
    return sorted(found,key=lambda c:c[0])[:300],spots

def led(spots,f,own,frame,hard,rivals,reach,limit=300,step=.1):
    """The same free places, each joined to the part by a line that keeps clear of everything."""
    reach+=2;x0,y0=own[0]-reach,own[1]-reach;nx,ny=int((own[2]-own[0]+2*reach)/step)+1,int((own[3]-own[1]+2*reach)/step)+1
    blocked=set()
    for o,g in hard:
        g+=STROKE/2-1e-6
        for i in range(max(0,math.ceil((o[0]-g-x0)/step)),min(nx,math.floor((o[2]+g-x0)/step)+1)):
            for j in range(max(0,math.ceil((o[1]-g-y0)/step)),min(ny,math.floor((o[3]+g-y0)/step)+1)):blocked.add((i,j))
    def at(c):return x0+c[0]*step,y0+c[1]*step
    far,back,queue={},{},[]
    for a in [box(a) for a in f.Pads()]+[own,frame]: # start beside a pad, the body or its outline, clearly nearest this part
        for i in range(max(0,int((a[0]-.4-x0)/step)),min(nx,int((a[2]+.4-x0)/step)+1)):
            for j in range(max(0,int((a[1]-.4-y0)/step)),min(ny,int((a[3]+.4-y0)/step)+1)):
                c=(i,j);q=at(c)*2
                if c in blocked or apart(q,a)>.3 or any(apart(q,o)<apart(q,frame)+.1 for o in rivals):continue
                far[c]=0;back[c]=None;heapq.heappush(queue,(0,c))
    while queue:
        d,c=heapq.heappop(queue)
        if d>far[c]:continue
        for di in (-1,0,1):
            for dj in (-1,0,1):
                q=(c[0]+di,c[1]+dj);n=d+step*math.hypot(di,dj)
                if (di or dj) and 0<=q[0]<nx and 0<=q[1]<ny and q not in blocked and n<far.get(q,reach+1):
                    far[q]=n;back[q]=c;heapq.heappush(queue,(n,q))
    m=GAP+.02+STROKE/2;options=[]
    for cost,z,angle in spots:
        i0,i1=math.floor((z[0]-m-x0)/step),math.ceil((z[2]+m-x0)/step);j0,j1=math.floor((z[1]-m-y0)/step),math.ceil((z[3]+m-y0)/step)
        rim=[(i,j) for i in range(i0,i1+1) for j in (j0,j1)]+[(i,j) for j in range(j0,j1+1) for i in (i0,i1)]
        c=min((c for c in rim if c in far),key=lambda c:(far[c],c),default=None)
        if c and far[c]>=.3:options.append((2+far[c]+.3*cost,z,angle,c))
    def straight(a,b):
        a,b=at(a),at(b);n=int(math.dist(a,b)/.05)+1;area=union([a+a,b+b])
        near=[(o,g) for o,g in hard if hit(area,o,g+STROKE/2)]
        return not any(hit(q+q,o,g+STROKE/2-.002) for k in range(n+1) for q in [(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n)] for o,g in near)
    found=[]
    for cost,z,angle,c in sorted(options)[:limit]:
        path=[c]
        while back[path[-1]]:path.append(back[path[-1]])
        k=0;line=[path[0]] # pull the grid route into as few straight pieces as possible
        while k<len(path)-1:
            k=next(n for n in range(len(path)-1,k,-1) if n==k+1 or straight(path[k],path[n]));line.append(path[k])
        line=[at(q) for q in line];h=STROKE/2;dots=[]
        for a,b in zip(line,line[1:]):
            n=int(math.dist(a,b)/.12)+1;dots+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n+1)]
        if any(hit(q+q,o,g+h-.004) for q in dots for o,g in hard) or any(hit(q+q,z,h+GAP) for q in dots):continue
        found.append((cost+.3*(len(line)-2),(z,*[(x-h,y-h,x+h,y+h) for x,y in dots]),angle,line))
    return found

def clash(a,b):
    """Two labels overlap, or one label's line ends beside the other label."""
    if hit(a[4],b[4],GAP) and any(hit(x,y,GAP) for x in a[1] for y in b[1]):return True
    return any(c[3] and apart(c[3][0]*2,d[1][0])<=LINE_END for c,d in ((a,b),(b,a)))
def choose(options,pick=None):
    """Pick one place per label so that none overlap (weighted min-conflicts, fixed seed)."""
    options={r:[(*c[:4],union(c[1])) for c in v] for r,v in options.items()}
    names=sorted(options);rnd=random.Random(1);area={r:union([c[4] for c in options[r]]) for r in names}
    near={r:[q for q in names if q!=r and hit(area[r],area[q],LINE_END)] for r in names}
    pick=pick or {r:0 for r in names};weight=collections.Counter()
    def bad(r):return [q for q in near[r] if clash(options[r][pick[r]],options[q][pick[q]])]
    left={r for r in names if bad(r)}
    for _ in range(1500):
        if not left:break
        r=rnd.choice(sorted(left));best=None
        for i,c in enumerate(options[r]):
            cost=c[0]+rnd.random()*.05
            for q in near[r]:
                if best and cost>=best[0]:break
                if clash(c,options[q][pick[q]]):cost+=3+weight[frozenset((r,q))]
            if best is None or cost<best[0]:best=(cost,i)
        pick[r]=best[1]
        for q in bad(r):weight[frozenset((r,q))]+=.5
        for q in (r,*near[r]):(left.add if bad(q) else left.discard)(q)
    return pick,sorted(left),near

def measure(t,text,flip):
    """Ink size at each angle, and its offset from the text position."""
    size,offset={},{}
    for angle in (0,90):
        t.SetText(text);t.SetLayer(layers(flip)[0]);t.SetMirrored(flip);style(t)
        t.SetTextAngle(p.EDA_ANGLE(angle,p.DEGREES_T));t.SetPosition(vec(0,0));k=ink(t)
        size[angle]=(k[2]-k[0],k[3]-k[1]);offset[angle]=((k[0]+k[2])/2,(k[1]+k[3])/2)
    return size,offset

def plan(board,slug,flip):
    silk=layers(flip)[0];F=parts(board,flip);e=rect(board.GetBoardEdgesBoundingBox())
    limits=(e[0]+EDGE_GAP,e[1]+EDGE_GAP,e[2]-EDGE_GAP,e[3]-EDGE_GAP)
    bodies={r:body(f,flip) for r,f in F.items()};own={r:union(bodies[r]+[box(a) for a in f.Pads()]) for r,f in F.items()}
    hard=[(o,GAP) for o in openings(board,flip)]+[(o,BODY_GAP) for b in bodies.values() for o in b]
    frame={r:union([own[r]]+shapes(f,silk)) for r,f in F.items()}
    hard+=[(o,GAP) for f in board.GetFootprints() for o in shapes(f,silk)]
    hard+=[(box(g),.21) for g in board.GetDrawings() if g.GetLayer()==silk and isinstance(g,p.PCB_TEXT)]
    vias=[(mm(t.GetPosition().x),mm(t.GetPosition().y)) for t in board.GetTracks() if isinstance(t,p.PCB_VIA)]
    wanted=[(r,r) for r in F]+[(r,t) for r,t in EXTRA.get(slug,{}).items() if r in F]
    options,size={},{};sample=p.PCB_TEXT(board);KEEP.append(sample)
    for r,text in wanted:
        k=(r,text);size[k]=measure(sample,text,flip);rivals=[o for q,o in own.items() if q!=r]
        for reach,step in ((2,.2),(3.6,.1)):
            found,_=candidates(size[k][0],own[r],hard,rivals,vias,limits,reach,step)
            if len(found)>40:break
        options[k]=found
    moved={k:0 for k in options};pick=None
    def further(k): # let a crowded label sit further away, on a line
        r=k[0];rivals=[o for q,o in own.items() if q!=r]
        moved[k]+=1;reach=2+3*moved[k]
        for step in (.2,.1):
            spots=candidates(size[k][0],own[r],hard,rivals,vias,limits,reach,step)[1]
            more=led(spots,F[r],own[r],frame[r],hard,rivals,reach)
            if more:break
        options[k]=options[k]+more
        assert options[k],(slug,k,'no room for a printed label')
    for k in options:
        if not options[k]:further(k)
    for _ in range(8):
        pick,left,near=choose(options,pick)
        if not left:break
        more=[k for k in left if not moved[k]] or [k for k in sorted({q for k in left for q in near[k]}) if not moved[k]]
        more=more or [k for k in left if moved[k]<3]
        for k in more:further(k)
    assert not left,(slug,'labels still overlap',left)
    result=[]
    for (r,text),i in pick.items():
        _,rects,angle,line=options[(r,text)][i];z=rects[0];dx,dy=size[(r,text)][1][angle]
        result.append((F[r],text,(z[0]+z[2])/2-dx,(z[1]+z[3])/2-dy,angle,line))
    return result

def place(board,slug):
    """Used by rhythm_layout.finish/relabel; the caller saves the board."""
    clear(board,slug);count=collections.Counter()
    for f in board.GetFootprints():f.Reference().SetVisible(False)
    for g in board.GetDrawings():
        # Polarity marks: same centre, JLCPCB's minimum height.
        if isinstance(g,p.PCB_TEXT) and '-12' in g.GetText():style(g)
    for flip in (False,True):
        silk=layers(flip)[0]
        for f,text,x,y,angle,line in plan(board,slug,flip):
            if text==f.GetReference():t=f.Reference();t.SetVisible(True);t.SetKeepUpright(False)
            else:t=p.PCB_TEXT(board);t.SetText(text);board.Add(t)
            t.SetLayer(silk);t.SetMirrored(flip);style(t);t.SetTextAngle(p.EDA_ANGLE(angle,p.DEGREES_T));t.SetPosition(vec(x,y))
            count['labels']+=1;count['turned']+=angle!=0
            if line:
                count['with a line']+=1
                for a,b in zip(line,line[1:]):
                    s=p.PCB_SHAPE(board);s.SetShape(p.SHAPE_T_SEGMENT);s.SetLayer(silk);s.SetWidth(p.FromMM(STROKE))
                    s.SetStart(vec(*a));s.SetEnd(vec(*b));board.Add(s)
    return dict(count)

def apply(slug):
    file=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb');project=file.with_suffix('.kicad_pro');raw=project.read_bytes()
    board=p.LoadBoard(str(file));count=place(board,slug)
    p.SaveBoard(str(file),board);project.write_bytes(raw)
    print(slug,count,flush=True)

def chains(pieces):
    """The two loose ends of each run of connected line pieces."""
    group=list(range(len(pieces)))
    for i,a in enumerate(pieces):
        for j,b in enumerate(pieces[:i]):
            if set(a)&set(b):group=[group[j] if g==group[i] else g for g in group]
    result=[]
    for g in sorted(set(group)):
        count=collections.Counter(q for i,a in enumerate(pieces) if group[i]==g for q in a);loose=[q for q,n in count.items() if n==1]
        assert len(loose)==2,('branched or closed line',loose);result.append(tuple(loose))
    return result

def joins(a,b,label,part):
    return any(apart(q+q,label)<=.5 and apart(w+w,part)<=.32 for q,w in ((a,b),(b,a)))

def check(slug):
    """Independent of the placement above: everything is measured on the saved board."""
    file=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb');board=p.LoadBoard(str(file));issues=[];report={}
    e=rect(board.GetBoardEdgesBoundingBox())
    for flip,side in ((False,'front'),(True,'rear')):
        silk=layers(flip)[0];F=parts(board,flip);holes=openings(board,flip)
        own={r:union(body(f,flip)+[box(a) for a in f.Pads()]) for r,f in F.items()};bodies=[(r,b) for r,f in F.items() for b in body(f,flip)]
        frame={r:union([own[r]]+shapes(f,silk)) for r,f in F.items()}
        lines=[g for g in board.GetDrawings() if g.GetLayer()==silk and isinstance(g,p.PCB_SHAPE)]
        pieces=[tuple((mm(v.x),mm(v.y)) for v in (g.GetStart(),g.GetEnd())) for g in lines];used=collections.Counter()
        ends=chains(pieces)
        marks=[];extra=EXTRA.get(slug,{})
        for r,f in F.items():
            t=f.Reference()
            if not t.IsVisible() or t.GetLayer()!=silk or t.GetShownText(True)!=r:issues.append([side,r,'reference not printed']);continue
            marks.append((r,r,t))
        texts=[g for g in board.GetDrawings() if g.GetLayer()==silk and isinstance(g,p.PCB_TEXT)]
        found={};taken=set() # two parts may carry the same words, so each printed text counts for one part only
        for _,r,i in sorted((apart(ink(g),own[r]),r,i) for r in extra if r in F for i,g in enumerate(texts) if g.GetText()==extra[r]):
            if r not in found and i not in taken:found[r]=i;taken.add(i)
        for r,label in extra.items():
            if r in found:marks.append((r,label,texts[found[r]]))
            elif r in F:issues.append([side,r,label+' not printed'])
        turned=joined=0;nearest=[]
        for r,label,t in marks:
            z=ink(t);angle=round(t.GetDrawRotation().AsDegrees());turned+=angle!=0;tag=[side,label]
            if angle not in (0,90) or t.IsMirrored()!=flip:issues.append(tag+['wrong reading direction',angle])
            if mm(t.GetTextHeight())<1-1e-6 or mm(t.GetTextThickness())<.15-1e-6:issues.append(tag+['below JLCPCB legend minimum'])
            if min(z[0]-e[0],z[1]-e[1],e[2]-z[2],e[3]-z[3])<.3:issues.append(tag+['too near the board edge'])
            if any(apart(z,h)<PAD_GAP-1e-4 for h in holes):issues.append(tag+['on or too near a pad or hole'])
            under=[q for q,b in bodies if hit(z,b,0)]
            if under:issues.append(tag+['hidden by',under])
            rival,q=min((apart(z,o),q) for q,o in own.items() if q!=r);margin=rival-apart(z,own[r])
            if margin>=NEARER-.002:nearest.append(margin);continue
            point=[i for i,(a,b) in enumerate(ends) if joins(a,b,z,frame[r])]
            if len(point)!=1:issues.append(tag+['nearer to',q,'without a line'])
        for r,label,t in marks:
            z=ink(t)
            for i,(a,b) in enumerate(ends):
                if joins(a,b,z,frame[r]):used[i]+=1
        joined=len(ends)
        if any(used[i]!=1 for i in range(len(ends))):issues.append([side,'line without exactly one label',[ends[i] for i in range(len(ends)) if used[i]!=1]])
        inks=[(label,ink(t)) for _,label,t in marks]+[(g.GetText(),ink(g)) for g in texts if not any(g is t for *_,t in marks)]
        for i,(n,a) in enumerate(inks):
            for q,b in inks[:i]:
                if a!=b and hit(a,b,0):issues.append([side,n,'overlaps',q])
        for a,b in pieces:
            n=max(1,int(math.dist(a,b)/.05))
            for k in range(n+1):
                q=(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n);q=q+q
                if any(apart(q,h)<PAD_GAP+STROKE/2-1e-4 for h in holes) or any(hit(q,b2,0) for _,b2 in bodies) or any(hit(q,z,STROKE/2) for _,z in inks):
                    issues.append([side,'line crosses a pad, part or label',a,b]);break
        report[side]={'parts':len(F),'references_printed':sum(1 for r,l,_ in marks if r==l),'other_labels':sum(1 for r,l,_ in marks if r!=l),
                      'turned_90_degrees':turned,'joined_by_a_line':joined,'smallest_nearest_part_margin_mm':round(min(nearest,default=0),3)}
    result={'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'passed':not issues,'issues':issues,'text_height_mm':HEIGHT,'stroke_mm':STROKE,**report}
    (ROOT/'modules'/slug/'validation/printed-references.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,json.dumps(report),flush=True);assert not issues,(slug,issues[:8])

if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
