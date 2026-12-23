"""Run the field solver over the sensitive nets of both layouts. Usage: batch_field.py <group> [workers]"""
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
    'ctl': r'^Net-\(U[1-6]02[CD]-\+\)$',
    'hp': r'^(HPT_[LR]|Net-\(RV701[AB]-W\))$',
    'rf': r'^RF\d[LR]$',
    'ac': r'^Net-\(C[1-6]0[27]-Pad2\)$',
    'mono': r'^(/Channel_\d/MONO|Net-\(J\d02-PadT\))$',
}
BOARDS = ['p4-engine', 'cl-main', 'p4-face', 'cl-control']


def job(a):
    b, net, dx = a
    try:
        o = field.run(b, net, 2.0, dx, quiet=True)
        return '%s %s ok %ss grid %s' % (b, net, o['seconds'], o['shape'])
    except SystemExit as e:
        return '%s %s skipped %s' % (b, net, e)
    except Exception as e:                       # noqa
        return '%s %s FAILED %r' % (b, net, e)


def main():
    groups = sys.argv[1].split(',')
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    jobs = []
    for g in groups:
        for b in BOARDS:
            d = json.load(open(os.path.join(field.OUT, 'dump', b + '.json')))
            nets = set(t['net'] for t in d['tracks']) | set(p['net'] for f in d['footprints'] for p in f['pads'])
            for n in sorted(nets):
                if re.match(GROUPS[g], n):
                    # size of the box decides the grid step
                    pts = [t['a'] for t in d['tracks'] if t['net'] == n] + [t['b'] for t in d['tracks'] if t['net'] == n] + \
                          [p['pos'] for f in d['footprints'] for p in f['pads'] if p['net'] == n]
                    if not pts:
                        continue
                    w = max(p[0] for p in pts) - min(p[0] for p in pts) + 4
                    h = max(p[1] for p in pts) - min(p[1] for p in pts) + 4
                    dx = 0.05 if w * h < 400 else 0.075 if w * h < 1100 else 0.1
                    jobs.append((b, n, dx))
    with Pool(workers) as pool:
        for line in pool.imap_unordered(job, jobs):
            print(line, flush=True)


if __name__ == '__main__':
    main()
