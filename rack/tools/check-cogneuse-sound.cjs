#!/usr/bin/env node
/* Measure the voice of Cogneuse in Node, without a browser: the worklet is run by hand, block by block.

       node rack/tools/check-cogneuse-sound.cjs [folder for WAV files of the sounds]

   The exit code is 1 when a check fails. check-cogneuse.cjs drives the front and the two pages. */
const fs = require('fs'), path = require('path'), vm = require('vm');
const FS = 48000, B = 128;

let Voice, frame = 0, engine;
const sent = [];
const box = {
  console, Math, Float64Array, Float32Array, sampleRate: FS,
  get currentFrame() { return frame; }, get currentTime() { return frame / FS; },
  AudioWorkletProcessor: class { constructor() { this.port = { postMessage: m => sent.push(m), onmessage: null }; } },
  registerProcessor: (name, c) => { if (name === 'cogneuse') Voice = c; },
};
vm.createContext(box);
const rackSource = fs.readFileSync(path.join(__dirname, '../rack.js'), 'utf8');
const base = /class RackProcessor[\s\S]*?\n}\n/.exec(rackSource)[0];
global.RACK = { HP: 5.08, hw: {}, sv() {}, signal: {}, worklet: code => vm.runInContext(base + code, box), engine: (n, e) => { engine = e; } };
global.innerWidth = 1500;
require('../functional/cogneuse.js');
const IN = engine.inputs.map(j => j[0]), OUT = engine.outputs.map(j => j[0]);

/** Run the voice for some seconds. ins holds volts, or functions of the time, by jack. hits are strikes in seconds. */
function play(ctl, seconds, { ins = {}, hits = [0], accent = false } = {}) {
  sent.length = 0;
  frame = 0;
  const v = new Voice({ processorOptions: { ctl: { ...engine.defaults, ...ctl } } });
  const n = Math.ceil(seconds * FS / B), out = Object.fromEntries(OUT.map(o => [o, new Float32Array(n * B)]));
  const names = [...IN, 'split'], todo = [...hits];
  for (const j of Object.keys(ins)) v.port.onmessage({ data: { plug: j, yes: true } });
  for (let b = 0; b < n; b++, frame += B) {
    if (todo.length && todo[0] * FS < frame + B) { todo.shift(); v.port.onmessage({ data: { strike: accent ? 2 : 1 } }); }
    const input = names.map(j => {
      if (!(j in ins)) return [];
      const f = ins[j];
      return [Float32Array.from({ length: B }, (_, i) => typeof f === 'function' ? f((frame + i) / FS) : f)];
    });
    const blocks = OUT.map(() => [new Float32Array(B)]);
    v.process(input, blocks);
    OUT.forEach((o, i) => out[o].set(blocks[i][0], b * B));
  }
  out.voice = v;
  return out;
}

