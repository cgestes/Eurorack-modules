"""Reproduce the S7.1 vs S7.3 output study. Supply an unmodified TI OPAx197 .LIB."""

import argparse, csv, hashlib, itertools, json, math, random, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
MODEL = "fc5b020e63346e511bd808bf41c856b0150b000bcf8a41fe00eeececb1f422a5"
# R input, C input (nF), R feedback, C direct (pF), R local, C local (pF), R output
variants = {
    "S7.1": (2210, 10, 10000, 470, 0, 0, 1000),
    "C-only": (2210, 10, 10000, 4700, 0, 0, 1000),
    "series-only": (2210, 10, 1000, 0, 15000, 4700, 1000),
    "S7.3": (2210, 10, 4700, 180, 82000, 2200, 1000),
}
loads = [0.1, 1, 10, 22, 47, 100]


def deck(parts, cl, rl, signal, temp=27, plus=15, minus=-11.5):
    ri, ci, rf, ch, rs, cs, ro = parts
    local = f"R72 neg tap {rs}\nC60 tap drv {cs}p" if cs else ""
    direct = f"C47 neg drv {ch}p" if ch else ""
    return f"""Rastouille one output. Nominal ideal DAC and stiff supplies
.include ti.lib
.temp {temp}
VCC pp 0 {plus}
VEE nn 0 {minus}
Vdac dac 0 {signal}
R44 dac pos {ri}
C46 pos 0 {ci}n
XU11A pos neg pp nn drv OPAx197
R45 jack neg {rf}
{direct}
{local}
R46 drv jack {ro}
Rload jack 0 {rl}
Cload jack 0 {cl}n
"""


def run(text):
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        (d / "ti.lib").write_bytes(lib)
        (d / ".spiceinit").write_text("set ngbehavior=ps\n")
        (d / "run.cir").write_text(text)
        r = subprocess.run(
            ["ngspice", "-b", "run.cir"],
            cwd=d,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=45,
            check=True,
        )
        if (
            re.search(r"error:|analysis failed|aborted|timestep too small", r.stdout, re.I)
            or "Compatibility modes selected: ps" not in r.stdout
        ):
            raise RuntimeError(
                text[:350]
                + " "
                + str(
                    [
                        l
                        for l in r.stdout.splitlines()
                        if re.search("error:|failed|aborted|timestep too small|Compatibility", l, re.I)
                    ]
                )
            )
        if "stepping failed" in r.stdout.lower():
            print(
                "Convergence fallback",
                text.split("Vdac")[1].splitlines()[0],
                text.split("Cload")[1].splitlines()[0],
                flush=True,
            )
        points = [tuple(map(float, l.split())) for l in (d / "wave.dat").read_text().splitlines()]
        assert all(len(p) == 3 and all(map(math.isfinite, p)) for p in points)
        return points, r.stdout


control = """.control
ac dec 140 10 100Meg
meas ac g1 find vdb(jack) at=1024
meas ac g4 find vdb(jack) at=4000
meas ac g32 find vdb(jack) at=32000
meas ac peak max vdb(jack)
let raw=db(v(jack)/v(pos))
meas ac high max raw from=200k to=100Meg
set wr_singlescale
tran 0.25u 1.65m
wrdata wave.dat v(jack) v(drv)
quit
.endc
.end
"""


def time_metrics(points, lo, hi):
    span = hi - lo

    def edge(t, v, sign):
        seg = [(1e6 * tm - t, sign * (x - v) / span) for tm, x, y in points if t <= tm * 1e6 < t + 799.95]
        last = max(i for i, (_, a) in enumerate(seg) if abs(a) > 0.01)
        settling = seg[last + 1][0] if last + 1 < len(seg) else None
        return max(0, 100 * max(v for x, v in seg)), settling

    over, up = edge(50, hi, 1)
    under, down = edge(850.1, lo, -1)
    return dict(
        up_pct=over,
        down_pct=under,
        up_1pct_us=up,
        down_1pct_us=down,
        driver_max_V=max(q[2] for q in points),
        driver_min_V=min(q[2] for q in points),
    )


