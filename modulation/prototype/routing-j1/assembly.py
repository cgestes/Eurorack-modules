"""Stack gauge in mm. KiCad solids for the two PCBs, JST and resistors.
Panel hardware shapes are conservative fit proxies, not purchasing models.
Origin is the top left of the panel rear surface. +Z points towards player.
"""

from pathlib import Path
import math, json
import cadquery as cq

A = cq.Assembly(name="Rastouille-J1")


def body(part):
    return cq.importers.importStep("tmp/" + part + ".step").val()


def put(name, shape, color):
    assert shape.isValid(), name
    A.add(shape, name=name, color=cq.Color(*color))
    return shape


def box(x, y, z, w, h, d):
    return cq.Solid.makeBox(w, h, d, (x - w / 2, -y - h / 2, z))


def cyl(x, y, z, r, h):
    return cq.Solid.makeCylinder(r, h, (x, -y, z))


def ring(x, y, z, r, t, h):
    return cyl(x, y, z, r, h).cut(cyl(x, y, z - 0.1, t, h + 0.2))


def check(a, b):
    v = a.intersect(b).Volume()
    assert v < 1e-5, v


dark = (0.09, 0.09, 0.11)
grey = (0.28, 0.29, 0.29)
white = (0.85, 0.85, 0.82)
metal = (0.69, 0.67, 0.64)
black = (0.045, 0.045, 0.045)
face = put("Face - KiCad substrate", body("Panel"), dark)
board = body("Board")
th = max(board.Solids(), key=lambda s: s.Volume()).BoundingBox().zlen
board = board.translate((1.3, -86, -10 - th))
parts = sorted(board.Solids(), key=lambda s: -s.Volume())
pcb = put("PCB - KiCad substrate", parts[0], (0.08, 0.22, 0.16))
put("Rear SMD - KiCad models", cq.Compound.makeCompound(parts[1:]), white)
assert abs(pcb.BoundingBox().zmax + 10) < 1e-4
check(board, face)
for n, x in enumerate((11.3, 49.3), 5):
    # Unswitched and tall BM types are excluded. Check stock against the seat.
    name = f"CV{n}"
    housing = put(name + " housing estimate", box(x, 101.75, -10, 9, 10.5, 10), black)
    sleeve = put(name + " bushing", ring(x, 101, 0, 3, 1.8, 4.5), metal)
    nut = cq.Workplane("XY", origin=(x, -101, 1.6)).polygon(6, 9).circle(3.05).extrude(1.7)
    put(name + " nut", nut.val(), metal)
    check(face, sleeve)
    check(pcb, cyl(x, 101, -12, 1.49, 3))
    for label, y in [("S", 94.52), ("TN", 97.62), ("T", 105.92)]:
        tab = put(name + " " + label + " clearance gauge", box(x, y, -13.3, 1.65, 0.60, 3.3), metal)
        check(tab, pcb)
x, y = 30.3, 54
# Model the flange behind the panel and include four screw gauges. Confirm
# the actual flange and thread on the ordered sample before cutting anything.
flange = cyl(x, y, -2.5, 25.7, 2.5)
for u in (14.05, 46.55):
    for v in (37.75, 70.25):
        flange = flange.cut(cyl(u, v, -3, 1.25, 4))
        stud = cyl(u, v, -6.4, 1, 8)
        check(face, stud)
        put(f"M2 gauge {u} {v}", stud.fuse(cyl(u, v, 1.6, 1.9, 1.4)), metal)
put("Rear mounting flange estimate", flange, grey)
base = put("Gimbal envelope", box(x, y, -33.5, 40.4, 40.4, 31), dark)
# 49.6 - 40.4 = 9.2 additional on one side. Prefer this lug facing up.
side = put("Side pot envelope", box(x + 24.8, y, -31, 9.2, 18, 24), grey)
upper = put("Top pot envelope", box(x, y - 24.8, -31, 18, 9.2, 24), grey)
for shape in [base, flange, side, upper]:
    check(shape, board)
check(face, cyl(x, y, -1, 20.49, 4))
put(
    "Boot",
    cq.Compound.makeCompound([cyl(x, y, i * 2.15, 19 - 2.55 * i, 2.15) for i in range(5)]),
    black,
)
put("Shaft", cyl(x, y, 10.75, 3.0, 6.25), metal)
put("Grip", cyl(x, y, 17, 17.5, 40), dark)
put("Twist band", ring(x, y, 34, 17.65, 17.5, 10), grey)
put("Momentary cap", cyl(x, y, 57, 7, 4.5), black)
A.export("review/Rastouille-J1-fit.step")
# Read the exchanged assembly rather than assuming STEP translation succeeded.
readback = cq.importers.importStep("review/Rastouille-J1-fit.step").val()
assert readback.isValid()
bb = readback.BoundingBox()
assert all(abs(a - b) < 0.002 for a, b in zip([bb.xlen, bb.ylen, bb.zlen], [60.6, 128.5, 95]))
gaps = dict(
    estimated_side_lug_to_panel_boundary_mm=round(60.6 - side.BoundingBox().xmax, 2),
    estimated_low_lug_to_pcb_gap_if_rotated_mm=86 - 54 - 29.4,
    fixing_to_bore_web_mm=math.hypot(16.25, 16.25) - 20.5 - 1.25,
    nominal_jack_radial_clearance_mm=0.2,
    grip_overhang_at_50_mm_arm_mm=50 * math.sin(math.radians(25)) + 17.5 - 30.3,
)
assert min(gaps.values()) > 0
result = {
    "step_solids": len(readback.Solids()),
    "pcb_to_panel_mm": 10,
    "step_nominal_bounds_mm": [60.6, 128.5, 95],
    "nominal_only": True,
    "wires_and_plug_modelled": False,
    "margins": {k: round(v, 3) for k, v in gaps.items()},
}
Path("review/fit.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)
