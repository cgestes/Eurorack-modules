"""Stage revised boards without overwriting the validated deliverables."""
from pathlib import Path
import json
import shutil
import sys
import pcbnew as p
from layout_constraints import apply_constraints, point
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from boardkit.via_rules import write_rule

ROOT=Path(__file__).resolve().parents[1]
REMOVED=[]  # Keep KiCad SWIG wrappers alive while their parent boards are in use.


def directory(slug):
    return ROOT/'tmp/layout-revision/work'/slug/'electronics'


def restore_rules(slug, original_bytes=None):
    # Standalone pcbnew writes default project limits; retain the reviewed
    # project rules, including the shared boards' 0.20 mm pin escapes.
    name=slug+'.kicad_pro'
    source=ROOT/'modules'/slug/'electronics'/name
    if original_bytes is not None:source.write_bytes(original_bytes)
    shutil.copyfile(source,directory(slug)/name)
    write_rule(directory(slug),slug) # Staged DRC must apply it too.


def prepare(slug):
    dest=directory(slug)
    if not dest.exists():shutil.copytree(ROOT/'modules'/slug/'electronics',dest)
    source=ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb')
    project_bytes=source.with_suffix('.kicad_pro').read_bytes()
    board=p.LoadBoard(str(source))
    removed=list(board.GetTracks())+list(board.Zones());REMOVED.extend(removed)
    for obj in removed:board.Remove(obj)
    apply_constraints(board,slug)
    file=dest/(slug+'.kicad_pcb');board.SetFileName(str(file))
    p.SaveBoard(str(file),board)
    restore_rules(slug,project_bytes)
    assert p.ExportSpecctraDSN(board,str(file.with_suffix('.dsn')))
    dsn=file.with_suffix('.dsn');text=dsn.read_text().replace('(width 200)','(width 250)').replace('(clearance 50 (type smd_smd))','(clearance 200 (type smd_smd))')
    dsn.write_text(text)
    print(slug,'staged',len(list(board.GetTracks())),'fixed track/via items',flush=True)


def finish(slug):
    file=directory(slug)/(slug+'.kicad_pcb');b=p.LoadBoard(str(file))
    old_zones=list(b.Zones());REMOVED.extend(old_zones)
    for zone in old_zones:b.Remove(zone)
    assert p.ImportSpecctraSES(b,str(file.with_suffix('.ses')))
    ground=next(a.GetNetCode() for f in b.GetFootprints() for a in f.Pads() if a.GetNetname()=='GND')
    bounds=b.GetBoardEdgesBoundingBox()
    x,y,w,h=[p.ToMM(v) for v in (bounds.GetX(),bounds.GetY(),bounds.GetWidth(),bounds.GetHeight())]
    x-=60;y-=40
    for layer in (p.F_Cu,p.B_Cu):
        z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(ground);z.SetLocalClearance(p.FromMM(.25))
        z.SetThermalReliefGap(p.FromMM(.3));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetMinThickness(p.FromMM(.25))
        poly=z.Outline();poly.NewOutline()
        for q in ((x+.4,y+.4),(x+w-.4,y+.4),(x+w-.4,y+h-.4),(x+.4,y+h-.4)):poly.Append(*[point(q).x,point(q).y])
        b.Add(z)
    for track in b.GetTracks():
        if not isinstance(track,p.PCB_VIA) and track.GetWidth()<p.FromMM(.2):track.SetWidth(p.FromMM(.2))
    p.SaveBoard(str(file),b)
    restore_rules(slug)
    print(slug,'imported',len(list(b.GetTracks())),'items; added ground fills',flush=True)


if __name__=='__main__':
    for slug in sys.argv[2:]:globals()[sys.argv[1]](slug)
