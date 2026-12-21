"""Import the local Freerouting SES; verify independently with KiCad DRC."""
from pathlib import Path
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
board=ROOT/'electronics/bongo-fury.kicad_pcb'
project=board.with_suffix('.kicad_pro');project_bytes=project.read_bytes()
b=p.LoadBoard(str(board))
assert p.ImportSpecctraSES(b,str(board.with_suffix('.ses')))
p.SaveBoard(str(board),b)
project.write_bytes(project_bytes)
print('Imported routing:',len(list(b.GetTracks())),'track/via items')
