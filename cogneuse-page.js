/* The study page of Cogneuse. It plays the engine of the rack (functional/cogneuse.js) without a rack:
   a sixteen-step sequencer on its jacks, two patch cables, a scope, a spectrum, and the pros and cons as sounds. */
(() => {
'use strict';
const eng = RACK.state.engines.cogneuse, { sv, clamp } = RACK;
const $ = id => document.getElementById(id);
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) k === 'text' ? e.textContent = v : k.startsWith('on') ? e.addEventListener(k.slice(2), v) : v != null && e.setAttribute(k, v);
  e.append(...kids.filter(Boolean));
  return e;
};

// ---------------------------------------------------------------- the sequencer, on the audio thread

RACK.worklet(`registerProcessor('cogneuse-steps', class extends RackProcessor {
  constructor() { super(); this.s = { run: false, bpm: 120, strike: [], accent: [], pitch: [], noise: [] }; this.t = 0; this.i = -1; this.hold = 0; this.rnd = 0; }
  message(m) { if (m.run && !this.s.run) { this.t = 0; this.i = -1; } this.s = m; if (!m.run) this.i = -1; }
  process(_, outputs) {
    const [trig, accent, pitch, split, rnd] = outputs.map(o => o[0]), s = this.s, len = sampleRate * 15 / s.bpm, gate = .005 * sampleRate;
    for (let k = 0; k < trig.length; k++) {
      if (s.run && --this.t <= 0) {
        this.t += len; this.i = (this.i + 1) % 16;
        this.rnd = 10 * Math.random() - 5;
        if (s.strike[this.i]) this.hold = s.pitch[this.i] / 12;
        this.port.postMessage({ step: this.i });
      }
      const on = s.run && this.i >= 0 && len - this.t < gate;
      trig[k] = on && s.strike[this.i] ? 5 : 0;
      accent[k] = on && s.accent[this.i] ? 5 : 0;
      split[k] = on && s.noise[this.i] ? 5 : 0;
      pitch[k] = this.hold;
      rnd[k] = this.rnd;
    }
    return this.alive;
  }
});`);

// The last 1.3 s of what is heard. It hands out a piece by its first frame, exact to the sample, once all of it is there.
RACK.worklet(`registerProcessor('cogneuse-tape', class extends RackProcessor {
  constructor() { super(); this.ring = new Float32Array(65536); this.todo = []; }
  message(m) { this.todo.push(m); }
  process([input]) {
    const x = input[0], ring = this.ring;
    for (let i = 0; i < 128; i++) ring[(currentFrame + i) & 65535] = x ? x[i] : 0;
    while (this.todo.length && this.todo[0].at + this.todo[0].n <= currentFrame + 128) {
      const { at, n } = this.todo.shift();
      this.port.postMessage(Float32Array.from({ length: n }, (_, i) => ring[(at + i) & 65535]));
    }
    return this.alive;
  }
});`);

// ---------------------------------------------------------------- state

const row = text => [...text.replace(/ /g, '').padEnd(16, '.')].map(c => c !== '.');
const seq = { bpm: 124, strike: [], accent: [], noise: [], pitch: [] };
const ctl = {}, slots = [{ from: '', to: 'scancv', depth: .6 }, { from: '', to: 'pitch', depth: .3 }];
let running = false, step = -1, sound = 'kick', demo = null, tour = null, listen = 'out', bars = 0;
let live = null;               // { ctx, voice, steps, sources, bus, scope, spec }

const api = {
  mod: { id: 'cogneuse', hp: 24 }, view: null, unit: 5,
  get: (k, d) => ctl[k] ?? d,
  set(k, v) { ctl[k] = v; live?.voice.set(k, v); },
  parent: () => null, expander: () => null,
  get audio() { return live?.voice || { strike: accent => strike(accent) }; },
  get ctx() { return live?.ctx; },
};

// ---------------------------------------------------------------- front

