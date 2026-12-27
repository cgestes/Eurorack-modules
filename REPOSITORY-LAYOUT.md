# Repository layout and fabrication workflow

Each subject owns its production files. [Modulation](modulation/production/README.md), [mixers](mixers/production/README.md), [clocks](clocks/production/README.md), [blanks](blanks/production/README.md) and [NLC](NLC/production/README.md) use this layout now. Local modules now live under their stable Rackapp IDs. [Browse the prototypes](rack/modules.html#prototypes) or [read the build instructions](rack/README.md#player-pages).

## Where to look

| I want to… | Start here |
|---|---|
| Play or compare ideas | Rackapp → module → Prototypes, or the subject's `prototypes/` |
| Change a design, run its generator or flash firmware | `<subject>/modules/<rack-id>/` |
| Find a component, a tested circuit or a fab lesson | `hardware/` |
| Find a board, set or complete kit | `<subject>/production/README.md` |
| Identify a board in my hand | Search for the printed design ID and revision in the repository |
| Reorder an exact run or investigate a fault | `<subject>/production/history/`, indexed by board, revision and lot |

The subjects are `modulation/`, `clocks/`, `melody/`, `mixers/`, `voices/` and `percussion/`. A subject can start with one idea and no hardware. NLC and blanks keep their collection identity, attribution and shared generators. Toil remains external.

```text
modulation/
  README.md
  prototypes/
    index.toml
    rastouille-player-v1.html
    rastouille-player-v2.html
    rastouille-with-j.html
    src/
  modules/
    rastouille/
      README.md
      module.toml
      hardware/
        core/
        controls/
        faceplate/
      firmware/
      tools/
      tests/
      docs/
    rastouille-x/
    rastouille-j/
    mini-duo/
    mini-x/
  shared/
  production/
    README.md
    boards/
    faceplates/
    sets/
      rastouille-set/
      rastouille-with-j-set/
    kits/
    history/
hardware/
  components/
  circuits/
  fabrication/
  libraries/
rack/
tools/
```

Create folders only as needed. Keep a module's KiCad projects, schematics, custom footprints, local scripts, tests, relevant measurements, firmware sources and release binaries together. Keep shared generators at the narrowest common level. The root `tools/` contains shared commands and checks. Ignore temporary plots, intermediate renders, build directories and caches. Keep current verified supplier files, playable pages and required offline Rackapp bundles in Git.

## 1. Stable modules and versioned prototypes

Use the existing Rackapp ID as the module folder name. The display name, family, subject and revision can change independently. A real expander gets its own ID. Multiple board revisions or stuffing options stay under the same module. Use a family field to group related designs without another directory level.

This abbreviated example shows how future printed board IDs could be recorded. Its revisions and paths are illustrative. See the [current manifest](modulation/modules/rastouille/module.toml) for the actual module.

```toml
id = "rastouille"
name = "Rastouille"
family = "rastouille"
hp = 16
rack_engine = "rastouille"
collection = "own"
stage = "functional"

[[boards]]
id = "RAS-CORE"
rev = "R02"
path = "hardware/core"

[[boards]]
id = "RAS-CTRL"
rev = "R01"
path = "hardware/controls"

[[boards]]
id = "RAS-FP"
rev = "R01"
path = "hardware/faceplate"
```

Keep a page once even when several modules use it. A prototype may have zero, one or several module IDs. A named version is a deliberate playable snapshot worth keeping alongside the current design. Routine editing stays in Git history. Archive all dependencies for snapshots that cannot run from a single HTML file. Exclude source templates, routing viewers and test fixtures from the playable list.

This example of `modulation/prototypes/index.toml` connects one player to both the host and the joystick.

```toml
[[pages]]
id = "rastouille-player-v1"
title = "Early player"
file = "rastouille-player-v1.html"
modules = ["rastouille"]

[[pages]]
id = "rastouille-player-v2"
title = "Four-channel player"
file = "rastouille-player-v2.html"
modules = ["rastouille"]
default_for = ["rastouille"]

[[pages]]
id = "rastouille-with-j"
title = "Joystick and gesture looper"
file = "rastouille-with-j.html"
modules = ["rastouille", "rastouille-j"]
default_for = ["rastouille-j"]
```

Rackapp exposes **Prototypes** on the module page. Show the default first, followed by earlier versions and related experiments. Keep the rack engine mapping independent of the default standalone demo. Tapage and Nocturne can both link to a single paired player. Keep Rackapp IDs, saved patch keys and existing URL fragments stable. A new prototype alone never creates another hardware entry.

Generate the module catalog, document and picture references, and offline prototype copies from these records. Keep handwritten engine and experiment code under `rack/functional/` and `rack/focus/`. The current GitHub Pages workflow publishes only `rack/`. Build all required assets into it, test from disk, and regenerate or check for stale copies in CI on subject changes. Repository-owned modules must build from a clean checkout without sibling worktrees. Retain explicit import support for genuinely external collections.

## 2. Identify hardware across its lifetime

| Identifier | Example | When it changes |
|---|---|---|
| Rackapp module | `rastouille` | A different module |
| Bare-board design and revision | `RAS-CORE R02` | Physical board revision |
| Assembly option | `R1 68R` | Fitted BOM or compatibility option |
| Production job and profile | `rastouille-with-j-set` with `full` | A different ordering package |
| Fabrication lot | `F2026-0042` | Another production run, even for an identical reorder |

Use short readable design codes, allocated once, unique across the repository. Never recycle them. Print the code and revision on each surviving PCB. See the [shared PCB rules](PCB-DESIGN.md#pcb-design-id-and-revision). Generate a searchable index from module records and historical releases. Include old names, former markings, source links, compatible assemblies, order jobs, runs and known issues. Preserve the actual text on older hardware, including ambiguous markings. Record how to disambiguate by connector location, fitted part or another measured feature.

The same Rastouille Core artwork can carry 330 Ω or 68 Ω at R1. Mark the fitted option separately. Changing a surrounding carrier or a paste stencil leaves the board code intact. The standalone two-layer J1 and the four-layer J1 made with the host differ in construction. Give concurrently manufactured variants distinct markings on their next release. A set can also have a job mark on its waste rail.

For a board that must be traced to a particular run, put the lot code on a small label after assembly. A bare-board revision can span several runs. Give individual units serial numbers only where calibration, repairs or testing make that useful.

## 3. One factory job per upload

Use lowercase names with hyphens. Put all released jobs under `<subject>/production/`. Choose a home by what arrives from the fabricator.

| Directory | Meaning | Example |
|---|---|---|
| `boards/<module>[-<role>]/` | One electronics design | `clocks/production/boards/nocturne/` |
| `faceplates/<module>/` | Mechanical front, including a PCB front | `modulation/production/faceplates/rastouille/` |
| `sets/<name>-set/` | Several PCBs fabricated together on a carrier | `mixers/production/sets/doseur-set/` |
| `coupons/<name>/` | A process or finish test | `blanks/production/coupons/finish-coupon/` |
| `kits/<name>.toml` | Optional shopping list referencing several jobs and quantities | Electronics set plus two fronts |
| `archive/` | Superseded jobs required by engineering checks | Doseur P2–P4 |

### Naming a set

- Use `<family>-set` for the usual combination. `doseur-set` yields six boards for Doseur, Send and CV. `rastouille-set` yields Core and Controls. `tapage-set` yields Engine and Face. The legacy name Face refers to populated electronics.
- Give another combination a meaningful qualifier immediately before `-set`. Examples include `rastouille-with-j-set`, `doseur-main-set` and `doseur-send-set`. Keep the suffix once. Reserve `mini-duo-set` for routed Mini electronics. Today Mini has only two faceplate fit jobs.
- Keep supplier, date, revision and order quantity out of the directory name. Document the board revisions, yield, construction, assembly side and any job-specific settings in the production guide or release evidence. Use the job name on a carrier rail only when useful. Each PCB keeps its own permanent ID after separation.
- A BOM-only option may share the same layers and CPL. A different stencil, board stack, drill pattern or placement list needs a separate job folder. Use a short profile such as `bare/` or `hybrid/`. A repeat upload belongs in the run history.

### Store layers once, make the ZIP locally

```text
modulation/production/sets/rastouille-with-j-set/
  README.md
  job.json
  gerbers/                              tracked layers and Excellon drills
  BOM.csv                               standard
  BOM-Full.csv                          lower-cost Full
  CPL.csv                               shared by standard and Full
  UPLOAD-rastouille-with-j-set.zip      generated and ignored
  hybrid/
    job.json
    gerbers/
    BOM.csv
    CPL.csv
    Extra-hand-fit.csv
    UPLOAD-rastouille-with-j-set-hybrid.zip
```

Git compresses and shares the individual files. The [packaging script](tools/gerbers.py) uses the Python standard library without KiCad. It reads reviewed layers directly from disk. Git checkout line-ending conversions are disabled for the plots. Each `job.json` records the allowlist, member order, SHA-256 digests, timestamps and compression settings that reproduce the released ZIP. Only the layer and drill files go inside. Keep BOM, CPL, manual assembly lists, proofs, editable projects and inspection results separate.

```sh
python3 tools/gerbers.py --list
python3 tools/gerbers.py rastouille-set doseur-set
python3 tools/gerbers.py modulation/production/sets/rastouille-with-j-set/hybrid
python3 tools/gerbers.py modulation
python3 tools/gerbers.py
python3 tools/gerbers.py --check
```

A collection, set name or directory includes all jobs beneath it. Use the complete directory path to select a single profile. The command prints each output path. The default builds every job, including archived releases. Use `--check` to validate the stored layers, reproduce the ZIP in memory and flag stale local archives without writing. If a check fails, resolve it before using any local ZIP. Confirm the selected build profile and manufacturer preview separately.

**Adding a job.** Start in the subject's existing CAD exporter. After its design and fabrication checks pass, call `gerbers.publish(verified_zip, job_directory, name="UPLOAD-<job>.zip")` from the exporter. Use `level=9` for level-9 DEFLATE exports. Prefer stable timestamps and sorted member names for new exports. Include the BOM and CPL for assembled jobs, checks and hand-fit instructions alongside. Link the job from that subject's production guide. Run the exporter checks, `python3 tools/gerbers.py --check` and the tests in `tools/test_gerbers.py`. Track the manifest, layers, assembly files and verification evidence. Only the local factory ZIP is ignored. Keep unrelated source and firmware archives under their existing rules.

## 4. Fabrication history

Separate a prepared package from a submission. A generated ZIP or a price estimate proves neither an order nor delivery. After an actual submission, record what happened, even when it stops at a quote. Use one immutable snapshot per upload and append dated events for feedback, changes, approval, ordering, receipt and testing. A revised upload gets another snapshot. A repeat order gets its own run entry referring to the original snapshot when identical.

```text
<subject>/production/history/
  README.md                    generated index
  2026/
    F2026-0042/                illustrative run only
      run.toml
      submissions/
        01/manifest.json
        02/manifest.json
      events.md
      inspection/
```

For each submission capture supplier, UTC date, job/profile, committed source and release, board IDs and revisions, exact filenames and SHA-256 hashes, order settings, quantity of bare panels, quantity assembled and resulting module quantities. Record the release commit and path for each immutable layer, manifest and assembly file. Preserve changed layers and their manifest when an upload differs. Keep a supplier-altered original outside the repository when its exact packaging cannot be reproduced. Record its hash and storage reference. Preserve the supplier's final matched BOM, DFM changes and approved substitutions as separate records. Log currency, cost breakdown, issues, fixes, tests and photos as available. Keep private account data, shipment details, invoices and supplier access tokens outside public Git.

In `run.toml`, list the modules in the current order and keep all upload references in `submissions`. After changing a record, rebuild [Rackapp Orders](rack/README.md#orders) with `python3 rack/tools/catalog.py`.

- For a revised job, keep both uploads and mark the earlier one with `superseded = ["01"]`. Rackapp keeps it in the lot history and excludes it from order searches. If a confirmed lot lists the same job twice and both uploads were ordered, record `superseded = []` explicitly.
- For an identical repeat, use the original lot and upload number, such as `submissions = ["F2026-0001/01"]`. Point directly to the lot holding the manifest. The new lot keeps its own date, status, set count and events. Local and reused uploads can share a lot.
- If quantities differ, record them in the new lot under `[quantities."F2026-0001/01"]` with `panels` and `boards_of_each`. Rackapp only carries over quantities when both set counts are known and equal. Otherwise missing quantities remain unknown.

The definitive question for a reorder is whether we can recover the exact sent and approved files without rerunning a newer generator. Verify hashes when retrieving them. Backfill past submissions only from evidence. Mark gaps as unknown.

## 5. Reusable engineering knowledge

Build on the existing hardware notes and audio blocks. Keep a single authoritative home per topic. Link evidence to the exact board and run where it came from.

| Folder | Keep |
|---|---|
| `hardware/components/` | MPN, supplier codes, footprint, pinout, datasheet, substitutions, caveats, dimensions and measured fit |
| `hardware/circuits/` | One folder per reusable circuit with schematic, values, operating limits, calculations, simulation, bench data and example designs |
| `hardware/fabrication/` | Fab-specific limits, panelization, placement rotation, stackups, quoting, inspection and dated lessons |
| `hardware/libraries/` | Shared KiCad symbols, footprints, models and their validation tools |

For example, keep Alpha bracket measurements in the component note, the protected CV output stage in circuits, and customer-panel rail rules in fabrication. Keep the actual job quote in the job notes and amounts paid with the run. Record whether a claim comes from a datasheet, simulation, prototype measurement or repeated production. Date changing supplier information. Promote a lesson into the checklist only when it should apply to every future design.

## 6. Add a prototype

1. Save a self-contained HTML page at `<subject>/prototypes/<name>.html`. Keep related files such as source templates and tests with their generator. A few existing build scripts use relative symlinks to edit the same player from a module folder.
2. Add one entry to the subject’s `index.toml`. Use a unique, stable page ID. List every related module or use `modules = []` for an independent study. Each linked module has exactly one `default_for` entry. Order the remaining pages as they should appear. Use `module_fragment = true` for a player that accepts a module ID after `#`, such as the [blank finish study](blanks/prototypes/index.toml).
3. Run [the Rackapp build and offline checks](rack/README.md#player-pages). Commit the sources and the generated Rackapp files together. The library uses snapshots of the pages so the complete published folder also works from disk.

For an existing module, add the new page to its subject index and leave the module ID in place. A new module needs a manifest, a panel image unless it is an idea, and an engine only if it is playable in the rack. See [Rastouille](modulation/modules/rastouille/module.toml) and the [modulation studies](modulation/prototypes/index.toml) for working examples.
