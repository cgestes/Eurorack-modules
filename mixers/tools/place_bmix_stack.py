#!/usr/bin/env python3
"""Place and prepare the 4-layer two-board stack for B:MIX A2.9 (Single-Side JLCPCB PCBA).

Manufacturing discipline enforced by construction:
  - B-MIX-control (4-layer, 49.08 x 110.00 mm):
      * F.Cu (hand-soldered ONLY): 28 THT panel parts + 16 front 0402 LEDs
      * B.Cu (JLCPCB single-side PCBA): ALL 168 SMD parts (7 ICs + passives/BJTs) + 4 THT stack headers H1..H4
  - B-MIX-main (4-layer, 49.08 x 110.00 mm):
      * F.Cu (JLCPCB single-side PCBA): ALL 352 JLCPCB SMD parts (14 ICs + passives/MOSFETs/bulk) + 4 THT stack sockets H1..H4
      * B.Cu (hand-soldered ONLY): 3x Thonk SSI2164 (U701, U704, U706, SOIC-16 1.27mm) + 5x rear THT IDC headers (J704..J708)

Run with KiCad's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      mixers/tools/place_bmix_stack.py
"""
from pathlib import Path
import collections
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as p

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
MIXERS = TOOLS.parent
OUT_ROOT = MIXERS / "pcb" / "B-MIX"
SHARE_FP = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

ORIGIN = (60.0, 40.0)
BOARD_X0, BOARD_Y0, BOARD_W, BOARD_H = 0.70, 9.25, 49.08, 110.00
BOARD_X1, BOARD_Y1 = BOARD_X0 + BOARD_W, BOARD_Y0 + BOARD_H

STACK_POS = {
    "H1": (11.66, 14.00),
    "H2": (11.66, 62.00),
    "H3": (23.80, 14.00),
    "H4": (23.80, 62.00),
}

SPACER_HOLES = [
    ("MH1", 29.00, 26.00),
    ("MH2", 29.00, 90.00),
]

DRU_TEXT = """(version 1)
# Keep drilled vias out of SMD solder pads (>= 0.15 mm drilled hole edge to SMD pad edge).
(rule "no_via_in_smd_pad"
  (condition "A.Type == 'Via' && B.Type == 'Pad' && B.Pad_Type == 'SMD'")
  (constraint physical_hole_clearance (min 0.15mm)))
"""

POWER_ENTRY_NETS = {"Supply_RAW_P", "Supply_RAW_N", "Net-(Q703-S)", "Net-(Q704-S)"}
POWER_RAIL_NETS = {"+12A", "-12A", "+5C"}
POWER_NETS = POWER_ENTRY_NETS | POWER_RAIL_NETS
AUDIO_SEP_CONTROL = {"OUT_L", "OUT_R"}
AUDIO_SEP_MAIN = {
    "OUT_L",
    "OUT_R",
    "DNML",
    "DNMR",
    "UPML",
    "UPMR",
    "UP_REF",
    "PK_L",
    "PK_R",
}
# High-impedance summing & compensation nets kept strictly on F.Cu (0 vias) with >= 0.35 mm spacing in DSN
FEEDBACK_F_ONLY_MAIN = {
    *[f"Net-(U{i}01A-−)" for i in range(1, 7)],
    *[f"Net-(U{i}01C-−)" for i in range(1, 7)],
    *[f"Net-(C{i}04-Pad1)" for i in range(1, 7)],
    *[f"Net-(C{i}09-Pad1)" for i in range(1, 7)],
    "Net-(U708A-−)",
    "Net-(U708B-−)",
    "Net-(U708B-+)",
    "Net-(U708C-−)",
    "Net-(U708D-−)",
    "Net-(U708D-+)",
}
# SSI2164 B.Cu -> OPA1679 F.Cu virtual-ground & VCA input nets (kept off In2.Cu, >= 0.35 mm spacing in DSN)
FEEDBACK_FB_MAIN = {
    *[f"Net-(U{i}01B-−)" for i in range(1, 7)],
    *[f"Net-(U{i}01D-−)" for i in range(1, 7)],
    *[f"Net-({u}{ch}-IN)" for u in ("U701", "U704", "U706") for ch in ("A", "B", "C", "D")],
}

# Bypass maps split by board!
BYPASS_MAP_CONTROL = [
    ("U702", "4", "+5C", "C724"),
    ("U703", "14", "+5C", "C725"),
    ("U705", "14", "+5C", "C728"),
    ("U707", "4", "+5C", "C731"),
    ("U709", "8", "+12A", "C734"),
    ("U709", "4", "-12A", "C735"),
    ("U710", "8", "+5C", "C736"),
    ("U711", "14", "+5C", "C737"),
]

BYPASS_MAP_MAIN = [
    *[(f"U{i}01", "4", "+12A", f"C{i}19") for i in range(1, 7)],
    *[(f"U{i}01", "11", "-12A", f"C{i}20") for i in range(1, 7)],
    *[(f"U{i}02", "4", "+5C", f"C{i}21") for i in range(1, 7)],
    # 3x Thonk SSI2164 on Main B.Cu: their 0603 bypass caps sit on Main F.Cu directly opposite pins 16 & 9
    # (maintaining 100% single-side JLCPCB PCBA on Main F.Cu!)
    ("U701", "16", "+12A", "C722"),
    ("U701", "9", "-12A", "C723"),
    ("U704", "16", "+12A", "C726"),
    ("U704", "9", "-12A", "C727"),
    ("U706", "16", "+12A", "C729"),
    ("U706", "9", "-12A", "C730"),
    ("U708", "4", "+12A", "C732"),
    ("U708", "11", "-12A", "C733"),
    ("U712", "1", "+12A", "C719"),
    ("U712", "3", "+5C", "C720"),
]

MAIN_HAND_SMD = {"U701", "U704", "U706"}  # Thonk SSI2164 on Main B.Cu


