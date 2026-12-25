/* Cogneuse, a study of the architecture described in the manual of the Hexinverter Mutant Machine.
   Two oscillators with a wave scanner and a pitch fall make the body. A clocked noise source makes the grit and
   the click. One trigger fires everything, and one drive stage ends the chain. The front is our own.
   The manual gives the signal path and the jacks. It gives no ranges and no schematic: every constant below
   is our choice. Signals are in volts. cogneuse.html plays the same engine on its own page. */
(() => {
'use strict';
const { hw, sv, signal } = RACK;
const W = 24 * RACK.HP;

// ---------------------------------------------------------------- controls

// Six columns and three rows of knobs. rest is where a double-click puts them back: a plain kick.
const COL = i => 12.21 + 19.5 * i, ROW = [32, 50.6, 69.2];
const KNOBS = [
  ['level1', 0, 0, 'LEVEL 1', .85, 'Level of wave 1, or of what is patched into WAVE 1 IN'],
  ['level2', 1, 0, 'LEVEL 2', .3, 'Level of wave 2'],
  ['scan', 2, 0, 'RATE', .3, 'Scan rate, 0.5 Hz to 4 kHz'],
  ['fall', 3, 0, 'AMOUNT', .6, 'How far the pitch falls after a hit, up to 6 octaves'],
  ['rate', 4, 0, 'RATE', .9, 'Clock of the noise, 2 Hz to 80 kHz'],
  ['grit', 5, 0, 'LEVEL', 0, 'Level of the decaying noise'],
  ['pitch', 0, 1, 'PITCH', .24, 'Pitch of both waves, 16 Hz to 2 kHz'],
  ['spread', 1, 1, 'SPREAD', .5, 'Wave 2 against wave 1, two octaves down to two octaves up'],
  ['scanAmt', 2, 1, 'RATE CV', 0, 'How much SCAN CV moves the scan rate'],
  ['fallTime', 3, 1, 'TIME', .34, 'How long the pitch falls, 3 ms to 0.6 s'],
  ['rateAmt', 4, 1, 'RATE CV', 0, 'How much GRIT CV moves the noise clock'],
  ['click', 5, 1, 'CLICK', .35, 'Level of the short click at the start of a hit'],
  ['pitchAmt', 0, 2, 'PITCH CV', 0, 'How much PITCH moves both waves'],
  ['decay', 1, 2, 'DECAY', .6, 'Decay of the body, 8 ms to 1.5 s'],
  ['drive', 3, 2, 'DRIVE', .2, 'Overdrive on the finished sound'],
  ['gritDecay', 4, 2, 'DECAY', .4, 'Decay of the noise, 5 ms to 0.9 s'],
  ['gritIn', 5, 2, 'SOURCE', .8, 'Level into the grit: the noise, or what is patched into GRIT IN'],
];
const REST = Object.fromEntries(KNOBS.map(([id, , , , rest]) => [id, rest]));
const SLOT = i => 8.01 + 10.59 * i, HIGH = 93, LOW = 108.3;
// The order is the order of the inputs and outputs of the worklet.
const INPUTS = [
  ['trig', 0, HIGH, 'TRIG', 'Trigger'], ['accent', 1, HIGH, 'ACCENT', 'Accent'], ['pitch', 2, HIGH, 'PITCH', 'Pitch CV'],
  ['wavein', 3, HIGH, 'WAVE 1 IN', 'Wave 1 in'], ['scancv', 4, HIGH, 'SCAN CV', 'Scan rate CV'], ['gate', 5, HIGH, 'SCAN ON', 'Scan gate'],
  ['clockin', 6, HIGH, 'CLOCK IN', 'Scan clock in'], ['falltime', 7, HIGH, 'FALL DEC', 'Fall time CV'], ['bodydec', 8, HIGH, 'BODY DEC', 'Body decay CV'],
  ['gritdec', 9, HIGH, 'GRIT DEC', 'Grit decay CV'], ['alldec', 10, HIGH, 'ALL DEC', 'All decays CV'],
  ['gritcv', 1, LOW, 'GRIT CV', 'Grit rate CV'], ['gritin', 2, LOW, 'GRIT IN', 'Grit in'],
];
const OUTPUTS = [
  ['wave1', 3, LOW, 'WAVE 1', 'Wave 1'], ['wave2', 4, LOW, 'WAVE 2', 'Wave 2'], ['waves', 5, LOW, 'WAVES', 'Both waves, before the decay'],
  ['clock', 6, LOW, 'CLOCK', 'Scan clock'], ['falling', 7, LOW, 'FALL', 'Pitch fall envelope'], ['noise', 8, LOW, 'NOISE', 'Noise'],
  ['out', 10, LOW, 'OUT', 'Out'],
];
// Switches and waves. lock, track and split are not on the front: the study page uses them to compare.
const STATE = { wave1: 0, wave2: 0, scanOn: 'off', scan2: 'on', lock: false, track: false, split: false };

// ---------------------------------------------------------------- sound

RACK.worklet(`
{
const TAU = 2 * Math.PI, OS = 4;                 // the voice runs at four times the sample rate
const STEP = 16;                                // knobs and decays are worked out every sixteenth sample
const KNOBS = ${JSON.stringify(Object.keys(REST))};
const IN = ${JSON.stringify(INPUTS.map(j => j[0]))}, SPLIT = IN.length;

/** Eighth-order Butterworth low-pass, before every fourth sample is kept. */
class Decimator {
  constructor() {
    const w = TAU * Math.min(19000, .4 * sampleRate) / (OS * sampleRate), c = Math.cos(w);
    this.k = Float64Array.from([.5098, .60134, .89998, 2.56292].flatMap(q => {
      const a = Math.sin(w) / (2 * q), n = 1 + a;
      return [(1 - c) / 2 / n, -2 * c / n, (1 - a) / n];
    }));
    this.z = new Float64Array(8);
  }
  run(x) {
    const z = this.z, k = this.k;
    for (let i = 0, j = 0; i < 8; i += 2, j += 3) {
      const bx = k[j] * x, y = bx + z[i];
      z[i] = 2 * bx - k[j + 1] * y + z[i + 1];
      z[i + 1] = bx - k[j + 2] * y;
      x = y;
    }
    return x;
  }
}
/** A capacitor charged through a small resistor and emptied through a large one. */
class Hit {
  constructor() { this.v = 0; this.up = false; this.goal = 0; }
  fire(goal) { this.goal = goal; this.up = true; }
  run(keep) {
    if (this.up) {
      this.v += (this.goal * 1.05 - this.v) * .13;
      if (this.v >= this.goal) { this.v = this.goal; this.up = false; }
    } else this.v *= keep;
    return this.v;
  }
}
/** The corner of a square, rounded over one sample on each side. */
const corner = (p, d) => p < d ? (p /= d, p + p - p * p - 1) : p > 1 - d ? (p = (p - 1) / d, p * p + p + p + 1) : 0;
/** Sine, triangle or square at phase p, from the same triangle core. All three rise through zero at p = 0. */
function wave(kind, p, d) {
  if (kind === 2) return .8 * ((p < .5 ? 1 : -1) + corner(p, d) - corner((p + .5) % 1, d));
  const t = p < .25 ? 4 * p : p < .75 ? 2 - 4 * p : 4 * p - 4;
  return kind ? t : t * (1.5 - .5 * t * t);      // the sine is a rounded triangle, with a little third harmonic
}

registerProcessor('cogneuse', class extends RackProcessor {
  constructor({ processorOptions: o }) {
    super();
    this.set = { ...o.ctl };
    this.k = KNOBS.map(id => this.set[id]);      // knobs, smoothed
    this.w = [this.set.wave1, this.set.wave2];
    this.plug = Object.fromEntries(IN.map(id => [id, false]));
    this.p = [0, .31]; this.drift = [0, 0]; this.wander = [0, 0];
    this.body = new Hit(); this.fall = new Hit(); this.grit = new Hit(); this.click = new Hit();
    this.high = { trig: false, clock: false, split: false };
    this.listen = 0; this.accent = 0; this.pressed = 0;
    this.sp = 0;                                  // phase of the scan clock
    this.reg = 0x2ACE1; this.np = 0; this.nv = 1; // the noise: a 23-bit shift register
    this.lpG = 0; this.lpC = 0; this.dc = 0; this.dx = 0;
    this.was = [0, 0];                            // last samples of the two audio inputs
    this.dec = Array.from({ length: 5 }, () => new Decimator());
    this.count = 0; this.top = 0;
    this.stepG = 1 - Math.exp(-TAU * 160 / (OS * sampleRate));
    this.stepC = 1 - Math.exp(-TAU * 2200 / (OS * sampleRate));
  }
  message(m) {
    if ('plug' in m) this.plug[m.plug] = m.yes;
    else if ('strike' in m) this.pressed = m.strike;
    else { this.set[m.k] = m.v; if (m.k === 'wave1') this.w[0] = m.v; if (m.k === 'wave2') this.w[1] = m.v; }
  }
  tickScan() {
    this.w[0] = (this.w[0] + 1) % 3;
    if (this.set.scan2 !== 'off') this.w[1] = (this.w[1] + 1) % 3;
  }
  hit(frame, noise) {
    const loud = .7 + .3 * this.accent;
    if (noise !== 'only') {
      this.body.fire(loud); this.fall.fire(1);
      if (this.set.lock) this.p[0] = this.p[1] = 0;
      this.port.postMessage({ hit: (currentFrame + frame) / sampleRate });
    }
    if (noise) { this.grit.fire(loud); this.click.fire(loud); }
  }
  process(inputs, outputs) {
    const { k, set, plug, w, p } = this, fs = sampleRate, os = OS * fs, n = outputs[0][0].length;
    const ch = IN.map(id => inputs[IN.indexOf(id)][0]), splitIn = inputs[SPLIT][0];
    const at = (jack, i) => jack ? jack[i] : 0;
    const [oW1, oW2, oWs, oClk, oFall, oNoise, oOut] = outputs.map(o => o[0]);
    const slow = 1 - Math.exp(-STEP / (.005 * fs)), goal = KNOBS.map(id => set[id]);
    const [inTrig, inAccent, inPitch, inWave, inScan, inGate, inClock, inFall, inBody, inGrit, inAll, inRate, inNoise] = ch;
    const [D0, D1, D2, D3, D4] = this.dec, free = !plug.clockin, extWave = plug.wavein, extNoise = plug.gritin;
    let level1, level2, scan, fall, rate, pitch, scanAmt, rateAmt, pitchAmt, det, a1, a2, aG, aC, aS, g, bias, still, kBody, kFall, kGrit;
    const kClick = Math.exp(-1 / (.0025 * fs));
    const tau = (lo, hi, x) => Math.exp(-1 / (lo * (hi / lo) ** Math.min(1, Math.max(0, x)) * fs));
    for (let v = 0; v < 2; v++) {                 // the oscillators wander by a few cents, each on its own
      this.wander[v] += (Math.random() - .5) * .0012 - this.wander[v] * .002;
      this.drift[v] += (this.wander[v] - this.drift[v]) * .05;
    }
    for (let i = 0; i < n; i++) {
      if (i % STEP === 0) {
        for (let j = 0; j < k.length; j++) k[j] += (goal[j] - k[j]) * slow;
        let spread, grit, fallTime, click, decay, drive, gritDecay, gritIn;
        [level1, level2, scan, fall, rate, grit, pitch, spread, scanAmt, fallTime, rateAmt, click, pitchAmt, decay, drive, gritDecay, gritIn] = k;
        const x = 2 * spread - 1;
        det = 2 * (.25 * x + .75 * x * x * x);
        a1 = level1 * level1; a2 = level2 * level2; aG = 1.3 * grit * grit; aC = 1.8 * click * click; aS = 1.25 * gritIn * gritIn;
        g = .8 * 2 ** (4.2 * drive); bias = .15 * drive; still = Math.tanh(bias);
        // One volt of CV moves a decay by a fifth of its knob.
        const all = at(inAll, i) / 5;
        kBody = tau(.008, 1.5, decay + all + at(inBody, i) / 5);
        kFall = tau(.003, .6, fallTime + all + at(inFall, i) / 5);
        kGrit = tau(.005, .9, gritDecay + all + at(inGrit, i) / 5);
      }
      // Trigger. The accent is read for 1 ms, because its gate may come a moment after the trigger.
      const accent = Math.min(1, Math.max(0, at(inAccent, i) / 5));
      let go = false;
      const v = at(inTrig, i);
      if (!this.high.trig && v > 1.5) { this.high.trig = go = true; this.accent = accent; }
      else if (this.high.trig && v < .7) this.high.trig = false;
      if (this.pressed) { go = true; this.accent = this.pressed > 1 ? 1 : 0; this.pressed = 0; }
      if (go) { this.listen = .001 * fs; this.hit(i, !set.split); }
      else if (this.listen > 0) {
        this.listen--;
        if (accent > this.accent + .01) {
          this.accent = accent;
          for (const e of set.split ? [this.body] : [this.body, this.grit, this.click]) e.fire(.7 + .3 * accent);
        }
      }
      if (set.split) {
        const s = splitIn ? splitIn[i] : 0;
        if (!this.high.split && s > 1.5) { this.high.split = true; this.hit(i, 'only'); }
        else if (this.high.split && s < .7) this.high.split = false;
      }

      const eBody = this.body.run(kBody), eFall = this.fall.run(kFall), eGrit = this.grit.run(kGrit), eClick = this.click.run(kClick);

      // Pitch. The input is not tuned: about 1.1 octaves per volt with its knob full up, and flatter as it rises.
      const pv = at(inPitch, i), bend = set.track ? pv : pitchAmt * 1.12 * pv * (1 - .025 * Math.abs(pv));
      const oct = 7 * pitch + bend + 6 * fall * fall * eFall;
      const f1 = Math.min(12000, 16 * 2 ** (oct + this.drift[0])), f2 = Math.min(12000, 16 * 2 ** (oct + det + this.drift[1]));
      const d1 = f1 / os, d2 = f2 / os;

      // Scanner
      const on = set.scanOn !== 'off' || at(inGate, i) > 1.5;
      const ds = Math.min(20000, .5 * 2 ** (13 * scan + scanAmt * at(inScan, i))) / os;
      if (!free) {
        const c = at(inClock, i), up = this.high.clock ? c > .7 : c > 1.5;
        if (up && !this.high.clock && on) this.tickScan();
        this.high.clock = up;
      }

      const dn = Math.min(90000, 2 * 2 ** (15.3 * rate + rateAmt * at(inRate, i))) / os;
      const wi = at(inWave, i) / 5, gi = at(inNoise, i) / 5, wi0 = this.was[0], gi0 = this.was[1];
      let y0, y1, y2, y3, y4;
      for (let s = 1; s <= OS; s++) {
        p[0] += d1; if (p[0] >= 1) p[0] -= 1;
        p[1] += d2; if (p[1] >= 1) p[1] -= 1;
        if (free && (this.sp += ds) >= 1) { this.sp -= 1; if (on) this.tickScan(); }
        const u1 = wave(w[0], p[0], d1), u2 = wave(w[1], p[1], d2);
        const waves = a1 * (extWave ? wi0 + (wi - wi0) * s / OS : u1) + a2 * u2;
        for (this.np += dn; this.np >= 1; this.np--) {
          const bit = (this.reg ^ this.reg >> 5) & 1;
          this.reg = this.reg >> 1 | bit << 22;
          this.nv = bit ? 1 : -1;
        }
        // The grit and the click share a source, each behind its own high-pass.
        const src = aS * (extNoise ? gi0 + (gi - gi0) * s / OS : this.nv);
        this.lpG += (src - this.lpG) * this.stepG;
        this.lpC += (src - this.lpC) * this.stepC;
        const mix = waves * eBody + (src - this.lpG) * aG * eGrit + (src - this.lpC) * aC * eClick;
        const o = Math.tanh(g * mix + bias) - still;
        y0 = D0.run(5 * u1); y1 = D1.run(5 * u2); y2 = D2.run(4 * waves); y3 = D3.run(4 * this.nv); y4 = D4.run(6.5 * o);
      }
      this.was[0] = wi; this.was[1] = gi;
      this.dc = y4 - this.dx + this.dc * (1 - TAU * 6 / fs); this.dx = y4;
      oW1[i] = y0; oW2[i] = y1; oWs[i] = y2; oNoise[i] = y3; oOut[i] = this.dc;
      oClk[i] = (!free ? this.high.clock : this.sp < .5) ? 5 : 0;
      oFall[i] = 5 * eFall;
      this.top = Math.max(this.top, Math.abs(this.dc));
    }
    // The lights, 30 times a second.
    if ((this.count += n) >= fs / 30) {
      this.count = 0;
      this.port.postMessage({ w: [w[0], w[1]], clock: oClk[n - 1] > 1, noise: this.nv > 0, body: this.body.v, level: this.top });
      this.top = 0;
    }
    return this.alive;
  }
});
}`);

function audio(api) {
  const ctx = api.ctx, ctl = {};
  for (const [k, v] of Object.entries({ ...REST, ...STATE })) ctl[k] = api.get(k, v);
  if (ctl.scanOn === 'temp') ctl.scanOn = 'off';        // held by hand
  const node = new AudioWorkletNode(ctx, 'cogneuse', {
    numberOfInputs: INPUTS.length + 1, numberOfOutputs: OUTPUTS.length, outputChannelCount: OUTPUTS.map(() => 1),
    ...signal.mono, processorOptions: { ctl },
  });
  const ins = {}, outs = {};
  // An output may be patched back into an input. A loop needs a DelayNode somewhere, or a browser may silence it.
  // At 0 s it adds nothing outside a loop, and one block of 128 samples inside one.
  [...INPUTS.map(j => j[0]), 'split'].forEach((id, i) => (ins[id] = new DelayNode(ctx, { delayTime: 0, maxDelayTime: .01, ...signal.mono })).connect(node, 0, i));
  OUTPUTS.forEach(([id], i) => node.connect(outs[id] = new GainNode(ctx, signal.mono), i));
  // Without a listener at its end the browser may leave the voice asleep, and its scan clock with it.
  const awake = new GainNode(ctx, { gain: 0 });
  outs.out.connect(awake).connect(ctx.destination);
  const self = {
    in: ins, out: outs, onhit: null,
    set(k, v) { if (k in ctl) node.port.postMessage({ k, v }); },
    plugged(jack, yes) { node.port.postMessage({ plug: jack, yes }); },
    strike(accent) { node.port.postMessage({ strike: accent ? 2 : 1 }); },
    dispose() {
      node.port.onmessage = null;
      signal.release(node);
      for (const g of [...Object.values(ins), ...Object.values(outs), awake]) g.disconnect();
    },
  };
  node.port.onmessage = ({ data }) => { if ('hit' in data) self.onhit?.(data.hit); else api.view?.show(data); };
  return self;
}

// ---------------------------------------------------------------- front

const GOLD = '#f2c168', WHITE = '#f7f5eb', BLACK = '#101112';
const FONT = '"DIN Condensed","DIN Alternate","Bahnschrift","Roboto Condensed","Arial Narrow",sans-serif';
const GLYPH = ['M-1.5 0C-1-2.2-.5-2.2 0 0S1 2.2 1.5 0', 'M-1.5 0L-.75-1.3L.75 1.3L1.5 0', 'M-1.5 1.1V-1.1H0V1.1H1.5V-1.1'];
// The mark of the family, drawn to the dimensions in PANEL-STYLE.md.
const mark = c => sv('g', {},
  // In three parts, so that the full stop keeps its room.
  [['MODUL', -8.25, 7.1], ['.', -.95, .7], ['ARCORE', -.1, 8.35]].map(([s, x, w]) => sv('text', { x: c + x, y: 121.95, textLength: w, 'font-family': FONT, 'font-weight': 700, 'font-size': 3.45, fill: WHITE, text: s })),
  [119.45, 120.8, 122.15].map(y => sv('circle', { cx: c - 10.35, cy: y, r: .49, fill: GOLD })),
  sv('path', { d: `M${c + 9.55} 121.1h1.75l1.2-1.2`, fill: 'none', stroke: GOLD, 'stroke-width': .27 }),
  sv('circle', { cx: c + 12.85, cy: 119.54, r: .48, fill: 'none', stroke: GOLD, 'stroke-width': .27 }));

function mount(api) {
  // A label clears the lines of the drawing behind it.
  const text = (x, y, s, o = {}) => sv('text', { x, y, text: s, 'text-anchor': 'middle', 'font-family': FONT, 'font-weight': 700, 'font-size': 3.3,
    'letter-spacing': .12, fill: WHITE, stroke: BLACK, 'stroke-width': 1.7, 'stroke-linejoin': 'round', 'paint-order': 'stroke', ...o });
  const svg = hw.svg(W), clear = (x, y, r) => sv('circle', { cx: x, cy: y, r, fill: BLACK });
  svg.style.userSelect = 'none';
  svg.append(sv('rect', { width: W, height: 128.5, fill: BLACK }));

  // The drawing: the shock of a hit, spreading over the panel from the strike key.
  const key = [SLOT(0), LOW], waves = sv('g', { fill: 'none', stroke: GOLD, 'pointer-events': 'none' });
  const id = 'cogneuse-' + Math.random().toString(36).slice(2, 8);
  svg.append(sv('defs', {}, sv('clipPath', { id }, sv('rect', { x: 1, y: 13.5, width: W - 2, height: 103.8 }))));
  waves.setAttribute('clip-path', `url(#${id})`);
  const rings = [];
  for (let r = 9, i = 0; r < 150; i++) {
    const c = sv('circle', { cx: key[0], cy: key[1], r, 'stroke-width': .2 });
    rings.push([c, r]);
    waves.append(c);
    // They crowd at each beat, then spread out again.
    r += 1.5 + 2.6 * (.5 - .5 * Math.cos(r / 5.2));
  }
  for (const [c, r] of rings) c.setAttribute('stroke-opacity', .8 - .5 * Math.min(1, r / 140));
  const shake = level => { waves.style.opacity = .5 + .5 * Math.round(8 * level) / 8; };
  shake(0);
  svg.append(waves);

  for (const y of [3, 125.5]) for (const x of [7.45, W - 7.45]) svg.append(hw.screw(x, y));
  svg.append(text(W / 2, 9.6, 'COGNEUSE', { 'font-size': 8, 'letter-spacing': .5 }));
  // Sections
  for (const [a, b, name] of [[0, 1, 'BODY'], [2, 2, 'SCAN'], [3, 3, 'FALL'], [4, 5, 'GRIT']]) {
    const x0 = COL(a) - 8.2, x1 = COL(b) + 8.2;
    svg.append(sv('path', { d: `M${x0} 18.4V16.2H${x1}V18.4`, fill: 'none', stroke: GOLD, 'stroke-width': .3 }),
      text((x0 + x1) / 2, 17.4, name, { fill: GOLD, 'font-size': 4, 'letter-spacing': .3, 'stroke-width': 2.6 }));
  }

  for (const [k, c, r, label, reset, title] of KNOBS) {
    const x = COL(c), y = ROW[r], big = k === 'drive';
    svg.append(clear(x, y, 7.2));
    if (big) svg.append(sv('circle', { cx: x, cy: y, r: 7.3, fill: 'none', stroke: GOLD, 'stroke-width': .3 }), sv('circle', { cx: x, cy: y, r: 7.9, fill: 'none', stroke: GOLD, 'stroke-width': .3 }));
    for (let i = 0; i <= 10; i++) {
      const a = (-150 + 30 * i) * Math.PI / 180, r0 = 6.1, r1 = i % 5 ? 6.6 : 7;
      svg.append(sv('path', { d: `M${x + r0 * Math.sin(a)} ${y - r0 * Math.cos(a)}L${x + r1 * Math.sin(a)} ${y - r1 * Math.cos(a)}`, stroke: WHITE, 'stroke-width': .22 }));
    }
    const knob = hw.knob({ x, y, r: 5.4, value: api.get(k, reset), reset, onchange: v => api.set(k, v), title: `${title} · drag up or down, double-click to reset` }).el;
    knob.setAttribute('data-c', k);
    svg.append(knob, text(x, y + 10.4, label, big ? { fill: GOLD } : {}));
  }

  // The three waves of each oscillator, with a key that steps through them.
  let shown = [api.get('wave1', 0), api.get('wave2', 0)];
  const glyphs = [0, 1].map(v => {
    const x = COL(v), y = 22.3;
    svg.append(sv('rect', { x: x - 8.4, y: y - 2.3, width: 16.8, height: 4.6, fill: BLACK }));
    const key = sv('g', { transform: `translate(${x - 6.4} ${y})`, style: 'cursor:pointer', 'data-c': 'wave' + (v + 1) },
      sv('title', { text: `Wave ${v + 1}: sine, triangle, square` }),
      sv('circle', { r: 2.9, fill: 'transparent' }), sv('circle', { r: 2, fill: 'url(#hw-steel)', stroke: '#626763', 'stroke-width': .15 }), sv('circle', { r: 1.45, fill: '#e9e7dc', stroke: '#8d938f', 'stroke-width': .1 }));
    key.addEventListener('pointerdown', e => {
      e.preventDefault(); e.stopPropagation();
      shown[v] = (shown[v] + 1) % 3;
      api.set('wave' + (v + 1), shown[v]);
      light();
    });
    svg.append(key);
    return GLYPH.map((d, i) => {
      const g = sv('path', { d, transform: `translate(${x - 1.3 + 4.4 * i} ${y})`, fill: 'none', stroke: GOLD, 'stroke-width': .5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
      svg.append(g);
      return g;
    });
  });
  const light = () => glyphs.forEach((row, v) => row.forEach((g, i) => g.setAttribute('stroke-opacity', i === shown[v] ? 1 : .22)));
  light();

  // Scan switches. The lower side is held by hand.
  for (const [k, dx, label, title] of [['scanOn', -4.9, 'ON', 'Scan both waves · click for on or off, hold the lower half to scan while you hold'],
    ['scan2', 4.9, 'WAVE 2', 'Let the scanner step wave 2 as well · click for on or off']]) {
    const x = COL(2) + dx;
    svg.append(clear(x, ROW[2], 5));
    const part = hw.toggle({ x, y: ROW[2], state: api.get(k, STATE[k]) === 'on' ? 'on' : 'off', title, onchange: s => api.set(k, s) }).el;
    part.setAttribute('data-c', k);
    svg.append(part, text(x, ROW[2] + 10.4, label));
  }

  // Jacks. A gold tab marks an output.
  for (const [k, i, y, label] of OUTPUTS) {
    const x = SLOT(i), main = k === 'out';
    svg.append(sv('rect', { x: x - 4.9, y: y - 9.1, width: 9.8, height: 14.4, rx: .8, fill: GOLD }),
      text(x, y - 5.6, label, { fill: BLACK, stroke: 'none', 'font-size': main ? 3.9 : 3 }), hw.jack(x, y));
  }
  for (const [, i, y, label] of INPUTS) svg.append(clear(SLOT(i), y, 4.9), hw.jack(SLOT(i), y), text(SLOT(i), y - 5.9, label, { 'font-size': 3 }));
  const clockLight = hw.led(COL(2), ROW[2] - 5.2), noiseLight = hw.led(SLOT(9), LOW - 7), outLight = hw.led(SLOT(9), LOW);
  svg.append(clear(SLOT(9), LOW - 3.5, 5.2), clockLight.el, noiseLight.el, outLight.el, text(SLOT(9), LOW - 3, 'NOISE', { 'font-size': 2.3 }), text(SLOT(9), LOW + 4, 'LEVEL', { 'font-size': 2.3 }));

  // The strike key. Shift adds the accent.
  const cap = sv('circle', { r: 4, fill: '#e9e7dc', stroke: '#8d938f', 'stroke-width': .25 });
  const strike = sv('g', { transform: `translate(${key.join(' ')})`, style: 'cursor:pointer;touch-action:none', 'data-c': 'strike' },
    sv('title', { text: 'Strike · hold Shift for an accent' }), sv('circle', { r: 5.4, fill: BLACK, stroke: GOLD, 'stroke-width': .5 }),
    sv('circle', { r: 4.6, fill: 'url(#hw-steel)' }), cap);
  strike.addEventListener('pointerdown', e => {
    e.preventDefault(); e.stopPropagation();
    api.audio?.strike(e.shiftKey);
    cap.setAttribute('r', 3.7);
    addEventListener('pointerup', () => cap.setAttribute('r', 4), { once: true });
  });
  svg.append(strike, text(key[0], LOW - 6.6, 'STRIKE', { fill: GOLD, 'font-size': 3 }), mark(W / 2));

  return {
    el: svg,
    /** What the voice says about itself, 30 times a second. */
    show(s) {
      if (s.w[0] !== shown[0] || s.w[1] !== shown[1]) { shown = s.w; light(); }
      clockLight.set(s.clock ? 'green' : null);
      noiseLight.set(s.noise ? 'green' : null);
      outLight.set(s.level > 6 ? 'red' : s.level > .05 ? 'green' : null, Math.sqrt(s.level / 6));
      shake(s.body);
    },
    idle() { shake(0); for (const l of [clockLight, noiseLight, outLight]) l.set(null); },
  };
}

// ---------------------------------------------------------------- sounds to start from

// Only what differs from the plain kick. text says what to notice.
const PRESETS = {
  kick: { name: 'Kick', text: 'A sine with a fast fall and a click. The starting point of the front.', ctl: {} },
  boom: { name: 'Long boom', text: 'A slow decay, two waves almost in tune, and drive.',
    ctl: { pitch: .2, spread: .56, level2: .7, decay: .86, fall: .42, fallTime: .5, drive: .55, click: .2 } },
  snare: { name: 'Snare', text: 'Two waves apart for the shell, noise near white for the wires.',
    ctl: { pitch: .5, spread: .73, level1: .72, level2: .62, wave1: 1, decay: .46, fall: .36, fallTime: .22, grit: .8, gritDecay: .66, rate: .97, click: .6, drive: .28 } },
  rim: { name: 'Rim', text: 'Everything short. The click does most of the work.',
    ctl: { pitch: .72, spread: .86, level1: .7, level2: .6, wave1: 1, wave2: 2, decay: .13, fall: .2, fallTime: .1, click: .75, rate: .92, drive: .35 } },
  tom: { name: 'Tom', text: 'A slower fall with less range. The noise is the stick.',
    ctl: { pitch: .37, wave1: 1, level2: .5, spread: .62, decay: .7, fall: .34, fallTime: .62, click: .3, grit: .28, gritDecay: .3, rate: .78 } },
  metal: { name: 'Scanned metal', text: 'The scanner runs at audio rate: its clock rings against the pitch.',
    ctl: { pitch: .6, spread: .8, level2: .8, decay: .62, fall: .12, scanOn: 'on', scan: .86, click: .5, drive: .3, wave2: 2 } },
  hat: { name: 'Cheap hat', text: 'Noise alone, with the clock turned down until it whistles.',
    ctl: { level1: 0, level2: 0, grit: .85, gritDecay: .42, rate: .86, click: .7, drive: .1 } },
  crunch: { name: 'Slow crunch', text: 'The noise clock is so slow that you hear each step.',
    ctl: { pitch: .3, decay: .5, grit: .95, gritDecay: .85, rate: .55, click: .2, drive: .6 } },
  arp: { name: 'Wave steps', text: 'The scanner walks through the waves, one after another, while the pitch stays.',
    ctl: { pitch: .52, spread: .74, level2: .7, decay: .9, fall: 0, click: 0, scanOn: 'on', scan: .34, wave2: 1, drive: .3 } },
};

const exampleName = 'Cogneuse · Kick and scanned snare';
function example() {
  const compact = innerWidth < 1260, preset = k => ({ ...PRESETS[k].ctl });
  const rows = compact ? [[['clock', 'tapage', 0], ['kick', 'cogneuse', 10]], [['mix', 'doseur', 0], ['snare', 'cogneuse', 10]]]
    : [[['clock', 'tapage', 0], ['kick', 'cogneuse', 10], ['snare', 'cogneuse', 34], ['mix', 'doseur', 58]]];
  return {
    name: exampleName, rows: rows.length, hp: compact ? 34 : 68,
    items: rows.flatMap((list, row) => list.map(([u, id, x]) => ({ u, id, x, row }))),
    // A kick on every beat, the snare on every other one, an accent on each bar of four.
    ctl: { clock: { ratios: ['×1', '÷2', '÷4', '×24', '×3', '÷2', '÷4', '÷8', '÷16', '3:2', '5:4', '7:4'] },
      kick: preset('kick'), snare: { ...preset('snare'), scanOn: 'on', scan: .5, scanAmt: .8 }, mix: { vol1: .8, vol2: .74, phones: .68 } },
    cables: [
      { a: ['clock', 'a'], b: ['kick', 'trig'], c: 0 }, { a: ['clock', 'b'], b: ['snare', 'trig'], c: 1 },
      { a: ['snare', 'falling'], b: ['snare', 'scancv'], c: 4 }, { a: ['clock', 'c'], b: ['kick', 'accent'], c: 3 },
      { a: ['kick', 'out'], b: ['mix', 'in1L'], c: 5 }, { a: ['snare', 'out'], b: ['mix', 'in2L'], c: 6 },
    ],
  };
}

RACK.engine('cogneuse', {
  width: () => W,
  jacks: () => [...INPUTS.map(j => [...j, 'in']), ...OUTPUTS.map(j => [...j, 'out'])].map(([id, i, y, , label, dir]) => ({ id, x: SLOT(i), y, dir, label })),
  hint: 'Cogneuse: a gold tab marks an output. Press STRIKE to hear it without a cable, with Shift for the accent. Its study page has sounds to start from.',
  mount, audio, example, exampleName,
  presets: PRESETS, defaults: { ...REST, ...STATE }, inputs: INPUTS, outputs: OUTPUTS,
});
})();
