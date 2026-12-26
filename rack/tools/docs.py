"""Collect what the modules page shows beside each module: its documents, its pictures and its control map.

Run from anywhere with the shared environment:

    .venv/bin/python rack/tools/docs.py            # every module whose sources are present
    .venv/bin/python rack/tools/docs.py doseur     # only the ids that start with "doseur"

It writes, in rack/docs:

    index.js        what each module has: documents, pictures, controls
    <doc>.js        one document, as Markdown. The page loads it when it is opened
    img/*.webp      the pictures, 1400 px at most

A document is a README as it is, with its links made to work from the page: a picture is copied, a link to another
document of the page opens it there, any other file is linked on GitHub. A link into a checkout that is not
committed has nowhere to go, and is left as plain text.

Sources outside this checkout are optional. When one is missing, what was written before for it is kept.
RACK_WORKTREES and RACK_TOIL say where they are, as for panels.py. A document and a picture that have not changed
are left as they are, so a second run writes nothing.
"""

import csv
import json
import os
import re
import sys
from datetime import date
from functools import cached_property
from pathlib import Path

from PIL import Image

from doseur_map import CSV, KIND, PANELS
from panels import NLC, RACK, REPO, TOIL, TOIL_REPOS, TREES, blank_folders
from vendor import git

OUT = RACK / "docs"
GITHUB = "https://github.com/cgestes"
MAX_PX = 1400

DOSEUR = {module: panel for panel, (module, _, _) in PANELS.items()}     # module id: its name in the panel map
BLANKS = [folder.name for folder in blank_folders()]
# The kinds of hole the page groups, for the maps that name them otherwise.
KINDS = {"toggle": "switch"}


class Tree:
    """A checkout that documents come from: this one, another branch beside it, or a Toil repository."""

    def __init__(self, root, repo, ref=None):
        self.root, self.repo = Path(root), repo
        self.ref = ref or self.git("rev-parse", "--abbrev-ref", "HEAD") or "main"

    def git(self, *args):
        return git(self.root, *args)

    @cached_property
    def files(self):
        """Every file and folder that GitHub has."""
        names = set()
        for file in self.git("ls-files", "-z").split("\0"):
            names.update([file, *map(str, Path(file).parents)])
        return names

    def tracked(self, path):
        """True when GitHub has this file or folder."""
        return path in self.files

    def url(self, path):
        kind = "tree" if (self.root / path).is_dir() else "blob"
        return f"{GITHUB}/{self.repo}/{kind}/{self.ref}/{path}"

    def state(self, path):
        commit = self.git("log", "-1", "--format=%h", "--", path)
        if not commit or not self.tracked(path):
            return "not committed yet"
        return f"commit {commit}" + (" plus local changes" if self.git("status", "--porcelain", "--", path) else "")


# Links from this repository point at main: that is where this branch is going.
HERE = Tree(REPO, "Eurorack-modules", "main")
CLOCK = Tree(TREES / "clock-codex", "Eurorack-modules")
PERCUSSION = Tree(TREES / "uptimate-percussion-module", "Eurorack-modules")
toil = {name: Tree(TOIL / repo, repo) for name, repo in TOIL_REPOS.items()}

