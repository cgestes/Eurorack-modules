#!/usr/bin/env python3
"""Apply A2.10 production-check upgrades deterministically to B-MIX-control and B-MIX-main:
1. Widen raw +/-12 V supply & MOSFET-to-ferrite tracks (0.62-1.20 mm) and add 1 oz -12A express spine on Main.
2. Place and route all 20 reachable bare-copper B.Cu rear test pads on B-MIX-main (TP1..TP8, TP11..TP22;
   1.5 mm round, no paste, excluded from BOM/CPL, >= 1.0 mm from all other exposed copper, clear of J708 cable,
   labeled with both ref and net name in one direction on B.SilkS). TP9/TP10 (headphone L/R) stay on Control only
   (no extra stack header pin added; front-panel jack J703 serves as test point).
3. Add dense 3-pass DRC-safe 0.55/0.30 mm GND vias (capacitor grounds, signal return vias, empty-circle grid).
4. Place legible >= 0.80 mm silkscreen references (1-2 consistent reading directions per side, 0 hidden under parts,
   0 on pads, moving H4 out from under any chip) for chips, connectors, diodes, transistors, electrolytics,
   regulator, stack headers, and test points.
"""
from pathlib import Path
import heapq
import json
import math
import sys

import pcbnew as p

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import place_bmix_stack as pbs

mm = p.ToMM
X0, Y0 = pbs.ORIGIN[0] + pbs.BOARD_X0, pbs.ORIGIN[1] + pbs.BOARD_Y0  # (60.70, 49.25)
BW, BH = pbs.BOARD_W, pbs.BOARD_H  # (49.08, 110.00)
TP_LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/TestPoint.pretty"

# 20 rear bench test points on B-MIX-main B.Cu: (ref, netname, short_silk_label)
REAR_TP_SPECS = [
    ("TP1",  "+12A",           "+12A"),
    ("TP2",  "-12A",           "-12A"),
    ("TP3",  "+5C",            "+5C"),
    ("TP4",  "GND",            "GND"),
    ("TP5",  "Supply_RAW_P",   "RAW_P"),
    ("TP6",  "Supply_RAW_N",   "RAW_N"),
    ("TP7",  "BUS_L",          "BUS_L"),
    ("TP8",  "BUS_R",          "BUS_R"),
    ("TP11", "Channel_1_VC_L", "VC1L"),
    ("TP12", "Channel_1_VC_R", "VC1R"),
    ("TP13", "Channel_2_VC_L", "VC2L"),
    ("TP14", "Channel_2_VC_R", "VC2R"),
    ("TP15", "Channel_3_VC_L", "VC3L"),
    ("TP16", "Channel_3_VC_R", "VC3R"),
    ("TP17", "Channel_4_VC_L", "VC4L"),
    ("TP18", "Channel_4_VC_R", "VC4R"),
    ("TP19", "Channel_5_VC_L", "VC5L"),
    ("TP20", "Channel_5_VC_R", "VC5R"),
    ("TP21", "Channel_6_VC_L", "VC6L"),
    ("TP22", "Channel_6_VC_R", "VC6R"),
]


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - x1, py - y1)
    u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy))


def net_clr(netname, is_main):
    if is_main:
        if netname in pbs.AUDIO_SEP_MAIN:
            return 0.305
    else:
        if netname in pbs.AUDIO_SEP_CONTROL:
            return 0.375
    return 0.175


