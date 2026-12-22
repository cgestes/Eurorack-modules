#!/usr/bin/env python3
"""Import routed SES sessions, finish 4-layer single-side PCBA B:MIX boards, run full checks, and export fab + JLCPCB PCBA outputs.

Run with KiCad's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      mixers/tools/finish_and_verify_bmix.py
"""
from pathlib import Path
import collections
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import pcbnew as p

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
MIXERS = TOOLS.parent
REPO = MIXERS.parent
OUT_ROOT = MIXERS / "pcb" / "B-MIX"
VAL_DIR = OUT_ROOT / "validation"
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

sys.path.insert(0, str(REPO / "NLC" / "scripts"))
import via_rules

sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(TOOLS / "board"))
import parts as jlc_parts
import apply_a210_production
from place_bmix_stack import (
    BOARD_X0,
    BOARD_Y0,
    BOARD_X1,
    BOARD_Y1,
    BOARD_W,
    BOARD_H,
    ORIGIN,
    POWER_NETS,
    STACK_POS,
    SPACER_HOLES,
    BYPASS_MAP_CONTROL,
    BYPASS_MAP_MAIN,
    MAIN_HAND_SMD,
    DRU_TEXT,
    load_netlist,
    pos,
    xy,
    write_project_rules,
)

# Verified JLCPCB/EasyEDA numbered-pad footprint templates (mm, +Y up, viewed from component side)
# Used to compute exact JLCPCB CPL Mid X, Mid Y, and CCW Rotation for all multi-pin/polarized parts (mixer NE-4, claude NE-7).
JLC_PADS = {
    "C141561": {"1": (1.0, -0.95), "2": (1.0, 0.95), "3": (-1.0, 0.0)},  # SI2307CDS SOT-23-3_BR
    "C194653": {"1": (1.0, -0.95), "2": (1.0, 0.95), "3": (-1.0, 0.0)},  # BAS70-05 SOT-23-3_BR
    "C20526": {"1": (1.0, -0.95), "2": (1.0, 0.95), "3": (-1.0, 0.0)},   # MMBT3904 SOT-23-3_BR
    "C727384": {"1": (1.0, -0.95), "2": (1.0, 0.95), "3": (-1.0, 0.0)},  # SI2306BDS-T1-E3 SOT-23-3_BR (Q704)
    "C2057264": {  # OPA1679 TSSOP-14
        "1": (-1.95, -2.78), "2": (-1.3, -2.78), "3": (-0.65, -2.78), "4": (0.0, -2.78),
        "5": (0.65, -2.78), "6": (1.3, -2.78), "7": (1.95, -2.78), "8": (1.95, 2.78),
        "9": (1.3, 2.78), "10": (0.65, 2.78), "11": (0.0, 2.78), "12": (-0.65, 2.78),
        "13": (-1.3, 2.78), "14": (-1.95, 2.78),
    },
    "C206212": {  # OPA1688 SOIC-8
        "1": (-1.905, -2.682), "2": (-0.635, -2.682), "3": (0.635, -2.682), "4": (1.905, -2.682),
        "5": (1.905, 2.682), "6": (0.635, 2.682), "7": (-0.635, 2.682), "8": (-1.905, 2.682),
    },
    "C110543": {  # LM2903DGKR VSSOP-8_BL (U710)
        "1": (-0.975, -2.131), "2": (-0.325, -2.131), "3": (0.325, -2.131), "4": (0.975, -2.131),
        "5": (0.975, 2.131), "6": (0.325, 2.131), "7": (-0.325, 2.131), "8": (-0.975, 2.131),
    },
    "C388176": {  # TLV9064 SOIC-14
        "1": (-3.81, -2.619), "2": (-2.54, -2.619), "3": (-1.27, -2.619), "4": (0.0, -2.619),
        "5": (1.27, -2.619), "6": (2.54, -2.619), "7": (3.81, -2.619), "8": (3.81, 2.619),
        "9": (2.54, 2.619), "10": (1.27, 2.619), "11": (0.0, 2.619), "12": (-1.27, 2.619),
        "13": (-2.54, 2.619), "14": (-3.81, 2.619),
    },
    "C5605": {  # 74HC14 SOIC-14
        "1": (-3.81, -2.619), "2": (-2.54, -2.619), "3": (-1.27, -2.619), "4": (0.0, -2.619),
        "5": (1.27, -2.619), "6": (2.54, -2.619), "7": (3.81, -2.619), "8": (3.81, 2.619),
        "9": (2.54, 2.619), "10": (1.27, 2.619), "11": (0.0, 2.619), "12": (-1.27, 2.619),
        "13": (-2.54, 2.619), "14": (-3.81, 2.619),
    },
    # L78M05ABDT-TR TO-252-2_L6.5-W6.1-P4.58-LS10.0-TL (U712): EasyEDA pads 1=(-3.475,2.290), 3=(-3.475,-2.290), tab 4=(3.475,-0.017);
    # KiCad pad centres in JLCPCB TL coordinates with lead-tip-to-tab outlines aligned (JLCPCB tab 4 = KiCad pad 2).
    "C58069": {"1": (-3.33, 2.28), "2": (2.97, 0.0), "3": (-3.33, -2.28)},
    "C970677": {"1": (-2.67, 0.0), "2": (2.67, 0.0)},  # 47u/25V CP_Elec_6.3x5.4
}

HAND_SOLDER_NOTES = {
    "PinHeader_1x16_P2.00mm_Vertical": "Samtec TW-16-04-G-S-365-120 (3.65 mm elevated 2.00 mm header; mates with SQT for 10.00 mm stack height)",
    "PinSocket_1x16_P2.00mm_Vertical": "Samtec SQT-116-01-F-S (6.35 mm 2.00 mm socket; mates with TW for 10.00 mm stack height)",
    "SSI2164": "Thonk SSI2164S (SOIC-16, hand-solder on rear B.Cu before headers)",
    "GREEN": "LCSC C434449 (2 V yellow-green 0402 LED; pad 1 cathode; G=top)",
    "RED": "LCSC C130719 (red 0402 LED; pad 1 cathode; R=bottom)",
}


def _fit_jlc_pads(ours, theirs):
    best = None
    for angle in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(angle))), round(math.sin(math.radians(angle)))
        turned = {n: (c * x - s * y, s * x + c * y) for n, (x, y) in theirs.items()}
        dx = sum(ours[n][0] - turned[n][0] for n in ours) / len(ours)
        dy = sum(ours[n][1] - turned[n][1] for n in ours) / len(ours)
        worst = max(math.hypot(ours[n][0] - turned[n][0] - dx, ours[n][1] - turned[n][1] - dy) for n in ours)
        if best is None or worst < best[3]:
            best = (angle, dx, dy, worst)
    return best


