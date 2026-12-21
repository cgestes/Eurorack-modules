from pathlib import Path
import json,sys
from shapely.geometry import Polygon,Point

folder=Path(sys.argv[1]);results={}
for file in sorted(folder.glob('*.json')):
    d=json.loads(file.read_text());pads=[(q,Polygon(q['polygon'])) for q in d['pads']];pairs=[]
    for v in d['vias']:
        point=Point(v['at'])
        for pad,poly in pads:
            distance=point.distance(poly)
            if distance>v['diameter']/2+.001:continue
            pairs.append({'via':v['uuid'],'net':v['net'],'at':v['at'],'pad':pad['ref']+':'+pad['pin'],'pad_net':pad['net'],
                          'pad_layer':pad['layer'],'via_locked':v['locked'],
                          'annulus_to_pad_gap_mm':round(distance-v['diameter']/2,5),
                          'hole_intersects_pad':distance<=v['drill']/2+.001})
    results[file.stem]={'board_sha256':d['board_sha256'],'touching_vias':len({q['via'] for q in pairs}),
                        'via_pad_pairs':len(pairs),'holes_intersecting_pad':len({q['via'] for q in pairs if q['hole_intersects_pad']}),
                        'locked_touching_vias':len({q['via'] for q in pairs if q['via_locked']}),'pairs':pairs}
    print(file.stem,{k:v for k,v in results[file.stem].items() if k not in ['board_sha256','pairs']})
folder.with_name(folder.name+'-results.json').write_text(json.dumps(results,indent=2)+'\n')
