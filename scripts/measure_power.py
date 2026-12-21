"""Estimate nominal trace-only resistance, not a loaded power-integrity model.

Reads power_layout.py geometry exports. Uses 35 um copper, 1.724e-5 ohm-mm
resistivity, zero pad/via resistance and shortest resistive copper paths.
Pad contacts use bounding boxes; copper junctions are approximated as ideal.
Does not include shared load currents, temperature, diode or regulator drop,
connector/contact impedance, return-plane impedance or high-frequency effects.
"""
from collections import defaultdict
from pathlib import Path
import heapq
import json
import math
import sys
from shapely.geometry import LineString,Point,box
from shapely.ops import nearest_points

ROOT=Path(__file__).resolve().parents[1]


def measure(data):
    result={}
    for rail in ('+12V','-12V','+5V'):
        tracks=[t for t in data['tracks'] if t['net']==rail]
        if not tracks:continue
        pads=[a for a in data['pads'] if a['net']==rail];vias=[v for v in data['vias'] if v['net']==rail]
        graph=defaultdict(dict)
        def node(layer,xy):return (layer,round(xy[0],4),round(xy[1],4))
        def link(a,b,r):
            graph[a][b]=min(graph[a].get(b,1e9),r);graph[b][a]=min(graph[b].get(a,1e9),r)
        lines=[LineString([t['start_mm'],t['end_mm']]) for t in tracks]
        cuts=[{0.,line.length} for line in lines]
        for i,(t,line) in enumerate(zip(tracks,lines)):
            for j in range(i):
                other=tracks[j]
                if t['layer']!=other['layer'] or line.distance(lines[j])>(t['width_mm']+other['width_mm'])/2+.001:continue
                a,z=nearest_points(line,lines[j]);cuts[i].add(line.project(a));cuts[j].add(lines[j].project(z))
                link(node(t['layer'],a.coords[0]),node(t['layer'],z.coords[0]),0)
            for a in pads+vias:
                if t['layer'] not in a['layers']:continue
                area=box(*a['bounds']) if 'bounds' in a else Point(a['at']).buffer(a['diameter']/2)
                if line.distance(area)>t['width_mm']/2+.001:continue
                at,_=nearest_points(line,area);cuts[i].add(line.project(at))
                link(node(t['layer'],at.coords[0]),node(t['layer'],a['at']),0)
        for t,line,positions in zip(tracks,lines,cuts):
            cuts_on_line=sorted((v,node(t['layer'],line.interpolate(v).coords[0])) for v in positions)
            for (a,na),(z,nz) in zip(cuts_on_line,cuts_on_line[1:]):link(na,nz,(z-a)/t['width_mm']*1.724e-5/.035)
        for a in pads:
            ends=[node(layer,a['at']) for layer in a['layers']]
            for n in ends[1:]:link(ends[0],n,0)
        for v in vias:
            ns=[node(layer,v['at']) for layer in v['layers']]
            for n in ns[1:]:link(ns[0],n,0)
        if rail=='+5V':sources=[a for a in pads if a['ref']=='U90' and a['pin']=='1']
        else:
            sources=[a for a in pads if a['ref'].startswith('D') and any(
                q['ref']==a['ref'] and q['net'].lstrip('/') in ('RAW_P','RAW_N') for q in data['pads'])]
        assert len(sources)==1,(rail,'source',sources)
        source=sources[0];origin=node(source['layers'][0],source['at']);dist={origin:0};queue=[(0,origin)]
        while queue:
            cost,at=heapq.heappop(queue)
            if cost>dist[at]:continue
            for dest,resistance in graph[at].items():
                proposed=cost+resistance
                if proposed<dist.get(dest,1e9):dist[dest]=proposed;heapq.heappush(queue,(proposed,dest))
        loads={}
        for a in pads:
            if not a['ref'].startswith('U'):continue
            resistance=min(dist.get(node(layer,a['at']),1e9) for layer in a['layers'])
            assert resistance<1e9,(rail,'unmapped power connection',a['ref'],a['pin'])
            loads[a['ref']+'.'+a['pin']]=round(resistance,6)
        lengths=defaultdict(float)
        for t in tracks:lengths[str(round(t['width_mm'],3))]+=math.dist(t['start_mm'],t['end_mm'])
        result[rail]={'source':source['ref']+'.'+source['pin'],'trace_length_mm_by_width':{k:round(v,3) for k,v in sorted(lengths.items())},
                      'ic_supply_trace_resistance_ohms':loads,'maximum_to_ic_ohms':max(loads.values(),default=0)}
    return result


def main(slug):
    before=json.loads((ROOT/'tmp/review-response/before-c7'/slug/'power-geometry.json').read_text())
    after=json.loads((ROOT/'tmp/review-response/work'/slug/'power-geometry.json').read_text())
    result={'method':__doc__.strip(),'baseline_commit':'c7a487a',
            'baseline_board_sha256':before.get('board_sha256'), 'revised_board_sha256':after.get('board_sha256'),
            'before':measure(before),'revised':measure(after)}
    (ROOT/'tmp/review-response/work'/slug/'power-resistance.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,[(n,v['maximum_to_ic_ohms'],result['revised'][n]['maximum_to_ic_ohms']) for n,v in result['before'].items()],flush=True)


if __name__=='__main__':
    for slug in sys.argv[1:]:main(slug)