const W = eng.width();
function drawFront() {
  api.view = eng.mount(api);
  const box = $('panel');
  box.replaceChildren(api.view.el);
  const svg = api.view.el;
  for (const j of eng.jacks()) {
    // The picks are part of the drawing, so they follow its size.
    const on = j.dir === 'in' ? slots[0].from && slots[0].to === j.id : listen === j.id;
    const ring = sv('circle', { cx: j.x, cy: j.y, r: 4.7, fill: 'transparent', stroke: on ? '#ffd76a' : 'none', 'stroke-width': .8, style: 'cursor:pointer', 'data-j': j.id, 'data-dir': j.dir },
      sv('title', { text: `${j.label} · ${j.dir === 'in' ? 'click to patch cable 1 here' : 'click to listen'}` }));
    ring.addEventListener('click', () => {
      if (j.dir === 'out') { listen = j.id; route(); }
      else { slots[0] = { ...slots[0], from: slots[0].from || 'lfo', to: j.id }; patch(); }
    });
    svg.append(ring);
  }
}
function markJacks() {
  for (const c of $('panel').querySelectorAll('[data-j]')) {
    const { j, dir } = c.dataset, on = dir === 'out' ? j === listen : slots.some(s => s.from && s.to === j);
    c.setAttribute('stroke', on ? '#ffd76a' : 'none');
  }
}

/** Load a whole set of controls. Whatever is not named goes back to the plain kick. */
function load(values) {
  for (const [k, v] of Object.entries({ ...eng.defaults, ...values })) if (ctl[k] !== v) api.set(k, v);
  drawFront();
  markJacks();
  drawSteps();
}

// ---------------------------------------------------------------- sound

/** Everything that makes sound, made at the first press. */
let opening = null;
function open() {
  return opening ||= (async () => {
    const { ctx, speaker } = await RACK.sound();
    live = { ctx };
    const voice = live.voice = eng.audio(api), steps = live.steps = new AudioWorkletNode(ctx, 'cogneuse-steps', { numberOfInputs: 0, numberOfOutputs: 5, outputChannelCount: [1, 1, 1, 1, 1] });
    ['trig', 'accent', 'pitch', 'split'].forEach((j, i) => steps.connect(voice.in[j], i));
    steps.port.onmessage = ({ data }) => onStep(data.step);
    const lfo = (type, frequency) => { const o = new OscillatorNode(ctx, { type, frequency }), g = new GainNode(ctx, { gain: 5 }); o.connect(g); o.start(); return g; };
    const random = new GainNode(ctx);
    steps.connect(random, 4);
    live.sources = { lfo: lfo('sine', .25), fast: lfo('triangle', 6), tone: lfo('sine', 220), random, ...voice.out };
    live.cables = slots.map(() => new GainNode(ctx));
    live.bus = new GainNode(ctx, { gain: volume() });
    live.bus.connect(speaker);
    live.scope = new AnalyserNode(ctx, { fftSize: 32768 });
    live.spec = new AnalyserNode(ctx, { fftSize: 8192, smoothingTimeConstant: .75 });
    live.tape = new AudioWorkletNode(ctx, 'cogneuse-tape', { numberOfOutputs: 0, ...RACK.signal.mono });
    voice.onhit = t => live.tape.port.postMessage({ at: Math.round(t * ctx.sampleRate), n: Math.round(SPAN * ctx.sampleRate) });
    live.tape.port.onmessage = ({ data }) => { hits.push(data); if (hits.length > KEEP) hits.shift(); lastHit = ctx.currentTime; };
    route();
    patch();
    sendSteps();
    requestAnimationFrame(frame);
  })().catch(err => {
    opening = live = null;
    $('err').style.display = 'block';
    $('err').textContent = 'The browser did not start the sound: ' + err.message;
    throw err;
  });
}
const volume = () => $('vol').value ** 2 * 1.6;

