"""3D electrostatic field solution of the stray capacitance from one net to every other net.

The copper of all layers around the victim net is rasterised on a 0.05 mm grid (tracks, pads, vias with their
barrels, filled zones). The victim is set to 1 V and every other conductor to 0 V, Laplace's equation is solved by
finite volumes with the board dielectric (er 4.4) and air, and the charge induced on each other net is its mutual
capacitance to the victim. Open (Neumann) boundaries. Solder mask and component bodies are left out.

Usage: field.py <board key> <victim net> [margin mm] [dx mm]     (run with the venv python: numpy, scipy)
"""
import hashlib
import json
import math
import os
import sys
import time

import numpy as np
from scipy.sparse.linalg import LinearOperator, cg

HERE = os.path.dirname(os.path.abspath(__file__))
# Callers set OUT to their own folder, with the board dumps in OUT/dump. The mixer review
# copies this file into its scripts folder and uses the default beside it.
OUT = os.path.join(os.path.dirname(HERE), 'out')
EPS0 = 8.854e-12
ER = 4.4
AIR = [0.07, 0.1, 0.15, 0.25, 0.4, 0.6, 0.9, 1.2]
PRE = [0.07, 0.07, 0.0704]
CORE4 = [0.07, 0.1, 0.16, 0.2, 0.2, 0.16, 0.105, 0.07]
CORE2 = [0.07, 0.1, 0.15, 0.2, 0.23, 0.23, 0.2, 0.15, 0.1, 0.07]


def zstack(layers):
    """z node coordinates, eps of each interval, node index of each copper layer."""
    dz, er, cu = [], [], {}
    for d in reversed(AIR):
        dz.append(d)
        er.append(1.0)
    cu['B.Cu'] = len(dz)
    if 'In1.Cu' in layers:
        for d in PRE:
            dz.append(d)
            er.append(ER)
        cu['In2.Cu'] = len(dz)
        for d in CORE4:
            dz.append(d)
            er.append(ER)
        cu['In1.Cu'] = len(dz)
        for d in PRE:
            dz.append(d)
            er.append(ER)
    else:
        for d in CORE2:
            dz.append(d)
            er.append(ER)
    cu['F.Cu'] = len(dz)
    for d in AIR:
        dz.append(d)
        er.append(1.0)
    return np.array(dz), np.array(er), cu


def raster_poly(mask, outer, holes, x0, y0, dx):
    """Even-odd scanline fill of a polygon with holes into a boolean mask[nx, ny]."""
    nx, ny = mask.shape
    edges = []
    for ring in [outer] + list(holes):
        r = np.asarray(ring, dtype=float)
        if len(r) < 3:
            continue
        a = r
        b = np.roll(r, -1, axis=0)
        edges.append(np.hstack([a, b]))
    if not edges:
        return
    e = np.vstack(edges)
    ymin = np.minimum(e[:, 1], e[:, 3])
    ymax = np.maximum(e[:, 1], e[:, 3])
    j0 = max(0, int(math.floor((ymin.min() - y0) / dx)))
    j1 = min(ny - 1, int(math.ceil((ymax.max() - y0) / dx)))
    xs_grid = x0 + dx * np.arange(nx)
    for j in range(j0, j1 + 1):
        y = y0 + j * dx + 1e-7
        sel = (ymin <= y) & (ymax > y)
        if not sel.any():
            continue
        s = e[sel]
        xi = s[:, 0] + (y - s[:, 1]) * (s[:, 2] - s[:, 0]) / (s[:, 3] - s[:, 1])
        xi.sort()
        # count crossings left of each grid x
        cnt = np.searchsorted(xi, xs_grid, side='right')
        mask[:, j] |= (cnt % 2 == 1)


