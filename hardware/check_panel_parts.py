"""Read-only KiCad 10 check of panel hardware candidates and existing pot sites."""

import argparse
import math
import sys
from collections import Counter
from pathlib import Path

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
LIB = HERE / "Panel.pretty"
ROOT = HERE.parent
# The first dimension is over the OUTSIDE of the two openings in the drawing, which are 1.8 mm long.
# The third is the actual slot length in the footprint.
DRAWN = 1.8
SPECS = {
    "Alpha_T18_single": (11.4, 1.1, 2.3, 1),
    "Alpha_T18_dual": (11.3, 1.1, 2.3, 2),
    "Tayda_RV9312NO_T18": (11.3, 1.2, 2.5, 1),
}
# NLC A0 uses 2.2 x 1.1 mm plated slots (>=2:1 ratio) at the same 9.6 mm bracket centres.
BOARD_SPECS = {
    **SPECS,
    "Alpha_RD901F_A1848": (11.4, 1.1, 2.2, 1),
    "Alpha_RD901F_A4729": (11.4, 1.1, 2.2, 1),
}


def mm(q):
    return tuple(round(i / 1e6, 5) for i in q)


def check_pot(f, spec):
    outer, short, length, gangs = BOARD_SPECS[spec]
    pitch = round(outer - DRAWN, 2)
    slots = [a for a in f.Pads() if not a.GetNumber()]
    if len(slots) != 2:
        return "expected two unnumbered bracket slots"
    positions = [mm(x.GetPosition()) for x in slots]
    actual = round(math.dist(*positions), 4)
    if actual != pitch:
        return f"{actual} mm between slot centres, expected {pitch} mm"
    if any(sorted(mm(x.GetDrillSize())) != [short, length] for x in slots):
        return f"expected {short} × {length} mm bracket drills"
    origin = mm(f.GetPosition())
    if any(round(math.dist(origin, v), 4) != pitch / 2 for v in positions):
        return "brackets off centre"
    # Build the local axes from pin 2, using the shaft as origin and the front view.
    if not f.FindPadByNumber("2"):
        return "missing wiper"
    x, y = mm(f.FindPadByNumber("2").GetPosition())
    ux, uy = (x - origin[0]) / 7.5, (y - origin[1]) / 7.5
    if abs(math.hypot(ux, uy) - 1) > 0.0001:
        return "incorrect wiper offset"
    if f.IsFlipped():
        return "check mirrored footprint"
    for i in range(3 * gangs):
        v = (i % 3 - 1) * 2.5
        u = 7.5 + 2.5 * (i // 3)
        pos = (origin[0] + u * ux + v * uy, origin[1] + u * uy - v * ux)
        pad = f.FindPadByNumber(str(i + 1))
        if (
            not pad
            or mm(pad.GetDrillSize()) != (1, 1)
            or math.dist(mm(pad.GetPosition()), pos) > 0.0001
        ):
            return f"check pin {i + 1}"
    for pad, (x, y) in zip(slots, positions):
        if abs((x - origin[0]) * ux + (y - origin[1]) * uy) > 0.0001:
            return "slot alignment"
        angle = math.radians(pad.GetOrientationDegrees())
        dx, dy = mm(pad.GetDrillSize())
        if dx < dy:
            angle += math.pi / 2
        if abs(ux * math.cos(angle) - uy * math.sin(angle)) > 0.0001:
            return "slot rotation"
    return ""


def library():
    failures = []
    for name in [*SPECS, "DW9", "PJ301M12", "PJ366ST"]:
        f = pcb.FootprintLoad(str(LIB), name)
        if name in SPECS:
            issue = check_pot(f, name)
            if issue:
                failures.append((name, issue))
        else:
            pads = {a.GetNumber(): mm(a.GetPosition()) for a in f.Pads()}
            if name == "DW9":
                expected = {"1": (0, 2.54), "2": (0, 0), "3": (0, -2.54)}
            else:
                middle = "TN" if name == "PJ301M12" else "R"
                expected = {
                    "S": (0, -6.48),
                    middle: (0, -3.38),
                    "T": (0, 4.92),
                    "": (0, 0),
                }
                hole = next(a for a in f.Pads() if not a.GetNumber())
                if hole.GetAttribute() != pcb.PAD_ATTRIB_NPTH or mm(
                    hole.GetDrillSize()
                ) != (3, 3):
                    failures.append((name, "barrel relief"))
            if pads != expected:
                failures.append((name, pads))
        for a in f.Pads():
            short, length = sorted(mm(a.GetDrillSize()))
            if length > short and length < 2 * short:
                failures.append((name, a.GetNumber(), "slot shorter than twice its width"))
        copies = list(
            (ROOT / "mixers/kicad").glob(f"B-*/MixerLocal.pretty/{name}.kicad_mod")
        )
        if not copies or any(
            src.read_bytes() != (LIB / src.name).read_bytes() for src in copies
        ):
            failures.append((name, "missing or stale project copy"))
    if failures:
        raise SystemExit(str(failures))
    print("PASS 6 panel footprints and local copies")


def inspect_boards(files):
    problems = 0
    for src in files:
        board = pcb.LoadBoard(str(src))
        issues = Counter()
        count = 0
        for f in board.GetFootprints():
            name = f.GetFPIDAsString().split(":")[-1]
            if name not in BOARD_SPECS:
                continue
            count += 1
            issue = check_pot(f, name)
            if issue:
                issues[issue] += 1
        print(
            f"{src.stem} · {count} pots",
            *(f"{n} × {reason}" for reason, n in issues.items()),
        )
        problems += sum(issues.values())
    if problems:
        sys.exit(f"HOLD · {problems} pot footprints need review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--nlc", action="store_true", help="check existing NLC electronics boards"
    )
    parser.add_argument("boards", type=Path, nargs="*")
    args = parser.parse_args()
    library()
    files = args.boards
    if args.nlc:
        files += sorted((ROOT / "NLC").glob("*/electronics/*.kicad_pcb"))
        if not files:
            sys.exit("No NLC boards found")
    inspect_boards(files)
