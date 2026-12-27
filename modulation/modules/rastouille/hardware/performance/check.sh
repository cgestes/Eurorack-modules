#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
player=../../src
if [ ! -f "$player/monitor.h" ]; then player=../player/src; fi
for option in -UMETER -DMETER; do
  "${CXX:-c++}" -std=c++17 -O1 -Wall -fsanitize=address,undefined "$option" -I"$player" -I../bench check.cpp -o "$work/check"
  "$work/check"
done
python3 -B - "$work" <<'PY'
from calibrate import CHANNELS,generate,coefficients
from pathlib import Path
import sys
p=Path(sys.argv[1])/'sample.csv'
p.write_text('channel,minus4_V,plus4_V\n'+''.join(x+',-3.98,4.06\n' for x in CHANNELS))
assert generate(p).count('0.040000000f, 0.995024876f')==12
for pair in [(4,-4),(float('nan'),4),(-4,3.4),(-4,0)]:
    try: coefficients(*pair)
    except ValueError: continue
    raise AssertionError(pair)
p.write_text('channel,minus4_V,plus4_V\n')
try: generate(p)
except ValueError: pass
else: raise AssertionError('empty readings accepted')
print('PASS synthetic two-point trims, missing and invalid readings rejected')
PY
