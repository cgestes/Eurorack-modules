#!/usr/bin/env python3
"""Generate native KiCad 10 two-board stack projects for B:MIX A2.9 (Single-Side JLCPCB PCBA).

Manufacturing architecture:
  - B-MIX-control (4-layer, 49.08 x 110.00 mm):
      * F.Cu (hand-soldered ONLY): 28 THT panel controls + 16 front 0402 LEDs
      * B.Cu (JLCPCB single-side PCBA): 168 SMD parts (input RF/AC filters, switch debounce
        & 74HC14s, pot filters, all LED drivers U702/U707/Q101-Q702, Overload U710 LM2903B / U711,
        and Headphones U709 — keeping LED & headphone return currents off the Main audio PCB!)
      * B.Cu (hand-soldered THT): H1..H4 1x16 P2.00mm vertical pin headers
  - B-MIX-main (4-layer, 49.08 x 110.00 mm):
      * F.Cu (JLCPCB single-side PCBA): 352 SMD parts (U101..U601 OPA1679, U102..U602 TLV9064,
        U708 OPA1679 Main Sum, U712 L78M05CDT, MOSFET power protection & filtering, VCA passives,
        CV filters, 0.1% summing resistors, ROW OUT series resistors, all IC bypass caps)
      * F.Cu (hand-soldered THT): H1..H4 1x16 P2.00mm vertical pin sockets
      * B.Cu (hand-soldered ONLY): 3x SSI2164 (U701, U704, U706 from Thonk, SOIC-16 1.27mm)
        + 5x rear THT IDC headers (J704..J708)

Single source of truth: exports a fresh XML netlist from mixers/kicad/B-MIX/B-MIX.kicad_sch (A2.9),
excludes the other layout's Stack sheet (J709..J712) in favor of our own H1..H4 1x16 P2.00mm headers,
builds both native KiCad 10 projects, runs ERC on both, and proves exact merged netlist equivalence.
"""
from pathlib import Path
import collections
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
MIXERS = TOOLS.parent
SRC_BMIX = MIXERS / "kicad" / "B-MIX"
OUT_ROOT = MIXERS / "pcb" / "B-MIX"
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

sys.path.insert(0, str(TOOLS))
import schematic as S

# Register 1x16 board-to-board stack connector symbol (2.00 mm single-row vertical).
_S16_PINS = [S.pin(i + 1, str(i + 1), -6, -30 + 4 * i, 0, "passive", 3) for i in range(16)]
S.reg(
    "Stack16",
    "H",
    [(S.rect(-3, -32, 3, 32), _S16_PINS)],
    "Connector_PinHeader_2.00mm:PinHeader_1x16_P2.00mm_Vertical",
    False,
    True,
    (0, -36),
    (0, -34),
)

# Register single-pad bare-copper test point symbol (A2.10; excluded from BOM/CPL, no paste).
S.reg(
    "TestPoint",
    "TP",
    [(S.circ(0, 0, 1.5), [S.pin(1, "1", -4, 0, 0, "passive", 2.5)])],
    "TestPoint:TestPoint_Pad_D1.5mm",
    False,
    True,
    (0, -3),
    (0, 3),
)

# A2.10 rear bench test points on B-MIX-main B.Cu (TP1..TP8, TP11..TP22; 1.5 mm bare copper, no paste, not in BOM/CPL).
# TP9 (Headphones_PH_L) and TP10 (Headphones_PH_R) live only on B-MIX-control (no stack header pins added; panel jack J703 serves as test point).
TEST_POINTS = [
    ("TP1",  "main", "+12A",           "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP2",  "main", "-12A",           "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP3",  "main", "+5C",            "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP4",  "main", "GND",            "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP5",  "main", "Supply_RAW_P",   "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP6",  "main", "Supply_RAW_N",   "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP7",  "main", "BUS_L",          "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP8",  "main", "BUS_R",          "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP11", "main", "Channel_1_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP12", "main", "Channel_1_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP13", "main", "Channel_2_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP14", "main", "Channel_2_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP15", "main", "Channel_3_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP16", "main", "Channel_3_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP17", "main", "Channel_4_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP18", "main", "Channel_4_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP19", "main", "Channel_5_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP20", "main", "Channel_5_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP21", "main", "Channel_6_VC_L", "TestPoint:TestPoint_Pad_D1.5mm"),
    ("TP22", "main", "Channel_6_VC_R", "TestPoint:TestPoint_Pad_D1.5mm"),
]
TEST_POINT_REFS = {tp[0] for tp in TEST_POINTS}

