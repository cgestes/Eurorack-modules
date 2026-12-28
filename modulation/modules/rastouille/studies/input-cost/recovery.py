"""Large input steps across the negative limit. Check recovery and spurious gates."""

import itertools
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inputs import MODELS, PATHS, RAILS, S75, SOURCES, get_model, sim

# Initial DC at zero. Use settled ±4 V to trim, then test across the full span.
LEVELS = (-4, 4, -10, 10, -10, 0, -5, 5)
LSB = 20.48 / 65536


def run(model, mask, rs, corner, *, rails=RAILS, gate=S75):
    wave = "0 0 " + " ".join(
        f"{i}.09999m {prev} {i}.10000m {v}"
        for i, (prev, v) in enumerate(zip((0, *LEVELS), LEVELS))
    )
    trace = sim(
        model,
        mask,
        rs,
        corner,
        "pwl(" + wave + ")",
        "tran 0.5u 8.0999m 0 0.5u\nwrdata out v(src) v(tip) v(adc) v(gate)",
        rails=rails,
        gate=gate,
    )
    assert trace[-1][0] >= 0.008099
    segments = [[] for _ in LEVELS]
    for t, src, tip, adc, level in trace:
        i = int((t * 1000 - 0.1) // 1)
        if i >= 0 and t * 1e6 - 1000 * i - 100 < 999.95:
            segments[i].append((t * 1e6 - 1000 * i - 100, src, tip, adc, level))
    _, _, lo, a, _ = segments[0][-1]
    _, _, hi, b, _ = segments[1][-1]
    assert b > a and hi - lo > 7.9
    state = False
    extra = 0
    missed = 0
    settle = 0
    for goal, samples in zip(LEVELS, segments):
        _, src, target, _, _ = samples[-1]
        assert abs(src - goal) < 1e-6 and samples[-1][0] > 999
        transitions = 0
        expected = int(state != (goal > 2))
        last_bad = -1
        for i, (_, _, _, v, level) in enumerate(samples):
            high = level > 1.65 + 0.075 * corner
            transitions += high != state
            state = high
            if abs(lo + (v - a) * (hi - lo) / (b - a) - target) > LSB:
                last_bad = i
        extra += abs(transitions - expected)
        if last_bad == len(samples) - 1:
            missed += 1
        else:
            settle = max(settle, samples[last_bad + 1][0])
    return extra, missed, settle


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    print(
        "Model / V+ V- / unexpected or missing gate transitions / steps outside one ADC LSB at 999 us (of 72) / worst passing settling time us"
    )
    with ThreadPoolExecutor(5) as pool:
        for name in MODELS:
            model = get_model(Path(sys.argv[1]), name)
            for rail, volts in enumerate(RAILS):
                cases = list(itertools.product([model], PATHS, SOURCES, [rail - 1]))
                results = list(pool.map(lambda task: run(*task), cases))
                wrong, missed, delay = zip(*results)
                print(
                    name,
                    *volts,
                    sum(wrong),
                    sum(missed),
                    round(max(delay), 2),
                    flush=True,
                )
                if name in ("TLV9302", "OPAx191"):
                    assert not any(wrong) and not any(missed) and max(delay) < 750
