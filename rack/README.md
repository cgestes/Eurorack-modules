# Rack

Open [index.html](index.html) in a browser, or the copy at <https://cgestes.github.io/Eurorack-modules/>. It runs from disk, with no server and no build step.

The page holds a Eurorack case. Fill it with our modules, the blanks, and the Toil and NLC modules, to see how a full MODUL.ARCORE system fits and plays before the hardware exists.

## Three views

- **Build.** Drag a module from the library into a row, or press **+ Add** to drop it in the smallest gap that fits. Drag a module to move it, press Delete to remove it, and use the arrow keys to nudge it one HP. To move several at once, Shift-click them or drag a box from beside the modules, then drag one of them: they stay as far from each other as they were. Cmd/Ctrl+A selects them all. Modules snap to whole HP and never overlap. **New idea** holds space for a module that only has a name and a width.
- **Play.** Press **Power**. Modules with an engine come alive: turn their knobs, flip their switches, and drag from one jack to another to patch a cable. Pull a cable off an input, or double-click it, to remove it. The speakers play the headphone output of Doseur.
- **Stages.** Each module wears the colour of its stage.

The header sets the case (rows, width), shows how many HP are used and free, and has undo, zoom and a share link. The rack menu keeps several racks, and exports or imports one as a file. Racks are saved in the browser. A share link holds the whole rack, with its cables and the control positions that the engines save.

Undo and redo cover modules, cables and the case. A knob keeps its position through them.

With the same rack open in two tabs, each tab follows what the other changed last.

## Stages

A module climbs four steps. Its entry in [modules.js](modules.js) says where it stands.

| Stage | In the rack |
| --- | --- |
| Idea | A name, a width and a note. It holds space. |
| Panel | The drawn front at true size. Nothing moves. |
| Playable | The module has a prototype that responds on its own. The rack may still show a picture. |
| Functional | An engine drives it in the rack. Its jacks carry clock, CV and audio to the other modules. |

Blanks sit outside the ladder.

## Add or change a module

Edit its line in [modules.js](modules.js). The file is plain data.

| Field | Meaning |
| --- | --- |
| `id`, `name`, `hp` | Identity and width. The picture is `panels/<id>.webp`. |
| `collection` | `own`, `blanks`, `toil` or `nlc`. |
| `stage` | `idea`, `panel`, `playable`, `functional` or `blank`. |
| `desc`, `rack`, `next` | What it is, what it does in the rack today, and the next step. |
| `source`, `hardware`, `goesWith`, `links` | Shown in the inspector. |
| `mm` | True width when the panel is not a whole number of HP. |
| `reverse` | Name of the other face of a blank. The picture is `panels/<id>-rev.webp`. |
| `engine` | Name of the engine that drives it in Play. |
| `bare` | The engine draws the hardware itself, over `panels/<id>-bare.webp`. |
| `expands` | `{of, side, touching}`: the module this expander links to, and the side it sits on. |
| `standin` | Test sounds behind real jacks of a module that is still a picture. |

`defaultRack` in the same file is the rack a first visit opens.

An expander links to one module, and a module takes one expander of each kind. With `touching`, the link holds only when the expander sits directly beside its module, on the side named: anywhere else it is a picture. Without it the link is a ribbon cable, and reaches the nearest module: the one beside it first, then its row, then the rack.

Pictures come from the renders each collection already keeps. Run `rack/tools/panels.py` to make them again. It reads this repository, the checkouts of the other branches beside it and the Toil repositories, and skips what it cannot find. The comment at the top of the script lists the folders it expects.

## Engines

An engine is a script in [functional/](functional/) that registers with `RACK.engine(name, {...})`.

| Part | Role |
| --- | --- |
| `width(module)` | Panel width in mm that the jack coordinates refer to. |
| `jacks(module)` | `[{id, x, y, dir, label}]` in mm. The rack puts a patch point on each one. |
| `mount(api)` | Draws the live front. Returns `{el, layout, idle, dispose}`, or nothing when another module draws it. |
| `audio(api)` | Builds Web Audio nodes when the power is on. Returns `{in, out, set, plugged, tick, dispose}`. |
| `hint` | One sentence for the Patch pane, shown while the engine is in the rack. |

`api` gives an engine its module (`mod`), its saved controls (`get`, `set`), the module it expands (`parent()`), its own expander (`expander(id)`), the scale of the screen (`unit`, in px per mm) and the audio context (`ctx`, `speaker`). `span(mm)` widens a front over the expander on its right.