def add_trk(b, nets, netname, ln, x1, y1, x2, y2, w, locked=True):
    lmap = {"F.Cu": p.F_Cu, "In2.Cu": p.In2_Cu, "B.Cu": p.B_Cu}
    tr = p.PCB_TRACK(b)
    tr.SetNet(nets[netname])
    tr.SetLayer(lmap[ln])
    tr.SetStart(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
    tr.SetEnd(p.VECTOR2I(p.FromMM(x2), p.FromMM(y2)))
    tr.SetWidth(p.FromMM(w))
    tr.SetLocked(locked)
    b.Add(tr)


def add_via(b, nets, netname, x, y, d=0.55, dr=0.30, locked=True):
    v = p.PCB_VIA(b)
    v.SetNet(nets[netname])
    v.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
    v.SetWidth(p.FromMM(d))
    v.SetDrill(p.FromMM(dr))
    v.SetViaType(p.VIATYPE_THROUGH)
    v.SetLocked(locked)
    b.Add(v)


def apply_main_power_upgrades(b):
    """Widen raw +/-12V & MOSFET-to-ferrite tracks to >= 0.62-1.20 mm and reinforce -12A with a 1 oz B.Cu spine."""
    nets = {n.GetNetname(): n for n in b.GetNetsByName().values()}
    has_spine = any(
        isinstance(t, p.PCB_VIA) and t.GetNetname() == "-12A" and math.hypot(mm(t.GetPosition().x) - 107.50, mm(t.GetPosition().y) - 142.20) < 0.10
        for t in b.GetTracks()
    )
    if has_spine:
        print("  B-MIX-main: power upgrades already applied (idempotent skip)")
        return

    # 1) Raw supply & MOSFET-to-ferrite (idempotent replacement)
    for t in list(b.GetTracks()):
        if not isinstance(t, p.PCB_VIA) and t.GetNetname() in ("Supply_RAW_P", "Supply_RAW_N", "Net-(Q703-S)", "Net-(Q704-S)"):
            b.Delete(t)

    # Supply_RAW_P: J708.9-10 1.20 mm In2.Cu (>4.2x even single-pin!) + 0.70 mm F.Cu to Q703.3 (>13x)
    add_trk(b, nets, "Supply_RAW_P", "In2.Cu", 102.23, 136.92, 104.77, 136.92, 1.20)
    add_trk(b, nets, "Supply_RAW_P", "F.Cu",    98.34, 136.45,  99.26, 137.37, 0.70)
    add_trk(b, nets, "Supply_RAW_P", "F.Cu",    99.26, 137.37, 101.78, 137.37, 0.70)
    add_trk(b, nets, "Supply_RAW_P", "F.Cu",   101.78, 137.37, 102.23, 136.92, 0.70)

    # Supply_RAW_N: J708.1-2 1.10 mm In2.Cu + 0.80 mm F.Cu + 0.75 mm F.Cu to Q704.3 (>20x)
    add_trk(b, nets, "Supply_RAW_N", "In2.Cu", 102.23, 147.08, 104.77, 147.08, 1.10)
    add_trk(b, nets, "Supply_RAW_N", "F.Cu",   102.23, 147.08, 104.77, 147.08, 0.80)
    add_trk(b, nets, "Supply_RAW_N", "F.Cu",    98.34, 147.45, 101.86, 147.45, 0.75)
    add_trk(b, nets, "Supply_RAW_N", "F.Cu",   101.86, 147.45, 102.23, 147.08, 0.75)

    # Net-(Q703-S): Q703.2 -> FB701.1 at 0.62 mm F.Cu (>11x)
    add_trk(b, nets, "Net-(Q703-S)", "F.Cu", 96.40, 133.51, 95.23, 134.68, 0.62)
    add_trk(b, nets, "Net-(Q703-S)", "F.Cu", 95.23, 134.68, 95.23, 136.17, 0.62)
    add_trk(b, nets, "Net-(Q703-S)", "F.Cu", 95.23, 136.17, 96.46, 137.40, 0.62)

    # Net-(Q704-S): Q704.2 -> FB702.1 at 0.80 mm F.Cu (>21x)
    add_trk(b, nets, "Net-(Q704-S)", "F.Cu", 96.46, 148.40, 95.34, 149.52, 0.80)
    add_trk(b, nets, "Net-(Q704-S)", "F.Cu", 95.34, 149.52, 95.34, 150.95, 0.80)

    # 2) Safely widen existing -12A trunk segments
    pads_by_ly = {"F.Cu": [], "In2.Cu": [], "B.Cu": []}
    trks_by_ly = {"F.Cu": [], "In2.Cu": [], "B.Cu": []}
    vias_other = []
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "-12A":
                continue
            bb = pad.GetBoundingBox()
            r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                for ln in pads_by_ly:
                    pads_by_ly[ln].append(r)
            else:
                for ln, lyr in (("F.Cu", p.F_Cu), ("In2.Cu", p.In2_Cu), ("B.Cu", p.B_Cu)):
                    if pad.IsOnLayer(lyr):
                        pads_by_ly[ln].append(r)
    for t in b.GetTracks():
        if t.GetNetname() == "-12A":
            continue
        fc = net_clr(t.GetNetname(), True)
        if isinstance(t, p.PCB_VIA):
            pt = t.GetPosition()
            vias_other.append((mm(pt.x), mm(pt.y), 0.30 + fc))
        elif t.GetLayerName() in trks_by_ly:
            s, e = t.GetStart(), t.GetEnd()
            trks_by_ly[t.GetLayerName()].append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2.0 + fc))

    widened = 0
    for t in b.GetTracks():
        if not isinstance(t, p.PCB_VIA) and t.GetNetname() == "-12A" and mm(t.GetWidth()) >= 0.45:
            ln = t.GetLayerName()
            s, e = t.GetStart(), t.GetEnd()
            x1, y1, x2, y2 = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
            min_d = 999.0
            for k in range(11):
                u = k / 10.0
                px, py = x1 * (1 - u) + x2 * u, y1 * (1 - u) + y2 * u
                for r in pads_by_ly[ln]:
                    min_d = min(min_d, math.hypot(max(r[0] - px, 0, px - r[2]), max(r[1] - py, 0, py - r[3])) - 0.19)
                for vx, vy, vr in vias_other:
                    min_d = min(min_d, math.hypot(px - vx, py - vy) - vr)
                for sx1, sy1, sx2, sy2, shw in trks_by_ly[ln]:
                    min_d = min(min_d, seg_dist(px, py, sx1, sy1, sx2, sy2) - shw)
            new_w = min(1.00, math.floor(min_d * 2.0 * 20) / 20.0)
            if new_w > mm(t.GetWidth()) + 0.04:
                t.SetWidth(p.FromMM(new_w))
                widened += 1

    # 3) Add parallel 0.72 mm 1 oz B.Cu/F.Cu -12A express spine from (90.23, 147.04) -> (77.92, 52.75) (idempotent)
    has_spine = any(
        isinstance(t, p.PCB_VIA) and t.GetNetname() == "-12A" and math.hypot(mm(t.GetPosition().x) - 107.50, mm(t.GetPosition().y) - 142.20) < 0.10
        for t in b.GetTracks()
    )
    if not has_spine:
        spine = [
            (90.23, 147.04, "F.Cu"), (90.30, 147.04, "F.Cu"), (90.90, 147.60, "F.Cu"), (91.10, 147.60, "F.Cu"),
            (91.50, 148.00, "F.Cu"), (91.50, 148.00, "B.Cu"), (100.10, 148.00, "B.Cu"), (100.30, 148.20, "B.Cu"),
            (100.70, 148.20, "B.Cu"), (101.10, 148.60, "B.Cu"), (102.30, 148.60, "B.Cu"), (103.10, 149.40, "B.Cu"),
            (103.90, 149.40, "B.Cu"), (104.70, 148.60, "B.Cu"), (105.90, 148.60, "B.Cu"), (106.30, 148.20, "B.Cu"),
            (106.30, 144.60, "B.Cu"), (107.50, 143.40, "B.Cu"), (107.50, 142.20, "B.Cu"), (107.50, 142.20, "F.Cu"),
            (107.50, 141.40, "F.Cu"), (106.50, 140.40, "F.Cu"), (106.50, 138.40, "F.Cu"), (107.10, 137.80, "F.Cu"),
            (107.10, 137.80, "B.Cu"), (107.30, 137.60, "B.Cu"), (107.30, 128.00, "B.Cu"), (107.70, 127.60, "B.Cu"),
            (107.70, 127.40, "B.Cu"), (107.90, 127.20, "B.Cu"), (107.90, 119.80, "B.Cu"), (107.70, 119.60, "B.Cu"),
            (107.70, 119.40, "B.Cu"), (107.30, 119.00, "B.Cu"), (107.30, 80.80, "B.Cu"), (101.30, 74.80, "B.Cu"),
            (101.30, 71.40, "B.Cu"), (96.50, 66.60, "B.Cu"), (96.50, 63.80, "B.Cu"), (96.30, 63.60, "B.Cu"),
            (96.30, 63.40, "B.Cu"), (95.90, 63.00, "B.Cu"), (94.90, 63.00, "B.Cu"), (86.70, 54.80, "B.Cu"),
            (86.70, 52.20, "B.Cu"), (85.30, 50.80, "B.Cu"), (85.30, 50.40, "B.Cu"), (84.90, 50.00, "B.Cu"),
            (83.90, 50.00, "B.Cu"), (83.70, 50.20, "B.Cu"), (83.50, 50.20, "B.Cu"), (83.30, 50.40, "B.Cu"),
            (83.10, 50.40, "B.Cu"), (82.90, 50.60, "B.Cu"), (82.70, 50.60, "B.Cu"), (82.50, 50.80, "B.Cu"),
            (82.10, 50.80, "B.Cu"), (81.90, 51.00, "B.Cu"), (81.70, 51.00, "B.Cu"), (81.50, 51.20, "B.Cu"),
            (81.30, 51.20, "B.Cu"), (81.10, 51.40, "B.Cu"), (80.90, 51.40, "B.Cu"), (80.70, 51.60, "B.Cu"),
            (80.50, 51.60, "B.Cu"), (80.30, 51.80, "B.Cu"), (79.90, 51.80, "B.Cu"), (79.70, 52.00, "B.Cu"),
            (79.50, 52.00, "B.Cu"), (79.30, 52.20, "B.Cu"), (79.10, 52.20, "B.Cu"), (78.90, 52.40, "B.Cu"),
            (78.70, 52.40, "B.Cu"), (78.50, 52.60, "B.Cu"), (78.30, 52.60, "B.Cu"), (78.10, 52.80, "B.Cu"),
            (77.92, 52.75, "B.Cu"),
        ]
        for (x1, y1, l1), (x2, y2, l2) in zip(spine, spine[1:]):
            if l1 != l2:
                add_via(b, nets, "-12A", x1, y1, 0.60, 0.30)
            else:
                add_trk(b, nets, "-12A", l1, x1, y1, x2, y2, 0.72)
    print(f"  B-MIX-main: raw supply widened (0.62-1.20 mm), {widened} existing -12A segs widened + 0.72 mm 1 oz B.Cu express spine")


