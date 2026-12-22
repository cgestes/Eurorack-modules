"""Checks of the solver itself: a plate over a plane against the parallel-plate formula, a coupled pair at three mesh
steps, and the worst nets of both layouts again with a finer mesh (0.035 mm) and a wider margin (4 mm)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field

OUT = field.OUT


def synth(name, pads, tracks):
    d = {'file': name, 'layers': {'F.Cu': 0, 'In1.Cu': 4, 'In2.Cu': 6, 'B.Cu': 2}, 'footprints': [{'ref': 'X', 'pads': pads}], 'tracks': tracks, 'vias': [],
         'zones': [{'net': 'GND', 'rule_area': False, 'filled': {'In1.Cu': {'polys': [{'outer': [[0, 0], [60, 0], [60, 60], [0, 60]], 'holes': []}]}}}]}
    json.dump(d, open(os.path.join(OUT, 'dump', name + '.json'), 'w'))


def pad(net, x, y, sx, sy):
    return {'num': net, 'net': net, 'pos': [x, y], 'size': [sx, sy], 'shape': 1, 'attr': 1, 'drill': [0, 0], 'rot': 0, 'layers': ['F.Cu']}


def main():
    # 1. plate 10 x 10 mm on F.Cu over the In1 plane (0.2104 mm of FR-4, er 4.4)
    synth('test-plate', [pad('A', 30, 30, 10, 10)], [])
    for dx in (0.1, 0.05):
        o = field.run('test-plate', 'A', 3.0, dx, region=(22, 22, 38, 38), quiet=True)
        ideal = 8.854e-12 * 4.4 * 1e-4 / 0.2104e-3 * 1e12
        print('plate 10x10 mm over ground, step %.3f: to ground %.3f pF, total %.3f pF; parallel-plate formula without fringe %.3f pF (ratio %.3f)' % (dx, o['mutual_pF']['GND'], o['self_pF'], ideal, o['mutual_pF']['GND'] / ideal))
    # 2. two parallel tracks 0.2 mm wide, 0.2 mm apart, 10 mm long, on F.Cu over the plane
    synth('test-pair', [], [{'net': 'A', 'layer': 'F.Cu', 'w': 0.2, 'a': [25, 30], 'b': [35, 30], 'len': 10}, {'net': 'B', 'layer': 'F.Cu', 'w': 0.2, 'a': [25, 30.4], 'b': [35, 30.4], 'len': 10}])
    for dx in (0.1, 0.05, 0.035, 0.025):
        o = field.run('test-pair', 'A', 2.0, dx, region=(23, 28, 37, 32.4), quiet=True)
        print('pair of 0.2 mm tracks, 0.2 mm gap, 10 mm, step %.3f: mutual %.4f pF, to ground %.4f pF' % (dx, o['mutual_pF']['B'], o['mutual_pF']['GND']))
    # 3. the headline nets again, finer mesh and wider margin
    cases = [('p5-engine', 'Net-(U706A-IN)', 'POST3R'), ('p5-engine', 'Net-(U706D-IN)', '+12A'), ('p5-engine', 'Net-(U301B-−)', '+5C'), ('p5-engine', 'Net-(U708D-+)', 'BUS_L'),
             ('p5-engine', 'Net-(U202C-+)', '+5C'), ('p5-engine', 'Net-(U201C-−)', '+5C'),
             ('cl-main', 'Net-(U701C-IN)', '-12A'), ('cl-main', 'Net-(U704D-IN)', '/Channel_3/N_L'), ('cl-main', 'Net-(U301B-−)', '+12A'), ('cl-main', 'Net-(U708B-+)', '+12A'),
             ('cl-main', 'Net-(U502D-+)', '+5C'), ('cl-main', 'Net-(U201A-−)', '+12A'), ('cl-main', 'Net-(U202C-+)', '+12A')]
    for b, v, a in cases:
        base = field.run(b, v, 2.0, 0.05, quiet=True)
        row = ['%-10s %-16s <- %-16s base (2 mm, 0.05) %.5f pF' % (b, v, a, base['mutual_pF'].get(a, 0))]
        for margin, dx in ((2.0, 0.035), (4.0, 0.05)):
            try:
                o = field.run(b, v, margin, dx, quiet=True)
                c0, c1 = base['mutual_pF'].get(a, 0), o['mutual_pF'].get(a, 0)
                row.append('margin %g step %g: %.5f pF (%+.1f dB)' % (margin, dx, c1, 20 * math.log10(c1 / c0) if c0 > 0 and c1 > 0 else float('nan')))
            except MemoryError:
                row.append('margin %g step %g: out of memory' % (margin, dx))
        print(' | '.join(row), flush=True)


if __name__ == '__main__':
    main()