def v(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def pos(x, y):
    return v(x + ORIGIN[0], y + ORIGIN[1])


def xy(pt):
    return p.ToMM(pt.x) - ORIGIN[0], p.ToMM(pt.y) - ORIGIN[1]


def box_mm(bb):
    return (
        p.ToMM(bb.GetX()) - ORIGIN[0],
        p.ToMM(bb.GetY()) - ORIGIN[1],
        p.ToMM(bb.GetRight()) - ORIGIN[0],
        p.ToMM(bb.GetBottom()) - ORIGIN[1],
    )


def local_box_mm(bb):
    return (p.ToMM(bb.GetX()), p.ToMM(bb.GetY()), p.ToMM(bb.GetRight()), p.ToMM(bb.GetBottom()))


def expand(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def intersects(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def translated(b, x, y):
    return (b[0] + x, b[1] + y, b[2] + x, b[3] + y)


def fp_courtyard_local(f):
    rects = [local_box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
    if not rects:
        rects = [local_box_mm(a.GetBoundingBox()) for a in f.Pads()]
    return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))


def run_cli(*args):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"kicad-cli failed: {args}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def load_netlist(proj_dir, stem):
    sch = proj_dir / f"{stem}.kicad_sch"
    m = re.search(r'\(uuid "([^"]+)"\)', sch.read_text())
    assert m, f"No root UUID in {sch}"
    root_uuid = m.group(1)
    with tempfile.TemporaryDirectory() as td:
        xml_path = Path(td) / f"{stem}.xml"
        run_cli("sch", "export", "netlist", "--format", "kicadxml", "-o", xml_path, sch)
        root = ET.parse(xml_path).getroot()
    comps = {}
    for c in root.findall(".//components/comp"):
        ref = c.get("ref")
        sp = c.find("sheetpath")
        ts = c.findtext("tstamps").split()[0]
        comps[ref] = {
            "ref": ref,
            "val": c.findtext("value"),
            "fp": c.findtext("footprint"),
            "datasheet": c.findtext("datasheet") or "",
            "sheet": sp.get("names").strip("/"),
            "path": "/" + root_uuid + sp.get("tstamps") + ts,
            "pins": {},
        }
    nets = collections.OrderedDict()
    for net in root.findall(".//nets/net"):
        name = net.get("name")
        nodes = []
        for nd in net.findall("node"):
            r, pin = nd.get("ref"), nd.get("pin")
            comps[r]["pins"][pin] = name
            nodes.append((r, pin))
        nets[name] = nodes
    return comps, nets


def init_board(proj_dir, stem, title, comps, nets):
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.SetLayerType(p.F_Cu, p.LT_SIGNAL)
    b.SetLayerType(p.In1_Cu, p.LT_POWER)
    b.SetLayerType(p.In2_Cu, p.LT_SIGNAL)
    b.SetLayerType(p.B_Cu, p.LT_SIGNAL)
    b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    b.SetFileName(str(proj_dir / f"{stem}.kicad_pcb"))
    tb = p.TITLE_BLOCK()
    tb.SetTitle(title)
    tb.SetRevision("A2.9 prototype")
    tb.SetCompany("MODUL.ARCORE / B:MIX")
    b.SetTitleBlock(tb)

    net_items = {}
    pad_net = {}
    for name, nodes in nets.items():
        ni = p.NETINFO_ITEM(b, name)
        b.Add(ni)
        net_items[name] = ni
        for r, pin in nodes:
            pad_net[(r, pin)] = ni

    local_lib = proj_dir / "MixerLocal.pretty"
    fps = {}
    for ref, info in comps.items():
        lib, fpname = info["fp"].split(":")
        lp = local_lib if lib == "MixerLocal" else SHARE_FP / f"{lib}.pretty"
        f = p.FootprintLoad(str(lp), fpname)
        if f is None:
            raise ValueError(f"Footprint not found: {info['fp']}")
        b.Add(f)
        fps[ref] = f
        f.SetFPID(p.LIB_ID(lib, fpname))
        f.SetReference(ref)
        f.SetValue(info["val"])
        if info.get("datasheet"):
            f.SetField("Datasheet", info["datasheet"])
        f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM & ~p.FP_EXCLUDE_FROM_POS_FILES)
        f.SetPath(p.KIID_PATH(info["path"]))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        for pad in f.Pads():
            if (ref, pad.GetNumber()) in pad_net:
                pad.SetNet(pad_net[(ref, pad.GetNumber())])

    e = p.PCB_SHAPE(b)
    e.SetShape(p.SHAPE_T_RECT)
    e.SetStart(pos(BOARD_X0, BOARD_Y0))
    e.SetEnd(pos(BOARD_X1, BOARD_Y1))
    e.SetLayer(p.Edge_Cuts)
    e.SetWidth(p.FromMM(0.05))
    b.Add(e)

    # Solid unbroken GND plane on In1.Cu
    z = p.ZONE(b)
    z.SetLayer(p.In1_Cu)
    z.SetNet(net_items["GND"])
    z.SetLocalClearance(p.FromMM(0.20))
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
    return b, fps, net_items


def write_project_rules(proj_dir, stem, is_main=False, saved_sheets=None):
    pro_path = proj_dir / f"{stem}.kicad_pro"
    d = json.loads(pro_path.read_text())
    if saved_sheets:
        d["sheets"] = saved_sheets
    d.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(
        {
            "min_clearance": 0.15,
            "min_track_width": 0.15,
            "min_copper_edge_clearance": 0.30,
            "min_hole_clearance": 0.25,
            "min_via_diameter": 0.55,
            "min_via_annular_width": 0.125,
            "min_through_hole_diameter": 0.30,
            "min_silk_clearance": 0.15,
            "min_text_thickness": 0.15,
            "solder_mask_clearance": 0.05,
        }
    )
    classes = [
        {
            "name": "Default",
            "clearance": 0.15,
            "track_width": 0.15 if is_main else 0.18,
            "via_diameter": 0.60,
            "via_drill": 0.30,
            "uvia_diameter": 0.30,
            "uvia_drill": 0.10,
            "bus_width": 12,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.20,
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 2147483647,
        },
        {
            "name": "Power",
            "clearance": 0.15,
            "track_width": 0.50,
            "via_diameter": 0.60,
            "via_drill": 0.30,
            "uvia_diameter": 0.30,
            "uvia_drill": 0.10,
            "bus_width": 12,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.20,
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 1,
        },
        {
            "name": "AudioSep",
            "clearance": 0.28 if is_main else 0.35,
            "track_width": 0.15 if is_main else 0.20,
            "via_diameter": 0.60,
            "via_drill": 0.30,
            "uvia_diameter": 0.30,
            "uvia_drill": 0.10,
            "bus_width": 12,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.20,
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 2,
        },
    ]
    assignments = {n: ["Power"] for n in sorted(POWER_RAIL_NETS)}
    for n in sorted(AUDIO_SEP_MAIN if is_main else AUDIO_SEP_CONTROL):
        assignments[n] = ["AudioSep"]
    if is_main:
        classes.append(
            {
                "name": "PowerEntry",
                "clearance": 0.15,
                "track_width": 0.60,
                "via_diameter": 0.60,
                "via_drill": 0.30,
                "uvia_diameter": 0.30,
                "uvia_drill": 0.10,
                "bus_width": 12,
                "diff_pair_gap": 0.25,
                "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.20,
                "pcb_color": "rgba(0, 0, 0, 0.000)",
                "priority": 0,
            }
        )
        for n in sorted(POWER_ENTRY_NETS):
            assignments[n] = ["PowerEntry"]
    d["net_settings"] = {"classes": classes, "netclass_assignments": assignments, "meta": {"version": 4}}
    pro_path.write_text(json.dumps(d, indent=2) + "\n")
    (proj_dir / f"{stem}.kicad_dru").write_text(DRU_TEXT)


def export_clean_dsn(
    b,
    dsn_path,
    default_w_um=150,
    default_clr_um=150,
    power_nets=None,
    power_w_um=500,
    entry_nets=None,
    audio_sep_nets=None,
    audio_sep_w_um=150,
    audio_sep_clr_um=320,
    fb_f_only_nets=None,
    fb_fb_nets=None,
):
    assert p.ExportSpecctraDSN(b, str(dsn_path))
    txt = dsn_path.read_text()
    txt = txt.replace("(width 200)", f"(width {default_w_um})")
    txt = txt.replace("(width 250)", f"(width {default_w_um})")
    txt = txt.replace("(clearance 50 (type smd_smd))", f"(clearance {default_clr_um} (type smd_smd))")
    txt = txt.replace("(clearance 200)", f"(clearance {default_clr_um})")
    if power_nets or entry_nets or audio_sep_nets or fb_f_only_nets or fb_fb_nets:
        sys.path.insert(0, str(MIXERS.parent / "NLC" / "scripts"))
        from sexp import parse, dump, children, child, Atom

        doc = parse(txt.replace('(string_quote ")', ""))
        network = child(doc, "network")
        all_special = (
            set(power_nets or ())
            | set(entry_nets or ())
            | set(audio_sep_nets or ())
            | set(fb_f_only_nets or ())
            | set(fb_fb_nets or ())
        )
        present_p, present_e, present_a, present_ff, present_fb = [], [], [], [], []
        for c in children(network, "class"):
            for v_item in c:
                if not isinstance(v_item, list):
                    s_raw = str(v_item)
                    s = s_raw.strip('"')
                    if s in (power_nets or ()) and s_raw not in present_p:
                        present_p.append(s_raw)
                    elif s in (entry_nets or ()) and s_raw not in present_e:
                        present_e.append(s_raw)
                    elif s in (fb_f_only_nets or ()) and s_raw not in present_ff:
                        present_ff.append(s_raw)
                    elif s in (fb_fb_nets or ()) and s_raw not in present_fb:
                        present_fb.append(s_raw)
                    elif s in (audio_sep_nets or ()) and s_raw not in present_a:
                        present_a.append(s_raw)
            c[:] = [v_item for v_item in c if isinstance(v_item, list) or str(v_item).strip('"') not in all_special]
        template = children(network, "class")[0]
        via_name = child(child(template, "circuit"), "use_via")[1]
        if present_p:
            network.append(
                [
                    Atom("class"),
                    Atom("Power"),
                    *[Atom(n) for n in present_p],
                    [Atom("circuit"), [Atom("use_via"), via_name]],
                    [Atom("rule"), [Atom("width"), Atom(str(power_w_um))], [Atom("clearance"), Atom(str(default_clr_um))]],
                ]
            )
        if present_e:
            network.append(
                [
                    Atom("class"),
                    Atom("PowerEntry"),
                    *[Atom(n) for n in present_e],
                    [Atom("circuit"), [Atom("use_via"), via_name]],
                    [Atom("rule"), [Atom("width"), Atom("600")], [Atom("clearance"), Atom("150")]],
                ]
            )
        if present_a:
            network.append(
                [
                    Atom("class"),
                    Atom("AudioSep"),
                    *[Atom(n) for n in present_a],
                    [Atom("circuit"), [Atom("use_via"), via_name]],
                    [Atom("rule"), [Atom("width"), Atom(str(audio_sep_w_um))], [Atom("clearance"), Atom(str(audio_sep_clr_um))]],
                ]
            )
        if present_ff:
            network.append(
                [
                    Atom("class"),
                    Atom("FeedbackF"),
                    *[Atom(n) for n in present_ff],
                    [Atom("circuit"), [Atom("use_via"), via_name], [Atom("use_layer"), Atom("F.Cu")]],
                    [Atom("rule"), [Atom("width"), Atom("150")], [Atom("clearance"), Atom("320")]],
                ]
            )
        if present_fb:
            network.append(
                [
                    Atom("class"),
                    Atom("FeedbackFB"),
                    *[Atom(n) for n in present_fb],
                    [Atom("circuit"), [Atom("use_via"), via_name], [Atom("use_layer"), Atom("F.Cu"), Atom("B.Cu")]],
                    [Atom("rule"), [Atom("width"), Atom("150")], [Atom("clearance"), Atom("320")]],
                ]
            )
        txt = dump(doc).replace("(parser ", '(parser (string_quote ") ') + "\n"
    dsn_path.write_text(txt)


def place_safe_silk_text(b, txt, target_x, target_y, size, layer, search_radius=12.0):
    mask_layer = p.F_Mask if layer == p.F_SilkS else p.B_Mask
    obstacles = []
    for f in b.GetFootprints():
        for a in f.Pads():
            if a.IsOnLayer(mask_layer):
                obstacles.append(box_mm(a.GetBoundingBox()))
        for g in f.GraphicalItems():
            if g.GetLayer() == layer:
                obstacles.append(box_mm(g.GetBoundingBox()))
    for g in b.GetDrawings():
        if g.GetLayer() == layer:
            obstacles.append(box_mm(g.GetBoundingBox()))

    t = p.PCB_TEXT(b)
    t.SetText(txt)
    t.SetTextSize(v(size, size))
    t.SetTextThickness(p.FromMM(0.15))
    t.SetLayer(layer)
    t.SetMirrored(layer == p.B_SilkS)

    steps = int(search_radius / 0.5)
    cands = sorted(
        [(round(target_x + dx * 0.5, 2), round(target_y + dy * 0.5, 2)) for dx in range(-steps, steps + 1) for dy in range(-steps, steps + 1)],
        key=lambda q: math.hypot(q[0] - target_x, q[1] - target_y),
    )
    for cx, cy in cands:
        t.SetPosition(pos(cx, cy))
        bb = box_mm(t.GetBoundingBox())
        if not (bb[0] > BOARD_X0 + 0.30 and bb[1] > BOARD_Y0 + 0.30 and bb[2] < BOARD_X1 - 0.30 and bb[3] < BOARD_Y1 - 0.30):
            continue
        if any(intersects(expand(bb, 0.22), o) for o in obstacles):
            continue
        b.Add(t)
        return (cx, cy)
    raise RuntimeError(f"No clear silkscreen spot for '{txt}' near ({target_x}, {target_y}) on {b.GetLayerName(layer)}")


def notch_alpha_courtyards(local_lib):
    """Use accurate IPC-7351B high-density (0.15 mm) notched courtyards on Alpha_T18_single & dual (pads/drills/Fab unchanged)."""
    fp_s = local_lib / "Alpha_T18_single.kicad_mod"
    lines_s = [l for l in fp_s.read_text().splitlines() if '(layer "F.CrtYd")' not in l]
    cy_s = [
        ' (fp_line (start -8.53 -3.53)(end -6.65 -3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 -3.53)(end -6.65 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 -4.90)(end -1.05 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 -4.90)(end -1.05 -6.15)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 -6.15)(end 1.05 -6.15)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 -6.15)(end 1.05 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 -4.90)(end 5.00 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 5.00 -4.90)(end 5.00 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 5.00 4.90)(end 1.05 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 4.90)(end 1.05 6.15)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 6.15)(end -1.05 6.15)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 6.15)(end -1.05 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 4.90)(end -6.65 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 4.90)(end -6.65 3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 3.53)(end -8.53 3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -8.53 3.53)(end -8.53 -3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
    ]
    fp_s.write_text("\n".join(lines_s[:-1] + cy_s + [lines_s[-1]]) + "\n")

    fp_d = local_lib / "Alpha_T18_dual.kicad_mod"
    lines_d = [l for l in fp_d.read_text().splitlines() if '(layer "F.CrtYd")' not in l]
    cy_d = [
        ' (fp_line (start -11.03 -3.53)(end -6.65 -3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 -3.53)(end -6.65 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 -4.90)(end -1.05 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 -4.90)(end -1.05 -6.10)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 -6.10)(end 1.05 -6.10)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 -6.10)(end 1.05 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 -4.90)(end 5.00 -4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 5.00 -4.90)(end 5.00 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 5.00 4.90)(end 1.05 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 4.90)(end 1.05 6.10)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start 1.05 6.10)(end -1.05 6.10)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 6.10)(end -1.05 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -1.05 4.90)(end -6.65 4.90)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 4.90)(end -6.65 3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -6.65 3.53)(end -11.03 3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
        ' (fp_line (start -11.03 3.53)(end -11.03 -3.53)(stroke(width 0.05)(type default))(layer "F.CrtYd"))',
    ]
    fp_d.write_text("\n".join(lines_d[:-1] + cy_d + [lines_d[-1]]) + "\n")


def add_locked_track(b, net_item, layer, x1, y1, x2, y2, width_mm):
    t = p.PCB_TRACK(b)
    t.SetNet(net_item)
    t.SetLayer(layer)
    t.SetStart(pos(x1, y1))
    t.SetEnd(pos(x2, y2))
    t.SetWidth(p.FromMM(width_mm))
    t.SetLocked(True)
    b.Add(t)
    return t


def add_locked_via(b, net_item, x, y, dia_mm=0.60, drill_mm=0.30):
    via = p.PCB_VIA(b)
    via.SetNet(net_item)
    via.SetPosition(pos(x, y))
    via.SetWidth(p.FromMM(dia_mm))
    via.SetDrill(p.FromMM(drill_mm))
    via.SetViaType(p.VIATYPE_THROUGH)
    via.SetLocked(True)
    b.Add(via)
    return via


def center_place_footprint(f, side, target_cx, target_cy, angle):
    if (side == "B") != f.IsFlipped():
        f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(v(0, 0))
    f.SetOrientationDegrees(angle)
    fabs = [local_box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_Fab, p.B_Fab)]
    if fabs:
        fb = (min(r[0] for r in fabs), min(r[1] for r in fabs), max(r[2] for r in fabs), max(r[3] for r in fabs))
    else:
        fb = fp_courtyard_local(f)
    cx = (fb[0] + fb[2]) / 2.0
    cy = (fb[1] + fb[3]) / 2.0
    px, py = round(target_cx - cx, 3), round(target_cy - cy, 3)
    f.SetPosition(pos(px, py))
    return px, py


