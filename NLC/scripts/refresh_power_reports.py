"""Refresh dated trace-resistance evidence without changing native boards.

Run `geometry` with KiCad Python, then `measure` with the project venv.
The model is deliberately limited; this does not establish power integrity.
"""
from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
SLUGS=[m['id'] for m in json.loads((ROOT/'collection.json').read_text())['modules']]

def geometry(slug):
    from power_layout import geometry as export,WORK
    (WORK/slug).mkdir(parents=True,exist_ok=True)
    export(slug,base=ROOT)

def measure(slug):
    import measure_power
    file=ROOT/'tmp/review-response/work'/slug/'power-geometry.json'
    data=json.loads(file.read_text());board=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb')
    assert data['board_sha256']==hashlib.sha256(board.read_bytes()).hexdigest()
    out=ROOT/'modules'/slug/'validation/power-resistance.json'
    if out.exists():
        old=json.loads(out.read_text());archive=out.parent/'historical/power-resistance-before-pot-correction.json'
        if old.get('board_sha256')!=data['board_sha256'] and not archive.exists():
            archive.parent.mkdir(exist_ok=True);shutil.copyfile(out,archive)
    result={'board_sha256':data['board_sha256'],'method':measure_power.__doc__.strip(),
            'rails':measure_power.measure(data),'hardware_verified':False}
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(slug,{rail:r['maximum_to_ic_ohms'] for rail,r in result['rails'].items()},flush=True)

if __name__=='__main__':
    for slug in sys.argv[2:] or SLUGS:globals()[sys.argv[1]](slug)
