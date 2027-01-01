# Clocks

[Play Tapage fullscreen](prototypes/Tapage.html?fullscreen=1) · [Play fullscreen with Nocturne](prototypes/Nocturne.html?fullscreen=1)

| Module | State | Start here |
|---|---|---|
| **Tapage** · 10 HP | Playable, with M2.0 boards routed. Master clock with six clock outputs, tempo ramps and four transport outputs. | [Play it](prototypes/Tapage.html) · [Guide](modules/tapage/README.md) · [Hardware](modules/tapage/hardware/README.md) |
| **Nocturne** · 8 HP | Playable next to Tapage, with the N1.0 board routed. Six more clocks, six trigger inputs and three CV inputs. | [Play the pair](prototypes/Nocturne.html) · [Guide](modules/nocturne/README.md) · [Hardware](modules/nocturne/hardware/README.md) |

Nocturne has no processor. It sits to the right of Tapage and connects to it with a ribbon. Neither module has been built or measured yet.

[LINK](link/README.md) is a study of its own: clock, tempo changes and patterns on one patch cable. It is simulated, and a [breadboard test](link/bench/README.md) is ready to build. [Explore the results](prototypes/Link-simulation.html)

## Order the boards

[Production](production/README.md) has the four JLCPCB jobs with their settings and open checks. Run `python3 tools/gerbers.py clocks` from the repository root to make the ZIPs. [How the files are checked](fab/README.md)

| Folder | What is in it |
|---|---|
| [modules/](modules) | Each module with its guide, KiCad boards and firmware |
| [prototypes/](prototypes/index.toml) | The pages you can play |
| [production/](production/README.md) | Released Gerbers, BOMs and placements |
| [fab/](fab/README.md) | The scripts that export and check those files |
| [link/](link/README.md) | The one-cable study |
