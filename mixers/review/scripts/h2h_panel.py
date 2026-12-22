"""Is the order panel the two measured boards? Every footprint pad, track and via of each standalone board is looked up
on the panel after the board's transform (translation, or mirror about a vertical axis for the board that is turned over)."""
import collections, json, math, os, statistics, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
FLIP = {'F.Cu': 'B.Cu', 'B.Cu': 'F.Cu', 'In1.Cu': 'In2.Cu', 'In2.Cu': 'In1.Cu'}


def r(v):
    # 10 um bins whose edges sit 0.3 um off the half-micron grid, so that 122.9875 never splits on float rounding
    return math.floor((v + 0.0053) * 100) / 100


def check(panel_key, boards):
    P = json.load(open(os.path.join(OUT, 'dump', panel_key + '.json')))
    pf = collections.defaultdict(list)
    for f in P['footprints']:
        pf[f['ref']].append(f)
    used_refs = set()
    ptracks = collections.Counter((t['layer'], tuple(sorted((tuple(map(r, t['a'])), tuple(map(r, t['b']))))), r(t['w']), t['net']) for t in P['tracks'])
    pvias = collections.Counter((tuple(map(r, v['pos'])), r(v['dia']), r(v['drill']), v['net']) for v in P['vias'])
    print('==', panel_key, 'footprints', len(P['footprints']), 'tracks', len(P['tracks']), 'vias', len(P['vias']), 'edge bbox', [round(x, 2) for x in P['edge_bbox']],
          'size %.2f x %.2f mm' % (P['edge_bbox'][2] - P['edge_bbox'][0], P['edge_bbox'][3] - P['edge_bbox'][1]))
    for key, prefix in boards:
        B = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
        # transform from the footprints
        sums, diffs, dys, sides = [], [], [], collections.Counter()
        for f in B['footprints']:
            cands = [g for g in pf.get(f['ref'], []) if g['fpid'] == f['fpid']]
            if len(cands) != 1:
                continue
            g = cands[0]
            sums.append(g['pos'][0] + f['pos'][0]); diffs.append(g['pos'][0] - f['pos'][0]); dys.append(g['pos'][1] - f['pos'][1])
            sides[(f['layer'], g['layer'])] += 1
        flipped = statistics.pstdev(sums) < statistics.pstdev(diffs)
        dy = statistics.median(dys)
        kx = statistics.median(sums if flipped else diffs)
        def tx(p):
            return (r(kx - p[0]) if flipped else r(p[0] + kx), r(p[1] + dy))
        def lay(l):
            return FLIP.get(l, l) if flipped else l
        def net(n):
            if not n:
                return n
            return prefix + (n.replace('/', '__') if prefix.endswith('_') else n)      # the P5 panel writes '/' as '__'
        print('  %s: %s, x %s %.3f, y + %.3f; footprint sides (board, panel) %s' % (key, 'mirrored (turned over)' if flipped else 'translated', 'mirror sum' if flipped else 'shift', kx, dy, dict(sides)))
        miss = collections.Counter()
        n = collections.Counter()
        for f in B['footprints']:
            cands = pf.get(f['ref'], [])
            g = next((c for c in cands if c['fpid'] == f['fpid'] and tx(f['pos']) == tuple(map(r, c['pos']))), None)
            n['footprints'] += 1
            if g is None:
                miss['footprint ' + f['ref']] += 1
                continue
            used_refs.add(id(g))
            if g['layer'] != lay(f['layer']) or g['value'] != f['value']:
                miss['footprint side/value ' + f['ref']] += 1
            gp = collections.Counter((p['num'], tuple(map(r, p['pos'])), tuple(sorted(map(r, p['size']))), tuple(sorted(map(r, p['drill']))), p['net'], tuple(sorted(l for l in p['layers'] if l.endswith('.Cu')))) for p in g['pads'])
            for p in f['pads']:
                n['pads'] += 1
                k = (p['num'], tx(p['pos']), tuple(sorted(map(r, p['size']))), tuple(sorted(map(r, p['drill']))), net(p['net']), tuple(sorted(lay(l) for l in p['layers'] if l.endswith('.Cu'))))
                if gp[k] <= 0:
                    miss['pad'] += 1
                    if miss['pad'] <= 3:
                        print('      pad differs', f['ref'], k, [x for x in gp if x[0] == p['num']][:1])
                else:
                    gp[k] -= 1
        for t in B['tracks']:
            n['tracks'] += 1
            k = (lay(t['layer']), tuple(sorted((tx(t['a']), tx(t['b'])))), r(t['w']), net(t['net']))
            if ptracks[k] <= 0:
                miss['track'] += 1
            else:
                ptracks[k] -= 1
        for v in B['vias']:
            n['vias'] += 1
            k = (tx(v['pos']), r(v['dia']), r(v['drill']), net(v['net']))
            if pvias[k] <= 0:
                miss['via'] += 1
            else:
                pvias[k] -= 1
        za = collections.Counter()
        for z in B['zones']:
            for l, f_ in z['filled'].items():
                za[(net(z['net']), lay(l))] += f_.get('area_mm2', 0)
        zp = collections.Counter()
        for z in P['zones']:
            for l, f_ in z['filled'].items():
                zp[(z['net'], l)] += f_.get('area_mm2', 0)
        zd = {k: round(zp.get(k, 0) - v, 2) for k, v in za.items() if abs(zp.get(k, 0) - v) > 0.5}
        print('     compared', dict(n), '; not found on the panel:', dict(miss) or 'none', '; zone fill area differences over 0.5 mm2:', zd or 'none')
    left_t = sum(ptracks.values()); left_v = sum(pvias.values())
    extra = [f for f in P['footprints'] if id(f) not in used_refs]
    print('  panel items that belong to neither board: tracks %d, vias %d, footprints %d %s' % (left_t, left_v, len(extra), sorted(collections.Counter(f['fpid'].split(':')[-1] for f in extra).items())))


check('p5-panel', (('p5-face', 'F_'), ('p5-engine', 'E_')))
# does the '/' -> '__' renaming on the P5 panel merge two nets?
for key, prefix in (('p5-face', 'F_'), ('p5-engine', 'E_')):
    B = json.load(open(os.path.join(OUT, 'dump', key + '.json')))
    nets = {p['net'] for f in B['footprints'] for p in f['pads'] if p['net']}
    m = collections.Counter(prefix + n.replace('/', '__') for n in nets)
    print('  %s nets %d, panel names %d, merged by the renaming: %s' % (key, len(nets), len(m), [k for k, c in m.items() if c > 1] or 'none'))
check('cl-panel', (('cl-control', 'C:'), ('cl-main', 'M:')))
