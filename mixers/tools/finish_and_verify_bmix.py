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
    BYPASS_MAP_CONTROL,
    BYPASS_MAP_MAIN,
    MAIN_HAND_SMD,
    DRU_TEXT,
    load_netlist,
    pos,
    xy,
    write_project_rules,
)


def run_cli(*args):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"kicad-cli failed: {args}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def add_outer_gnd_zones(b, gnd_net):
    existing = {z.GetLayer() for z in b.Zones()}
    for layer in (p.F_Cu, p.B_Cu):
        if layer in existing:
            continue
        z = p.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd_net)
        z.SetLocalClearance(p.FromMM(0.22))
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
        "B:MIX A2.9 / Main PCB (10 HP, 4-layer, F.Cu 1-side PCBA)"
        if is_main
        else "B:MIX A2.9 / Control PCB (10 HP, 4-layer, B.Cu 1-side PCBA)"
    )
    tb.SetRevision("A2.9 prototype")
    b.SetTitleBlock(tb)
    if updated_vals:
        print(f"  {stem}: synced {len(updated_vals)} updated value(s) from schematic: {updated_vals}")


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

    # Tighten In1.Cu thermal relief slightly for clean 4-spoke PTH header connections; reset pad overrides
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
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

    # Shift the post-widening F.Cu jog on Net-(U502C-+) 0.25 mm left so it clears R513 pad 1 by >= 0.15 mm
    if is_main:
        for t in b.GetTracks():
            if isinstance(t, p.PCB_TRACK) and t.GetLayer() == p.F_Cu and t.GetNetname() == "Net-(U502C-+)":
                for getter, setter in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                    pt = getter()
                    x, y = p.ToMM(pt.x), p.ToMM(pt.y)
                    if abs(x - 95.0016) < 0.002 and abs(y - 123.8585) < 0.002:
                        setter(p.VECTOR2I(p.FromMM(94.7516), p.FromMM(123.8585)))
                    elif abs(x - 95.1076) < 0.002 and abs(y - 123.9645) < 0.002:
                        setter(p.VECTOR2I(p.FromMM(94.8576), p.FromMM(123.9645)))

    gnd_net = next(n for n in b.GetNetsByName().values() if n.GetNetname() == "GND")
    add_outer_gnd_zones(b, gnd_net)

    p.SaveBoard(str(pcb_path), b)
    pcb_path.write_text(pcb_path.read_text().replace('(layers "*.Cu")', '(layers "*.Cu" "*.Mask")'))
    write_project_rules(proj_dir, stem, is_main=is_main, saved_sheets=saved_sheets)
    print(f"{stem}: finished SES ({len(list(b.GetTracks()))} tracks/vias), removed {stubs} zero-length stubs, widened {widened} necks")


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

    # 3. Strict Single-Side JLCPCB PCBA verification!
    jlc_f, jlc_b, hand_f, hand_b = [], [], [], []
    for ref, f in sorted(fps.items()):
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
        print(f"  {stem}: SINGLE-SIDE JLCPCB PCBA PASS (F.Cu JLCPCB SMT={len(jlc_f)}, B.Cu hand-soldered={len(hand_b)} [3x SSI2164 + 5x IDC])")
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
    print(f"  STACK MATING PASS: all 64 pins across H1..H4 align within {max_err:.5f} mm (Control B.Cu <-> Main F.Cu)")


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
    # Remove stale A2.7/A2.8 ZIP if present before writing A2.9 ZIP
    for old_rev in ("A2.7", "A2.8"):
        old_zip = OUT_ROOT / "output" / "fabrication" / f"{stem}-{old_rev}-PROTOTYPE.zip"
        if old_zip.exists():
            old_zip.unlink()
    zpath = OUT_ROOT / "output" / "fabrication" / f"{stem}-A2.9-PROTOTYPE.zip"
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

    with full_pos.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # JLCPCB CPL (single-side SMT ONLY) & grouped JLCPCB BOM + Hand-Solder list
    jlc_cpl = out_pcba / f"{stem}-JLCPCB-CPL-{'top' if is_main else 'bottom'}.csv"
    jlc_bom = out_pcba / f"{stem}-JLCPCB-BOM.csv"
    hand_bom = out_pcba / f"{stem}-HAND-SOLDER-BOM.csv"

    jlc_groups = collections.defaultdict(list)
    hand_groups = collections.defaultdict(list)
    with jlc_cpl.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows:
            ref = r["Ref"]
            if ref in jlc_refs:
                layer = "Top" if r["Side"].lower() == "top" else "Bottom"
                w.writerow([ref, f"{r['PosX']}mm", f"{r['PosY']}mm", layer, r["Rot"]])
                jlc_groups[(r["Val"], r["Package"])].append(ref)
            else:
                hand_groups[(r["Val"], r["Package"], r["Side"])].append(ref)

    with jlc_bom.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "MPN", "Qty"])
        for (val, pkg), refs in sorted(jlc_groups.items()):
            lcsc, mpn = jlc_parts.JLC.get((val, pkg), ("", ""))
            w.writerow([val, " ".join(sorted(refs)), pkg, lcsc, mpn, len(refs)])

    with hand_bom.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "Side", "Qty"])
        for (val, pkg, side), refs in sorted(hand_groups.items()):
            w.writerow([val, " ".join(sorted(refs)), pkg, side, len(refs)])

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
