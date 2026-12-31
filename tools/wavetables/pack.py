"""Pack the selected Tabasseur cycles as positive-frequency Fourier coefficients."""

import argparse
import base64
import json
from pathlib import Path
import numpy as np
import soundfile as sf

BUILTINS = ["Tanh Body", "Climbing Band", "Chirp Fold", "CZ Resonance", "Drawbars", "Sine Burst", "Saw Teeth"]
WAVS = {"Body Band Sparse": "Body Band", "Kick Steps Free": "Cycle Design",
        "Riddim Growl": "Growl", "Square Phrase": "Square Steps",
        "Flange Squeeze": "Flange", "Talk Formants": "Talk",
        "Flange Chain Damped": "Flange", "Riddim Growl II": "Growl"}
CYCLE = 2048
LIMIT = 256


def encode(samples):
    # Keep both ends. Interpolate short banks, sample the actual cycles of long
    # banks so phase differences between distant steps don't cancel the attack.
    x = samples.astype(float).reshape(-1, CYCLE)
    pos = np.linspace(0, len(x)-1, 65)
    if len(x) < 65:
        frac = (pos % 1)[:, None]
        x = x[pos.astype(int)]*(1-frac) + x[np.ceil(pos).astype(int)]*frac
    else:
        x = x[pos.round().astype(int)]
    spectrum = np.fft.rfft(x, axis=1)[:, :LIMIT+1]/CYCLE
    spectrum[:, 0] = 0
    cycles = np.fft.irfft(spectrum, n=CYCLE, axis=1)*CYCLE
    # One common gain preserves the scan envelope. Limit only the loudest
    # frames. The players apply their own 0.39 / 0.43 RMS targets at decode.
    peaks = np.abs(cycles).max(axis=1)
    rms = np.sqrt(np.mean(cycles**2, axis=1))
    gain = min(.43/np.percentile(rms, 85), 1.7/max(peaks))
    spectrum *= np.minimum(gain, .995/np.maximum(peaks, 1e-12))[:, None]
    pairs = np.stack((spectrum.real, spectrum.imag), axis=2)
    quantized = np.rint(pairs*32768)
    assert np.abs(quantized).max() < 32768
    data = bytearray()
    for row in quantized.astype('<i2'):
        last = np.max(np.flatnonzero(row.any(axis=1)), initial=0)
        data.extend(int(last).to_bytes(2, 'little'))
        data.extend(row[1:last+1].tobytes())
    return base64.b64encode(data).decode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("builtins", type=Path)
    parser.add_argument("tables", type=Path)
    args = parser.parse_args()
    packed = {}
    for name in BUILTINS:
        x = np.fromfile(args.builtins / (name+'.f32'), '<f4')
        assert x.size == 65*CYCLE
        packed[name] = encode(x)
    for name, folder in WAVS.items():
        x, _ = sf.read(args.tables / folder / (name+'.wav'))
        assert x.ndim == 1
        packed[name] = encode(x)
    Path(__file__).with_name('spectra.json').write_text(json.dumps(packed, indent=1)+'\n')


if __name__ == '__main__':
    main()
