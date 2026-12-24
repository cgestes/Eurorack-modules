"""Turn the Face over for Economic assembly. Audit the unconnected panel halves separately."""

import tempfile, sys, re, shutil
from pathlib import Path
from project import CV, MODULE, REV, TITLE_REV, PRODUCT, OUT, NAMES, W, SCH, side, verify
import boards5
import panel
import parity5


def bites():
    for edge, sign, group in ((7, -1, 0), (7 + W, 1, 1), (9 + W, -1, 1), (9 + 2 * W, 1, 2)):
        for y in panel.STATIONS[group]:
            for j in range(-2, 3):
                yield edge + sign * 0.16, y + panel.PITCH * j
    for x in panel.TOP_TABS.values():
        for j in range(-2, 3):
            yield x + panel.PITCH * j, -0.16


def configure():
    # The P5 panel builder imports its dimensions as module globals.
    boards5.OUT = panel.OUT = OUT
    panel.W = W
    panel.LEFT = {"Face": 7, "Engine": 9 + W}
    panel.SIZE = (round(16 + 2 * W, 4), 110)
    right = round(panel.SIZE[0] - 2.5, 4)
    panel.TOOLING = 2.0
    boards5.REQUIRE_COURTYARDS = True
    panel.FIDS = [(3.85, 12), (round(panel.SIZE[0] - 3.85, 4), 17), (3.85, 98)]
    panel.HOLES = [(2.5, 5), (right, 5), (right, 105)]
    outer = (16.75, 48.75, 80.75)
    if CV:
        # The clamp networks run along the Engine's left edge. Support the top
        # of both boards instead of bridging beside those parts.
        panel.SIZE = (panel.SIZE[0], panel.H + panel.RAIL + panel.GAP)
        panel.TOP_TABS = {"Face": panel.LEFT["Face"] + W - 11, "Engine": panel.LEFT["Engine"] + 21}
        panel.STATIONS = [outer, (103.5,), outer]
    else:
        panel.STATIONS = [outer, (16.75, 40, 80.75), outer]
    panel.bites = bites


def make_panel(w):
    f = panel.panel(PRODUCT, TITLE_REV)
    rpt = boards5.refill(f, w)
    print(rpt)
    return f


def single(folder, name, active):
    # All instances of a symbol in a repeated sheet go to the same board.
    folder.mkdir()
    assigned = set()
    for source in SCH.glob("*.kicad_sch"):
        lines = []
        for line in source.read_text().splitlines(True):
            if line.startswith("(symbol (lib_id "):
                refs = set(re.findall(r'\(reference "([^"#]+)"', line))
                if refs:
                    assert refs <= active or not (refs & active), refs
                    if refs <= active:
                        assigned.update(refs)
                    else:
                        line = line.replace("(on_board yes)", "(on_board no)")
            lines.append(line)
        dest = source.name if source.stem != MODULE else "B-MIX.kicad_sch"
        (folder / dest).write_text(
            "".join(lines).replace('(project "' + MODULE + '"', '(project "B-MIX"')
        )
    assert assigned == active, (active - assigned, assigned - active)
    for f in ("sym-lib-table", "A2.kicad_sym"):
        shutil.copy(SCH / f, folder)


def parity(w):
    parts, pins = verify(w)
    shutil.copy(w / (MODULE + "-" + REV + ".xml"), w / "P5.xml")
    parity5.OUT = OUT
    parity5.single = single
    parity5.allocation = lambda: {r: side(r) for r in parts}
    return {n: parity5.check(n, w, parts, pins) for n in (*NAMES, "Panel")}


if __name__ == "__main__":
    configure()
    w = Path(sys.argv[2]) / MODULE
    w.mkdir(exist_ok=True)
    if "panel" in sys.argv:
        make_panel(w)
    if "check" in sys.argv:
        with tempfile.TemporaryDirectory() as td:
            print(parity(Path(td)))