const results = [];
function ok(name, pass, detail = '') {
  results.push(!!pass);
  console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}  [${detail}]`);
}
const cut = (x, a, b) => x.subarray(Math.round(a * FS), Math.round(b * FS));
const rms = x => Math.sqrt(x.reduce((s, v) => s + v * v, 0) / x.length);
const peak = x => x.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
const cents = (a, b) => 1200 * Math.log2(a / b);
/** Frequency from the rising zero crossings. */
function hz(x) {
  let first = -1, last = 0, n = -1;
  for (let i = 1; i < x.length; i++) if (x[i - 1] < 0 && x[i] >= 0) { last = i - x[i] / (x[i] - x[i - 1]); if (n++ < 0) first = last; }
  return n * FS / (last - first);
}
/** Time for the peaks to fall by a factor e, between two moments. */
function tau(x, a, b) {
  const w = .01, p = peak(cut(x, a, a + w)), q = peak(cut(x, b, b + w));
  return (b - a) / Math.log(p / q);
}
/** Level at one frequency, in volts peak. */
function tone(x, f) {
  let c = 0, s = 0, total = 0;
  for (let i = 0; i < x.length; i++) { const h = .5 - .5 * Math.cos(2 * Math.PI * i / x.length), a = 2 * Math.PI * f * i / FS; c += x[i] * h * Math.cos(a); s += x[i] * h * Math.sin(a); total += h; }
  return 2 * Math.hypot(c, s) / total;
}
const dB = v => 20 * Math.log10(Math.max(v, 1e-9));
const flips = x => { let n = 0; for (let i = 1; i < x.length; i++) if (x[i - 1] < 0 !== x[i] < 0) n++; return n; };
const pulse = (...at) => t => at.some(a => t >= a && t < a + .005) ? 5 : 0;

const quiet = { fall: 0, click: 0, grit: 0, drive: 0, level2: 0, level1: 1 };

// ---------------------------------------------------------------- body
{
  const lo = play({ ...quiet, pitch: 0 }, 1).wave1, hi = play({ ...quiet, pitch: 1 }, .5).wave1;
  ok('PITCH runs from 16 Hz to 2048 Hz', Math.abs(cents(hz(lo), 16)) < 25 && Math.abs(cents(hz(hi), 2048)) < 25, `${hz(lo).toFixed(2)} Hz, ${hz(hi).toFixed(1)} Hz`);
  const spread = [0, .5, 1].map(s => { const o = play({ ...quiet, pitch: .5, spread: s }, .5); return hz(o.wave2) / hz(o.wave1); });
  ok('SPREAD moves wave 2 by two octaves each way', [.25, 1, 4].every((r, i) => Math.abs(cents(spread[i], r)) < 30), spread.map(r => r.toFixed(3)).join(' '));
  const kinds = [0, 1, 2].map(w => { const x = cut(play({ ...quiet, pitch: .6, wave1: w }, .4).wave1, .2, .3), f = hz(x); return [3, 5].map(h => dB(tone(x, h * f) / tone(x, f))); });
  ok('sine, triangle and square have their harmonics', kinds[0][0] < -30 && Math.abs(kinds[1][0] + 19.1) < 1 && Math.abs(kinds[2][0] + 9.5) < 1, kinds.map(k => k.map(v => v.toFixed(1)).join('/')).join('  '));
  const decays = [.2, .6, 1].map(d => play({ ...quiet, pitch: .6, decay: d }, 1.2).out), want = d => .008 * (1.5 / .008) ** d;
  const got = [tau(decays[0], .01, .05), tau(decays[1], .1, .5), tau(decays[2], .1, 1)];
  ok('DECAY sets the body from 8 ms to 1.5 s', [.2, .6, 1].every((d, i) => Math.abs(got[i] / want(d) - 1) < .12), got.map(t => (t * 1000).toFixed(0) + ' ms').join(' '));
  const fall = play({ ...quiet, pitch: .24, fall: .6, fallTime: .34 }, .6);
  ok('a hit bends the pitch down, and FALL carries the envelope', hz(cut(fall.wave1, 0, .02)) > 1.4 * hz(cut(fall.wave1, .3, .6)) && Math.abs(peak(fall.falling) - 5) < .2,
    `${hz(cut(fall.wave1, 0, .02)).toFixed(0)} Hz to ${hz(cut(fall.wave1, .3, .6)).toFixed(0)} Hz, ${peak(fall.falling).toFixed(2)} V`);
  const ext = play({ ...quiet, decay: 1 }, .5, { ins: { wavein: t => 5 * Math.sin(2 * Math.PI * 1000 * t) } });
  ok('WAVE 1 IN takes the place of wave 1', Math.abs(hz(cut(ext.out, .05, .4)) - 1000) < 1 && hz(ext.wave1) < 200, `${hz(cut(ext.out, .05, .4)).toFixed(1)} Hz at OUT`);
  const idle = play({}, .5, { hits: [] });
  ok('no hit: OUT is silent while the waves run on at their jacks', peak(idle.out) < .001 && peak(idle.waves) > 2, `${peak(idle.out).toFixed(4)} V, ${peak(idle.waves).toFixed(2)} V`);
}
// ---------------------------------------------------------------- pitch input
{
  const at = (v, c = {}) => hz(play({ ...quiet, pitch: .4, pitchAmt: 1, ...c }, .5, { ins: { pitch: v } }).wave1);
  const f0 = at(0), loose = [1, 2, 3].map(v => cents(at(v), f0) - 1200 * v), tuned = [1, 2, 3].map(v => cents(at(v, { track: true }), f0) - 1200 * v);
  ok('PITCH is not tuned to 1 V per octave', loose.every(c => Math.abs(c) > 40), loose.map(c => c.toFixed(0) + ' cents').join(' '));
  ok('the tuned comparison is', tuned.every(c => Math.abs(c) < 25), tuned.map(c => c.toFixed(0) + ' cents').join(' '));
}
// ---------------------------------------------------------------- scanner
{
  const scan = (c, o) => play({ ...quiet, pitch: .5, scanOn: 'on', ...c }, 1, o);
  const rate = x => { let n = 0; for (let i = 1; i < x.length; i++) if (x[i - 1] < 1 && x[i] > 1) n++; return n; };
  const c = [.3, .7].map(k => rate(scan({ scan: k }).clock));
  ok('RATE sets the scan clock', [.3, .7].every((k, i) => Math.abs(c[i] - .5 * 2 ** (13 * k)) <= 1 + .01 * c[i]), c.join(' Hz, ') + ' Hz');
  const steps = o => { const seen = o.voice.w; return seen.join(); };
  const edges = pulse(.1, .2, .3, .4);
  ok('CLOCK IN steps the waves, once per pulse', steps(scan({}, { ins: { clockin: edges } })) === '1,1', '4 pulses: ' + steps(scan({}, { ins: { clockin: edges } })));
  ok('WAVE 2 off holds wave 2', steps(scan({ scan2: 'off' }, { ins: { clockin: edges } })) === '1,0', steps(scan({ scan2: 'off' }, { ins: { clockin: edges } })));
  const gated = o => steps(play({ ...quiet, scanOn: 'off' }, 1, o));
  ok('SCAN ON opens the scanner when the switch is off', gated({ ins: { clockin: edges } }) === '0,0' && gated({ ins: { clockin: edges, gate: t => t < .15 ? 5 : 0 } }) === '1,1');
  // Three waves per turn: the scan clock over three beats against the pitch, away from its harmonics.
  const side = 16 * 2 ** 3.5 + .5 * 2 ** (13 * .8) / 3, level = o => dB(tone(cut(o.wave1, .1, .3), side));
  const with1 = level(scan({ scan: .8 })), without = level(play({ ...quiet, pitch: .5 }, 1));
  ok('scanning at audio rate adds tones that are not harmonics', with1 > -25 && with1 > without + 25, `${side.toFixed(0)} Hz at ${with1.toFixed(0)} dBV, ${without.toFixed(0)} without`);
}
// ---------------------------------------------------------------- noise, trigger, drive
{
  const n = [0, .5, 1].map(r => play({ rate: r }, 1).noise), f = n.map(flips);
  ok('the noise clock runs from below hearing to white', f[0] < 6 && Math.abs(f[1] / (2 * 2 ** 7.65) / .5 - 1) < .25 && f[2] > 9000, f.join(', ') + ' turns per second');
  const g = d => play({ ...quiet, level1: 0, grit: 1, rate: 1, gritDecay: d }, 1).out;
  const e = (x, a) => rms(cut(x, a, a + .02)), t = .1 / Math.log(e(g(.7), .05) / e(g(.7), .15));
  ok('the grit has its own decay', Math.abs(t / (.005 * 180 ** .7) - 1) < .15, `${(t * 1000).toFixed(0)} ms`);
  const c = play({ ...quiet, level1: 0, click: 1, rate: 1 }, .3).out;
  ok('the click is over in 15 ms', e(c, 0) > 30 * e(c, .02) && peak(c) > .5, `${peak(c).toFixed(2)} V peak`);
  const soft = play({ ...quiet, decay: .9 }, .2, { ins: { trig: pulse(.01) }, hits: [] }).out;
  const loud = play({ ...quiet, decay: .9 }, .2, { ins: { trig: pulse(.01), accent: t => t > .0104 && t < .02 ? 5 : 0 }, hits: [] }).out;
  ok('TRIG fires, and an accent 0.4 ms late still counts', peak(soft) > 1 && dB(peak(loud) / peak(soft)) > 1.5, `${peak(soft).toFixed(2)} V, accent ${dB(peak(loud) / peak(soft)).toFixed(1)} dB`);
  const both = play({ grit: .9, level1: 1 }, .4, { ins: { trig: pulse(.01) }, hits: [] }).out;
  ok('one trigger fires body and noise together', peak(cut(both, 0, .009)) < .001 && peak(cut(both, .01, .1)) > 1);
  const split = play({ ...quiet, split: true, grit: .9 }, .6, { ins: { trig: pulse(.01), split: pulse(.35) }, hits: [] });
  const only = play({ ...quiet, split: true, level1: 0, grit: .9 }, .6, { ins: { trig: pulse(.01), split: pulse(.35) }, hits: [] }).out;
  ok('the split comparison gives the noise its own trigger', peak(cut(only, 0, .3)) < .001 && peak(cut(only, .35, .5)) > .5 && peak(split.falling) > 4);
  const len = v => tau(play({ ...quiet, pitch: .6, decay: .6 }, .6, { ins: { alldec: v } }).out, .02, .12);
  ok('ALL DEC shortens and lengthens', len(-1) < .5 * len(0) && len(1) > 2 * len(0), [-1, 0, 1].map(v => (len(v) * 1000).toFixed(0) + ' ms').join(' '));
  const h = d => { const x = cut(play({ ...quiet, decay: 1, pitch: .5, drive: d }, .5).out, .05, .4), f = hz(x); return dB(tone(x, 3 * f) / tone(x, f)); };
  ok('DRIVE adds harmonics', h(1) > h(0) + 15, `third harmonic ${h(0).toFixed(1)} dB to ${h(1).toFixed(1)} dB`);
}
// ---------------------------------------------------------------- hits that differ
{
  const at = Array.from({ length: 8 }, (_, i) => .02 + .37 * i), spreadOf = lock => {
    const x = play({ lock, click: 0 }, 3.1, { hits: at }).out, seen = sent.filter(m => 'hit' in m).map(m => cut(x, m.hit, m.hit + .012));
    const mean = seen[0].map((_, i) => seen.reduce((s, a) => s + a[i], 0) / seen.length);
    return Math.sqrt(seen.reduce((s, a) => s + a.reduce((q, v, i) => q + (v - mean[i]) ** 2, 0), 0) / seen.reduce((s, a) => s + a.reduce((q, v) => q + v * v, 0), 0));
  };
  const free = spreadOf(false), locked = spreadOf(true);
  ok('free oscillators make every attack different, a phase reset does not', free > .3 && locked < .05, `${(100 * free).toFixed(0)}% against ${(100 * locked).toFixed(1)}%`);
}
// ---------------------------------------------------------------- the sounds
const folder = process.argv[2];
for (const [id, p] of Object.entries(engine.presets)) {
  const x = play(p.ctl, 2, { hits: [0, .5, 1, 1.5] }).out, top = peak(x);
  const bad = Object.keys(p.ctl).filter(k => !(k in engine.defaults));
  ok(`${p.name} is loud enough, not stuck and uses known controls`, top > 1.2 && top < 13.5 && !bad.length && x.every(Number.isFinite), `${top.toFixed(1)} V peak ${bad.join()}`);
  if (folder) {
    const w = Buffer.alloc(44 + 2 * x.length);
    w.write('RIFF', 0); w.writeUInt32LE(36 + 2 * x.length, 4); w.write('WAVEfmt ', 8); w.writeUInt32LE(16, 16); w.writeUInt16LE(1, 20); w.writeUInt16LE(1, 22);
    w.writeUInt32LE(FS, 24); w.writeUInt32LE(2 * FS, 28); w.writeUInt16LE(2, 32); w.writeUInt16LE(16, 34); w.write('data', 36); w.writeUInt32LE(2 * x.length, 40);
    x.forEach((v, i) => w.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v / 14)) * 32767), 44 + 2 * i));
    fs.writeFileSync(path.join(folder, `cogneuse-${id}.wav`), w);
  }
}
// Processor time, and the best of three: another program on the machine must not fail this.
const load = Math.min(...[0, 1, 2].map(() => { const t = process.cpuUsage(); play(engine.presets.metal.ctl, 2); return process.cpuUsage(t).user / 2e6; }));
ok('one voice takes a small part of the audio thread', load < .15, `${(100 * load).toFixed(1)}% of real time`);
const failed = results.filter(r => !r).length;
console.log(failed ? `\n${failed} of ${results.length} checks failed` : `\nall ${results.length} checks pass`);
process.exit(failed ? 1 : 0);
