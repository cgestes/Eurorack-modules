from pathlib import Path
import hashlib,json,sys
import pcbnew as p

root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
for slug in ['beat-freqs','bindubba','divide-and-conquer']:
    file=root/slug/'electronics'/(slug+'.kicad_pcb');b=p.LoadBoard(str(file));pads=[];vias=[]
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetAttribute()!=p.PAD_ATTRIB_SMD:continue
            for layer in (p.F_Cu,p.B_Cu):
                if not pad.IsOnLayer(layer):continue
                poly=p.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly,layer,0,p.FromMM(.001),p.ERROR_OUTSIDE)
                for i in range(poly.OutlineCount()):
                    chain=poly.Outline(i)
                    points=[[p.ToMM(chain.CPoint(j).x),p.ToMM(chain.CPoint(j).y)] for j in range(chain.PointCount())]
                    pads.append({'ref':f.GetReference(),'pin':pad.GetNumber(),'net':pad.GetNetname(),'layer':b.GetLayerName(layer),'polygon':points})
    for t in b.GetTracks():
        if not isinstance(t,p.PCB_VIA):continue
        vias.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'at':[p.ToMM(t.GetPosition().x),p.ToMM(t.GetPosition().y)],
                     'diameter':p.ToMM(t.GetWidth(p.F_Cu)),'drill':p.ToMM(t.GetDrillValue()),'locked':t.IsLocked()})
    (out/(slug+'.json')).write_text(json.dumps({'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'pads':pads,'vias':vias})+'\n')
    print(slug,len(pads),'SMD pads;',len(vias),'vias')
