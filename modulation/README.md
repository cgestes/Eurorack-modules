# Rastouille modulation modules

[Play in the rack](https://cgestes.github.io/Eurorack-modules/#rastouille) · [Four-channel controls and patches](prototype/README.md) · [Mini controls and patches](mini/README.md)

## Current hardware

| Module | Width | Offline player | Hardware and status |
|---|---:|---|---|
| Rastouille | 16 HP | [Four channels and quantizer](prototype/Rastouille.html) | [S7.5 Core, Panel and diagnostics](prototype/routing-s7.5/README.md) · Routed |
| Rastouille X | 4 HP | [Four MOD knobs and CV5–6](prototype/Rastouille-X.html) | [Passive X and faceplate](prototype/routing-s7.5/README.md) · Routed with S7.5 |
| Rastouille J | 12 HP | [Joystick and gesture recorder](prototype/studies/joystick/Rastouille-J.html) | [J1.0 and matched Core](prototype/routing-j1/README.md) · Routed · [Pico 2 looper](prototype/routing-j1/looper/README.md) |
| Mini Rastouille Duo | 8 HP | [Nine-jack Duo](mini/Mini-Rastouille.html) | [D9X.1 Core and Panel](mini/D9X/README.md) · Unrouted |
| Mini X | 4 HP | [Shared CV and two gates](mini/D9X/Mini-Rastouille-X.html) | [D9X.1 expander and harness](mini/D9X/README.md) · Unrouted |

**Choose X or J for the 16 HP module.** Both use Core J6. For the 10 kΩ joystick, use the [matched 68 Ω Core](prototype/routing-j1/host-68R/Rastouille-Core/Rastouille-Core.kicad_pro). Mini X belongs to the Duo and uses its own 12-pin J4 cable.

The hardware needs physical fit and bench checks. The browser players demonstrate the modulation modes. The S7.5 diagnostic and J looper are separate Pico 2 programs.

## Browser studies

Open any player directly from disk. [Compare the five modes](prototype/Rastouille-modes.html), [try the twelve shapes](prototype/Rastouille-shapes.html) or [explore the earlier prototypes and engineering studies](prototype/studies/README.md). The [player sources and checks](prototype/src) rebuild the four main pages.

Older board revisions are available in Git history.