function route() {
  $('listen').value = listen;
  markJacks();
  hits.length = 0;
  if (!live?.bus) return;
  const ends = [live.bus, live.scope, live.spec, live.tape];
  if (live.heard) for (const n of ends) live.heard.disconnect(n);
  live.heard = live.voice.out[listen];
  for (const n of ends) live.heard.connect(n);
}
function patch() {
  drawSlots();
  markJacks();
  if (!live?.cables) return;
  const wired = live.wired ||= [];
  for (const [from, cable, to] of wired.splice(0)) { from.disconnect(cable); cable.disconnect(to); }
  slots.forEach((s, i) => {
    const cable = live.cables[i];
    cable.gain.value = s.depth;
    if (!s.from) return;
    const from = live.sources[s.from], to = live.voice.in[s.to];
    from.connect(cable).connect(to);
    wired.push([from, cable, to]);
  });
  for (const [id] of eng.inputs) live.voice.plugged(id, slots.some(s => s.from && s.to === id));
}
function sendSteps() { live?.steps?.port.postMessage({ ...seq, run: running }); }

async function strike(accent) { await open(); live.voice.strike(accent); }
async function setRunning(on) {
  if (on) await open();
  running = on;
  if (!on) { step = -1; tour = null; }
  bars = 0;
  $('play').textContent = on ? '■ Stop' : '▶ Play';
  sendSteps();
  drawSteps();
  markDemo();
}
function onStep(i) {
  if (!running) return;
  step = i;
  if (i === 0 && bars++ && tour && bars % 2) {
    const next = tour[Math.floor(bars / 2) % tour.length];
    show(next);
  }
  for (const b of $('seq').querySelectorAll('[data-s]')) b.classList.toggle('now', +b.dataset.s === step);
}

// ---------------------------------------------------------------- controls of the page

const PATTERN = {
  kick: ['x...x...x...x.x.', '....x.......x...'], boom: ['x.....x...x.....', 'x...............'], snare: ['....x.......x..x', '............x...'],
  rim: ['..x..x.x..x..x..', '..x.......x.....'], tom: ['x..x..x...x.x...', 'x.....x.........'], metal: ['x..x..x..x..x.x.', 'x.....x.....x...'],
  hat: ['x.x.x.x.x.x.x.xx', '..x...x...x...x.'], crunch: ['x...x..x..x.x...', 'x.........x.....'], arp: ['x.......x.......', ''],
};
const PITCH = { tom: [12, 0, 0, 7, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0] };
function setPattern(strikes, accents = '', noise = '', pitch) {
  Object.assign(seq, { strike: row(strikes), accent: row(accents), noise: row(noise), pitch: pitch ? [...pitch] : Array(16).fill(0) });
  sendSteps();
}
/** Show one of the sounds: its controls, its text and its pattern. */
function show(id) {
  sound = id;
  setPattern(...PATTERN[id], '', PITCH[id]);
  load({ ...eng.presets[id].ctl, ...(PITCH[id] ? { pitchAmt: .8 } : {}) });
  $('about').textContent = eng.presets[id].text;
  for (const b of $('sounds').children) b.setAttribute('aria-pressed', b.dataset.id === id);
}
function chooseSound(id) {
  tour = demo = null;
  for (const s of slots) s.from = '';
  listen = 'out';
  show(id);
  patch();
  route();
  markDemo();
}

