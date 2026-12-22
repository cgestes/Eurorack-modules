"""Crop a picture of a board region. Usage: pic.py <board key> <layers,comma> x0 y0 x1 y1 out.png [dpi]
Board keys: p4-face p4-engine cl-control cl-main cl-panel. Coordinates are board mm."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
SRC = {
    'p4-face': 'src/p4/mixers/boards/B-MIX-P4/Face/Face.kicad_pcb',
    'p4-engine': 'src/p4/mixers/boards/B-MIX-P4/Engine/Engine.kicad_pcb',
    'cl-control': 'src/cl/mixers/kicad/B-MIX/B-MIX-control.kicad_pcb',
    'cl-main': 'src/cl/mixers/kicad/B-MIX/B-MIX-main.kicad_pcb',
    'cl-panel': 'src/cl/mixers/kicad/B-MIX/B-MIX-panel.kicad_pcb',
}


def main():
    key, layers = sys.argv[1], sys.argv[2]
    x0, y0, x1, y1 = map(float, sys.argv[3:7])
    out = sys.argv[7]
    dpi = int(sys.argv[8]) if len(sys.argv) > 8 else 600
    cache = os.path.join(ROOT, 'out', 'pdf')
    os.makedirs(cache, exist_ok=True)
    pdf = os.path.join(cache, '%s-%s.pdf' % (key, layers.replace(',', '_').replace('.', '')))
    if not os.path.exists(pdf):
        r = subprocess.run([CLI, 'pcb', 'export', 'pdf', '--mode-single', '--layers', layers, '-o', pdf, os.path.join(ROOT, SRC[key])],
                           capture_output=True, text=True)
        if not os.path.exists(pdf):
            print(r.stdout[-2000:], r.stderr[-2000:])
            raise SystemExit(1)
    s = dpi / 25.4
    base = out[:-4]
    subprocess.run(['pdftoppm', '-r', str(dpi), '-x', str(int(x0 * s)), '-y', str(int(y0 * s)), '-W', str(int((x1 - x0) * s)),
                    '-H', str(int((y1 - y0) * s)), '-png', '-singlefile', pdf, base], check=True)
    print(out)


if __name__ == '__main__':
    main()
