"""Make 1:1 CAD exchange files. X is right and Y up from the lower left, in mm."""

import math
from pathlib import Path
import tempfile

import ezdxf
from ezdxf import bbox
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Vec

from face import FACE, HEIGHT, WIDTH, REV, parts
from verify import PLATE, check, run

THICKNESS = 1.6
STEM = "BB64-FP-" + REV


def profile_boxes(window, slots):
    def extent(x, y, w, h):
        return (x - w / 2, HEIGHT - y - h / 2, x + w / 2, HEIGHT - y + h / 2)

    a, b, u, v = window.bounds
    yield 0, 0, WIDTH, HEIGHT
    yield a, HEIGHT - v, u, HEIGHT - b
    for x, y in slots:
        yield extent(x, y, 5, 3.25)
    for p in parts.values():
        yield extent(p["x"], p["y"], p["hole"], p["hole"])


def rounded(bounds):
    return tuple(round(v, 5) for v in bounds)


def dxf(path, window, slots, expected):
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    doc.header["$MEASUREMENT"] = 1
    m = doc.modelspace()
    m.add_lwpolyline([(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)], close=True)
    m.add_lwpolyline([(x, HEIGHT - y) for x, y in list(window.exterior.coords)[:-1]], close=True)
    for x, y in slots:
        l, r = x - 0.875, x + 0.875
        lo, hi = HEIGHT - y - 1.625, HEIGHT - y + 1.625
        m.add_lwpolyline([(l, lo, 0), (r, lo, 1), (r, hi, 0), (l, hi, 1)], format="xyb", close=True)
    for c in parts.values():
        m.add_circle((c["x"], HEIGHT - c["y"]), c["hole"] / 2)
    doc.saveas(path)
    saved = ezdxf.readfile(path)
    assert saved.units == ezdxf.units.MM and not saved.audit().has_errors
    boxes = []
    for e in saved.modelspace():
        assert e.dxftype() == "CIRCLE" or (e.dxftype() == "LWPOLYLINE" and e.closed)
        b = bbox.extents([e])
        boxes.append(rounded([b.extmin.x, b.extmin.y, b.extmax.x, b.extmax.y]))
    assert sorted(boxes) == expected


def pieces(s, kind):
    it = TopExp_Explorer(s, kind)
    while it.More():
        yield it.Current()
        it.Next()


def bounds(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    v = b.Get()
    return rounded((v.Xmin, v.Ymin, v.Zmin, v.Xmax, v.Ymax, v.Zmax))


def load_step(path, expected):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    (solid,) = pieces(reader.OneShape(), TopAbs_SOLID)
    assert BRepCheck_Analyzer(solid).IsValid()
    a, b, z, u, v, h = bounds(solid)
    assert (a, b, z, u, v) == (0, 0, 0, WIDTH, HEIGHT)
    (base,) = (f for f in pieces(solid, TopAbs_FACE) if bounds(f)[-1] == 0)
    boxes = []
    for wire in pieces(base, TopAbs_WIRE):
        x, y, _, xx, yy, _ = bounds(wire)
        boxes.append((x, y, xx, yy))
    assert sorted(boxes) == expected
    return base, solid, h


def step(path, expected, area):
    with tempfile.TemporaryDirectory() as d:
        raw = Path(d) / "raw.step"
        run(
            "pcb", "export", "step", "--board-only", "--user-origin", "50x178.5mm", "-o", raw, PLATE
        )
        base, _, _ = load_step(raw, expected)
    # KiCad exports just the 1.51 mm dielectric on this stackup. Use the finished
    # thickness for the fit solid, retaining all circles, slots and the LCD outline.
    model = BRepPrimAPI_MakePrism(base, gp_Vec(0, 0, THICKNESS)).Shape()
    writer = STEPControl_Writer()
    assert writer.Transfer(model, STEPControl_AsIs) == IFSelect_RetDone
    assert writer.Write(str(path)) == IFSelect_RetDone
    path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))
    _, saved, height = load_step(path, expected)
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(saved, props)
    assert height == THICKNESS and abs(props.Mass() - area * height) < 0.01


if __name__ == "__main__":
    window, slots, _ = check()
    expected = sorted(map(rounded, profile_boxes(window, slots)))
    area = WIDTH * HEIGHT - window.area - len(slots) * (math.pi * 1.625**2 + 1.75 * 3.25)
    area -= sum(math.pi * (p["hole"] / 2) ** 2 for p in parts.values())
    dxf(FACE / (STEM + ".dxf"), window, slots, expected)
    step(FACE / (STEM + ".step"), expected, area)
    print(
        f"STEP and DXF verified, one {WIDTH} x {HEIGHT} x {THICKNESS} mm plate with {len(expected) - 1} openings."
    )