function drawSteps() {
  const cell = (key, i) => {
    const b = el('button', { 'data-s': i, 'aria-label': `${key} ${i + 1}`, 'aria-pressed': !!seq[key][i], class: `${i % 4 ? '' : 'b '}${seq[key][i] ? 'x ' : ''}${i === step ? 'now' : ''}` });
    b.addEventListener('click', () => { seq[key][i] = !seq[key][i]; if (key === 'accent' && seq.accent[i]) seq.strike[i] = true; sendSteps(); drawSteps(); });
    return b;
  };
  const pitchCell = i => {
    const v = seq.pitch[i], b = el('button', { 'data-s': i, class: `p${i % 4 ? '' : ' b'}${seq.strike[i] ? '' : ' off'}`, 'aria-label': `Pitch ${i + 1}: ${v} semitones`, title: 'Drag up or down, or use the arrow keys. In semitones, sent as twelfths of a volt.' },
      el('i', { style: `height:${v / 24 * 100}%` }), el('span', { text: v || '' }));
    const put = n => {
      seq.pitch[i] = clamp(Math.round(n), 0, 24);
      b.firstChild.style.height = seq.pitch[i] / 24 * 100 + '%';
      b.lastChild.textContent = seq.pitch[i] || '';
      b.setAttribute('aria-label', `Pitch ${i + 1}: ${seq.pitch[i]} semitones`);
      if (seq.pitch.some(Boolean) && !ctl.pitchAmt) { api.set('pitchAmt', .8); drawFront(); markJacks(); }
      sendSteps();
    };
    b.addEventListener('pointerdown', e => { b.setPointerCapture(e.pointerId); const y = e.clientY, from = seq.pitch[i]; b.onpointermove = m => put(from + (y - m.clientY) / 4); });
    b.addEventListener('pointerup', () => { b.onpointermove = null; });
    b.addEventListener('keydown', e => { const d = { ArrowUp: 1, ArrowDown: -1 }[e.key]; if (d) { e.preventDefault(); put(seq.pitch[i] + d); } });
    return b;
  };
  const all = Array.from({ length: 16 }, (_, i) => i), rows = [['strike', 'Strike'], ['accent', 'Accent'], ...(ctl.split ? [['noise', 'Noise']] : [])];
  $('seq').replaceChildren(...rows.flatMap(([k, name]) => [el('span', { class: 'lab', text: name }), ...all.map(i => cell(k, i))]),
    el('span', { class: 'lab', text: 'Pitch' }), ...all.map(pitchCell));
}

const SOURCES = [['', 'No cable'], ['lfo', 'Slow sine, 0.25 Hz'], ['fast', 'Fast triangle, 6 Hz'], ['tone', 'Sine, 220 Hz'], ['random', 'Random, each step'],
  ...eng.outputs.map(([id, , , , label]) => [id, `Its own ${label.toLowerCase()}`])];
function drawSlots() {
  const pick = (list, value, name, fn) => {
    const s = el('select', { 'aria-label': name, onchange: () => { fn(s.value); patch(); } }, ...list.map(([v, t]) => el('option', { value: v, text: t })));
    s.value = value;
    return s;
  };
  $('slots').replaceChildren(...slots.map((s, i) => {
    const out = el('output', { text: s.depth.toFixed(2) });
    const depth = el('input', { type: 'range', min: -1, max: 1, step: .01, value: s.depth, 'aria-label': `Cable ${i + 1} depth` });
    depth.addEventListener('input', () => { s.depth = +depth.value; out.textContent = s.depth.toFixed(2); if (live?.cables) live.cables[i].gain.value = s.depth; });
    return el('div', { class: 'slot' }, pick(SOURCES, s.from, `Cable ${i + 1} from`, v => { s.from = v; }), el('span', { text: '→' }),
      pick(eng.inputs.map(([id, , , , label]) => [id, label]), s.to, `Cable ${i + 1} to`, v => { s.to = v; }), depth, out);
  }));
}

// ---------------------------------------------------------------- scope and spectrum

const GOLD = '#f2c168', INK = '#a9a496', GRID = '#25272a', SPAN = .4, KEEP = 8;
const hits = [], pointer = {};
let attack = false, lastHit = -9, freq = null;

