# MODUL.ARCORE / Eurorack modules

Native KiCad module designs and matched panels.

**[Rackapp](rack/index.html)** · [Modules](rack/modules.html) · [Parts](rack/parts.html) · [Prototype library](rack/modules.html#prototypes) · [Layout and workflow](REPOSITORY-LAYOUT.md)

Each subject keeps its designs under `modules/<rack-id>/` and its playable studies under `prototypes/`. Open Rackapp from disk to browse versions and launch a player. [Add a module](rack/README.md#add-or-change-a-module) or [register a prototype](REPOSITORY-LAYOUT.md#6-add-a-prototype).

## Production

[Modulation](modulation/production/README.md) · [Mixers](mixers/production/README.md) · [Clocks](clocks/production/README.md) · [Blanks](blanks/production/README.md) · [NLC](NLC/production/README.md)

Each collection keeps its production jobs in `production/`. A **set** is one breakaway carrier. A **faceplate** is a mechanical front. Git stores the released Gerbers and drills unpacked. To make the local upload ZIPs from a checkout, run one of these commands with Python 3.

```sh
python3 tools/gerbers.py                         # all collections
python3 tools/gerbers.py modulation              # one collection
python3 tools/gerbers.py doseur-set              # one set
python3 tools/gerbers.py --list
python3 tools/gerbers.py --check
```

Upload the ZIP inside the chosen job folder. Add that job's BOM and CPL separately for assembly. See [repository layout and release conventions](REPOSITORY-LAYOUT.md) for naming, revisions, prototypes and fabrication history.

In a new clone, run `python3 -m unittest discover -s tools` once before your first commit. It turns on the [hook](.githooks/pre-commit) that checks every later commit. It needs Python 3.11 or newer.

## Collections and design guides

- [Fabrication log](FAB.md) tracks the Toil and Doseur modules sent to fab.
- [NLC collection](NLC/README.md): Nonlinearcircuits-based modules, with their CAD, panels, BOMs, previews, build tools and reviews.
- [Mixers](mixers/README.md) includes the selected [Doseur P5.1 stereo mixer](mixers/modules/doseur/README.md) and routed [Doseur Send](mixers/modules/doseur-send/README.md) and [Doseur CV](mixers/modules/doseur-cv/README.md) expanders.
- [Clocks](clocks/README.md): Tapage, its expander Nocturne and the LINK study.
- [LINK](clocks/link/README.md): clock, tempo changes and patterns on one patch cable. Simulated, with a breadboard test ready to build.
- [Tapage](clocks/modules/tapage/README.md) is a playable 10 HP master clock with six configurable clocks, tempo ramps, [Pico 2 schematics](clocks/modules/tapage/output/pdf/Tapage-M2.pdf), [routed M2 boards](clocks/modules/tapage/output/pdf/Tapage-M2-Boards.pdf) and a rear [EXP-26 header](clocks/modules/tapage/hardware/README.md#expander-contract).
- [Nocturne](clocks/modules/nocturne/README.md) adds six digital inputs, three CV inputs and six configurable clocks in 8 HP. [Play the 18 HP pair](clocks/prototypes/Nocturne.html) or inspect the [N1 routing](clocks/modules/nocturne/output/pdf/Nocturne-N1-Boards.pdf). [JLCPCB uploads for both modules](clocks/production/README.md) include separate electronics and faceplate ZIPs.
- [Rastouille](modulation/README.md) ([JLCPCB prototype uploads](modulation/JLCPCB.md)) includes the four-channel Pico 2 modulator and the [8 HP Mini Duo with optional Mini X](modulation/modules/mini-duo/README.md). [Play it with the joystick](https://cgestes.github.io/Eurorack-modules/#rastouille-j) or explore the [S7.5 boards and 4 HP X](modulation/modules/rastouille/hardware/README.md), [12 HP J](modulation/modules/rastouille-j/hardware/README.md) and [gesture looper firmware](modulation/modules/rastouille-j/hardware/looper/README.md).
- [Melody](melody/README.md): [Detonneur](melody/modules/detonneur/README.md), a playable study that writes three voices of melody from Tapage's clock, and its two proposed expanders: [Derailleur](melody/modules/derailleur/README.md), with twelve effects, and [Dynamiteur](melody/modules/dynamiteur/README.md), with twelve fills and a kick that follows the chords.
- [Voices](voices/README.md) includes [Forge](voices/FORGE.md), a simulated 54 HP voice with independent wavetable banks. [Compare the banks](voices/prototypes/forge-wavetables.html) and open a sound in Forge. [Chimère](voices/CHIMERE.md) moves one held note between four voices, and [Beyond the kick](voices/BEYOND-THE-KICK.md) compares them over a BAMBAM kick.
- [Percussion](percussion/README.md) includes the [Cisaille listening study](percussion/prototypes/cisaille.html), [Cogneuse](percussion/modules/cogneuse/README.md) drum voice study, the [Fonderie](percussion/FONDERIE.md) stereo percussion study and [BAMBAM Core + Fracas](percussion/prototypes/bambam-fracas.html#sag-bite). [Browse the six BAMBAM prototypes](rack/modules.html#bambam/prototypes).
- [Blanks de dingue](blanks/README.md): 19 reversible blank panels from 1 to 24 HP, with artwork, build tools, checks and order files.
- [Rack](rack/README.md): a page that opens from disk to build a full system from our modules, the blanks, Toil and NLC, and to patch and play the ones that already have an engine. Its modules page takes them one at a time, with their documents, their curves and a bench to experiment on.
- [Panel style](PANEL-STYLE.md) defines the logo, lettering and finish. The [panel design guide](PANEL-DESIGN.md) covers [playing, patching and recall](PANEL-DESIGN.md#playing-patching-and-recall), control dimensions, artwork clearances and fit checks.
- [Panel hardware](hardware/README.md) covers preferred Thonk and Tayda parts and the current NLC bracket fit warning.
- [Reusable audio blocks](hardware/AUDIO-BLOCKS.md) documents our vetted `SSI2164`/`OPA1679` mixer core, clickless VCA muting, headphone output stage, MOSFET power entry, and differential inter-board links.
- [Design checklist](DESIGN-CHECKLIST.md): read first. Default decisions and lessons to tick through before routing and again before ordering.
- [PCB design guidelines](PCB-DESIGN.md): shared requirements for every collection, including polarity protection, bypass placement and fabrication checks.

Keep collection-specific assets and instructions inside their collection directory. Independent designs, including the mixer, belong outside `NLC/`. The PCB and panel design guidelines and the local Python environment are shared at the repository root.
