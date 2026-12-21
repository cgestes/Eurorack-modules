"""Shorten clearance necks without moving tracks; requires final native DRC.

Run with the geometry venv after power_layout.py geometry. This conservative
planner uses pad bounding boxes and reserves 0.50 mm for other power traces.
It is a proposal, not clearance validation. Only existing unlocked supply
segments are split; fixed bypass and sensitive routes are untouched.
"""
from pathlib import Path
import json
import sys
from shapely.geometry import Point,LineString,box
from shapely.ops import unary_union

WORK=Path(__file__).resolve().parents[1]/'tmp/review-response/work'
POWER={'+12V','-12V','+5V','RAW_P','RAW_N','/RAW_P','/RAW_N'}


def plan(slug):
    root=WORK/slug;spec=json.loads((root/'power-layout.json').read_text());g=json.loads((root/'power-geometry.json').read_text())
    cache={};added=0
    for ex in spec['width_exceptions']:
        key=ex['net'],ex['layer']
        if key not in cache:
            obstacles=[]
            for t in g['tracks']:
                if t['net']==key[0] or t['layer']!=key[1]:continue
                width=max(t['width_mm'],.5) if t['net'] in POWER and not t['locked'] else t['width_mm']
                obstacles.append(LineString([t['start_mm'],t['end_mm']]).buffer(width/2+.25+.22))
            for v in g['vias']:
                if v['net']!=key[0] and key[1] in v['layers']:obstacles.append(Point(v['at']).buffer(v['diameter']/2+.25+.22))
            for a in g['pads']:
                if a['net']!=key[0] and key[1] in a['layers']:obstacles.append(box(*a['bounds']).buffer(.25+.22))
            cache[key]=unary_union(obstacles)
        line=LineString([ex['start_mm'],ex['end_mm']]);length=line.length
        edge_clear=.5 if slug=='bongo-fury' else .3
        allowed=box(*g['bounds']).buffer(-edge_clear-.25-.02)
        free=line.intersection(allowed).difference(cache[key]);intervals=[]
        for segment in getattr(free,'geoms',[free]):
            if segment.geom_type!='LineString' or segment.length<.6:continue
            a,z=sorted([line.project(Point(segment.coords[0])),line.project(Point(segment.coords[-1]))])
            # Roundoff allowance at width transitions and geometric obstacles.
            if a>1e-6:a+=.01
            if z<length-1e-6:z-=.01
            if z-a>=.6:intervals.append((a,z))
        if not intervals:continue
        pieces=[];last=0
        def append(a,z,width):
            if z-a<1e-6:return
            pieces.append({'start_mm':[round(v,6) for v in line.interpolate(a).coords[0]],
                           'end_mm':[round(v,6) for v in line.interpolate(z).coords[0]],'width_mm':width})
        for a,z in sorted(intervals):
            append(last,a,ex['width_mm']);append(a,z,.5);last=z;added+=z-a
        append(last,length,ex['width_mm']);ex['pieces']=pieces
    (root/'power-layout.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(slug,'additional 0.50 mm length',round(added,2),'mm',flush=True)


if __name__=='__main__':
    for slug in sys.argv[1:]:plan(slug)