function canvas(id) {
  const c = $(id), g = c.getContext('2d'), r = devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
  if (c.width !== Math.round(w * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); }
  g.setTransform(r, 0, 0, r, 0, 0);
  g.clearRect(0, 0, w, h);
  g.font = '10px ui-monospace,Menlo,monospace';
  return { g, w, h };
}
/** The scope, and its copy in the card that asks to look at it. */
function drawScope(id) {
  const { g, w, h } = canvas(id), fs = live.ctx.sampleRate, dur = attack ? .03 : SPAN, top = 9, y = v => h / 2 - v / top * (h / 2 - 6);
  let traces = hits;
  const steady = live.ctx.currentTime - lastHit > 1.2;
  if (steady) {                                          // nothing is hit: show the sound as it runs
    const buf = new Float32Array(live.scope.fftSize);
    live.scope.getFloatTimeDomainData(buf);
    let i = 0;
    while (i < 4000 && !(buf[i] < 0 && buf[i + 1] >= 0)) i++;
    traces = [buf.subarray(i, i + Math.round(.05 * fs))];
  }
  const span = steady ? .05 : dur;
  if (id === 'scope') $('scopet').textContent = steady ? 'Now' : hits.length > 1 ? `Last ${hits.length} hits, overlaid` : 'Last hit';
  // The scale has a column of its own on the left.
  const x0 = 30, wide = w - x0;
  g.strokeStyle = GRID; g.fillStyle = INK; g.lineWidth = 1;
  for (const v of [-5, 0, 5]) { g.beginPath(); g.moveTo(x0, y(v)); g.lineTo(w, y(v)); g.stroke(); g.fillText(`${v} V`.padStart(4), 2, y(v) + 3); }
  for (let i = 1; i < 4; i++) g.fillText(`${+(span * 250 * i).toFixed(1)} ms`, x0 + wide * i / 4 - 14, h - 3);
  traces.forEach((x, k) => {
    const n = Math.min(x.length, Math.round(span * fs)), lastOne = k === traces.length - 1;
    g.strokeStyle = GOLD; g.globalAlpha = lastOne ? 1 : .28; g.lineWidth = lastOne ? 1.6 : 1;
    g.beginPath();
    // The highest and lowest value under each pixel, so nothing is lost between two.
    for (let px = 0; px < wide; px++) {
      const a = Math.floor(px / wide * n), b = Math.max(a + 1, Math.floor((px + 1) / wide * n));
      let lo = Infinity, hi = -Infinity;
      for (let i = a; i < b && i < x.length; i++) { lo = Math.min(lo, x[i]); hi = Math.max(hi, x[i]); }
      if (lo > hi) break;
      if (!px) g.moveTo(x0, y(hi));
      g.lineTo(x0 + px, y(hi)); g.lineTo(x0 + px, y(lo));
    }
    g.stroke();
  });
  g.globalAlpha = 1;
  if (id !== 'scope') return;
  const x = traces.at(-1);
  if (pointer.scope != null && x) {
    const px = Math.max(x0, pointer.scope), t = (px - x0) / wide * span, i = Math.min(x.length - 1, Math.round(t * fs));
    g.strokeStyle = INK; g.beginPath(); g.moveTo(px, 0); g.lineTo(px, h); g.stroke();
    $('scopev').textContent = `${(t * 1000).toFixed(1)} ms  ${x[i].toFixed(1)} V`;
  } else $('scopev').textContent = '';
}
function drawSpectrum() {
  const { g, w, h } = canvas('spec'), an = live.spec, fs = live.ctx.sampleRate, LO = 20, HI = 20000, FLOOR = -90;
  freq ||= new Float32Array(an.frequencyBinCount);
  an.getFloatFrequencyData(freq);
  const x = f => Math.log(f / LO) / Math.log(HI / LO) * w, f = px => LO * (HI / LO) ** (px / w), y = d => 6 + (h - 20) * clamp(d / FLOOR, 0, 1);
  g.strokeStyle = GRID; g.fillStyle = INK;
  for (const [v, t] of [[100, '100 Hz'], [1000, '1 kHz'], [10000, '10 kHz']]) { g.beginPath(); g.moveTo(x(v), 0); g.lineTo(x(v), h - 13); g.stroke(); g.fillText(t, x(v) - 16, h - 3); }
  for (const d of [-30, -60]) { g.beginPath(); g.moveTo(0, y(d)); g.lineTo(w, y(d)); g.stroke(); g.fillText(`${d} dB`, 4, y(d) - 3); }
  const bin = fs / an.fftSize, level = px => {
    let top = -200;
    for (let i = Math.floor(f(px) / bin); i <= Math.ceil(f(px + 1) / bin); i++) top = Math.max(top, freq[i] ?? -200);
    return top - 14;                                     // 5 V is the reference
  };
  g.beginPath(); g.moveTo(0, y(FLOOR));
  for (let px = 0; px <= w; px++) g.lineTo(px, y(level(px)));
  g.strokeStyle = GOLD; g.lineWidth = 1.6; g.stroke();
  g.lineTo(w, y(FLOOR)); g.globalAlpha = .16; g.fillStyle = GOLD; g.fill(); g.globalAlpha = 1;
  if (pointer.spec != null) {
    const px = pointer.spec, v = f(px);
    g.strokeStyle = INK; g.lineWidth = 1; g.beginPath(); g.moveTo(px, 0); g.lineTo(px, h - 13); g.stroke();
    $('specv').textContent = `${v < 1000 ? v.toFixed(0) + ' Hz' : (v / 1000).toFixed(1) + ' kHz'}  ${Math.max(-99, level(px)).toFixed(0)} dB`;
  } else $('specv').textContent = '';
}
function frame() {
  if (!live) return;
  drawScope('scope');
  if (demo?.id === 'phase' && running) drawScope('scope2');
  drawSpectrum();
  requestAnimationFrame(frame);
}

