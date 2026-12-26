"""Export every front panel picture used by the rack page, at one scale.

Run from anywhere with the shared environment:

    .venv/bin/python rack/tools/panels.py            # all panels whose source is present
    .venv/bin/python rack/tools/panels.py doseur     # only the ids that start with "doseur"

Each picture is cropped from a render that already exists and resized to
8 px per mm, 1028 px tall. Sources outside this checkout are optional: when one
is missing its picture is left as committed. Three variables say where they are:

    RACK_WORKTREES   folder with one checkout per branch (default: the parent of this checkout)
    RACK_TOIL        folder with the Toil repositories (default: ~/src/eurozic/toil)
    RACK_RASTOUILLE  picture written by tools/render_rastouille.cjs (default: tmp/rastouille-panel.png)
"""

import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image

from doseur_map import PANELS

RACK = Path(__file__).resolve().parents[1]
REPO = RACK.parent
# Sibling worktrees hold the branches that are not merged yet.
TREES = Path(os.environ.get("RACK_WORKTREES", REPO.parent))
TOIL = Path(os.environ.get("RACK_TOIL", Path.home() / "src/eurozic/toil"))
# Written by tools/render_rastouille.cjs.
RASTOUILLE = Path(os.environ.get("RACK_RASTOUILLE", REPO / "tmp/rastouille-panel.png"))

PX_MM = 8
HEIGHT = round(128.5 * PX_MM)
BLACK = (16, 17, 18)

NLC = ["hypster", "triple-sloth", "bongo-fury", "lets-splosh", "choral-generator", "razors",
       "valmorification", "beat-freqs", "bindubba", "divide-and-conquer"]
TOIL_REPOS = {"gargler": "GARGLER", "clonk": "CLONK", "wavefolder": "EurorackWaveFolder",
              "wavefreaker": "EurorackWaveFreaker", "rat": "RAT", "chordseq": "EurorackChordSequencer"}


@lru_cache(maxsize=None)
def sheet(path):
    """A render on the panel black. Several pictures are cut from the same one."""
    im = Image.open(path).convert("RGBA")
    out = Image.new("RGB", im.size, BLACK)
    out.paste(im, mask=im.getchannel("A"))
    return out


def flat(path, box=None):
    return sheet(path).crop(box) if box else sheet(path)


def doseur_edges():
    """Left and right edge of each Doseur panel in the rack renders: 12 px per mm, 0.7 mm between panels."""
    left = 0
    for slug, width, _ in PANELS.values():
        yield slug, (round(left * 12), 0, round((left + width) * 12), round(128.5 * 12))
        left += width + 0.7


@lru_cache(maxsize=None)
def blank_faces(folder):
    """Front and reverse from a front-back sheet: a 3.5 mm margin, the front, a 3 mm gap, the reverse, a margin."""
    both = sheet(folder / "front-back.png")
    scale = both.height / 135.5                # 128.5 mm and two margins
    margin, gap, h = round(3.5 * scale), round(3 * scale), round(128.5 * scale)
    w = (both.width - 2 * margin - gap) // 2
    return (both.crop((margin, margin, margin + w, margin + h)),
            both.crop((margin + w + gap, margin, margin + 2 * w + gap, margin + h)))


def blank_folders():
    """The blanks that have a front and a reverse to show."""
    return [f for f in sorted((REPO / "blanks").glob("*-*hp")) if (f / "front-back.png").exists() and f.name != "strips-1hp"]


def jobs():
    """Yield (name, loader). A loader raises FileNotFoundError when its source is absent."""
    for name, box in doseur_edges():
        yield name, lambda box=box: flat(REPO / "mixers/docs/panels/Assembled.png", box)
        yield name + "-bare", lambda box=box: flat(REPO / "mixers/docs/panels/Bare.png", box)
    for name in NLC:
        yield name, lambda name=name: flat(REPO / "NLC" / name / "preview/panel-assembled.png")
    for folder in blank_folders():
        yield folder.name, lambda folder=folder: blank_faces(folder)[0]
        yield folder.name + "-rev", lambda folder=folder: blank_faces(folder)[1]
    for name, repo in TOIL_REPOS.items():
        yield name, lambda name=name, repo=repo: flat(TOIL / repo / "PanelDesign" / f"{name}-fitted.png")
    yield "tapage", lambda: flat(TREES / "clock-codex/clocks/Tapage/Tapage-10HP.png")
    yield "nocturne", lambda: flat(TREES / "clock-codex/clocks/Nocturne/Nocturne-8HP.png")
    # The player draws both panels in one 101.3 mm wide picture, at 18 px per mm.
    yield "rastouille", lambda: flat(RASTOUILLE, (0, 0, 1456, 2312))
    yield "rastouille-x", lambda: flat(RASTOUILLE, (1464, 0, 1824, 2312))
    yield "mini-duo", lambda: flat(TREES / "mini-rastouille/modulation/mini/Mini-Rastouille.png", (25, 71, 227, 717))


def main(prefixes):
    done = skipped = 0
    for name, load in jobs():
        if prefixes and not name.startswith(tuple(prefixes)):
            continue
        try:
            im = load()
        except FileNotFoundError as e:
            print(f"skip {name}: no {e.filename}")
            skipped += 1
            continue
        w = round(im.width * HEIGHT / im.height)
        im.resize((w, HEIGHT), Image.LANCZOS).save(RACK / "panels" / f"{name}.webp", "WEBP", quality=88, method=6)
        print(f"{name}: {w / PX_MM:.2f} mm")
        done += 1
    print(f"{done} written, {skipped} skipped")


if __name__ == "__main__":
    main(sys.argv[1:])