def run_cli(*args):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"kicad-cli failed: {args}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def add_outer_gnd_zones(b, gnd_net):
    """Add GND copper pours on F.Cu, In2.Cu, and B.Cu with island removal (claude NE-12)."""
    existing = {z.GetLayer() for z in b.Zones()}
    for layer, clr in ((p.F_Cu, 0.22), (p.In2_Cu, 0.20), (p.B_Cu, 0.22)):
        if layer in existing:
            continue
        z = p.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd_net)
        z.SetLocalClearance(p.FromMM(clr))
        z.SetThermalReliefGap(p.FromMM(0.25))
        z.SetThermalReliefSpokeWidth(p.FromMM(0.25))
        z.SetPadConnection(p.ZONE_CONNECTION_THERMAL)
        z.SetMinThickness(p.FromMM(0.20))
        z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
        poly = z.Outline()
        poly.NewOutline()
        for xx, yy in (
            (BOARD_X0 + 0.35, BOARD_Y0 + 0.35),
            (BOARD_X1 - 0.35, BOARD_Y0 + 0.35),
            (BOARD_X1 - 0.35, BOARD_Y1 - 0.35),
            (BOARD_X0 + 0.35, BOARD_Y1 - 0.35),
        ):
            q = pos(xx, yy)
            poly.Append(q.x, q.y)
        b.Add(z)


def sync_pcb_from_schematic(b, proj_dir, stem, is_main):
    """Sync footprint Value, Datasheet, Path (UUID), and TitleBlock from schematic without disturbing placement or routing."""
    comps, _ = load_netlist(proj_dir, stem)
    updated_vals = []
    for f in b.GetFootprints():
        if f.GetAttributes() & p.FP_BOARD_ONLY:
            continue
        ref = f.GetReference()
        assert ref in comps, f"{stem}: PCB footprint {ref} missing from schematic"
        info = comps[ref]
        if f.GetValue() != info["val"]:
            updated_vals.append((ref, f.GetValue(), info["val"]))
            f.SetValue(info["val"])
        if info.get("datasheet"):
            f.SetField("Datasheet", info["datasheet"])
        f.SetPath(p.KIID_PATH(info["path"]))
    tb = b.GetTitleBlock()
    tb.SetTitle(
        "B:MIX A2.10 / Main PCB (10 HP, 4-layer, F.Cu 1-side PCBA)"
        if is_main
        else "B:MIX A2.10 / Control PCB (10 HP, 4-layer, B.Cu 1-side PCBA)"
    )
    tb.SetRevision("A2.10 prototype")
    b.SetTitleBlock(tb)
    if updated_vals:
        print(f"  {stem}: synced {len(updated_vals)} updated value(s) from schematic: {updated_vals}")


