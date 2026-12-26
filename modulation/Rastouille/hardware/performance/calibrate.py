"""Generate board-specific trim coefficients from the untrimmed meter image."""

import argparse
import csv
import math
from pathlib import Path

CHANNELS = [f"ADC{i}" for i in range(8)] + [f"OUT{i}" for i in range(1, 5)]


def coefficients(low, high):
    # Reject swapped leads, saturated readings and gross faults before fitting.
    if not (
        math.isfinite(low)
        and math.isfinite(high)
        and abs(low + 4) <= 0.25
        and abs(high - 4) <= 0.25
    ):
        raise ValueError(f"Check the +/-4 V readings {low}, {high}")
    return ((low + high) / 2, 8 / (high - low))


def generate(path):
    trims = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            name = row["channel"]
            if name in trims or name not in CHANNELS:
                raise ValueError(name)
            trims[name] = coefficients(float(row["minus4_V"]), float(row["plus4_V"]))
    if set(trims) != set(CHANNELS):
        raise ValueError(
            f"Missing measurements for {sorted(set(CHANNELS) - set(trims))}"
        )
    lines = [
        "#pragma once",
        "namespace performance {",
        "struct Trim { float offset, scale; };",
    ]
    for name, channels in [("inputTrim", CHANNELS[:8]), ("outputTrim", CHANNELS[8:])]:
        lines.append(f"constexpr Trim {name}[] = {{")
        for ch in channels:
            offset, scale = trims[ch]
            lines.append(f"    {{{offset:.9f}f, {scale:.9f}f}}, // {ch}")
        lines.append("};")
    return "\n".join(lines + ["}", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readings", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = generate(args.readings)
    with args.output.open("x") as stream:
        stream.write(data)
