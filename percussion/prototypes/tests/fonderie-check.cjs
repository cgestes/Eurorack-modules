#!/usr/bin/env node
// The Fonderie sound engine in Node, without a browser. Prints the levels that FONDERIE.md quotes.
const assert = require('node:assert/strict');
const render = require('../src/fonderie/engine.js')();
const { KITS, SOUNDS, kit, voice, lead } = require('../src/fonderie/kits.js');
const play = st => render({ ...st, seconds: 240 / st.bpm });
const peak = r => { let p = 0; for (const x of [r.L, r.R]) for (const v of x) { assert(Number.isFinite(v)); p = Math.max(p, Math.abs(v)); } return p; };
// Bass in the sides against the whole centre, in dB: four 120 Hz one-pole lowpasses, run through the loop twice.
const power = x => x.reduce((a, v) => a + v * v, 0) / x.length;
function sideBass({ L, R }) {
  const S = Float64Array.from(L, (v, i) => (v - R[i]) / 2), M = Float64Array.from(L, (v, i) => (v + R[i]) / 2), k = 1 - Math.exp(-2 * Math.PI * 120 / 48000);
  for (let n = 0; n < 4; n++) { let s = 0; for (let i = 0; i < S.length; i++) s += k * (S[i] - s); for (let i = 0; i < S.length; i++) S[i] = s += k * (S[i] - s); }
  return 10 * Math.log10(power(S) / power(M));
}
const dB = v => (v > 0 ? '+' : '') + v.toFixed(1);

for (const id of Object.keys(KITS)) {
  const st = kit(id), r = play(st), mono = play({ ...st, listen: 'mono' }), p = peak(r);
  assert(p > .1 && p < 1, id + ' peak ' + p);
  assert(peak(mono) > .1 && mono.L.every((v, i) => v === mono.R[i]), id + ' mono');
  const bass = sideBass(r);
  assert(bass < -25, id + ' has bass in its sides');
  console.log(id.padEnd(11), 'sides', dB(r.wide), 'dB above 150 Hz, bass in the sides', dB(bass), 'dB');
}

// Every sound survives the ends of its knobs, on both sides of the panel.
for (const model of Object.keys(SOUNDS)) for (const high of [0, 1]) {
  const ends = { shape: high * 100, detune: high * 50, fold: high * 100, heat: high * 36, cut: high * -18, level: 100 };
  const st = { ...kit('frenchcore'), a: lead(model, { ...ends, slope: high ? 60 : 2, motion: high * 100 }), b: voice(model, ends), widen: high * 100, width: high * 100 };
  for (const order of ['after', 'before']) assert(peak(play({ ...st, order })) < 1, model);
}

// WIDEN alone on a frenchcore kick.
const alone = { ...kit('frenchcore'), b: voice('snare', { level: 0 }), width: 0 }; alone.a.detune = 0;
const wide = {};
for (const order of ['after', 'before']) {
  wide[order] = [5, 25, 60, 100].map(widen => play({ ...alone, order, widen }).wide);
  console.log('WIDEN 5, 25, 60, 100%', order.padEnd(6), wide[order].map(dB).join('  '), 'dB');
  assert(wide[order].every((v, i, a) => !i || v > a[i - 1]), order + ' is not monotonic');
}
assert(wide.before[0] - wide.after[0] > 10);

// A snare or hat beside a frenchcore kick. A is kept just above silence, so the reading is B's own sides and centre.
for (const [model, more] of [['snare', { detune: 15 }], ['hat', { decay: 420, detune: 25 }]]) for (const level of [100, 55, 25]) {
  const st = { ...kit('frenchcore'), b: voice(model, { ...more, level }) }; st.a.level = .001;
  const [own, shared] = ['own', 'shared'].map(share => play({ ...st, share }).wide);
  console.log(`${model} at LEVEL ${level}: own side distortion ${dB(own)} dB, shared ${dB(shared)} dB`);
  assert(shared - own > 3, 'sharing should widen a ' + model);
}
console.log('Fonderie engine passed');