Every jack is a Web Audio node that carries volts: ±5 V for audio, 0 and 5 V for gates. A cable is one `connect()`. The engines are made again when a module arrives, leaves or changes its link. A cable that moves leaves them running. `tick()` runs on every frame, and from the audio thread while the tab is hidden.

[functional/doseur.js](functional/doseur.js) is the engine to copy from. `RACK.hw` draws jacks, knobs, switches and lights. `RACK.signal` sets a voltage from the page, meters a signal, and reads an input jack. `signal.mono` is the channel setting of a jack.

Worklet code is a string given to `RACK.worklet()`. A processor extends `RackProcessor`, returns `this.alive` from `process()` and takes its messages in `message(data)`. `signal.release(node)` then stops its node for good.

`RACK.embed` shows an existing player page inside a module. It can give that page the audio clock for its time (`now`) and the rack for its storage (`storage`). A press inside the page selects the module and gives the page the keys.

### Doseur, Doseur CV, Doseur Send

The hardware is drawn from [Panel-map.csv](../mixers/shared/circuits/Panel-map.csv), and the sound follows the [circuit notes](../mixers/shared/circuits/README.md): the level knob law computed from the part values, the L to R link of each input, the mute ramp, the balance and VCA law of Doseur CV, the loaded send knobs, signal and peak lights, and buses that clip at 11.2 V. Run `rack/tools/doseur_map.py` after the panel map or the part values change.

The model has ideal amplifiers. It has no noise, no distortion below clipping and no crosstalk.

### Tapage and Nocturne

The front is the player page of the clock branch, in a frame. Its screen and keys work as they do on that page. The engine gives the page the audio clock for its time, reads the edges of the next half second from its transport, and a worklet writes them on the jacks: 5 V pulses of 2 ms, on the sample. RUN is a gate.

Nocturne has no page of its own. Directly right of a Tapage, the frame of that Tapage covers both, clocks G to L come out, and the nine inputs take cables.

- Tempo, pattern length, WHEN, ramp and the twelve ratios are saved with the rack, each time a hand changes one of them on the panel. A tempo that only a jack commands is not saved.
- The jacks run about 30 ms behind the screen, so RESET and RUN act that much late.
- CLK follows the tempo of the pulses it gets, not their phase.

### Rastouille and Rastouille X

The front is the player page of the modulator branch, which runs the firmware engine as WebAssembly. The engine of the rack clocks it from the audio thread, feeds it the triggers and voltages that arrive at its jacks, and plays its eight outputs through a worklet. Directly right of a Rastouille, Rastouille X is drawn by that same page: its MOD knobs, CV 5 and CV 6 act on the engine.

- The outputs answer a jack 32 ms later. The firmware runs in the page, and that is the time the page may be held up.
- RST does nothing yet, and the EOR jacks carry only the pulses of a quantized channel.
- The panel has no mode selector. Click it and press M to step the selected channel through its modes.
- The panel is saved with the rack: the loaded patch, then every knob and setting a hand has changed since. A value kept for a mode, a shape or a custom scale that is not in use is not saved. It starts again from its default.

### Rastouille J · 12 HP

