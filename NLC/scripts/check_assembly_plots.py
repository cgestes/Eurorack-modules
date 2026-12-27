"""Re-read delivered paste and drill files against hash-bound native geometry."""
from collections import Counter
from pathlib import Path
from production_files import job as production_job
import hashlib,json,math,sys,warnings
from gerbonara import GerberFile,ExcellonFile
from gerbonara import graphic_objects as go
from check_manufacturing import require

ROOT=Path(__file__).resolve().parents[1]
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def key(x,y,diameter,travel):return tuple(round(v,5) for v in (x,y,diameter,travel))
def check(slug):
    root=ROOT/'modules'/slug;require(root,slug)
    r=json.loads((root/'validation/manufacturing-checks.json').read_text());out=production_job(slug, 'electronics') / 'gerbers'
    front=GerberFile.open(next(out.glob('*.gtp')));back=GerberFile.open(next(out.glob('*.gbp')))
    assert not front.objects,(slug,'Unexpected front stencil aperture')
    assert all(isinstance(a,go.Flash) and a.polarity_dark for a in back.objects),'Review non-flash paste geometry'
    expected=Counter(tuple(round(v,5) for v in a['centre_mm']) for a in r['bottom_paste_pads'])
    actual=Counter((round(a.x,5),round(a.y,5)) for a in back.objects)
    assert actual==expected,(slug,'Paste centres differ',actual-expected,expected-actual)
    counts={};maximum_drill_position_error=0
    for plated,name in ((True,'PTH'),(False,'NPTH')):
        file=out/(slug+'-'+name+'.drl')
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');drill=ExcellonFile.open(file)
        actual=[]
        for a in drill.objects:
            if isinstance(a,go.Flash):x,y,travel=a.x,a.y,0
            else:
                assert isinstance(a,go.Line)
                x,y=(a.x1+a.x2)/2,(a.y1+a.y2)/2;travel=math.hypot(a.x2-a.x1,a.y2-a.y1)
            actual.append(key(x,y,a.aperture.diameter,travel))
        expected=[key(*a['centre_mm'],a['diameter_mm'],a['travel_mm']) for a in r['drill_features'] if a['plated']==plated]
        # KiCad's Excellon writer rounds coordinates to 0.001 mm; Gerbers
        # retain more precision. Match one-to-one at that file resolution,
        # without relaxing any native copper/hole clearance rule.
        assert len(actual)==len(expected),(slug,name,'Drill feature count',len(actual),len(expected))
        pending=list(expected)
        for item in actual:
            candidates=[e for e in pending if abs(e[2]-item[2])<.00001 and abs(e[3]-item[3])<=.00101 and math.dist(e[:2],item[:2])<=.00072]
            assert len(candidates)==1,(slug,name,'Missing or ambiguous native drill',item,candidates)
            matched=candidates[0];pending.remove(matched)
            maximum_drill_position_error=max(maximum_drill_position_error,math.dist(matched[:2],item[:2]))
        counts[name]=len(actual)
    result={'board_sha256':r['board_sha256'],'front_paste_apertures':0,'bottom_paste_apertures':len(back.objects),
            'dnp_sites_without_paste':r['dnp_no_paste_references'],'drill_features':counts,
            'paste_and_drills_match_native':True,'excellon_coordinate_resolution_mm':.001,
            'maximum_drill_position_roundoff_mm':round(maximum_drill_position_error,7),
            'files':{f.name:sha(f) for f in out.iterdir() if f.suffix in ('.gtp','.gbp','.drl')}}
    (root/'validation/plotted-pcb.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,'native paste centres and all PTH/NPTH drill features match exports',flush=True)
if __name__=='__main__':
    for slug in sys.argv[1:]:check(slug)
