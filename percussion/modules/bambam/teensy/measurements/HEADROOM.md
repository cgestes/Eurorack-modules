# BAMBAM+ on Teensy 4.1 · factory patch headroom

Measured 26 December 2026 on the 600 MHz Teensy 4.1. USB stereo capture ran alongside the 320 × 240 display, encoder, LED strip and both Trills. Each of the 80 patches played live at its factory settings for three beats plus 45 ms. Repeat caching was disabled.

**Split reed left the least time**, 1182 µs of the 2,902 µs audio deadline (40.74%). Across 34,368 callbacks the synth averaged 26.14%. No callbacks missed a deadline. The USB stream stayed active, the audio pool peaked at 6/16 blocks and no allocations failed or samples needed Side limiting. The highest stereo sample across the USB capture reached -4.91 dBFS.

The average and p99 columns measure the synth callback. The p99 bucket rounds up to the nearest percentage point. Peak includes the entire AudioStream update. Remaining time is the 128-frame deadline at 44.1 kHz minus this peak. Foreground UI work runs in that remaining time. Edits can change the load. The synthetic stress test is listed separately below.

## Stress 27

With USB recording and panel updates active, the 600 MHz Teensy 4.1 rendered all 27 voices live at 4× oversampling. The unchanged patch aligns all three attacks at 200 BPM. Each edit test sent serial commands for Gap (0–3), Fold (50–64), Width (95–100) and BPM (195–206). Each hit uses the latest settings at its onset. Repeat caching stayed off.

| Test | Synth mean | Synth p99 bucket | Graph peak | Late blocks |
|---|---:|---:|---:|---:|
| Original, 4 s | 130.03% | ≥100% | 143.96% | 1,059 / 1,134 |
| Previous build, 24 s | 84.64% | ≤90% | 93.98% | 0 / 8,272 |
| Previous build, 368 commands over 13 s | 84.85% | ≤95% | 95.37% | 0 / 4,486 |
| Current, 24 s | 70.45% | ≤75% | 77.87% | 0 / 8,272 |
| Current, second 24 s | 70.45% | ≤75% | 77.70% | 0 / 8,270 |
| Current, 449 commands over 13 s | 70.66% | ≤79% | 78.92% | 0 / 4,490 |
| Current, 472 commands over 13 s | 70.69% | ≤79% | 79.18% | 0 / 4,484 |
| Current, 2,128 commands over 60 s | 70.62% | ≤79% | 78.90% | 0 / 20,677 |

The highest measured peak left **20.82% (604 µs)** of the 2.90 ms block. No audio allocations failed and no samples needed Side limiting. Other edits or additional interrupts can change that margin. The panel build leaves 91,904 bytes of RAM1 for local variables and 230,912 bytes in RAM2 for dynamic allocation. The longest synth call chain uses about 28 KB of stack according to ARM GCC's static stack estimates.

[Direct USB recording](Stress-27-optimized.wav) · [First measurements](peak80.log) · [Steady retest](stress.log) · [Edit retest](edits.log) · [One-minute run](edits60.log)

Against the previous desktop build, the new desktop render differed by at most one 16-bit step per sample across the factory bank and two on Stress 27 (99.1 dB signal-to-error ratio). USB capture introduces a separate timing difference. Across 75 aligned Stress 27 hits the median signal-to-error ratio against the previous desktop waveform was 77.0 dB. Five hits showed a one-frame slip. The USB and board clocks are independent. See the [alignment measurements](alignment80.log).

## Factory patches

[Listen to the board sweep](Teensy-80-live.wav) in numerical order. Each patch had at least one aligned hit above 45 dB signal-to-error ratio against desktop PCM, skipping the initial splice. The table is sorted by peak cost.

