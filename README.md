# MODUL.ARCORE / Eurorack modules

Native KiCad module designs and matched panels.

- [NLC collection](NLC/README.md): Nonlinearcircuits-based modules, with their CAD, panels, BOMs, previews, build tools and reviews.
- [Mixers](mixers/README.md) includes the selected [Doseur P5.1 stereo mixer](mixers/Doseur/README.md) and routed [Doseur Send](mixers/Doseur-Send/README.md) and [Doseur CV](mixers/Doseur-CV/README.md) expanders.
- [Cadenceur](clock/README.md): 14 HP clock and trigger module, playable concept.
- [Rastouille](modulation/prototype/README.md) is a four-channel Pico 2 modulator. [Play it with the joystick](https://cgestes.github.io/Eurorack-modules/#rastouille-j) or explore the [S7.5 boards and 4 HP X](modulation/prototype/routing-s7.5/README.md), [12 HP J](modulation/prototype/routing-j1/README.md) and [gesture looper firmware](modulation/prototype/routing-j1/looper/README.md).
- [Blanks de dingue](blanks/README.md): 19 reversible blank panels from 1 to 24 HP, with artwork, build tools, checks and order files.
- [Rack](rack/README.md): a page that opens from disk to build a full system from our modules, the blanks, Toil and NLC, and to patch and play the ones that already have an engine. Its modules page takes them one at a time, with their documents, their curves and a bench to experiment on. It includes [Cogneuse](rack/cogneuse.html), a playable study of a 909-style drum voice with its pros and cons.
- [Panel style](PANEL-STYLE.md) covers the bottom logo, lettering, illustrations and fabrication checks.
- [Panel hardware](hardware/README.md) covers preferred Thonk and Tayda parts and the current NLC bracket fit warning.
- [Reusable audio blocks](hardware/AUDIO-BLOCKS.md) documents our vetted `SSI2164`/`OPA1679` mixer core, clickless VCA muting, headphone output stage, MOSFET power entry, and differential inter-board links.
- [Design checklist](DESIGN-CHECKLIST.md): read first. Default decisions and lessons to tick through before routing and again before ordering.
- [PCB design guidelines](PCB-DESIGN.md): shared requirements for every collection, including polarity protection, bypass placement and fabrication checks.

Keep collection-specific assets and instructions inside their collection directory. Independent designs, including the mixer, belong outside `NLC/`. The PCB design guidelines and local Python environment are shared at the repository root.