def build(board_key, victim, margin, dx, region=None):
    d = json.load(open(os.path.join(OUT, 'dump', board_key + '.json')))
    layers = [l for l in d['layers'] if l.endswith('.Cu')]
    dz, er, cu = zstack(layers)
    # victim extent
    pts = []
    for t in d['tracks']:
        if t['net'] == victim:
            pts += [t['a'], t['b']]
    for v in d['vias']:
        if v['net'] == victim:
            pts.append(v['pos'])
    for f in d['footprints']:
        for p in f['pads']:
            if p['net'] == victim:
                pts.append(p['pos'])
    if not pts:
        raise SystemExit('net not on this board: ' + victim)
    if region:
        xa, ya, xb, yb = region
    else:
        xa, ya = min(p[0] for p in pts) - margin, min(p[1] for p in pts) - margin
        xb, yb = max(p[0] for p in pts) + margin, max(p[1] for p in pts) + margin
    nx, ny, nz = int(round((xb - xa) / dx)) + 1, int(round((yb - ya) / dx)) + 1, len(dz) + 1
    ids = np.zeros((nx, ny, nz), dtype=np.int16)
    names = ['']
    idx = {}

    def nid(net):
        if net not in idx:
            idx[net] = len(names)
            names.append(net)
        return idx[net]

    X = (xa + dx * np.arange(nx))[:, None]
    Y = (ya + dx * np.arange(ny))[None, :]

    def window(cx0, cy0, cx1, cy1):
        i0 = max(0, int(math.floor((cx0 - xa) / dx)))
        i1 = min(nx, int(math.ceil((cx1 - xa) / dx)) + 1)
        j0 = max(0, int(math.floor((cy0 - ya) / dx)))
        j1 = min(ny, int(math.ceil((cy1 - ya) / dx)) + 1)
        return i0, i1, j0, j1

    def disc(k, c, r, net):
        i0, i1, j0, j1 = window(c[0] - r, c[1] - r, c[0] + r, c[1] + r)
        if i0 >= i1 or j0 >= j1:
            return
        m = (X[i0:i1] - c[0]) ** 2 + (Y[:, j0:j1] - c[1]) ** 2 <= r * r
        sub = ids[i0:i1, j0:j1, k]
        sub[m] = nid(net)

    def seg(k, a, b, w, net):
        r = w / 2
        i0, i1, j0, j1 = window(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)
        if i0 >= i1 or j0 >= j1:
            return
        px, py = X[i0:i1], Y[:, j0:j1]
        vx, vy = b[0] - a[0], b[1] - a[1]
        L2 = vx * vx + vy * vy
        if L2 == 0:
            dd = (px - a[0]) ** 2 + (py - a[1]) ** 2
        else:
            t = np.clip(((px - a[0]) * vx + (py - a[1]) * vy) / L2, 0, 1)
            dd = (px - (a[0] + t * vx)) ** 2 + (py - (a[1] + t * vy)) ** 2
        sub = ids[i0:i1, j0:j1, k]
        sub[dd <= r * r] = nid(net)

    def rect(k, c, sx, sy, rot, net):
        th = math.radians(rot)
        co, si = math.cos(th), math.sin(th)
        R = math.hypot(sx, sy) / 2
        i0, i1, j0, j1 = window(c[0] - R, c[1] - R, c[0] + R, c[1] + R)
        if i0 >= i1 or j0 >= j1:
            return
        ddx, ddy = X[i0:i1] - c[0], Y[:, j0:j1] - c[1]
        lx = ddx * co - ddy * si
        ly = ddx * si + ddy * co
        sub = ids[i0:i1, j0:j1, k]
        sub[(np.abs(lx) <= sx / 2) & (np.abs(ly) <= sy / 2)] = nid(net)

    # zones first, then pads, tracks, vias on top
    for z in d['zones']:
        if z['rule_area']:
            continue
        for layer, fill in z['filled'].items():
            if layer not in cu:
                continue
            m = np.zeros((nx, ny), dtype=bool)
            for p in fill.get('polys', []):
                xs = [q[0] for q in p['outer']]
                ys = [q[1] for q in p['outer']]
                if max(xs) < xa or min(xs) > xb or max(ys) < ya or min(ys) > yb:
                    continue
                raster_poly(m, p['outer'], p['holes'], xa, ya, dx)
            ids[:, :, cu[layer]][m] = nid(z['net'])
    for f in d['footprints']:
        for p in f['pads']:
            cl = [l for l in p['layers'] if l in cu]
            if not cl:
                continue
            net = p['net'] or ('nc-%s-%s' % (f['ref'], p['num']))
            sx, sy = p['size']
            for l in cl:
                if p['shape'] == 0:
                    disc(cu[l], p['pos'], sx / 2, net)
                elif p['shape'] == 2:
                    th = math.radians(p['rot'])
                    if sx >= sy:
                        h, w, ux, uy = (sx - sy) / 2, sy, math.cos(th), -math.sin(th)
                    else:
                        h, w, ux, uy = (sy - sx) / 2, sx, math.sin(th), math.cos(th)
                    seg(cu[l], (p['pos'][0] - h * ux, p['pos'][1] - h * uy), (p['pos'][0] + h * ux, p['pos'][1] + h * uy), w, net)
                else:
                    rect(cu[l], p['pos'], sx, sy, p['rot'], net)
            if p['drill'][0] > 0 and len(cl) > 1 and p['attr'] == 0:      # plated through hole: barrel
                r = min(p['drill']) / 2
                for k in range(cu['B.Cu'], cu['F.Cu'] + 1):
                    if p['drill'][0] == p['drill'][1]:
                        disc(k, p['pos'], r, net)
                    else:
                        th = math.radians(p['rot'])
                        dxh, dyh = p['drill']
                        if dxh >= dyh:
                            h, ux, uy = (dxh - dyh) / 2, math.cos(th), -math.sin(th)
                        else:
                            h, ux, uy = (dyh - dxh) / 2, math.sin(th), math.cos(th)
                        seg(k, (p['pos'][0] - h * ux, p['pos'][1] - h * uy), (p['pos'][0] + h * ux, p['pos'][1] + h * uy), 2 * r, net)
    for t in d['tracks']:
        if t['layer'] in cu:
            a, b = t['a'], t['b']
            if max(a[0], b[0]) < xa - 1 or min(a[0], b[0]) > xb + 1 or max(a[1], b[1]) < ya - 1 or min(a[1], b[1]) > yb + 1:
                continue
            seg(cu[t['layer']], a, b, t['w'], t['net'])
    for v in d['vias']:
        if not (xa - 1 < v['pos'][0] < xb + 1 and ya - 1 < v['pos'][1] < yb + 1):
            continue
        for l in layers:
            disc(cu[l], v['pos'], v['dia'] / 2, v['net'])
        for k in range(cu['B.Cu'], cu['F.Cu'] + 1):
            disc(k, v['pos'], v['drill'] / 2, v['net'])
    return ids, names, dz, er, cu, (xa, ya, xb, yb)


