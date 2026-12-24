"""Reproduce the historical A2 study. Use panel_lines.py for current Doseur fronts."""
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'panel_source'))
from a2 import A2
from panels import Panel, rows
if len(sys.argv)!=2:
    raise SystemExit("Usage: python3 generate_panels.py NEW_DIRECTORY")
dest=Path(sys.argv[1]).resolve()
dest.mkdir(parents=True,exist_ok=False)
for panel,filename in [(Panel('cv'),'B-CV-8HP.svg'),(A2('A'),'B-MIX-A2.svg'),(Panel('send'),'B-SEND-14HP.svg')]:
    panel.check()
    (dest/filename).write_text(panel.svg,encoding='utf-8')
with (dest/'panel-centres-mm.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['panel','id','function','part','x_mm','y_mm','front_diameter_mm','envelope_left_mm','envelope_top_mm','envelope_right_mm','envelope_bottom_mm'])
    writer.writerows(rows)