def patch_main_final_routes(b):
    """Apply deterministic cleanups for B-MIX-main after SES import (idempotent)."""
    lmap = {"F.Cu": p.F_Cu, "In2.Cu": p.In2_Cu, "B.Cu": p.B_Cu}
    nets = {n.GetNetname(): n for n in b.GetNetsByName().values()}

    def add_poly(netname, pts, width):
        net = nets[netname]
        for (x1, y1, l1), (x2, y2, l2) in zip(pts, pts[1:]):
            if l1 != l2:
                v = p.PCB_VIA(b)
                v.SetNet(net)
                v.SetPosition(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
                v.SetWidth(p.FromMM(0.60))
                v.SetDrill(p.FromMM(0.30))
                v.SetViaType(p.VIATYPE_THROUGH)
                b.Add(v)
            else:
                tr = p.PCB_TRACK(b)
                tr.SetNet(net)
                tr.SetLayer(lmap[l1])
                tr.SetStart(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
                tr.SetEnd(p.VECTOR2I(p.FromMM(x2), p.FromMM(y2)))
                tr.SetWidth(p.FromMM(width))
                b.Add(tr)

    # 1. Nudge Net-(U602C-−) F.Cu neck clear of R633.2 (95.39, 141.45) after 0.15 mm widening
    u602c_old = []
    for t in list(b.GetTracks()):
        if not isinstance(t, p.PCB_VIA) and t.GetNetname() == "Net-(U602C-−)" and t.GetLayerName() == "F.Cu":
            sx, sy = p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y)
            ex, ey = p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y)
            if 95.35 <= min(sx, ex) and max(sx, ex) <= 96.30 and 140.60 <= min(sy, ey) and max(sy, ey) <= 141.50:
                u602c_old.append(t)
    if u602c_old and not any(abs(p.ToMM(t.GetStart().x) - 95.75) < 0.01 or abs(p.ToMM(t.GetEnd().x) - 95.75) < 0.01 for t in u602c_old):
        for t in u602c_old:
            b.Delete(t)
        add_poly(
            "Net-(U602C-−)",
            [(95.4000, 140.6595, "F.Cu"), (95.7500, 140.6595, "F.Cu"), (96.2285, 141.1380, "F.Cu"), (96.2285, 141.4500, "F.Cu")],
            0.15,
        )

    # 2. Complete +12A from U501.4 (77.700, 124.862) -> via (79.20, 123.60) -> B.Cu +12A bus (81.698, 123.700)
    has_p12_via = any(
        isinstance(t, p.PCB_VIA) and t.GetNetname() == "+12A" and math.hypot(p.ToMM(t.GetPosition().x) - 79.20, p.ToMM(t.GetPosition().y) - 123.60) < 0.10
        for t in b.GetTracks()
    )
    if not has_p12_via:
        add_poly(
            "+12A",
            [
                (77.700, 124.862, "F.Cu"),
                (77.700, 123.100, "F.Cu"),
                (78.100, 122.700, "F.Cu"),
                (78.600, 122.700, "F.Cu"),
                (79.200, 123.300, "F.Cu"),
                (79.200, 123.600, "F.Cu"),
                (79.200, 123.600, "B.Cu"),
                (80.200, 123.600, "B.Cu"),
                (80.300, 123.700, "B.Cu"),
                (81.698, 123.700, "B.Cu"),
            ],
            0.25,
        )
    # Remove any old diagonal tail (81.500,123.700)->(81.698,123.502) and cleanly T-split vertical B.Cu +12A at (81.698, 123.700)
    for t in list(b.GetTracks()):
        if not isinstance(t, p.PCB_VIA) and t.GetNetname() == "+12A" and t.GetLayerName() == "B.Cu":
            sx, sy = p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y)
            ex, ey = p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y)
            if abs(sx - 81.500) < 0.01 and abs(sy - 123.700) < 0.01 and abs(ex - 81.698) < 0.01 and abs(ey - 123.502) < 0.01:
                t.SetEnd(p.VECTOR2I(p.FromMM(81.698), p.FromMM(123.700)))
            elif abs(sx - 81.698) < 0.02 and abs(ex - 81.698) < 0.02 and min(sy, ey) < 123.65 and max(sy, ey) > 123.75:
                w_mm = p.ToMM(t.GetWidth())
                t.SetEnd(p.VECTOR2I(p.FromMM(sx), p.FromMM(123.700)))
                add_poly("+12A", [(sx, 123.700, "B.Cu"), (ex, ey, "B.Cu")], w_mm)

    # 3. Relocate C321.2's local GND via (85.325,89.020 -> 85.54,89.48), detour THRU3R In2.Cu (0 extra vias), and route THRU5L R771.2 -> J705.17
    has_thru5l = any(t.GetNetname() == "THRU5L" for t in b.GetTracks())
    if not has_thru5l:
        for t in list(b.GetTracks()):
            if isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND":
                pt_v = t.GetPosition()
                if math.hypot(p.ToMM(pt_v.x) - 85.325, p.ToMM(pt_v.y) - 89.020) < 0.05:
                    b.Delete(t)
            elif not isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND" and t.GetLayerName() == "F.Cu":
                s_v, e_v = t.GetStart(), t.GetEnd()
                if math.hypot(p.ToMM(e_v.x) - 85.325, p.ToMM(e_v.y) - 89.020) < 0.05 or math.hypot(p.ToMM(s_v.x) - 85.325, p.ToMM(s_v.y) - 89.020) < 0.05:
                    b.Delete(t)
            elif not isinstance(t, p.PCB_VIA) and t.GetNetname() == "THRU3R" and t.GetLayerName() == "In2.Cu":
                if min(p.ToMM(t.GetStart().x), p.ToMM(t.GetEnd().x)) < 90.6:
                    b.Delete(t)
        add_poly(
            "THRU5L",
            [
                (83.910, 89.450, "F.Cu"),
                (84.500, 89.450, "F.Cu"),
                (84.700, 89.650, "F.Cu"),
                (84.700, 89.650, "B.Cu"),
                (84.700, 88.900, "B.Cu"),
                (84.800, 88.800, "B.Cu"),
                (84.800, 87.700, "B.Cu"),
                (85.200, 87.300, "B.Cu"),
                (85.300, 87.300, "B.Cu"),
                (85.400, 87.200, "B.Cu"),
                (85.600, 87.200, "B.Cu"),
                (86.200, 86.600, "B.Cu"),
                (86.200, 86.600, "F.Cu"),
                (87.200, 85.600, "F.Cu"),
                (87.500, 85.600, "F.Cu"),
                (87.900, 85.200, "F.Cu"),
                (87.900, 85.200, "B.Cu"),
                (89.200, 86.500, "B.Cu"),
                (89.200, 89.900, "B.Cu"),
                (89.700, 90.400, "B.Cu"),
                (89.700, 90.700, "B.Cu"),
                (89.700, 90.700, "F.Cu"),
                (90.500, 90.700, "F.Cu"),
                (90.800, 90.500, "F.Cu"),
                (91.500, 90.500, "F.Cu"),
                (91.600, 90.600, "F.Cu"),
                (94.800, 90.600, "F.Cu"),
                (94.800, 90.600, "B.Cu"),
                (94.900, 90.600, "B.Cu"),
                (97.600, 87.900, "B.Cu"),
                (98.100, 87.600, "B.Cu"),
                (98.100, 87.600, "F.Cu"),
                (98.600, 87.600, "F.Cu"),
                (103.230, 89.650, "F.Cu"),
            ],
            0.15,
        )
        add_poly(
            "THRU3R",
            [
                (82.410, 86.630, "In2.Cu"),
                (82.480, 86.720, "In2.Cu"),
                (82.480, 86.800, "In2.Cu"),
                (82.880, 87.200, "In2.Cu"),
                (82.880, 87.440, "In2.Cu"),
                (82.960, 87.520, "In2.Cu"),
                (82.960, 87.600, "In2.Cu"),
                (83.200, 87.840, "In2.Cu"),
                (83.280, 87.840, "In2.Cu"),
                (83.360, 87.920, "In2.Cu"),
                (83.600, 87.920, "In2.Cu"),
                (84.480, 88.800, "In2.Cu"),
                (84.560, 88.800, "In2.Cu"),
                (84.640, 88.880, "In2.Cu"),
                (87.680, 88.880, "In2.Cu"),
                (88.320, 88.240, "In2.Cu"),
                (88.400, 88.240, "In2.Cu"),
                (88.480, 88.160, "In2.Cu"),
                (88.560, 88.160, "In2.Cu"),
                (88.640, 88.080, "In2.Cu"),
                (88.800, 88.080, "In2.Cu"),
                (88.880, 88.000, "In2.Cu"),
                (88.960, 88.000, "In2.Cu"),
                (89.040, 87.920, "In2.Cu"),
                (89.120, 87.920, "In2.Cu"),
                (89.200, 87.840, "In2.Cu"),
                (89.280, 87.840, "In2.Cu"),
                (89.360, 87.760, "In2.Cu"),
                (89.440, 87.760, "In2.Cu"),
                (89.520, 87.680, "In2.Cu"),
                (89.680, 87.680, "In2.Cu"),
                (89.760, 87.600, "In2.Cu"),
                (89.840, 87.600, "In2.Cu"),
                (89.920, 87.520, "In2.Cu"),
                (90.000, 87.520, "In2.Cu"),
                (90.080, 87.440, "In2.Cu"),
                (90.160, 87.440, "In2.Cu"),
                (90.240, 87.360, "In2.Cu"),
                (90.320, 87.360, "In2.Cu"),
                (90.400, 87.280, "In2.Cu"),
                (90.490, 87.248, "In2.Cu"),
            ],
            0.15,
        )
        add_poly(
            "GND",
            [
                (86.325, 89.020, "F.Cu"),
                (86.020, 89.000, "F.Cu"),
                (85.540, 89.480, "F.Cu"),
                (85.540, 89.480, "B.Cu"),
            ],
            0.20,
        )


