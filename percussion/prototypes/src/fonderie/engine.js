// Fonderie sound engine. Renders one 16-step loop of two sounds to stereo, at 4x the output rate.
// Plain function with no outside references: the page runs it in a worker, or directly if workers are refused.
function engine() {
  const FS = 48000, OS = 4, F = FS * OS, TAU = 2 * Math.PI, dB = x => 10 ** (x / 20);
  const PRE = 0.08 * FS * OS;                    // run-in taken from the end of the loop, so the seam is silent

  // What a sound is made of before its knobs. s = SHAPE, 0 to 1. hold = share of DECAY held flat.
  const MODELS = {
    frenchcore: { glide: .042, hold: .85, click: .5, boost: 12, q: 1, tone: 7000, mix: s => ({ saw: s }) },
    zaag: { glide: .07, hold: .31, click: .4, boost: 15, q: 1.2, tone: 6500, mix: s => ({ saw: s }) },
    kick: { glide: .018, hold: 0, click: .5, boost: 5, q: .7, tone: 7000, mix: s => ({ saw: s }) },
    industrial: { glide: .03, hold: 0, boost: 12, q: 2, tone: 7500, fmt: .09, ratio: 2.76, nd: .05, nhp: 1500, mix: s => ({ fm: 8 * s, noise: .35 }) },
    dnb: { glide: .011, hold: 0, click: .9, boost: 7, q: .8, tone: 12000, nd: .008, nhp: 3000, mix: s => ({ saw: s, noise: .15 }) },
    techno: { glide: .024, hold: 0, click: .3, boost: 7, q: .7, tone: 3500, mix: s => ({ saw: s }) },
    tom: { glide: .05, hold: 0, boost: 4, q: .8, tone: 8000, fmt: .05, ratio: 1.59, nd: .03, nhp: 1500, mix: s => ({ fm: 2 * s, noise: .08 }) },
    snare: { glide: .012, hold: 0, click: .4, boost: 6, q: .8, tone: 14000, fmt: .05, ratio: 1.78, nhp: 1500, mix: s => ({ fm: .8, noise: 1.8 * s, body: 1.6 * (1 - s) }) },
    hat: { glide: .03, hold: 0, boost: 6, q: .8, tone: 18000, nhp: 7000, mix: s => ({ body: 0, metal: 1.9 * (1 - s), noise: 1.6 * s }) },
  };
  const METAL = [205.3, 304.4, 369.6, 522.7, 540, 800];

  function biquad(x, b0, b1, b2, a1, a2) {
    const y = new Float32Array(x.length); let p = 0, q = 0;
    for (let i = 0; i < x.length; i++) { const v = x[i], o = b0 * v + p; p = b1 * v - a1 * o + q; q = b2 * v - a2 * o; y[i] = o; }
    return y;
  }
  function pass(x, hz, q, high, fs) {
    const w = TAU * hz / fs, c = Math.cos(w), a = Math.sin(w) / (2 * q), d = 1 + a, m = high ? 1 + c : 1 - c;
    return biquad(x, m / 2 / d, (high ? -m : m) / d, m / 2 / d, -2 * c / d, (1 - a) / d);
  }
  const four = (x, hz, high, fs) => pass(pass(x, hz, .5411961, high, fs), hz, 1.306563, high, fs);   // 4th-order Butterworth
  function allpass(x) {                            // the four corners of the software WIDEN
    const y = Float32Array.from(x);
    for (const hz of [250, 700, 2000, 5600]) {
      const t = Math.tan(Math.PI * hz / F), c = (t - 1) / (t + 1); let p = 0, q = 0;
      for (let i = 0; i < y.length; i++) { const v = y[i]; q = c * v + p - c * q; p = v; y[i] = q; }
    }
    return y;
  }

  // One hit: centre and detune difference of two copies, both restarted by the trigger.
  function hit(s, n, reanimate) {
    const m = MODELS[s.model], k = m.mix(s.shape / 100), D = s.decay / 1000, hold = m.hold * D, tau = (1 - m.hold) * D / 3;
    const out = [], env = new Float32Array(n), f0 = s.tune, swp = s.sweep / 12, saw = k.saw || 0, body = k.body ?? 1;
    for (let i = 0; i < n; i++) { const t = i / F; env[i] = t < hold ? 1 : Math.exp(-(t - hold) / tau); }
    let nz = null;
    if (k.noise) {
      nz = new Float32Array(n); let r = 7, v = 0;
      for (let i = 0; i < n; i++) {
        if (i % OS === 0) { v = 0; for (let j = 0; j < 4; j++) { r = (Math.imul(r, 1664525) + 1013904223) >>> 0; v += r / 4294967296 - .5; } v *= .87; }
        nz[i] = v;
      }
      nz = pass(nz, m.nhp, .7071, true, F);
      const nd = m.nd || tau * (s.model === 'snare' ? 1.2 : 1);
      for (let i = 0; i < n; i++) nz[i] *= k.noise * Math.exp(-i / F / nd);
    }
    for (const sign of s.detune ? [-.5, .5] : [0]) {
      const r = 2 ** (sign * s.detune / 1200), o = new Float32Array(n); let ph = 0;
      if (body) for (let i = 0; i < n; i++) {
        const t = i / F; ph += r * f0 * 2 ** (swp * Math.exp(-t / m.glide)) / F;
        const fm = k.fm ? k.fm * Math.exp(-t / m.fmt) * Math.sin(TAU * ph * m.ratio) : 0;
        o[i] = body * env[i] * ((1 - saw) * Math.sin(TAU * ph + fm) + saw * (2 * (ph % 1) - 1));
      }
      if (k.metal) {
        let z = new Float32Array(n); const g = r * f0 / 400;
        for (let i = 0; i < n; i++) { let v = 0; for (const q of METAL) v += (q * g * i / F) % 1 < .5 ? 1 : -1; z[i] = v / 6; }
        z = pass(z, 6000, .7071, true, F);
        for (let i = 0; i < n; i++) o[i] += k.metal * z[i] * env[i];
      }
      for (let i = 0; i < n; i++) o[i] += (nz ? nz[i] : 0) + (m.click ? m.click * Math.exp(-i / F / .0012) : 0);
      out.push(o);
    }
    let c = out[0], d = new Float32Array(n), top = 1e-9;
    if (out[1]) { c = new Float32Array(n); for (let i = 0; i < n; i++) { c[i] = (out[0][i] + out[1][i]) / 2; d[i] = (out[0][i] - out[1][i]) / 2; } }
    for (let i = 0; i < n; i++) top = Math.max(top, Math.abs(c[i]));
    for (let i = 0; i < n; i++) { c[i] /= top; d[i] /= top; }
    if (reanimate && s.fold > 0) core(c, s, env, m, swp, D);
    for (let i = 0; i < Math.min(n, 60); i++) { c[i] *= i / 60; d[i] *= i / 60; }
    return [c, d];
  }

  // Reanimator: each threshold crossed flips the direction of a ramp; the ramp is the output.
  function core(c, s, env, m, swp, D) {
    const f = s.fold / 100, wet = Math.min(1, f / .08), n = c.length, len = Math.min(n, D * F); let y = 0;
    for (let i = 0; i < n; i++) {
      const u = Math.min(1, i / len), mv = (2 * u - 1) * s.motion / 100, x = c[i], a = Math.abs(x) * (.9 + 3.1 * f * (1 - u));
      const over = (a > .35 * (1 + .25 * mv)) + (a > 1.3 * (1 - .18 * mv)) + (a > 2.2 * (1 + .15 * mv)) + (a > 3.1 * (1 - .12 * mv));
      const aim = over ? Math.sign(x) * (over % 2 ? 1 : -1) : x;
      const step = 2 * s.slope * s.tune * 2 ** (swp * Math.exp(-i / F / m.glide)) / F, gap = aim - y;
      y += gap > step ? step : gap < -step ? -step : gap;
      c[i] = x + wet * (y * env[i] - x);
    }
  }

  // Boost a band, clip, take the band back out, clip again above 12 dB of HEAT, soften the top.
  function drive(x, d, push) {
    const n = x.length, y = new Float32Array(n), g = dB(d.heat + push), k = dB(d.boost * Math.min(1, d.heat / 6)) - 1, c = 1 - dB(d.cut);
    const w = TAU * d.bite / F, a = Math.sin(w) / (2 * d.q), e = 1 + a, B = a / e, A1 = -2 * Math.cos(w) / e, A2 = (1 - a) / e;
    const two = Math.max(0, Math.min(1, (d.heat - 12) / 6)), g2 = dB(d.heat - 10), fold = d.fold;
    const v = TAU * d.tone / F, cv = Math.cos(v), al = Math.sin(v) / 1.41421356, L = 1 + al, b = (1 - cv) / 2 / L, a1 = -2 * cv / L, a2 = (1 - al) / L;
    let p1 = 0, p2 = 0, q1 = 0, q2 = 0, l1 = 0, l2 = 0;
    for (let i = 0; i < n; i++) {
      let u = x[i], o = B * u + p1; p1 = -A1 * o + p2; p2 = -B * u - A2 * o;
      u = g * (u + k * o);
      let z = fold < 1 ? (1 - fold) * Math.tanh(u) : 0;
      if (fold > 0) z += fold * Math.sin(Math.PI / 2 * Math.max(-6, Math.min(6, u)));
      o = B * z + q1; q1 = -A1 * o + q2; q2 = -B * z - A2 * o; z -= c * o;
      if (two > 0) z += two * (Math.tanh(g2 * z) - z);
      o = b * z + l1; l1 = 2 * b * z - a1 * o + l2; l2 = b * z - a2 * o; y[i] = o;
    }
    return y;
  }

  const TAPS = 64, H = new Float32Array(TAPS); { let t = 0;
    for (let i = 0; i < TAPS; i++) { const u = i - (TAPS - 1) / 2, a = Math.PI * u * 2 * 21500 / F; H[i] = Math.sin(a) / a * (.42 - .5 * Math.cos(TAU * i / (TAPS - 1)) + .08 * Math.cos(2 * TAU * i / (TAPS - 1))); t += H[i]; }
    for (let i = 0; i < TAPS; i++) H[i] /= t; }
  function down(x) {
    const n = x.length / OS | 0, y = new Float32Array(n);
    for (let i = 0; i < n; i++) { let v = 0, e = i * OS; const m = Math.min(TAPS, e + 1); for (let j = 0; j < m; j++) v += H[j] * x[e - j]; y[i] = v; }
    return y;
  }

  // One sound across the loop. A new hit, or the other sound when CHOKE is on, cuts the one ringing.
  function lane(s, own, other, choke, N, reanimate) {
    const c = new Float32Array(N + PRE), d = new Float32Array(N + PRE), at = i => Math.round(i * N / 16), m = MODELS[s.model], D = s.decay / 1000;
    const ring = Math.ceil((m.hold * D + (1 - m.hold) * D / 3 * 7) * F), hits = [];
    for (let i = 0; i < 16; i++) if (own[i]) { let j = 1; while (j < 16 && !own[(i + j) % 16] && !(choke && other[(i + j) % 16])) j++; hits.push([i, Math.min(ring, at(i + j) - at(i))]); }
    if (!hits.length) return [c, d];
    const [hc, hd] = hit(s, Math.max(...hits.map(h => h[1])), reanimate), cut = 288;
    for (const [i, len] of hits) for (let j = 0, o = at(i), g = own[i] > 1 ? 1 : .6; j < len; j++) {
      const k = (o + j) % N, e = len - j < cut ? (len - j) / cut : 1; c[PRE + k] += g * e * hc[j]; d[PRE + k] += g * e * hd[j];
    }
    for (const v of [c, d]) v.copyWithin(0, N, N + PRE);
    return [c, d];
  }

  const cache = new Map();
  function memo(key, fn) {
    if (cache.has(key)) { const v = cache.get(key); cache.delete(key); cache.set(key, v); return v; }
    const v = fn(); cache.set(key, v); if (cache.size > 16) cache.delete(cache.keys().next().value); return v;
  }
  const peak = x => { let m = 1e-6; for (const v of x) { const a = v < 0 ? -v : v; if (a > m) m = a; } return m; };
  const power = (x, from = 0) => { let t = 0; for (let i = from; i < x.length; i++) t += x[i] * x[i]; return t / (x.length - from) + 1e-14; };

  // Both wideners on one centre signal. Returns WIDEN's side, and WIDTH's side, before the last high-pass.
  function sides(c, d, dr, widen, width, before, detuned, key) {
    const W = (before ? widen > 0 || detuned : true) && memo('W' + key + (before ? widen : ''), () => {
      const s = allpass(four(c, 150, true, F)), e = four(d, 150, true, F), a = before ? widen : 1;
      for (let i = 0; i < s.length; i++) s[i] = a * s[i] + e[i];
      return down(drive(s, dr, 0));
    });
    const G = width > 0 && memo('G' + key + width, () => {
      const m = drive(c, dr, 0), p = drive(c, dr, 18 * width), k = Math.min(1, Math.sqrt(power(m) / power(p)));
      for (let i = 0; i < m.length; i++) m[i] = width * (k * p[i] - m[i]);
      return down(m);
    });
    return [W, G];
  }

  function render(st) {
    const N = Math.round(st.seconds * FS) * OS, pre = PRE / OS, n = N / OS, S = new Float32Array(n + pre), M = new Float32Array(n + pre);
    const before = st.order === 'before', widen = st.widen / 100, width = st.width / 100, bal = st.sides / 100;
    const seat = [Math.min(1, 1 - bal), Math.min(1, 1 + bal)], used = [], add = (x, g) => { if (x) for (let i = 0; i < S.length; i++) S[i] += g * x[i]; };
    [st.a, st.b].forEach((s, i) => {
      const own = i ? st.pb : st.pa, other = i ? st.pa : st.pb, m = MODELS[s.model];
      if (!own.some(Boolean) || !s.level) return;
      const { bite, heat, cut, level, ...src } = s; if (i) delete src.fold;
      const key = JSON.stringify([i, src, own, st.choke ? other : 0, N]), [c, d] = memo('L' + key, () => lane(s, own, other, st.choke, N, !i));
      const dr = { bite, heat, cut, boost: m.boost, q: m.q, tone: m.tone, fold: i ? s.fold / 100 : 0 }, dk = key + JSON.stringify(dr);
      const centre = memo('M' + dk, () => { const y = down(drive(c, dr, 0)); return [y, 1 / peak(y)]; }), g = centre[1] * level / 100;
      for (let j = 0; j < M.length; j++) M[j] += g * centre[0][j];
      used.push({ c, d, dr, dk, w: seat[i] * level / 100, detuned: s.detune > 0 });
      if (st.share === 'shared') return;
      const [W, G] = sides(c, d, dr, widen, width, before, s.detune > 0, dk);
      add(W, g * seat[i] * (before ? 1 : widen)); add(G, g * seat[i]);
    });
    if (st.share === 'shared' && used.length) {                  // both sounds through one set of side clippers, on A's settings
      const c = new Float32Array(N + PRE), d = new Float32Array(N + PRE);
      for (const u of used) for (let i = 0; i < c.length; i++) { c[i] += u.w * u.c[i]; d[i] += u.w * u.d[i]; }
      const dr = { ...used[0].dr, tone: 12000 }, key = 'S' + JSON.stringify(used.map(u => [u.dk, u.w]));
      const [W, G] = sides(c, d, dr, widen, width, before, used.some(u => u.detuned), key);
      add(W, before ? 1 : widen); add(G, 1);
    }
    const side = four(S, 150, true, FS), mono = st.listen === 'mono';
    const hiM = power(four(M, 150, true, FS), pre), loM = power(four(M, 120, false, FS), pre), hiS = power(side, pre), loS = power(four(side, 120, false, FS), pre);
    let e = 0, top = 1e-6; const L = new Float32Array(n), R = new Float32Array(n);
    for (let i = 0; i < n; i++) { const m = M[i + pre], s = mono ? 0 : side[i + pre]; L[i] = m + s; R[i] = m - s; e += m * m + s * s; top = Math.max(top, Math.abs(L[i]), Math.abs(R[i])); }
    const g = Math.min(.13 / Math.sqrt(e / n + 1e-14), .97 / top);
    for (let i = 0; i < n; i++) { L[i] *= g; R[i] *= g; }
    const ratio = (a, b) => 10 * Math.log10(a / b);
    return { L, R, wide: hiS > 1e-12 ? ratio(hiS, hiM) : null, low: loS > 1e-12 ? ratio(loS, loM) : null };
  }
  return render;
}
if (typeof module !== 'undefined') module.exports = engine;
