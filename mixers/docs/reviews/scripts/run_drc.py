"""Independent DRC + schematic parity on a temporary copy.
Usage: run_drc.py <schematic project folder> <board.kicad_pcb> <board dump json> <out.json> [--no-parity]
The schematic copy marks parts that are not on this board as on_board=no (same idea as both layouts' own scripts)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def main():
    proj, board, dump, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    parity = '--no-parity' not in sys.argv
    on_board = {f['ref'] for f in json.load(open(dump))['footprints']}
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td) / 'X'
        shutil.copytree(proj, folder, ignore=shutil.ignore_patterns('*.kicad_pcb', '*.kicad_pro', '*.kicad_dru', '*.kicad_prl', 'pcba', '*.pdf', '*.png'))
        for extra in ('MixerLocal.pretty', 'Process.pretty', 'fp-lib-table'):
            src = board.parent / extra
            if src.is_dir():
                shutil.copytree(src, folder / extra, dirs_exist_ok=True)
            elif src.is_file():
                # merge: keep board's table (it may add Process)
                shutil.copyfile(src, folder / extra)
        for ext in ('.kicad_pcb', '.kicad_pro', '.kicad_dru'):
            if board.with_suffix(ext).exists():
                shutil.copyfile(board.with_suffix(ext), folder / ('X' + ext))
        away = 0
        for file in sorted(folder.glob('*.kicad_sch')):
            lines = file.read_text(encoding='utf-8').split('\n')
            for i, line in enumerate(lines):
                if not line.startswith('(symbol (lib_id '):
                    continue
                refs = set(re.findall(r'\(reference "([A-Z]+\d+)"\)', line))
                if not refs:
                    continue
                here = {r in on_board for r in refs}
                assert len(here) == 1, refs
                if here == {False}:
                    assert line.count('(on_board yes)') == 1, refs
                    lines[i] = line.replace('(on_board yes)', '(on_board no)')
                    away += len(refs)
            file.write_text('\n'.join(lines).replace('(project "B-MIX"', '(project "X"'), encoding='utf-8')
        root = [p for p in folder.glob('*.kicad_sch') if p.stem == 'B-MIX'][0]
        root.rename(folder / 'X.kicad_sch')
        cmd = [CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--refill-zones', '--all-track-errors']
        if parity:
            cmd.append('--schematic-parity')
        cmd += ['-o', str(out), str(folder / 'X.kicad_pcb')]
        r = subprocess.run(cmd, text=True, capture_output=True)
        print(board.name, 'away', away, 'rc', r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:])
    d = json.load(open(out))
    from collections import Counter
    for k in ('violations', 'unconnected_items', 'schematic_parity'):
        items = d.get(k, [])
        print('  ', k, len(items), dict(Counter((v['type'], v['severity']) for v in items)))


if __name__ == '__main__':
    main()