# Document id: (tree, path of the Markdown file)
DOCS = {
    "doseur": (HERE, "mixers/Doseur/README.md"),
    "doseur-cv": (HERE, "mixers/Doseur-CV/README.md"),
    "doseur-send": (HERE, "mixers/Doseur-Send/README.md"),
    "doseur-circuit": (HERE, "mixers/shared/circuits/README.md"),
    "blanks": (HERE, "blanks/README.md"),
    "tapage": (CLOCK, "clocks/Tapage/README.md"),
    "nocturne": (CLOCK, "clocks/Nocturne/README.md"),
    "rastouille": (HERE, "modulation/Rastouille/README.md"),
    "rastouille-x": (HERE, "modulation/Rastouille-X/README.md"),
    "rastouille-j": (HERE, "modulation/Rastouille-J/README.md"),
    "rastouille-uploads": (HERE, "modulation/JLCPCB.md"),
    "rastouille-pcba": (HERE, "modulation/JLCPCB_PCBA/README.md"),
    "rastouille-player": (HERE, "modulation/Rastouille/hardware/performance/README.md"),
    "mini-duo": (HERE, "modulation/Mini-Rastouille/README.md"),
    "mini-x": (HERE, "modulation/Mini-Rastouille-X/README.md"),
    "cisaille": (PERCUSSION, "percussion/README.md"),
    **{name: (HERE, f"NLC/{name}/README.md") for name in NLC},
    **{f"{name}-review": (HERE, f"NLC/{name}/circuit-review.md") for name in NLC},
    **{name: (tree, "README.md") for name, tree in toil.items()},
}

# Module id: [(document id, name of its tab)]
SHELF = {
    **{name: [(name, "Build and order"), ("doseur-circuit", "Circuit")] for name in DOSEUR},
    **{name: [("blanks", "Blanks de dingue")] for name in BLANKS},
    "tapage": [("tapage", "Tapage")],
    "nocturne": [("nocturne", "Nocturne"), ("tapage", "Tapage")],
    "rastouille": [("rastouille", "Rastouille"), ("rastouille-player", "Pico 2"), ("rastouille-pcba", "PCBA"), ("rastouille-uploads", "JLCPCB")],
    "rastouille-x": [("rastouille-x", "X"), ("rastouille", "Rastouille"), ("rastouille-uploads", "JLCPCB")],
    "rastouille-j": [("rastouille-j", "Joystick"), ("rastouille", "Rastouille"), ("rastouille-player", "Pico 2"), ("rastouille-pcba", "PCBA"), ("rastouille-uploads", "JLCPCB")],
    "mini-duo": [("mini-duo", "Mini Rastouille"), ("mini-x", "Mini X"), ("rastouille-uploads", "JLCPCB")],
    "mini-x": [("mini-x", "Mini X"), ("mini-duo", "Mini Rastouille"), ("rastouille-uploads", "JLCPCB")],
    "cisaille": [("cisaille", "Industrial percussion")],
    **{name: [(name, "Build"), (f"{name}-review", "Circuit review")] for name in NLC},
    **{name: [(name, "README")] for name in toil},
}