def solve(ids, names, dz, er, victim, dx, tol=1e-7, maxiter=4000):
    nx, ny, nz = ids.shape
    vid = names.index(victim)
    fixed = ids > 0
    free = ~fixed
    V0 = np.zeros(ids.shape)
    V0[ids == vid] = 1.0
    # conductances (in units of eps0 * mm)
    gz = er * dx * dx / dz                               # between k and k+1
    half = np.zeros(nz)
    half[:-1] += er * dz / 2
    half[1:] += er * dz / 2
    gxy = half                                           # in-plane, per z level

    def lap(V):
        out = np.zeros_like(V)
        d = (V[1:, :, :] - V[:-1, :, :]) * gxy[None, None, :]
        out[1:, :, :] += d
        out[:-1, :, :] -= d
        d = (V[:, 1:, :] - V[:, :-1, :]) * gxy[None, None, :]
        out[:, 1:, :] += d
        out[:, :-1, :] -= d
        d = (V[:, :, 1:] - V[:, :, :-1]) * gz[None, None, :]
        out[:, :, 1:] += d
        out[:, :, :-1] -= d
        return out                                        # = sum g (V - Vnb): positive definite form

    diag = np.zeros(ids.shape)
    diag[1:, :, :] += gxy[None, None, :]
    diag[:-1, :, :] += gxy[None, None, :]
    diag[:, 1:, :] += gxy[None, None, :]
    diag[:, :-1, :] += gxy[None, None, :]
    diag[:, :, 1:] += gz[None, None, :]
    diag[:, :, :-1] += gz[None, None, :]
    n = ids.size
    fm = free.astype(float)

    def mv(x):
        return (lap(x.reshape(ids.shape) * fm) * fm + (1 - fm) * x.reshape(ids.shape)).ravel()

    def pre(x):
        return (x.reshape(ids.shape) / np.where(free, diag, 1.0)).ravel()

    rhs = (-lap(V0) * fm).ravel()
    A = LinearOperator((n, n), matvec=mv, dtype=float)
    M = LinearOperator((n, n), matvec=pre, dtype=float)
    it = [0]

    def cb(_):
        it[0] += 1

    x, info = cg(A, rhs, rtol=tol, maxiter=maxiter, M=M, callback=cb)
    V = x.reshape(ids.shape) * fm + V0
    q = lap(V)                                            # net flux leaving each node = charge
    res = {}
    flat_ids = ids.ravel()
    sums = np.bincount(flat_ids, weights=q.ravel(), minlength=len(names))
    for i, name in enumerate(names):
        if i == 0:
            continue
        res[name] = float(sums[i]) * EPS0 * 1e-3 * 1e12      # pF
    return res, it[0], info


