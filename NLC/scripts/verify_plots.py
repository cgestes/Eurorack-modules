"""Re-read plotted Gerbers and Excellon holes independently of KiCad."""
from pathlib import Path
from production_files import job as production_job
from collections import Counter
import json,sys,warnings
from gerbonara import GerberFile,ExcellonFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM
from klayout import db
from panel import artwork,holes
from audit_panel_rails import audit as audit_rails
ROOT=Path(__file__).resolve().parents[1]

def main(slug):
    root=ROOT/'modules'/slug;d=json.loads((root/'design.json').read_text());directory=production_job(slug, 'panel') / 'gerbers'
    result,_=verify(d,directory,artwork(d))
    (root/'validation/plotted-panel.json').write_text(json.dumps(result,indent=2)+'\n');print(slug,'outline, drill slots and artwork verified',flush=True)

def verify(d,directory,layers):
    slug=d['slug']
    def read(ext):return GerberFile.open(next(directory.glob('*.'+ext)))
    def pt(x,y):return db.Point(round((x-50)*1000),round((-y-50)*1000))
    actual=[]
    for obj in read('gm1').objects:
        assert isinstance(obj,go.Line);a,b=pt(obj.x1,obj.y1),pt(obj.x2,obj.y2);actual.append(tuple(sorted(((a.x,a.y),(b.x,b.y)))))
    corners=[(0,0),(round(d['width']*1000),0),(round(d['width']*1000),128500),(0,128500)]
    assert Counter(actual)==Counter(tuple(sorted((corners[i],corners[(i+1)%4]))) for i in range(4))
    def drillkey(obj):
        dia=round(obj.aperture.diameter,5)
        if isinstance(obj,go.Flash):a=b=pt(obj.x,obj.y)
        else:assert isinstance(obj,go.Line);a,b=pt(obj.x1,obj.y1),pt(obj.x2,obj.y2)
        return dia,tuple(sorted(((a.x,a.y),(b.x,b.y))))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore');drill=ExcellonFile.open(next(directory.glob('*NPTH.drl')))
    expected=[]
    for _,x,y,w,h in holes(d):expected.append((h,((round((x-(w-h)/2)*1000),round(y*1000)),(round((x+(w-h)/2)*1000),round(y*1000)))))
    assert Counter(drillkey(o) for o in drill.objects)==Counter(expected)
    measured={};plotted={}
    for ext,reference in zip(('gtl','gts','gto'),layers):
        r=db.Region();flashes=[]
        for o in read(ext).objects:
            assert o.unit==MM and o.polarity_dark
            if isinstance(o,go.Flash):flashes.append(o);continue
            assert isinstance(o,go.Region) and not any(o.arc_centers)
            r.insert(db.Polygon([pt(x,y) for x,y in o.outline]))
        r=r.merged();difference=(r^reference).area()/max(reference.area(),1)
        assert difference<.001,(slug,ext,difference)
        if ext!='gts':assert not flashes
        else:assert len(flashes)==len(holes(d))
        plotted[ext]=r
        measured[ext]={'area_mm2':r.area()/1e6,'relative_difference_from_source':difference,'aperture_flashes':len(flashes)}
    rails=audit_rails(slug,d['hp'],directory)
    assert rails['passed'],(slug,'panel does not accept M3 screws on the fixed rail grid',rails)
    result={'npth_count':len(drill.objects),'outline_matches':True,'layers':measured,'rail_grid':rails}
    return result,plotted

if __name__=='__main__':
    for slug in sys.argv[1:]:main(slug)