[Play the drum mix](https://cgestes.github.io/Eurorack-modules/#rastouille-j) or choose **Try Rastouille J · Drum mix** from the rack menu. Each opens a new example and preserves existing racks. Press **Power**. Upper left brings up the kick. Upper right, lower left and lower right bring up the high, middle and low bongos respectively. The four outputs of Rastouille control four Doseur VCAs. Clonk and Bongo Fury provide the test sounds.

In Build, put J immediately to the right of a Rastouille, in place of X. The physical proposal uses the same J6 cable. The [standalone study and printable fit sheet](joystick.html) open at 12 HP. The rack draws the grip with reduced travel to fit the slot. Its top buttons are browser shortcuts for the proposed menu functions.

- **Vector** steers between the four corners. Tap it for **Direct** to send X, Y, twist and reach to channels 1–4. In **4D**, the pressure pad replaces reach on channel 4 and sets overall depth in Vector.
- Drag the stick, use arrows or turn Z with the slider, wheel or Q/E. **Hold** or Space freezes the gesture. Tapping the cap also works in **3D**. Use P or drag vertically on the pressure pad in **4D**.
- **REC** captures up to eight seconds. Press **PLAY** to loop, then **STOP** to clear. The rack saves the mapping, axis choice, twist and held position. The recorded movement lasts for the session.
- The rack uses a 5 V internal source with both jacks empty. One patched CV replaces it on all four channels. With both patched, CV5 feeds channels 1–2 and CV6 feeds 3–4. The resulting amounts enter the existing MOD path. X keeps its own knob settings when swapping expanders.

### Cogneuse · drum voice study

[cogneuse.html](cogneuse.html) opens from disk. It answers one question: how does the [Hexinverter Mutant Machine](https://www.ericasynths.lv/hexinverter-mutant-machine-2926/) work, and what would we take from it for Cisaille? The signal path, the 21 controls and the 20 jacks follow [its manual](https://www.ericasynths.lv/service/file/download/product_id/1027/file_id/509/). The front, the name and the sound engine are ours.

- The page has nine sounds, a sixteen-step sequencer, two patch cables, a scope and a spectrum. Each pro and con has a button that plays it, and most cons can be switched to a fixed version.
- In the rack, open the page at `#cogneuse` or choose **Try Cogneuse · Kick and scanned snare** from the rack menu. **Open this sound in the rack** on the study page carries a sound over.
- The manual gives no ranges and no schematic. Every range, curve and filter is our choice, and nothing has been compared with the hardware by ear. The study page lists what is known and what is guessed.
- `lock`, `track` and `split` in [functional/cogneuse.js](functional/cogneuse.js) are the fixed versions: a phase reset, a tuned pitch input, and a second trigger. They are not on the front.
- The voice runs at four times the sample rate and takes about 6% of one core on the Mac it was written on.

After a change to the front, run `node rack/tools/render_cogneuse.cjs` to refresh its library picture.

### Player pages

`rack/tools/vendor.py` copies the player pages from their branches into [vendor/](vendor/), as scripts, so the rack can load them from disk. Run it again when a page changes. An engine reaches into its page by the names of its functions and elements, so a page that renames one of them breaks its engine. Its check script will say so.

For J, run `python3 rack/tools/vendor.py rastouille-j` from the repository root with the modulator checkout available. This refreshes both the standalone page and the copy that opens from disk inside the rack. Then run `node rack/tools/render_joystick.cjs` to refresh its library picture.

### Stand-in voices

Clonk, Bongo Fury, Wavefreaker and Hypster are pictures with test sounds behind their real output jacks, so the mixer has something to mix. A green ring marks each live jack. A drum plays a pattern of its own until a cable arrives at its trigger input. These sounds are not models of the modules.

## Check

Five scripts open the page in headless Chrome, play it with the mouse and measure the jacks:

- `check.cjs` builds and patches a rack, and measures the Doseur against the circuit tables.
- `check-tapage.cjs` times the pulses of the clock to the sample. It takes a minute and a half.
- `check-rastouille.cjs` measures the modulator against its firmware.
- `check-joystick.cjs` measures J at the four outputs, exercises the demo, swaps X and J, and checks both layouts. Set `RACK_URL` to check a published copy.
- `check-cogneuse.cjs` drives the study page and the module in the rack.

`check-cogneuse-sound.cjs` needs no browser. It runs the voice of Cogneuse in Node and measures pitch, decays, noise, scanner and jacks in a few seconds. Give it a folder to get the sounds as WAV files.

The five browser scripts need `playwright-core` and an installed Chrome:

    NODE_PATH=/path/to/node_modules node rack/tools/check.cjs

The first three run against [tools/fixture.json](tools/fixture.json), a rack that stays the same, so the default rack can change freely. `check.cjs` also opens the real default rack once.

## Deploy

GitHub Pages serves this folder at <https://cgestes.github.io/Eurorack-modules/>. A push to `main` that changes it publishes it: [the workflow](../.github/workflows/rack-pages.yml) uploads `rack/` as it is in that commit, and the page follows within a minute or two. Nothing else is needed, and the check scripts do not run first.

To publish the last commit of `main` again without a change:

    gh workflow run rack-pages.yml

The `gh-pages` branch held the page before the workflow did. It is no longer used.

A browser keeps the racks of each address apart: the ones made on the deployed page are not the ones made from disk. Export and import, in the rack menu, carry a rack from one to the other.

## Limits

- Sound starts from a click on **Power**, as browsers require. Leaving Play switches it off.
- An engine that runs in the page, and not in the audio thread, can drift by a few milliseconds when the browser is busy.
- A share link is long, about 2,400 characters for the default rack. A saved Rastouille panel adds about 350.
- A tab that follows a change from another tab makes the fronts whose controls changed again. A Tapage or a Rastouille starts again there.
