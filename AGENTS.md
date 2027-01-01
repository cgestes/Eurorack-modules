# Agent instructions

- **Before drawing a schematic, routing a board or reviewing one, read [DESIGN-CHECKLIST.md](DESIGN-CHECKLIST.md).** It holds the owner's default decisions and the lessons from B:MIX. Work through it again before preparing an order.
- [PCB-DESIGN.md](PCB-DESIGN.md) has the detailed rules for every board.
- **Before adding, moving or renaming a module, prototype, guide, script or fabrication job, read [REPOSITORY-LAYOUT.md](REPOSITORY-LAYOUT.md).** It gives each one its folder and name.
- **Before writing lettering, panel, plot-repair, via-check or field-solver code, look in [tools/boardkit](tools/boardkit/README.md).** Import it from there.
- **Fullscreen module apps simulate the real hardware.** Only physical controls can operate the module. Keep jacks, lamps, printed legends and non-touch displays passive. Preserve the panel's gestures and modes, including holds and combinations. Keep browser controls and simulated external signals separate. See [Player pages](rack/README.md#player-pages).
- **Before committing a change under `modules/`, `prototypes/`, `production/`, `rack/` or `tools/`, get both checks green** from the repository root, with Python 3.11 or newer. CI covers only the Rackapp part, and only after a push to `main`.

  ```sh
  python3 tools/gerbers.py --check          # released Gerbers still match their manifests
  python3 -m unittest discover -s tools     # the layout rules, BOMs, board IDs, shared code, Rackapp copies
  ```

  A [commit hook](.githooks/pre-commit) runs them for you, and the Gerber check only when factory files are staged. The first run of the tests turns it on for the clone and all its worktrees. Fix what it reports rather than using `--no-verify`.

  Stale Rackapp copies, or an edited module guide or picture: [rebuild them](rack/README.md#player-pages).
- **After sending an order to a fab, or hearing back about one, record it** in the subject's `production/history/`. Follow [fabrication history](REPOSITORY-LAYOUT.md#4-fabrication-history) and the [Doseur run](mixers/production/history/README.md).
- [README.md](README.md) shows how the repo is organised.