def import_and_finish(proj_dir, stem, is_main):
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    ses_path = proj_dir / f"{stem}.ses"
    pro_path = proj_dir / f"{stem}.kicad_pro"
    assert ses_path.is_file(), f"Missing SES file: {ses_path}"

    saved_sheets = json.loads(pro_path.read_text()).get("sheets")
    b = p.LoadBoard(str(pcb_path))

    # Sync values, datasheets, schematic paths & A2.8 title block without touching placement or routing
    sync_pcb_from_schematic(b, proj_dir, stem, is_main)

    # Only import SES if not already imported (keeps reruns fast and avoids SWIG pointer removal noise)
    unlocked_cnt = sum(1 for t in b.GetTracks() if not t.IsLocked())
    if unlocked_cnt == 0:
        assert p.ImportSpecctraSES(b, str(ses_path)), f"ImportSpecctraSES failed for {stem}"

    # Ensure In1.Cu has tight thermal relief and removes tiny pinched islands
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
        z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
        if z.GetLayer() == p.In1_Cu:
            z.SetThermalReliefGap(p.FromMM(0.18))
            z.SetThermalReliefSpokeWidth(p.FromMM(0.20))
    for f in b.GetFootprints():
        for a in f.Pads():
            a.SetLocalZoneConnection(p.ZONE_CONNECTION_INHERITED)

    # Remove zero-length (< 0.005 mm) router stubs and widen any unlocked necks < 0.15 mm
    widened = 0
    stubs = 0
    for t in list(b.GetTracks()):
        if isinstance(t, p.PCB_VIA):
            continue
        if not t.IsLocked() and p.ToMM(t.GetLength()) < 0.005:
            b.Delete(t)
            stubs += 1
            continue
        if t.GetWidth() < p.FromMM(0.15):
            assert not t.IsLocked(), f"Undersized locked track on {stem}"
            t.SetWidth(p.FromMM(0.15))
            widened += 1

    if is_main:
        patch_main_final_routes(b)

    # Apply A2.10 production-check upgrades (raw +/-12V widening, -12A express spine,
    # 20 rear B.Cu bare-copper test pads on Main, dense GND stitching vias, silkscreen refs)
    apply_a210_production.apply_all(b, proj_dir, stem, is_main)

    gnd_net = next(n for n in b.GetNetsByName().values() if n.GetNetname() == "GND")
    add_outer_gnd_zones(b, gnd_net)

    # Fill zones now so we can inspect GND polygons and drop safe GND stitching vias
    filler = p.ZONE_FILLER(b)
    filler.Fill(b.Zones())

    # 1) Drop safe local GND vias near every GND SMD pad > 1.8 mm from an existing GND via/PTH (claude NE-6, mixer NE-2)
    # 2) Drop safe GND stitching vias into any outer/In2 GND polygon >= 2.0 mm^2 lacking a via/PTH
    smd_pads, pth_pads, non_gnd_segs, all_vias, gnd_anchor_pts, gnd_smd_pads = [], [], [], [], [], []
    for f in b.GetFootprints():
        for a in f.Pads():
            bb = a.GetBoundingBox()
            rect = (p.ToMM(bb.GetX()) - ORIGIN[0], p.ToMM(bb.GetY()) - ORIGIN[1], p.ToMM(bb.GetRight()) - ORIGIN[0], p.ToMM(bb.GetBottom()) - ORIGIN[1])
            if a.GetAttribute() == p.PAD_ATTRIB_PTH:
                pth_pads.append(rect)
                if a.GetNetname() == "GND":
                    gnd_anchor_pts.append(a.GetPosition())
            elif a.GetAttribute() == p.PAD_ATTRIB_NPTH:
                pth_pads.append(rect)
            else:
                smd_pads.append(rect)
                if a.GetNetname() == "GND":
                    gnd_smd_pads.append((xy(a.GetPosition()), a.GetLayer()))
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            all_vias.append(xy(t.GetPosition()))
            if t.GetNetname() == "GND":
                gnd_anchor_pts.append(t.GetPosition())
        elif t.GetNetname() != "GND":
            s_pt, e_pt = xy(t.GetStart()), xy(t.GetEnd())
            non_gnd_segs.append((s_pt[0], s_pt[1], e_pt[0], e_pt[1], p.ToMM(t.GetWidth()) / 2.0))

    def seg_dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            return math.hypot(px - x1, py - y1)
        u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy))

    def stitch_via_safe(vx, vy):
        if not (BOARD_X0 + 0.90 < vx < BOARD_X1 - 0.90 and BOARD_Y0 + 0.90 < vy < BOARD_Y1 - 0.90):
            return False
        for bb in smd_pads:
            dx = max(bb[0] - vx, 0.0, vx - bb[2])
            dy = max(bb[1] - vy, 0.0, vy - bb[3])
            if math.hypot(dx, dy) < 0.55:  # 0.30 mm via radius + 0.25 mm margin (hole-to-pad >= 0.40 mm!)
                return False
        for bb in pth_pads:
            dx = max(bb[0] - vx, 0.0, vx - bb[2])
            dy = max(bb[1] - vy, 0.0, vy - bb[3])
            if math.hypot(dx, dy) < 0.65:
                return False
        for ox, oy in all_vias:
            if math.hypot(vx - ox, vy - oy) < 0.95:
                return False
        for x1, y1, x2, y2, hw in non_gnd_segs:
            if min(x1, x2) - 0.70 > vx or max(x1, x2) + 0.70 < vx or min(y1, y2) - 0.70 > vy or max(y1, y2) + 0.70 < vy:
                continue
            if seg_dist(vx, vy, x1, y1, x2, y2) < 0.30 + hw + 0.36:  # clears even 0.35 mm Feedback/AudioSep nets!
                return False
        return True

    stitched = 0
    # Pass A: ensure every GND SMD pad has a nearby GND via (< 1.8 mm where clear space exists)
    gnd_anchor_xy = [xy(pt) for pt in gnd_anchor_pts]
    for (gx, gy), pad_ly in gnd_smd_pads:
        if any(math.hypot(gx - ax, gy - ay) < 1.80 for ax, ay in gnd_anchor_xy):
            continue
        best = None
        for dx_i in range(-8, 9):
            for dy_i in range(-8, 9):
                vx, vy = round(gx + dx_i * 0.25, 2), round(gy + dy_i * 0.25, 2)
                d = math.hypot(vx - gx, vy - gy)
                if d < 0.75 or d > 2.20:
                    continue
                if stitch_via_safe(vx, vy):
                    if best is None or d < best[0]:
                        best = (d, vx, vy)
        if best:
            _, vx, vy = best
            pt_v = pos(vx, vy)
            via = p.PCB_VIA(b)
            via.SetNet(gnd_net)
            via.SetPosition(pt_v)
            via.SetWidth(p.FromMM(0.60))
            via.SetDrill(p.FromMM(0.30))
            via.SetViaType(p.VIATYPE_THROUGH)
            via.SetLocked(True)
            b.Add(via)
            all_vias.append((vx, vy))
            gnd_anchor_pts.append(pt_v)
            gnd_anchor_xy.append((vx, vy))
            stitched += 1

    # Pass B: stitch any outer/In2 GND copper polygon >= 2.0 mm^2 lacking a GND via/PTH
    for z in b.Zones():
        ly = z.GetLayer()
        if ly == p.In1_Cu:
            continue
        pl = z.GetFilledPolysList(ly)
        for i in range(pl.OutlineCount()):
            o = pl.Outline(i)
            area = abs(o.Area()) / 1e12
            if area < 2.0:
                continue
            if any(o.PointInside(pt) for pt in gnd_anchor_pts):
                continue
            bb = o.BBox()
            x0, y0 = p.ToMM(bb.GetLeft()) - ORIGIN[0], p.ToMM(bb.GetTop()) - ORIGIN[1]
            x1, y1 = p.ToMM(bb.GetRight()) - ORIGIN[0], p.ToMM(bb.GetBottom()) - ORIGIN[1]
            cx_b, cy_b = (x0 + x1) / 2.0, (y0 + y1) / 2.0
            cands = []
            gx = x0 + 0.5
            while gx <= x1 - 0.5:
                gy = y0 + 0.5
                while gy <= y1 - 0.5:
                    cands.append((math.hypot(gx - cx_b, gy - cy_b), round(gx, 2), round(gy, 2)))
                    gy += 0.5
                gx += 0.5
            cands.sort()
            for _, vx, vy in cands:
                pt_v = pos(vx, vy)
                if o.PointInside(pt_v) and stitch_via_safe(vx, vy):
                    via = p.PCB_VIA(b)
                    via.SetNet(gnd_net)
                    via.SetPosition(pt_v)
                    via.SetWidth(p.FromMM(0.60))
                    via.SetDrill(p.FromMM(0.30))
                    via.SetViaType(p.VIATYPE_THROUGH)
                    via.SetLocked(True)
                    b.Add(via)
                    all_vias.append((vx, vy))
                    gnd_anchor_pts.append(pt_v)
                    stitched += 1
                    break
    if stitched:
        filler.Fill(b.Zones())

    p.SaveBoard(str(pcb_path), b)
    pcb_path.write_text(pcb_path.read_text().replace('(layers "*.Cu")', '(layers "*.Cu" "*.Mask")'))
    write_project_rules(proj_dir, stem, is_main=is_main, saved_sheets=saved_sheets)
    print(f"{stem}: finished SES ({len(list(b.GetTracks()))} tracks/vias), removed {stubs} zero-length stubs, widened {widened} necks, added {stitched} GND stitching vias")


