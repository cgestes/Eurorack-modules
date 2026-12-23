# Doseur archive

Use the [current module folders](../README.md) for builds. The earlier factory packages here belong to their original layouts.

| Layout | Purpose |
|---|---|
| [P1](previous-layouts/B-MIX/README.md) | First routed pair and [routing comparison](previous-layouts/B-MIX/A2.9-report.md) |
| [P2](previous-layouts/B-MIX-P2/README.md) | [Assembly cost calculator](previous-layouts/B-MIX-P2/Cost.html) and framed boards |
| [P3](previous-layouts/B-MIX-P3/README.md) | Economic assembly on both boards |
| [P4 R3](previous-layouts/B-MIX-P4/README.md) | Last layout with two separate carriers |

The [panel alternatives](design-studies/) include [knob spacing comparisons](design-studies/B-MIX-A2-vs-Xer-Dualis.html). The original [control and 12 × 6](simulations/control-and-12x6/README.md) and [12 × 12](simulations/12x12/README.md) simulations document early assumptions. Use the [current panel map](../shared/circuits/Panel-map.csv) for dimensions.

## P4 build inputs

Keep [B-MIX-P4](previous-layouts/B-MIX-P4/) intact. The P5 generator applies routing changes to its Face and Engine boards. Parity and order checks read the P4 allocation, test points, BOM and placements. The expander generators reuse the P4 Engine project settings and rules. Reproduce historical layouts in a separate checkout to keep these inputs unchanged.

## Checking earlier boards

The [recovered independent review](independent-review.tar.gz) preserves the historical scripts, netlists, logs, field results and intermediate P5 layouts. Use the [corrected review scripts](../docs/reviews/README.md) for new comparisons. The original manifest includes four Python bytecode files omitted from the archive. To verify the 485 source and data files, run these commands from the repository root.

```sh
review=$(mktemp -d)
tar -xzf mixers/archive/independent-review.tar.gz -C "$review"
(cd "$review/independent-review" && grep -v '/__pycache__/' SHA256SUMS | shasum -a 256 -c -)
```

The legacy stack tools extract the A2.10 schematic from Git commit `eb451d7` into a temporary directory. They omit the 22 P4 test pads when checking P1–P3. The P5 schematic has different stack connections. The [P1–P4 comparison](previous-layouts/B-MIX/A2.9-report.md) also uses `f6d910d` as an independent reference. These historical checks require those commits locally. Current production builds use files in the checkout.

The old download bundles remain in Git. From the repository root, `git ls-tree -r --name-only efd5bb4 mixers/downloads` lists them.
