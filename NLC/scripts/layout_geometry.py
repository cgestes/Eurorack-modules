"""Export native footprint geometry for placement review; run with KiCad Python."""
from pathlib import Path
import json
import sys
import pcbnew as p
from pcb import courtyard, box, v, xy

ROOT = Path(__file__).resolve().parents[1]


def export(slug):
    root = ROOT/'modules'/slug
    b = p.LoadBoard(str(root / 'electronics' / (slug + '.kicad_pcb')))
    if slug == 'bongo-fury':
        parts = json.loads((root / 'components.json').read_text())
        controls = [f.GetReference() for f in b.GetFootprints() if not f.IsFlipped()]
        near = {f'C{i}0{j}': f'U{i}01' for i in range(1, 4) for j in (6, 7)}
        bounds = [.7, 10.0, 38.9, 108.5]
    else:
        d = json.loads((root / 'design.json').read_text())
        parts, controls, bounds = d['parts'], [c['ref'] for c in d['controls']], d['board']
        near = {r: part['near'] for r, part in parts.items() if part.get('near')}
    if slug == 'choral-generator':
        near.update(C401='U90', C402='U90', C403='U90')
    result = {'slug': slug, 'bounds': bounds, 'controls': controls, 'near': near, 'parts': {}}
    result['ground_pins']={ref:part['ground_pin'] for ref,part in parts.items() if part.get('ground_pin')}
    result['supply_pins']={ref:part['supply_pins'] for ref,part in parts.items() if part.get('supply_pins')}
    for f in b.GetFootprints():
        ref = f.GetReference()
        x, y = xy(f.GetPosition())
        q = {'value': f.GetValue(), 'original': [x, y, f.GetOrientationDegrees()],
             'front': not f.IsFlipped(), 'angles': {}}
        for angle in (0, 90, 180, 270):
            f.SetPosition(v(0, 0)); f.SetOrientationDegrees(angle)
            pads = []
            for a in f.Pads():
                pads.append({'pin': a.GetNumber(), 'net': a.GetNetname(),
                             'x': p.ToMM(a.GetPosition().x), 'y': p.ToMM(a.GetPosition().y),
                             'bbox': box(a.GetBoundingBox()), 'size': [p.ToMM(a.GetSize().x), p.ToMM(a.GetSize().y)],
                             'drill': [p.ToMM(a.GetDrillSize().x), p.ToMM(a.GetDrillSize().y)],
                             'through': a.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH)})
            court = courtyard(f)
            if ref == 'J1':
                # The boxed header's end latch/silkscreen extends beyond the
                # nominal courtyard; on 4 HP unshrouded headers, reserve extra
                # clearance for a real female 2x5 IDC plug housing + strain relief.
                shapes = [box(g.GetBoundingBox()) for g in f.GraphicalItems()
                          if isinstance(g,p.PCB_SHAPE) and g.GetLayer()==p.B_SilkS]
                for bb in shapes:
                    court=(min(court[0],bb[0]-.15),min(court[1],bb[1]-.15),
                           max(court[2],bb[2]+.15),max(court[3],bb[3]+.15))
                if 'PinHeader_2x05' in str(f.GetFPID().GetLibItemName()):
                    court=(court[0]-1.8,court[1]-1.2,court[2]+1.8,court[3]+2.0)
            q['angles'][str(angle)] = {'court': court, 'pads': pads}
        result['parts'][ref] = q
    out = ROOT / 'tmp/layout-revision' / (slug + '-geometry.json')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(slug, 'exported', len(result['parts']), 'native footprints')


if __name__ == '__main__':
    for slug in sys.argv[1:]:
        export(slug)
