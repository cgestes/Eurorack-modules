"""KiCad Python: write footprint geometry and nets of one board as JSON for place.py."""
import json
import sys
from pathlib import Path
import pcbnew as p
sys.path.insert(0, str(Path(__file__).resolve().parent))
import design as d
from netlist import load

SHARED = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')


def footprint(name):
    lib, part = name.split(':')
    folder = d.PROJECT / 'MixerLocal.pretty' if lib == 'MixerLocal' else SHARED / (lib + '.pretty')
    f = p.FootprintLoad(str(folder), part)
    assert f, name
    return f


def main(net, out):
    parts, nets = load(net)
    geo = {}
    for name in sorted({fp for _, fp in parts.values()}):
        f = footprint(name)
        f.BuildCourtyardCaches()
        b = f.GetCourtyard(p.F_Cu).BBox()
        mm = lambda v: round(v / 1e6, 4)
        pads = [dict(n=a.GetNumber(), x=mm(a.GetPosition().x), y=mm(a.GetPosition().y),
                     w=mm(a.GetBoundingBox().GetWidth()), h=mm(a.GetBoundingBox().GetHeight()),
                     th=a.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH)) for a in f.Pads()]
        geo[name] = dict(box=[mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())], pads=pads)
    Path(out).write_text(json.dumps(dict(parts=parts, nets=nets, geo=geo)))


main(*sys.argv[1:])
