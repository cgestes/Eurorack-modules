# Cogneuse · drum voice study

**[Play it](../../prototypes/cogneuse.html)**. The page opens from disk.

How does the [Hexinverter Mutant Machine](https://www.ericasynths.lv/hexinverter-mutant-machine-2926/) work, and what would we take from it for Cisaille? The signal path, the 21 controls and the 20 jacks follow [its manual](https://www.ericasynths.lv/service/file/download/product_id/1027/file_id/509/). The front, the name and the sound engine are ours.

- The page has nine sounds, a sixteen-step sequencer, two patch cables, a scope and a spectrum. Each pro and con has a button that plays it, and most cons can be switched to a fixed version.
- In the rack, choose **Try Cogneuse · Kick and scanned snare** from the menu. **Open this sound in the rack** on the study page carries a sound over.
- The manual gives no ranges and no schematic. Every range, curve and filter is our choice, and nothing has been compared with the hardware by ear. The study page lists what is known and what is guessed.
- `lock`, `track` and `split` in the engine are the fixed versions: a phase reset, a tuned pitch input, and a second trigger. They are not on the front.
- The voice runs at four times the sample rate and takes about 6% of one core on the Mac it was written on.

## Change it

| Part | File |
|---|---|
| Study page and its script | [percussion/prototypes/cogneuse.html](../../prototypes/cogneuse.html) |
| Sound and front | [rack/functional/cogneuse.js](../../../rack/functional/cogneuse.js) |
| Rackapp entry | [module.toml](module.toml) |

`rack/cogneuse.html` is a generated copy. From the repository root:

```sh
python3 rack/tools/catalog.py                 # after a change to the page or to module.toml
node rack/tools/render_cogneuse.cjs           # after a change to the front: its library picture
node rack/tools/check-cogneuse-sound.cjs      # the voice in Node, in a few seconds
node rack/tools/check-cogneuse.cjs            # the page and the rack, in Chrome
```

The two scripts that use Chrome need `NODE_PATH`, as [the rack checks](../../../rack/README.md#check) do.
