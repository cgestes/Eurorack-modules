"""Generate J1.2 for a four-layer carrier from the released J1.0 copper."""

import shutil
import sys
from pathlib import Path

import pcbnew as pcb

base = Path(__file__).resolve().parent / "Rastouille-J"
dest = Path(sys.argv[1])
shutil.copytree(base, dest, ignore=shutil.ignore_patterns("*.kicad_prl", "~*"))
project = dest / "Rastouille-J.kicad_pcb"
board = pcb.LoadBoard(str(project))
assert board.GetCopperLayerCount() == 2 and {z.GetLayer() for z in board.Zones()} == {
    pcb.F_Cu,
    pcb.B_Cu,
}
board.SetCopperLayerCount(4)
title = board.GetTitleBlock()
title.SetRevision("J1.2")
board.SetTitleBlock(title)
for item in board.GetDrawings():
    if isinstance(item, pcb.PCB_TEXT):
        text = item.GetText()
        if text.startswith("RASTOUILLE J ") and "J1.0" in text:
            item.SetText("RAS-J J1.2  /  4L")
        elif "J1.0" in text:
            item.SetText(text.replace("J1.0", "J1.2"))
# The switched contacts work with the 4M7 returns on S7.8 Controls.
for ref in ("R205", "R206"):
    part = board.FindFootprintByReference(ref)
    assert part.GetValue() == "1M2"
    part.SetValue("2M")
pcb.SaveBoard(str(project), board)
sheet = project.with_suffix(".kicad_sch")
text = sheet.read_text()
assert text.count('"1M2"') == 2
sheet.write_text(
    text.replace("J1.0", "J1.2").replace("S7.5", "S7.8").replace('"1M2"', '"2M"')
    .replace("Cold plug only. Remove X.", "Cold plug only. Use S7.8 Controls.")
)
