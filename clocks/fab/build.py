"""Rebuild the four uploads only after both source projects and all plotted jobs pass."""
from pathlib import Path
import json, os, shutil, sys, tempfile
from plot import KP, here, clocks, create, run, sha


sys.path.insert(0, str(clocks.parent / "tools"))
import gerbers


def destination(filename):
    module = filename.removeprefix('UPLOAD-').split('-')[0].lower()
    assert module in ('nocturne', 'tapage')
    base = clocks / 'production'
    if filename.endswith('-Panel.svg'):
        return base / 'faceplates' / module / filename
    if filename.endswith('-Panel.zip'):
        return base / 'faceplates' / module / f'UPLOAD-{module}-faceplate.zip'
    if module == 'nocturne':
        job = base / 'boards/nocturne'
        return job / ('UPLOAD-nocturne.zip' if filename.endswith('.zip') else filename)
    job = base / 'sets' / f'{module}-set'
    return job / (f'UPLOAD-{module}-set.zip' if filename.endswith('.zip') else filename)


def inputs():
    shared=clocks.parent/'tools/boardkit'
    files=[*here.glob('*.py'),here/'lands.json',here/'stock-2026-12-26.csv',shared/'geometry.py',shared/'via_rules.py']
    for name in ['Tapage','Nocturne']:
        root=clocks/'modules'/name.lower()/'hardware'
        files.extend(root/f for f in ['BOM.csv','checks/layout.json'])
    return {str(f.relative_to(clocks.parent)):sha(f) for f in files}


def main():
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        raise RuntimeError('Fabrication checks require Python assertions')
    original=inputs()
    # The checks run on copies of the modules, away from tools/boardkit.
    os.environ['PYTHONPATH']=os.pathsep.join(filter(None,[str(clocks.parent/'tools'),os.environ.get('PYTHONPATH')]))
    modules=['Tapage','Nocturne']
    with tempfile.TemporaryDirectory(prefix='clock-jlc-') as tmp:
        t=Path(tmp)
        stage=t/'source'
        for name in modules:
            shutil.copytree(clocks/'modules'/name.lower(),stage/name.lower(),ignore=shutil.ignore_patterns(
                '*.zip','__pycache__','*.kicad_prl','*-backups','.DS_Store'))
        for name in modules:
            hw=stage/name.lower()/'hardware'
            run(hw/'check.sh')
            run(hw/'boards.sh')
            saved=clocks/'modules'/name.lower()/'hardware/checks/layout.json'
            assert json.loads(saved.read_text())==json.loads((hw/'checks/layout.json').read_text()),name
        create(t)
        run(KP,here/'audit.py',t)
        run('uv','run',here/'release.py',t)
        for f in (t/'out').iterdir():
            out = destination(f.name)
            out.parent.mkdir(parents=True, exist_ok=True)
            if f.suffix == '.zip':
                gerbers.publish(f, out.parent, name=out.name, level=9)
            else:
                shutil.copyfile(f,out)
        evidence=json.loads((t/'verification.json').read_text())
        assert inputs()==original
        evidence['inputs']=original
        evidence['hashes'] = {
            str(destination(name).relative_to(clocks)): digest
            for name, digest in evidence['hashes'].items()
        }
        (here/'verification.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
        verify()
        print('Published checked jobs to', clocks/'production')


def verify():
    evidence=json.loads((here/'verification.json').read_text())
    assert evidence.pop('inputs')==inputs()
    hashes=evidence.pop('hashes')
    targets = {clocks / name for name in hashes}
    for path in targets:
        if path.suffix == '.zip':
            assert gerbers.build(path.parent) == path
    assert len(targets) == len(hashes)
    assert targets == {f for job in {p.parent for p in targets} for f in job.iterdir() if f.suffix in ('.csv','.zip','.svg')}
    for name,value in hashes.items():
        assert sha(clocks / name)==value,name
    for name,job in evidence.items():
        root=clocks/'modules'/name.split('-')[0].lower()/'hardware'
        for src,h in job['sources'].items():
            assert sha(root/src)==h,(name,src)
    print('Release files and source hashes verified.')


if __name__=='__main__':main()
