# Eurozic banks for Forge and BAMBAM

The two players embed the selected banks from `spectra.json`. Both run offline.
The first five Forge bank IDs and first ten BAMBAM source IDs stay in place.
Append entries in `banks.mjs` to preserve the sound of saved patches. Forge
also has matching descriptions in its bank picker and listening study.

From the repository root, rebuild with Node and FFmpeg. Use the repository
Python environment for Rackapp.

```sh
node tools/wavetables/banks.mjs
node percussion/modules/bambam/panels/widths/build.mjs
node voices/prototypes/src/forge-wavetables/build.mjs
python3 rack/tools/catalog.py
python3 rack/tools/docs.py bambam forge
```

All three Node builders accept `--check`. The two browser checks need Chrome
and Playwright.

```sh
node tools/wavetables/check.mjs
node percussion/modules/bambam/panels/widths/check-waves.cjs
node voices/prototypes/tests/forge-wavetables.cjs
node voices/prototypes/tests/forge-check.mjs
```

## Source material

The checked-in coefficients come from Eurozic POC `349a2ae5ad`. Seven banks
come from Tabasseur's built-in generators, the other eight from the project's
WAVs under `vcv/tables`. Both players include Riddim Growl, Tanh Body,
Flange Chain Damped, Riddim Growl II and Saw Teeth.
The table names and folders are in `pack.py`. This is a browser asset.
The embedded firmware reads its own data.

Only for a source refresh, set `POC` to a built checkout of Eurozic POC with
its WAVs materialized. Use its matching C++20 compiler and a Python environment
with NumPy and SoundFile. From this repository's root on macOS, run

```sh
temp=$(mktemp -d)
c++ -std=c++20 -DTABASSEUR_BUILTIN_FRAMES=65 -DTABASSEUR_POINTS_PER_HARMONIC=16 \
    -I"$POC/src" tools/wavetables/export.cpp -o "$temp/export" -L"$POC/build" \
    -lzic_tabasseur -lzic_voice -lzic_conv_bank -lzic_choral -lzic_kick -lzic_drive \
    -lzic_fx -lzic_reverb -lzic_conv -lzic_base -lzic_motion -lzic_fft -lzic_sample_io \
    -lzic_sample -lzic_presetbank
"$temp/export" "$temp/cycles"
python3 tools/wavetables/pack.py "$temp/cycles" "$POC/vcv/tables"
```

Then rebuild as above. Each packed frame is a little-endian count followed by
that many signed 16-bit real/imaginary pairs starting at harmonic 1. The scale
is 1/32768. DC is zero. Gain follows the bank's 85th percentile RMS with a
per-frame peak cap, preserving the gaps in Talk Formants and the decay in Kick
Steps Free. The bank is stored at 65 positions. Long banks use the nearest
source frame and short ones use linear interpolation. Forge reads every
other position. BAMBAM builds a table when a sound first needs it. Forge
builds them at context initialization, outside the audio callback.

Both players interpolate across phase and frame position. As the highest
retained partial passes 0.36 of the synthesis sample rate the next lower
octave fades in, reaching full weight at 0.48. The oscillator cutoff does
not limit new frequencies from phase modulation, sync or downstream drive.
