"""Cross-check source references after moving modules without replotting boards."""
import hashlib
import json
import re
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
# KiCad files under modules/ that are not a board of their own.
NOT_A_BOARD = {
    "mixers/modules/doseur/Panel": "carrier for Engine and Face",
    "mixers/modules/doseur-send/Panel": "carrier for Engine and Face",
    "mixers/modules/doseur-cv/Panel": "carrier for Engine and Face",
    "modulation/modules/rastouille-j/hardware/host-68R/Rastouille-Core": "RAS-CORE with 68 ohms at R1",
}
KICAD = (".kicad_pro", ".kicad_sch", ".kicad_pcb")
# Defined once, in tools/boardkit.
SHARED = (
    "lettering read_study region family_mark rack_mounts repair separate defects "
    "write_rule require_rule require_clear raster_poly zstack"
).split()


def tracked(*patterns):
    out = subprocess.check_output(["git", "ls-files", "-z", *patterns], cwd=ROOT, text=True)
    return [ROOT / f for f in out.split("\0") if f and (ROOT / f).is_file()]


def words(text):
    return " ".join(text.split())


class ModuleLayout(unittest.TestCase):
    def test_board_ids(self):
        """Each module lists its boards, with the revision in KiCad and the text on the board."""
        owner, seen, listed = {}, set(), set()
        for manifest in sorted(ROOT.glob("*/modules/*/module.toml")):
            module = manifest.parent
            for board in tomllib.loads(manifest.read_text()).get("boards", []):
                name = board["id"] + " " + board["rev"]
                with self.subTest(module=module.name, board=name):
                    self.assertRegex(board["id"], r"^[A-Z0-9]+(-[A-Z0-9]+)*$")
                    self.assertEqual(owner.setdefault(board["id"], module.name), module.name)
                    self.assertNotIn(name, seen)
                    seen.add(name)
                    folder = (module / board["path"]).resolve()
                    files = [f for f in folder.glob("*.kicad_pcb") if not f.name.startswith(("~", "_"))]
                    self.assertEqual(len(files), 1, folder)
                    listed.add(folder)
                    text = files[0].read_text()
                    rev = re.search(r'\(title_block.*?\(rev "([^"]*)"', text, re.S)
                    self.assertIn(board["rev"], rev[1].split(), files[0])
                    # Most fronts draw their lettering as shapes. Only real text can be compared.
                    silk = [
                        words(t)
                        for t, body in re.findall(r'\(gr_text "((?:[^"\\]|\\.)*)"(.*?)\n\t\)', text, re.S)
                        if "SilkS" in body
                    ]
                    if silk:
                        for line in board.get("printed", []):
                            self.assertIn(line, silk)
        for file in tracked("*/modules/*.kicad_pcb"):
            folder = file.parent.relative_to(ROOT).as_posix()
            with self.subTest(folder=folder):
                self.assertTrue(file.parent in listed or folder in NOT_A_BOARD, "missing from module.toml")

    def test_subject_guides(self):
        subjects = {f.parent for name in ("modules", "prototypes") for f in ROOT.glob("*/" + name)}
        for folder in sorted(subjects):
            with self.subTest(subject=folder.name):
                self.assertTrue((folder / "README.md").is_file(), "missing README.md")

    def test_module_top_level(self):
        """Recordings and ZIPs have their own folders, and the top stays short."""
        top = {}
        for file in tracked("*/modules/*"):
            parts = file.relative_to(ROOT).parts
            if len(parts) == 4:
                top.setdefault("/".join(parts[:3]), []).append(parts[3])
        for module, files in top.items():
            with self.subTest(module=module):
                self.assertEqual([f for f in files if f.lower().endswith((".wav", ".zip"))], [])
                self.assertLessEqual(len(files), 15, sorted(files))

    def test_shared_code(self):
        copies = re.compile(r"^def (%s)\(" % "|".join(SHARED), re.M)
        kit = ROOT / "tools/boardkit"
        defined = {name for file in kit.glob("*.py") for name in copies.findall(file.read_text())}
        self.assertEqual(defined, set(SHARED))
        for file in tracked("*.py"):
            if kit not in file.parents:
                with self.subTest(file=file.relative_to(ROOT).as_posix()):
                    self.assertEqual(copies.findall(file.read_text()), [], "import it from tools/boardkit")

    def test_no_kicad_archives(self):
        """The repository already holds the KiCad files. A ZIP of them goes stale."""
        for file in tracked("*.zip"):
            with self.subTest(file=file.relative_to(ROOT).as_posix()), ZipFile(file) as z:
                self.assertEqual([n for n in z.namelist() if n.endswith(KICAD)], [])

    def test_offline_copies(self):
        for tool in ("catalog.py", "vendor.py", "parts.py"):
            with self.subTest(tool=tool):
                subprocess.run([sys.executable, ROOT / "rack/tools" / tool, "--check"], check=True)

    def test_modulation_sources(self):
        folder = ROOT / "modulation"
        for receipt, field in (("uploads.json", "board_sha256"), ("production/boards/verified.json", "sha256")):
            for name, board in json.loads((folder / receipt).read_text()).items():
                if name == "files":
                    continue
                with self.subTest(job=name):
                    source = folder / board["source"]
                    self.assertTrue(source.is_file(), source)
                    self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), board[field])

    def test_nlc_projects(self):
        folder = ROOT / "NLC"
        for m in json.loads((folder / "collection.json").read_text())["modules"]:
            if m.get("implementation_exists"):
                with self.subTest(module=m["id"]):
                    for key in ("electronics_project", "panel_board", "preview"):
                        self.assertTrue((folder / m[key]).is_file(), m[key])
