"""Check native electronics outlines and bodies against the rail envelope.

Run with KiCad Python. Centreline dimensions are independent of Edge.Cuts
stroke width. This is a CAD envelope check, not a physical fit qualification.
"""
from pathlib import Path
import hashlib
import json
import sys
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]


def measure(slug):
    root=ROOT/'modules'/slug;file=root/'electronics'/(slug+'.kicad_pcb')
    board=p.LoadBoard(str(file))
    edges=[g for g in board.GetDrawings() if g.GetLayer()==p.Edge_Cuts]
    assert len(edges)==1 and edges[0].GetShape()==p.SHAPE_T_RECT,(slug,'expected rectangular outline')
    a,z=edges[0].GetStart(),edges[0].GetEnd()
    x0,x1=sorted((p.ToMM(a.x),p.ToMM(z.x)))
    y0,y1=sorted((p.ToMM(a.y),p.ToMM(z.y)))
    outline=[round(x0-60,4),round(y0-40,4),round(x1-x0,4),round(y1-y0,4)]
    design=json.loads((root/'design.json').read_text()) if (root/'design.json').exists() else {'board':[.7,10,38.9,108.5],'width':40.3}
    declared=design['board']
    assert all(abs(a-b)<.00001 for a,b in zip(outline,declared)),(slug,outline,declared)
    assert y1-y0<=110.000001,(slug,'exceeds 110 mm rail envelope',outline)
    outside=[];minimum=999;side_overhang=[];court_min=999
    for f in board.GetFootprints():
        courts=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd,p.B_CrtYd)]
        bodies=[g.GetBoundingBox() for g in f.GraphicalItems() if isinstance(g,p.PCB_SHAPE) and g.GetLayer() in (p.F_Fab,p.B_Fab)]
        pads=[a.GetBoundingBox() for a in f.Pads()]
        if design.get('parts',{}).get(f.GetReference(),{}).get('kind')=='TP':
            bodies=pads;courts=courts or pads # Bare test lands have no fitted body.
        assert courts and bodies and pads,(slug,f.GetReference(),'missing body or pad geometry')
        court_min=min(court_min,min(min(p.ToMM(b.GetY())-y0,y1-p.ToMM(b.GetBottom())) for b in courts))
        # A front jack body may overhang the narrower electronics board at
        # its side, but must remain inside the module's panel width. Neither
        # bodies nor pads may extend into the top/bottom rail envelope.
        gap=min(min(p.ToMM(b.GetY())-y0,y1-p.ToMM(b.GetBottom())) for b in bodies+pads)
        pad_gap=min(min(p.ToMM(b.GetX())-x0,x1-p.ToMM(b.GetRight())) for b in pads)
        body_gap=min(min(p.ToMM(b.GetX())-60,60+design['width']-p.ToMM(b.GetRight())) for b in bodies)
        board_side_gap=min(min(p.ToMM(b.GetX())-x0,x1-p.ToMM(b.GetRight())) for b in bodies)
        if board_side_gap<0:side_overhang.append({'reference':f.GetReference(),'overhang_mm':round(-board_side_gap,4)})
        minimum=min(minimum,gap)
        if min(gap,pad_gap,body_gap)<-.000001:outside.append({'reference':f.GetReference(),'overhang_mm':round(-min(gap,pad_gap,body_gap),4)})
    result={'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
            'outline_mm':outline,'maximum_height_mm':110,
            'minimum_body_or_pad_to_top_bottom_edge_mm':round(minimum,4),
            'minimum_courtyard_to_top_bottom_edge_mm':round(court_min,4),
            'body_side_overhang_within_panel':side_overhang,
            'outside_envelope':outside,'passed':not outside,
            'physical_fit_verified':False,
            'method':'Native Edge.Cuts centreline; pads inside PCB, both-side Fab body outlines inside PCB height and panel width. Bounding boxes include strokes. Courtyard assembly margin is recorded separately.'}
    (root/'validation/mechanical-envelope.json').write_text(json.dumps(result,indent=2)+'\n')
    assert not outside,(slug,outside)
    print(slug,'native height',outline[3],'mm; pads and bodies inside envelope',flush=True)
    return result


if __name__=='__main__':
    slugs=sys.argv[1:] or [m['id'] for m in json.loads((ROOT/'collection.json').read_text())['modules']]
    for slug in slugs:measure(slug)