def test(case, fine=False):
    name, cl, rl, lo, hi, parts, temp, plus, minus = case
    text = deck(
        parts, cl, rl, f"dc {lo} ac 1 pulse({lo} {hi} 50u 100n 100n 800u 2m)", temp, plus, minus
    ) + (control.replace("tran 0.25u", "tran 0.125u") if fine else control)
    points, s = run(text)
    assert points[-1][0] > 0.001649
    ac = {
        k: float(re.search(r"^" + k + r"\s*=\s*(\S+)", s, re.M)[1])
        for k in ("g1", "g4", "g32", "peak", "high")
    }
    result = dict(
        design=name,
        load_nF=cl,
        ohms=rl,
        lo=lo,
        hi=hi,
        temp=temp,
        plus=plus,
        minus=minus,
        **dict(zip(("R44", "C46_nF", "R45", "C47_pF", "R72", "C60_pF", "R46"), parts)),
        **ac,
        **time_metrics(points, lo, hi),
    )
    if not fine and name in ("S7.1", "S7.3") and rl == 50000 and temp == 27:
        if cl == 47 and lo == 0 and hi == 1:
            (dest / (name + "-OUT1.cir")).write_text(text)
        key = f"{name}_{lo}_{hi}_{cl}"
        wave[key] = [
            [round(1e6 * t - 50, 3), round(jack, 6), round(drv, 5)]
            for t, jack, drv in points[::4]
            if 40 <= t * 1e6 < 850
        ]
    return result


def tone(case):
    # 32 or 8 samples/cycle, 32 kHz output, 0 to 10 V or -5 to +5 V stepped sine.
    name, cl, offset, khz = case
    stim = []
    for j in range(32 * 5 + 1):
        v = offset + 5 * math.sin(2 * math.pi * j * khz / 32)
        base = offset - 5
        code = min(65535, max(0, round((v - base) * 65536 / 10)))
        new = base + code * 10 / 65536
        stim.append(f"+ {j * 31.25}u {new} {j * 31.25 + 31.15}u {new}")
    text = (
        deck(variants[name], cl, 50000, "PWL(\n" + "\n".join(stim) + " )")
        + """.control
set wr_singlescale
tran 0.4u 5m
linearize v(jack) v(drv)
wrdata wave.dat v(jack) v(drv)
quit
.endc
.end
"""
    )
    data, _ = run(text)
    cycle = [v for t, v, y in data if 0.004 <= t < 0.005]
    assert len(cycle) == 2500, len(cycle)

    def amp(n):
        def mix(fn):
            return 2 * sum(v * fn(n * 2 * math.pi * i / 2500) for i, v in enumerate(cycle)) / 2500

        return math.hypot(mix(math.cos), mix(math.sin))

    a = amp(khz)
    return dict(
        design=name,
        load_nF=cl,
        offset=offset,
        kHz=khz,
        fundamental_Vpk=a,
        gain_dB=20 * math.log10(a / 5),
        image_lo_dBc=20 * math.log10(amp(32 - khz) / a),
        image_hi_dBc=20 * math.log10(amp(32 + khz) / a),
        H2_H3_pct=100 * math.hypot(amp(2 * khz), amp(3 * khz)) / a,
    )


def save(file, rows):
    with (dest / file).open("w", newline="") as f:
        csvout = csv.DictWriter(f, fieldnames=rows[0].keys())
        csvout.writeheader()
        for row in rows:
            csvout.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def network(parts, cl, rl, freq):
    # Ideal amplifier screening only. U11A inverting node follows the input at audio frequencies.
    ri, ci, rf, ch, rs, cs, ro = parts
    s = 2j * math.pi * freq
    local = s * ch * 1e-12 + s * cs * 1e-12 / (1 + s * cs * 1e-12 * rs)
    ratio = 1 + ro / rl + s * ro * cl * 1e-9
    return (1 + rf * local) / (1 + rf * local * ratio) / (1 + s * ci * 1e-9 * ri)


