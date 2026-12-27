"""Location of each Doseur project and its KiCad footprint library."""

import os
import re
import shutil
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1]
MIXERS = SHARED.parent
CIRCUITS = SHARED / "circuits"
FOOTPRINTS = SHARED / "footprints/MixerLocal.pretty"
ARCHIVE = MIXERS / "archive/previous-layouts"
PRODUCTS = {
    "B-MIX": MIXERS / "modules/doseur",
    "B-SEND": MIXERS / "modules/doseur-send",
    "B-CV": MIXERS / "modules/doseur-cv",
}


sys.path.insert(0, str(MIXERS.parent / "tools"))
import gerbers as uploads


def set_job(product):
    slug = {"doseur": "doseur-main", "B-SEND": "doseur-send", "B-CV": "doseur-cv"}.get(
        product.name, product.name.lower()
    )
    return MIXERS / "production/sets" / (slug + "-set")


def historical_job(revision, board):
    return MIXERS / "production/archive" / f"doseur-{revision.lower()}-{board.lower()}"


def circuit(module):
    """P5 has one schematic. The expanders add their stack during PCB generation."""
    if module == "B-MIX":
        return PRODUCTS[module] / "Schematic"
    return CIRCUITS / module


def footprints(folder):
    """Share the checked-in library. Give temporary projects a portable local copy."""
    if folder.parent == CIRCUITS or folder.parent in PRODUCTS.values():
        uri = Path(os.path.relpath(FOOTPRINTS, folder)).as_posix()
    else:
        uri = FOOTPRINTS.name
        shutil.copytree(FOOTPRINTS, folder / uri, dirs_exist_ok=True)
    (folder / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "MixerLocal")(type "KiCad")'
        f'(uri "${{KIPRJMOD}}/{uri}")(options "")(descr "Mixer prototype footprints")))\n'
    )


def install_schematic(source, destination):
    shutil.copytree(
        source, destination, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("MixerLocal.pretty", "fp-lib-table"),
    )
    footprints(destination)


def copy_board_libraries(source, destination):
    """Relocate KiCad library paths for schematic and PCB checks in a scratch directory."""
    table = (source / "fp-lib-table").read_text()
    for uri in re.findall(r'\(uri "\$\{KIPRJMOD\}/([^"]+)"', table):
        library = source / uri
        shutil.copytree(library, destination / library.name, dirs_exist_ok=True)
        table = table.replace("${KIPRJMOD}/" + uri, "${KIPRJMOD}/" + library.name)
    (destination / "fp-lib-table").write_text(table)