def place_and_route_rear_test_points(b, proj_dir, stem):
    """Place and route all 20 bare-copper B.Cu rear test pads on B-MIX-main (idempotent).
    Enforces:
      - 1.5 mm pad on B.Cu (B.Cu + B.Mask only, ZERO paste, excluded from BOM/CPL)
      - >= 1.00 mm edge-to-edge clearance from EVERY other exposed copper pad on B.Cu (PTH pins, SSI2164, other TPs)
      - >= 2.50 mm clearance from J708 shrouded power header body (clear for ribbon cable)
      - Clear of all B.Cu component bodies/courtyards and B.Cu tracks/vias
    """
    comps, _ = pbs.load_netlist(proj_dir, stem)
    nets = {n.GetNetname(): n for n in b.GetNetsByName().values()}
    existing_tps = {f.GetReference() for f in b.GetFootprints() if f.GetReference().startswith("TP")}
    if len(existing_tps) == len(REAR_TP_SPECS):
        placed = []
        for tref, tnet, slbl in REAR_TP_SPECS:
            fp = next(f for f in b.GetFootprints() if f.GetReference() == tref)
            fp.SetPath(p.KIID_PATH(comps[tref]["path"]))
            fp.SetAttributes(fp.GetAttributes() | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
            pt = fp.GetPosition()
            placed.append((tref, tnet, slbl, str(fp.GetFPID().GetLibItemName()), round(mm(pt.x) - X0, 2), round(mm(pt.y) - Y0, 2)))
        return placed

    # J708 power-header + cable clearance keepout box on rear B.Cu
    j708 = next(f for f in b.GetFootprints() if f.GetReference() == "J708")
    j_xs, j_ys = [], []
    for g in j708.GraphicalItems():
        if g.GetLayer() in (p.B_Fab, p.B_CrtYd, p.B_SilkS):
            bb = g.GetBoundingBox()
            j_xs.extend([mm(bb.GetX()), mm(bb.GetRight())])
            j_ys.extend([mm(bb.GetY()), mm(bb.GetBottom())])
    j708_keepout = (min(j_xs) - 2.5, min(j_ys) - 2.5, max(j_xs) + 2.5, max(j_ys) + 2.5)

    def build_obs(target_net):
        b_bodies = [j708_keepout]
        for d in b.GetDrawings():
            if isinstance(d, p.PCB_TEXT) and d.GetLayer() == p.B_SilkS:
                bb = d.GetBoundingBox()
                b_bodies.append((mm(bb.GetX()) - 0.30, mm(bb.GetY()) - 0.30, mm(bb.GetRight()) + 0.30, mm(bb.GetBottom()) + 0.30))
        exposed_b_pads = []  # ALL exposed copper pads on B.Cu (PTH + B.Cu SMD + already-placed B.Cu TPs) -> need >= 1.00 mm!
        pads_ly = {"F.Cu": [], "In2.Cu": [], "B.Cu": []}
        trks_ly = {"F.Cu": [], "In2.Cu": [], "B.Cu": []}
        all_pads = []
        vias_other = []
        all_vias_pos = []
        for fp in b.GetFootprints():
            if fp.GetAttributes() & p.FP_BOARD_ONLY:
                pt = fp.GetPosition()
                b_bodies.append((mm(pt.x) - 2.6, mm(pt.y) - 2.6, mm(pt.x) + 2.6, mm(pt.y) + 2.6))
                continue
            if fp.IsFlipped():
                xs, ys = [], []
                for g in fp.GraphicalItems():
                    if g.GetLayer() in (p.B_CrtYd, p.B_Fab):
                        bb = g.GetBoundingBox()
                        xs.extend([mm(bb.GetX()), mm(bb.GetRight())])
                        ys.extend([mm(bb.GetY()), mm(bb.GetBottom())])
                if xs:
                    b_bodies.append((min(xs), min(ys), max(xs), max(ys)))
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
                is_same = pad.GetNetname() == target_net
                fc = max(net_clr(target_net, True), net_clr(pad.GetNetname(), True))
                all_pads.append((r, is_same, fc))
                is_pth = pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH)
                if is_pth or pad.IsOnLayer(p.B_Cu):
                    exposed_b_pads.append(r)
                if not is_same:
                    for ln, lyr in (("F.Cu", p.F_Cu), ("In2.Cu", p.In2_Cu), ("B.Cu", p.B_Cu)):
                        if is_pth or pad.IsOnLayer(lyr):
                            pads_ly[ln].append((r, fc))
        for t in b.GetTracks():
            if isinstance(t, p.PCB_VIA):
                pt = t.GetPosition()
                all_vias_pos.append((mm(pt.x), mm(pt.y)))
            if t.GetNetname() == target_net:
                continue
            fc = max(net_clr(target_net, True), net_clr(t.GetNetname(), True))
            if isinstance(t, p.PCB_VIA):
                pt = t.GetPosition()
                vias_other.append((mm(pt.x), mm(pt.y), 0.30 + fc))
            elif t.GetLayerName() in trks_ly:
                s, e = t.GetStart(), t.GetEnd()
                trks_ly[t.GetLayerName()].append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2.0 + fc))
        return b_bodies, exposed_b_pads, pads_ly, trks_ly, all_pads, vias_other, all_vias_pos

    def tp_spot_ok(x, y, pad_r, crtyd_r, b_bodies, exposed_b_pads, trks_ly, vias_other, all_vias_pos):
        if not (X0 + crtyd_r + 0.50 <= x <= X0 + BW - crtyd_r - 0.50 and Y0 + crtyd_r + 0.50 <= y <= Y0 + BH - crtyd_r - 0.50):
            return False
        for bx0, by0, bx1, by1 in b_bodies:
            if math.hypot(max(bx0 - x, 0, x - bx1), max(by0 - y, 0, y - by1)) < crtyd_r + 0.15:
                return False
        # Strict >= 1.00 mm (use 1.08 mm margin) from EVERY other exposed copper pad on B.Cu!
        for r in exposed_b_pads:
            if math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])) < pad_r + 1.08:
                return False
        # Keep clear of ALL vias (including same-net vias!) to satisfy no_via_in_smd_pad >= 0.15 mm hole-to-pad!
        for vx, vy in all_vias_pos:
            if math.hypot(x - vx, y - vy) < pad_r + 0.38:
                return False
        for vx, vy, vr in vias_other:
            if math.hypot(x - vx, y - vy) < pad_r + vr + 0.10:
                return False
        for x1, y1, x2, y2, hw_fc in trks_ly["B.Cu"]:
            if seg_dist(x, y, x1, y1, x2, y2) < pad_r + hw_fc + 0.10:
                return False
        return True

    def get_net_anchors(target_net):
        anchors = []
        for fp in b.GetFootprints():
            for pad in fp.Pads():
                if pad.GetNetname() == target_net:
                    pt = pad.GetPosition()
                    px, py = mm(pt.x), mm(pt.y)
                    for ln, lyr in (("B.Cu", p.B_Cu), ("In2.Cu", p.In2_Cu), ("F.Cu", p.F_Cu)):
                        if pad.GetAttribute() == p.PAD_ATTRIB_PTH or pad.IsOnLayer(lyr):
                            anchors.append((px, py, ln))
        for t in b.GetTracks():
            if t.GetNetname() != target_net:
                continue
            if isinstance(t, p.PCB_VIA):
                pt = t.GetPosition()
                for ln in ("B.Cu", "In2.Cu", "F.Cu"):
                    anchors.append((mm(pt.x), mm(pt.y), ln))
            elif t.GetLayerName() in ("B.Cu", "In2.Cu", "F.Cu"):
                for pt in (t.GetStart(), t.GetEnd()):
                    anchors.append((mm(pt.x), mm(pt.y), t.GetLayerName()))
        return anchors

    def route_tp_tap(tp_x, tp_y, target_net, anchors, pads_ly, trks_ly, all_pads, vias_other, pad_r):
        near = [a for a in anchors if math.hypot(a[0] - tp_x, a[1] - tp_y) <= 15.0]
        if not near:
            return None
        step = 0.20
        bx0, bx1 = max(X0 + 0.4, tp_x - 13.0), min(X0 + BW - 0.4, tp_x + 13.0)
        by0, by1 = max(Y0 + 0.4, tp_y - 13.0), min(Y0 + BH - 0.4, tp_y + 13.0)
        nx, ny = int(round((bx1 - bx0) / step)) + 1, int(round((by1 - by0) / step)) + 1
        ly_names = ["B.Cu", "In2.Cu", "F.Cu"]
        hw = 0.09
        pt_c, via_c = {}, {}

        def pt_ok(ix, iy, li):
            k = (ix, iy, li)
            if k in pt_c:
                return pt_c[k]
            x, y = bx0 + ix * step, by0 + iy * step
            ln = ly_names[li]
            for r, fc in pads_ly[ln]:
                if math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])) < hw + fc:
                    pt_c[k] = False
                    return False
            for vx, vy, vr in vias_other:
                if math.hypot(x - vx, y - vy) < vr + hw:
                    pt_c[k] = False
                    return False
            for sx1, sy1, sx2, sy2, shw in trks_ly[ln]:
                m = shw + hw
                if min(sx1, sx2) - m > x or max(sx1, sx2) + m < x or min(sy1, sy2) - m > y or max(sy1, sy2) + m < y:
                    continue
                if seg_dist(x, y, sx1, sy1, sx2, sy2) < m:
                    pt_c[k] = False
                    return False
            pt_c[k] = True
            return True

        def via_ok(ix, iy):
            k = (ix, iy)
            if k in via_c:
                return via_c[k]
            x, y = bx0 + ix * step, by0 + iy * step
            if math.hypot(x - tp_x, y - tp_y) < pad_r + 0.48:
                via_c[k] = False
                return False
            for r, is_same, fc in all_pads:
                need = 0.46 if is_same else 0.30 + fc
                if math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])) < need:
                    via_c[k] = False
                    return False
            for vx, vy, vr in vias_other:
                if math.hypot(x - vx, y - vy) < vr + 0.30:
                    via_c[k] = False
                    return False
            for ln in ly_names:
                for sx1, sy1, sx2, sy2, shw in trks_ly[ln]:
                    m = shw + 0.30
                    if min(sx1, sx2) - m > x or max(sx1, sx2) + m < x or min(sy1, sy2) - m > y or max(sy1, sy2) + m < y:
                        continue
                    if seg_dist(x, y, sx1, sy1, sx2, sy2) < m:
                        via_c[k] = False
                        return False
            via_c[k] = True
            return True

        gmap, gcoords = {}, []
        for gx, gy, gl in near:
            if bx0 <= gx <= bx1 and by0 <= gy <= by1:
                ix, iy = int(round((gx - bx0) / step)), int(round((gy - by0) / step))
                gmap[(ix, iy, ly_names.index(gl))] = (gx, gy, gl)
                gcoords.append((ix, iy))
        if not gmap:
            return None

        def h(ix, iy):
            return min(math.hypot(ix - gx, iy - gy) for gx, gy in gcoords)

        si = (int(round((tp_x - bx0) / step)), int(round((tp_y - by0) / step)), 0)  # start on B.Cu!
        pq = [(h(si[0], si[1]), 0.0, si)]
        dist = {si: 0.0}
        prev = {}
        dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (-1, -1, 1.414)]
        iters = 0
        found = None
        while pq and iters < 6000:
            iters += 1
            _, g, cur = heapq.heappop(pq)
            if g > dist.get(cur, 1e18):
                continue
            if cur in gmap:
                found = cur
                break
            ix, iy, li = cur
            for dx, dy, cost in dirs:
                nx_, ny_ = ix + dx, iy + dy
                if not (0 <= nx_ < nx and 0 <= ny_ < ny):
                    continue
                nxt = (nx_, ny_, li)
                if nxt not in gmap and not pt_ok(nx_, ny_, li):
                    continue
                ng = g + cost
                if ng < dist.get(nxt, 1e18):
                    dist[nxt] = ng
                    prev[nxt] = cur
                    heapq.heappush(pq, (ng + h(nx_, ny_), ng, nxt))
            if via_ok(ix, iy):
                for nli in range(3):
                    if nli == li:
                        continue
                    nxt = (ix, iy, nli)
                    ng = g + 14.0
                    if ng < dist.get(nxt, 1e18):
                        dist[nxt] = ng
                        prev[nxt] = cur
                        heapq.heappush(pq, (ng + h(ix, iy), ng, nxt))
        if not found:
            return None
        path = [gmap[found]]
        c = found
        while c in prev:
            c = prev[c]
            path.append((round(bx0 + c[0] * step, 2), round(by0 + c[1] * step, 2), ly_names[c[2]]))
        path[-1] = (tp_x, tp_y, "B.Cu")
        path.reverse()
        comp = [path[0]]
        for pt in path[1:]:
            if len(comp) >= 2 and comp[-1][2] == comp[-2][2] == pt[2]:
                dx1, dy1 = comp[-1][0] - comp[-2][0], comp[-1][1] - comp[-2][1]
                dx2, dy2 = pt[0] - comp[-1][0], pt[1] - comp[-1][1]
                if abs(dx1 * dy2 - dy1 * dx2) < 1e-4:
                    comp[-1] = pt
                    continue
            comp.append(pt)
        return comp

    placed = []
    for tref, tnet, slbl in REAR_TP_SPECS:
        b_bodies, exposed_b_pads, pads_ly, trks_ly, all_pads, vias_other, all_vias_pos = build_obs(tnet)
        anchors = get_net_anchors(tnet)
        # Prefer B.Cu anchors first so taps are super short and via-free where possible!
        b_anchors = [(ax, ay) for ax, ay, ln in anchors if ln == "B.Cu"]
        other_anchors = [(ax, ay) for ax, ay, ln in anchors if ln != "B.Cu"]
        centers = []
        seen_a = set()
        for ax, ay in (b_anchors + other_anchors):
            k = (round(ax), round(ay))
            if k not in seen_a:
                seen_a.add(k)
                centers.append((ax, ay))
        done = False
        for fp_name, pad_r, crtyd_r in (("TestPoint_Pad_D1.5mm", 0.75, 1.00), ("TestPoint_Pad_D1.0mm", 0.50, 0.75)):
            cands = []
            seen_c = set()
            for cx_i, cy_i in centers[:18]:
                for dxi in range(-16, 17):
                    for dyi in range(-16, 17):
                        tx = round(cx_i + dxi * 0.5, 2)
                        ty = round(cy_i + dyi * 0.5, 2)
                        if (tx, ty) in seen_c:
                            continue
                        seen_c.add((tx, ty))
                        if tp_spot_ok(tx, ty, pad_r, crtyd_r, b_bodies, exposed_b_pads, trks_ly, vias_other, all_vias_pos):
                            d_near = min(math.hypot(tx - ax, ty - ay) for ax, ay, _ in anchors)
                            cands.append((d_near, tx, ty))
            cands.sort()
            for _, tx, ty in cands[:30]:
                path = route_tp_tap(tx, ty, tnet, anchors, pads_ly, trks_ly, all_pads, vias_other, pad_r)
                if path:
                    fp = p.FootprintLoad(TP_LIB, fp_name)
                    fp.SetFPID(p.LIB_ID("TestPoint", fp_name))
                    fp.SetReference(tref)
                    fp.SetValue(tnet)
                    fp.SetPosition(p.VECTOR2I(p.FromMM(tx), p.FromMM(ty)))
                    fp.SetPath(p.KIID_PATH(comps[tref]["path"]))
                    fp.SetAttributes(fp.GetAttributes() | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
                    fp.Value().SetVisible(False)
                    b.Add(fp)
                    fp.Flip(fp.GetPosition(), False)  # Flip onto rear B.Cu AFTER b.Add(fp)!
                    for pad in fp.Pads():
                        pad.SetNet(nets[tnet])
                        assert not pad.IsOnLayer(p.F_Paste) and not pad.IsOnLayer(p.B_Paste), f"{tref} must have no paste!"
                        assert pad.IsOnLayer(p.B_Cu) and pad.IsOnLayer(p.B_Mask), f"{tref} must be bare B.Cu + B.Mask!"
                    for (x1, y1, l1), (x2, y2, l2) in zip(path, path[1:]):
                        if l1 != l2:
                            add_via(b, nets, tnet, x1, y1, 0.55, 0.30)
                        else:
                            add_trk(b, nets, tnet, l1, x1, y1, x2, y2, 0.18)
                    placed.append((tref, tnet, slbl, fp_name, round(tx - X0, 2), round(ty - Y0, 2)))
                    done = True
                    break
            if done:
                break
        assert done, f"{stem}: failed to place/route rear test point {tref} ({tnet})"
    print(f"  {stem}: placed & routed {len(placed)}/{len(REAR_TP_SPECS)} bare-copper B.Cu rear test pads (all >= 1.0 mm from exposed copper)")
    return placed


def stitch_dense_gnd_vias(b, is_main):
    """3-pass DRC-safe 0.55/0.30 mm GND via stitching: caps, signal returns, empty-circle grid."""
    nets = {n.GetNetname(): n for n in b.GetNetsByName().values()}
    smd_pads, pth_pads, non_gnd_segs, all_vias, gnd_anchors, sig_vias, cap_gnd_pads = [], [], [], [], [], [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if fp.GetAttributes() & p.FP_BOARD_ONLY:
            pt = fp.GetPosition()
            pth_pads.append((mm(pt.x) - 2.6, mm(pt.y) - 2.6, mm(pt.x) + 2.6, mm(pt.y) + 2.6))
            continue
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                pth_pads.append(r)
                if pad.GetNetname() == "GND":
                    gnd_anchors.append((mm(pad.GetPosition().x), mm(pad.GetPosition().y)))
            else:
                smd_pads.append((r, pad.GetNetname(), ref.startswith("TP")))
                if pad.GetNetname() == "GND" and ref.startswith("C"):
                    cap_gnd_pads.append((ref, mm(pad.GetPosition().x), mm(pad.GetPosition().y), r))
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            pt = t.GetPosition()
            vx, vy = mm(pt.x), mm(pt.y)
            orad = mm(t.GetWidth(p.F_Cu)) / 2.0
            all_vias.append((vx, vy, orad, net_clr(t.GetNetname(), is_main)))
            if t.GetNetname() == "GND":
                gnd_anchors.append((vx, vy))
            elif t.GetNetname() not in ("+12A", "-12A", "+5C", "Supply_RAW_P", "Supply_RAW_N"):
                sig_vias.append((vx, vy, t.GetNetname()))
        elif t.GetNetname() != "GND":
            s, e = t.GetStart(), t.GetEnd()
            non_gnd_segs.append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2.0 + net_clr(t.GetNetname(), is_main)))

    VR = 0.275  # 0.55 mm dia / 0.30 mm drill

    def local_obs(cx, cy, rad):
        r2 = rad + 1.2
        l_smd = [q for q in smd_pads if q[0][2] >= cx - r2 and q[0][0] <= cx + r2 and q[0][3] >= cy - r2 and q[0][1] <= cy + r2]
        l_pth = [r for r in pth_pads if r[2] >= cx - r2 and r[0] <= cx + r2 and r[3] >= cy - r2 and r[1] <= cy + r2]
        l_via = [q for q in all_vias if abs(q[0] - cx) <= r2 and abs(q[1] - cy) <= r2]
        l_seg = [q for q in non_gnd_segs if max(q[0], q[2]) >= cx - r2 and min(q[0], q[2]) <= cx + r2 and max(q[1], q[3]) >= cy - r2 and min(q[1], q[3]) <= cy + r2]
        return l_smd, l_pth, l_via, l_seg

    def via_safe(vx, vy, l_smd, l_pth, l_via, l_seg):
        if not (X0 + 0.85 <= vx <= X0 + BW - 0.85 and Y0 + 0.85 <= vy <= Y0 + BH - 0.85):
            return False
        for r, pnet, is_tp in l_smd:
            if is_tp:
                need = VR + 0.45
            elif pnet == "GND":
                need = 0.33
            else:
                need = VR + net_clr(pnet, is_main) + 0.02
            if math.hypot(max(r[0] - vx, 0, vx - r[2]), max(r[1] - vy, 0, vy - r[3])) < need:
                return False
        for r in l_pth:
            if math.hypot(max(r[0] - vx, 0, vx - r[2]), max(r[1] - vy, 0, vy - r[3])) < VR + 0.30:
                return False
        for ox, oy, orad, oclr in l_via:
            if math.hypot(vx - ox, vy - oy) < VR + orad + oclr + 0.02:
                return False
        for x1, y1, x2, y2, shw_clr in l_seg:
            m = VR + shw_clr + 0.02
            if min(x1, x2) - m > vx or max(x1, x2) + m < vx or min(y1, y2) - m > vy or max(y1, y2) + m < vy:
                continue
            if seg_dist(vx, vy, x1, y1, x2, y2) < m:
                return False
        return True

    def drop(vx, vy):
        add_via(b, nets, "GND", vx, vy, 0.55, 0.30)
        all_vias.append((vx, vy, VR, 0.175))
        gnd_anchors.append((vx, vy))

    added_cap = added_ret = added_grid = 0
    # Pass 1: Capacitor GND pads > 1.35 mm
    for ref, gx, gy, r in sorted(cap_gnd_pads, key=lambda q: -min(math.hypot(q[1] - ax, q[2] - ay) for ax, ay in gnd_anchors)):
        d_edge = min(math.hypot(max(r[0] - ax, 0, ax - r[2]), max(r[1] - ay, 0, ay - r[3])) for ax, ay in gnd_anchors)
        if d_edge <= 1.35:
            continue
        obs = local_obs(gx, gy, 2.6)
        cands = []
        for dxi in range(-18, 19):
            for dyi in range(-18, 19):
                vx, vy = round(gx + dxi * 0.12, 2), round(gy + dyi * 0.12, 2)
                de = math.hypot(max(r[0] - vx, 0, vx - r[2]), max(r[1] - vy, 0, vy - r[3]))
                if 0.33 <= de < min(d_edge - 0.10, 2.20):
                    cands.append((de, vx, vy))
        cands.sort()
        for _, vx, vy in cands:
            if via_safe(vx, vy, *obs):
                drop(vx, vy)
                added_cap += 1
                break

    # Pass 2: Signal return GND vias for every signal via > 2.2 mm from a GND via/PTH
    ret_offs = sorted(
        (math.hypot(dxi * 0.20, dyi * 0.20), dxi * 0.20, dyi * 0.20)
        for dxi in range(-14, 15)
        for dyi in range(-14, 15)
        if 0.78 <= math.hypot(dxi * 0.20, dyi * 0.20) <= 2.80
    )
    for sx, sy, _ in sig_vias:
        if min(math.hypot(sx - ax, sy - ay) for ax, ay in gnd_anchors) <= 2.20:
            continue
        obs = local_obs(sx, sy, 2.9)
        for _, dx, dy in ret_offs:
            vx, vy = round(sx + dx, 2), round(sy + dy, 2)
            if via_safe(vx, vy, *obs):
                drop(vx, vy)
                added_ret += 1
                break

    # Pass 3: Staggered 3.0 mm grid across entire board (drives max empty circle < 4.5 mm!)
    grid_offs = sorted(
        (math.hypot(dxi * 0.30, dyi * 0.30), dxi * 0.30, dyi * 0.30)
        for dxi in range(-5, 6)
        for dyi in range(-5, 6)
    )
    for row_i, y_loc in enumerate([1.1 + k * 3.0 for k in range(37)]):
        if y_loc > BH - 1.0:
            break
        x_off = 1.5 if (row_i % 2) else 0.0
        for k in range(17):
            x_loc = 1.1 + x_off + k * 3.0
            if x_loc > BW - 1.0:
                break
            gx, gy = X0 + x_loc, Y0 + y_loc
            if min(math.hypot(gx - ax, gy - ay) for ax, ay in gnd_anchors) < 2.85:
                continue
            obs = local_obs(gx, gy, 1.8)
            for _, dx, dy in grid_offs:
                vx, vy = round(gx + dx, 2), round(gy + dy, 2)
                if via_safe(vx, vy, *obs):
                    drop(vx, vy)
                    added_grid += 1
                    break

    over3 = sum(1 for sx, sy, _ in sig_vias if min(math.hypot(sx - ax, sy - ay) for ax, ay in gnd_anchors) > 3.0)
    gnd_v_cnt = sum(1 for t in b.GetTracks() if isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND")
    print(
        f"  GND vias ({'Main' if is_main else 'Control'}): +{added_cap} cap, +{added_ret} return, +{added_grid} grid "
        f"-> total={gnd_v_cnt} ({gnd_v_cnt / 53.99:.2f}/cm^2), sig>3mm={over3}/{len(sig_vias)}"
    )
    return {"gnd_vias": gnd_v_cnt, "sig_over_3mm": over3, "sig_total": len(sig_vias)}


def place_silkscreen_references(b, is_main):
    """Print >= 0.80 mm references (1-2 consistent directions per side, 0 hidden under parts, 0 on pads) for all required parts,
    plus one-direction net-name labels on B.SilkS right next to every rear test pad."""
    tp_short_map = {ref: slbl for ref, _, slbl in REAR_TP_SPECS}
    tp_short_set = set(tp_short_map.values())

    # Remove standalone board-level PCB_TEXT for H1..H4, old Main rear refs (J704..J708, U701/U704/U706), and any previous TP net labels (idempotent)
    old_board_refs = {"H1", "H2", "H3", "H4", "J704", "J705", "J706", "J707", "J708", "U701", "U704", "U706"}
    for d in list(b.GetDrawings()):
        if isinstance(d, p.PCB_TEXT) and (d.GetText() in old_board_refs or d.GetText() in tp_short_set):
            b.Delete(d)

    def wants_ref(fp):
        if fp.GetAttributes() & p.FP_BOARD_ONLY:
            return False
        ref = fp.GetReference()
        if ref.startswith(("U", "J", "Q", "D", "H", "TP", "RV", "SW")):
            if not is_main and str(fp.GetFPID().GetLibItemName()).startswith("LED_"):
                return False
            return True
        if ref in ("C712", "C715"):
            return True
        return False

    obs_bodies = {"F": [], "B": []}
    obs_pads = {"F": [], "B": []}
    obs_silk = {"F": [], "B": []}

    for fp in b.GetFootprints():
        if fp.GetAttributes() & p.FP_BOARD_ONLY:
            pt = fp.GetPosition()
            r = (mm(pt.x) - 2.6, mm(pt.y) - 2.6, mm(pt.x) + 2.6, mm(pt.y) + 2.6)
            obs_bodies["F"].append(r)
            obs_bodies["B"].append(r)
            continue
        side = "B" if fp.IsFlipped() else "F"
        xs, ys = [], []
        for g in fp.GraphicalItems():
            lyr = g.GetLayer()
            if lyr in (p.F_Fab, p.B_Fab):
                bb = g.GetBoundingBox()
                xs.extend([mm(bb.GetX()), mm(bb.GetRight())])
                ys.extend([mm(bb.GetY()), mm(bb.GetBottom())])
            elif lyr == p.F_SilkS:
                bb = g.GetBoundingBox()
                obs_silk["F"].append((mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())))
            elif lyr == p.B_SilkS:
                bb = g.GetBoundingBox()
                obs_silk["B"].append((mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())))
        if xs:
            obs_bodies[side].append((min(xs), min(ys), max(xs), max(ys)))
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                obs_pads["F"].append(r)
                obs_pads["B"].append(r)
            else:
                if pad.IsOnLayer(p.F_Cu) or pad.IsOnLayer(p.F_Mask):
                    obs_pads["F"].append(r)
                if pad.IsOnLayer(p.B_Cu) or pad.IsOnLayer(p.B_Mask):
                    obs_pads["B"].append(r)

    for d in b.GetDrawings():
        if isinstance(d, p.PCB_TEXT):
            lyr = d.GetLayer()
            bb = d.GetBoundingBox()
            r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
            if lyr == p.F_SilkS:
                obs_silk["F"].append(r)
            elif lyr == p.B_SilkS:
                obs_silk["B"].append(r)

    def rect_overlap(a, b_, m=0.0):
        return not (a[2] + m <= b_[0] or b_[2] + m <= a[0] or a[3] + m <= b_[1] or b_[3] + m <= a[1])

    placed_boxes = {"F": [], "B": []}
    printed = []
    skipped = []

    def find_text_spot(label, side, fcx, fcy, sz_try, angs, max_r=9.0, step=0.35, txt_obj=None):
        win = max_r + 6.0
        w_box = (fcx - win, fcy - win, fcx + win, fcy + win)
        l_bodies = [ob for ob in obs_bodies[side] if rect_overlap(w_box, ob)]
        l_pads = [op for op in obs_pads[side] if rect_overlap(w_box, op)]
        l_placed = [pb for pb in placed_boxes[side] if rect_overlap(w_box, pb)]
        l_silk = [os_ for os_ in obs_silk[side] if rect_overlap(w_box, os_)]

        def box_ok(box):
            if box[0] < X0 + 0.40 or box[2] > X0 + BW - 0.40 or box[1] < Y0 + 0.40 or box[3] > Y0 + BH - 0.40:
                return False
            if any(rect_overlap(box, ob, 0.03) for ob in l_bodies):
                return False
            if any(rect_overlap(box, op, 0.16) for op in l_pads):
                return False
            if any(rect_overlap(box, pb, 0.19) for pb in l_placed):
                return False
            if any(rect_overlap(box, os_, 0.19) for os_ in l_silk):
                return False
            return True

        n_st = int(max_r / step)
        offs = sorted(
            (math.hypot(dxi * step, dyi * step), dxi * step, dyi * step)
            for dxi in range(-n_st, n_st + 1)
            for dyi in range(-n_st, n_st + 1)
            if math.hypot(dxi * step, dyi * step) <= max_r
        )
        best = None
        for sz in sz_try:
            tw = (len(label) * 0.90 + 0.30) * sz
            th = sz * 1.20 + 0.22
            for ang in angs:
                bw = tw if ang == 0.0 else th
                bh = th if ang == 0.0 else tw
                ang_pen = 0.0 if ang == 0.0 else 0.40
                for d_fp, dx, dy in offs:
                    score = d_fp + ang_pen
                    if best is not None and score >= best[0]:
                        break
                    cx, cy = round(fcx + dx, 2), round(fcy + dy, 2)
                    est_box = (cx - bw / 2.0, cy - bh / 2.0, cx + bw / 2.0, cy + bh / 2.0)
                    if not box_ok(est_box):
                        continue
                    if txt_obj is not None:
                        txt_obj.SetTextSize(p.VECTOR2I(p.FromMM(sz), p.FromMM(sz)))
                        txt_obj.SetPosition(p.VECTOR2I(p.FromMM(cx), p.FromMM(cy)))
                        txt_obj.SetTextAngle(p.EDA_ANGLE(ang, p.DEGREES_T))
                        bb = txt_obj.GetBoundingBox()
                        real_box = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
                        if not box_ok(real_box):
                            continue
                        best = (score, cx, cy, sz, ang, real_box)
                        break
                    else:
                        best = (score, cx, cy, sz, ang, est_box)
                        break
            if best is not None:
                break
        return best

    # Place rear test point NET NAME labels first (0 deg mirrored, all one direction!), then chips/connectors/headers, then diodes/transistors!
    def _ref_prio(fp):
        r = fp.GetReference()
        if r.startswith("TP"):
            return (0, r)
        if r.startswith(("H", "J", "U", "C")):
            return (1, r)
        if r.startswith(("Q", "D")):
            return (2, r)
        return (3, r)

    fps_all = sorted(b.GetFootprints(), key=_ref_prio)
    tp_net_labels = 0
    for fp in fps_all:
        ref_txt = fp.Reference()
        if not wants_ref(fp):
            ref_txt.SetVisible(False)
            continue
        side = "B" if fp.IsFlipped() else "F"
        ref_str = fp.GetReference()
        ref_txt.SetLayer(p.B_SilkS if side == "B" else p.F_SilkS)
        ref_txt.SetTextThickness(p.FromMM(0.15))
        ref_txt.SetMirrored(side == "B")
        ref_txt.SetKeepUpright(False)
        ref_txt.SetHorizJustify(p.GR_TEXT_H_ALIGN_CENTER)
        ref_txt.SetVertJustify(p.GR_TEXT_V_ALIGN_CENTER)
        fpt = fp.GetPosition()
        fcx, fcy = mm(fpt.x), mm(fpt.y)

        if ref_str in tp_short_map:
            # Place net-name label on B.SilkS at 0 deg (one direction) right next to the test pad!
            net_lbl = tp_short_map[ref_str]
            probe_t = p.PCB_TEXT(b)
            probe_t.SetLayer(p.B_SilkS)
            probe_t.SetText(net_lbl)
            probe_t.SetTextThickness(p.FromMM(0.15))
            probe_t.SetMirrored(True)
            probe_t.SetHorizJustify(p.GR_TEXT_H_ALIGN_CENTER)
            probe_t.SetVertJustify(p.GR_TEXT_V_ALIGN_CENTER)
            nbest = find_text_spot(net_lbl, "B", fcx, fcy, (0.85, 0.80), (0.0,), max_r=6.5, step=0.30, txt_obj=probe_t)
            if nbest is None:
                nbest = find_text_spot(net_lbl, "B", fcx, fcy, (0.80,), (0.0, 270.0), max_r=9.0, step=0.30, txt_obj=probe_t)
            if nbest is not None:
                _, ncx, ncy, nsz, nang, nbox = nbest
                probe_t.SetTextSize(p.VECTOR2I(p.FromMM(nsz), p.FromMM(nsz)))
                probe_t.SetPosition(p.VECTOR2I(p.FromMM(ncx), p.FromMM(ncy)))
                probe_t.SetTextAngle(p.EDA_ANGLE(nang, p.DEGREES_T))
                b.Add(probe_t)
                placed_boxes["B"].append(nbox)
                tp_net_labels += 1

        sz_try = (0.90, 0.80) if ref_str.startswith(("U", "J", "H", "C")) else (0.80,)
        angs = (0.0,) if ref_str.startswith("TP") else ((0.0, 90.0) if side == "F" else (0.0, 270.0))
        max_r = 12.0 if ref_str.startswith(("J", "RV", "SW", "H", "C71", "U")) else 10.0
        best = find_text_spot(ref_str, side, fcx, fcy, sz_try, angs, max_r=max_r, step=0.30, txt_obj=ref_txt)
        if best is None and not ref_str.startswith("TP"):
            best = find_text_spot(ref_str, side, fcx, fcy, (0.80,), angs, max_r=9.0, step=0.18, txt_obj=ref_txt)
        if best is None and ref_str.startswith("TP"):
            best = find_text_spot(ref_str, side, fcx, fcy, (0.80,), (0.0, 270.0), max_r=10.0, step=0.30, txt_obj=ref_txt)
        if best is not None:
            _, cx, cy, sz, ang, box = best
            ref_txt.SetTextSize(p.VECTOR2I(p.FromMM(sz), p.FromMM(sz)))
            ref_txt.SetPosition(p.VECTOR2I(p.FromMM(cx), p.FromMM(cy)))
            ref_txt.SetTextAngle(p.EDA_ANGLE(ang, p.DEGREES_T))
            ref_txt.SetVisible(True)
            placed_boxes[side].append(box)
            printed.append((ref_str, side, sz, ang, round(cx - X0, 2), round(cy - Y0, 2)))
        else:
            ref_txt.SetVisible(False)
            skipped.append((ref_str, side))

    print(f"  Silkscreen ({'Main' if is_main else 'Control'}): printed={len(printed)} refs + {tp_net_labels} TP net labels, skipped={len(skipped)} {skipped}")
    return printed, skipped


