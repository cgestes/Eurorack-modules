# Doseur fabrication runs

| Run | Sent | Boards | Quantity | Status |
|---|---|---|---:|---|
| [F2026-0001](2026/F2026-0001/events.md) | 24 December 2026 | Doseur Face P5.1 and Engine P5, Send P2, CV P2, and their three fronts | 5 sets | At the fab |

Each run has one `run.toml`, dated [events](2026/F2026-0001/events.md), and one manifest per upload: the [six-board panel](2026/F2026-0001/submissions/01/manifest.json) and the [Doseur](2026/F2026-0001/submissions/02/manifest.json), [Send](2026/F2026-0001/submissions/03/manifest.json) and [CV](2026/F2026-0001/submissions/04/manifest.json) fronts. The [layout guide](../../../REPOSITORY-LAYOUT.md#4-fabrication-history) explains the rules.

## Get the exact files back

Read each `release_path` from the release commit, then compare its SHA-256 with the manifest. This works after the current jobs change.

```sh
git show 8598117:mixers/Set/Order/Doseur-Set-P5.1-P2-Gerbers.zip > Doseur-Set-P5.1-P2-Gerbers.zip
shasum -a 256 Doseur-Set-P5.1-P2-Gerbers.zip
```

These boards predate the [permanent design IDs](../../../PCB-DESIGN.md#pcb-design-id-and-revision). Identify them by the printed text in the manifests. Each module's `module.toml` gives the matching ID. The settings listed there come from the order guides, so check them against the supplier's confirmation. When the boards arrive, add the receipt, the approved BOM and any changes to the events.
