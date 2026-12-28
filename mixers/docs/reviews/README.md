# Doseur layout reviews

The [P5 and P1 review with mixer, Send P2 and CV P2 updates](Doseur-P5-P1.md) covers the three routed modules together, including the production CV clamp rating, headphone loads, Send assembly clearance and field checks.

See also the [A2.7 schematic review](A2.7-REVIEW.md). The reports retain the names, paths and dates used at review time. The current module is Doseur. [REPORT.md](REPORT.md) compares P5 at `61a5e44` with the alternative layout at `7f187df`. Its tables are in [out/xtalk.txt](out/xtalk.txt) and [out/xtalk.json](out/xtalk.json). The other files under `out/` are compact summaries from that comparison, including the December 2026 supplier snapshot.

- [REVIEW.md](REVIEW.md) compares P4 at `29586de` with `41bf2fa`. [mixer.md](mixer.md) is the earlier cross-review.
- [P6-trial.md](P6-trial.md) and [P6-fields.json](P6-fields.json) compare fixed P5 at `6547b3a` with an uncommitted header trial. The trial has no Git revision to export. The JSON preserves the measured paths and node results.

**Earlier solver results are incomplete.** Before the `field.py` fix, the + and − inputs could share a cache file. The old results lack independent − inputs for U708B, U708D and the C/D pairs of U102, U202, U302, U402, U502 and U602. Use the corrected scripts here and start with a fresh output directory for each comparison. The cache key distinguishes net names but does not include the board commit.

## Reproduce the P5 comparison

The original run used KiCad 10.0.5, Python 3.15.2, NumPy 2.5.5 and SciPy 1.18.1. KiCad's bundled Python 3.9.13 supplies `pcbnew`. The P6 trial and archive check used Python 3.13.18 with the same NumPy and SciPy. Run from the repository root in a checkout containing both commits. The commands use macOS paths and `uv`.

```sh
set -eu
repo=$(git rev-parse --show-toplevel)
run=$(mktemp -d)
kp=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
mkdir -p "$run/src/p5" "$run/src/cl" "$run/out/dump" "$run/out/net" "$run/out/field"
cp -R "$repo/mixers/docs/reviews/scripts" "$run/"
cp "$repo/tools/boardkit/field.py" "$repo/tools/boardkit/dump.py" "$run/scripts/"
cp "$repo/mixers/docs/reviews/out/net/p5-to-cl-names.json" "$run/out/net/"
git -C "$repo" archive 61a5e44 mixers/boards/B-MIX-P5 | tar -xf - -C "$run/src/p5"
git -C "$repo" archive 7f187df mixers/kicad/B-MIX | tar -xf - -C "$run/src/cl"
cd "$run"
p5=src/p5/mixers/boards/B-MIX-P5
cl=src/cl/mixers/kicad/B-MIX
for n in Face Engine Panel
do
    key=$(printf '%s' "$n" | tr '[:upper:]' '[:lower:]')
    "$kp" -I -B scripts/dump.py "$p5/$n/$n.kicad_pcb" "out/dump/p5-$key.json"
done
for n in control main panel
do
    "$kp" -I -B scripts/dump.py "$cl/B-MIX-$n.kicad_pcb" "out/dump/cl-$n.json"
done
kicad-cli sch export netlist --format kicadxml -o out/net/cl.xml "$cl/B-MIX.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o out/net/p5.xml "$p5/B-MIX/B-MIX.kicad_sch"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python numpy==2.5.5 scipy==1.18.1
export VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv/bin/python scripts/h2h_stack.py -v >out/stack.txt
.venv/bin/python scripts/h2h_panel.py >out/panel.txt
.venv/bin/python scripts/h2h_batch.py all 3 >out/solve.log
test "$(grep -c 'info 0$' out/solve.log)" -eq 142
.venv/bin/python scripts/h2h_xtalk.py
printf 'Results in %s/out\n' "$run"
```

These revisions produce 142 board solves for 70 nets per layout. Both headphone feeds span two boards on the alternative layout. For a quick check run `h2h_batch.py vca_in 3` first. Finish all groups before generating the report. When changing commits, check the board paths, net aliases and expected count. The XML from the alternative schematic classifies the nets. Read [REPORT.md](REPORT.md) §3 for the assumptions behind the 20 kHz estimates.

## Script index

| Scripts in [scripts/](scripts/) | Purpose |
|---|---|
| `dump.py`, `lib.py` | Export KiCad geometry and read board data, coordinates and net aliases. |
| `parity.py`, `run_drc.py`, `refill_check.py` | Compare pins with XML, run isolated DRC and parity checks, and compare stored fills with fresh fills. |
| `audit.py`, `planes.py`, `netlen.py` | Measure minimum features, plane coverage and stitching, and audio path lengths and vias. |
| `near.py`, `pic.py`, `coupling.py` | Locate close net pairs, render board crops and estimate coupling from conductor geometry. |
| `field.py`, `h2h_batch.py`, `h2h_validate.py` | Solve one net, schedule both boards per layout and check the solver against test structures and finer meshes. |
| `h2h_xtalk.py`, `xtalk.py` | Aggregate 20 kHz pickup and signed bus sums. The earlier reporting script also supplies the net classifier. |
| `batch_field.py`, `xt2.py` | Run the earlier P4 groups and summarize control and headphone results. |
| `decouple.py`, `power.py`, `h2h_power.py` | Measure bypass paths, estimate rail resistance and compare rail widths and return vias. |
| `h2h_stack.py`, `h2h_panel.py`, `h2h_height.py` | Match stack pins, compare panel copper with each half and check facing part heights. |
| `hand.py`, `spacer.py`, `h2h_tp.py` | Check solder access, mounting clearance and rear probe access including mask and ribbon coverage. |
| `cpl.py`, `h2h_bom.py`, `h2h_zip.py` | Check placement transforms, compare fitted parts and order codes, and compare unpacked factory files with fresh plots. |

`dump.py` and `field.py` are shared with later designs and live in [tools/boardkit](../../../tools/boardkit/README.md). The commands above copy them next to the others.

This directory omits environments, source trees, dumps and individual field caches. The [historical review archive](../../archive/README.md#checking-earlier-boards) preserves the recovered solver inputs and outputs separately. For the optional mask and ZIP checks, unpack each order ZIP into `out/zip/p5` or `out/zip/cl` and put matching KiCad exports in `p5-re` and `cl-re` alongside them. The P4-era utilities use their original board keys and paths.
