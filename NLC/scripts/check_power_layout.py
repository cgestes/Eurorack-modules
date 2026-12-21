"""Check the native power revision against c7a487a; run with KiCad Python.

Verifies unchanged placement, pin nets, signal/ground tracks and via geometry,
and checks the actual rear legend against the reviewed visible location.
Electrical and filled-plane checks remain separate native DRC/layout checks.
"""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import power_layout as w
p=w.p


def signature(t):
    if isinstance(t,p.PCB_VIA):return (t.GetNetname(),tuple(w.point(t.GetPosition())),p.ToMM(t.GetWidth(p.F_Cu)),p.ToMM(t.GetDrillValue()))
    return (t.GetNetname(),int(t.GetLayer()),tuple(sorted([tuple(w.point(t.GetStart())),tuple(w.point(t.GetEnd()))])),p.ToMM(t.GetWidth()))


def check(slug):
    root=w.ROOT/slug;file=root/'electronics'/(slug+'.kicad_pcb');b=p.LoadBoard(str(file))
    old_bytes=subprocess.run(['git','show','c7a487a:'+slug+'/electronics/'+slug+'.kicad_pcb'],cwd=w.ROOT,capture_output=True,check=True).stdout
    with tempfile.TemporaryDirectory(prefix='arcore-power-review-') as td:
        old_file=Path(td)/(slug+'.kicad_pcb');old_file.write_bytes(old_bytes);old=p.LoadBoard(str(old_file))
        for is_via in (False,True):
            def entries(board):return sorted(signature(t) for t in board.GetTracks() if isinstance(t,p.PCB_VIA)==is_via and (is_via or t.GetNetname() not in w.POWER))
            assert entries(b)==entries(old),(slug,'unexpected signal/ground/via change')
        def footprints(board):
            return {f.GetReference():(tuple(w.point(f.GetPosition())),f.GetOrientationDegrees(),f.IsFlipped(),
                                     sorted((a.GetNumber(),a.GetNetname(),tuple(w.point(a.GetPosition()))) for a in f.Pads())) for f in board.GetFootprints()}
        assert footprints(old)==footprints(b),(slug,'placement or pin nets changed')
        def lengths(board):
            out=defaultdict(float)
            for t in board.GetTracks():
                if not isinstance(t,p.PCB_VIA) and t.GetNetname() in w.POWER:out[t.GetNetname()]+=p.ToMM(t.GetLength())
            return out
        before,after=lengths(old),lengths(b)
        assert before.keys()==after.keys() and all(abs(after[k]-v)<.003 for k,v in before.items()),(slug,'power centreline changed')
    spec=json.loads((root/'power-layout.json').read_text());texts=[t for t in b.GetDrawings() if isinstance(t,p.PCB_TEXT) and t.GetLayer()==p.B_SilkS and t.GetText()=='-12V']
    assert len(texts)==1
    label=spec['rear_labels'][0];text=texts[0]
    assert math.dist(w.point(text.GetPosition()),label['at_mm'])<.002 and text.IsMirrored()
    assert abs(text.GetTextAngle().AsDegrees()-label.get('angle_degrees',0))<.01
    w.labels(b,spec['rear_labels']) # Test actual bounds versus pads, body courtyards, silk and edges, without saving.
    by_width=defaultdict(float);longest=0;ground_vias=0
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA):ground_vias+=t.GetNetname()=='GND';continue
        if t.GetNetname() not in w.POWER:continue
        width=p.ToMM(t.GetWidth());length=p.ToMM(t.GetLength());by_width[str(round(width,3))]+=length
        if width<.499 and not t.IsLocked():longest=max(longest,length)
    result={'board_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'baseline_commit':'c7a487a',
            'signal_and_ground_tracks_unchanged':True,'all_via_geometry_unchanged':True,'power_centrelines_preserved':True,
            'footprint_positions_and_pad_nets_unchanged':True,'rear_minus12_label_visible_in_native_geometry':label,
            'power_length_mm_by_width':{k:round(v,3) for k,v in sorted(by_width.items())},
            'longest_unlocked_narrow_segment_mm':round(longest,3),'ground_via_count':ground_vias,
            'physical_connector_and_cable_fit_verified':False}
    (root/'validation/power-layout-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(slug,'power widths/marking verified; signal routing, vias and placement preserved',flush=True)


if __name__=='__main__':
    for slug in sys.argv[1:]:check(slug)
