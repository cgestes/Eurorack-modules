#!/usr/bin/env python3
"""Rebuild, route and check both B:MIX boards from the schematic and the saved placements.

  python3 make.py                 replaces B-MIX-control and B-MIX-main in kicad/B-MIX (about ten minutes)
  python3 make.py --check         only checks the boards that are there, and rewrites the reports
  python3 make.py --place         tries to improve the saved placements first (about 2 minutes more)

Needs KiCad 10 and clang++. Rebuilding discards edits made by hand in the PCB editor, so it stops when the
board files have uncommitted changes. Pass --force to replace them anyway.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as d
CLI = os.environ.get('KICAD_CLI') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
KPY = '/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3'
CHECKS = d.MIXERS / 'kicad/Checks'
ROUTE_SECONDS = '300'                    # the most computing time for a first complete routing, and three times that with polishing


def sh(*args, **kw):
    r = subprocess.run([str(a) for a in args], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    if r.returncode:
        raise SystemExit(f'{args[0]} failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    return r


def build(board, net, exe, tmp):
    name = 'B-MIX-' + board
    sh(KPY, HERE / 'build.py', 'prepare', net, HERE / f'placement-{board}.json', board, tmp)
    with open(tmp / (name + '.route.in')) as f:
        r = sh(exe, ROUTE_SECONDS, d.ROUTER_SEED[board], stdin=f)
    (tmp / (name + '.route.out')).write_text(r.stdout)
    sh(KPY, HERE / 'build.py', 'finish', board, tmp)
    return name + ': ' + r.stderr.strip().splitlines()[-1]


def drc(board):
    """DRC on a temporary copy, zones refilled, every severity reported. Both boards are compared with the schematic too."""
    name = 'B-MIX-' + board
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td) / 'B-MIX'
        shutil.copytree(d.PROJECT, folder)
        out = Path(td) / 'drc.json'
        parity = board in d.BOARDS                       # the panel holds two boards, and pcba.py compares it with them
        if parity:
            assert d.board_schematic(folder, board) > 0
        done = sh(CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--refill-zones', *['--schematic-parity'] * parity, '-o', out, folder / (name + '.kicad_pcb'))
        assert 'Failed to fetch' not in done.stdout + done.stderr, done.stderr
        r = json.loads(out.read_text())
    kinds = ['violations', 'unconnected_items'] + ['schematic_parity'] * parity
    text = ', '.join(f"{len(r[k])} {k.replace('_', ' ')}" for k in kinds)
    return f"{name}: {text} (KiCad {r['kicad_version']}, all severities)", [v for k in kinds for v in r[k]]


def main():
    files = [d.PROJECT / f'B-MIX-{b}.{e}' for b in d.BOARDS for e in ('kicad_pcb', 'kicad_pro', 'kicad_dru')]
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(2) as pool:
        tmp = Path(td)
        net = tmp / 'net.xml'
        sh(CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', net, d.PROJECT / 'B-MIX.kicad_sch')
        if '--check' not in sys.argv:
            if '--force' not in sys.argv and sh('git', 'status', '--porcelain', '--', *files, cwd=HERE).stdout.strip():
                raise SystemExit('The board files have uncommitted changes. Commit them, or pass --force to replace them.')
            if '--place' in sys.argv:
                sh(KPY, HERE / 'geometry.py', net, tmp / 'geo.json')
                for b, seconds in (('control', '+30'), ('main', '+90')):
                    print(sh(sys.executable, HERE / 'place.py', tmp / 'geo.json', b, HERE / f'placement-{b}.json', seconds).stdout)
            shutil.copytree(d.PROJECT / 'MixerLocal.pretty', tmp / 'MixerLocal.pretty')
            shutil.copy(d.PROJECT / 'fp-lib-table', tmp)
            sh('clang++', '-O3', '-std=c++17', '-o', tmp / 'route', HERE / 'route.cpp')
            for line in pool.map(lambda b: build(b, net, tmp / 'route', tmp), d.BOARDS):
                print(line)
            for f in files:
                shutil.copy(tmp / f.name, f)
        results = list(pool.map(drc, d.BOARDS))
        for text, found in results:
            print(text)
            for v in found[:20]:
                print('  ', v['severity'], v['type'], v['description'])
        r = sh(KPY, HERE / 'check.py', net, d.PROJECT, CHECKS / 'B-MIX-boards.json')
        print(r.stdout.strip().splitlines()[-1])
    (CHECKS / 'B-MIX-boards.drc.txt').write_text('\n'.join(t for t, _ in results) + '\n')
    if any(found for _, found in results):
        raise SystemExit('DRC is not clean.')


if __name__ == '__main__':
    main()