def place_single_side_smd_engine(
    b,
    fps,
    comps,
    nets,
    net_items,
    occ,
    placed,
    placements,
    smt_side,
    bypass_map,
    crit_order,
    stem,
    anchor_targets=None,
    locked_from_swap=None,
    sensitive_nets=None,
    planned_vias_init=None,
):
    """Place ALL remaining SMD strictly on ONE side (`smt_side`: 'F' or 'B') for single-side JLCPCB PCBA!

    Places bypass caps immediately at their IC supply pin (or directly opposite for B.Cu hand-soldered SSI2164),
    then places remaining SMD via critical-first topological BFS + pairwise same-footprint HPWL swap optimizer,
    then adds direct locked bypass routes and safe locked GND return vias.
    """
    anchor_targets = anchor_targets or {}
    locked_from_swap = set(locked_from_swap or ())
    sensitive_nets = set(sensitive_nets or ())
    # Keep SMT component courtyards >= 1.40 mm from left/right edges and >= 1.20 mm from top/bottom (claude NE-9)
    bounds = (BOARD_X0 + 1.40, BOARD_Y0 + 1.20, BOARD_X1 - 1.40, BOARD_Y1 - 1.20)

    def record(ref, side, x, y, angle, margin=0.06):
        f = fps[ref]
        placed[ref] = (x, y, side, angle)
        placements[ref] = {"x": round(x, 4), "y": round(y, 4), "rotation": angle, "side": side}
        cy = [box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
        if not cy:
            cy = [box_mm(a.GetBoundingBox()) for a in f.Pads()]
        cb = (min(r[0] for r in cy), min(r[1] for r in cy), max(r[2] for r in cy), max(r[3] for r in cy))
        occ[side].append(expand(cb, margin))
        other = "B" if side == "F" else "F"
        for pad in f.Pads():
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                occ[other].append(expand(box_mm(pad.GetBoundingBox()), 0.22))

    def can_place(ref, side, x, y, ang, pad_clearance=0.08):
        f = fps[ref]
        if (side == "B") != f.IsFlipped():
            f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(v(0, 0))
        f.SetOrientationDegrees(ang)
        shape = expand(fp_courtyard_local(f), pad_clearance)
        bb = translated(shape, x, y)
        if bb[0] < bounds[0] or bb[1] < bounds[1] or bb[2] > bounds[2] or bb[3] > bounds[3]:
            return False
        if any(intersects(bb, o) for o in occ[side]):
            return False
        return True

    # 1. Place all bypass caps on `smt_side` immediately adjacent to their exact IC supply pin!
    bypass_records = []
    for ic_ref, pin_no, rail, cap_ref in bypass_map:
        ic_side = placed[ic_ref][2]
        ic_pad = next(a for a in fps[ic_ref].Pads() if a.GetNumber() == pin_no)
        assert ic_pad.GetNetname() == rail, (ic_ref, pin_no, ic_pad.GetNetname(), rail)
        ix, iy = xy(ic_pad.GetPosition())
        cap_f = fps[cap_ref]
        best = None
        for r_ring in (2.0, 3.5, 5.5, 8.5, 14.0):
            if best is not None:
                break
            steps = int(r_ring / 0.25)
            for dx_i in range(-steps, steps + 1):
                for dy_i in range(-steps, steps + 1):
                    cx = round(ix + dx_i * 0.25, 3)
                    cy = round(iy + dy_i * 0.25, 3)
                    if math.hypot(cx - ix, cy - iy) > r_ring + 0.3:
                        continue
                    for ang in (0, 90, 180, 270):
                        if not can_place(cap_ref, smt_side, cx, cy, ang, pad_clearance=0.06):
                            continue
                        cap_f.SetPosition(pos(cx, cy))
                        rail_pad = next(a for a in cap_f.Pads() if a.GetNetname() == rail)
                        gnd_pad = next(a for a in cap_f.Pads() if a.GetNetname() == "GND")
                        rx, ry = xy(rail_pad.GetPosition())
                        gx, gy = xy(gnd_pad.GetPosition())
                        d_rail = math.hypot(rx - ix, ry - iy)
                        d_gnd = math.hypot(gx - ix, gy - iy)
                        score = d_rail + 0.05 * abs(d_gnd - (d_rail + 1.4))
                        if best is None or score < best[0]:
                            best = (score, cx, cy, ang, d_rail, (rx, ry), (gx, gy))
        assert best is not None, f"Could not place bypass cap {cap_ref} near {ic_ref}.{pin_no} on {smt_side}"
        _, cx, cy, ang, d_rail, (rx, ry), (gx, gy) = best
        if (smt_side == "B") != cap_f.IsFlipped():
            cap_f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        cap_f.SetOrientationDegrees(ang)
        cap_f.SetPosition(pos(cx, cy))
        record(cap_ref, smt_side, cx, cy, ang, margin=0.06)
        bypass_records.append(
            {
                "ic": ic_ref,
                "pin": pin_no,
                "rail": rail,
                "capacitor": cap_ref,
                "ic_side": ic_side,
                "cap_side": smt_side,
                "same_side": ic_side == smt_side,
                "ic_pad_mm": [round(ix, 4), round(iy, 4)],
                "cap_rail_pad_mm": [round(rx, 4), round(ry, 4)],
                "cap_gnd_pad_mm": [round(gx, 4), round(gy, 4)],
                "supply_pad_distance_mm": round(d_rail, 4),
            }
        )

    # 2. Critical-first topological BFS placement strictly on `smt_side`!
    sig_peers = collections.defaultdict(set)
    ref_net_peers = collections.defaultdict(list)
    for net_name, nodes in nets.items():
        if net_name in POWER_NETS or net_name == "GND" or net_name.startswith("unconnected-"):
            continue
        refs_in_net = {r for r, _ in nodes}
        for r in refs_in_net:
            sig_peers[r].update(refs_in_net - {r})
            for pr in refs_in_net:
                if pr != r:
                    ref_net_peers[r].append((pr, net_name))

    remaining_set = {r for r in fps if r not in placed}

    def part_area(ref):
        f = fps[ref]
        f.SetPosition(v(0, 0))
        f.SetOrientationDegrees(0)
        c = fp_courtyard_local(f)
        return (c[2] - c[0]) * (c[3] - c[1])

    area_cache = {r: part_area(r) for r in remaining_set}
    crit_tier = {r: (tier, idx) for tier, group in enumerate(crit_order) for idx, r in enumerate(group)}

    xs = [round(BOARD_X0 + 0.70 + i * 0.50, 3) for i in range(int((BOARD_W - 1.40) / 0.50) + 1)]
    ys = [round(BOARD_Y0 + 0.70 + j * 0.50, 3) for j in range(int((BOARD_H - 1.40) / 0.50) + 1)]
    grid = [(x, y) for x in xs for y in ys]

    def target_for(ref):
        if ref in anchor_targets:
            return anchor_targets[ref]
        pts = []
        for peer, nm in ref_net_peers[ref]:
            if peer not in placed:
                continue
            w = 3.0 if peer.startswith("U") else (2.5 if peer.startswith(("H", "J", "SW", "RV", "D")) else 1.5)
            if nm in sensitive_nets:
                w *= 10.0
            for pad in fps[peer].Pads():
                if pad.GetNetname() == nm:
                    px, py = xy(pad.GetPosition())
                    pts.append((px, py, w))
        if pts:
            wt = sum(q[2] for q in pts)
            return sum(q[0] * q[2] for q in pts) / wt, sum(q[1] * q[2] for q in pts) / wt
        sh = comps[ref]["sheet"]
        if sh.startswith("Channel_"):
            ch = int(sh.split("_")[1])
            return 25.0, 18.0 + 16.0 * (ch - 1)
        return 25.0, 64.0

    while remaining_set:
        def dyn_key(r):
            if r in crit_tier:
                t, idx = crit_tier[r]
                placed_cnt = sum(1 for pr in sig_peers[r] if pr in placed)
                return (t, -placed_cnt, idx, r)
            placed_cnt = sum(1 for pr in sig_peers[r] if pr in placed)
            ic_touch = 0 if any(pr in placed and pr.startswith(("U", "H", "J", "SW", "RV")) for pr in sig_peers[r]) else 1
            big = 0 if area_cache[r] > 8.0 else 1
            return (10 + big, ic_touch, -placed_cnt, -area_cache[r], r)

        ref = min(remaining_set, key=dyn_key)
        remaining_set.remove(ref)
        tx, ty = target_for(ref)
        f = fps[ref]

        chosen = None
        for radius in (4.5, 9.0, 16.0, 28.0, 50.0, 130.0):
            if chosen is not None:
                break
            cands = [(abs(x - tx) + abs(y - ty), x, y) for (x, y) in grid if abs(x - tx) <= radius and abs(y - ty) <= radius]
            cands.sort()
            for ang in (0, 90, 180, 270):
                if (smt_side == "B") != f.IsFlipped():
                    f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
                f.SetPosition(v(0, 0))
                f.SetOrientationDegrees(ang)
                shape = expand(fp_courtyard_local(f), 0.14)
                for dist, x, y in cands:
                    if chosen is not None and dist >= chosen[0]:
                        break
                    bb = translated(shape, x, y)
                    if bb[0] < bounds[0] or bb[1] < bounds[1] or bb[2] > bounds[2] or bb[3] > bounds[3]:
                        continue
                    if any(intersects(bb, o) for o in occ[smt_side]):
                        continue
                    # Pad-level orientation score
                    orient_pen = 0.0
                    f.SetPosition(pos(x, y))
                    for pad in f.Pads():
                        nm = pad.GetNetname()
                        if nm in POWER_NETS or nm == "GND" or not nm or nm.startswith("unconnected-"):
                            continue
                        px, py = xy(pad.GetPosition())
                        for pr, pnm in ref_net_peers[ref]:
                            if pnm == nm and pr in placed:
                                for pp in fps[pr].Pads():
                                    if pp.GetNetname() == nm:
                                        q = xy(pp.GetPosition())
                                        orient_pen += 0.05 * (abs(px - q[0]) + abs(py - q[1]))
                    score = dist + orient_pen
                    if chosen is None or score < chosen[0]:
                        chosen = (score, x, y, ang)
                    break
        if chosen is None:
            raise RuntimeError(f"Failed to place {ref} on {smt_side} of {stem} (target={tx:.1f},{ty:.1f})")
        _, x, y, ang = chosen
        if (smt_side == "B") != f.IsFlipped():
            f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(ang)
        f.SetPosition(pos(x, y))
        record(ref, smt_side, x, y, ang, margin=0.06)

    # 3. Fast pairwise same-footprint HPWL swap optimizer on `smt_side`
    bypass_set = {cap for _, _, _, cap in bypass_map}
    swappable = collections.defaultdict(list)
    for r in fps:
        if r in bypass_set or r in locked_from_swap or placed[r][2] != smt_side or r.startswith(("U", "H", "J", "SW", "RV")):
            continue
        if comps[r]["fp"].startswith("LED_SMD"):
            continue
        swappable[comps[r]["fp"]].append(r)

    def net_hpwl(net_name):
        pts = [xy(next(a for a in fps[r].Pads() if a.GetNumber() == pin).GetPosition()) for r, pin in nets[net_name] if r in placed]
        if len(pts) < 2:
            return 0.0
        xs_n = [q[0] for q in pts]
        ys_n = [q[1] for q in pts]
        mult = 8.0 if net_name in sensitive_nets else 1.0
        return mult * ((max(xs_n) - min(xs_n)) + (max(ys_n) - min(ys_n)))

    ref_sig_nets = {
        r: {nm for nm in comps[r]["pins"].values() if nm not in POWER_NETS and nm != "GND" and not nm.startswith("unconnected-")}
        for r in fps
    }
    swaps = 0
    for _pass in range(3):
        improved = 0
        for group in swappable.values():
            if len(group) < 2:
                continue
            for i in range(len(group)):
                a = group[i]
                ax, ay, _, aang = placed[a]
                for j in range(i + 1, len(group)):
                    b_ref = group[j]
                    bx, by, _, bang = placed[b_ref]
                    if aang % 180 != bang % 180:
                        continue
                    affected = ref_sig_nets[a] | ref_sig_nets[b_ref]
                    if not affected:
                        continue
                    before = sum(net_hpwl(nm) for nm in affected)
                    fps[a].SetPosition(pos(bx, by)); fps[a].SetOrientationDegrees(bang)
                    fps[b_ref].SetPosition(pos(ax, ay)); fps[b_ref].SetOrientationDegrees(aang)
                    after = sum(net_hpwl(nm) for nm in affected)
                    if after < before - 0.5:
                        placed[a] = (bx, by, smt_side, bang)
                        placed[b_ref] = (ax, ay, smt_side, aang)
                        placements[a]["x"], placements[a]["y"], placements[a]["rotation"] = round(bx, 4), round(by, 4), bang
                        placements[b_ref]["x"], placements[b_ref]["y"], placements[b_ref]["rotation"] = round(ax, 4), round(ay, 4), aang
                        ax, ay, aang = bx, by, bang
                        swaps += 1
                        improved += 1
                    else:
                        fps[a].SetPosition(pos(ax, ay)); fps[a].SetOrientationDegrees(aang)
                        fps[b_ref].SetPosition(pos(bx, by)); fps[b_ref].SetOrientationDegrees(bang)
        if not improved:
            break
    tot_hpwl = sum(net_hpwl(nm) for nm in nets if nm not in POWER_NETS and nm != "GND" and not nm.startswith("unconnected-"))
    print(f"  {stem}: single-side ({smt_side}.Cu) BFS + {swaps} swaps -> total signal HPWL = {tot_hpwl:.1f} mm")

    # 4. Locked direct bypass routes & safe locked GND return vias (>= 0.25 mm from any SMD pad!)
    all_smd_pads, all_pth_pads = [], []
    for f in b.GetFootprints():
        for a in f.Pads():
            bb = box_mm(a.GetBoundingBox())
            if a.GetAttribute() in (p.PAD_ATTRIB_SMD, p.PAD_ATTRIB_CONN):
                all_smd_pads.append(bb)
            else:
                all_pth_pads.append(bb)

    planned_vias = list(planned_vias_init or ())

    def via_is_safe(vx, vy):
        if not (BOARD_X0 + 0.7 < vx < BOARD_X1 - 0.7 and BOARD_Y0 + 0.7 < vy < BOARD_Y1 - 0.7):
            return False
        via_r = 0.30
        for bb in all_smd_pads:
            dx = max(bb[0] - vx, 0.0, vx - bb[2])
            dy = max(bb[1] - vy, 0.0, vy - bb[3])
            if math.hypot(dx, dy) - via_r < 0.22:
                return False
        for bb in all_pth_pads:
            dx = max(bb[0] - vx, 0.0, vx - bb[2])
            dy = max(bb[1] - vy, 0.0, vy - bb[3])
            if math.hypot(dx, dy) - via_r < 0.35:
                return False
        for px, py in planned_vias:
            if math.hypot(vx - px, vy - py) < 0.95:
                return False
        return True

    def segment_clears_other_pads(side, net_name, x1, y1, x2, y2, half_w=0.15, clr=0.20):
        margin = half_w + clr
        for f in b.GetFootprints():
            for a in f.Pads():
                if a.GetNetname() == net_name:
                    continue
                if side == "F" and not a.IsOnLayer(p.F_Cu):
                    continue
                if side == "B" and not a.IsOnLayer(p.B_Cu):
                    continue
                bb = expand(box_mm(a.GetBoundingBox()), margin)
                if max(x1, x2) < bb[0] or min(x1, x2) > bb[2] or max(y1, y2) < bb[1] or min(y1, y2) > bb[3]:
                    continue
                for k in range(11):
                    t = k / 10.0
                    sx, sy = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
                    if bb[0] <= sx <= bb[2] and bb[1] <= sy <= bb[3]:
                        return False
        return True

    layer = p.F_Cu if smt_side == "F" else p.B_Cu
    locked_routes, locked_vias = 0, 0
    for rec in bypass_records:
        ix, iy = rec["ic_pad_mm"]
        rx, ry = rec["cap_rail_pad_mm"]
        gx, gy = rec["cap_gnd_pad_mm"]
        rail = rec["rail"]
        if rec["same_side"] and segment_clears_other_pads(smt_side, rail, ix, iy, rx, ry):
            add_locked_track(b, net_items[rail], layer, ix, iy, rx, ry, 0.30)
            rec["direct_locked_route"] = True
            locked_routes += 1
        elif not rec["same_side"]:
            # Opposite-side bypass (SSI2164 on B.Cu <-> bypass cap on F.Cu): drop a dedicated local supply via
            # right beside the IC supply pin so the bypass loop stays <= 2.5 mm instead of detouring (mixer NE-2)!
            best_rv = None
            ic_layer = p.B_Cu if smt_side == "F" else p.F_Cu
            ic_side_ch = "B" if smt_side == "F" else "F"
            for dx_i in range(-10, 11):
                for dy_i in range(-10, 11):
                    vx, vy = round(ix + dx_i * 0.25, 3), round(iy + dy_i * 0.25, 3)
                    d_ic = math.hypot(vx - ix, vy - iy)
                    d_cp = math.hypot(vx - rx, vy - ry)
                    if d_ic < 0.70 or d_ic > 2.20 or d_cp > 2.40:
                        continue
                    if (
                        via_is_safe(vx, vy)
                        and segment_clears_other_pads(ic_side_ch, rail, ix, iy, vx, vy)
                        and segment_clears_other_pads(smt_side, rail, rx, ry, vx, vy)
                    ):
                        sc = d_ic + d_cp
                        if best_rv is None or sc < best_rv[0]:
                            best_rv = (sc, vx, vy)
            if best_rv:
                _, vx, vy = best_rv
                add_locked_via(b, net_items[rail], vx, vy, 0.60, 0.30)
                add_locked_track(b, net_items[rail], ic_layer, ix, iy, vx, vy, 0.30)
                add_locked_track(b, net_items[rail], layer, rx, ry, vx, vy, 0.30)
                planned_vias.append((vx, vy))
                rec["direct_locked_route"] = True
                rec["rail_via_mm"] = [vx, vy]
                locked_routes += 1
            else:
                rec["direct_locked_route"] = False
        else:
            rec["direct_locked_route"] = False
        best_v = None
        for dx_i in range(-12, 13):
            for dy_i in range(-12, 13):
                vx, vy = round(gx + dx_i * 0.25, 3), round(gy + dy_i * 0.25, 3)
                d = math.hypot(vx - gx, vy - gy)
                if d < 0.65 or d > 2.80:
                    continue
                if via_is_safe(vx, vy) and segment_clears_other_pads(smt_side, "GND", gx, gy, vx, vy):
                    if best_v is None or d < best_v[0]:
                        best_v = (d, vx, vy)
        if best_v:
            _, vx, vy = best_v
            add_locked_via(b, net_items["GND"], vx, vy, 0.60, 0.30)
            add_locked_track(b, net_items["GND"], layer, gx, gy, vx, vy, 0.30)
            planned_vias.append((vx, vy))
            rec["gnd_via_mm"] = [vx, vy]
            locked_vias += 1
        else:
            rec["gnd_via_mm"] = None

    # 5. Also add locked local GND vias at bulk caps, stability caps, and IC GND pins (mixer NE-2 & claude NE-6)
    extra_gnd_refs = {
        "C712", "C713", "C714", "C715", "C716", "C717", "C718", "C721",
        "U701", "U704", "U706", "U708", "U702", "U703", "U705", "U707", "U709", "U710", "U711",
        *[f"U{i}01" for i in range(1, 7)],
        *[f"U{i}02" for i in range(1, 7)],
        *[f"C{i}04" for i in range(1, 7)],
        *[f"C{i}09" for i in range(1, 7)],
    }
    for ref in sorted(extra_gnd_refs):
        if ref not in fps:
            continue
        f_g = fps[ref]
        f_side = "B" if f_g.IsFlipped() else "F"
        f_layer = p.B_Cu if f_side == "B" else p.F_Cu
        for pad in f_g.Pads():
            if pad.GetNetname() != "GND" or pad.GetAttribute() != p.PAD_ATTRIB_SMD:
                continue
            gx, gy = xy(pad.GetPosition())
            if any(math.hypot(gx - px, gy - py) < 1.8 for px, py in planned_vias):
                continue
            best_v = None
            for dx_i in range(-10, 11):
                for dy_i in range(-10, 11):
                    vx, vy = round(gx + dx_i * 0.25, 3), round(gy + dy_i * 0.25, 3)
                    d = math.hypot(vx - gx, vy - gy)
                    if d < 0.70 or d > 2.40:
                        continue
                    if via_is_safe(vx, vy) and segment_clears_other_pads(f_side, "GND", gx, gy, vx, vy):
                        if best_v is None or d < best_v[0]:
                            best_v = (d, vx, vy)
            if best_v:
                _, vx, vy = best_v
                add_locked_via(b, net_items["GND"], vx, vy, 0.60, 0.30)
                add_locked_track(b, net_items["GND"], f_layer, gx, gy, vx, vy, 0.25)
                planned_vias.append((vx, vy))
                locked_vias += 1

    return bypass_records, locked_routes, locked_vias


def add_spacer_holes(b, occ):
    """Add two matched M2.5 mounting/spacer holes (board-only, excluded from BOM/POS/parity)."""
    mh_lib = SHARE_FP / "MountingHole.pretty"
    for ref, mx, my in SPACER_HOLES:
        mf = p.FootprintLoad(str(mh_lib), "MountingHole_2.7mm_M2.5")
        assert mf is not None, "Missing MountingHole_2.7mm_M2.5"
        b.Add(mf)
        mf.SetFPID(p.LIB_ID("MountingHole", "MountingHole_2.7mm_M2.5"))
        mf.SetReference(ref)
        mf.SetValue("M2.5_10mm_Spacer")
        mf.SetAttributes(mf.GetAttributes() | p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
        mf.Reference().SetVisible(False)
        mf.Value().SetVisible(False)
        mf.SetPosition(pos(mx, my))
        # Reserve 2.85 mm radius keepout on BOTH faces for 5.0-5.5 mm hex standoff / screw head
        kb = (mx - 2.85, my - 2.85, mx + 2.85, my + 2.85)
        occ["F"].append(kb)
        occ["B"].append(kb)


def place_control_board():
    proj_dir = OUT_ROOT / "control"
    stem = "B-MIX-control"
    comps, nets = load_netlist(proj_dir, stem)
    b, fps, net_items = init_board(proj_dir, stem, "B:MIX A2.9 / Control PCB (10 HP, 4-layer, B.Cu 1-side PCBA)", comps, nets)

    # In A2.9 J703 moved 2.30 mm left to x=28.05 mm, so RV601 and RV701 sit straight at 0 deg with zero overlap!
    ctrl_angles = {}
    occ = {"F": [], "B": []}
    placed = {}
    placements = {}

    def record_fixed(ref, side, x, y, ang, margin=0.06):
        f = fps[ref]
        placed[ref] = (x, y, side, ang)
        placements[ref] = {"x": round(x, 4), "y": round(y, 4), "rotation": ang, "side": side}
        cy = [box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
        if not cy:
            cy = [box_mm(a.GetBoundingBox()) for a in f.Pads()]
        cb = (min(r[0] for r in cy), min(r[1] for r in cy), max(r[2] for r in cy), max(r[3] for r in cy))
        occ[side].append(expand(cb, margin))
        other = "B" if side == "F" else "F"
        for pad in f.Pads():
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                occ[other].append(expand(box_mm(pad.GetBoundingBox()), 0.25))

    # 1. Fixed F.Cu panel controls (28 THT) + 16 hand-soldered front 0402 LEDs
    with (MIXERS / "kicad" / "Panel-map.csv").open(encoding="utf-8") as f:
        panel_rows = [r for r in csv.DictReader(f) if r["module"] == "B-MIX"]
    for row in panel_rows:
        refs = row["symbol_refs"].split()
        x, y = float(row["x_mm"]), float(row["y_mm"])
        if len(refs) == 2:
            for idx, ref in enumerate(refs):
                yy = round(y + (-0.55 if idx == 0 else 0.55), 3)
                fps[ref].SetOrientationDegrees(0)
                fps[ref].SetPosition(pos(x, yy))
                record_fixed(ref, "F", x, yy, 0, margin=0.05)
        else:
            ref = refs[0]
            ang = ctrl_angles.get(ref, 0)
            fps[ref].SetOrientationDegrees(ang)
            fps[ref].SetPosition(pos(x, y))
            record_fixed(ref, "F", x, y, ang, margin=0.05)

    # 2. Fixed B.Cu stack headers H1..H4 (1x16 P2.00mm vertical, pin 1..16 downward +Y!)
    for href, (x, y) in STACK_POS.items():
        fp = fps[href]
        fp.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(pos(x, y))
        p1y = xy(next(a for a in fp.Pads() if a.GetNumber() == "1").GetPosition())[1]
        p2y = xy(next(a for a in fp.Pads() if a.GetNumber() == "2").GetPosition())[1]
        if p2y < p1y:
            fp.SetOrientationDegrees((fp.GetOrientationDegrees() + 180) % 360)
            fp.SetPosition(pos(x, y))
        p1_xy = xy(next(a for a in fp.Pads() if a.GetNumber() == "1").GetPosition())
        p16_xy = xy(next(a for a in fp.Pads() if a.GetNumber() == "16").GetPosition())
        assert abs(p1_xy[0] - x) < 0.01 and abs(p1_xy[1] - y) < 0.01, (href, p1_xy, (x, y))
        assert abs(p16_xy[1] - (y + 30.0)) < 0.01, (href, p16_xy, y + 30.0)
        record_fixed(href, "B", x, y, fp.GetOrientationDegrees(), margin=0.10)

    # 2b. Matched M2.5 spacer holes (shared X/Y with Main PCB for 10 mm M2.5 standoffs)
    add_spacer_holes(b, occ)

    # 3. Auto-place the 7 Control ICs cleanly on B.Cu right near their connected panel hardware!
    ic_targets = [
        ("U709", 40.5, 106.0),  # OPA1688 Headphones (near RV701 & J703!)
        ("U710", 23.0, 102.0),  # LM2903B Peak Comp (near meterL/R & H4!)
        ("U711", 16.0, 100.0),  # 74HC14 Peak Hold (near meterL/R!)
        ("U703", 32.5, 34.0),   # 74HC14 Mute Ch 1-3 (between SW101-301 and RV101-301!)
        ("U705", 32.5, 82.0),   # 74HC14 Mute Ch 4-6 (between SW401-601 and RV401-601!)
        ("U702", 32.5, 50.0),   # TLV9064 Meter Ch 1-4
        ("U707", 32.5, 96.0),   # TLV9064 Meter Ch 5-6 + Main
    ]
    bounds = (BOARD_X0 + 1.40, BOARD_Y0 + 1.20, BOARD_X1 - 1.40, BOARD_Y1 - 1.20)
    xs = [round(BOARD_X0 + 0.70 + i * 0.50, 3) for i in range(int((BOARD_W - 1.40) / 0.50) + 1)]
    ys = [round(BOARD_Y0 + 0.70 + j * 0.50, 3) for j in range(int((BOARD_H - 1.40) / 0.50) + 1)]
    grid = [(x, y) for x in xs for y in ys]

    for ic_ref, tx, ty in ic_targets:
        f = fps[ic_ref]
        f.Flip(v(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        chosen = None
        cands = sorted(((abs(x - tx) + abs(y - ty), x, y) for x, y in grid))
        for ang in (0, 90):
            f.SetPosition(v(0, 0))
            f.SetOrientationDegrees(ang)
            shape = expand(fp_courtyard_local(f), 0.15)
            for dist, x, y in cands:
                if chosen is not None and dist >= chosen[0]:
                    break
                bb = translated(shape, x, y)
                if bb[0] < bounds[0] or bb[1] < bounds[1] or bb[2] > bounds[2] or bb[3] > bounds[3]:
                    continue
                if any(intersects(bb, o) for o in occ["B"]):
                    continue
                chosen = (dist, x, y, ang)
                break
        assert chosen is not None, f"Could not place Control IC {ic_ref} on B.Cu"
        _, x, y, ang = chosen
        f.SetOrientationDegrees(ang)
        f.SetPosition(pos(x, y))
        record_fixed(ic_ref, "B", x, y, ang, margin=0.08)

    # 4. Place all remaining 161 Control SMD parts STRICTLY on B.Cu (single-side JLCPCB PCBA!)
    crit_ctrl = [
        ["C707", "C708", "R747", "R750", "R745", "R746", "R748", "R749", "R751"],  # Headphones
        [f"C{i}02" for i in range(1, 7)] + [f"C{i}07" for i in range(1, 7)],       # 1206 AC caps
    ]
    byp_ctrl, lr_c, lv_c = place_single_side_smd_engine(
        b, fps, comps, nets, net_items, occ, placed, placements, "B", BYPASS_MAP_CONTROL, crit_ctrl, stem
    )

    # Verify strict single-side PCBA on Control: NO SMD on F.Cu except the 16 hand-soldered front LEDs!
    for r, info in placements.items():
        if info["side"] == "F" and not comps[r]["fp"].startswith(("MixerLocal:", "LED_SMD:")):
            raise AssertionError(f"Non-LED SMD {r} placed on Control F.Cu!")

    place_safe_silk_text(b, "B:MIX CTRL", 25.0, 10.6, 1.00, p.F_SilkS, search_radius=15.0)
    place_safe_silk_text(b, "B:MIX CTRL", 34.0, 10.6, 1.00, p.B_SilkS, search_radius=20.0)
    for href, (x, y) in STACK_POS.items():
        place_safe_silk_text(b, href, x, y - 2.3, 1.00, p.B_SilkS, search_radius=5.0)
    # Mark G (top) and R (bottom) at >= 1.00 mm beside all 8 front 0402 LED pairs (mixer NE-7, claude NE-12)
    for row in panel_rows:
        refs = row["symbol_refs"].split()
        if len(refs) == 2:
            lx, ly = float(row["x_mm"]), float(row["y_mm"])
            place_safe_silk_text(b, "G", lx - 2.0, ly - 0.7, 1.00, p.F_SilkS, search_radius=4.5)
            place_safe_silk_text(b, "R", lx - 2.0, ly + 0.7, 1.00, p.F_SilkS, search_radius=4.5)

    b.BuildListOfNets()
    b.BuildConnectivity()
    pro_path = proj_dir / f"{stem}.kicad_pro"
    saved_sheets = json.loads(pro_path.read_text()).get("sheets") if pro_path.exists() else None
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    p.SaveBoard(str(pcb_path), b)
    pcb_path.write_text(pcb_path.read_text().replace('(layers "*.Cu")', '(layers "*.Cu" "*.Mask")'))
    write_project_rules(proj_dir, stem, is_main=False, saved_sheets=saved_sheets)
    export_clean_dsn(
        b,
        pcb_path.with_suffix(".dsn"),
        default_w_um=180,
        default_clr_um=150,
        power_nets=POWER_RAIL_NETS,
        power_w_um=500,
        audio_sep_nets=AUDIO_SEP_CONTROL,
        audio_sep_w_um=200,
        audio_sep_clr_um=350,
    )
    print(f"{stem}: placed {len(fps)} parts (4-layer, 168 SMT strictly on B.Cu), {lr_c}/{len(byp_ctrl)} bypass routes, {lv_c} GND vias")
    stack_pads = {href: {a.GetNumber(): [round(c, 4) for c in xy(a.GetPosition())] for a in fps[href].Pads()} for href in STACK_POS}
    return placements, byp_ctrl, stack_pads


def place_main_board():
    proj_dir = OUT_ROOT / "main"
    stem = "B-MIX-main"
    comps, nets = load_netlist(proj_dir, stem)
    b, fps, net_items = init_board(proj_dir, stem, "B:MIX A2.9 / Main PCB (10 HP, 4-layer, F.Cu 1-side PCBA)", comps, nets)

    occ = {"F": [], "B": []}
    placed = {}
    placements = {}

    def record_fixed(ref, side, x, y, ang, margin=0.06):
        f = fps[ref]
        placed[ref] = (x, y, side, ang)
        placements[ref] = {"x": round(x, 4), "y": round(y, 4), "rotation": ang, "side": side}
        cy = [box_mm(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() in (p.F_CrtYd, p.B_CrtYd)]
        if not cy:
            cy = [box_mm(a.GetBoundingBox()) for a in f.Pads()]
        cb = (min(r[0] for r in cy), min(r[1] for r in cy), max(r[2] for r in cy), max(r[3] for r in cy))
        occ[side].append(expand(cb, margin))
        other = "B" if side == "F" else "F"
        for pad in f.Pads():
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                occ[other].append(expand(box_mm(pad.GetBoundingBox()), 0.22))

    # 1. Fixed F.Cu stack sockets H1..H4 (EXACT same coordinates as Control B.Cu headers!)
    for href, (x, y) in STACK_POS.items():
        f = fps[href]
        f.SetOrientationDegrees(0)
        f.SetPosition(pos(x, y))
        record_fixed(href, "F", x, y, 0, margin=0.06)

    # 1b. Matched M2.5 spacer holes (shared X/Y with Control PCB for 10 mm M2.5 standoffs)
    add_spacer_holes(b, occ)

    # 2. Fixed B.Cu rear IDC headers J704..J708 (hand-soldered)
    # Note: with 1x16 H1 (14..44) and H2 (62..92), J704 at y=68.5 puts pin-1 triangle right in the wide open 44..62 gap!
    rear_idc_specs = [
        ("J704", 5.65, 68.50, 180),   # CV IN (2x13) left edge facing B:CV
        ("J705", 44.50, 56.00, 0),    # ROW OUT (2x12) right edge facing B:SEND
        ("J706", 39.00, 14.80, 90),   # MAIN UP (2x3) top-right facing upper B:MIX
        ("J707", 16.00, 112.90, 90),  # MAIN DOWN (2x3) bottom-left facing lower B:MIX
        ("J708", 43.50, 102.00, 0),   # POWER (2x5) bottom-right, pin 1 (-12V) at bottom!
    ]
    for ref, cx, cy, ang in rear_idc_specs:
        px, py = center_place_footprint(fps[ref], "B", cx, cy, ang)
        if ref == "J708":
            p1_test = next(a for a in fps[ref].Pads() if a.GetNumber() == "1")
            if xy(p1_test.GetPosition())[1] < cy:
                ang = (ang + 180) % 360
                px, py = center_place_footprint(fps[ref], "B", cx, cy, ang)
        record_fixed(ref, "B", px, py, ang, margin=0.25)
        sbs = [box_mm(g.GetBoundingBox()) for g in fps[ref].GraphicalItems() if g.GetLayer() == p.B_SilkS]
        if sbs:
            sb = (min(r[0] for r in sbs), min(r[1] for r in sbs), max(r[2] for r in sbs), max(r[3] for r in sbs))
            occ["B"].append(expand(sb, 0.25))

    j708_p1 = next(a for a in fps["J708"].Pads() if a.GetNumber() == "1")
    assert xy(j708_p1.GetPosition())[1] > 105.0
    j708_fab = [box_mm(g.GetBoundingBox()) for g in fps["J708"].GraphicalItems() if g.GetLayer() == p.B_Fab]
    j708_bot = max(r[3] for r in j708_fab)
    occ["B"].append((39.5, j708_bot + 0.5, 47.5, j708_bot + 4.5))
    occ["F"].append((13.5, 9.5, 22.0, 12.2))

    # 3. Fixed 3x Thonk SSI2164 (U701, U704, U706, hand-soldered SOIC-16 on wide-open Main B.Cu!)
    for ref, cx, cy in [("U701", 17.70, 26.00), ("U704", 17.70, 58.00), ("U706", 17.70, 90.00)]:
        px, py = center_place_footprint(fps[ref], "B", cx, cy, 0)
        record_fixed(ref, "B", px, py, 0, margin=0.10)

    # 4. Fixed 14 JLCPCB ICs on Main F.Cu (identical 16.00 mm channel pitch!)
    # Shift U712 slightly inward to x=42.30 so its DPAK tab has >= 2.0 mm right-edge margin (claude NE-9)
    ic_specs_f = [
        *[(f"U{i}01", 17.70, 18.00 + 16.0 * (i - 1), 90) for i in range(1, 7)],  # OPA1679 ch 1-6
        *[(f"U{i}02", 30.80, 18.00 + 16.0 * (i - 1), 0) for i in range(1, 7)],   # TLV9064 ch 1-6
        ("U708", 17.70, 106.50, 0),   # OPA1679 Main Sum
        ("U712", 42.30, 83.50, 0),    # L78M05CDT +5V regulator
    ]
    for ref, cx, cy, ang in ic_specs_f:
        px, py = center_place_footprint(fps[ref], "F", cx, cy, ang)
        f = fps[ref]
        cb = expand(
            (
                min(box_mm(g.GetBoundingBox())[0] for g in f.GraphicalItems() if g.GetLayer() == p.F_CrtYd),
                min(box_mm(g.GetBoundingBox())[1] for g in f.GraphicalItems() if g.GetLayer() == p.F_CrtYd),
                max(box_mm(g.GetBoundingBox())[2] for g in f.GraphicalItems() if g.GetLayer() == p.F_CrtYd),
                max(box_mm(g.GetBoundingBox())[3] for g in f.GraphicalItems() if g.GetLayer() == p.F_CrtYd),
            ),
            0.05,
        )
        assert not any(intersects(cb, o) for o in occ["F"]), f"Main F.Cu IC {ref} overlaps obstacle: {cb}"
        record_fixed(ref, "F", px, py, ang, margin=0.06)

    # 4b. Locked thermal GND stitching vias directly outside U712 (L78M05CDT) DPAK tab
    u712_tab = next(a for a in fps["U712"].Pads() if a.GetNumber() == "2")
    tx_u, ty_u = xy(u712_tab.GetPosition())
    u712_thermal_vias = []
    occ_without_u712 = occ["F"][:-1]
    for vy in (round(ty_u - 3.60, 2), round(ty_u + 3.60, 2)):
        for vx in (round(tx_u - 2.40, 2), round(tx_u - 0.80, 2), round(tx_u + 0.80, 2), round(tx_u + 2.40, 2)):
            if not (BOARD_X0 + 0.85 < vx < BOARD_X1 - 0.85 and BOARD_Y0 + 0.85 < vy < BOARD_Y1 - 0.85):
                continue
            vbb = (vx - 0.45, vy - 0.45, vx + 0.45, vy + 0.45)
            if any(intersects(vbb, o) for o in occ_without_u712):
                continue
            add_locked_via(b, net_items["GND"], vx, vy, 0.60, 0.30)
            # Connect directly to the edge of the DPAK tab with a 0.50 mm F.Cu thermal spoke
            tab_y = ty_u - 2.60 if vy < ty_u else ty_u + 2.60
            add_locked_track(b, net_items["GND"], p.F_Cu, vx, vy, vx, tab_y, 0.50)
            occ["F"].append(expand(vbb, 0.15))
            u712_thermal_vias.append((vx, vy))

    # 5. Place ALL remaining 338 JLCPCB SMT parts STRICTLY on Main F.Cu (single-side PCBA!)
    # Anchor:
    #  - EVERY channel's 4 op-amp inverting feedback R/C clusters right at its exact U*01 pins (mixer NE-1, claude NE-1/2)
    #  - EVERY channel's SSI2164 input + RC snubber right over its exact U701/U704/U706 IN pin (mixer NE-1, claude NE-2)
    #  - Power entry directly beside J708 & U712 (short Supply_RAW + clean star feed to H4 +/-12A for U709, claude NE-5)
    #  - Main Sum virtual-ground resistors/caps tightly around U708
    main_anchor_targets = {
        # Power entry & filtering right at J708 + U712
        "Q703": (37.5, 96.5),
        "FB701": (36.5, 92.5),
        "Q704": (37.5, 107.5),
        "FB702": (36.5, 111.0),
        "C712": (37.5, 73.5),
        "C713": (36.5, 89.0),
        "C714": (36.5, 90.5),
        "C718": (36.5, 84.5),
        "C715": (33.5, 113.5),
        "C716": (34.0, 109.5),
        "C717": (34.0, 107.0),
        "C721": (36.5, 87.5),
        "R776": (41.5, 90.0),
        # Main Sum left inverting + non-inverting bank tightly around U708 left pins (14.8, 105.2..107.8)
        "R701": (13.0, 101.0),
        "R702": (13.0, 102.5),
        "R703": (13.0, 104.0),
        "R704": (13.0, 105.5),
        "R705": (11.0, 101.5),
        "R706": (11.0, 103.5),
        "R707": (13.5, 106.5),
        "C701": (12.0, 106.5),
        "R708": (12.5, 109.0),
        "R709": (13.5, 108.0),
        "R710": (14.5, 110.0),
        "R711": (11.5, 107.5),
        "R712": (13.0, 107.5),
        "C702": (12.0, 110.5),
        # Main Sum right inverting + non-inverting bank tightly around U708 right pins (20.6, 105.2..107.8)
        "R715": (22.5, 103.0),
        "R716": (22.5, 104.5),
        "R717": (22.5, 106.0),
        "R718": (22.5, 107.5),
        "R719": (24.5, 104.0),
        "R720": (24.5, 106.0),
        "R721": (22.0, 109.0),
        "C703": (23.5, 109.0),
        "R722": (24.0, 102.0),
        "R723": (22.5, 102.0),
        "R724": (21.0, 101.5),
        "R725": (24.5, 108.0),
        "R726": (23.0, 108.0),
        "C704": (24.5, 102.5),
        "R775": (18.5, 101.5),
    }
    ch_fb_tier, ch_vca_tier = [], []
    ssi_map = {1: ("U701", "2", "7"), 2: ("U701", "10", "15"), 3: ("U704", "2", "7"), 4: ("U704", "10", "15"), 5: ("U706", "2", "7"), 6: ("U706", "10", "15")}
    for ch in range(1, 7):
        u_fp = fps[f"U{ch}01"]
        p2 = xy(next(a for a in u_fp.Pads() if a.GetNumber() == "2").GetPosition())
        p6 = xy(next(a for a in u_fp.Pads() if a.GetNumber() == "6").GetPosition())
        p9 = xy(next(a for a in u_fp.Pads() if a.GetNumber() == "9").GetPosition())
        p13 = xy(next(a for a in u_fp.Pads() if a.GetNumber() == "13").GetPosition())
        # Anchor all 4 OPA1679 inverting feedback clusters directly at their pin!
        main_anchor_targets[f"R{ch}02"] = (round(p2[0] - 0.8, 2), round(p2[1] + 1.4, 2))
        main_anchor_targets[f"C{ch}03"] = (round(p2[0] - 0.3, 2), round(p2[1] + 2.3, 2))
        main_anchor_targets[f"R{ch}03"] = (round(p2[0] - 1.8, 2), round(p2[1] + 1.4, 2))
        main_anchor_targets[f"R{ch}06"] = (round(p6[0] + 0.8, 2), round(p6[1] + 1.4, 2))
        main_anchor_targets[f"C{ch}05"] = (round(p6[0] + 0.8, 2), round(p6[1] + 2.4, 2))
        main_anchor_targets[f"R{ch}08"] = (round(p9[0] + 0.8, 2), round(p9[1] - 1.4, 2))
        main_anchor_targets[f"C{ch}08"] = (round(p9[0] + 0.3, 2), round(p9[1] - 2.3, 2))
        main_anchor_targets[f"R{ch}09"] = (round(p9[0] + 1.8, 2), round(p9[1] - 1.4, 2))
        main_anchor_targets[f"R{ch}12"] = (round(p13[0] - 0.8, 2), round(p13[1] - 1.4, 2))
        main_anchor_targets[f"C{ch}10"] = (round(p13[0] - 0.8, 2), round(p13[1] - 2.4, 2))
        ch_fb_tier.extend([f"R{ch}02", f"C{ch}03", f"R{ch}03", f"R{ch}08", f"C{ch}08", f"R{ch}09", f"R{ch}06", f"C{ch}05", f"R{ch}12", f"C{ch}10"])
        # Anchor SSI2164 VCA input resistor + 220R/1n2 compensation right over the SSI2164 IN pins on F.Cu!
        ssi_ref, in_l_pin, in_r_pin = ssi_map[ch]
        ssi_fp = fps[ssi_ref]
        pl = xy(next(a for a in ssi_fp.Pads() if a.GetNumber() == in_l_pin).GetPosition())
        pr = xy(next(a for a in ssi_fp.Pads() if a.GetNumber() == in_r_pin).GetPosition())
        dx_s = -0.3 if pl[0] < 17.7 else 0.3
        main_anchor_targets[f"R{ch}04"] = (round(pl[0] + dx_s, 2), round(pl[1], 2))
        main_anchor_targets[f"R{ch}05"] = (round(pl[0] + dx_s, 2), round(pl[1] - 1.0, 2))
        main_anchor_targets[f"C{ch}04"] = (round(pl[0] + dx_s, 2), round(pl[1] - 2.0, 2))
        main_anchor_targets[f"R{ch}10"] = (round(pr[0] + dx_s, 2), round(pr[1], 2))
        main_anchor_targets[f"R{ch}11"] = (round(pr[0] + dx_s, 2), round(pr[1] + 1.0, 2))
        main_anchor_targets[f"C{ch}09"] = (round(pr[0] + dx_s, 2), round(pr[1] + 2.0, 2))
        ch_vca_tier.extend([f"R{ch}04", f"R{ch}05", f"C{ch}04", f"R{ch}10", f"R{ch}11", f"C{ch}09"])

    main_sensitive_nets = FEEDBACK_F_ONLY_MAIN | FEEDBACK_FB_MAIN | {
        "UP_REF",
        *[f"Channel_{i}_VC_{s}" for i in range(1, 7) for s in ("L", "R")],
    }
    crit_main = [
        # Tier 0: ALL 24 OPA1679 inverting feedback clusters + 12 VCA input/compensation snubbers first!
        ch_fb_tier,
        ch_vca_tier,
        # Tier 2: Power entry right at J708 + Main Sum virtual-ground cluster right at U708
        ["Q703", "Q704", "FB701", "FB702", "C715", "C712", "C713", "C716", "C714", "C717", "C718", "C721", "R776"],
        ["C701", "C702", "C703", "C704", "R707", "R721", "R701", "R702", "R703", "R704", "R705", "R706", "R715", "R716", "R717", "R718", "R719", "R720", "R708", "R709", "R710", "R711", "R712", "R722", "R723", "R724", "R725", "R726", "R775", "R713", "R714", "R727", "R728"],
        [f"R{n}" for n in range(763, 775)],  # ROW OUT 100R
    ]
    byp_main, lr_m, lv_m = place_single_side_smd_engine(
        b,
        fps,
        comps,
        nets,
        net_items,
        occ,
        placed,
        placements,
        "F",
        BYPASS_MAP_MAIN,
        crit_main,
        stem,
        anchor_targets=main_anchor_targets,
        locked_from_swap=set(main_anchor_targets),
        sensitive_nets=main_sensitive_nets,
        planned_vias_init=u712_thermal_vias,
    )

    # Verify strict single-side PCBA on Main: ONLY the 3 Thonk SSI2164 + 5 THT IDC headers on B.Cu!
    for r, info in placements.items():
        if info["side"] == "B" and r not in MAIN_HAND_SMD and not r.startswith("J"):
            raise AssertionError(f"Unexpected JLCPCB SMD {r} on Main B.Cu!")

    minus12_pos = place_safe_silk_text(b, "-12V", 43.50, round(j708_bot + 2.2, 2), 1.0, p.B_SilkS, search_radius=3.5)
    place_safe_silk_text(b, "B:MIX MAIN", 17.7, 10.7, 1.00, p.F_SilkS, search_radius=18.0)
    place_safe_silk_text(b, "B:MIX MAIN", 17.7, 10.7, 1.00, p.B_SilkS, search_radius=18.0)
    # Hand-solder silkscreen labels >= 1.00 mm on Main F.Cu (H1..H4) and Main B.Cu (3x SSI2164 + 5x IDC headers)
    for href, (x, y) in STACK_POS.items():
        ty = y - 2.3 if href != "H4" else y + 32.3
        place_safe_silk_text(b, href, x, ty, 1.00, p.F_SilkS, search_radius=12.0)
    for ref, lx, ly in (
        ("U701", 17.7, 19.6),
        ("U704", 17.7, 51.6),
        ("U706", 17.7, 83.6),
        ("J704", 5.65, 48.0),
        ("J705", 44.5, 36.8),
        ("J706", 39.0, 20.5),
        ("J707", 25.0, 113.0),
        ("J708", 43.5, 90.0),
    ):
        place_safe_silk_text(b, ref, lx, ly, 1.00, p.B_SilkS, search_radius=8.0)

    b.BuildListOfNets()
    b.BuildConnectivity()
    pro_path = proj_dir / f"{stem}.kicad_pro"
    saved_sheets = json.loads(pro_path.read_text()).get("sheets") if pro_path.exists() else None
    pcb_path = proj_dir / f"{stem}.kicad_pcb"
    p.SaveBoard(str(pcb_path), b)
    pcb_path.write_text(pcb_path.read_text().replace('(layers "*.Cu")', '(layers "*.Cu" "*.Mask")'))
    write_project_rules(proj_dir, stem, is_main=True, saved_sheets=saved_sheets)
    export_clean_dsn(
        b,
        pcb_path.with_suffix(".dsn"),
        default_w_um=150,
        default_clr_um=150,
        power_nets=POWER_RAIL_NETS,
        power_w_um=500,
        entry_nets=POWER_ENTRY_NETS,
        audio_sep_nets=AUDIO_SEP_MAIN,
        audio_sep_w_um=150,
        audio_sep_clr_um=320,
        fb_f_only_nets=FEEDBACK_F_ONLY_MAIN,
        fb_fb_nets=FEEDBACK_FB_MAIN,
    )
    print(f"{stem}: placed {len(fps)} parts (4-layer, 352 SMT strictly on F.Cu, 3x SSI2164 on B.Cu), {lr_m}/{len(byp_main)} bypass routes, {lv_m} GND vias, {len(u712_thermal_vias)} U712 thermal vias")
    stack_pads = {href: {a.GetNumber(): [round(c, 4) for c in xy(a.GetPosition())] for a in fps[href].Pads()} for href in STACK_POS}
    return placements, byp_main, minus12_pos, stack_pads


def check_preroute_drc(proj_dir, stem):
    pcb = proj_dir / f"{stem}.kicad_pcb"
    with tempfile.TemporaryDirectory() as td:
        rep = Path(td) / f"{stem}-pre-drc.json"
        run_cli("pcb", "drc", "--format", "json", "--schematic-parity", "--refill-zones", "-o", rep, pcb)
        d = json.loads(rep.read_text())
    parity = d.get("schematic_parity", [])
    viols = d.get("violations", [])
    print(f"  Pre-route DRC {stem}: parity={len(parity)}, violations={len(viols)}, unconnected={len(d.get('unconnected_items', []))}")
    if parity:
        print("  PARITY ERRORS:", [(x["type"], x["description"]) for x in parity[:10]])
    if viols:
        print("  VIOLATIONS:", [(x["type"], x["description"], [it["description"] for it in x.get("items", [])]) for x in viols[:15]])
    return len(parity), len(viols)


def main():
    ctrl_pl, byp_ctrl, ctrl_stack_pads = place_control_board()
    main_pl, byp_main, minus12_pos, main_stack_pads = place_main_board()

    for href in STACK_POS:
        cp, mp = ctrl_pl[href], main_pl[href]
        assert cp["side"] == "B" and mp["side"] == "F", (href, cp, mp)
        for pin_no in [str(i) for i in range(1, 17)]:
            cx, cy = ctrl_stack_pads[href][pin_no]
            mx, my = main_stack_pads[href][pin_no]
            assert math.hypot(cx - mx, cy - my) < 0.002, (href, pin_no, (cx, cy), (mx, my))
    print("  64-PIN STACK MATING ALIGNMENT VERIFIED (<0.002 mm on all H1..H4 pins 1..16)!")

    val_dir = OUT_ROOT / "validation"
    val_dir.mkdir(parents=True, exist_ok=True)
    (val_dir / "placement-manifest.json").write_text(
        json.dumps(
            {
                "pcba_architecture": {
                    "control_jlcpcb_smt_side": "B.Cu",
                    "control_hand_soldered": "F.Cu (28 THT panel controls + 16 0402 LEDs) + B.Cu (H1..H4 THT headers)",
                    "main_jlcpcb_smt_side": "F.Cu",
                    "main_hand_soldered": "B.Cu (3x Thonk SSI2164 SOIC-16 + 5x rear IDC headers) + F.Cu (H1..H4 THT sockets)",
                },
                "board_outline_mm": [BOARD_X0, BOARD_Y0, BOARD_W, BOARD_H],
                "stack_headers_mm": STACK_POS,
                "rear_minus12_label_mm": list(minus12_pos),
                "bypass_connections_control": byp_ctrl,
                "bypass_connections_main": byp_main,
                "control_placements": ctrl_pl,
                "main_placements": main_pl,
            },
            indent=2,
        )
        + "\n"
    )

    p1, f1 = check_preroute_drc(OUT_ROOT / "control", "B-MIX-control")
    p2, f2 = check_preroute_drc(OUT_ROOT / "main", "B-MIX-main")
    assert p1 == 0 and p2 == 0, "Schematic parity failed!"
    assert f1 == 0 and f2 == 0, "Pre-route DRC violations found!"
    print("SINGLE-SIDE PCBA PLACEMENT, PARITY & DRC (0 VIOLATIONS) PASS ON BOTH BOARDS!")


if __name__ == "__main__":
    main()
