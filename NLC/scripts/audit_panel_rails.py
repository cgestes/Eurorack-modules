"""Check exported panel holes against the fixed Eurorack rail grid.

Independent of panel generator coordinates. Run with the panel venv.
Nominal M3 screw fit is a geometry check, not a physical tolerance qualification.
"""
from pathlib import Path
from production_files import job as production_job
import hashlib
import json
import math
import sys
import warnings
from gerbonara import GerberFile, ExcellonFile
from gerbonara import graphic_objects as go
from gerbonara.utils import MM

ROOT = Path(__file__).resolve().parents[1]


def segment_distance(q, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = max(0, min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / length2)) if length2 else 0
    return math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)


def audit(slug, hp, directory=None):
    directory = directory or production_job(slug, 'panel') / 'gerbers'
    edge = GerberFile.open(next(directory.glob('*.gm1')))
    endpoints = []
    for obj in edge.objects:
        assert isinstance(obj, go.Line) and obj.unit == MM
        endpoints.extend(((obj.x1, obj.y1), (obj.x2, obj.y2)))
    left = min(x for x, y in endpoints)
    top = max(y for x, y in endpoints)
    height = top - min(y for x, y in endpoints)
    width = max(x for x, y in endpoints) - left
    assert abs(height - 128.5) < .001
    drill_path = next(directory.glob('*NPTH.drl'))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        drill = ExcellonFile.open(drill_path)
    slots = []
    for obj in drill.objects:
        assert obj.unit == MM
        if isinstance(obj, go.Flash):
            a = b = (obj.x - left, top - obj.y)
        else:
            assert isinstance(obj, go.Line)
            a, b = (obj.x1 - left, top - obj.y1), (obj.x2 - left, top - obj.y2)
        centre = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        row = min((3.0, 125.5), key=lambda y: abs(y - centre[1]))
        if abs(row - centre[1]) > .1:
            continue
        # n = -1 is the first thread, needed on 1 and 2 HP panels.
        candidates = [(7.5 + n * 5.08, row) for n in range(-1, hp) if 7.5 + n * 5.08 < width]
        screw = min(candidates, key=lambda q: segment_distance(q, a, b))
        clearance = obj.aperture.diameter / 2 - 1.5 - segment_distance(screw, a, b)
        slots.append({'slot_centre_mm': [round(v, 3) for v in centre],
                      'rail_grid_screw_centre_mm': [round(v, 3) for v in screw],
                      'nominal_m3_radial_clearance_mm': round(clearance, 3),
                      'fits': clearance >= .1 - 1e-6})
    per_rail = 1 if hp < 8 else 2
    # Require distinct threads on both rails. Two holes on top alone cannot pass.
    seats = {tuple(s['rail_grid_screw_centre_mm']) for s in slots}
    balanced = all(sum(y == row for x, y in seats) == per_rail for row in (3.0, 125.5))
    return {'drill_sha256': hashlib.sha256(drill_path.read_bytes()).hexdigest(),
            'reference': 'https://www.doepfer.de/a100_man/A100FP.gif',
            'screw_diameter_mm': 3.0, 'minimum_nominal_clearance_mm': .1,
            'slots': slots, 'expected_slot_count': 2 * per_rail,
            'passed': len(slots) == 2 * per_rail and balanced and all(s['fits'] for s in slots)}


if __name__ == '__main__':
    modules = json.loads((ROOT / 'collection.json').read_text())['modules']
    result = {m['id']: audit(m['id'], m['width_hp']) for m in modules}
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'validation/design-review/panel-rail-grid.json'
    output.write_text(json.dumps(result, indent=2) + '\n')
    for slug, report in result.items():
        print(slug, 'rail grid:', 'PASS' if report['passed'] else 'FAIL')
    sys.exit(0 if all(r['passed'] for r in result.values()) else 1)
