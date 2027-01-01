# Percussion

| Module | State | Start here |
|---|---|---|
| **Cisaille** · 24 HP | A listening study comparing three ways to share drum voices. No circuit yet. | [Play the comparison](prototypes/cisaille.html) · [Guide](modules/cisaille/README.md) · [17-second demo](prototypes/media/cisaille.wav) · [Rackapp](../rack/modules.html#cisaille/prototypes) |
| **Cogneuse** · 24 HP | A playable sound study, with no circuit. | [Play it](prototypes/cogneuse.html) · [Guide](modules/cogneuse/README.md) |
| **BAMBAM** · 64 HP | Three-layer kick with switchable stereo Fold and Grind, SAG Link and a stereo mixer. | [Play BAMBAM](prototypes/bambam-widths.html) · [Guide](modules/bambam/README.md) · [Signal flow](prototypes/bambam-64-flow.html) · [Travel Live](prototypes/bambam-travel-live.html) · [Travel](prototypes/bambam-travel.html) · [Stereo comparison](prototypes/bambam-stereo.html) · [Texture](prototypes/bambam-widths.html?texture=1#forge-froide) · [Stereo FX bank](prototypes/bambam-widths.html#bank-stereo) · [Waves](prototypes/bambam-widths.html#bank-waves) · [204 patches](prototypes/bambam-widths.html#library) · [14 experiments](prototypes/bambam-lab.html) |
| **Fracas** · earlier 28 HP study | Parallel Fold and Grind paths with three SAG positions in the player. | [Try SAG](prototypes/bambam-fracas.html#sag-bite) · [Guide](modules/fracas/README.md) · [Compare circuits](prototypes/bambam-plus.html#twin-bus) |

Cogneuse exists to help design Cisaille: its page ends with the parts worth taking over.

[Fonderie](prototypes/fonderie.html) is an independent study with no Rackapp module: two sounds from kicks to hats, each with its own distortion, on one stereo output. [Guide](FONDERIE.md)

The first BAMBAM studies explore a [stereo kick](prototypes/bambam-classic.html) and [unison](prototypes/bambam-unison.html). The [interactive signal path](prototypes/bambam-signal-flow.html) compares the Teensy with the proposed hybrid. Both A0 KiCad projects use the [same generator and bench checks](shared/bambam/A0/README.md).

The [Teensy firmware](modules/bambam/firmware/README.md) and [bench measurements](modules/bambam/firmware/measurements/HEADROOM.md) live with BAMBAM. The two original bench projects remain under [Core hardware](modules/bambam/hardware/A0/) or [Fracas hardware](modules/fracas/hardware/A0/).

## Editing the players

Edit the HTML files in [prototypes](prototypes/index.toml). The HTML links under `modules/bambam/` let the existing tests, firmware and listening packs use those sources. After changing the editor's renderer or library, run the following from the repository root.

```sh
node percussion/modules/bambam/panels/embed.mjs
node percussion/modules/bambam/lab/check.mjs --sync
node percussion/modules/bambam/panels/embed.mjs --check
node percussion/modules/bambam/tests/check-plus.mjs
node percussion/modules/bambam/panels/check.cjs
```

[Try Stereo FX](prototypes/bambam-widths.html?stereo=1&wet=B#chromium) in the 64 HP player. Press Side twice for the three FX Side controls and SAG Link. The paired processing lives in `modules/bambam/panels/widths/stereo-fx.js`. The guide checks its default stereo output against independent left and right passes.

The [parameter map](prototypes/bambam-widths.html#parameters) loads verified examples. After adding or reordering patches, rebuild the player, run `node percussion/modules/bambam/tests/preset-coverage.cjs --write` to refresh `examples.json`, then build again. The test checks the stereo sample difference for each example, including every selector position and all four noise attack curves.

For the 64 HP guide, edit `modules/bambam/signal-flow/manual.html`, `depth.js` and `depth.css`. The generator probes the two SAG inputs and renders the 204 patches through the three paths from `modules/bambam/stereo/routes.cjs`. The listening page uses the same code. Run these checks from the repository root with Chrome and `playwright-core`. The guide bundles patch values, control locations and the balance law from the current player. Omit `--write` to test the saved page without regenerating the HTML, PNG and A3 drawing.

```sh
node percussion/modules/bambam/panels/widths/build.mjs
node percussion/modules/bambam/tests/preset-coverage.cjs
node percussion/modules/bambam/panels/widths/check.cjs
node percussion/modules/bambam/panels/widths/check-fullscreen.cjs
node percussion/modules/bambam/panels/widths/check-stereo.cjs
node percussion/modules/bambam/panels/widths/check-stereo.cjs --webkit
node percussion/modules/bambam/tests/stereo-bank.cjs
node percussion/modules/bambam/panels/widths/check-stereo-bank.cjs
node percussion/modules/bambam/panels/widths/check-stereo-bank.cjs --webkit
node percussion/modules/bambam/panels/widths/check-texture.cjs
node percussion/modules/bambam/panels/widths/check-texture.cjs --webkit
node percussion/modules/bambam/signal-flow/guide.cjs --write
```

[Travel on BAMBAM](prototypes/bambam-widths.html?travel=ping-pong#foudre) uses the current patch. The 64 HP player and the listening study share the curves in `modules/bambam/travel/movement.js`. Rebuild both players after changing the curves. Test the dedicated keys and mono reconstruction with `node percussion/modules/bambam/panels/widths/check-travel.cjs` and again with `--webkit`.

[Travel Live](prototypes/bambam-travel-live.html) schedules one-shot effects on the audio clock. The [Listener bank](prototypes/bambam-travel-live.html#listener) renders binaural movements with Web Audio. Edit `live.html`, `phrase.js`, `listener.js` and `controls.js` under `modules/bambam/travel/`. The builder packs the 64 HP kick stems, the second Grit render and the Side filter. Chrome renders the optional stereo WAV with the same audio graph. Omit `--write` to check the saved page. Run the browser test with `--live` after publication.

```sh
node percussion/modules/bambam/travel/build-live.cjs --write
node percussion/modules/bambam/travel/reel.cjs --write
node percussion/modules/bambam/travel/check-live.cjs
```

[BAMBAM Travel](prototypes/bambam-travel.html) uses the 64 HP player's Fold and Grind returns to demonstrate six stereo movements. Edit `modules/bambam/travel/player.html` and `build.py`. Use Node and Python with NumPy to rebuild the page and [Foudre WAV](prototypes/media/bambam-travel.wav). Omit `--write` to verify the saved files.

```sh
python3 percussion/modules/bambam/travel/build.py --write
node percussion/modules/bambam/travel/check.cjs
```

For the BAMBAM stereo comparison, edit `modules/bambam/stereo/player.html` and run `node percussion/modules/bambam/stereo/build.cjs --write` with FFmpeg on PATH. This embeds the six patches from the current 64 HP player and writes the optional AAC comparison under both prototype media folders. Omit `--write` to check the embedded renders and audio copies. After rebuilding the catalogue, run `node percussion/modules/bambam/stereo/check.cjs` to test the offline player in Chrome. Add `--live` after publication to check both public files.

[Regenerate the Rackapp copies and previews](../rack/README.md#player-pages) before committing. After a panel change, refresh [both front images](../rack/README.md#bambam-core-and-fracas) too.
