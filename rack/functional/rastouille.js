/* Rastouille and its X and J expanders.
   The standalone player page runs in a frame over the module. It draws the panel and runs the firmware engine
   as WebAssembly. This file hides the rest of that page, clocks the engine from the audio clock while the power
   is on, plays its eight outputs through a worklet and feeds it what arrives at the jacks. Signals are in volts.
   The engine runs on the thread of the page, so it answers a jack DELAY later: that is the time the page may be
   held up before the outputs have to wait for it.
   Rastouille X has no engine of its own. Directly right of a Rastouille, the frame of that Rastouille widens
   over it and the engine is told that X is there. Anywhere else X stays a picture.
   J uses the same two CV inputs and four MOD gains, but has its own moving front. */
(() => {
'use strict';
const { clamp, signal } = RACK;
const RATE = 8000;                  // engine samples per second
const DELAY = .032, MAX_DELAY = .1; // seconds from a jack to the outputs. It grows when the outputs keep running dry.
const FREE_RUN = 2;                 // the patch of the page that moves with nothing plugged in
// The modes of a channel and its knobs, as the page numbers them.
const MODE = { LFO: 0, AD: 1, RND: 2, PING: 3, CV: 4 }, KNOB = { RATE: 0, SHAPE: 1, LEVEL: 2, MOD: 3 };
/** One channel of a saved panel, by name. */
const channel = row => ({ rate: row[0], shape: row[1], level: row[2], mod: row[3], mode: row[5] });
const CH = [0, 1, 2, 3];
const INPUTS = ['tr1', 'tr2', 'tr3', 'tr4', 'clk', 'rst', 'cv1', 'cv2', 'cv3', 'cv4', 'cv5', 'cv6'];
const OUTPUTS = ['out1', 'out2', 'out3', 'out4', 'eor1', 'eor2', 'eor3', 'eor4'];
const EDGES = 6;                    // the first inputs are read for rising edges, the others for their voltage

// Jack centres in mm, from drawPanel() and xPanel() of the page. The X panel starts where its slot starts.
const JX = [8.44, 21.31, 34.17, 47.04, 59.91, 72.78], JY = [88.6, 100.1, 111.6];
const jack = (id, x, y, dir, label) => ({ id, x, y, dir, label });
const JACKS = {
  rastouille: [
    ...CH.flatMap(c => [jack(`tr${c + 1}`, JX[c], JY[0], 'in', `TR ${c + 1}`), jack(`cv${c + 1}`, JX[c], JY[1], 'in', `CV ${c + 1}`),
      jack(`out${c + 1}`, JX[c], JY[2], 'out', `OUT ${c + 1}`)]),
    ...CH.map(c => jack(`eor${c + 1}`, JX[4 + (c >> 1)], JY[c & 1], 'out', `EOR ${c + 1}`)),
    jack('clk', JX[4], JY[2], 'in', 'CLK'),
    jack('rst', JX[5], JY[2], 'in', 'RST, restarts a J loop'),
  ],
  'rastouille-x': [jack('cv5', 10.01, 94.25, 'in', 'CV 5'), jack('cv6', 10.01, 111.25, 'in', 'CV 6')],
};

// Only the panel stays. --u is the scale of the rack in px per mm, and the panel is drawn in mm.
const CSS = `
html,body{height:100%;margin:0!important;overflow:hidden;background:#101112}
main{width:auto!important;margin:0!important}
main>:not(.grid),.grid>:not(:first-child),.grid>:first-child>:not(.rack){display:none!important}
.grid{display:block!important}
.rack{display:block!important;height:auto!important}
#panel{height:calc(var(--u,2)*128.5px)!important;margin:0!important;box-shadow:none!important}
.xjack{pointer-events:none}.xplug,.xjack .rim{display:none}`;

// Evaluated inside the page, where its top-level names are in reach.
const BRIDGE = `({
  wasm, value,
  /** The rack clocks the engine. A click on a drawn X jack no longer plugs a pretend cable. */
  take(run) { advance = run; xToggle = () => {}; },
  cv(i, volts) { channels[i].cv = volts; wasm.patch(i, volts, env(i) ? read(i, 4) : read(i, 9)); },
  xcv(i, plugged, volts) {
    xMask = plugged ? xMask | 1 << i : xMask & ~(1 << i);
    xVolts[i] = volts;
    if (this.joy) this.drive(this.joy);
    else wasm.expansion(+xShown, xMask, ...xVolts);
  },
  /** A 5 V normal makes the stick a modulation source without a cable. With a cable, let the firmware
      choose CV5 or CV6. Keep these transient gains out of the saved X knobs and source selectors. */
  joy: null,
  drive(levels) {
    this.joy = levels;
    if (!levels) return sendX();
    wasm.expansion(1, xMask || 1, xMask ? xVolts[0] : 5, xVolts[1]);
    ids.forEach(i => wasm.setMod(i, (levels[i] + 1) / 2, 0));
  },
  /** Show or hide X the way the width buttons of the page do. The engine keeps its state. */
  expand(on) { if (xShown === on) return; cancelKeys(); xShown = on; sendX(); drawPanel(); },
  /** One of the patches of the page, without the cables it pretends: in the rack every jack starts empty.
      Then the panel as a hand left it, when there is a snapshot of that. */
  load(k, panel) {
    const x = xShown;
    preset(k);
    xShown = x; xMask = 0; xVolts.fill(0);
    channels.forEach((c, i) => { c.tr = 0; c.cv = 0; wasm.patch(i, 0, env(i) ? read(i, 4) : read(i, 9)); });
    if (panel) this.restore(panel);
    sendX(); drawPanel();
  },
  /** What a hand can set: the selected channel and, for each channel, the four knobs, the source of MOD, then
      mode, link, CV source, target, depth, setting, reset or hold, shape, its amount, scale, root, octave, degree,
      hysteresis, delay and the notes of the scale. */
  snapshot: () => ({
    sel: selected(),
    ch: ids.map(i => [...channels[i].p.map(v => +v.toFixed(4)), xSource[i], ...[3, 4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 18, 19, 20, 21].map(k => read(i, k))]),
  }),
  /** Set the panel to a snapshot, with the calls the controls of the page make. */
  restore(s) {
    s.ch.forEach(([rate, shape, level, mod, xs, mode, link, source, target, depth, setting, hold, model, amount, ...pitch], i) => {
      channels[i].p = [rate, shape, level, mod];
      xSource[i] = xs;
      wasm.setControl(i, mode, rate, shape, level, 0, target, link, hold, source, setting);
      if (mode !== 4) {
        // The CV source and the depth have no call of their own. EDIT sets them, two pushes apart on the route page.
        wasm.routePage(i);
        wasm.encode(source - read(i, 5), 0);
        wasm.encode(0, 1); wasm.encode(0, 1);
        wasm.encode((depth - read(i, 7)) / 5, 0);
      }
      wasm.choose(i, model, amount, 0);
      const notes = pitch.pop(), root = pitch[1];
      pitch.forEach((v, k) => wasm.pitchControl(i, k, v));
      // A scale of one's own. Its notes are added before the others are taken out: a scale is never empty.
      if (pitch[0] === 12) for (const add of [1, 0]) for (let n = 0; n < 12; n++) {
        if ((read(i, 21) ^ notes) >> n & 1 && (notes >> n & 1) === add) wasm.pitchControl(i, 6, n + root);
      }
    });
    wasm.pitchControl(s.sel, 8, 0);
  },
  mode(i, m) { command(9, m, i); },
  /** Turn a knob of a channel the way a hand on the page does: 0 RATE, 1 SHAPE, 2 LEVEL, 3 MOD. */
  knob(i, j, f) { channels[i].p[j] = f; if (j === 3) sendX(); else wasm.pot(i, j, f); refresh(); plot(); },
  nextMode() { command(9, (read(selected(), 3) + 1) % modes.length); },
  patches: () => [...$('#presets').options].map(o => [+o.value, o.textContent]),
})`;

// One block wraps both processors, because every worklet of the rack shares one scope.
RACK.worklet(`{
const RATE = ${RATE}, EDGES = ${EDGES};
// Plays blocks of engine frames: four voltages and four gates per frame, and the audio time of the first frame.
registerProcessor('rastouille-out', class extends RackProcessor {
  constructor() {
    super();
    this.queue = [];
    this.last = new Float32Array(8);
    this.dry = true;
  }
  message(block) { this.queue.push(block); }
  process(inputs, outputs) {
    const q = this.queue, last = this.last;
    for (let i = 0; i < outputs[0][0].length; i++) {
      const t = currentTime + i / sampleRate;
      // Position in frames within the first block. A frame that starts exactly on a sample belongs to that sample.
      let b = q[0], pos = 0;
      while (b && (pos = (t - b.t) * RATE + 1e-6) >= b.n) { last.set(b.data.subarray(8 * b.n - 8)); q.shift(); b = q[0]; }
      // With no block for this moment the outputs hold. Half a frame of tolerance joins two blocks.
      if (b && pos < -.5) b = null;
      pos = b ? Math.max(0, pos) : 0;
      const k = Math.floor(pos);
      for (let c = 0; c < 8; c++) {
        // A frame is due at the end of its 125 µs. A voltage glides to it, a gate switches on it.
        const from = k ? b.data[8 * k - 8 + c] : last[c];
        outputs[c][0][i] = b && c < 4 ? from + (b.data[8 * k + c] - from) * (pos - k) : from;
      }
    }
    if (q.length) this.dry = false;
    else if (!this.dry) { this.dry = true; this.port.postMessage(0); }
    return this.alive;
  }
});
// Reads twelve jacks: rising edges with their audio time on the first inputs, the voltage 1000 times a second on the others.
// It reports after every block of 128 samples, and that report is the clock of the engine.
registerProcessor('rastouille-in', class extends RackProcessor {
  constructor() {
    super();
    this.high = new Uint8Array(EDGES);
    this.sent = new Float32Array(12);
    this.step = Math.round(sampleRate / 1000);
    this.phase = 0;
  }
  process(inputs) {
    // The audio time up to which the jacks are now known, then input, audio time and volts for each event.
    const events = [currentTime + 128 / sampleRate], high = this.high;
    for (let k = 0; k < EDGES; k++) {
      const x = inputs[k][0];
      if (!x) high[k] = 0;
      // 2.0 V on the way up and 0.8 V on the way down, the thresholds of the bench firmware for CLK and RST.
      for (let i = 0; x && i < x.length; i++) {
        if (!high[k] && x[i] > 2) { high[k] = 1; events.push(k, currentTime + i / sampleRate, x[i]); }
        else if (high[k] && x[i] < .8) high[k] = 0;
      }
    }
    let i = this.phase;
    for (; i < 128; i += this.step) {
      for (let k = EDGES; k < 12; k++) {
        const x = inputs[k][0], v = x ? x[i] : 0;
        if (Math.abs(v - this.sent[k]) > .0005) { this.sent[k] = v; events.push(k, currentTime + i / sampleRate, v); }
      }
    }
    this.phase = i - 128;
    this.port.postMessage(events);
    return this.alive;
  }
});
}`);

// ---------------------------------------------------------------- Rastouille

/** A saved panel that restore() can take: four channels of 21 numbers. */
const whole = s => Number.isInteger(s?.sel) && s.sel >= 0 && s.sel < 4 && Array.isArray(s.ch) && s.ch.length === 4
  && s.ch.every(c => Array.isArray(c) && c.length === 21 && c.every(Number.isFinite));

function mount(api) {
  if (api.mod.id !== 'rastouille') return null;    // X is drawn by the Rastouille it touches
  const { el: frame, ready } = RACK.embed('rastouille', { css: CSS });
  const plug = new Array(12).fill(false), volts = new Float32Array(12), edge = new Uint8Array(EDGES);
  const stats = { delay: DELAY, dry: 0 };
  let page = null, root = null, io = null, events = [], live = false, next = 0, dried = 0, since = 0;
  let joyAt = 0;
  let kept = '', timer = 0, gone = false;          // the panel as it was last saved or loaded
  let editing = 0, asks = 0;                       // the next look at what was asked of the panel, and how many there were

  /** What the engine reads on a voltage input: 0 V with nothing plugged in, and the converter stops at ±10.24 V. */
  const reading = k => plug[k] ? clamp(volts[k], -10.24, 10.24) : 0;
  function feed(k) {
    if (!page || k < EDGES) return;
    if (k < 10) page.cv(k - EDGES, reading(k));
    else page.xcv(k - 10, plug[k], reading(k));
  }

  /** Run the engine for n samples. The first one reads the jacks as they were at audio time `from`. data takes eight values per sample. */
  function run(n, from, data) {
    const { wasm, value } = page;
    const stick = live && api.expander('rastouille-j')?.view;
    for (let s = 0; s < n; s++) {
      const t = from + s / RATE;
      edge.fill(0);
      while (events.length && events[0].t <= t) {
        const e = events.shift();
        if (e.k < EDGES) edge[e.k] = 1;
        else { volts[e.k] = e.v; feed(e.k); }
      }
      // An empty TR jack takes the nearest patched TR above it, and CLK when there is none.
      let trig = plug[4] && edge[4];
      if (stick && (trig || (plug[5] && edge[5]) || t >= joyAt || joyAt > t + .01)) {
        // Step J on the worklet timeline independently of LCD redraws.
        stick.audioFrame(t, trig, plug[5] && edge[5]);
        joyAt = t + .004 - 1e-8;
      }
      for (const i of CH) {
        if (plug[i]) trig = edge[i];
        value[i] = wasm.sample(i, +trig);
        if (!data) continue;
        data[8 * s + i] = value[i];
        // The gate the page flashes on the EOR plates: 5 ms when a quantized channel changes note.
        data[8 * s + 4 + i] = wasm.state(i, 26) ? 5 : 0;
      }
    }
  }
  /** With the power off the page clocks the engine from the screen, and nothing is plugged in. */
  function idle(n, preload) {
    if (live && !preload) return;
    if (!live) {
      for (const e of events) if (e.k >= EDGES) volts[e.k] = e.v;
      events = [];
    }
    run(n, -1, null);
  }
  /** With the power on. The jacks are known up to audio time `to`: compute what the outputs play until `delay` after that. */
  function pump(to) {
    const until = to + stats.delay;
    if (Math.abs(until - next) > 1) next = to;     // the first block, or the page stood still for a long while
    const n = Math.floor((until - next) * RATE + 1e-6);
    if (n < 1) return;
    const data = new Float32Array(8 * n);
    run(n, next - stats.delay, data);
    io.out.port.postMessage({ t: next, n, data }, [data.buffer]);
    next += n / RATE;
  }

  /** The two worklets live as long as the front, so that rebuilding the cables does not interrupt the outputs.
      They are two nodes because a cable from an output back to an input must not close a loop in the audio graph. */
  function nodes(ctx) {
    if (io?.ctx === ctx) return io;
    close();
    next = -9;
    const inp = new AudioWorkletNode(ctx, 'rastouille-in', { numberOfInputs: 12, numberOfOutputs: 0, ...signal.mono });
    const out = new AudioWorkletNode(ctx, 'rastouille-out', { numberOfInputs: 0, numberOfOutputs: 8, outputChannelCount: new Array(8).fill(1) });
    // Chrome does not run a source whose outputs lead nowhere. An analyser pulls it, with no way to the speakers.
    const sink = new AnalyserNode(ctx, { fftSize: 32 });
    out.connect(sink, 0);
    inp.port.onmessage = ({ data }) => {
      for (let i = 1; i < data.length; i += 3) events.push({ k: data[i], t: data[i + 1], v: data[i + 2] });
      if (data.length > 4) events.sort((a, b) => a.t - b.t);
      if (live && page) pump(data[0]);
    };
    out.port.onmessage = () => {
      if (!live) return;
      // The page was held up for longer than the delay, by a change of cables for example, and the outputs
      // waited for it. Now and then that does no harm. Eight times in a second means that this machine works
      // in bigger steps than the delay.
      stats.dry++;
      const now = ctx.currentTime;
      if (now - since > 1) { since = now; dried = 0; }
      if (++dried === 8) stats.delay = Math.min(MAX_DELAY, stats.delay * 1.5);
    };
    return io = { ctx, inp, out, sink };
  }
  function close() {
    if (!io) return;
    signal.release(io.inp);
    signal.release(io.out);
    io = null;
  }

  function connect(ctx) {
    const { inp, out, sink } = nodes(ctx), ins = {}, outs = {}, extra = {};
    INPUTS.forEach((id, k) => { (k < 10 ? ins : extra)[id] = new GainNode(ctx, signal.mono); (ins[id] || extra[id]).connect(inp, 0, k); });
    OUTPUTS.forEach((id, k) => { outs[id] = new GainNode(ctx, signal.mono); out.connect(outs[id], k); });
    live = true;
    return {
      in: ins, out: outs, stats,
      /** The jacks of Rastouille X or J. Its engine object hands them to the rack. */
      expander: extra,
      plugged(id, on) { const k = INPUTS.indexOf(id); plug[k] = on; feed(k); },
      dispose() {
        live = false;
        for (const g of [...Object.values(ins), ...Object.values(extra), ...Object.values(outs)]) g.disconnect();
        out.disconnect();
        out.connect(sink, 0);
        // Until the rack says otherwise, nothing is plugged in.
        plug.fill(false);
        INPUTS.forEach((id, k) => feed(k));
      },
    };
  }

  function layout() {
    const x = api.expander('rastouille-x');
    api.span(x ? x.api.mod.hp * RACK.HP : 0);
    root?.style.setProperty('--u', api.unit);
    page?.expand(!!x);
    const levels = api.expander('rastouille-j')?.view?.levels || null;
    if (page && levels !== page.joy) page.drive(levels);
  }
  // The engine believes a key after 15 ms, so the panel is read a moment after the hand.
  function touched() { clearTimeout(timer); timer = setTimeout(() => { timer = 0; remember(); }, 120); }
  /** Load a patch of the page, then the panel as a hand left it. Loading empties every jack, so each is fed again:
      the power may be on, with cables in them. */
  function load(k, panel) {
    page.load(k, panel);
    if (page.joy) page.drive(page.joy);        // loading took the gains of J away
    INPUTS.forEach((id, i) => feed(i));
    kept = JSON.stringify(page.snapshot());
  }
  /** Keep the panel with the rack once a hand has changed it. */
  function remember() {
    const now = page.snapshot(), next = JSON.stringify(now);
    if (gone || next === kept) return;
    kept = next;
    api.set('panel', now);
  }
  /** What a page that sets the rack up asks of the panel, on top of its patch: { channel: { mode, rate, shape, level, mod } }
      under 'edit'. It is asked until the panel shows it, then forgotten: the panel is kept in its place. A front that
      is closed too early asks again the next time. */
  function edit() {
    const asked = api.get('edit', null);
    if (gone || !asked) return;
    const now = page.snapshot().ch.map(channel);
    let open = false;
    for (const [i, wants] of Object.entries(asked)) for (const [key, value] of Object.entries(wants)) {
      const want = key === 'mode' ? value : clamp(value, 0, 1);
      if (!(key in (now[i] || {})) || Math.abs(now[i][key] - want) < 1e-4) continue;
      open = true;
      if (key === 'mode') page.mode(+i, want); else page.knob(+i, KNOB[key.toUpperCase()], want);
    }
    // The engine takes a mode a moment later. What it has not taken after five seconds it will not take.
    if (open && ++asks < 40) return void (editing = setTimeout(edit, 120));
    api.set('edit', null);
    remember();
  }
  ready.then(win => {
    if (gone) return;
    page = win.eval(BRIDGE);
    root = win.document.documentElement;
    page.take(idle);
    const panel = api.get('panel', null);
    load(api.get('patch', FREE_RUN), whole(panel) ? panel : null);
    edit();
    layout();
    for (const type of ['pointerup', 'keyup', 'click', 'wheel', 'change']) win.addEventListener(type, touched);
    // The mode menu of the page is in the part that is hidden. M steps the selected channel through the five modes.
    win.addEventListener('keydown', e => {
      if (e.key.toLowerCase() === 'm' && !e.repeat && !e.metaKey && !e.ctrlKey && !e.altKey) page.nextMode();
    });
  });

  return {
    el: frame, ready, connect, layout,
    drive(levels) { page?.drive(levels); },
    dispose() { gone = true; clearTimeout(timer); clearTimeout(editing); close(); },
    /** Keep now what a hand changed a moment ago: the rack is about to be closed. */
    flush() { if (timer) { clearTimeout(timer); timer = 0; remember(); } },
    /** Load a patch of the page, by its number in patches(). It is saved with the rack, and the panel starts from it. */
    load(k) {
      api.set('patch', k);
      api.set('panel', null);
      load(k);
    },
    patches: () => page.patches(),
    /** Set the mode of a channel, one of MODE. */
    mode(channel, mode) { page.mode(channel, mode); },
  };
}

RACK.engine('rastouille', {
  hint: 'Rastouille: click its panel, then press M to step the selected channel through its five modes.',
  jacks: m => JACKS[m.id],
  /** For a page that sets a panel up and explains it: the numbers of the modes, one channel of a saved panel by name,
      and the seconds from a jack to the outputs. */
  MODE, channel, delay: DELAY,
  mount,
  audio(api) {
    if (api.mod.id === 'rastouille') return api.view.connect(api.ctx);
    // Rastouille X hands the rack the two jacks its Rastouille keeps for it.
    const host = api.parent()?.audio;
    return host ? { in: host.expander, out: {}, plugged: host.plugged, dispose() {} } : null;
  },
});
})();