def montecarlo():
    rng = random.Random(721)
    freqs = [10 ** (1 + i / 36) for i in range(163)]
    out = []
    for name in ("S7.1", "S7.3"):
        for cl in (1, 10, 47, 100):
            peaks = []
            at1 = []
            for _ in range(1024):
                parts = [
                    v * rng.uniform(1 - d, 1 + d)
                    for v, d in zip(variants[name], (0.001, 0.05, 0.01, 0.05, 0.01, 0.05, 0.01))
                ]
                peaks.append(20 * math.log10(max(abs(network(parts, cl, 50000, f)) for f in freqs)))
                at1.append(20 * math.log10(abs(network(parts, cl, 50000, 1024))))
            out.append(
                dict(
                    design=name,
                    load_nF=cl,
                    draws=len(peaks),
                    gain_1k_min=min(at1),
                    gain_1k_max=max(at1),
                    peak_med=median(peaks),
                    peak_max=max(peaks),
                )
            )
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    arg = argparse.ArgumentParser()
    arg.add_argument("library", type=Path)
    arg.add_argument("--out", type=Path, default=ROOT / "review" / "simulation")
    opts = arg.parse_args()
    dest = opts.out
    dest.mkdir(exist_ok=True, parents=True)
    lib = opts.library.read_bytes()
    if hashlib.sha256(lib).hexdigest() != MODEL:
        raise SystemExit("Expected TI SBOMA34D, OPAx197.LIB version 1.3, original CRLF")
    wave = {}
    cases = [(n, c, 50000, 0, 1, p, 27, 15, -11.5) for n, p in variants.items() for c in loads]
    for n in ("S7.1", "S7.3"):
        for c in loads:
            for a, b in [(0, 10), (-5, 5)]:
                cases.append((n, c, 50000, a, b, variants[n], 27, 15, -11.5))
            for z in [10000, 100000, 1000000000]:
                cases.append((n, c, z, 0, 1, variants[n], 27, 15, -11.5))
    # Additional deterministic stress checks with independent R, C, supply and temperature choices.
    rng = random.Random(197)
    for i in range(48):
        p = [
            v * (1 + d * rng.choice([-1, 1]))
            for v, d in zip(variants["S7.3"], (0.001, 0.05, 0.01, 0.05, 0.01, 0.05, 0.01))
        ]
        cases.append(
            (
                "corner" + str(i),
                [1, 10, 47, 100][i % 4],
                rng.choice([50000, 100000, 1e9]),
                0,
                1 if i % 8 < 4 else 10,
                p,
                rng.choice([0, 60]),
                rng.choice([14.25, 15.75]),
                rng.choice([-10.2, -12.9]),
            )
        )
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(test, cases))
        save("steps.csv", rows)
        print(len(rows), "SPICE step & frequency sweeps", flush=True)
        tones = list(
            pool.map(tone, itertools.product(["S7.1", "S7.3"], [1, 10, 47, 100], [0, 5], [1, 4]))
        )
        save("tones.csv", tones)
    repeat = []
    for case, base in zip(cases, rows):
        if case[0] == "S7.3" and case[1] in (47, 100) and case[2] == 50000:
            fine = test(case, True)
            delta = max(abs(base[k] - fine[k]) for k in ("up_pct", "down_pct"))
            delay = max(abs(base[k] - fine[k]) for k in ("up_1pct_us", "down_1pct_us"))
            repeat.append(
                dict(
                    load_nF=case[1],
                    lo=case[3],
                    hi=case[4],
                    max_delta_percentage_points=delta,
                    max_delta_us=delay,
                )
            )
            assert delta < 0.1 and delay < 1.5, repeat[-1]
    assert len(repeat) == 6
    save("repeat.csv", repeat)
    mc = montecarlo()
    save("tolerances.csv", mc)
    (dest / "traces.json").write_text(json.dumps(wave, sort_keys=True, separators=(",", ":")))
    for r in rows:
        if r["design"] == "S7.3" and r["ohms"] == 50000 and r["hi"] == 1:
            assert max(r["up_pct"], r["down_pct"]) < 5 and r["peak"] < 0.5 and abs(r["g1"]) < 0.3, r
        if r["design"] == "S7.3" and r["ohms"] == 50000 and r["load_nF"] <= 10:
            assert (
                max(r["up_pct"], r["down_pct"]) < 1 and r["up_1pct_us"] < 200 and r["down_1pct_us"] < 200
            ), r
        if r["design"] == "S7.3" or r["design"].startswith("corner"):
            assert max(r["up_pct"], r["down_pct"]) < (5 if r["design"] == "S7.3" else 6), r
            assert (
                r["up_1pct_us"] and r["down_1pct_us"] and max(r["up_1pct_us"], r["down_1pct_us"]) < 320
            ), r
            assert r["high"] < 3 and r["peak"] < 0.25, r
    assert len(wave) == 36 and len(rows) == 132 and len(tones) == 32
    assert all(r["peak_max"] < 0.25 for r in mc if r["design"] == "S7.3")
    assert all(abs(r["gain_dB"]) < 0.25 for r in tones if r["design"] == "S7.3" and r["kHz"] == 1)
    print(len(tones), "sampled sine tests,", sum(m["draws"] for m in mc), "ideal linear tolerance draws")