# Module id: [(tree, path of a picture, what it shows)]
PICTURES = {
    "doseur": [(HERE, "mixers/docs/panels/Assembled.png", "Doseur CV, Doseur and Doseur Send with their hardware"),
               (HERE, "mixers/Doseur/Preview.png", "Face and Engine on the assembly panel, top side"),
               (HERE, "mixers/Doseur/Rear.png", "Rear of the stacked module")],
    "doseur-cv": [(HERE, "mixers/Doseur-CV/Preview.png", "Face and Engine on the assembly panel, top side"),
                  (HERE, "mixers/Doseur-CV/Rear.png", "Rear of the stacked module")],
    "doseur-send": [(HERE, "mixers/Doseur-Send/Preview.png", "Face and Engine on the assembly panel, top side"),
                    (HERE, "mixers/Doseur-Send/Rear.png", "Rear of the stacked module")],
    "tapage": [(CLOCK, "clocks/Tapage/Panel-M2.png", "KiCad render of the M2 panel"),
               (CLOCK, "clocks/Tapage/Preview.png", "The controls of the prototype page"),
               (CLOCK, "clocks/Tapage/Rack.png", "Beside Divide & Conquer, Spin and CLONK at one scale"),
               (CLOCK, "clocks/Tapage/Comparison.png", "10 HP and 16 HP compared"),
               (CLOCK, "clocks/Tapage/LCD-3x.png", "The screen, three times its size")],
    "nocturne": [(CLOCK, "clocks/Nocturne/Duo.png", "Tapage and Nocturne"),
                 (CLOCK, "clocks/Nocturne/Panel-N1.png", "KiCad render of the N1 panel"),
                 (CLOCK, "clocks/Nocturne/Preview.png", "The controls of the pair page")],
    "rastouille": [(HERE, "modulation/Rastouille/images/Rastouille.png", "Rastouille player and its frame buffer"),
                   (HERE, "modulation/Rastouille/images/Rastouille-modes.png", "The five modes"),
                   (HERE, "modulation/Rastouille/images/Rastouille-shapes.png", "The twelve shapes"),
                   (HERE, "modulation/Rastouille/images/Rastouille-pitch.png", "Harmony patch and pitch editor"),
                   (HERE, "modulation/Rastouille/hardware/review/Face.png", "S7.5 trial front plate")],
    "rastouille-x": [(HERE, "modulation/Rastouille-X/Rastouille-X.png", "Rastouille with Rastouille X")],
    "rastouille-j": [(HERE, "modulation/Rastouille-J/hardware/review/Rastouille-J.png", "J1 panel and two-layer PCB"),
                     (HERE, "modulation/Rastouille-J/Rastouille-J-loop-menu.png", "Gesture recorder controls")],
    "mini-x": [(HERE, "modulation/Mini-Rastouille-X/Mini-Rastouille-X.png", "Mini X on the left of the Duo"),
               (HERE, "modulation/Mini-Rastouille-X/Mini-Rastouille-X-patched.png", "All twelve jacks patched")],
    "mini-duo": [(HERE, "modulation/Mini-Rastouille-X/Mini-Rastouille-X.png", "The 8 HP Duo with Mini X"),
                 (HERE, "modulation/Mini-Rastouille/output/images/Mini-Rastouille.png", "Comparing the Duo and Trio"),
                 (HERE, "modulation/Mini-Rastouille/output/images/Mini-Rastouille-edit.png", "Editing a channel")],
    "cisaille": [(PERCUSSION, "percussion/preview.png", "The first panel to try")],
    **{name: [(HERE, f"NLC/{name}/preview/panel-bare.png", "The panel without its hardware"),
              (HERE, f"NLC/{name}/preview/layout-review.png", "Board layout")] for name in NLC},
    **{name: [(tree, f"PanelDesign/{name}-artwork.png", "The artwork without hardware")] for name, tree in toil.items()},
}


# (root of its tree, path): the document the page has for that file
HELD = {(tree.root, path): doc for doc, (tree, path) in DOCS.items()}

pictures_done = {}      # picture: [its copy, width, height]
names = {}              # name of a copy: the picture it is a copy of


def picture(tree, path, owner):
    """Copy a picture into docs/img as WebP. Returns [file, width, height], or None when there is no such picture.

    A copy is named after the document or the module that shows it and the place of the picture in its tree. Two
    pictures of one name in two folders get two copies, and a copy on disk is always one of the same picture.
    """
    source = tree.root / path
    if source.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp") or not source.exists():
        return None
    if source not in pictures_done:
        name = f"{owner}-{slug(str(Path(path).with_suffix('')))}"
        if names.setdefault(name, source) != source:
            sys.exit(f"{names[name]} and {source} would both be docs/img/{name}.webp: rename one of them")
        out = OUT / "img" / f"{name}.webp"
        # A copy that is newer than its source is still good. Remove docs/img to make them all again.
        if out.exists() and out.stat().st_mtime >= source.stat().st_mtime:
            im = Image.open(out)
        else:
            im = Image.open(source)
            im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
            if max(im.size) > MAX_PX:
                im.thumbnail((MAX_PX, MAX_PX), Image.LANCZOS)
            out.parent.mkdir(parents=True, exist_ok=True)
            im.save(out, "WEBP", quality=80, method=6)
        pictures_done[source] = [f"docs/img/{out.name}", im.width, im.height]
    return pictures_done[source]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)")