def cache_name(board_key, victim, margin, dx):
    """One file per (board, net, margin, step). The readable part alone is not unique: '+' and the minus sign both
    become '_', so Net-(U708B-+) and Net-(U708B-−) used to share a file. The digest of the exact net name is."""
    safe = ''.join(c if c.isascii() and c.isalnum() else 'p' if c == '+' else 'n' if c in '-−' else '_' for c in victim)
    tag = hashlib.sha1(victim.encode('utf-8')).hexdigest()[:10]
    return '%s__%s__%s__m%g_d%g.json' % (board_key, safe, tag, margin, dx)


def run(board_key, victim, margin=2.0, dx=0.05, region=None, quiet=False):
    cache = os.path.join(OUT, 'field', cache_name(board_key, victim, margin, dx))
    if os.path.exists(cache) and region is None:
        o = json.load(open(cache))
        if o['victim'] != victim or o['board'] != board_key:
            raise SystemExit('cache file %s holds %s / %s, not %s / %s' % (cache, o['board'], o['victim'], board_key, victim))
        return o
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    t0 = time.time()
    ids, names, dz, er, cu, box = build(board_key, victim, margin, dx, region)
    res, its, info = solve(ids, names, dz, er, victim, dx)
    out = {'board': board_key, 'victim': victim, 'box': box, 'shape': list(ids.shape), 'iters': its, 'info': int(info),
           'self_pF': res[victim], 'mutual_pF': {k: -v for k, v in res.items() if k != victim and abs(v) > 2e-5},
           'seconds': round(time.time() - t0, 1)}
    if region is None:
        json.dump(out, open(cache, 'w'), indent=1)
    if not quiet:
        print('%s %s box %s grid %s iters %d info %d %.0fs self %.3f pF' % (board_key, victim, [round(x, 2) for x in box], ids.shape, its, info, out['seconds'], out['self_pF']))
    return out


if __name__ == '__main__':
    o = run(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0, float(sys.argv[4]) if len(sys.argv) > 4 else 0.05)
    for k, v in sorted(o['mutual_pF'].items(), key=lambda kv: -kv[1])[:20]:
        print('   %-30s %.4f pF' % (k, v))