| Patch | Name | BPM | Mean | p99 | Graph peak | Remaining | Time left |
|---:|:---|---:|---:|---:|---:|---:|---:|
| 70 | Split reed | 150 | 54.26% | ≤58% | 59.26% | 40.74% | 1182 µs |
| 14 | Undertow | 190 | 35.09% | ≤51% | 58.48% | 41.52% | 1205 µs |
| 17 | Iron shell | 172 | 46.98% | ≤53% | 52.85% | 47.15% | 1368 µs |
| 62 | Off grid | 142 | 33.61% | ≤51% | 51.23% | 48.77% | 1416 µs |
| 73 | Sawblade | 150 | 37.13% | ≤49% | 50.04% | 49.96% | 1450 µs |
| 46 | Zaag bite | 160 | 37.46% | ≤49% | 48.29% | 51.71% | 1501 µs |
| 45 | Chain mill | 172 | 40.03% | ≤48% | 47.90% | 52.10% | 1512 µs |
| 05 | Steel press | 172 | 41.31% | ≤47% | 47.54% | 52.46% | 1523 µs |
| 04 | Wide tail | 200 | 33.86% | ≤45% | 45.03% | 54.97% | 1596 µs |
| 58 | Gargle | 142 | 35.90% | ≤44% | 44.75% | 55.25% | 1604 µs |
| 06 | Aftershock | 190 | 35.54% | ≤45% | 44.54% | 55.46% | 1610 µs |
| 69 | Foghorn | 172 | 40.91% | ≤43% | 44.29% | 55.71% | 1617 µs |
| 07 | Scrap yard | 148 | 32.56% | ≤41% | 42.90% | 57.10% | 1657 µs |
| 39 | Rust snare | 182 | 32.53% | ≤39% | 39.62% | 60.38% | 1752 µs |
| 77 | Hydraulic | 140 | 32.93% | ≤39% | 39.51% | 60.49% | 1756 µs |
| 09 | Sync press | 172 | 32.29% | ≤39% | 39.47% | 60.53% | 1757 µs |
| 08 | Rumble | 200 | 31.08% | ≤39% | 38.91% | 61.09% | 1773 µs |
| 71 | Long slide | 120 | 34.43% | ≤39% | 38.57% | 61.43% | 1783 µs |
| 74 | Alarm | 144 | 34.28% | ≤39% | 38.53% | 61.47% | 1784 µs |
| 65 | Arc welder | 148 | 32.53% | ≤38% | 38.15% | 61.85% | 1795 µs |
| 16 | Reanimated | 200 | 32.27% | ≤37% | 36.92% | 63.08% | 1831 µs |
| 30 | Rivet ride | 110 | 27.73% | ≤36% | 36.83% | 63.17% | 1834 µs |
| 13 | Brown hit | 172 | 29.64% | ≤37% | 36.34% | 63.66% | 1848 µs |
| 76 | Dust gate | 148 | 27.00% | ≤35% | 36.09% | 63.91% | 1855 µs |
| 47 | Kiln | 214 | 30.17% | ≤36% | 36.00% | 64.00% | 1858 µs |
| 75 | Up laser | 148 | 31.30% | ≤36% | 35.72% | 64.28% | 1866 µs |
| 63 | Comb stab | 144 | 27.48% | ≤35% | 35.64% | 64.36% | 1868 µs |
| 18 | Ghost tail | 190 | 30.46% | ≤36% | 35.54% | 64.46% | 1871 µs |
| 51 | Dub tail | 140 | 31.53% | ≤35% | 35.17% | 64.83% | 1882 µs |
| 57 | Yoi | 150 | 27.54% | ≤33% | 34.70% | 65.30% | 1895 µs |
| 64 | Servo | 150 | 28.31% | ≤34% | 34.13% | 65.87% | 1912 µs |
| 27 | Loose rivet | 145 | 28.09% | ≤33% | 34.07% | 65.93% | 1914 µs |
| 43 | Springbox | 168 | 27.18% | ≤34% | 33.73% | 66.27% | 1924 µs |
| 19 | Shrapnel | 148 | 28.21% | ≤33% | 33.10% | 66.90% | 1942 µs |
| 79 | Tape stop | 140 | 29.83% | ≤33% | 33.04% | 66.96% | 1944 µs |
| 72 | Laser zip | 150 | 23.59% | ≤32% | 32.58% | 67.42% | 1957 µs |
| 59 | Talk box | 140 | 30.94% | ≤32% | 32.48% | 67.52% | 1960 µs |
| 49 | Skank | 138 | 21.19% | ≤33% | 32.42% | 67.58% | 1962 µs |
| 15 | Switchback | 148 | 25.00% | ≤32% | 32.38% | 67.62% | 1963 µs |
| 34 | Big crash | 108 | 24.98% | ≤31% | 31.80% | 68.20% | 1980 µs |
| 38 | Two palms | 133 | 19.80% | ≤32% | 31.38% | 68.62% | 1992 µs |
| 61 | Donk | 147 | 23.74% | ≤31% | 31.27% | 68.73% | 1995 µs |
| 53 | Rubber lip | 142 | 26.77% | ≤29% | 30.09% | 69.91% | 2029 µs |
| 33 | China bite | 146 | 24.86% | ≤29% | 29.55% | 70.45% | 2045 µs |
| 11 | Arc flash | 148 | 22.98% | ≤29% | 29.47% | 70.53% | 2047 µs |
| 54 | Two knocks | 140 | 27.40% | ≤29% | 29.09% | 70.91% | 2058 µs |
| 10 | Talkback | 190 | 23.48% | ≤29% | 29.04% | 70.96% | 2060 µs |
| 25 | Rust veil | 132 | 21.53% | ≤28% | 28.57% | 71.43% | 2073 µs |
| 78 | Bit rot | 145 | 24.93% | ≤28% | 28.55% | 71.45% | 2074 µs |
| 29 | Bow tap | 140 | 23.28% | ≤28% | 28.39% | 71.61% | 2078 µs |
| 37 | Carbon rim | 174 | 19.16% | ≤28% | 28.36% | 71.64% | 2079 µs |
| 55 | Triplet wob | 140 | 25.50% | ≤27% | 28.31% | 71.69% | 2081 µs |
| 56 | Jaw drop | 145 | 26.76% | ≤28% | 28.31% | 71.69% | 2081 µs |
| 41 | Log drum | 115 | 18.72% | ≤28% | 28.18% | 71.82% | 2085 µs |
| 36 | Half time | 140 | 21.30% | ≤28% | 28.08% | 71.92% | 2088 µs |
| 66 | Scrambler | 146 | 25.61% | ≤28% | 27.81% | 72.19% | 2095 µs |
| 21 | Tin teeth | 150 | 18.23% | ≤27% | 27.42% | 72.58% | 2107 µs |
| 50 | Low current | 132 | 25.46% | ≤27% | 26.88% | 73.12% | 2122 µs |
| 32 | Fishscale | 155 | 16.94% | ≤26% | 26.46% | 73.54% | 2134 µs |
| 12 | Brown tail | 200 | 20.79% | ≤27% | 26.34% | 73.66% | 2138 µs |
| 60 | Square jab | 140 | 21.19% | ≤25% | 25.76% | 74.24% | 2155 µs |
| 35 | Backsplash | 120 | 19.59% | ≤26% | 25.65% | 74.35% | 2158 µs |
| 01 | Industrial | 172 | 22.38% | ≤25% | 25.54% | 74.46% | 2161 µs |
| 42 | Brake shoe | 156 | 21.81% | ≤25% | 25.42% | 74.58% | 2165 µs |
| 67 | Ratio dive | 140 | 20.96% | ≤25% | 24.79% | 75.21% | 2183 µs |
| 40 | Floor skin | 124 | 15.74% | ≤24% | 24.68% | 75.32% | 2186 µs |
| 68 | Twin motor | 140 | 22.79% | ≤24% | 24.04% | 75.96% | 2205 µs |
| 31 | Rail bell | 172 | 20.06% | ≤24% | 24.03% | 75.97% | 2205 µs |
| 44 | Half shell | 140 | 17.30% | ≤23% | 23.40% | 76.60% | 2223 µs |
| 00 | Frenchcore | 200 | 17.58% | ≤23% | 23.23% | 76.77% | 2228 µs |
| 03 | Steel drum | 148 | 18.47% | ≤23% | 23.10% | 76.90% | 2232 µs |
| 02 | Reverse bass | 190 | 17.26% | ≤23% | 22.03% | 77.97% | 2263 µs |
| 20 | Pinprick | 176 | 17.03% | ≤22% | 21.97% | 78.03% | 2265 µs |
| 24 | Air gap | 134 | 15.59% | ≤20% | 20.11% | 79.89% | 2319 µs |
| 52 | One wob | 140 | 18.35% | ≤19% | 19.44% | 80.56% | 2338 µs |
| 23 | Pedal shut | 142 | 13.78% | ≤19% | 19.28% | 80.72% | 2343 µs |
| 28 | Bell point | 128 | 15.12% | ≤18% | 18.49% | 81.51% | 2366 µs |
| 48 | Pressure | 140 | 17.35% | ≤18% | 18.42% | 81.58% | 2368 µs |
| 22 | Paper cut | 138 | 11.96% | ≤18% | 18.00% | 82.00% | 2380 µs |
| 26 | Seed pod | 174 | 12.79% | ≤17% | 17.07% | 82.93% | 2407 µs |

[Raw counters](factory.csv) · [Serial log](factory.log) · [Test instructions](../README.md#measure-all-factory-patches)

Panel HEX SHA-256 `7cea009fd99e602ceb80f656de74e2db5d3079bd5583b0d9f1b75c0b6446b737`
