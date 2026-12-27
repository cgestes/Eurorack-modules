# Rastouille modulation modules

**[PCBA for Rastouille and J](production/README.md)** · [Bare-board uploads](JLCPCB.md) · [Play in the rack](https://cgestes.github.io/Eurorack-modules/#rastouille) · [Four-channel controls and patches](modules/rastouille/README.md) · [Mini controls and patches](modules/mini-duo/README.md)

## Current hardware

| Module | Width | Offline player | Hardware and status |
|---|---:|---|---|
| [Rastouille](modules/rastouille/README.md) | 16 HP | [Four channels and quantizer](prototypes/Rastouille.html) | [S7.5 Core, Panel and diagnostics](modules/rastouille/hardware/README.md) · Routed |
| [Rastouille X](modules/rastouille-x/README.md) | 4 HP | [Four MOD knobs and CV5–6](prototypes/Rastouille-X.html) | [Passive X and faceplate](modules/rastouille-x/README.md) · Routed with S7.5 |
| [Rastouille J](modules/rastouille-j/README.md) | 12 HP | [Joystick and gesture recorder](prototypes/Rastouille-J.html) | [J1.0 and matched Core](modules/rastouille-j/hardware/README.md) · Routed · [Pico 2 looper](modules/rastouille-j/hardware/looper/README.md) |
| [Mini Rastouille Duo](modules/mini-duo/README.md) | 8 HP | [Nine-jack Duo](prototypes/Mini-Rastouille.html) | [D9X.1 Core and Panel](modules/mini-duo/hardware/CAD) · Routed R01 · Engineering review |
| [Mini X](modules/mini-x/README.md) | 4 HP | [Shared CV and two gates](prototypes/Mini-Rastouille-X.html) | [D9X.1 expander and harness](modules/mini-x/README.md) · Routed R01 · Engineering review |

**Choose X or J for the 16 HP module.** Both use Core J6. For the 10 kΩ joystick, use the [matched 68 Ω Core](modules/rastouille-j/hardware/host-68R/Rastouille-Core/Rastouille-Core.kicad_pro). Mini X belongs to the Duo and uses its own 12-pin J4 cable.

The hardware needs physical fit and bench checks. The browser players demonstrate the modulation modes. The [five-mode player, meter](modules/rastouille/hardware/performance/README.md), diagnostic and J looper are separate Pico 2 programs.

## Browser studies

Open any player directly from disk. [Compare the five modes](prototypes/Rastouille-modes.html), [try the twelve shapes](prototypes/Rastouille-shapes.html) or [explore the earlier prototypes and engineering studies](modules/rastouille/studies/README.md). The [player sources and checks](modules/rastouille/src) rebuild the four main pages.

Older board revisions are available in Git history.