// ---------------------------------------------------------------- how it works

const FACTS = [
  ['Body', 'Two oscillators share one pitch. SPREAD sets the second against the first. Each plays a sine, a triangle or a square. A jack replaces the first with any sound.'],
  ['Scan', 'A clock steps the waves: sine, triangle, square, and round again. Slowly, it is a sequence. At audio rate, it adds tones that belong to no harmonic of the pitch.'],
  ['Fall', 'An envelope pushes the pitch up at the hit and lets it drop. AMOUNT and TIME make the difference between a thud, a tom and a zap. The envelope has its own output.'],
  ['Grit', 'The noise is a clocked source, like the sound chips of old computers. Its rate runs from single steps to white. The click takes a short piece of the same noise.'],
];
$('facts').append(...FACTS.map(([t, p]) => el('div', {}, el('h3', { text: t }), el('p', { text: p }))));

// ---------------------------------------------------------------- pros and cons

const P = eng.presets, moved = Object.keys(P.snare.ctl).length;
const cable = (from, to, depth) => ({ from, to, depth });
/* play: sound, extra controls, pattern, tempo, cables, jack to listen to.
   ab: two versions of the same thing, by the controls that differ. */
const PROS = [
  { id: 'tour', t: 'One voice covers a whole kit', p: 'Kick, tom, snare, metal and hat come from the same panel. The button changes the sound every two bars.', src: 'Manual and Sound On Sound for the range. The sounds are ours.',
    play: { tour: ['kick', 'tom', 'snare', 'metal', 'hat'] } },
  { id: 'scan', t: 'The scanner is a sound of its own', p: 'Here the pitch envelope drives the scan rate, so each hit starts bright and tears its way down.', src: 'Manual, and our model.',
    play: { sound: 'metal', ctl: { scan: .5, scanAmt: 1, fall: .5, fallTime: .6 }, cables: [cable('falling', 'scancv', 1)] } },
  { id: 'noise', t: 'The noise has a pitch', p: 'One knob goes from crackle to wires. A slow wave sweeps it in this example.', src: 'Manual, and our model.',
    play: { sound: 'crunch', ctl: { rate: .62, rateAmt: .9, drive: .3 }, pattern: 'x.x.x.x.x.x.x.x.', cables: [cable('lfo', 'gritcv', .8)] } },
  { id: 'drone', t: 'It works as an oscillator too', p: 'The waves, the scan clock, the envelope and the noise all have outputs. This drone is the WAVES output with the scan clock bending the pitch. Nothing is hit.', src: 'Manual: 7 outputs and 13 inputs.',
    play: { sound: 'arp', ctl: { pitch: .42, pitchAmt: .5, scan: .62, level1: .8 }, pattern: '', cables: [cable('clock', 'pitch', .5), cable('lfo', 'scancv', .4)], extra: { scanAmt: .5 }, listen: 'waves' } },
];
const CONS = [
  { id: 'trigger', t: 'One trigger, one drum at a time', p: 'The noise fires with every kick. A kick and a snare together need two modules, or a second trigger input.', src: 'Manual: one TRIG jack.',
    play: { sound: 'kick', ctl: { grit: .85, gritDecay: .62, rate: .97, decay: .5 }, pattern: 'x.....x.x.......', noise: '....x.......x...' },
    ab: [['As it is', { split: false }], ['Own trigger for the noise', { split: true }]] },
  { id: 'tune', t: 'The pitch input is not tuned', p: 'The pattern plays a major scale. It comes out stretched. Matching a sequencer means trimming by ear, and it holds only over a short range.', src: 'Sound On Sound: not 1 V per octave. The size of the error is our guess.',
    play: { sound: 'tom', ctl: { fall: 0, wave1: 1, level2: 0, pitch: .5, pitchAmt: 1, decay: .58, click: 0, grit: 0 }, pattern: 'x.x.x.x.x.x.x.x.', pitch: [0, 0, 2, 0, 4, 0, 5, 0, 7, 0, 9, 0, 11, 0, 12, 0], bpm: 110 },
    ab: [['As it is', { track: false }], ['1 V per octave', { track: true }]] },
  { id: 'phase', t: 'No two attacks are alike', p: 'The waves never stop, so each kick starts at another point of the cycle. The level of the punch changes from hit to hit. The scope lays the last hits on top of each other.', scope: true, src: 'Our reading of the manual, not confirmed on the hardware.',
    play: { sound: 'kick', ctl: { click: 0, fall: .5 }, pattern: 'x...x...x...x...', zoom: true },
    ab: [['Free waves', { lock: false }], ['Reset on each hit', { lock: true }]] },
  { id: 'filter', t: 'The noise has no filter', p: 'Turning the rate down makes the noise rougher, not darker. For a soft snare you need a filter after the NOISE output, or your own noise into GRIT IN.', src: 'Manual: it lists no filter control. The sound is our model.',
    play: { sound: 'snare', pattern: '....x.......x...' }, ab: [['Rate high', { rate: .97 }], ['Rate lower', { rate: .74 }]] },
  { id: 'recall', t: 'Nothing is remembered', p: `Going from our kick to our snare moves ${moved} of the 21 controls. There are no presets, so on stage it may stay on one sound for a whole set.`, src: 'Counted on this page.' },
  { id: 'size', t: 'It is a lot of rack for one voice', p: '29 HP, 139 mA from +12 V and 115 mA from −12 V. €320 before tax at Erica Synths, where it was out of stock on 25 December 2026.', src: 'Manual and product page.' },
];