SRC = re.compile(r"""(<img\b[^>]*?\bsrc=)(["'])([^"']+)\2""")
KEPT = "\x00"       # marks a target that is already what the page needs


def rewrite(doc, tree, path, text):
    """Make every link and picture of a document work from the page."""
    folder = Path(path).parent

    def resolve(target):
        """(path inside the tree, #anchor) of a relative target, or None for an address that needs nothing."""
        if re.match(r"[a-z][a-z0-9+.-]*:|#|//", target, re.I):
            return None
        file, _, anchor = target.partition("#")
        full = os.path.normpath(folder / file) if file else path
        return full, ("#" + anchor if anchor else "")

    def local_picture(target):
        where = resolve(target)
        if not where:
            return None
        done = picture(tree, where[0], doc)
        return done and done[0]

    def link(m):
        bang, label, target, title = m.groups()
        label = LINK.sub(link, label)
        where = resolve(target)
        if not where:
            return f"{bang}[{label}]({KEPT}{target}{title})"
        full, anchor = where
        if bang:
            copy = local_picture(target)
            if copy:
                return f"![{label}]({KEPT}{copy})"
        if full == path and anchor:
            return f"[{label}]({KEPT}{anchor})"
        held = HELD.get((tree.root, full))
        if held:
            return f"[{label}]({KEPT}#doc:{held})"      # the page finds a module that has it
        if tree.tracked(full):
            # A picture that is not copied, a drawing in SVG for one, is a link: GitHub has a page for it, not an image.
            return f"[{label or Path(full).name}]({KEPT}{tree.url(full)}{anchor}{title})"
        return label        # nowhere to go

    def src(m):
        copy = local_picture(m.group(3))
        return f"{m.group(1)}{m.group(2)}{copy}{m.group(2)}" if copy else m.group(0)

    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            line = SRC.sub(src, LINK.sub(link, line)).replace(KEPT, "")
        out.append(line)
    return "\n".join(out).strip() + "\n"


def write_doc(doc):
    tree, path = DOCS[doc]
    source = tree.root / path
    if not source.exists():
        return False
    data = {
        "source": path, "repo": tree.repo, "branch": tree.ref, "state": tree.state(path), "copied": str(date.today()),
        "url": tree.url(path) if tree.tracked(path) else None,
        "md": rewrite(doc, tree, path, source.read_text()),
    }
    out = OUT / f"{doc}.js"
    if out.exists():
        # The same document as the last time keeps the day it was copied.
        text = out.read_text()
        old = json.loads(text[text.index("{", text.index("FOCUS.doc(")):text.rindex("}") + 1])
        if {**old, "copied": data["copied"]} == data:
            return True
    out.write_text(
        f"/* A copy of {path} from {tree.repo}, {data['state']}, made by rack/tools/docs.py. Do not edit. */\n"
        f"FOCUS.doc({json.dumps(doc)}, {json.dumps(data, ensure_ascii=False, indent=1)});\n")
    return True