def run_drc_and_cleanup(proj_dir, stem, is_main):
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    pro_path = proj_dir / f"{stem}.kicad_pro"
    drc_path = VAL_DIR / f"{stem}-drc.json"
    erc_path = VAL_DIR / f"{stem}-erc.json"

    run_cli("sch", "erc", "--format", "json", "-o", erc_path, proj_dir / f"{stem}.kicad_sch")
    run_cli("pcb", "drc", "--format", "json", "--schematic-parity", "--refill-zones", "--save-board", "-o", drc_path, pcb_path)

    d = json.loads(drc_path.read_text())
    starved = [v for v in d.get("violations", []) if v["type"] == "starved_thermal"]
    if starved:
        saved_sheets = json.loads(pro_path.read_text()).get("sheets")
        b = p.LoadBoard(str(pcb_path))
        starved_uuids = {it["uuid"] for v in starved for it in v["items"] if "pad " in it["description"].lower()}
        # Check which SMD pads already have a routed copper track touching them
        track_pts = set()
        for t in b.GetTracks():
            if not isinstance(t, p.PCB_VIA):
                track_pts.add((t.GetStart().x, t.GetStart().y))
                track_pts.add((t.GetEnd().x, t.GetEnd().y))
        fixed = 0
        for f in b.GetFootprints():
            for a in f.Pads():
                if a.m_Uuid.AsString() in starved_uuids:
                    if a.GetAttribute() == p.PAD_ATTRIB_PTH:
                        # PTH pad: connect solid to planes so it never loses its In1.Cu GND connection!
                        a.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
                    else:
                        # SMD pad: only disconnect outer zone if already directly routed, else full connect
                        pt = a.GetPosition()
                        routed = any(abs(pt.x - tx) < 10000 and abs(pt.y - ty) < 10000 for tx, ty in track_pts)
                        a.SetLocalZoneConnection(p.ZONE_CONNECTION_NONE if routed else p.ZONE_CONNECTION_FULL)
                    fixed += 1
        if fixed:
            p.SaveBoard(str(pcb_path), b)
            pcb_path.write_text(pcb_path.read_text().replace('(layers "*.Cu")', '(layers "*.Cu" "*.Mask")'))
            write_project_rules(proj_dir, stem, is_main=is_main, saved_sheets=saved_sheets)
            run_cli("pcb", "drc", "--format", "json", "--schematic-parity", "--refill-zones", "--save-board", "-o", drc_path, pcb_path)
            d = json.loads(drc_path.read_text())
            print(f"  {stem}: resolved {fixed} starved thermal(s) safely")

    erc = json.loads(erc_path.read_text())
    erc_errs = [q for sh in erc.get("sheets", []) for q in sh.get("violations", [])]
    viols = d.get("violations", [])
    unconn = d.get("unconnected_items", [])
    parity = d.get("schematic_parity", [])
    print(f"  {stem}: ERC={len(erc_errs)}, DRC_violations={len(viols)}, unconnected={len(unconn)}, parity={len(parity)}")
    for v_item in viols[:25]:
        print("    VIOL:", v_item["type"], "|", v_item["description"], "|", [i["description"] for i in v_item.get("items", [])])
    for u_item in unconn[:15]:
        print("    UNCONN:", u_item["description"])
    for p_item in parity[:10]:
        print("    PARITY:", p_item["type"], p_item["description"])
    return len(erc_errs), len(viols), len(unconn), len(parity)


