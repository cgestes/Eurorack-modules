#!/bin/sh
# Host-only checks. Exercise both converters and the shared engine.
set -eu
cd "$(dirname "$0")/../hardware"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
check() {
    "${CXX:-c++}" -std=c++17 -Wall -Wextra -O1 -fsanitize=address,undefined "$@" -o "$tmp/check"
    "$tmp/check"
}
check -DRASTOUILLE_ECO -Ibench ../tests/dac80504.cpp
check -DRASTOUILLE_ECO -I../src -Ibench -Iperformance ../tests/gestures.cpp
for test in ../tests/env10.cpp performance/check.cpp ../tests/gestures.cpp; do
    check -DRASTOUILLE_ECO -DRASTOUILLE_ENV10 -I../src -Ibench -Iperformance "$test"
done
# Fit four different transfer curves with the actual board calibration tool.
python3 - "$tmp/meter.csv" <<'PYDATA'
import sys
with open(sys.argv[1], "w") as f:
    print("channel,minus4_V,plus4_V", file=f)
    for i in range(8):
        print(f"ADC{i},-4,4", file=f)
    for i, (zero, gain) in enumerate([(0,1), (.02,.98), (-.025,1.02), (.04,1.005)],1):
        print(f"OUT{i},{zero-4*gain},{zero+4*gain}", file=f)
PYDATA
python3 performance/calibrate.py "$tmp/meter.csv" "$tmp/unit.h"
check -DRASTOUILLE_ECO -DRASTOUILLE_ENV10 -DBOARD_TRIMS=\"$tmp/unit.h\" \
    -I../src -Ibench -Iperformance ../tests/env10_trim.cpp
check -Isupport/screen bench/check.cpp
sh performance/check.sh
check ../../rastouille-j/hardware/looper/test.cpp
python3 ../tests/plug_detectors.py
python3 ../../rastouille-j/check_j6.py
