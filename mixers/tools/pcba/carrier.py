"""Frame the existing routed pair. Preserve all KiCad copper paths and pads."""

import os
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
REV = {"1": "P3", "P4": "P4"}.get(os.environ.get("BMIX_ECONOMIC"), "P2")
SINGLE = REV != "P2"
SOURCE = Path(os.environ["BMIX_OUTPUT"]) if SINGLE else BASE / "boards" / "B-MIX"
OUT = BASE / "boards" / ("B-MIX-" + REV)
X, Y = 100.2, 49.25
W, H = 49.73, 110
GAP, RAIL = 2.0, 14.0
M = GAP + RAIL
WIDTH = W + 2 * M
STATIONS = {
    "Face": ((17.5, 49.5, 97.5), (25, 57, 89)),
    "Engine": ((9, 56, 79), (8.5, 65.5, 102.5)),
}
FIDS = [(-9, 12), (W + 9, 17), (-9, H - 12)]
HOLES = [(-9, 5), (W + 9, 5), (W + 9, H - 5)]


def pt(x, y):
    return f"{X + x:.5f} {Y + y:.5f}"


def bites(name):
    for edge, sign, stations in zip((0, W), (-1, 1), STATIONS[name]):
        for centre in stations:
            for j in range(-2, 3):
                yield (edge + sign * 0.32, centre + j * 0.95)


def process_footprint(name, dest):
    lib = dest / "Process.pretty"
    lib.mkdir(exist_ok=True)
    fn = f"{name}_{REV}_Rails"
    body = """(attr board_only exclude_from_pos_files exclude_from_bom)
    (fp_text reference "MH1" (at -9 24)(layer "F.SilkS") hide (effects (font (size 1 1)(thickness 0.15))))
    (fp_text value "Tooling" (at -9 26)(layer "F.Fab") hide (effects (font (size 1 1)(thickness 0.15))))"""
    for x, y in FIDS:
        for side in "FB":
            body += f'\n(pad "" smd circle (at {x:.5f} {y})(size 1 1)(layers "{side}.Cu" "{side}.Mask")(solder_mask_margin 0.5))'
    for sites, d, mask in [(HOLES, 1.152, 0.148), (bites(name), 0.6, 0)]:
        for x, y in sites:
            body += f'\n(pad "" np_thru_hole circle (at {x:.5f} {y:.5f})(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask")(solder_mask_margin {mask}))'
    (lib / (fn + ".kicad_mod")).write_text(
        f'(footprint "{fn}" (version 20240108)(generator "pcbnew")(layer "F.Cu")\n{body}\n)\n'
    )
    table = (
        (SOURCE / "Face" / "fp-lib-table").read_text()
        if name == "Face"
        else "(fp_lib_table (version 7))"
    )
    (dest / "fp-lib-table").write_text(
        table.rstrip()[:-1]
        + f'\n (lib (name "Process")(type "KiCad")(uri "${{KIPRJMOD}}/Process.pretty")(options "")(descr "{REV} removable tooling")) )\n'
    )
    return f'(footprint "Process:{fn}" (layer "F.Cu")(at {X} {Y})\n{body})\n'


def outline(name):
    pieces = []

    def line(a, c, mid=None):
        cmd = "gr_arc" if mid else "gr_line"
        midpoint = f"(mid {pt(*mid)})" if mid else ""
        pieces.append(
            f'({cmd} (start {pt(*a)}){midpoint}(end {pt(*c)})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))'
        )

    for y in [0, H]:
        line((0, y), (W, y))
        line((-M, y), (-GAP, y))
        line((W + GAP, y), (W + M, y))
    for edge, sign, stations in zip((0, W), (-1, 1), STATIONS[name]):
        rail = edge + sign * GAP
        outer = edge + sign * M
        line((outer, 0), (outer, H))
        # Two open 2 mm slots plus two internal ones. A 4.6 mm bridge remains
        # at each row of five NPTH perforations. All drills sit outside the finished PCB.
        for start, end in zip([0] + [v + 3.3 for v in stations], [v - 3.3 for v in stations] + [H]):
            for x in [edge, rail]:
                line((x, start), (x, end))
            if start:
                line((edge, start), (rail, start), (edge + sign, start - 1))
            if end != H:
                line((edge, end), (rail, end), (edge + sign, end + 1))
        for side, face, mirror in [
            ("F", "TOP", ""),
            ("B", "BOTTOM", "(justify mirror)"),
        ]:
            label = f"B:MIX  /  {name.upper()}  {REV}    /    {face}    /    REMOVE RAIL"
            pieces.append(
                f'(gr_text "{label}" (at {pt(edge + sign * 9, H / 2)} 90)(layer "{side}.SilkS")(effects (font (size 1.05 1.05)(thickness 0.18)){mirror}))'
            )
    return "\n".join(pieces)


def build(name):
    dest = OUT / name
    dest.mkdir(exist_ok=True, parents=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(SOURCE / name / (name + ext), dest / (name + ext))
    if name == "Face":
        shutil.copytree(
            SOURCE / name / "MixerLocal.pretty",
            dest / "MixerLocal.pretty",
            dirs_exist_ok=True,
        )
    file = dest / (name + ".kicad_pcb")
    s = (SOURCE / name / file.name).read_text()
    core_rev = "P4" if REV == "P4" else "P1"
    assert f'(rev "A2.9   {core_rev}")' in s
    s = s.replace(f'(rev "A2.9   {core_rev}")', f'(rev "A2.9   {REV}   PCBA")')
    assert "(aux_axis_origin" not in s
    s = s.replace("(setup\n", f"(setup\n\t\t(aux_axis_origin {pt(-M, H)})\n", 1)
    # The four straight sides are the only board lines on the unframed board.
    s, n = re.subn(r'(?ms)^\t\(gr_line\n(?:(?!^\t\)).)*?\(layer "Edge.Cuts"\).*?^\t\)\n', "", s)
    assert n == 4, n
    before = "(xy 100.2 49.25) (xy 149.93 49.25) (xy 149.93 159.25) (xy 100.2 159.25)"
    after = "(xy 100.51 49.25) (xy 149.62 49.25) (xy 149.62 159.25) (xy 100.51 159.25)"
    assert s.count(before) == (2 if name == "Face" else 4)
    s = s.replace(before, after)

    def job(match):
        fp = match.group(0)
        hand_smd = '(property "Value" "SSI2164"' in fp or (SINGLE and '(footprint "LED_SMD:' in fp)
        if "(attr through_hole)" in fp or hand_smd:
            return re.sub(r"\(attr (through_hole|smd)\)", r"(attr \1 exclude_from_pos_files)", fp)
        return fp

    s = re.sub(r"(?ms)^\t\(footprint .*?^\t\)\n", job, s)
    file.write_text(s.rstrip()[:-1] + process_footprint(name, dest) + outline(name) + "\n)\n")


if __name__ == "__main__":
    for name in STATIONS:
        build(name)
