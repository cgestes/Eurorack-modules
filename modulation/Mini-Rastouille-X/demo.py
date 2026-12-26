"""Publish the offline study with X selected even after renaming or downloading."""
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here.parent / "Mini-Rastouille/Mini-Rastouille.html").read_text()
needle = '<option value="d9x">'
assert src.count(needle) == 1
(here / "Mini-Rastouille-X.html").write_text(src.replace(needle, '<option value="d9x" selected>'))