const all = [...PROS, ...CONS];
async function playDemo(d, which = 0) {
  const p = d.play, same = demo?.id === d.id;
  await open();
  if (same) {                                           // the other version of what is playing: change only that
    for (const [k, v] of Object.entries(d.ab[which][1])) api.set(k, v);
    hits.length = 0;
    drawFront(); drawSteps();
  } else {
    tour = null;
    show(p.sound || p.tour[0]);
    load({ ...P[p.sound || p.tour[0]].ctl, ...p.ctl, ...p.extra, ...d.ab?.[which][1] });
    if (p.pattern != null) setPattern(p.pattern, p.sound === 'kick' ? '' : PATTERN[p.sound][1], p.noise, p.pitch);
    slots.forEach((s, i) => Object.assign(s, p.cables?.[i] || { from: '' }));
    listen = p.listen || 'out';
    setTempo(p.bpm || 124);
    if (!!p.zoom !== attack) $('zoom').click();
    hits.length = 0;
    route();
    patch();
    drawSteps();
    $('about').textContent = d.t + '.';
    for (const b of $('sounds').children) b.setAttribute('aria-pressed', false);
  }
  demo = { id: d.id, which };
  if (!running || p.tour) await setRunning(true);
  tour = p.tour || null;
  markDemo();
}
function stopDemo() { demo = null; setRunning(false); listen = 'out'; route(); }
function markDemo() {
  for (const c of document.querySelectorAll('.item')) {
    const on = demo?.id === c.dataset.id && running;
    c.classList.toggle('now', on);
    c.classList.toggle('playing', on);
    for (const b of c.querySelectorAll('button')) b.setAttribute('aria-pressed', on && +b.dataset.w === demo.which);
  }
}
const itemOf = kind => d => el('div', { class: `card item ${kind}`, 'data-id': d.id }, el('h3', { text: d.t }), el('p', { text: d.p }), d.scope && el('canvas', { id: 'scope2', 'aria-label': 'Attack of the last hits' }),
  el('div', { class: 'line' }, ...(d.play ? (d.ab || [['Hear it']]).map(([name], w) => el('button', { class: 'btn', 'data-w': w, text: d.ab ? '▶ ' + name : '▶ Hear it',
    onclick: () => demo?.id === d.id && demo.which === w && running ? stopDemo() : playDemo(d, w) })) : []), el('span', { class: 'src', text: d.src })));