def verify_board_engineering(proj_dir, stem, is_main):
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    dru_path = proj_dir / f"{stem}.kicad_dru"
    assert dru_path.is_file() and dru_path.read_text() == DRU_TEXT, f"Missing or altered {dru_path}"

    b = p.LoadBoard(str(pcb_path))
    board_hash = sha256(pcb_path)
    fps = {f.GetReference(): f for f in b.GetFootprints()}

    # 1. Independent outward-polygon via-in-SMD-pad check
    solder_vias = via_rules.measure(b)
    assert solder_vias["vias_in_smd_pads"] == 0 and not solder_vias["offenders"], (stem, solder_vias["offenders"][:10])
    print(
        f"  {stem}: via-in-SMD-pad PASS ({solder_vias['vias']} vias, {solder_vias['smd_pads']} SMD pads, "
        f"tightest hole-to-pad={solder_vias['tightest_hole_to_smd_pad_mm']} mm >= 0.15 mm)"
    )

    # 2. Solid unbroken In1.Cu GND plane check
    in1_tracks = [t for t in b.GetTracks() if not isinstance(t, p.PCB_VIA) and t.GetLayer() == p.In1_Cu]
    non_gnd_in1 = [t.GetNetname() for t in in1_tracks if t.GetNetname() != "GND"]
    assert not non_gnd_in1, f"{stem}: non-GND tracks on In1.Cu GND plane: {non_gnd_in1[:10]}"
    in1_gnd_zones = [z for z in b.Zones() if z.GetLayer() == p.In1_Cu and z.GetNetname() == "GND"]
    assert len(in1_gnd_zones) == 1
    gnd_vias = [t for t in b.GetTracks() if isinstance(t, p.PCB_VIA) and t.GetNetname() == "GND"]
    unfilled = [xy(vi.GetPosition()) for vi in gnd_vias if not in1_gnd_zones[0].HitTestFilledArea(p.In1_Cu, vi.GetPosition())]
    assert not unfilled, f"{stem}: GND vias missing filled In1.Cu copper: {unfilled[:5]}"
    print(f"  {stem}: In1.Cu solid GND plane PASS (0 non-GND tracks, all {len(gnd_vias)} GND vias in filled copper)")

    # 3. Strict Single-Side JLCPCB PCBA verification (+ bare-copper rear test-pad audit)
    jlc_f, jlc_b, hand_f, hand_b, tp_pads = [], [], [], [], []
    for ref, f in sorted(fps.items()):
        if f.GetAttributes() & p.FP_BOARD_ONLY:
            continue
        if ref.startswith("TP"):
            assert is_main and f.IsFlipped(), f"{stem}: test point {ref} must be on B-MIX-main rear (B.Cu)"
            assert (f.GetAttributes() & p.FP_EXCLUDE_FROM_BOM) and (f.GetAttributes() & p.FP_EXCLUDE_FROM_POS_FILES), f"{ref}: must be excluded from BOM and CPL"
            for a in f.Pads():
                assert a.IsOnLayer(p.B_Cu) and a.IsOnLayer(p.B_Mask), f"{ref}: must be bare B.Cu + B.Mask"
                assert not a.IsOnLayer(p.F_Paste) and not a.IsOnLayer(p.B_Paste), f"{ref}: must have zero paste"
            tp_pads.append(ref)
            continue
        side = "B" if f.IsFlipped() else "F"
        fp_id = f.GetFPIDAsString()
        is_tht = bool(f.GetAttributes() & p.FP_THROUGH_HOLE) or any(a.GetAttribute() == p.PAD_ATTRIB_PTH for a in f.Pads())
        if is_tht:
            (hand_b if side == "B" else hand_f).append(ref)
        elif not is_main and fp_id.startswith("LED_SMD:"):
            hand_f.append(ref)  # Hand-soldered front panel LEDs on Control F.Cu
        elif is_main and ref in MAIN_HAND_SMD:
            hand_b.append(ref)  # Hand-soldered Thonk SSI2164 on Main B.Cu
        else:
            (jlc_b if side == "B" else jlc_f).append(ref)
    if is_main:
        assert len(jlc_b) == 0, f"Main PCB must be single-side JLCPCB PCBA on F.Cu only, found on B.Cu: {jlc_b}"
        # Verify every rear test pad is >= 1.00 mm edge-to-edge from all other exposed B.Cu/PTH copper
        exposed_b = []
        for r2, f2 in fps.items():
            if f2.GetAttributes() & p.FP_BOARD_ONLY:
                continue
            for a2 in f2.Pads():
                if a2.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH) or a2.IsOnLayer(p.B_Cu):
                    bb = a2.GetBoundingBox()
                    exposed_b.append((r2, p.ToMM(bb.GetX()), p.ToMM(bb.GetY()), p.ToMM(bb.GetRight()), p.ToMM(bb.GetBottom())))
        min_tp_gap = 999.0
        for tref in tp_pads:
            pad = next(iter(fps[tref].Pads()))
            bb = pad.GetBoundingBox()
            tx0, ty0, tx1, ty1 = p.ToMM(bb.GetX()), p.ToMM(bb.GetY()), p.ToMM(bb.GetRight()), p.ToMM(bb.GetBottom())
            tcx, tcy, tr = (tx0 + tx1) / 2.0, (ty0 + ty1) / 2.0, (tx1 - tx0) / 2.0
            for r2, ox0, oy0, ox1, oy1 in exposed_b:
                if r2 == tref:
                    continue
                d_edge = math.hypot(max(ox0 - tcx, 0.0, tcx - ox1), max(oy0 - tcy, 0.0, tcy - oy1)) - tr
                min_tp_gap = min(min_tp_gap, d_edge)
                assert d_edge >= 0.999, f"{tref} too close to exposed copper {r2}: {d_edge:.3f} mm < 1.00 mm"
        print(f"  {stem}: SINGLE-SIDE JLCPCB PCBA PASS (F.Cu JLCPCB SMT={len(jlc_f)}, B.Cu hand-soldered={len(hand_b)} [3x SSI2164 + 5x IDC], rear bare-copper TPs={len(tp_pads)} [min exposed-copper gap={min_tp_gap:.2f} mm >= 1.00 mm])")
    else:
        assert len(jlc_f) == 0, f"Control PCB must be single-side JLCPCB PCBA on B.Cu only, found on F.Cu: {jlc_f}"
        print(f"  {stem}: SINGLE-SIDE JLCPCB PCBA PASS (B.Cu JLCPCB SMT={len(jlc_b)}, F.Cu hand-soldered={len(hand_f)} [28 THT + 16 LEDs])")

    # 4. Mechanical envelope check
    edges = [g for g in b.GetDrawings() if g.GetLayer() == p.Edge_Cuts]
    assert len(edges) == 1 and edges[0].GetShape() == p.SHAPE_T_RECT
    a, z = edges[0].GetStart(), edges[0].GetEnd()
    x0, x1 = sorted((p.ToMM(a.x) - ORIGIN[0], p.ToMM(z.x) - ORIGIN[0]))
    y0, y1 = sorted((p.ToMM(a.y) - ORIGIN[1], p.ToMM(z.y) - ORIGIN[1]))
    assert abs((x1 - x0) - BOARD_W) < 1e-4 and abs((y1 - y0) - BOARD_H) < 1e-4 and (y1 - y0) <= 110.000001
    outside = []
    side_panel_overhang = []
    min_pad_edge = 999.0
    for f in b.GetFootprints():
        for pad in f.Pads():
            bb = pad.GetBoundingBox()
            px0, py0, px1, py1 = p.ToMM(bb.GetX()) - ORIGIN[0], p.ToMM(bb.GetY()) - ORIGIN[1], p.ToMM(bb.GetRight()) - ORIGIN[0], p.ToMM(bb.GetBottom()) - ORIGIN[1]
            g = min(px0 - x0, x1 - px1, py0 - y0, y1 - py1)
            min_pad_edge = min(min_pad_edge, g)
            if g < 0:
                outside.append((f.GetReference(), pad.GetNumber(), round(g, 4)))
        for gi in f.GraphicalItems():
            if isinstance(gi, p.PCB_SHAPE) and gi.GetLayer() in (p.F_Fab, p.B_Fab):
                bb = gi.GetBoundingBox()
                fx0, fy0, fx1, fy1 = p.ToMM(bb.GetX()) - ORIGIN[0], p.ToMM(bb.GetY()) - ORIGIN[1], p.ToMM(bb.GetRight()) - ORIGIN[0], p.ToMM(bb.GetBottom()) - ORIGIN[1]
                # Strict rail height envelope (110.00 mm) and panel width envelope (0..50.48 mm)
                g_y = min(fy0 - y0, y1 - fy1)
                if g_y < -0.001:
                    outside.append((f.GetReference(), "Fab_Y", round(g_y, 4)))
                g_x = min(fx0 - 0.0, 50.48 - fx1)
                if g_x < -0.001:
                    outside.append((f.GetReference(), "Fab_X", round(g_x, 4)))
    assert not outside, f"{stem}: outside envelope: {outside[:10]}"
    print(f"  {stem}: mechanical envelope PASS ({BOARD_W:.2f} x {BOARD_H:.2f} mm <= 110 mm, min pad-to-edge={min_pad_edge:.3f} mm" + (f", recorded panel-side corner overhang={len(side_panel_overhang)}" if side_panel_overhang else "") + ")")

    # 4b. Plated slot aspect-ratio check (JLCPCB >= 2.0x width per owner decision 41bf2fa)
    bad_slots = []
    slot_cnt = 0
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetAttribute() == p.PAD_ATTRIB_PTH:
                ds = pad.GetDrillSize()
                dx, dy = p.ToMM(ds.x), p.ToMM(ds.y)
                if abs(dx - dy) > 0.05:
                    slot_cnt += 1
                    ratio = max(dx, dy) / min(dx, dy)
                    if ratio < 2.0 - 1e-6:
                        bad_slots.append((f.GetReference(), pad.GetNumber(), round(max(dx, dy), 3), round(min(dx, dy), 3), round(ratio, 3)))
    assert not bad_slots, f"{stem}: plated slots shorter than 2.0x width: {bad_slots[:10]}"
    if slot_cnt:
        print(f"  {stem}: plated slots PASS ({slot_cnt} slots, all >= 2.0x width)")

    # 5. IC bypass verification
    bmap = BYPASS_MAP_MAIN if is_main else BYPASS_MAP_CONTROL
    byp_checks = []
    for ic_ref, pin_no, rail, cap_ref in bmap:
        ic_f, cap_f = fps[ic_ref], fps[cap_ref]
        ic_pad = next(a for a in ic_f.Pads() if a.GetNumber() == pin_no)
        cap_rail_pad = next(a for a in cap_f.Pads() if a.GetNetname() == rail)
        d = math.dist(xy(ic_pad.GetPosition()), xy(cap_rail_pad.GetPosition()))
        same_side = ic_f.IsFlipped() == cap_f.IsFlipped()
        if ic_ref not in MAIN_HAND_SMD:
            assert same_side, f"Bypass {cap_ref} not on same side as {ic_ref}"
        byp_checks.append(
            {
                "ic": ic_ref,
                "pin": pin_no,
                "rail": rail,
                "capacitor": cap_ref,
                "ic_side": "B" if ic_f.IsFlipped() else "F",
                "cap_side": "B" if cap_f.IsFlipped() else "F",
                "same_side": same_side,
                "pad_distance_mm": round(d, 3),
            }
        )
    avg_byp = sum(x["pad_distance_mm"] for x in byp_checks) / len(byp_checks)
    max_byp = max(x["pad_distance_mm"] for x in byp_checks)
    print(f"  {stem}: IC bypass PASS ({len(byp_checks)} caps, avg={avg_byp:.2f} mm, max={max_byp:.2f} mm)")

    pwr_widths = collections.defaultdict(float)
    for t in b.GetTracks():
        if not isinstance(t, p.PCB_VIA) and t.GetNetname() in POWER_NETS:
            pwr_widths[str(round(p.ToMM(t.GetWidth()), 3))] += p.ToMM(t.GetLength())
    pwr_widths = {k: round(v, 2) for k, v in sorted(pwr_widths.items())}

    report = {
        "board_sha256": board_hash,
        "copper_layers": b.GetCopperLayerCount(),
        "outline_mm": [round(x0, 4), round(y0, 4), round(x1 - x0, 4), round(y1 - y0, 4)],
        "single_side_jlcpcb_pcba": {
            "jlcpcb_smt_side": "F.Cu" if is_main else "B.Cu",
            "jlcpcb_smt_count": len(jlc_f) if is_main else len(jlc_b),
            "hand_soldered_front": hand_f,
            "hand_soldered_back": hand_b,
        },
        "solder_pad_vias": solder_vias,
        "in1_solid_gnd_plane": {"non_gnd_tracks": 0, "gnd_vias_in_filled_copper": len(gnd_vias)},
        "min_pad_to_edge_mm": round(min_pad_edge, 4),
        "outside_envelope": outside,
        "panel_side_overhang_notes": side_panel_overhang,
        "bypass_connections": byp_checks,
        "power_length_mm_by_width": pwr_widths,
    }

    if is_main:
        m12 = [t for t in b.GetDrawings() if isinstance(t, p.PCB_TEXT) and t.GetLayer() == p.B_SilkS and t.GetText() == "-12V" and t.IsMirrored()]
        assert len(m12) == 1, f"Expected 1 mirrored rear -12V label, found {len(m12)}"
        m12_xy = [round(c, 3) for c in xy(m12[0].GetPosition())]
        print(f"  {stem}: power widths={pwr_widths}, rear mirrored -12V at {m12_xy}")
        report["rear_minus12_label_mm"] = m12_xy

    (VAL_DIR / f"{stem}-layout-checks.json").write_text(json.dumps(report, indent=2) + "\n")
    return b, set(jlc_f if is_main else jlc_b)


