"""Run Freerouting with vias in or touching solder pads explicitly refused.

Freerouting 2.6.0 otherwise infers both permissions for the whole board from
the vias already present. A fixed ground via touching one capacitor pad was
enough to put 409 vias in solder pads across seven boards. Usage:
  python3 scripts/autoroute.py <freerouting.jar> <input.dsn> <output.ses> [extra router options]
"""
from pathlib import Path
import subprocess
import sys

REFUSED=('via_in_pad','via_touching_pad')


def main(jar,dsn,ses,*extra):
    ses=Path(ses).resolve();log=ses.with_suffix('.router.log')
    options=[f'--router.autorouter.{name}=false' for name in REFUSED]
    assert not any(name in option for option in extra for name in REFUSED),'Vias in pads are not negotiable here'
    if not any('max_passes' in o or o=='-mp' for o in extra):options+=['--router.autorouter.max_passes=30']
    if not any('max_threads' in o or o=='-mt' for o in extra):options+=['--router.max_threads=2']
    ses.unlink(missing_ok=True) # Never mistake an earlier session for this run's output.
    with log.open('w') as out:
        subprocess.run(['java','-Djava.awt.headless=true','-jar',str(Path(jar).resolve()),'-de',str(Path(dsn).resolve()),'-do',str(ses),
                        *options,*extra],stdout=out,stderr=subprocess.STDOUT,check=True)
    text=log.read_text(errors='replace')
    inferred=[name for name in REFUSED if name+' = true' in text]
    assert not inferred,('Router overrode the via setting; a fixed via probably touches a pad',inferred)
    assert ses.is_file(),('Router wrote no session',str(log))
    print(ses.name,'routed; log',log.name,flush=True)


if __name__=='__main__':main(*sys.argv[1:])