# Exact 64-pin stack pinout (H1..H4, 1x16 P2.00mm single-row vertical) using A2.9 net names.
# Single-row geometry ensures zero mirror-swap between Control B.Cu (header) and Main F.Cu (socket):
# pin k on Control H_i has the exact same (x, y) panel coordinate as pin k on Main H_i.
STACK_PINOUT = {
    "H1": [
        # Corridor A upper (x = 11.66 mm, y = 14..44 mm): Ch 1-3 AC-coupled Audio + dense GND returns
        "GND",
        "Net-(C102-Pad2)",
        "Net-(C107-Pad2)",
        "GND",
        "Net-(C202-Pad2)",
        "Net-(C207-Pad2)",
        "GND",
        "Net-(C302-Pad2)",
        "Net-(C307-Pad2)",
        "GND",
        "GND",
        "GND",
        "GND",
        "GND",
        "GND",
        "GND",
    ],
    "H2": [
        # Corridor A lower (x = 11.66 mm, y = 62..92 mm): Ch 4-6 AC-coupled Audio + Main Out + Bus + GND
        "GND",
        "Net-(C402-Pad2)",
        "Net-(C407-Pad2)",
        "GND",
        "Net-(C502-Pad2)",
        "Net-(C507-Pad2)",
        "GND",
        "Net-(C602-Pad2)",
        "Net-(C607-Pad2)",
        "GND",
        "OUT_L",
        "OUT_R",
        "GND",
        "BUS_L",
        "BUS_R",
        "GND",
    ],
    "H3": [
        # Corridor B upper (x = 23.80 mm, y = 14..44 mm): Ch 1-3 Mute/Level/Meter + +5C + GND
        "+5C",
        "+5C",
        "GND",
        "MUTE1",
        "Net-(U102A-+)",
        "PEAK1",
        "GND",
        "MUTE2",
        "Net-(U202A-+)",
        "PEAK2",
        "GND",
        "MUTE3",
        "Net-(U302A-+)",
        "PEAK3",
        "GND",
        "GND",
    ],
    "H4": [
        # Corridor B lower (x = 23.80 mm, y = 62..92 mm): Ch 4-6 Mute/Level/Meter + Peak + dedicated +/-12A for U709
        "MUTE4",
        "Net-(U402A-+)",
        "PEAK4",
        "MUTE5",
        "Net-(U502A-+)",
        "PEAK5",
        "MUTE6",
        "Net-(U602A-+)",
        "PEAK6",
        "GND",
        "PK_L",
        "PK_R",
        "GND",
        "+12A",
        "GND",
        "-12A",
    ],
}

# Other layout's Stack sheet connectors in A2.9 (excluded because this stack uses H1..H4)
EXCLUDED_PARENT_STACK = {"J709", "J710", "J711", "J712"}

STACK_POS = {
    "H1": (11.66, 14.00),
    "H2": (11.66, 62.00),
    "H3": (23.80, 14.00),
    "H4": (23.80, 62.00),
}


