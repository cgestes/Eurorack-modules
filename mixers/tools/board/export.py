#!/usr/bin/env python3
"""Write everything needed to order assembled B:MIX boards: python3 export.py   (about a minute)

Builds the panel from the two saved boards, checks it, and fills kicad/B-MIX/pcba. Stops when the boards have
changed since make.py checked them.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, re, shutil, sys, tempfile, zipfile
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as d
from make import CHECKS, CLI, KPY, drc, sh

OUT = d.PROJECT / 'pcba'
# No paste layer for the underside: what sits there is soldered by hand.
LAYERS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'


def main():
    report = json.loads((CHECKS / 'B-MIX-boards.json').read_text())
    for b in d.BOARDS:
        if hashlib.sha256((d.PROJECT / f'B-MIX-{b}.kicad_pcb').read_bytes()).hexdigest() != report[b]['sha256']:
            raise SystemExit(f'B-MIX-{b} has changed since it was checked. Run make.py --check first.')
    if d.schematic_digest() != report['schematic_sha256']:
        raise SystemExit('The schematic has changed since the boards were checked. Run make.py --check first.')
    text = (CHECKS / 'B-MIX-boards.drc.txt').read_text()
    if len(re.findall(r': 0 violations, 0 unconnected items, 0 schematic parity', text)) != 2:
        raise SystemExit('The boards did not pass DRC.')
    print(sh(KPY, HERE / 'pcba.py', 'panel', d.PROJECT).stdout.strip())
    board = d.PROJECT / 'B-MIX-panel.kicad_pcb'
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(4) as pool:
        new, gerbers = Path(td) / 'pcba', Path(td) / 'gerbers'
        new.mkdir()
        gerbers.mkdir()
        jobs = [pool.submit(sh, CLI, 'pcb', 'export', 'gerbers', '--use-drill-file-origin', '-l', LAYERS, '-o', gerbers, board),
                pool.submit(sh, CLI, 'pcb', 'export', 'drill', '--drill-origin', 'plot', '--excellon-separate-th', '--excellon-oval-format', 'alternate', '-o', str(gerbers) + '/', board),
                pool.submit(sh, KPY, HERE / 'pcba.py', 'files', d.PROJECT, new)]
        text, found = drc('panel')
        for j in jobs:
            j.result()
        print(text)
        for v in found[:30]:
            print('  ', v['severity'], v['type'], v['description'], [i['description'][:60] for i in v['items']])
        if found:
            raise SystemExit('The panel did not pass DRC. Nothing was exported.')
        print(jobs[2].result().stdout.strip())
        names = sorted(f.name for f in gerbers.iterdir() if f.suffix != '.gbrjob')
        with zipfile.ZipFile(new / 'B-MIX-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
            for n in names:
                z.write(gerbers / n, n)
        print(len(names), 'fabrication files:', ' '.join(names))
        if OUT.exists():
            shutil.rmtree(OUT)
        shutil.copytree(new, OUT)


if __name__ == '__main__':
    main()