def verify_stack_mating(b_ctrl, b_main):
    c_fps = {f.GetReference(): f for f in b_ctrl.GetFootprints()}
    m_fps = {f.GetReference(): f for f in b_main.GetFootprints()}
    max_err = 0.0
    for href in STACK_POS:
        cf, mf = c_fps[href], m_fps[href]
        assert cf.IsFlipped() and not mf.IsFlipped(), f"Stack {href} sides wrong"
        for pin_no in [str(i) for i in range(1, 17)]:
            cp = xy(next(a for a in cf.Pads() if a.GetNumber() == pin_no).GetPosition())
            mp = xy(next(a for a in mf.Pads() if a.GetNumber() == pin_no).GetPosition())
            err = math.hypot(cp[0] - mp[0], cp[1] - mp[1])
            max_err = max(max_err, err)
            assert err < 0.002, (href, pin_no, cp, mp, err)
    for mh_ref, _, _ in SPACER_HOLES:
        cp = xy(c_fps[mh_ref].GetPosition())
        mp = xy(m_fps[mh_ref].GetPosition())
        err = math.hypot(cp[0] - mp[0], cp[1] - mp[1])
        assert err < 0.002, (mh_ref, cp, mp, err)
    print(f"  STACK MATING PASS: all 64 pins across H1..H4 + {len(SPACER_HOLES)} M2.5 spacer holes align within {max_err:.5f} mm (Control B.Cu <-> Main F.Cu)")