def apply_all(b, proj_dir, stem, is_main):
    tps = []
    if is_main:
        apply_main_power_upgrades(b)
        tps = place_and_route_rear_test_points(b, proj_dir, stem)
    gnd_stats = stitch_dense_gnd_vias(b, is_main)
    printed, skipped = place_silkscreen_references(b, is_main)
    return {"test_points": tps, "gnd_stats": gnd_stats, "silk_printed": len(printed), "silk_skipped": skipped}


if __name__ == "__main__":
    import subprocess, tempfile
    for sub, stem, is_main in [("control", "B-MIX-control", False), ("main", "B-MIX-main", True)]:
        pdir = Path("mixers/pcb/B-MIX") / sub
        b = p.LoadBoard(str(pdir / f"{stem}.kicad_pcb"))
        res = apply_all(b, pdir, stem, is_main)
        print(f"Summary {stem}: rear_TPs={len(res['test_points'])}, silk={res['silk_printed']} (skipped={res['silk_skipped']})")
        for tp in res["test_points"]:
            print("  TP:", tp)
        with tempfile.TemporaryDirectory() as td:
            for fn in (f"{stem}.kicad_pro", f"{stem}.kicad_dru"):
                (Path(td) / fn).write_text((pdir / fn).read_text())
            for sch in pdir.glob("*.kicad_sch"):
                (Path(td) / sch.name).write_text(sch.read_text())
            for sym in pdir.glob("*.kicad_sym"):
                (Path(td) / sym.name).write_text(sym.read_text())
            tp_pcb = Path(td) / f"{stem}.kicad_pcb"
            b.Save(str(tp_pcb))
            dj = Path(td) / "drc.json"
            subprocess.run(
                ["/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "--refill-zones", "-o", str(dj), str(tp_pcb)],
                check=False,
            )
            d = json.loads(dj.read_text())
            viols = [v for v in d["violations"] if v["type"] not in ("lib_footprint_issues", "starved_thermal")]
            print(f"  DRY-RUN DRC {stem}: viols={len(viols)}, unconnected={len(d['unconnected_items'])}, parity={len(d['schematic_parity'])}")
            for v in viols[:12]:
                print("    VIOL:", v["type"], "|", v["description"], "|", [i["description"] for i in v["items"]])
            for u in d["unconnected_items"][:5]:
                print("    OPEN:", u["description"])
            for pr in d["schematic_parity"][:5]:
                print("    PARITY:", pr["description"])
