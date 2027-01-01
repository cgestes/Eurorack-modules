# Rack

Open [index.html](index.html) in a browser, or the copy at <https://cgestes.github.io/Eurorack-modules/>. It runs from disk, with no server and no build step.

The page holds a Eurorack case. Fill it with our modules, the blanks, and the Toil and NLC modules, to see how a full MODUL.ARCORE system fits and plays before the hardware exists.

A second page, [modules.html](modules.html), takes the modules one at a time: [the modules page](#the-modules-page).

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

## Orders

Open [Orders](modules.html#orders) from the rack or the modules page. Search by module, supplier, lot or the text printed on a board. Each lot shows the date sent, recorded status, uploads and revisions. The pictures show the current catalogue fronts. Use the markings in the table to identify the boards that were sent. The upload numbers and event log link to the original records on GitHub.

The address follows your search so you can share a filtered view. Reorders link to the original upload and their own event log. Expand **superseded uploads** to inspect replaced revisions. Only current revisions match an order search.

The **Ordered** filter on the modules page shows every module with a recorded order. The rack inspector and each module’s **About** tab link to its lots. “No order recorded” means the repository has no confirmed order for that module.

After updating [fabrication history](../REPOSITORY-LAYOUT.md#4-fabrication-history), run `python3 rack/tools/catalog.py`. Each `run.toml` supplies the module IDs, status and set count. Each listed submission supplies its own board markings and quantities. A new lot counts once, even with several uploads. The catalogue counts `ordered`, `at the fab`, `in production`, `shipped`, `delivered`, `received` and `tested` as orders. Quotes and unrecognised states appear under **Other submissions**. Prepared jobs alone never enter the history.

## Parts

Open [Parts](parts.html) from the rack or modules page. **Edit modules** sets quantities independently or adds a complete Doseur trio or five-module Toil set. **From rack** counts the current saved rack. To start from a few modules, Shift-click them in Build and choose **Parts for selection** in the inspector. An order’s **Parts for this lot** opens its quantities for review. Add the selection to your list or replace the module counts. Both keep your inventory.

- **Build** combines compatible parts by ID. Open a row for quantities per module, fit notes and a purchase note. Stock and open orders belong to the part across the entire list. Include all the modules you plan to build together.
- **To buy** shows each shortage after stock and pending orders. Type a partial quantity in **On order** or choose **Mark ordered** to cover the balance. Filter by family or search before marking a group. These controls only record purchases.
- **On order** and **In stock** include parts outside the current selection. **Receive** moves an open order to stock. Expand the row for a partial delivery. Subtract used stock when removing completed modules. The top totals show only quantities allocated to the current build.
- **Extras** holds knobs, fixings, optional sockets and anything you excluded. Check what ships with your parts before including them. **Factory** shows planned assembly placements separately. Check the supplier's final assembly report for omissions.

The [December batch](../FAB.md) starts with five Doseur sets and five Thonk Toil sets without ChordSeq. The main and CV single pots stay separate from the Toil pots until physical fit is confirmed. RAT uses four 22 nF capacitors and six 10 kΩ resistors per unit per its board and schematic. The source BOM lists two and eight respectively.

The app also reads the ten NLC manual assembly lists, Tapage and Nocturne hand and wave parts, and standard Rastouille Core, Controls and J1 local parts. The hybrid option and shortage substitutions are excluded. The cable and optional hardware estimates are specific to the December designs. The picker flags rack modules that lack a supported parts list.

### Keeping a plan

Browser edits save locally. **Export CSV** downloads visible rows. **Save / load** makes a JSON backup of the whole plan or restores one, including parts outside the current filter. Separate browsers and the hosted and local copies have separate storage. If the repository plan changes, back up your edits before choosing **Load repository plan**.

Tabs in the same browser normally pick up each other’s saved changes. If two edits overlap, the tab marked **Session only** keeps its changes in memory. Save its JSON before closing, then reconcile those changes with the saved plan. Loading a JSON file replaces the whole plan. An unchanged or reset build follows the next repository update automatically.

To make a JSON export the next shared plan, use the commands below. The published app includes the saved notes. Remove any private information before committing.

```sh
python3 rack/tools/parts.py --save ~/Downloads/parts-plan.json
git diff -- hardware/parts/plan.json rack/parts-data.js
```

[components.csv](../hardware/parts/components.csv) holds stable IDs, purchasing specifications, external Thonk quantities and build supplies. The generator reads local assembly lists directly and links each Toil module to its source revision. Run `python3 rack/tools/parts.py` after BOM changes. Keep IDs stable across label changes and give incompatible variants separate IDs. Run `python3 rack/tools/parts.py --check` to verify the offline copy.

## The modules page

[Modules](modules.html) shows the fronts themselves by collection, side by side and at one scale, with a row as tall as the window. Point at a front for its name, stage, width and tabs. A touch screen keeps a small label on each. Open a front for its bench and reference material. The [prototype library](modules.html#prototypes) groups playable pages and interactive studies by subject, including experiments with no rack hardware. Search for a version, a module or a title. Each page opens in a new tab. From a module or the rack inspector, **Prototypes** shows its default first.

Each of the seven possible tabs has its own address, such as `modules.html#doseur/prototypes`, `#doseur/bench` or `#doseur/doc/doseur-circuit`.

| Tab | Shows |
| --- | --- |
| About | Its stage, what it does in the rack, the next step, its expanders, and what the other tabs hold. |
| Experiments | For a module with an engine. The patches to set up on its bench, and the cables that are on it. |
| Curves | The laws of the module, drawn from the functions its engine plays with. A dot follows each knob of the bench. |
| Panel | Every hole of the front, from the control map of its design. Point at a line and the hole is ringed on the front. |
| Docs | Its README, and the circuit notes or the review when there are any. |
| Prototypes | Standalone players and earlier designs. Links under a shared study open the other modules that use it. |
| Pictures | The renders its folder keeps. A click opens one large. |

A module without an engine shows its picture at full height, and both faces of a blank.

The module comes first. When the text would take room from it, as on every bench of a laptop, the side starts closed: **Details** opens and closes it. An address with a tab opens it too. On a phone the text is under the module, a module opens at its front, and Back returns to the place where a page was left.

### The bench

A module with an engine is live, in a rack of one row: a **Source** on its left and a **Scope** on its right. They are bench instruments, not modules of the collection, and the library of the rack does not have them. Everything else is the rack: the same engines, the same cables, the same knobs.

On a phone the bench is fitted to its module. Swipe for the Source and the Scope, or press their names in the bar. To patch, drag from jack to jack, and hold the finger at the edge to bring in the rest of the bench. Or tap one jack, swipe, and tap the other. Pull a cable off its input to remove it.

- **Source** has an oscillator from 0.05 Hz to 5 kHz in four shapes with level and offset, noise, a clock that gives triggers, gates or 24 pulses a beat, a gate button and a voltage from −10 to +10 V.
- **Scope** draws four channels, over each other or in lanes. Under its screen it reads the levels and the frequency of each channel, and for a fast signal the level against channel 1 in decibels. A screen wider than half a second scrolls. A narrower one waits for a rising edge of the first channel that is patched.

**Set up** on an experiment patches its cables, sets its controls and switches the power on. An expander goes on the bench from the toolbar, and an experiment that needs one brings it. Two expanders that sit in the same place, as X and J do beside Rastouille, take turns: the one that comes on sends the other off. A bench is saved in the browser as it was left, apart from the racks: its cables, its controls and the experiment it was set up for. Each bench is saved alone, so two tabs on two modules do not undo each other. **HOLD** on the Scope is not saved.

### Experiments and curves

What a module shows beyond its facts is a script in [focus/](focus/) that registers with `FOCUS.add(id, { experiments, views })`. [focus/doseur.js](focus/doseur.js) is the one to copy from.

An experiment is `{ id, title, text, cables, set, needs }`. It is all data: opening a bench for the first time and pressing **Set up** do the same.

| Part | Meaning |
| --- | --- |
| `text` | Markdown: what is patched, then numbered steps to do by hand. |
| `cables` | `[['source.osc', 'doseur.in1L'], …]`, from an output to an input. The names before the dot are `source`, `scope` and the ids of the modules. |
| `set` | The controls that differ from their rest position, as each engine saves them: `{ doseur: { vol1: 1 }, scope: { time: 2 } }`. Rastouille keeps its panel in one piece, so it takes a patch and what to change on it: `{ rastouille: { patch: 2, edit: { 1: { mode: 4, rate: 0 } } } }`, by channel from 0. |
| `needs` | Expanders to put on the bench: `['nocturne']`. |

A view is `{ id, title, text, table }` with `chart(lab)`, which returns `{ x, y, series, marks }` for the line chart of the page, or `draw(lab)`, which returns `{ el, update }` of its own. `lab` reads the bench: `ctl(module, key, fallback)`, `has(module)`, `cables()`, `view(module)` and `scope`, what the Scope last measured.

The scripts share three helpers: `FOCUS.lanes(ms)` sets the Scope to one lane for each channel, `FOCUS.percent(label)` is the axis of a knob, and `FOCUS.legend(names)` names the series of a drawing. A number that an engine already knows comes from it: `RACK.state.engines.doseur.law`, the `MODE` numbers of Rastouille, the ratios of the Tapage page.

A picture with stand-in voices gets one experiment without any script: its voices on the Scope, with the clock of the Source in their trigger inputs.

A figure in a text has to be one the bench shows. `check-modules.cjs` sets every experiment up and measures the ones that quote figures.

### Documents, pictures and control maps

Each local `module.toml` lists its documents and pictures with paths relative to that module. `rack/tools/docs.py` copies the Markdown, downscales images to WebP and rebuilds control maps. Run it when a README, picture or panel map changes. Stage new sources first so GitHub links point to tracked files.

The reader opens other guides and prototypes offline and links remaining source files to GitHub. External Toil documents and panels can be refreshed with `RACK_TOIL` set to the folder containing those repositories.

The page uses [rack.js](rack.js) as it is. `RACK.bench(page)` mounts a rack without the header, the library and the inspector, always in Play, and hands the page `open(rack)`, `change(fn)`, `power(on)` and `zoom(px)`. `power` resolves to whether the sound runs. `RACK.module(definition)` adds a module that is not in the catalogue, as the bench instruments are. A module with `drawn: true` has no picture: its engine draws the whole front.

## Add or change a module

Edit `<subject>/modules/<id>/module.toml`. [The layout guide](../REPOSITORY-LAYOUT.md) describes the stable IDs and versioned pages. [modules.js](modules.js) is generated. The folder supplies the source path and subject.

| Field | Meaning |
| --- | --- |
| `id`, `name`, `hp` | Identity and width. The picture is `panels/<id>.webp`. |
| `collection` | `own`, `blanks`, `toil` or `nlc`. |
| `stage` | `idea`, `panel`, `playable`, `functional` or `blank`. |
| `desc`, `rack`, `next` | What it is, what it does in the rack today, and the next step. |
| `hardware`, `goesWith`, `links` | Shown in the inspector. |
| `mm` | True width when the panel is not a whole number of HP. |
| `reverse` | Name of the other face of a blank. The picture is `panels/<id>-rev.webp`. |
| `rack_engine` | Name of the engine that drives it in Play. |
| `bare` | The engine draws the hardware itself, over `panels/<id>-bare.webp`. |
| `expands` | `{of, side, touching}`: the module this expander links to, and the side it sits on. |
| `standin` | Test sounds behind real jacks of a module that is still a picture. |
| `[[boards]]` | The PCBs of the module, for [identifying hardware](../REPOSITORY-LAYOUT.md#1-stable-modules-and-versioned-prototypes). Required as soon as it has one. The rack does not show them. |

[catalog.json](catalog.json) holds collection and stage labels, external modules, presentation order and `defaultRack` for first visits. New IDs appear after the ordered list until explicitly placed. The rack and saved patches continue to use module IDs.

An expander links to one module, and a module takes one expander of each kind. With `touching`, the link holds only when the expander sits directly beside its module, on the side named: anywhere else it is a picture. Without it the link is a ribbon cable, and reaches the nearest module: the one beside it first, then its row, then the rack.

Run `python3 rack/tools/panels.py` with Pillow installed to refresh the panel images from local renders. Missing external sources leave their committed pictures in place.

## Engines

An engine is a script in [functional/](functional/) that registers with `RACK.engine(name, {...})`.

| Part | Role |
| --- | --- |
| `width(module)` | Panel width in mm that the jack coordinates refer to. |
| `jacks(module)` | `[{id, x, y, dir, label}]` in mm. The rack puts a patch point on each one. An input may add `color`, the number of the colour its cable takes, as the Scope does for its traces. |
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

The front is the paired clock player, in a frame. Its screen and keys work as they do on that page. The engine gives the page the audio clock for its time, reads the edges of the next half second from its transport, and a worklet writes them on the jacks: 5 V pulses of 2 ms, on the sample. RUN is a gate.

Nocturne has no page of its own. Directly right of a Tapage, the frame of that Tapage covers both, clocks G to L come out, and the nine inputs take cables.

- Tempo, beats per bar, bars per pattern, patterns per loop, WHEN, ramp and the twelve ratios are saved with the rack, each time a hand changes one of them on the panel. A tempo that only a jack commands is not saved.
- The jacks run about 30 ms behind the screen, so RESET and RUN act that much late.
- CLK follows the tempo of the pulses it gets, not their phase.

### Rastouille and Rastouille X

The front is the Rastouille X player, which runs the firmware engine as WebAssembly. The engine of the rack clocks it from the audio thread, feeds it the triggers and voltages that arrive at its jacks, and plays its eight outputs through a worklet. Directly right of a Rastouille, Rastouille X is drawn by that same page: its MOD knobs, CV 5 and CV 6 act on the engine.

- The outputs answer a jack 32 ms later. The firmware runs in the page, and that is the time the page may be held up.
- RST does nothing yet, and the EOR jacks carry only the pulses of a quantized channel.
- The panel has no mode selector. Click it and press M to step the selected channel through its modes.
- A rack may ask for changes on top of its patch, under `edit`: `{ 1: { mode: 4, rate: 0 } }`, by channel from 0, with `mode`, `rate`, `shape`, `level` and `mod`. The engine makes them once its page is loaded, then keeps the panel they gave. The experiments of the modules page use it.
- The panel is saved with the rack: the loaded patch, then every knob and setting a hand has changed since. A value kept for a mode, a shape or a custom scale that is not in use is not saved. It starts again from its default.

### Mini Rastouille Duo and Mini X · 8 + 4 HP

Open [Two envelopes](index.html#mini-duo) or choose **Try Mini Rastouille · Two envelopes** in the rack menu. Press **Power**. Tapage starts the first envelope. Its peak fires the low bongo and starts the second envelope. The end of the second envelope fires the high bongo. Turn **MOD 1** to vary the peak timing with Hypster and **MOD 2** to vary the second envelope's duration. Hypster and Bongo Fury use the rack's test sounds.

- The Duo works on its own. Each local TRIG overrides CLK. With CLK empty, TRIG 1 also reaches an empty TRIG 2. Each EOR outputs a 10 ms pulse at the peak of an AD or Ping envelope.
- Press a channel key to select it, again to cycle through LFO, AD, random, Ping and CV. Press EDIT to choose a field, then drag vertically or scroll to turn. On two envelope channels, START on channel 2 can follow channel 1's rise or fall.
- Place Mini X directly left of the Duo. MOD 1 and MOD 2 add independent amounts of CV X to the corresponding CV inputs. Choose CV TO on each channel to set the destination. In CV processor mode the voltage is added to the selected source. GATE defaults to end of fall. EDIT can also select end of rise, shared CLK or a sustained gate above 2.5 V in magnitude.
- The [Duo bench](modules.html#mini-duo/bench) shows both envelopes and their timing. The [Mini X bench](modules.html#mini-x/bench) measures the two depths and the assignable gate outputs.

Each Duo runs its own instance of the [D9X voice model](../modulation/modules/mini-duo/model) and [expander model](../modulation/modules/mini-x/mini_x.h) at 8 kHz in an AudioWorklet. The browser simulates ideal jack voltages. The [R01 electronics](../modulation/modules/mini-x/README.md#routed-boards) are routed and await physical testing. To rebuild the embedded WebAssembly, SVG fronts, jack positions and library pictures, run `node rack/tools/render_mini.cjs` with Chrome, playwright-core, LLVM clang++ (set `CXX` if needed) and wasm-ld available. Run `rack/tools/docs.py mini-` after a change to the Mini documents or panel axes.

### Rastouille J · 12 HP

[Play the drum mix](https://cgestes.github.io/Eurorack-modules/#rastouille-j) or choose **Try Rastouille J · Drum mix** from the rack menu. Each opens a new example and preserves existing racks. Press **Power**. Upper left brings up the kick. Upper right, lower left and lower right bring up the high, middle and low bongos respectively. The four outputs of Rastouille control four Doseur VCAs. Clonk and Bongo Fury provide the test sounds.

In Build, put J immediately to the right of a Rastouille, in place of X. The physical proposal uses the same J6 cable. The [standalone study and printable fit sheet](joystick.html) open at 12 HP. The rack draws the grip with reduced travel to fit the slot. Its top buttons are browser shortcuts for the proposed menu functions.

- **Vector** steers between the four corners. Tap it for **Direct** to send X, Y, twist and reach to channels 1–4. In **4D**, the pressure pad replaces reach on channel 4 and sets overall depth in Vector.
- Drag the stick, use arrows or turn Z with the slider, wheel or Q/E. **Hold** or Space freezes the gesture. Tapping the cap also works in **3D**. Use P or drag vertically on the pressure pad in **4D**.
- **REC** captures up to 128 seconds of movement. Tap **PLAY** to loop and **STOP** to return to live control. **LOOP** opens Replay, ¼× to 4× speed, reverse, ping-pong and 12 browser-local Save/Load slots. Save again to confirm a replacement. Shared racks contain the held position and mapping. Saved takes stay on this device.
- In **LOOP**, choose 1–64 bars of 4/4 within the time limit. Use an internal tempo or patch a quarter-note clock into Rastouille CLK, select CLK in, power the rack and press REC. The next pulse starts the take. For playback, tap Hold to freeze and tap again to resume. Light an overdub axis to replace it until you switch it off. Live offset adds your movement without writing it. Close the menu to reach the stick.
- The rack uses a 5 V internal source with both jacks empty. One patched CV replaces it on all four channels. With both patched, CV5 feeds channels 1–2 and CV6 feeds 3–4. The resulting amounts enter the existing MOD path. X keeps its own knob settings when swapping expanders.

### Cogneuse · drum voice study

Open the page at `#cogneuse` or choose **Try Cogneuse · Kick and scanned snare** from the rack menu. [Its guide](../percussion/modules/cogneuse/README.md) covers the study page, what is guessed, and how to change it.

### Cisaille · 24 HP

Open [Cisaille's prototypes](modules.html#cisaille/prototypes) to [compare Pilon, Cisaille and Fonderie](prototypes/percussion/cisaille.html). The rack reserves the proposed width. The standalone player synthesizes five editable grooves and exports a bar as WAV.

### BAMBAM · 64 HP

[BAMBAM](modules.html#bambam/prototypes) includes the three voices, both effects, and stereo controls on one [playable front](prototypes/percussion/bambam-widths.html). The Fracas entry retains the earlier analog study for saved racks.

After rebuilding the catalogue, run `node rack/tools/render_bambam.cjs` to refresh the front and historical preview. It uses Chrome, playwright-core and cwebp.

### Player pages

**Fullscreen simulates the physical module.** Keep the same controls, modes and gestures. Allow the layout to adapt to the screen. A jack carries a signal, a lamp indicates it and a non-touch display is read-only. Clicking or tapping any of them must leave the module alone. Keyboard equivalents should operate the corresponding physical control in its current mode.

Keep monitoring, browser fullscreen and simulated external sources separate from the panel. Reserve editing shortcuts for the editor and cable patching for the rack. Test both touch and mouse input on the passive parts as well as the controls. For example, on Tapage press **OUT**, turn the encoder to select a clock, then push, turn and push again to set its ratio. Hold the encoder for Config.

From the repository root, use Python 3.11 or newer. The first two commands use only the standard library.

```sh
python3 rack/tools/catalog.py
python3 rack/tools/vendor.py
python3 rack/tools/docs.py                  # needs Pillow
node rack/tools/previews.cjs rastouille-j   # optional thumbnail, needs Chrome, playwright-core and cwebp
python3 rack/tools/catalog.py               # include new thumbnails
python3 rack/tools/catalog.py --check
python3 rack/tools/vendor.py --check
node rack/tools/check-prototypes.cjs
```

The catalogue builds the standalone pages under `rack/prototypes/` and keeps the original `joystick.html` and `cogneuse.html` addresses. The pinned clock and Rastouille players in [vendor/](vendor/) supply the in-rack engines. Choosing another standalone default leaves the rack sound and controls unchanged. Run the corresponding engine checks when changing a pinned player. For J, `node rack/tools/render_joystick.cjs` refreshes its panel image.

### Stand-in voices

Clonk, Bongo Fury, Wavefreaker and Hypster are pictures with test sounds behind their real output jacks, so the mixer has something to mix. A green ring marks each live jack. A drum plays a pattern of its own until a cable arrives at its trigger input. These sounds are not models of the modules.

## Check

The browser checks use headless Chrome to play the rack with the mouse and measure its jacks.

- `check.cjs` builds and patches a rack, and measures the Doseur against the circuit tables.
- `check-orders.cjs` checks the order history, search, module links and phone layout offline.
- `check-parts.cjs` exercises module selection, shared quantities, purchases, deliveries, backups and phone layout.
- `check-tapage.cjs` times the pulses of the clock to the sample. It takes a minute and a half.
- `check-rastouille.cjs` measures the modulator against its firmware.
- `check-mini.cjs` checks both Mini panels, saved controls, the example, trigger priority, CV mixing and gate timing.
- `check-joystick.cjs` measures J at the four outputs, exercises the demo, swaps X and J, and checks both layouts. Set `RACK_URL` to check a published copy.
- `check-cogneuse.cjs` drives the study page and the module in the rack.
- `check-fit.cjs` holds the size of the modules on a computer, a phone and a tablet, and patches a bench with a finger. It takes thirty seconds.
- `check-modules.cjs` opens the list and every module of the modules page, reads every document, loads every picture, then sets every experiment up and measures it with the Scope of the bench. It takes a little over three minutes and needs no network: a picture that a README keeps on another site is not fetched.

`check-cogneuse-sound.cjs` needs no browser. It runs the voice of Cogneuse in Node and measures pitch, decays, noise, scanner and jacks in a few seconds. Give it a folder to get the sounds as WAV files.

The browser scripts need `playwright-core` and an installed Chrome:

    NODE_PATH=/path/to/node_modules node rack/tools/check.cjs

The first three run against [tools/fixture.json](tools/fixture.json), a rack that stays the same, so the default rack can change freely. `check.cjs` also opens the real default rack once.

## Deploy

GitHub Pages serves this folder at <https://cgestes.github.io/Eurorack-modules/>. On a push to `main`, [the workflow](../.github/workflows/rack-pages.yml) checks the catalogue, offline pages, engine bundles and guides before publishing `rack/`.

To publish the last commit of `main` again without a change:

    gh workflow run rack-pages.yml

The `gh-pages` branch held the page before the workflow did. It is no longer used.

A browser keeps the racks of each address apart: the ones made on the deployed page are not the ones made from disk. Export and import, in the rack menu, carry a rack from one to the other.

## Limits

- Sound starts from a click on **Power**, as browsers require. Leaving Play switches it off.
- An engine that runs in the page, and not in the audio thread, can drift by a few milliseconds when the browser is busy.
- A share link is long, about 2,400 characters for the default rack. A saved Rastouille panel adds about 350.
- A tab that follows a change from another tab makes the fronts whose controls changed again. A Tapage or a Rastouille starts again there.
- On the modules page the Scope reads a level over its last three measurements, six seconds at most. A pulse that comes less often shows as a steady voltage in between.
- The documents of the modules page are copies. They are as old as the last run of `docs.py`.