def controls(module):
    """{width in mm, list of [kind, label, x mm, y mm, note]} for the modules whose control map is in reach."""
    if module in ("mini-duo", "mini-x"):
        x = module == "mini-x"
        rows = []
        with (REPO / "modulation" / ("Mini-Rastouille-X/hardware/XAxes.csv" if x else "Mini-Rastouille/hardware/CAD/Axes.csv")).open() as f:
            for r in csv.DictReader(f):
                part, label = r["Part"], r["Function"]
                if part == "Rail":
                    continue
                kind = {"RV": "pot", "SW": "button", "LCD": "display", "J": "jack"}[part.rstrip("0123456789")]
                note = ""
                if kind == "jack":
                    note = "output" if label.startswith(("OUT", "EOR", "GATE")) else "input"
                rows.append(["encoder" if label == "EDIT" else kind, label, float(r["X mm"]), float(r["Y mm"]), note])
        return {"width": 20.02 if x else 40.34, "list": rows}
    if module in DOSEUR:
        with CSV.open() as f:
            rows = [[KIND[r["symbol_refs"].split()[0].rstrip("0123456789")], r["panel_id"], float(r["x_mm"]), float(r["y_mm"]), r["function"]]
                    for r in csv.DictReader(f) if r["module"] == DOSEUR[module]]
        return {"width": PANELS[DOSEUR[module]][1], "list": rows}
    if module in NLC:
        folder = REPO / "NLC" / module
        # The control map has every hole. Which jacks are outputs is in the design file, when there is one.
        design = folder / "design.json"
        outputs = {c["ref"] for c in json.loads(design.read_text())["controls"] if c.get("output")} if design.exists() else None
        rows = []
        with (folder / "control-map.csv").open() as f:
            for r in csv.DictReader(f):
                note = " / ".join(x for x in (r["Lever up"], r["Lever centre"], r["Lever down"]) if x)
                if r["Type"] == "jack" and outputs is not None:
                    note = "output" if r["Reference"] in outputs else "input"
                rows.append([KINDS.get(r["Type"], r["Type"]), r["Label"] or r["Reference"], float(r["X mm"]), float(r["Y mm"]), note])
        # The picture of the rack is the whole panel at 8 px per mm.
        return {"width": round(Image.open(RACK / "panels" / f"{module}.webp").width / 8, 2), "list": rows}
    if module in toil:
        file = toil[module].root / "PanelDesign/hole-map.json"
        if not file.exists():
            return None
        d = json.loads(file.read_text())
        rows = [[KINDS.get(h["kind"].lower(), h["kind"].lower()), h.get("label") or "", round(h["x"], 2), round(h["y"], 2), ""]
                for h in d["holes"] if h["kind"].lower() != "mount"]
        return {"width": d["width_mm"], "list": rows}
    return None


def main(prefixes):
    OUT.mkdir(exist_ok=True)
    index_file = OUT / "index.js"
    index = {}
    if index_file.exists():
        index = json.loads(index_file.read_text().split("=", 1)[1].rstrip().rstrip(";"))
    wanted = lambda name: not prefixes or name.startswith(tuple(prefixes))
    written = {doc for doc in DOCS if any(wanted(m) for m, shelf in SHELF.items() if any(d == doc for d, _ in shelf)) and write_doc(doc)}
    for module in sorted({*SHELF, *PICTURES}):
        if not wanted(module):
            continue
        had = index.get(module, {})
        docs = [[doc, title] for doc, title in SHELF.get(module, []) if (OUT / f"{doc}.js").exists()]
        pics = []
        for tree, path, caption in PICTURES.get(module, []):
            done = picture(tree, path, module)
            if done:
                pics.append([*done, caption])
        entry = {"docs": docs}
        # A source that is not on this machine keeps what an earlier run found.
        entry["pictures"] = pics or had.get("pictures", [])
        found = controls(module)
        if found or had.get("controls"):
            entry["controls"] = found or had["controls"]
        index[module] = entry
    lines = ["/* Written by rack/tools/docs.py: what the modules page has for each module. Do not edit by hand.",
             "   docs are [document, name], pictures [file, width, height, caption], controls [kind, label, x mm, y mm, note]. */",
             "window.RACK_DOCS = {"]
    lines += [f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in sorted(index.items())]
    lines[-1] = lines[-1].rstrip(",")
    index_file.write_text("\n".join(lines) + "\n};\n")
    skipped = sorted(doc for doc in DOCS if doc not in written and not (OUT / f"{doc}.js").exists())
    print(f"{len(written)} documents, {len(pictures_done)} pictures, {len(index)} modules in the index")
    if skipped:
        print("no source for: " + " ".join(skipped))


if __name__ == "__main__":
    main(sys.argv[1:])
