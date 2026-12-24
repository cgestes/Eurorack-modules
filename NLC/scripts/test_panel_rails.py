"""Exercise the module mounting rule with KiCad plots in a temporary directory."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from klayout import db

from audit_panel_rails import audit
import panel


def check(hp, width):
    design = dict(slug="test", name="TEST", width=width, height=128.5, hp=hp, controls=[])
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        empty = db.Region()
        panel.kicad(design, empty, empty, empty, directory=folder, rear=empty)

        def export(*args):
            subprocess.run(
                [
                    "kicad-cli",
                    "pcb",
                    "export",
                    *args,
                    "-o",
                    tmp + "/",
                    folder / "test-panel.kicad_pcb",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )

        export("gerbers", "-l", "Edge.Cuts")
        export("drill", "--excellon-separate-th", "--excellon-oval-format", "alternate")
        report = audit("test", hp, folder)
        count = 2 if hp <= 7 else 4
        assert report["passed"] and len(report["slots"]) == count, (hp, report)
        if hp == 7:
            # Two valid threaded positions on the same rail must fail.
            (drill,) = folder.glob("*NPTH.drl")
            drill.write_text("M48\nMETRIC\nT1C3.400\n%\nT1\nX57.5Y-53.0\nX62.58Y-53.0\nM30\n")
            invalid = audit("test", hp, folder)
            assert len(invalid["slots"]) == 2 and all(s["fits"] for s in invalid["slots"])
            assert not invalid["passed"]


if __name__ == "__main__":
    for hp, width in enumerate((4.8, 9.8, 14.9, 19.9, 25.1, 30, 35.2, 40.32, 45.4), start=1):
        check(hp, width)
    print("Rack mounting verified from 1 to 9 HP, including rejection of two top holes.")
