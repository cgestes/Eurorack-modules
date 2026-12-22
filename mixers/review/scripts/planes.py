"""Ground and supply plane continuity: coverage, islands, largest voids, stitching vias, and what lies under the audio nets.
Run with the venv python (numpy, scipy)."""
import json
import math
import os
import re
import sys

import numpy as np
from scipy import ndimage

import field
from lib import BOARDS, Board, dist

DX = 0.1


def raster_layer(b, layer, box, net=None):
    xa, ya, xb, yb = box
    nx, ny = int(round((xb - xa) / DX)) + 1, int(round((yb - ya) / DX)) + 1
    m = np.zeros((nx, ny), dtype=bool)
    for z in b.zones:
        if z['rule_area'] or layer not in z['filled'] or (net and z['net'] != net):
            continue
        for p in z['filled'][layer].get('polys', []):
            field.raster_poly(m, p['outer'], p['holes'], xa, ya, DX)
    return m


def main():
    for lay, boards in BOARDS.items():
        print('=' * 16, lay)
        for bn, key in boards.items():
            b = Board(key)
            # bare board outline: use the bounding box of pads/tracks of the circuit (rails excluded)
            xs = [t['a'][0] for t in b.tracks] + [t['b'][0] for t in b.tracks]
            ys = [t['a'][1] for t in b.tracks] + [t['b'][1] for t in b.tracks]
            if lay == 'P5':
                box = (100.2, 49.25, 149.93, 159.25)
            else:
                box = (100.6, 49.25, 149.88, 159.25)
            area = (box[2] - box[0]) * (box[3] - box[1])
            print(' %s board %.2f x %.2f mm = %.0f mm2; ground vias %d of %d; ground via density %.1f per cm2' % (
                bn, box[2] - box[0], box[3] - box[1], area, len(b.vias_by_net.get('GND', [])), len(b.vias), len(b.vias_by_net.get('GND', [])) / area * 100))
            for z in b.zones:
                for layer, f in z['filled'].items():
                    m = raster_layer(b, layer, box, z['net'])
                    lab, n = ndimage.label(m)
                    sizes = ndimage.sum(m, lab, range(1, n + 1)) * DX * DX if n else []
                    big = sorted(sizes, reverse=True)[:4]
                    # voids: holes in the copper inside the board that are not this net's copper
                    inv = ~m
                    lab2, n2 = ndimage.label(inv)
                    vs = []
                    if n2:
                        objs = ndimage.find_objects(lab2)
                        for i, sl in enumerate(objs):
                            a = float((lab2[sl] == i + 1).sum()) * DX * DX
                            w, h = (sl[0].stop - sl[0].start) * DX, (sl[1].stop - sl[1].start) * DX
                            touches = sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == m.shape[0] or sl[1].stop == m.shape[1]
                            vs.append((a, w, h, box[0] + sl[0].start * DX, box[1] + sl[1].start * DX, touches))
                    vs.sort(reverse=True)
                    print('   %-7s %-5s fill %5.0f mm2 (%2.0f%% of board); copper islands %d (largest %s mm2); voids %d' % (
                        layer, z['net'], f.get('area_mm2', 0), 100 * f.get('area_mm2', 0) / area, n, [round(x) for x in big], n2))
                    for a, w, h, x, y, touches in vs[:4]:
                        print('        void %6.1f mm2, %5.1f x %5.1f mm at panel (%.1f, %.1f)%s' % (a, w, h, x - 100, y - 40, ' (reaches the board edge)' if touches else ''))


if __name__ == '__main__':
    main()