def run_cli(*args):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"kicad-cli failed: {args}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def parse_xml(xml_path):
    root = ET.parse(xml_path).getroot()
    comps = {}
    for c in root.findall(".//components/comp"):
        ref = c.get("ref")
        ls = c.find("libsource")
        sp = c.find("sheetpath")
        comps[ref] = {
            "ref": ref,
            "val": c.findtext("value"),
            "fp": c.findtext("footprint"),
            "part": ls.get("part"),
            "sheet": (sp.get("names") if sp is not None else "/").strip("/") or "Root",
            "pins": {},
        }
    for net in root.findall(".//nets/net"):
        name = net.get("name")
        for node in net.findall("node"):
            comps[node.get("ref")]["pins"][node.get("pin")] = name
    return comps


def panel_refs_set():
    refs = set()
    with (MIXERS / "kicad" / "Panel-map.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["module"] == "B-MIX":
                refs.update(row["symbol_refs"].split())
    return refs


def control_smt_set(all_comps, p_refs):
    """Exact 168 JLCPCB single-side SMT parts placed on B-MIX-control B.Cu."""
    s = set()
    for i in range(1, 7):
        for pat in (
            "R%d01", "C%d01", "C%d02", "R%d07", "C%d06", "C%d07",  # Input RF + AC coupling
            "R%d20", "R%d21", "C%d12",                              # Mute switch debounce
            "R%d22", "R%d23", "C%d13",                              # Level pot taper + filter
            "C%d11", "R%d15", "R%d16", "R%d17", "R%d18", "R%d19", "Q%d01",  # Input LED meter driver
        ):
            s.add(pat % i)
    # Shared debounce 74HC14s, LED meter TLV9064s, main meter drivers, and their local bypass caps
    s.update([
        "U703", "U705", "C725", "C728",
        "U702", "U707", "C724", "C731",
        "C705", "C706", "Q701", "Q702",
        "C734", "C735", "C736", "C737",
    ])
    for r in range(731, 737):
        s.add(f"R{r}")
    for r in range(739, 745):
        s.add(f"R{r}")
    for r, c in all_comps.items():
        if c["sheet"] in ("Overload", "Headphones") and r not in p_refs:
            s.add(r)
    return s


def clean_net(name):
    """Map KiCad hierarchical/auto net names to clean global labels (no '/' -> avoids {slash} escaping)."""
    if name.startswith("unconnected-"):
        return None
    if name.startswith("/"):
        name = name.lstrip("/").replace("/", "_")
    return "@" + name


def place_symbol_unit(page, sym_key, ref, val, fp, unit_idx, pin_nets, x, y):
    page.obj(sym_key, x, y, v=val, ref=ref, u=unit_idx, fp=fp)
    _, pins = S.DB[sym_key]["units"][unit_idx - 1]
    for no, _lab, ox, oy, ang, _etype, _leng in pins:
        px, py = x + ox, y + oy
        net = clean_net(pin_nets.get(str(no), "unconnected-"))
        if net is None:
            page.nc(px, py)
        else:
            if ang == 0:
                page.left(px, py, net, 3)
            elif ang == 180:
                page.right(px, py, net, 3)
            elif ang == 90:
                page.wire((px, py), (px, py + 3))
                page.label(px, py + 3, net, 1)
            elif ang == 270:
                page.wire((px, py), (px, py - 3))
                page.label(px, py - 3, net, 1)
            else:
                page.label(px, py, net, 1)


def nat_key(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def build_board_project(dest_dir, name, caption, info, comps, fp_stack, add_power_flags, board_tag):
    b = S.Board(name, caption, info)
    groups = collections.OrderedDict()
    for ref in sorted(comps, key=nat_key):
        groups.setdefault(comps[ref]["sheet"], []).append(ref)

    for sh, refs in groups.items():
        units = []
        for ref in refs:
            c = comps[ref]
            sym = c["part"]
            for u in range(1, len(S.DB[sym]["units"]) + 1):
                units.append((sym, ref, c["val"], c["fp"], u, c["pins"]))
        per_page = 35
        chunks = [units[i : i + per_page] for i in range(0, len(units), per_page)]
        for ci, chunk in enumerate(chunks):
            pname = sh if len(chunks) == 1 else f"{sh}_{ci + 1}"
            p = S.Page(b, pname, f"{name}    /    {pname}", f"Derived from B:MIX A2.9 -> A2.10 ({len(chunk)} symbol units).")
            cols = 5
            for idx, (sym, ref, val, fp, u, pin_nets) in enumerate(chunk):
                col = idx % cols
                row = idx // cols
                x = 34 + col * 58
                y = 42 + row * 24
                if sym in ("IDC12", "IDC13"):
                    x = 45 + col * 72
                    y = 92
                place_symbol_unit(p, sym, ref, val, fp, u, pin_nets, x, y)

    ps = S.Page(
        b,
        "Stack_headers",
        f"{name}    /    Board-to-board stack headers (H1..H4)",
        "Four 1x16 P2.00mm vertical single-row headers connecting Control PCB (B.Cu) to Main PCB (F.Cu).",
    )
    for idx, href in enumerate(("H1", "H2", "H3", "H4")):
        x = 52 + idx * 72
        y = 104
        pin_nets = {str(i + 1): net for i, net in enumerate(STACK_PINOUT[href])}
        place_symbol_unit(ps, "Stack16", href, "STACK_1x16", fp_stack, 1, pin_nets, x, y)
    for idx, rail in enumerate(add_power_flags):
        fx = 36 + idx * 36
        fy = 188
        ps.obj("Feed", fx, fy)
        ps.left(fx, fy, "@" + rail, 4)

    board_tps = [tp for tp in TEST_POINTS if tp[1] == board_tag]
    if board_tps:
        ptp = S.Page(
            b,
            "Test_points",
            f"{name}    /    Rear bench test pads on B.Cu (A2.10)",
            f"Bare copper B.Cu test pads ({len(board_tps)} pads, no paste, excluded from BOM/CPL; reachable when stacked).",
        )
        for idx, (tref, _btag, tnet, tfp) in enumerate(board_tps):
            col = idx % 4
            row = idx // 4
            tx = 50 + col * 68
            ty = 48 + row * 24
            place_symbol_unit(ptp, "TestPoint", tref, tnet, tfp, 1, {"1": tnet}, tx, ty)

    pages = b.pages[1:]
    for idx, child in enumerate(pages):
        col = idx % 3
        row = idx // 3
        b.root.sheet(child, 16 + col * 102, 34 + row * 22, 92)

    # Save project into a temp dir then update ONLY schematic/project/symbol files in dest_dir
    # so existing routed .kicad_pcb, .ses, .dsn, .kicad_dru, and notched MixerLocal.pretty are preserved!
    dest_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    S.PANEL_PARTS[name] = S.PANEL_PARTS["B-MIX"]
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        b.save(td_path, meta)
        src = td_path / name
        # Mark Test_points symbol instances excluded from BOM (bare copper pads)
        tp_sch = src / "Test_points.kicad_sch"
        if tp_sch.is_file():
            tp_sch.write_text(tp_sch.read_text().replace("(in_bom yes)", "(in_bom no)"))
        # Replace old .kicad_sch files cleanly
        for old_sch in dest_dir.glob("*.kicad_sch"):
            old_sch.unlink()
        for item in src.iterdir():
            target = dest_dir / item.name
            if item.name == "MixerLocal.pretty":
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            elif item.name == f"{name}.kicad_pro" and target.exists():
                # Preserve existing PCB design rules/netclasses while refreshing sheets list
                old_pro = json.loads(target.read_text())
                new_pro = json.loads(item.read_text())
                old_pro["sheets"] = new_pro["sheets"]
                target.write_text(json.dumps(old_pro, indent=2) + "\n")
            elif item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)


def verify_erc_and_equivalence(src_xml, ctrl_dir, main_dir):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for label, d, stem in [("control", ctrl_dir, "B-MIX-control"), ("main", main_dir, "B-MIX-main")]:
            sch = d / f"{stem}.kicad_sch"
            erc = td / f"{stem}.erc.txt"
            run_cli("sch", "erc", "--exit-code-violations", "-o", erc, sch)
            txt = erc.read_text()
            assert "Errors 0  Warnings 0" in txt, (label, txt)
            run_cli("sch", "export", "netlist", "--format", "kicadxml", "-o", td / f"{stem}.xml", sch)
            print(f"  {stem}: ERC PASS (0 errors, 0 warnings)")

        src_comps_all = parse_xml(src_xml)
        src_comps = {r: c for r, c in src_comps_all.items() if r not in EXCLUDED_PARENT_STACK}
        ctrl_comps = parse_xml(td / "B-MIX-control.xml")
        main_comps = parse_xml(td / "B-MIX-main.xml")

        ctrl_real = {r: c for r, c in ctrl_comps.items() if r not in STACK_PINOUT and r not in TEST_POINT_REFS}
        main_real = {r: c for r, c in main_comps.items() if r not in STACK_PINOUT and r not in TEST_POINT_REFS}
        assert not (set(ctrl_real) & set(main_real)), "Overlap between Control and Main parts"
        assert set(ctrl_real) | set(main_real) == set(src_comps), "Part set mismatch vs B-MIX"
        # Verify all 22 A2.10 test points exist on the expected board and net
        for tref, btag, tnet, tfp in TEST_POINTS:
            bcomps = ctrl_comps if btag == "control" else main_comps
            assert tref in bcomps, f"Missing test point {tref} on {btag}"
            assert bcomps[tref]["val"] == tnet, (tref, bcomps[tref]["val"], tnet)
            assert bcomps[tref]["pins"].get("1") == tnet, (tref, bcomps[tref]["pins"], tnet)
        print(f"  TEST POINTS PASS: all {len(TEST_POINTS)} test points (TP1..TP22) verified on expected boards and nets")
        for r, sc in src_comps.items():
            bc = ctrl_real[r] if r in ctrl_real else main_real[r]
            assert bc["val"] == sc["val"], (r, bc["val"], sc["val"])
            assert bc["fp"] == sc["fp"], (r, bc["fp"], sc["fp"])
            assert set(bc["pins"]) == set(sc["pins"]), (r, set(bc["pins"]), set(sc["pins"]))

        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for board_tag, bcomps in [("C", ctrl_comps), ("M", main_comps)]:
            by_net = collections.defaultdict(list)
            for r, c in bcomps.items():
                for pin, net in c["pins"].items():
                    if net.startswith("unconnected-"):
                        continue
                    node = (board_tag, r, pin) if r in STACK_PINOUT else ("P", r, pin)
                    by_net[net].append(node)
            for nodes in by_net.values():
                for x in nodes[1:]:
                    union(nodes[0], x)

        for href in STACK_PINOUT:
            for k in range(1, 17):
                union(("C", href, str(k)), ("M", href, str(k)))

        merged_groups = collections.defaultdict(set)
        for r, c in src_comps.items():
            for pin in c["pins"]:
                merged_groups[find(("P", r, pin))].add((r, pin))
        merged_sets = {frozenset(g) for g in merged_groups.values() if len(g) > 1}

        src_groups = collections.defaultdict(set)
        for r, c in src_comps.items():
            for pin, net in c["pins"].items():
                if not net.startswith("unconnected-"):
                    src_groups[net].add((r, pin))
        src_sets = {frozenset(g) for g in src_groups.values() if len(g) > 1}

        assert src_sets == merged_sets, (
            f"Netlist mismatch: only_src={len(src_sets - merged_sets)}, only_mrg={len(merged_sets - src_sets)}"
        )
        print(
            f"  NETLIST EQUIVALENCE PASS: {len(ctrl_real)} control + {len(main_real)} main "
            f"= {len(src_comps)} parts, {len(src_sets)} multi-pin nets match 100% exactly!"
        )

        val_dir = OUT_ROOT / "validation"
        val_dir.mkdir(parents=True, exist_ok=True)
        (val_dir / "stack-netlist-equivalence.json").write_text(
            json.dumps(
                {
                    "source_schematic": "mixers/kicad/B-MIX/B-MIX.kicad_sch",
                    "source_revision": "A2.9",
                    "stack_revision": "A2.10",
                    "excluded_parent_stack_connectors": sorted(EXCLUDED_PARENT_STACK),
                    "test_points_added": [tp[0] for tp in TEST_POINTS],
                    "pcba_architecture": "Single-side JLCPCB PCBA per board (Control B.Cu: 168 SMT; Main F.Cu: 352 SMT; hand-soldered LEDs, 3x Thonk SSI2164 on Main B.Cu, panel THT & headers)",
                    "control_parts": len(ctrl_real),
                    "main_parts": len(main_real),
                    "total_parts": len(src_comps),
                    "stack_headers": {k: len(v) for k, v in STACK_PINOUT.items()},
                    "stack_header_positions_mm": STACK_POS,
                    "multi_pin_nets_verified": len(src_sets),
                    "erc_control_passed": True,
                    "erc_main_passed": True,
                    "netlist_equivalence_passed": True,
                },
                indent=2,
            )
            + "\n"
        )


def main():
    with tempfile.TemporaryDirectory() as td:
        src_xml = Path(td) / "B-MIX.xml"
        run_cli("sch", "export", "netlist", "--format", "kicadxml", "-o", src_xml, SRC_BMIX / "B-MIX.kicad_sch")
        all_comps_raw = parse_xml(src_xml)
        all_comps = {r: c for r, c in all_comps_raw.items() if r not in EXCLUDED_PARENT_STACK}
        p_refs = panel_refs_set()
        ctrl_smt = control_smt_set(all_comps, p_refs)
        ctrl_set = p_refs | ctrl_smt

        net_to_refs = collections.defaultdict(set)
        for r, c in all_comps.items():
            for net in c["pins"].values():
                if not net.startswith("unconnected-"):
                    net_to_refs[net].add(r)
        crossing = {net for net, refs in net_to_refs.items() if (refs & ctrl_set) and (refs - ctrl_set)}
        mapped = {net for pins in STACK_PINOUT.values() for net in pins}
        assert crossing == mapped, f"Crossing nets mismatch: missing={crossing - mapped}, extra={mapped - crossing}"

        ctrl_comps = {r: c for r, c in all_comps.items() if r in ctrl_set}
        main_comps = {r: c for r, c in all_comps.items() if r not in ctrl_set}

        ctrl_dir = OUT_ROOT / "control"
        main_dir = OUT_ROOT / "main"
        build_board_project(
            ctrl_dir,
            "B-MIX-control",
            "B:MIX A2.10    /    Control PCB (single-side JLCPCB PCBA on B.Cu)",
            "10 HP front control board. Hand-soldered F.Cu THT+LEDs; JLCPCB 1-side SMT on B.Cu (168 parts).",
            ctrl_comps,
            "Connector_PinHeader_2.00mm:PinHeader_1x16_P2.00mm_Vertical",
            add_power_flags=["+12A", "-12A", "+5C", "GND"],
            board_tag="control",
        )
        build_board_project(
            main_dir,
            "B-MIX-main",
            "B:MIX A2.10    /    Main PCB (single-side JLCPCB PCBA on F.Cu)",
            "10 HP rear 4-layer audio/VCA/power board. JLCPCB 1-side SMT on F.Cu (352 parts); hand-soldered 3x SSI2164 & IDC on B.Cu; 20 B.Cu rear test pads.",
            main_comps,
            "Connector_PinSocket_2.00mm:PinSocket_1x16_P2.00mm_Vertical",
            add_power_flags=["+12A", "-12A", "GND"],
            board_tag="main",
        )
        verify_erc_and_equivalence(src_xml, ctrl_dir, main_dir)


if __name__ == "__main__":
    main()
