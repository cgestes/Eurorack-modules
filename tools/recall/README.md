# Digital Recall

The [panel convention](../../PANEL-DESIGN.md#shared-four-encoder-convention) applies to both offline players. The shared controller in `library.js` handles scope selection, protected fields, audition, cue tokens, A/B and per-scope storage. Each player owns its own field map, initial values, audible starters, hints and audio timing.

- [BAMBAM](../../percussion/modules/bambam/panels/widths/recall.js) uses the 64 HP generator. Its transport schedules a rendered buffer on the kick grid.
- [Forge](../../voices/prototypes/forge.html#recall) keeps the adapter beside the encoder map in the player. Its audio engine accepts a queued sound at a rising gate and acknowledges the token with the next meter packet. The shared section between the Recall markers is generated.

When changing a scope, give every digital field exactly one owner. A starter overlays the initial values for its own block. Each kit supplies one starter index per block. A user slot instead saves every value for that scope. Bump the storage schema or supply a migration before changing the interpretation of a saved field.

## Build and check

From the repository root with Node, Playwright, Chrome and WebKit installed, run the following commands. Both builders also accept `--check`. The two players include the shared controller inline and work offline.

```sh
node tools/recall/build.mjs
node percussion/modules/bambam/panels/widths/build.mjs
node tools/recall/check.cjs --write
node tools/recall/check.cjs --webkit
python3 rack/tools/catalog.py
python3 rack/tools/docs.py bambam forge
```

The Chrome run checks the audio clock as well as the controls. Both runs exercise the expanded screen, compare and save, reload, protections and finite output for every starter. The optional screenshots go to `tmp/recall/`. These are browser checks. Hardware still needs measurements of worst-case render time and gate-to-sound latency.
