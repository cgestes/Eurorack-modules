# Boardkit

Board and panel code shared by every subject. One copy, so a fix reaches every module.

| File | What it does | Runs with |
|---|---|---|
| [via_rules.py](via_rules.py) | Writes and requires the DRC rule that keeps vias out of solder pads. `measure()` checks the drilled holes on a board. | Python 3. `measure()` needs KiCad's Python. |
| [artwork.py](artwork.py) | Turns DIN lettering and SVG drawings into shapes, in millimetres. | Python 3.12 |
| [geometry.py](geometry.py) | Finds copper, mask and print that is too thin or too close for the fab, and repairs it. | Python 3.12 |
| [drawing.py](drawing.py) | Curves, ribbons and label boxes. Keeps an illustration clear of the controls. | Python 3.12 |
| [panel.py](panel.py) | Rack screws, holes and the MODUL.ARCORE mark. Writes a front as a KiCad board. | Python 3.12 |
| [dump.py](dump.py) | Saves a board's copper as JSON for the field solver. | KiCad's Python |
| [field.py](field.py) | Calculates the stray capacitance between nets. | Python 3.12 with numpy and scipy |

## Use it in a script

`boardkit` is a package inside `tools/`. Add that folder to the path, then import what you need.

```python
sys.path.insert(0, str(Path(__file__).resolve().parents[N] / "tools"))  # N levels up to the repository root
from boardkit.artwork import lettering
```

A script that gets copied to a build folder cannot find `tools/` this way. Set `PYTHONPATH` to `tools/` in the shell script that copies it, as [Rastouille's rebuild](../../modulation/modules/rastouille/hardware/rebuild.sh) does.

The packages for the panel code are in [blanks/requirements.txt](../../blanks/requirements.txt). The lettering needs DIN Condensed Bold and DIN Alternate Bold, which come with macOS. Set `DIN_DIR` if they are elsewhere.

## Rules

- **Import these files, and make changes here.** A module with its own copy misses later fixes. A test refuses copies of the main functions.
- Keep the code compatible with Python 3.9, the version inside KiCad.
- Put code here only when two subjects use it. Code used by one subject stays with that subject.
- After a change, run `NLC/scripts/test_via_rules.py` with KiCad's Python and rebuild the panels that use the function you changed. Released Gerbers stay as they are.
- [clocks/fab](../../clocks/fab/README.md) records a checksum of `geometry.py` and `via_rules.py`. After changing either, run its build again.
