# Doseur Send P2 and Doseur CV P2

Work in `mixers` with KiCad 10.0.5, its matching Python and `kicad-cli` on PATH. The source circuits are Send A2.9 and CV A2.11 in [shared/circuits](../../circuits/README.md). The production projects live in [Doseur-Send](../../../modules/doseur-send/README.md) and [Doseur-CV](../../../modules/doseur-cv/README.md). Each preserves the circuit, adds a Stack sheet and probe pads, and uses the P5 size rules. Every routed half has a dedicated inner ground plane. Turning the Face over for assembly puts both planes on panel In1.

## Reproduce

```sh
export KICAD_PYTHON=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
work=$(mktemp -d)
for module in B-SEND B-CV
do
    python3 shared/tools/expand/rebuild.py "$module" "$work/replay"
    "$KICAD_PYTHON" shared/tools/expand/release.py "$module" "$work"
    uv run --python 3.12 --with pypdf --with reportlab python shared/tools/expand/guide.py "$module" "$work"
done
python3 shared/circuits/Checks/verify.py
python3 shared/circuits/Checks/operating_points.py
checks="$PWD/shared/circuits/Checks"
(cd "$work" && python3 "$checks/linked.py")
"$KICAD_PYTHON" ../hardware/check_panel_parts.py modules/doseur-cv/Face/Face.kicad_pcb modules/doseur-send/Face/Face.kicad_pcb
```

Set `KICAD10_FOOTPRINT_DIR` on other installations. The replay writes into an empty destination. It reuses the saved placements and routed traces. The separate release command reads the published boards, verifies them, refreshes the order output and supplies placement geometry to the guide. The guide uses the saved preview PNGs. For new boards render the top of Panel at 2160 × 1880 and the bottom of Engine at 1200 × 1880 using `kicad-cli pcb render --zoom 0.90 --quality high --background opaque`. Timestamps and KiCad UUIDs can vary. Compare the net and via tables, BOM and CPL. A failed initial zone fill can leave the stitching step without ground copper. The generator retries the fill once and stops if a required ground layer is empty. The release also checks the actual distance to a ground return after routing.

The first routing pass used `clang++ -O3 -std=c++17 -DGRID_WIDTH=718 -DSIGNAL_LAYERS=3 shared/tools/stack/route.cpp`. After running project.py with the module and work directory, cores.py takes the same arguments plus a board name and `exchange` to emit a router input. The router takes an output path and seed, reading the input on stdin. The Face and Engine seeds were 84 and 29 for Doseur Send and 29 and 84 for Doseur CV. The final .routes files include manual copper edits. Each record contains the 1-based .nets index, layer, start and end in tenths of a millimetre and width class. A layer of -1 denotes a via. The final pass centres three Doseur Send links off grid, widens supply runs, stitches ground and places the legends.

For Send P2 the Face layout moves R401, R402, R403, R425 and their copies in banks B and C. The saved routes include the matching trace edits and the UPCR via move. The Engine copper is unchanged. Release checks all 36 pot tabs against the 0402 lands on the Face and the mirrored assembly panel for a minimum 0.50 mm gap.

For CV P2 the Engine router used seed 84 with the revised placement. The saved route adds one ground stitch at local (0.8, 22.8) mm. The Face keeps its original routing. [B-CV-parts.csv](B-CV-parts.csv) overrides the 2k2 part only on CV. The release rejects a different part number at those six sites. After export run the operating point check against the actual BOM.

## Independent checks

Use [the archived review scripts](../../../docs/reviews/README.md) for the comparison.

```sh
uv run --python 3.13 --with numpy --with scipy python shared/tools/expand/fields.py docs/reviews/scripts
```

Each of the 60 local field solutions uses the saved four copper layers including pours and supply conductors. The solver assigns 1 V to one input and grounds the other conductors. The resulting CSV reports individual capacitances above 0.02 fF. Separate input keys prevent plus and minus collisions even with the original cache implementation. A first-order estimate for one injected tone at a virtual earth is 2π f Rfeedback C. Actual transfer depends on source impedance, phase, topology and loop gain. These results exclude cable coupling, return impedance, magnetic coupling and the rest of the physical stack.

Core/Stock.csv records JLCPCB's reported available quantities from the linked listings on the check date. They are a snapshot. Recheck availability, the keyed cables, every placement orientation, actual header engagement and control fit before ordering.
