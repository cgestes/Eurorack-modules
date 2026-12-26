# Rastouille modulation modules

**[PCBA for Rastouille and J](JLCPCB_PCBA/README.md)** · [Bare-board uploads](JLCPCB.md) · [Play in the rack](https://cgestes.github.io/Eurorack-modules/#rastouille) · [Four-channel controls and patches](Rastouille/README.md) · [Mini controls and patches](Mini-Rastouille/README.md)

## Current hardware

| Module | Width | Offline player | Hardware and status |
|---|---:|---|---|
| [Rastouille](Rastouille/README.md) | 16 HP | [Four channels and quantizer](Rastouille/Rastouille.html) | [S7.5 Core, Panel and diagnostics](Rastouille/hardware/README.md) · Routed |
| [Rastouille X](Rastouille-X/README.md) | 4 HP | [Four MOD knobs and CV5–6](Rastouille-X/Rastouille-X.html) | [Passive X and faceplate](Rastouille-X/README.md) · Routed with S7.5 |
| [Rastouille J](Rastouille-J/README.md) | 12 HP | [Joystick and gesture recorder](Rastouille-J/Rastouille-J.html) | [J1.0 and matched Core](Rastouille-J/hardware/README.md) · Routed · [Pico 2 looper](Rastouille-J/hardware/looper/README.md) |
| [Mini Rastouille Duo](Mini-Rastouille/README.md) | 8 HP | [Nine-jack Duo](Mini-Rastouille/Mini-Rastouille.html) | [D9X.1 Core and Panel](Mini-Rastouille/hardware/CAD) · Unrouted |
| [Mini X](Mini-Rastouille-X/README.md) | 4 HP | [Shared CV and two gates](Mini-Rastouille-X/Mini-Rastouille-X.html) | [D9X.1 expander and harness](Mini-Rastouille-X/README.md) · Unrouted |

**Choose X or J for the 16 HP module.** Both use Core J6. For the 10 kΩ joystick, use the [matched 68 Ω Core](Rastouille-J/hardware/host-68R/Rastouille-Core/Rastouille-Core.kicad_pro). Mini X belongs to the Duo and uses its own 12-pin J4 cable.

The hardware needs physical fit and bench checks. The browser players demonstrate the modulation modes. The [five-mode player, meter](Rastouille/hardware/performance/README.md), diagnostic and J looper are separate Pico 2 programs.

## Browser studies

Open any player directly from disk. [Compare the five modes](Rastouille/Rastouille-modes.html), [try the twelve shapes](Rastouille/Rastouille-shapes.html) or [explore the earlier prototypes and engineering studies](Rastouille/studies/README.md). The [player sources and checks](Rastouille/src) rebuild the four main pages.

Older board revisions are available in Git history.
