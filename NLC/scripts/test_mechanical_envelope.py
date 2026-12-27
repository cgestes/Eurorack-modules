"""Native negative controls for the rail-envelope guard; run with KiCad Python."""
import json,tempfile
from pathlib import Path
import pcbnew as p
import check_mechanical_envelope as check
root=Path(__file__).resolve().parents[1];slug='beat-freqs';original=root/'modules'/slug/'electronics'/f'{slug}.kicad_pcb'
out=[]
with tempfile.TemporaryDirectory(prefix='arcore-mechanical-') as name:
    check.ROOT=Path(name);dest=check.ROOT/'modules'/slug
    (dest/'electronics').mkdir(parents=True);(dest/'validation').mkdir()
    design=json.loads((root/'modules'/slug/'design.json').read_text())
    for case in ('113 mm board','body above rail envelope'):
        candidate=json.loads(json.dumps(design));b=p.LoadBoard(str(original))
        if case=='113 mm board':
            edge=next(g for g in b.GetDrawings() if g.GetLayer()==p.Edge_Cuts)
            z=edge.GetEnd();z.y+=p.FromMM(3);edge.SetEnd(z);candidate['board'][3]=113
        else:
            f=next(f for f in b.GetFootprints() if f.GetReference()=='R1')
            z=f.GetPosition();z.y=p.FromMM(48);f.SetPosition(z)
        p.SaveBoard(str(dest/'electronics'/f'{slug}.kicad_pcb'),b)
        (dest/'design.json').write_text(json.dumps(candidate))
        try:check.measure(slug)
        except AssertionError as e:
            message=str(e)
            assert ('110 mm rail envelope' in message) if case.startswith('113') else ('R1' in message),message
            out.append({'case':case,'refused':True,'reason':message})
        else:raise AssertionError('Guard accepted '+case)
(root/'validation/mechanical-negative-controls.json').write_text(json.dumps(out,indent=2)+'\n')
print('Mechanical guard refuses a 113 mm board and an overhanging body.')
