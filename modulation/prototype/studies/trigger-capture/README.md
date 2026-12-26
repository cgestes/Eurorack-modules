# Rastouille S7.4 pulse capture

**Use TRIG1–4 for short pulses.** A separate fast path is justified on global CLK and RST. For interchangeable CV and trigger jacks, give CV1–6 the same dual connection. Keep cable detection independent. This is a simulation and design recommendation. The S7.4 hardware and firmware are unchanged.

## Why this matters

The [ER-101 manual, page 28](https://docs.orthogonaldevices.com/images/er-101-user-manual-f2.09.pdf#page=28) allows 0.1–9.9 ms triggers. The [Ladik U-090](https://ladik.ladik.eu/?page_id=2857) can produce a roughly 100 µs reset. Even a very slow clock can have pulses that short.

The [original Ornament & Crime](https://ornament-and-cri.me/hardware-basics/) separates analogue and trigger sockets. [Paul Stoffregen's O_C T4.1](https://github.com/PaulStoffregen/O_C_T41#external-trigger) connects each of the first four CV jacks to both an analogue input and a trigger comparator by default. [The annotated drawing](https://github.com/PaulStoffregen/O_C_T41/blob/main/pictures/ext_trigger_schematic_default.png) shows an LM339 circuit branching off the tip before analogue filtering. JP1–4 can separate the triggers for external jacks. Only CV1–4 get that parallel path.

## Results

The [diagnostic](../../routing-s7.4/bench/main.cpp) converts one of eight channels each 32 kHz tick. The interval for each jack is 250 µs. The [edge detector](../../routing-s7.4/bench/patch.h) uses 2 V rising and below 0.8 V to rearm. CLK and RST use that code today. CV1–6 results project the same algorithm onto their own filters. The digital TRIG1–4 receivers and the separate switched contacts used for plug sensing are outside this model.

Each entry gives the fraction of 500 evenly spaced arrival phases that captured the expected number of edges. Nominal components, 1 kΩ source, rectangular pulses from 0 V, settled plug, no missed firmware ticks. For a pulse pair both edges must register. Periodic pulses at a fixed phase can miss repeatedly. The percentages describe phase coverage, not measured error rates.

| Stimulus | CV1–4 | CV5–6 | CLK / RST |
|---|---:|---:|---:|
| 3.3 V, 100 µs | 21.8% | 28.6% | 0% |
| 5 V, 100 µs | 46.0% | 45.4% | 33.0% |
| 9 V, 100 µs | 68.8% | 62.6% | 72.8% |
| 5 V, 200 µs | 90.2% | 87.8% | 89.4% |
| 5 V, 500 µs | 100% | 100% | 100% |
| 5 V, two 1 ms pulses, 100 µs low | 0% | 0% | 0% |
| 10 V, two 1 ms pulses, 500 µs low | 100% | 100% | 84.8% |
| 10 V, two 1 ms pulses, 1 ms low | 100% | 100% | 100% |

Across 3.3, 5, 9 and 10 V, 0, 1 and 2 kΩ sources and independent capacitor offsets of −5%, 0 and +5%, every isolated 500 µs pulse registered. At 10 V, 2 kΩ and both capacitors +5%, a 500 µs low gap between 1 ms pulses gave only 47.8% coverage on CLK/RST. **Use 1 ms high and 1 ms low as a conservative starting point.** All tested 1 ms pairs with that gap passed at 4 kS/s. Verify with a physical prototype.

The passive two-stage CLK/RST network alone attenuates the 3.3 V, 100 µs pulse to a peak of about 1.77 V after nominal bias correction. The independent ngspice check uses the external circuit only. Faster ADC sampling cannot recover this case at a 2 V threshold. At 5 V, increasing the per-jack rate to 16 kS/s captured all nominal 100 µs arrivals. Feasibility on the shared firmware schedule is untested.

## Reproduce

From this directory, run the following commands with a C++17 compiler and ngspice.

```sh
c++ -O2 -Wall -Wextra -std=c++17 sweep.cpp -o /tmp/rast-s74-capture
/tmp/rast-s74-capture > /tmp/rast-s74-sweep.csv
/tmp/rast-s74-capture finer > /tmp/rast-s74-fine.csv
/tmp/rast-s74-capture finer bypass > /tmp/rast-s74-bypass.csv
ngspice -b passive.cir
```

A zero gap in the CSV denotes an isolated pulse. The sweep uses the [S7.4 schematic generator](../../routing-s7.4/generate.py), [BOM values](../../routing-s7.4/BOM.csv) and [nominal ADC scaling](../../routing-s7.4/bench/protocol.h). CV1–4 have two 2.21 kΩ / 15 nF sections with a follower between them. X uses 2.2 nF then 22 nF and a 2.2 MΩ return after its first resistor. CLK/RST have a 220 kΩ tip return and two unbuffered 2.21 kΩ / 15 nF sections. The ADC load is 1 MΩ to 2.25 V.

The [ADA4096](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4096-2_4096-4.pdf) model is a unity follower limited to 0.4 V/µs. Two identical real poles approximate the [ADS8688A internal filter](https://www.ti.com/lit/ds/symlink/ads8688a.pdf#page=27) at −3 dB at 15 kHz. Integration uses 25 ns steps. Halving that step changed phase coverage by at most 0.4 percentage points across 8,700 rows. Bypassing the internal filter left the nominal 5 V, 100 µs results unchanged at 4 kS/s. Marginal gap cases depend more strongly on the filter model. Noise, finite source edges, component drift, cable effects, overload and firmware jitter need bench tests.

## Prototype target

Split the tip ahead of the slow filtering, add a protected high-impedance comparator with hysteresis and capture edges in hardware. Preserve the existing precision CV load and pitch calibration. For X, check whether a tap on the Core before the large second capacitor can keep the expander passive. Verify the input loading, protection, edge readout and available pins before committing a layout. A comparator alone still needs a fast reader or latch. The 1 kHz plug scan is too slow. Test repeated 100 µs highs and lows at varying phase against an edge counter and oscilloscope while the display and DAC are busy.
