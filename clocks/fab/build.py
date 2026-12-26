"""Rebuild the four uploads only after both source projects and all plotted jobs pass."""
from pathlib import Path
import json, os, shutil, tempfile
from plot import KP, here, clocks, create, run, sha


def inputs():
    files=[*here.glob('*.py'),here/'lands.json',here/'stock-2026-12-26.csv',clocks.parent/'blanks/geometry.py']
    for name in ['Tapage','Nocturne']:
        root=clocks/name/'hardware'
        files.extend(root/f for f in ['BOM.csv','checks/layout.json','via_rules.py'])
    return {str(f.relative_to(clocks.parent)):sha(f) for f in files}


def main():
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        raise RuntimeError('Fabrication checks require Python assertions')
    original=inputs()
    modules=['Tapage','Nocturne']
    with tempfile.TemporaryDirectory(prefix='clock-jlc-') as tmp:
        t=Path(tmp)
        stage=t/'source'
        for name in modules:
            shutil.copytree(clocks/name,stage/name,ignore=shutil.ignore_patterns(
                '*.zip','__pycache__','*.kicad_prl','*-backups','.DS_Store'))
        for name in modules:
            hw=stage/name/'hardware'
            run(hw/'check.sh')
            run(hw/'boards.sh')
            saved=clocks/name/'hardware/checks/layout.json'
            assert json.loads(saved.read_text())==json.loads((hw/'checks/layout.json').read_text()),name
        create(t)
        run(KP,here/'audit.py',t)
        run('uv','run',here/'release.py',t)
        dest=clocks/'JLCPCB_UPLOAD'
        dest.mkdir(exist_ok=True)
        for f in (t/'out').iterdir():
            shutil.copyfile(f,dest/f.name)
        evidence=json.loads((t/'verification.json').read_text())
        assert inputs()==original
        evidence['inputs']=original
        (here/'verification.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
        verify()
        print('Published flat ZIPs and CSVs to',dest)


def verify():
    dest=clocks/'JLCPCB_UPLOAD'
    evidence=json.loads((here/'verification.json').read_text())
    assert evidence.pop('inputs')==inputs()
    hashes=evidence.pop('hashes')
    assert set(hashes)=={f.name for f in dest.iterdir() if f.suffix in ('.csv','.zip','.svg')}
    for name,value in hashes.items():
        assert sha(dest/name)==value,name
    for name,job in evidence.items():
        root=clocks/name.split('-')[0]/'hardware'
        for src,h in job['sources'].items():
            assert sha(root/src)==h,(name,src)
    print('Release files and source hashes verified.')


if __name__=='__main__':main()
