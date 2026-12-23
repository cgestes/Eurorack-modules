"""Field-solve the sensitive nets of both layouts (P5 and Claude's A2.10). Usage: h2h_batch.py <group,group|all> [workers]
Same solver, margin (2 mm) and mesh rule as the earlier review's batch_field.py. Differences: fresh board keys, both inputs of
U708B/U708D and of the gain-control amplifiers U102..U602 C/D, and a check that no two jobs share a result file."""
import json
import os
import re
import sys
from multiprocessing import Pool

import field

GROUPS = {
    'vca_in': r'^Net-\(U70[146][A-D]-IN\)$',
    'iv': r'^Net-\(U[1-6]01[BD]-−\)$',
    'insum': r'^Net-\(U[1-6]01[AC]-−\)$',
    'mainsum': r'^Net-\(U708[A-D]-[−+]\)$',
    'ctl': r'^Net-\(U[1-6]02[CD]-[−+]\)$',
    'hp': r'^(HPT_[LR]|Net-\(RV701[AB]-W\))$',
}
BOARDS = ['p5-engine', 'cl-main', 'p5-face', 'cl-control']


def jobs_for(groups):
    jobs = []
    for g in groups:
        for b in BOARDS:
            d = json.load(open(os.path.join(field.OUT, 'dump', b + '.json')))
            nets = set(t['net'] for t in d['tracks']) | set(p['net'] for f in d['footprints'] for p in f['pads'])
            for n in sorted(nets):
                if re.match(GROUPS[g], n):
                    pts = [t['a'] for t in d['tracks'] if t['net'] == n] + [t['b'] for t in d['tracks'] if t['net'] == n] + \
                          [v['pos'] for v in d['vias'] if v['net'] == n] + \
                          [p['pos'] for f in d['footprints'] for p in f['pads'] if p['net'] == n]
                    if not pts:
                        continue
                    w = max(p[0] for p in pts) - min(p[0] for p in pts) + 4
                    h = max(p[1] for p in pts) - min(p[1] for p in pts) + 4
                    dx = 0.05 if w * h < 1100 else 0.075          # the earlier batch dropped to 0.075 above 400 mm2; here one mesh for all
                    jobs.append((b, n, dx))
    return jobs


def job(a):
    b, net, dx = a
    try:
        o = field.run(b, net, 2.0, dx, quiet=True)
        return '%s %s ok %ss grid %s dx %g iters %d info %d' % (b, net, o['seconds'], o['shape'], dx, o['iters'], o['info'])
    except SystemExit as e:
        return '%s %s skipped %s' % (b, net, e)
    except Exception as e:                       # noqa
        return '%s %s FAILED %r' % (b, net, e)


def main():
    groups = list(GROUPS) if sys.argv[1] == 'all' else sys.argv[1].split(',')
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    jobs = jobs_for(groups)
    names = [field.cache_name(b, n, 2.0, dx) for b, n, dx in jobs]
    assert len(set(names)) == len(names), 'two jobs share a result file'
    assert len({(b, n) for b, n, _ in jobs}) == len(jobs)
    print('jobs', len(jobs), flush=True)
    with Pool(workers) as pool:
        for line in pool.imap_unordered(job, jobs):
            print(line, flush=True)


if __name__ == '__main__':
    main()
