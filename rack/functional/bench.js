/* The instruments of a bench: a source of test signals and a scope.
   They are not modules of the collection. modules.html puts one of each beside the module it shows, and they are
   patched with cables like anything else in a rack. Their fronts are drawn here, with no picture. Signals are in volts. */
(() => {
'use strict';
const { hw, el, sv, clamp, signal, PH } = RACK;

const BLUE = '#52a9ff';                                         // the colour of bench gear
const CABLE = [0, 3, 2, 5];                                     // channels 1 to 4 of the scope, among the cable colours
const TRACE = CABLE.map(i => RACK.COLORS[i]);                   // a trace has the colour of the cable that feeds it
const HIGH = 5;                                                 // volts of a gate and of a clock pulse
const PULSE = .002;                                             // seconds of a trigger

// Outside the library: only a page that builds a bench puts them in a rack.
const GEAR = {
  'bench-source': { name: 'Source', hp: 12, desc: 'Bench instrument: an oscillator, noise, a clock, a gate button and a voltage.' },
  'bench-scope': { name: 'Scope', hp: 24, desc: 'Bench instrument: four traces, with the levels and the frequency of each.' },
};
for (const [id, m] of Object.entries(GEAR)) RACK.module({ id, ...m, collection: 'bench', stage: 'bench', engine: 'bench', drawn: true });

// ---------------------------------------------------------------- lettering and small controls

const label = (x, y, text, { size = 2.5, fill = '#c9c6bb', anchor = 'middle', font = 'mono', weight = 600 } = {}) => sv('text', {
  x, y, fill, 'text-anchor': anchor, text,
  style: `font:${weight} ${size}px var(--${font});letter-spacing:.04em;pointer-events:none`,
});
/** The front all bench gear shares: graphite, a blue line under the name. */
function front(width, name) {
  const svg = hw.svg(width);
  svg.append(
    sv('rect', { width, height: PH, fill: '#14161a' }),
    sv('rect', { x: .25, y: .25, width: width - .5, height: PH - .5, fill: 'none', stroke: '#2b2f36', 'stroke-width': .5 }),
    label(12, 5.4, name, { size: 5.4, anchor: 'start', font: 'din', weight: 700, fill: '#f3efe4' }),
    label(width - 12, 4.6, 'BENCH', { size: 2.3, anchor: 'end', fill: BLUE }),
    sv('path', { d: `M5 9.4H${width - 5}`, stroke: BLUE, 'stroke-width': .35 }));
  for (const y of [3, 125.5]) for (const x of [7.45, width - 7.45]) svg.append(hw.screw(x, y));
  return svg;
}
const section = (svg, y, width, name) => svg.append(
  label(5, y, name, { size: 2.3, anchor: 'start', fill: '#8a93a3' }),
  sv('path', { d: `M${6.5 + name.length * 1.62} ${y - .8}H${width - 5}`, stroke: '#2b2f36', 'stroke-width': .3 }));

/** A row of keys, one of them lit. options: [id, text or the path of a glyph in a box of 8 by 4]. */
function picker({ x, y, w, options, value, title, onchange }) {
  const h = 5.4, each = w / options.length, keys = new Map();
  const g = sv('g', { style: 'cursor:pointer' }, sv('title', { text: title }));
  const light = v => {
    for (const [id, k] of keys) {
      const on = id === v;
      k.box.setAttribute('fill', on ? BLUE : '#1d2026');
      k.mark.setAttribute(k.glyph ? 'stroke' : 'fill', on ? '#0d0f12' : '#aab0bb');
    }
  };
  options.forEach(([id, text], i) => {
    const glyph = text.startsWith('M'), cx = x + each * (i + .5);
    const box = sv('rect', { x: x + each * i + .3, y, width: each - .6, height: h, rx: .9, stroke: '#3a3f48', 'stroke-width': .2 });
    const mark = glyph
      ? sv('path', { d: text, transform: `translate(${cx - 4} ${y + h / 2 - 2})`, fill: 'none', 'stroke-width': .5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' })
      : label(cx, y + h / 2 + .95, text, { size: 2.5 });
    const key = sv('g', { 'data-o': id }, box, mark);
    key.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); light(id); onchange(id); });
    keys.set(id, { box, mark, glyph });
    g.append(key);
  });
  light(value);
  return g;
}

/** A knob with its name above and what it is set to below, or beside it. law: { to(rotation), from(value), show(value) }. */
function dial(svg, { x, y, name, law, value, rest, title, beside, onchange }) {
  const shown = beside ? label(x + 8.5, y + 1, law.show(value), { size: 2.9, fill: '#f3efe4', anchor: 'start' })
    : label(x, y + 10, law.show(value), { size: 2.6, fill: '#f3efe4' });
  const knob = hw.knob({
    x, y, r: 5, value: law.from(value), reset: law.from(rest), title: `${title} · drag up or down, Shift for fine, double-click to reset`,
    onchange(r) { const v = law.to(r); shown.textContent = law.show(v); onchange(v); },
  });
  svg.append(label(x, y - 7.4, name, { size: 2.2, fill: '#8a93a3' }), knob.el, shown);
}

/** A number with so many decimals. What rounds to zero has no sign. */
const fix = (v, digits) => { const text = Math.abs(v).toFixed(digits); return (v < 0 && +text ? '−' : '') + text; };
const hertz = hz => hz >= 1000 ? `${fix(hz / 1000, 2)} kHz` : hz >= 100 ? `${fix(hz, 0)} Hz` : hz >= 10 ? `${fix(hz, 1)} Hz` : `${fix(hz, 2)} Hz`;
const signed = v => `${v < -.004 ? '−' : v > .004 ? '+' : ''}${Math.abs(v).toFixed(2)} V`;
/** A straight law between two values, and one in equal ratios. */
const linear = (lo, hi, show) => ({ to: r => lo + (hi - lo) * r, from: v => (v - lo) / (hi - lo), show });
const ratio = (lo, hi, show) => ({ to: r => lo * (hi / lo) ** r, from: v => Math.log(v / lo) / Math.log(hi / lo), show });
/** A knob that clicks through a list. */
const stepped = (list, show) => ({ to: r => list[Math.round(r * (list.length - 1))], from: v => Math.max(0, list.indexOf(v)) / (list.length - 1), show });

// ---------------------------------------------------------------- source

const SOURCE = {
  rest: { hz: 220, level: 5, offset: 0, shape: 'sine', bpm: 120, clock: 'trig', cv: 0 },
  law: {
    hz: ratio(.05, 5000, hertz),
    level: linear(0, 10, v => `±${v.toFixed(2)} V`),
    offset: linear(-10, 10, signed),
    bpm: linear(30, 300, v => `${v.toFixed(1)} BPM`),
    cv: linear(-10, 10, signed),
  },
  jacks: [['osc', 'Oscillator'], ['noise', 'Noise, ±5 V'], ['clock', 'Clock'], ['gate', 'Gate button'], ['cv', 'Voltage']]
    .map(([id, name], i) => ({ id, x: 7.48 + 11.5 * i, y: 114.5, dir: 'out', label: name })),
  shapes: [['sine', 'M0 2C1.3 -1.2 2.7 -1.2 4 2S6.7 5.2 8 2'], ['tri', 'M0 2L2 0L6 4L8 2'], ['saw', 'M0 4L4 0V4L8 0V4'], ['square', 'M0 4V0H4V4H8V0']],
};

RACK.worklet(`{
const TAU = 2 * Math.PI;
// The step a saw or a square makes, rounded over one sample each side so that it does not alias.
const blep = (t, dt) => t < dt ? (t /= dt, t + t - t * t - 1) : t > 1 - dt ? (t = (t - 1) / dt, t * t + t + t + 1) : 0;
const SHAPE = {
  sine: t => Math.sin(TAU * t),
  tri: t => 1 - 4 * Math.abs((t + .25) % 1 - .5),
  saw: (t, dt) => 2 * t - 1 - blep(t, dt),
  square: (t, dt) => (t < .5 ? 1 : -1) + blep(t, dt) - blep((t + .5) % 1, dt),
};
// Outputs: oscillator, noise, clock, gate, voltage.
registerProcessor('bench-source', class extends RackProcessor {
  static get parameterDescriptors() {
    return ['hz', 'level', 'offset', 'bpm', 'cv', 'gate'].map(name => ({ name, defaultValue: 0, automationRate: 'k-rate' }));
  }
  constructor(options) {
    super();
    Object.assign(this, options.processorOptions);      // shape, clock, high: volts, pulse: frames
    this.phase = 0;
    this.beat = 0;
    this.since = 0;                                     // frames since the clock last rose
  }
  message(data) { Object.assign(this, data); }
  process(inputs, outputs, p) {
    const osc = outputs[0][0], noise = outputs[1][0], clock = outputs[2][0], gate = outputs[3][0], cv = outputs[4][0];
    const dt = Math.min(.45, p.hz[0] / sampleRate), shape = SHAPE[this.shape], level = p.level[0], offset = p.offset[0];
    const step = p.bpm[0] / 60 / sampleRate * (this.clock === 'x24' ? 24 : 1), half = this.clock === 'gate';
    for (let i = 0; i < osc.length; i++) {
      osc[i] = offset + level * shape(this.phase, dt);
      if ((this.phase += dt) >= 1) this.phase -= 1;
      noise[i] = 10 * Math.random() - 5;
      clock[i] = (half ? this.beat < .5 : this.since < this.pulse) ? this.high : 0;
      this.since++;
      if ((this.beat += step) >= 1) { this.beat -= 1; this.since = 0; }
    }
    gate.fill(p.gate[0] > .5 ? this.high : 0);
    cv.fill(p.cv[0]);
    return this.alive;
  }
});
}`);

function sourceFront(api) {
  const W = api.width, svg = front(W, 'SOURCE'), get = k => api.get(k, SOURCE.rest[k]);
  const knob = (k, x, y, name, title, beside) => dial(svg, { x, y, name, title, beside, law: SOURCE.law[k], value: get(k), rest: SOURCE.rest[k], onchange: v => api.set(k, v) });

  section(svg, 15, W, 'OSC');
  knob('hz', 11, 28.5, 'FREQ', 'Frequency, 0.05 Hz to 5 kHz');
  knob('level', 30.48, 28.5, 'LEVEL', 'Peak level, 0 to 10 V');
  knob('offset', 49.96, 28.5, 'OFFSET', 'Voltage added to the wave');
  svg.append(picker({ x: 5, y: 42.5, w: W - 10, options: SOURCE.shapes, value: get('shape'), title: 'Wave', onchange: v => api.set('shape', v) }));

  section(svg, 54.5, W, 'CLOCK');
  knob('bpm', 11, 68, 'TEMPO', 'Tempo, 30 to 300 BPM', true);
  svg.append(picker({ x: 19, y: 72, w: W - 24, options: [['trig', 'TRIG'], ['gate', 'GATE'], ['x24', '×24']], value: get('clock'),
    title: 'TRIG: a 2 ms pulse on each beat. GATE: high for half of each beat. ×24: 24 pulses per beat.', onchange: v => api.set('clock', v) }));

  section(svg, 83.5, W, 'CV · GATE');
  knob('cv', 11, 96, 'CV', 'A steady voltage, −10 to +10 V', true);
  // A gate that lasts as long as the button is held.
  const cap = sv('circle', { r: 3.6, fill: '#c7372b', stroke: '#5d1711', 'stroke-width': .3 });
  const push = sv('g', { transform: 'translate(49.96 96)', style: 'cursor:pointer;touch-action:none', 'data-c': 'gate' },
    sv('title', { text: 'Hold for a 5 V gate' }), sv('circle', { r: 5, fill: '#1d2026', stroke: '#3a3f48', 'stroke-width': .25 }), cap);
  const press = on => { cap.setAttribute('fill', on ? '#ff6a55' : '#c7372b'); cap.setAttribute('r', on ? 3.3 : 3.6); api.set('gate', on ? 1 : 0); };
  push.addEventListener('pointerdown', e => {
    e.preventDefault(); e.stopPropagation();
    push.setPointerCapture(e.pointerId);
    press(true);
    const up = () => { press(false); push.removeEventListener('pointerup', up); push.removeEventListener('pointercancel', up); };
    push.addEventListener('pointerup', up);
    push.addEventListener('pointercancel', up);
  });
  svg.append(label(49.96, 88.6, 'GATE', { size: 2.2, fill: '#8a93a3' }), push);

  for (const j of SOURCE.jacks) svg.append(label(j.x, j.y - 6.6, j.id.toUpperCase(), { size: 2.2 }), hw.jack(j.x, j.y));
  return { el: svg };
}

function sourceAudio(api) {
  const ctx = api.ctx, get = k => api.get(k, SOURCE.rest[k]), params = ['hz', 'level', 'offset', 'bpm', 'cv'];
  const node = new AudioWorkletNode(ctx, 'bench-source', {
    numberOfInputs: 0, numberOfOutputs: 5, outputChannelCount: [1, 1, 1, 1, 1],
    parameterData: Object.fromEntries(params.map(k => [k, get(k)])),
    processorOptions: { shape: get('shape'), clock: get('clock'), high: HIGH, pulse: Math.round(PULSE * ctx.sampleRate) },
  });
  // It must run with no cable in its jacks: the clock keeps its beat.
  const awake = new GainNode(ctx, { gain: 0 });
  node.connect(awake).connect(ctx.destination);
  const outs = Object.fromEntries(SOURCE.jacks.map((j, i) => [j.id, node.connect(new GainNode(ctx, signal.mono), i)]));
  return {
    in: {}, out: outs,
    set(key, value) {
      const p = node.parameters.get(key);
      if (!p) return node.port.postMessage({ [key]: value });
      // The gate is a switch. A knob glides for a few milliseconds, so a turn makes no steps.
      if (key === 'gate') p.setValueAtTime(value, ctx.currentTime);
      else p.setTargetAtTime(value, ctx.currentTime, .004);
    },
    dispose() { signal.release(node); awake.disconnect(); for (const o of Object.values(outs)) o.disconnect(); },
  };
}

// ---------------------------------------------------------------- scope

const SCOPE = {
  rest: { time: 2, volts: 2, lanes: 'over' },
  times: [.1, .2, .5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000],      // ms per division
  volts: [.1, .2, .5, 1, 2, 5],                                              // volts per division
  jacks: [1, 2, 3, 4].map((n, i) => ({ id: `ch${n}`, x: 76 + 12.6 * i, y: 112.5, dir: 'in', label: `Channel ${n}`, color: CABLE[i] })),
  screen: { x: 5, y: 12.5, w: 111.92, h: 70 },
  divs: [10, 8],
  roll: .5,                     // a screen wider than this many seconds scrolls. A narrower one waits for a rising edge.
};
SCOPE.law = {
  time: stepped(SCOPE.times, ms => ms >= 1000 ? `${ms / 1000} s/div` : `${ms} ms/div`),
  volts: stepped(SCOPE.volts, v => `${v} V/div`),
};

RACK.worklet(`
// Four inputs. A narrow screen is a frame of samples around a rising edge of the first patched channel, and a wide
// one scrolls: the lowest and highest sample of each column, as they come. Every channel is measured all the time.
registerProcessor('bench-scope', class extends RackProcessor {
  constructor() {
    super();
    this.size = 1 << 16;
    this.ring = [0, 1, 2, 3].map(() => new Float32Array(this.size));
    this.at = 0;                                        // samples taken so far
    this.stat = [0, 1, 2, 3].map(() => ({ lo: 1e9, hi: -1e9, past: [], mid: 0, hys: 1e9, up: false, prev: -1, sum: 0, n: 0, hz: 0, last: 0 }));
    this.patched = [false, false, false, false];
    this.message({ span: .02, cols: 400, source: -1 });
  }
  message(d) {
    // A channel whose cable comes or goes counts its periods from nothing: the edge before is of another signal.
    d.patched?.forEach((on, c) => { if (on !== this.patched[c]) Object.assign(this.stat[c], { prev: -1, sum: 0, n: 0, hz: 0 }); });
    Object.assign(this, d);                             // span: seconds across the screen, cols, patched, source: the channel that triggers
    this.width = Math.max(8, Math.round(this.span * sampleRate));
    this.rolling = this.span > ${SCOPE.roll};
    this.period = Math.round(Math.min(2, Math.max(.25, this.span)) * sampleRate);
    this.count = 0;
    this.armed = this.at; this.below = false; this.end = -1; this.sent = 0;
    this.bucket = this.width / this.cols; this.fill = 0; this.lo = [1e9, 1e9, 1e9, 1e9]; this.hi = [-1e9, -1e9, -1e9, -1e9];
    this.pending = [[], [], [], []];
  }
  /** The last width samples before frame end, as they are or as the two ends of each column. */
  frame(end) {
    const w = this.width, raw = w <= 2 * this.cols, mask = this.size - 1;
    return { raw, data: this.ring.map(ring => {
      const out = new Float32Array(raw ? w : 2 * this.cols);
      for (let i = 0; raw && i < w; i++) out[i] = ring[end - w + i & mask];
      for (let c = 0, i = 0; !raw && c < this.cols; c++) {
        let lo = 1e9, hi = -1e9;
        for (const stop = Math.floor((c + 1) * w / this.cols); i < stop; i++) { const v = ring[end - w + i & mask]; if (v < lo) lo = v; if (v > hi) hi = v; }
        out[2 * c] = lo; out[2 * c + 1] = hi;
      }
      return out;
    }) };
  }
  process(inputs) {
    const n = 128, mask = this.size - 1, trig = this.stat[this.source];
    for (let c = 0; c < 4; c++) {
      const x = inputs[c][0], ring = this.ring[c], s = this.stat[c];
      for (let i = 0; i < n; i++) {
        const v = x ? x[i] : 0;
        ring[this.at + i & mask] = v;
        if (v < s.lo) s.lo = v;
        if (v > s.hi) s.hi = v;
        // One period from each rise through the middle to the next, a tenth of the swing clear of it.
        if (!s.up && v > s.mid + s.hys) {
          s.up = true;
          if (s.prev >= 0) { s.sum += this.at + i - s.prev; s.n++; }
          s.prev = this.at + i;
        } else if (s.up && v < s.mid - s.hys) s.up = false;
      }
    }
    if (this.source < 0) {
      // Nothing is patched: there is nothing to show.
    } else if (this.rolling) {
      for (let i = 0; i < n; i++) {
        for (let c = 0; c < 4; c++) { const v = this.ring[c][this.at + i & mask]; if (v < this.lo[c]) this.lo[c] = v; if (v > this.hi[c]) this.hi[c] = v; }
        if (++this.fill < this.bucket) continue;
        this.fill -= this.bucket;
        for (let c = 0; c < 4; c++) { this.pending[c].push(this.lo[c], this.hi[c]); this.lo[c] = 1e9; this.hi[c] = -1e9; }
      }
      if (this.pending[0].length && this.at - this.sent > sampleRate / 40) {
        this.sent = this.at;
        this.port.postMessage({ roll: this.pending.map(p => Float32Array.from(p)) });
        this.pending = [[], [], [], []];
      }
    } else {
      // The edge sits one division from the left. Without an edge for a while, show what is there.
      const w = this.width, lead = Math.round(w / 10), wait = Math.max(w, sampleRate / 10);
      for (let i = 0; i < n && this.end < 0 && this.at + i >= this.armed; i++) {
        const v = this.ring[this.source][this.at + i & mask];
        if (!this.below && v < trig.mid - trig.hys) this.below = true;
        else if (this.below && v >= trig.mid) this.end = this.at + i - lead + w;
        else if (this.at + i - this.armed > wait) this.end = this.at + i;
      }
      if (this.end >= 0 && this.at + n >= this.end) {
        const frame = this.frame(this.end);
        this.port.postMessage({ frame }, frame.data.map(a => a.buffer));
        // Thirty frames a second are enough for the eye.
        this.armed = Math.max(this.at + n, this.end - w + Math.round(sampleRate / 30));
        this.below = false; this.end = -1;
      }
    }
    this.at += n;
    if ((this.count += n) >= this.period) {
      this.count = 0;
      this.port.postMessage({ stats: this.stat.map(s => {
        if (s.n) { s.hz = s.n * sampleRate / s.sum; s.last = this.at; }
        // After a silence the next period starts at the next rise, not at the last one before the silence.
        else if (s.hz && this.at - s.last > (2.5 / s.hz + 1) * sampleRate) { s.hz = 0; s.prev = -1; }
        // A slow pulse is not in every period: the levels are those of the last three.
        if (s.past.push(s.lo, s.hi) > 6) s.past.splice(0, 2);
        let lo = 1e9, hi = -1e9;
        for (let i = 0; i < s.past.length; i += 2) { lo = Math.min(lo, s.past[i]); hi = Math.max(hi, s.past[i + 1]); }
        const swing = hi - lo;
        Object.assign(s, { mid: (hi + lo) / 2, hys: swing > .002 ? swing / 10 : 1e9, lo: 1e9, hi: -1e9, sum: 0, n: 0 });
        return { lo, hi, hz: s.hz };
      }) });
    }
    return this.alive;
  }
});`);

function scopeFront(api) {
  const W = api.width, svg = front(W, 'SCOPE'), S = SCOPE.screen, get = k => api.get(k, SCOPE.rest[k]);
  const canvas = el('canvas', { style: `position:absolute;left:${100 * S.x / W}%;top:${100 * S.y / PH}%;width:${100 * S.w / W}%;height:${100 * S.h / PH}%;background:#060807` });
  const box = el('div', { style: 'position:absolute;inset:0' }, svg, canvas);
  svg.setAttribute('style', 'position:absolute;inset:0;width:100%;height:100%;overflow:visible');
  svg.append(sv('rect', { x: S.x - .6, y: S.y - .6, width: S.w + 1.2, height: S.h + 1.2, rx: 1, fill: '#060807', stroke: '#3a3f48', 'stroke-width': .35 }));

  // What each channel reads, under the screen.
  const cells = SCOPE.jacks.map((j, i) => {
    const x = S.x + i * S.w / 4 + 1;
    const lines = [0, 1, 2].map(k => label(x, 91.6 + 3.6 * k, '', { size: 2.5, anchor: 'start', fill: '#d9d6cb' }));
    svg.append(label(x, 87.8, `CH${i + 1}`, { size: 2.5, anchor: 'start', fill: TRACE[i] }), ...lines);
    return lines;
  });

  const view = {
    el: box, canvas, patched: [false, false, false, false], stats: null, send: null,
    time: get('time'), volts: get('volts'), lanes: get('lanes'),
    run: 'run',                 // or 'hold'. It is of the screen, and is not kept with the rack
    off: true,                  // no sound runs
    data: null,                 // { raw, traces: four arrays } for a frame, or the columns of a screen that scrolls
    stale: false,               // HOLD keeps a screen that is no longer what RUN would draw
    hint: '',                   // what the screen says while it has nothing to draw
    dirty: true,
    get span() { return view.time * SCOPE.divs[0] / 1000; },
    get rolling() { return view.span > SCOPE.roll; },
    layout() {
      const r = canvas.getBoundingClientRect(), k = devicePixelRatio || 1;
      const w = Math.max(40, Math.round(r.width * k)), h = Math.max(30, Math.round(r.height * k));
      if (w !== canvas.width || h !== canvas.height) { canvas.width = w; canvas.height = h; view.tell(); }
      view.dirty = true;
      draw();
    },
    /** Tell the audio thread what the screen needs. The screen starts again, unless HOLD keeps it until RUN. */
    tell() {
      view.cols = Math.max(100, Math.round(canvas.width / (devicePixelRatio || 1)));
      if (view.run === 'hold') view.stale = true; else view.clear();
      view.send?.({ span: view.span, cols: view.cols, patched: view.patched, source: view.patched.indexOf(true) });
      view.dirty = true;
    },
    clear() {
      view.stale = false;
      view.data = view.rolling ? { roll: true, traces: [0, 1, 2, 3].map(() => new Float32Array(2 * view.cols).fill(NaN)) } : null;
    },
    take(d) {
      if (d.stats) { view.stats = d.stats; return readout(); }
      if (view.run === 'hold') return;
      if (d.frame && !view.rolling) view.data = { raw: d.frame.raw, traces: d.frame.data };
      else if (d.roll && view.data?.roll) {
        d.roll.forEach((fresh, c) => {
          const t = view.data.traces[c], n = Math.min(fresh.length, t.length);
          t.copyWithin(0, n);
          t.set(fresh.subarray(fresh.length - n), t.length - n);
        });
      } else return;
      view.dirty = true;
    },
    tick() { if (view.dirty && !document.hidden) draw(); },
    /** The power went off: nothing is read any more, and the screen is empty, held or not. */
    idle() { view.off = true; view.stats = null; view.tell(); view.clear(); readout(); draw(); },
  };

  function readout() {
    const s = view.stats, ref = s && view.patched[0] ? s[0].hi - s[0].lo : 0;
    cells.forEach((lines, c) => {
      const m = s && view.patched[c] ? s[c] : null, swing = m ? m.hi - m.lo : 0;
      const even = m && Math.abs(m.hi + m.lo) < .02 * swing + .005;
      const text = !m ? ['—', '', ''] : swing < .005 ? [`${fix(m.hi, 2)} V`, 'steady', ''] : [
        even ? `±${(swing / 2).toFixed(2)} V` : `${fix(m.lo, 2)} to ${fix(m.hi, 2)} V`,
        m.hz ? hertz(m.hz) : '',
        // A slow one counts by the minute, as a clock does. A fast one compares with channel 1, peak to peak.
        m.hz && m.hz < 20 ? `${(60 * m.hz).toFixed(m.hz < 5 ? 1 : 0)} a minute`
          : c && ref > .005 && swing > 0 ? `${fix(20 * Math.log10(swing / ref), 1)} dB re CH1` : '',
      ];
      lines.forEach((line, k) => { if (line.textContent !== text[k]) line.textContent = text[k]; });
    });
  }

  function draw() {
    view.dirty = false;
    const g = canvas.getContext('2d'), w = canvas.width, h = canvas.height, k = devicePixelRatio || 1, [nx, ny] = SCOPE.divs;
    g.fillStyle = '#060807';
    g.fillRect(0, 0, w, h);
    g.lineWidth = 1;
    for (let i = 1; i < nx; i++) { g.strokeStyle = i === nx / 2 ? '#2c3a35' : '#17201d'; g.beginPath(); g.moveTo(Math.round(i * w / nx) + .5, 0); g.lineTo(Math.round(i * w / nx) + .5, h); g.stroke(); }
    for (let i = 1; i < ny; i++) { g.strokeStyle = i === ny / 2 ? '#2c3a35' : '#17201d'; g.beginPath(); g.moveTo(0, Math.round(i * h / ny) + .5); g.lineTo(w, Math.round(i * h / ny) + .5); g.stroke(); }
    const on = view.patched.map((p, c) => p ? c : -1).filter(c => c >= 0), lanes = view.lanes === 'stack' ? on.length : 1;
    // Nothing to draw yet: no frame, or a scrolling screen whose newest column is still empty.
    view.hint = view.data && !(view.data.roll && Number.isNaN(view.data.traces[0].at(-1))) ? ''
      : view.off ? 'power is off' : on.length ? 'waiting for a signal' : 'patch a jack into CH1';
    if (view.hint) {
      g.fillStyle = '#5c6a64';
      g.font = `${Math.round(11 * k)}px ui-monospace,Menlo,monospace`;
      g.textAlign = 'center';
      g.fillText(view.hint, w / 2, h / 2 - 6 * k);
      return;
    }
    g.lineWidth = Math.max(1, 1.4 * k);
    g.lineJoin = 'round';
    on.forEach((c, lane) => {
      // Stacked, each channel has a lane of its own. A division is as many volts either way.
      const zero = lanes > 1 ? h * (lane + .5) / lanes : h / 2, perVolt = h / ny / view.volts;
      const y = v => zero - v * perVolt, t = view.data.traces[c];
      g.strokeStyle = TRACE[c];
      g.fillStyle = TRACE[c];
      g.fillRect(0, zero - k, 5 * k, 2 * k);
      g.beginPath();
      let pen = false;
      if (view.data.raw) {
        for (let i = 0; i < t.length; i++) { const px = i * w / (t.length - 1); if (pen) g.lineTo(px, y(t[i])); else g.moveTo(px, y(t[i])); pen = true; }
      } else {
        const cols = t.length / 2;
        for (let i = 0; i < cols; i++) {
          const lo = t[2 * i], hi = t[2 * i + 1], px = (i + .5) * w / cols;
          if (Number.isNaN(lo)) { pen = false; continue; }
          if (pen) g.lineTo(px, y(lo)); else g.moveTo(px, y(lo));
          g.lineTo(px, y(hi));
          pen = true;
        }
      }
      g.stroke();
    });
  }

  const knob = (k, x, name, title) => dial(svg, { x, y: 110.4, name, title, law: SCOPE.law[k], value: get(k), rest: SCOPE.rest[k],
    onchange(v) { if (v === view[k]) return; view[k] = v; api.set(k, v); if (k === 'time') view.tell(); view.dirty = true; draw(); } });
  knob('time', 14, 'TIME', 'Time across one division');
  knob('volts', 33, 'VOLTS', 'Volts up one division');
  const key = (k, y, options, title, onchange) => svg.append(picker({ x: 44.5, y, w: 23, options, value: view[k], title,
    onchange(v) { view[k] = v; onchange(v); view.dirty = true; draw(); } }));
  key('lanes', 104.4, [['over', 'OVER'], ['stack', 'STACK']], 'OVER: every trace around the same zero. STACK: a lane for each channel.', v => api.set('lanes', v));
  key('run', 111.4, [['run', 'RUN'], ['hold', 'HOLD']], 'HOLD keeps the screen as it is', v => { if (v === 'run' && view.stale) view.clear(); });
  SCOPE.jacks.forEach((j, i) => svg.append(
    sv('circle', { cx: j.x, cy: j.y, r: 5.2, fill: 'none', stroke: TRACE[i], 'stroke-width': .5 }),
    label(j.x, j.y - 7, `CH${i + 1}`, { size: 2.3, fill: TRACE[i] }), hw.jack(j.x, j.y)));
  readout();
  return view;
}

function scopeAudio(api) {
  const ctx = api.ctx, view = api.view;
  const node = new AudioWorkletNode(ctx, 'bench-scope', { numberOfInputs: 4, numberOfOutputs: 0, ...signal.mono });
  const ins = Object.fromEntries(SCOPE.jacks.map((j, i) => { const g = new GainNode(ctx, signal.mono); g.connect(node, 0, i); return [j.id, g]; }));
  node.port.onmessage = ({ data }) => view.take(data);
  view.send = data => node.port.postMessage(data);
  view.off = false;
  view.tell();
  return {
    in: ins, out: {},
    /** What each channel last read: { lo, hi, hz } in volts and hertz. Null before the first reading. */
    get stats() { return view.stats; },
    plugged(jack, yes) {
      const c = SCOPE.jacks.findIndex(j => j.id === jack);
      if (view.patched[c] === yes) return;
      view.patched[c] = yes;
      view.tell();
    },
    tick: view.tick,
    dispose() { node.port.onmessage = null; view.send = null; signal.release(node); for (const g of Object.values(ins)) g.disconnect(); },
  };
}

RACK.engine('bench', {
  jacks: m => (m.id === 'bench-source' ? SOURCE : SCOPE).jacks,
  mount: api => api.mod.id === 'bench-source' ? sourceFront(api) : scopeFront(api),
  audio: api => api.mod.id === 'bench-source' ? sourceAudio(api) : scopeAudio(api),
  /** The instruments, for the page that builds a bench. */
  modules: GEAR,
});
})();
