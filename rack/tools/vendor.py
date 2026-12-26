#!/usr/bin/env python3
"""Copy the standalone player pages of the module sources into rack/vendor, as scripts the rack can load from disk.

Rastouille lives in this checkout. The clock comes from its own worktree. Each one is a single HTML file. A copy is written as
rack/vendor/<name>.js, which hands the page source to RACK.vendor(). The first line of each copy
names its source and commit.

    python3 rack/tools/vendor.py            # every page
    python3 rack/tools/vendor.py tapage     # only the names that start with "tapage"

Tapage has no copy of its own: the page of the Tapage and Nocturne pair serves both.

RACK_WORKTREES is the folder that holds one checkout per branch. It defaults to the parent of this checkout.
"""
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TREES = Path(os.environ.get("RACK_WORKTREES", REPO.parent))

# name: (checkout folder or None for this tree, path inside it)
PAGES = {
    "tapage-nocturne": ("clock-codex", "clocks/Nocturne/Nocturne.html"),
    "rastouille": (None, "modulation/Rastouille-X/Rastouille-X.html"),
    "rastouille-j": (None, "modulation/Rastouille-J/Rastouille-J.html"),
}


def git(tree, *args):
    return subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True).stdout.strip()


def main(prefixes):
    for name, (tree, path) in PAGES.items():
        if prefixes and not any(name.startswith(p) for p in prefixes):
            continue
        worktree = TREES / tree if tree else REPO
        source = worktree / path
        if not source.exists():
            print(f"skipped {name}: {source} is not there")
            continue
        commit = git(worktree, "log", "-1", "--format=%h", "--", path)
        branch = git(worktree, "rev-parse", "--abbrev-ref", "HEAD") or tree
        dirty = git(worktree, "status", "--porcelain", "--", path)
        state = (f"commit {commit}" + (" plus local changes" if dirty else "")) if commit else "not committed yet"
        out = REPO / "rack/vendor" / f"{name}.js"
        out.parent.mkdir(exist_ok=True)
        if name == "rastouille-j":
            # The inspector also links to the printable, standalone controller.
            (REPO / "rack" / "joystick.html").write_bytes(source.read_bytes())
        out.write_text(
            f"/* A copy of {path} on branch {branch}, {state}, made {date.today()} by rack/tools/vendor.py. Do not edit. */\n"
            f"RACK.vendor({json.dumps(name)}, {json.dumps(source.read_text(), ensure_ascii=False)});\n"
        )
        print(f"{out.relative_to(REPO)}: {out.stat().st_size // 1024} KB from {branch}, {state}")


if __name__ == "__main__":
    main(sys.argv[1:])