$('pros').append(...PROS.map(itemOf('pro')));
$('cons').append(...CONS.map(itemOf('con')));

// ---------------------------------------------------------------- wire the page

function setTempo(v) { seq.bpm = v; $('bpm').value = v; $('bpmv').textContent = v; sendSteps(); }
$('play').onclick = () => setRunning(!running);
$('hit').onclick = e => strike(e.shiftKey);
$('bpm').oninput = e => setTempo(+e.target.value);
$('vol').oninput = () => live?.bus && live.bus.gain.setTargetAtTime(volume(), live.ctx.currentTime, .01);
$('zoom').onclick = () => { attack = !attack; $('zoom').setAttribute('aria-pressed', attack); };
$('sounds').append(...Object.entries(eng.presets).map(([id, p]) => el('button', { class: 'btn', 'data-id': id, text: p.name, onclick: () => chooseSound(id) })));
$('listen').append(...[...eng.outputs].reverse().map(([id, , , , label]) => el('option', { value: id, text: label })));
$('listen').onchange = e => { listen = e.target.value; route(); };
for (const id of ['scope', 'spec']) {
  $(id).addEventListener('pointermove', e => { pointer[id] = e.offsetX; });
  $(id).addEventListener('pointerleave', () => { pointer[id] = null; });
}
$('torack').onclick = e => {
  e.preventDefault();
  // Only what the front shows travels. The comparisons are not part of the module.
  const { lock, track, split, ...values } = ctl;
  const own = eng.outputs.map(o => o[0]);
  const rack = { name: 'Cogneuse', rows: 1, hp: 44, ideas: [], items: [{ u: 'clock', id: 'tapage', row: 0, x: 0 }, { u: 'voice', id: 'cogneuse', row: 0, x: 10 }, { u: 'mix', id: 'doseur', row: 0, x: 34 }], ctl: { voice: values, mix: { phones: .68 } },
    cables: [{ a: ['clock', 'a'], b: ['voice', 'trig'], c: 0 }, { a: ['voice', listen], b: ['mix', 'in1L'], c: 5 },
      ...slots.filter(s => own.includes(s.from)).map((s, i) => ({ a: ['voice', s.from], b: ['voice', s.to], c: 2 + i }))] };
  location.href = 'index.html#rack=' + btoa(JSON.stringify(rack)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
};
addEventListener('keydown', e => {
  if (e.code !== 'Space' || e.target.closest('button,input,select,a')) return;
  e.preventDefault();
  if (!e.repeat) strike(e.shiftKey);
});

setTempo(124);
chooseSound('kick');
window.COGNEUSE = { get live() { return live; }, ctl, seq, hits, slots, get running() { return running; }, demos: all };
})();
