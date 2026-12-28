# /// script
# requires-python = ">=3.10"
# dependencies = ["gerbonara>=1.5", "klayout", "pyclipper"]
# ///
"""Read KiCad outputs independently, then package flat ZIPs and matching assembly CSVs."""
import math, json, sys, warnings
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from gerbonara import GerberFile, ExcellonFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM
from klayout import db
from plot import clocks,here,jobs,sha
from assembly import make
sys.path.insert(0,str(clocks.parent/'tools'))
from boardkit.geometry import defects

def drills(path,expected):
    with warnings.catch_warnings():
        # KiCad emits the valid absolute coordinate command just after %.
        warnings.filterwarnings('ignore',message='.*G90 header statement found after end of header.*',category=SyntaxWarning)
        file=ExcellonFile.open(path)
    pending=list(expected)
    actual=[]
    for o in file.objects:
        assert o.unit==MM
        d=o.aperture.diameter
        if isinstance(o,go.Flash):
            v=(o.x,o.y,d,d)
        else:
            assert isinstance(o,go.Line)
            v=((o.x1+o.x2)/2,(o.y1+o.y2)/2,d+abs(o.x1-o.x2),d+abs(o.y1-o.y2))
        matches=[e for e in pending if math.dist(e[:2],v[:2])<=.00072 and
                 all(abs(e[i]-v[i])<=.00101 for i in [2,3])]
        assert len(matches)==1,(path,v,matches)
        pending.remove(matches[0])
        actual.append(tuple(round(a,5) for a in v))
    assert not pending,(path,pending[:3])
    return actual

def pt(x,y):return round(x,6),round(y,6)
def line(a,b):return tuple(sorted([pt(*a),pt(*b)]))
def verify_planes(name,ext,layer,source):
    # Compare polygon area, since a refill can split collinear segments.
    def poly(pts):
        return db.Polygon([db.Point(round(x*1e6),round(y*1e6)) for x,y in pts])
    expected,actual=db.Region(),db.Region()
    for path in source:expected.insert(poly(path))
    for obj in layer.objects:
        if isinstance(obj,go.Region):
            assert obj.polarity_dark and not any(obj.arc_centers)
            actual.insert(poly(obj.outline))
    assert not actual.is_empty()
    delta=(actual.merged() ^ expected.merged()).area()/1e12
    print(name,ext,'filled copper symmetric difference in mm2',delta)
    if name=='Tapage-M2':
        for x in [7,56.5,58.5,108]:
            assert (actual & db.Region(db.Box(round(x*1e6)-300000,0,round(x*1e6)+300000,110000000))).is_empty()
    assert delta<.01,(name,ext,delta)
    return delta

def regions(layer):
    r=db.Region()
    for o in layer.objects:
        if isinstance(o,go.Flash):continue
        assert isinstance(o,go.Region) and o.polarity_dark and not any(o.arc_centers)
        r.insert(db.Polygon([db.Point(round(x*1000),round(y*1000)) for x,y in o.outline]))
    return r.merged()

def panel_proof(name,files,holes,cuts,t):
    w,h=jobs[name]
    right=round(7.5+5.08*(7 if w==50.5 else 5),2)
    assert sorted(v for v in holes if v[2]!=v[3])==sorted((x,y,5.,3.25) for x in (7.5,right) for y in (3.,125.5))
    cu,gold,white=[regions(files[l]) for l in ['gtl','gts','gto']]
    assert (gold-cu).is_empty() and (gold & white).is_empty()
    checks={}
    for title,r,feature in [('copper',cu,153),('mask',gold,102),('silk',white,127)]:
        issues=defects(r,feature)
        checks[title]=dict(area_mm2=r.area()/1e6,minimum_um=feature,violations=issues.size())
        assert not issues.size(),(title,issues.size(),str(issues)[:180])
    # Vector proof from plotted shapes and actual Excellon holes, in a front view.
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="#111212"/><g transform="translate(0 {h}) scale(1 -1)">']
    for color,layer in [('#edbd65','gts'),('#fffdf5','gto')]:
        for o in files[layer].objects:
            if isinstance(o,go.Region):
                pts=' '.join(f'{x:g},{y:g}' for x,y in o.outline)
                svg.append(f'<polygon fill="{color}" fill-rule="evenodd" points="{pts}"/>')
    for x,y,a,b in holes:
        svg.append(f'<rect x="{x-a/2}" y="{y-b/2}" width="{a}" height="{b}" rx="{b/2}" fill="#bbb"/>')
    window=[a for a,b in cuts if 0<a[0]<w and 0<a[1]<h]
    if window:
        xs,ys=zip(*window)
        assert [min(xs),max(xs),min(ys),max(ys)]==[7.25,43.25,87.35,116.35]
        links=defaultdict(list)
        for a,b in cuts:
            if 0<a[0]<w and 0<a[1]<h:
                links[a].append(b)
                links[b].append(a)
        path=[min(links)]
        while len(path)<len(links):
            path.append(next(q for q in links[path[-1]] if q not in path))
        assert path[0] in links[path[-1]]
        points=' '.join(f'{x:g},{y:g}' for x,y in path)
        svg.append(f'<polygon points="{points}" fill="#bbb"/>')
    svg.append('</g></svg>')
    (t/'out'/(name+'.svg')).write_text('\n'.join(svg))
    return checks

