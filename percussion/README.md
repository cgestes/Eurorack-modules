# Percussion

| Module | State | Start here |
|---|---|---|
| **Cisaille** · 24 HP | A listening study comparing three ways to share drum voices. No circuit yet. | [Play the comparison](prototypes/cisaille.html) · [Guide](modules/cisaille/README.md) · [17-second demo](prototypes/media/cisaille.wav) · [Rackapp](../rack/modules.html#cisaille/prototypes) |
| **Cogneuse** · 24 HP | A playable sound study, with no circuit. | [Play it](prototypes/cogneuse.html) · [Guide](modules/cogneuse/README.md) |
| **BAMBAM Core** · 54 HP | A three-layer kick with a Teensy test instrument and A0.1 analog schematics. | [Play with Fracas](prototypes/bambam-fracas.html) · [Guide](modules/bambam/README.md) · [80 patches](prototypes/bambam-plus.html#library) · [14 experiments](prototypes/bambam-lab.html) |
| **Fracas** · 28 HP | Parallel Fold and Grind paths with three SAG positions in the player. | [Try SAG](prototypes/bambam-fracas.html#sag-bite) · [Guide](modules/fracas/README.md) · [Compare circuits](prototypes/bambam-plus.html#twin-bus) |

Cogneuse exists to help design Cisaille: its page ends with the parts worth taking over.

[Fonderie](prototypes/fonderie.html) is an independent study with no Rackapp module: two sounds from kicks to hats, each with its own distortion, on one stereo output. [Guide](FONDERIE.md)

The first BAMBAM studies explore a [stereo kick](prototypes/bambam-classic.html) and [unison](prototypes/bambam-unison.html). The [interactive signal path](prototypes/bambam-signal-flow.html) compares the Teensy with the proposed hybrid. Both A0 KiCad projects use the [same generator and bench checks](shared/bambam/A0/README.md).

The [Teensy firmware](modules/bambam/firmware/README.md) and [bench measurements](modules/bambam/firmware/measurements/HEADROOM.md) live with Core. Each module owns its KiCad project under [Core hardware](modules/bambam/hardware/A0/) or [Fracas hardware](modules/fracas/hardware/A0/).

## Editing the players

Edit the HTML files in [prototypes](prototypes/index.toml). The HTML links under `modules/bambam/` let the existing tests, firmware and listening packs use those sources. After changing the editor's renderer or library, run the following from the repository root.

```sh
node percussion/modules/bambam/panels/embed.mjs
node percussion/modules/bambam/lab/check.mjs --sync
node percussion/modules/bambam/panels/embed.mjs --check
node percussion/modules/bambam/tests/check-plus.mjs
node percussion/modules/bambam/panels/check.cjs
```

[Regenerate the Rackapp copies and previews](../rack/README.md#player-pages) before committing. After a panel change, refresh [both front images](../rack/README.md#bambam-core-and-fracas) too.
