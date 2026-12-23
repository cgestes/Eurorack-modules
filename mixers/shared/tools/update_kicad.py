#!/usr/bin/env python3
"""Rebuild the P5 schematic and shared circuits from values.py and generate_kicad.py, then run every check.

Needs Python 3, KiCad 10, ngspice and pdfunite (poppler). Replaces the schematics, so it stops if any target has uncommitted changes. Pass --force to replace them anyway.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, json, subprocess, sys, tempfile
sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
from projects import CIRCUITS as CAD, circuit, install_schematic
CHECKS = CAD/'Checks'
sys.path[:0] = [str(TOOLS), str(CHECKS)]
import generate_kicad, values, verify
PROJECTS = [circuit(m) for m in verify.MODULES]

KICAD_PYTHON = Path('/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3')

def sh(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw).stdout

def replace_projects():
    with tempfile.TemporaryDirectory() as td:
        new = Path(td)/'new'
        meta = generate_kicad.build(new)
        for m in verify.MODULES:
            dest = circuit(m)
            dest.mkdir(exist_ok=True)
            for old in dest.glob('*.kicad_sch'):
                old.unlink()
            install_schematic(new/m, dest)
    (CHECKS/'baseline.json').write_text(json.dumps(meta))
    (CHECKS/'values.inc').write_text(values.spice())

def write_tables():
    with open(CAD/'Panel-map.csv', encoding='utf-8') as f:
        panel = list(csv.DictReader(f))
    mods = verify.load(json.loads((CHECKS/'baseline.json').read_text()))
    for name, table in verify.tables(mods, panel).items():
        with open(CAD/name, 'w', encoding='utf-8', newline='') as f:
            csv.writer(f, lineterminator='\r\n').writerows(table)

def export(m):
    root = circuit(m)/(m+'.kicad_sch')
    sh(verify.CLI, 'sch', 'erc', '--exit-code-violations', '-o', CHECKS/(m+'.erc.txt'), root)
    sh(verify.CLI, 'sch', 'export', 'pdf', '-o', circuit(m)/(m+'.pdf'), root)

def check(name):
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run([sys.executable, str(CHECKS/name)], cwd=td, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode, r.stdout

def main():
    if '--force' not in sys.argv and sh('git', 'status', '--porcelain', '--', CAD, circuit('B-MIX'), cwd=CAD).strip():
        raise SystemExit('Shared circuits or the Doseur schematic have uncommitted changes. Commit them, or pass --force to replace them.')
    if any(any(p.glob('~*.lck')) for p in PROJECTS):
        raise SystemExit('A project is open in KiCad. Close it first.')
    replace_projects()
    write_tables()
    names = ['verify.py', 'operating_points.py', 'linked.py']
    with ThreadPoolExecutor(6) as pool:
        exports = [pool.submit(export, m) for m in verify.MODULES]
        checks = [pool.submit(check, n) for n in names]
        for e in exports:
            e.result()
        results = [c.result() for c in checks]
    sh('pdfunite', *[circuit(m)/(m+'.pdf') for m in verify.MODULES], CAD/'B-MIX-A2-schematics.pdf')
    if KICAD_PYTHON.exists():
        sh(KICAD_PYTHON, TOOLS/'generate_fit.py')
    else:
        print('KiCad Python not found. fit.svg was not rebuilt.')
    for name, (code, text) in zip(names, results):
        print(f'# {name}\n{text}')
    if any(code for code, _ in results):
        raise SystemExit('A check failed. results.txt was not updated.')
    version = sh(verify.CLI, 'version').strip()
    engines = {'verify.py': f'KiCad {version}, ngspice'}
    (CHECKS/'results.txt').write_text('\n'.join(f'# {n} ({engines.get(n, "ngspice")})\n{t}' for n, (_, t) in zip(names, results)))

if __name__ == '__main__':
    main()