def export(t,name):
    folder=t/name
    out=t/'out'
    out.mkdir(exist_ok=True)
    data=json.loads((folder/'audit.json').read_text())
    panel=name.endswith('-Panel')
    info=data['summary']
    base=folder/'plots'
    extensions='gtl gbl gto gbo gts gbs gm1'+('' if panel else ' g1 g2 gtp gbp')
    gerbers={ext:next(base.glob('*.'+ext)) for ext in extensions.split()}
    files={ext:GerberFile.open(f) for ext,f in gerbers.items()}
    for ext,f in gerbers.items():
        assert '%MOMM*%' in f.read_text() and f.read_text().strip().endswith('M02*')
        assert all(o.unit==MM for o in files[ext].objects)
    cuts=[line((o.x1,o.y1),(o.x2,o.y2)) for o in files['gm1'].objects]
    assert Counter(cuts)==Counter(line(*seg) for seg in data['cuts']),name
    assert all(v==2 for v in Counter(p for seg in cuts for p in seg).values())
    xs,ys=zip(*(p for seg in cuts for p in seg))
    assert (min(xs),min(ys))==(0,0) and (max(xs),max(ys))==jobs[name]
    info['contour_segments']=len(cuts)
    archive=list(gerbers.values())
    for kind,expected in data['drills'].items():
        path=base/(name+'-'+kind+'.drl')
        holes=drills(path,expected)
        if holes:archive.append(path)
        info[kind]=len(holes)
        if kind=='NPTH':npth=holes
    def flashes(layer):
        return Counter(pt(o.x,o.y) for o in files[layer].objects if isinstance(o,go.Flash) and o.polarity_dark)
    for layer,centres in data['masks'].items():
        expected=Counter(pt(*xy) for xy in centres)
        actual=flashes(layer)
        assert expected==actual,(name,layer,(expected-actual).most_common(3),(actual-expected).most_common(3))
    if panel:
        assert info['PTH']==0
        info['plotted_artwork']=panel_proof(name,files,npth,cuts,t)
    else:
        info['inner_plane_difference_mm2']={ext:verify_planes(name,ext,files[ext],data['fills'][ext])
                                           for ext in ['g1','g2']}
        assert not files['gbp'].objects
        expected=Counter(pt(*a) for a in data['paste'])
        actual=flashes('gtp')
        assert len(files['gtp'].objects)==len(data['paste'])
        assert actual==expected and not actual-flashes('gtl')
        info.update(make(name,folder,data,out))
        info['top_paste_apertures']=len(data['paste'])
    zipname=out/('UPLOAD-'+name+'.zip')
    with ZipFile(zipname,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for f in sorted(archive):z.write(f,f.name)
    with ZipFile(zipname) as z:
        assert z.testzip() is None and len(z.namelist())==(8 if panel else 13)
        for f in archive:assert z.read(f.name)==f.read_bytes()
    print(name,info['size_mm'],'PTH',info['PTH'],'NPTH',info['NPTH'],info.get('placements',0),'placements')
    return info

if __name__=='__main__':
    t=Path(sys.argv[1])
    results={name:export(t,name) for name in jobs}
    results['hashes']={f.name:sha(f) for f in sorted((t/'out').iterdir()) if f.suffix in ('.csv','.zip','.svg')}
    (t/'verification.json').write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
