"""Use the production U11 load and target checks on candidate quad amplifiers."""

import itertools
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inputs import MODELS, get_model

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "pcba"))
from output_check import errors_mv, measure, meets_limits


def case(task):
    (amp, data), resistance, pf, rails = task
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        (folder / ".spiceinit").write_text("set ngbehavior=ps\n")
        (folder / (amp + ".lib")).write_bytes(data)
        metrics = measure(folder, amp, resistance, pf, rails)
        # Illustrate how much of the late error a fixed zero trim could remove.
        # Keep the actual factory check untrimmed.
        trace = [
            tuple(map(float, line.split()))
            for line in (folder / "step.dat").read_text().splitlines()
        ]
        offset = 1000 * next(v for t, v in trace if t >= 0.00399)
        errors = list(errors_mv(trace, 0.0019))
        return metrics, offset, min(errors), max(errors)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    print(
        "Model / load / pF / rails / dB_DAC, dB_IN+, excursion mV, error mV at 0.9 and 1.9 ms"
    )
    with ThreadPoolExecutor(4) as pool:
        for amp in MODELS:
            model = get_model(Path(sys.argv[1]), amp)
            tasks = list(
                itertools.product(
                    [model],
                    ("50k", "1G"),
                    (100, 1000, 5000, 10000),
                    ((15, -11.5), (14, -10.85)),
                )
            )
            results = list(pool.map(case, tasks))
            passed = 0
            zero = results[0][1]  # 50k / 100 pF, +15 V / -11.5 V
            trimmed = []
            for (_, r, c, rails), (metrics, _, low, high) in zip(tasks, results):
                peak, internal, excursion, early, settled = metrics
                assert abs(max(abs(low), abs(high)) - settled) < 1e-6
                passed += int(meets_limits(peak, internal, excursion, settled))
                trimmed.append(max(abs(low - zero), abs(high - zero)))
                print(amp, r, c, *rails, *(f"{v:.3f}" for v in metrics))
            print(
                amp,
                passed,
                "of 16 meet the U11 thresholds including the untrimmed 1.9 ms limit",
                flush=True,
            )
            print(
                f"Subtracting a fixed {zero:.4f} mV zero leaves {max(trimmed):.4f} mV worst at 1.9 ms"
            )
