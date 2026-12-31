"""Render the standalone BAMBAM Travel player and stereo listening reel."""

import argparse
import base64
import io
import json
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np

HERE = Path(__file__).resolve().parent
PAGES = HERE.parents[2] / "prototypes"
PUBLISHED = PAGES.parents[1] / "rack/prototypes/percussion"
RATE = 48000


def pcm(x):
    return np.rint(x * 32767).astype("<i2").tobytes()


def encode(x):
    return base64.b64encode(pcm(x)).decode()


def wav(samples):
    output = io.BytesIO()
    with wave.open(output, "wb") as stream:
        stream.setparams((2, 2, RATE, 0, "NONE", "NONE"))
        stream.writeframes(pcm(samples))
    return output.getvalue()


def rms(x):
    return np.sqrt(np.mean(x * x))


def smooth(x):
    v = np.clip(x, 0, 1)
    return v * v * (3 - 2 * v)


def shape(mode, hit, t, gap):
    """Fold pan, Grind pan and wet width. Negative pan goes left."""
    def blend(a, b):
        return smooth((t - a) / (b - a))

    zero = np.zeros_like(t)
    flip = (-1) ** hit
    tail = 1 - blend(.84, .95)
    attack = blend(.08, .17)
    if mode == 0:  # Kickback
        pan = flip * attack * (-.77 + 1.73 * blend(gap - .14, gap + .05)) * tail
        return pan, pan, .12 + .55 * (1 - np.abs(pan))
    if mode == 1:  # Alternate
        pan = flip * attack * tail * (-.94)
        return pan, pan, .18 + zero
    if mode == 2:  # Bloom
        return zero, zero, 1.55 * blend(max(gap - .13, .12), gap + .21) * (1 - blend(.80, .96))
    if mode == 3:  # Pull in
        return zero, zero, 1.5 * (1 - blend(.15, gap + .025))
    if mode == 4:  # Scissors
        pan = flip * (.96 - 1.92 * blend(gap - .10, gap + .22)) * attack * tail
        return -pan, pan, .12 + zero
    if hit == 3:  # Fourth hit
        pan = attack * tail * (-.97 + 1.94 * blend(.34, .79))
        return pan, pan, .12 + zero
    return zero, zero, zero + .39


def render(preset, folder, kernel, reel):
    number, n = preset["i"], preset["n"]
    parts = np.fromfile(folder / f"{number}.raw", dtype="<f4").reshape(7, n).astype(float)
    mid, side, fold, grind, dry, fold_side, grind_side = parts

    def highpass(x):
        return np.convolve(x, kernel, mode="same")

    # Recover the player's final trim and check that all original Side taps sum.
    base = highpass(dry + fold_side + grind_side)
    trim = side.dot(base) / base.dot(base)
    assert np.max(np.abs(base * trim - side)) < 1e-6
    dry_side = highpass(dry) * trim
    gap = (preset["gap"] or 42) * .01  # Tenailles has no B offbeat.
    frames = np.arange(n)
    half = len(kernel) // 2
    gate = smooth((frames - half) / 240) * smooth((n - 1 - half - frames) / 240)
    centre = np.tile(mid, 4)
    bass = np.fft.rfftfreq(len(centre), 1 / RATE) <= 240
    if number == 167:
        reel.extend([np.column_stack((mid + side, mid - side))] * 4)

    moves = []
    for mode in range(6):
        packets, graphs = [], []
        for hit in range(4):
            pf, pg, width = shape(mode, hit, frames / n, gap)
            # Pan the aligned return centres before band-limiting the moving Side.
            wet = width * (fold_side + grind_side) - (pf * fold + pg * grind) * gate
            packets.append(highpass(dry * trim + wet))
            graphs.append([a[::max(1, n // 70)].round(3).tolist() for a in (pf, pg, width)])

        # One gain for all four hits keeps the motion intact and preserves dry width.
        diff = np.array(packets) - dry_side
        headroom = (.97 - np.abs(mid) - np.abs(dry_side)) / np.maximum(np.abs(diff), 1e-9)
        scale = min(1., np.min(headroom), .86 * rms(mid) / rms(diff))
        assert scale > 0
        flat = (dry_side + diff * scale).flatten()
        assert np.max(abs(centre) + abs(flat)) < .981 and rms(flat) < rms(mid)
        decoded = np.frombuffer(pcm(flat), dtype="<i2") / 32767.
        leakage = rms(np.fft.irfft(np.fft.rfft(decoded) * bass)) / rms(centre)
        assert 20 * np.log10(leakage) < -98, (number, mode, leakage)
        moves.append(dict(buf=encode(flat), curves=graphs))
        if number == 167:
            reel.extend([np.column_stack((centre + flat, centre - flat))] * 2)
    preset.update(m=encode(mid), s=encode(side), moves=moves)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the player and WAV copies")
    args = parser.parse_args()
    reel = []
    with tempfile.TemporaryDirectory() as work:
        presets = json.loads(subprocess.check_output(["node", HERE / "stems.cjs"], cwd=work))
        kernel = np.fromfile(Path(work) / "kernel", dtype="<f8")
        for preset in presets:
            render(preset, Path(work), kernel, reel)

    player = (HERE / "player.html").read_text()
    playback = (PAGES.parent / "shared/bambam/playback.js").read_text()
    player = player.replace("/* AUDIO SESSION */", playback)
    player = player.replace("__DATA__", json.dumps(presets, separators=(",", ":")))
    audio = wav(np.concatenate(reel) * .8)
    files = {PAGES / "bambam-travel.html": player.encode(),
             PAGES / "media/bambam-travel.wav": audio,
             PUBLISHED / "media/bambam-travel.wav": audio}
    for path, data in files.items():
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        elif path.read_bytes() != data:
            raise SystemExit(f"Run build.py --write to refresh {path.name}")
    print("BAMBAM Travel · 3 presets × 6 movements and Foudre listening reel")


if __name__ == "__main__":
    main()
