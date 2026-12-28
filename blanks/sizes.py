"""Folders, physical sizes, print titles and manufacturing outlines in mm."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STUDIES = ROOT / "vector-studies"
# Import this module before boardkit or gerbers. Both live in tools/.
sys.path.insert(0, str(ROOT.parent / "tools"))

LA_VIE = "la-vie-cest-bam-bam-2hp"
BIG_KICK = "big-kick-2hp"

# Size, front, reverse, finished width, front caption.
DESIGNS = {
    "arc-1hp": (1, "Arc", "Corona", 5.0, ""),
    "chain-1hp": (1, "Chain", "Weave", 5.0, ""),
    "pulse-1hp": (1, "Pulse", "Echo", 5.0, ""),
    "bambam-2hp": (2, "Bambam", "Ratchet", 9.8, ""),
    LA_VIE: (2, "La vie c'est bam bam", "Double beat", 9.8, ""),
    BIG_KICK: (2, "Big Kick", "Shockwave", 9.8, ""),
    "washer-3hp": (3, "Pressure Washer", "Jet", 14.9, ""),
    "grinder-4hp": (4, "Grinder", "Spin", 20.0, "CUT ABOVE 0 DB"),
    "shredder-5hp": (5, "Shredder", "Fray", 25.1, "INSERT SIGNAL"),
    "hazmat-6hp": (6, "Hazmat", "Decay", 30.0, "UNSAFE AT ANY LEVEL"),
    "magnet-7hp": (7, "Magnet", "Flux", 35.2, "OPPOSITES DISTORT"),
    "incinerator-10hp": (
        10,
        "Incinerator",
        "Convection",
        50.5,
        "BURN SIGNALS, NOT BRIDGES",
    ),
    "wrecking-ball-16hp": (
        16,
        "Wrecking Ball",
        "Pendulum",
        80.9,
        "CONTROLLED DEMOLITION",
    ),
    "meat-grinder-18hp": (18, "Meat Grinder", "Auger", 91.3, "SIGNAL IN  /  MINCE OUT"),
    "dumpster-fire-20hp": (
        20,
        "Dumpster Fire",
        "Flare",
        101.3,
        "HOT GARBAGE PROCESSING",
    ),
    "waste-sorter-24hp": (
        24,
        "Waste Sorter",
        "Four Channels",
        121.6,
        "KEEP  /  TRASH  /  REPEAT  /  BURN",
    ),
}
STRIPS = tuple(name for name, row in DESIGNS.items() if row[0] == 1)
FRAME = "strips-1hp"
JOBS = (FRAME, *DESIGNS)

# 5.5 mm wide sacrificial perimeter, 3 mm spaces, automatic fab tabs.
ORIGINS = [(8.5 + 8 * i, 8.5) for i in range(len(STRIPS))]
BORDER = (38, 145.5)


def size(name):
    if name == FRAME:
        return *BORDER, [(x + 2.5, y + dy) for x, y in ORIGINS for dy in (3, 125.5)]
    hp, _, _, w, _ = DESIGNS[name]
    if hp in (1, 3, 5):
        columns = [w / 2]
    else:
        pitch = 5.08 if hp == 2 else (hp - 3) * 5.08
        columns = [(w - pitch) / 2, (w + pitch) / 2]
    return w, 128.5, [(round(x, 3), y) for y in (3, 125.5) for x in columns]


def mount_size(name):
    if name == "grinder-4hp":
        return 4, 3.25
    if name == FRAME or (name in DESIGNS and DESIGNS[name][0] <= 2):
        return 3.4, 3.4
    return 5, 3.25


def outlines(name, w, h):
    """Left, top, width, height. Nested loops are the strips within the frame."""
    rects = [(0, 0, w, h)]
    if name == FRAME:
        rects.append((5.5, 5.5, w - 11, h - 11))
        rects.extend((x, y, 5, 128.5) for x, y in ORIGINS)
    return rects