def export_outputs(proj_dir, stem, is_main, jlc_refs):
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    sch_path = proj_dir / f"{stem}.kicad_sch"
    out_fab = OUT_ROOT / "output" / "fabrication" / stem
    out_pcba = OUT_ROOT / "output" / "jlcpcb-pcba"
    out_pdf = OUT_ROOT / "output" / "pdf"
    out_prev = OUT_ROOT / "preview"
    for d in (out_fab, out_pcba, out_pdf, out_prev):
        d.mkdir(parents=True, exist_ok=True)

    # 1. 4-layer Gerbers + Excellon drills + ZIP
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    run_cli("pcb", "export", "gerbers", "-l", layers, "-o", str(out_fab) + os.sep, pcb_path)
    run_cli(
        "pcb",
        "export",
        "drill",
        "--excellon-separate-th",
        "--excellon-oval-format",
        "alternate",
        "--generate-map",
        "--map-format",
        "pdf",
        "-o",
        str(out_fab) + os.sep,
        pcb_path,
    )
    # Remove stale A2.7/A2.8/A2.9 ZIP if present before writing A2.10 ZIP
    for old_rev in ("A2.7", "A2.8", "A2.9"):
        old_zip = OUT_ROOT / "output" / "fabrication" / f"{stem}-{old_rev}-PROTOTYPE.zip"
        if old_zip.exists():
            old_zip.unlink()
    zpath = OUT_ROOT / "output" / "fabrication" / f"{stem}-A2.10-PROTOTYPE.zip"
    exts = (".gtl", ".gbl", ".g1", ".g2", ".g3", ".g4", ".gts", ".gbs", ".gtp", ".gbp", ".gto", ".gbo", ".gm1", ".drl", ".gbr")
    files = sorted(f for f in out_fab.iterdir() if f.suffix.lower() in exts)
    assert len(files) >= 12
    with ZipFile(zpath, "w", ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, f.name)
    with ZipFile(zpath) as zf:
        assert zf.testzip() is None

    # 2. Full component placement CSV + JLCPCB single-side CPL & BOM + hand-solder BOM!
    full_pos = OUT_ROOT / "output" / f"{stem}-positions.csv"
    run_cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--exclude-dnp", "-o", full_pos, pcb_path)

    b_exp = p.LoadBoard(str(pcb_path))
    jlc_cpl = out_pcba / f"{stem}-JLCPCB-CPL-{'top' if is_main else 'bottom'}.csv"
    jlc_bom = out_pcba / f"{stem}-JLCPCB-BOM.csv"
    hand_bom = out_pcba / f"{stem}-HAND-SOLDER-BOM.csv"

    jlc_groups = collections.defaultdict(list)
    hand_groups = collections.defaultdict(list)
    worst_pad_err = {}
    with jlc_cpl.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for fp in sorted(b_exp.GetFootprints(), key=lambda q: q.GetReference()):
            if (fp.GetAttributes() & p.FP_BOARD_ONLY) or (fp.GetAttributes() & p.FP_EXCLUDE_FROM_BOM) or fp.GetReference().startswith("TP"):
                continue
            ref = fp.GetReference()
            val = fp.GetValue()
            pkg = str(fp.GetFPID().GetLibItemName())
            side_str = "bottom" if fp.IsFlipped() else "top"
            if ref in jlc_refs:
                lcsc, _ = jlc_parts.JLC.get((val, pkg), ("", ""))
                flip = -1 if fp.IsFlipped() else 1
                ours = {}
                for pad in fp.Pads():
                    if pad.GetNumber():
                        pt_p = pad.GetPosition()
                        ours.setdefault(pad.GetNumber(), []).append((flip * p.ToMM(pt_p.x), -p.ToMM(pt_p.y)))
                assert all(len(v_l) == 1 for v_l in ours.values()), f"Duplicate pad numbers on {ref}"
                ours = {k: v_l[0] for k, v_l in ours.items()}
                if lcsc in JLC_PADS:
                    theirs = JLC_PADS[lcsc]
                    assert set(theirs) == set(ours), f"Pad mismatch on {ref} ({lcsc}): {set(ours)} vs {set(theirs)}"
                    ang, cx, cy, err = _fit_jlc_pads(ours, theirs)
                    assert err < 0.50, f"Pad fit error too large on {ref} ({lcsc}): {err:.3f} mm"
                    worst_pad_err[lcsc] = max(worst_pad_err.get(lcsc, 0.0), round(err, 3))
                    mid_x, mid_y = flip * cx, cy
                else:
                    assert len(ours) == 2, f"Missing JLC_PADS template for {ref} ({val}, {pkg}, {lcsc})"
                    (x0, y0), (x1, y1) = ours["1"], ours["2"]
                    ang = round(math.degrees(math.atan2(y1 - y0, x1 - x0))) % 180
                    mid_x, mid_y = flip * ((x0 + x1) / 2.0), (y0 + y1) / 2.0
                layer = "Bottom" if fp.IsFlipped() else "Top"
                w.writerow([ref, f"{mid_x:.4f}mm", f"{mid_y:.4f}mm", layer, ang])
                jlc_groups[(val, pkg)].append(ref)
            else:
                hand_groups[(val, pkg, side_str)].append(ref)

    with jlc_bom.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "MPN", "Qty"])
        for (val, pkg), refs in sorted(jlc_groups.items()):
            lcsc, mpn = jlc_parts.JLC.get((val, pkg), ("", ""))
            w.writerow([val, ",".join(sorted(refs)), pkg, lcsc, mpn, len(refs)])

    with hand_bom.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "Side", "Qty", "Part / Note"])
        for (val, pkg, side_str), refs in sorted(hand_groups.items()):
            note = HAND_SOLDER_NOTES.get(pkg) or HAND_SOLDER_NOTES.get(val) or ""
            w.writerow([val, ",".join(sorted(refs)), pkg, side_str, len(refs), note])
        if is_main:
            w.writerow(["M2.5_10mm_Spacer", "MH1,MH2", "MountingHole_2.7mm_M2.5", "between boards", 2, "2x 10 mm M2.5 hex standoff + 4x M2.5 screws (matches 10.00 mm Samtec SQT+TW stack height)"])
    print(f"  {stem}: JLCPCB CPL pad-fit verified (max error per LCSC={worst_pad_err})")

    # 3. Assembly PDFs (front & mirrored rear) + schematic PDF
    for side in ("F", "B"):
        run_cli(
            "pcb",
            "export",
            "pdf",
            "--mode-single",
            "--black-and-white",
            "--scale",
            "0",
            "--sketch-pads-on-fab-layers",
            *(["--mirror"] if side == "B" else []),
            "-l",
            f"{side}.Fab,{side}.CrtYd,{side}.Silkscreen,Edge.Cuts",
            "-o",
            out_pdf / f"{stem}-assembly-{side}.pdf",
            pcb_path,
        )
    run_cli("sch", "export", "pdf", "-o", out_pdf / f"{stem}-schematic.pdf", sch_path)

    # 4. Copper SVG previews
    for tag, lset in [
        ("all", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,B.Silkscreen,Edge.Cuts"),
        ("F", "F.Cu,F.Silkscreen,Edge.Cuts"),
        ("In1-GND", "In1.Cu,Edge.Cuts"),
        ("In2-SIG", "In2.Cu,Edge.Cuts"),
        ("B", "B.Cu,B.Silkscreen,Edge.Cuts"),
    ]:
        run_cli("pcb", "export", "svg", "--mode-single", "--page-size-mode", "2", "-l", lset, "-o", out_prev / f"{stem}-{tag}.svg", pcb_path)

    print(f"  {stem}: exported {len(files)} fab files -> {zpath.name}, JLCPCB single-side CPL/BOM ({len(jlc_refs)} SMT), hand-solder BOM, PDFs & SVGs")
    return {
        "board_sha256": sha256(pcb_path),
        "zip": zpath.name,
        "zip_sha256": sha256(zpath),
        "file_count": len(files),
        "jlcpcb_smt_count": len(jlc_refs),
        "files": {f.name: sha256(f) for f in files},
    }


def main():
    VAL_DIR.mkdir(parents=True, exist_ok=True)
    boards = [
        (OUT_ROOT / "control", "B-MIX-control", False),
        (OUT_ROOT / "main", "B-MIX-main", True),
    ]
    for proj_dir, stem, is_main in boards:
        import_and_finish(proj_dir, stem, is_main)

    all_ok = True
    for proj_dir, stem, is_main in boards:
        e, v, u, pr = run_drc_and_cleanup(proj_dir, stem, is_main)
        if e or v or u or pr:
            all_ok = False
    if not all_ok:
        raise SystemExit("DRC/ERC/Parity/Unconnected check failed; inspect violations above before exporting.")

    loaded, jlc_sets = {}, {}
    for proj_dir, stem, is_main in boards:
        loaded[stem], jlc_sets[stem] = verify_board_engineering(proj_dir, stem, is_main)
    verify_stack_mating(loaded["B-MIX-control"], loaded["B-MIX-main"])

    fab_rec = {}
    for proj_dir, stem, is_main in boards:
        fab_rec[stem] = export_outputs(proj_dir, stem, is_main, jlc_sets[stem])
    (VAL_DIR / "fabrication-files.json").write_text(json.dumps(fab_rec, indent=2) + "\n")
    print("\nALL B:MIX SINGLE-SIDE JLCPCB PCBA CHECKS AND 4-LAYER EXPORTS PASSED!")


if __name__ == "__main__":
    main()
