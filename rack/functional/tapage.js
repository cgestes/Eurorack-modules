/* Tapage and Nocturne, the master clock and its expander.
   The fronts are the pair page of the clock branch (clocks/Nocturne/Nocturne.html), in one frame that belongs to Tapage
   and grows over a Nocturne placed on its right. The page keeps its transport, its screen and its keys. The engine
   gives it the time, which is the audio clock while the power is on. It reads the edges of the next half second from
   a copy of the transport, as the page's own monitor did, and hands them to a worklet that makes the pulses on the
   jacks. Signals are in volts.

   What it uses inside the page: t, DEFAULTS, RATIOS, LENGTHS, DURATIONS, now, ext, selected, when, bars, sync(), act(),
   edge(), outputs(), trigger(), lockTempo(), pickOutput(), clampBpm(), and the elements #rack, #exp, #extBpm and
   #cv0 to #cv2. */
(() => {
'use strict';
const { signal, embed, HP } = RACK;

const HIGH = 5;                 // volts
const PULSE = .002;             // seconds: the 2 ms that the README and the hardware notes plan for every trigger
const AHEAD = .5;               // seconds of edges written on the jacks before the page reaches them: it may hang that long
const LEAD = .025;              // seconds the jacks run behind the page, so a key pressed now is still ahead of the sound
const LATE = .1;                // an edge found later than this is dropped, unless it is a start: the tab was asleep
const GAP = .25;                // seconds without a pulse on CLK before the clock is internal again
const PX = 8;                   // the page is laid out at 8 px per mm, then scaled to the slot
const RUN = 3, RESET = 4;       // their places among the page's ten jacks
const WIDTH = { tapage: 50.5, nocturne: 40.3 };   // panels, mm

// Tapage: two rows of five, the second and fourth columns raised. The order is the page's JACKS.
const CLOCK = ['A', 'B', 'C', 'RUN', 'RESET', 'D', 'E', 'F', 'BAR', 'PTN'].map((name, i) => ({
  id: name.toLowerCase(), dir: 'out', x: 5.65 + 9.8 * (i % 5), y: (i < 5 ? 97.5 : 112.5) - 6.5 * (i % 5 % 2),
  label: { RUN: 'Run gate', RESET: 'Reset', BAR: 'Bar', PTN: 'Pattern' }[name] || `Clock ${name}`,
}));
// Nocturne: five rows of three, from clocks/Nocturne/hardware/geometry_n.py. Nine inputs, then G to L.
const NIGHT = [['clk', 'Clock, 24 PPQN'], ['reset', 'Reset'], ['run', 'Run gate'], ['tap', 'Tap tempo'], ['minus', '−1 BPM'], ['plus', '+1 BPM'],
  ['tempo', 'Tempo CV'], ['bars', 'Bars CV'], ['ramp', 'Ramp CV'], ...[...'GHIJKL'].map(c => [c.toLowerCase(), `Clock ${c}`])]
  .map(([id, label], i) => ({ id, label, dir: i < 9 ? 'in' : 'out', x: [6.45, 20.95, 33.85][i % 3], y: [26, 44, 65, 87, 107][Math.floor(i / 3)] }));

// Only the two fronts, flat, at 8 px per mm in the corner of the frame. layout() scales them to their slots.
// The screen's magnifier and the clicks that stand for a patched input are off: the rack has cables.
const CSS = `
html,body{height:100%;overflow:hidden;background:none}
body:before,aside{display:none}
body>.noise{visibility:hidden}
main{display:block;min-height:0;padding:0}
#rack,#exp{position:absolute;left:0;top:0;min-width:0;transform-origin:0 0}
#rack{width:${WIDTH.tapage * PX}px}
#exp{width:${WIDTH.nocturne * PX}px}
body:not(.pair) #exp{display:none}
#face,#night{box-shadow:inset 0 .11em .1em #ffffff33,inset .08em 0 #ffffff1a,inset -.08em -.1em #000}
#lcd,#night [data-input]{pointer-events:none}`;

// ---------------------------------------------------------------- time

/** The time the page runs on, in milliseconds. It follows the audio clock while that one runs, so an edge read ahead
    from the transport falls on the sample where the page will reach it. Otherwise it follows the system clock. */
function pageClock() {
  let ctx = null, base = 0, zero = performance.now(), pin = null, floor = 0;
  const raw = () => ctx ? ctx.currentTime * 1000 : performance.now();
  const read = () => base + raw() - zero;
  const turn = next => { base = read(); ctx = next; zero = raw(); };
  return {
    now() {
      if (pin != null) { const ms = pin; pin = null; return ms; }
      if (ctx && ctx.state !== 'running') turn(null);
      return Math.max(read(), floor);
    },
    /** Follow this audio clock. True when it was not followed already. */
    follow(next) { const fresh = next !== ctx; if (fresh) turn(next); return fresh; },
    get audio() { return !!ctx; },
    /** The audio time, in seconds, of a page time. */
    audioTime: ms => (ms - base + zero) / 1000,
    /** Call fn with its first reading of the clock set to this audio time: an edge is older than its message.
        It can also be a moment ahead of the time read here, so the clock does not go back behind it afterwards. */
    at(seconds, fn) {
      if (ctx) pin = floor = base + 1000 * seconds - zero;
      try { fn(); } finally { pin = null; }
    },
  };
}

/** The jacks that fire on this edge of the transport, one bit each: the page's ten, then G to L. RUN is a level. */
function maskOf(page, s, reset) {
  let mask = 0;
  page.outputs(s, reset).forEach((on, i) => { if (on && i !== RUN) mask |= 1 << i; });
  for (let i = 6; i < 12; i++) if (s.pulse(i)) mask |= 1 << i + 4;
  return mask;
}

// ---------------------------------------------------------------- fronts

// Evaluated inside the page: what the engine reads and calls there.
const BRIDGE = `({
  t, DEFAULTS, RATIOS, sync, act, trigger, outputs, lockTempo,
  get now() { return now }, get ext() { return ext }, get selected() { return selected },
  /** What the panel is set to. A tempo on its way counts as reached. */
  state: () => ({ bpm: t.goal, length: t.nextLength ?? t.length, ramp: bars, when, beats: t.nextBeats ?? t.beats, loops: t.nextLoops ?? t.loops }),
  restore(s) {
    act(() => {
      if (Number.isFinite(s.bpm)) { t.base = clampBpm(s.bpm); t.glide = t.queued = null; }
      // A freshly mounted frame starts at the saved meter, including pre-Config racks.
      const valid = (n, max, fallback) => Number.isInteger(n) && n > 0 && n <= max ? n : fallback;
      t.setMeter(valid(s.beats, 16, 4), valid(s.length, 32, 8), valid(s.loops, 99, 99));
      t.applyMeter();
      if (DURATIONS.includes(s.ramp)) bars = s.ramp;
      if (['beat', 'bar', 'ptn'].includes(s.when)) when = s.when;
    });
  },
})`;

function clockFront(api) {
  const clock = pageClock();
  let gone = false;
  const frame = embed('tapage-nocturne', {
    css: CSS, now: clock.now,
    // The page saves its twelve ratios. They go into the rack with the module, not into the storage all Tapages share.
    storage: {
      getItem: () => JSON.stringify(api.get('ratios', null)),
      setItem(key, value) { if (!gone) api.set('ratios', JSON.parse(value)); },
    },
  });
  frame.el.style.visibility = 'hidden';               // the picture shows until the page is ready
  const view = {
    el: frame.el, clock, page: null, bank: null, pair: false,
    ready: null,                // resolves when the page is there, and .page with it
    heard: [],                  // edges the page has reached since the jacks last looked: { tick, ms, mask }
    sent: {},                   // what each CV input last passed on to the page
    layout() {
      const p = view.page;
      if (!p || gone) return;
      const night = api.expander('nocturne'), u = api.unit;
      const slot = api.mod.hp * HP, more = night ? night.api.mod.hp * HP : 0;
      const place = (id, x, stretch) => { p.doc.getElementById(id).style.transform = `translateX(${x * u}px) scale(${stretch * u / PX},${u / PX})`; };
      // One frame for both fronts. It grows over the Nocturne, whose jack buttons stay on top of it.
      api.span(more);
      p.doc.body.classList.toggle('pair', !!night);
      place('rack', 0, slot / WIDTH.tapage);
      place('exp', slot, more / WIDTH.nocturne);
      view.pair = !!night;
      if (night) return;
      alone();
      if (p.selected > 5) p.win.pickOutput(p.selected);   // G to L left with the Nocturne
    },
    /** The power is off. */
    idle() { alone(); view.bank?.quiet(); },
    dispose() { gone = true; view.bank?.dispose(); },
  };
  /** Nothing reaches the inputs any more, with the power off or the Nocturne gone: the clock is internal again. */
  function alone() {
    view.sent = {};
    if (view.page?.ext) view.page.trigger(0);
  }
  view.ready = frame.ready.then(win => {
    if (gone) return;
    const page = win.eval(BRIDGE);
    // The tempo, the pattern length, WHEN and the ramp are saved with the rack when a hand changes them on the panel.
    // What a jack commands is not: it comes back with its cable.
    const saved = api.get('clock', null);
    if (saved) page.restore(saved);
    let kept = JSON.stringify(page.state());
    const remember = () => {
      const now = page.state();
      if (page.ext) now.bpm = JSON.parse(kept).bpm;     // the tempo of the CLK jack is not ours to keep
      const next = JSON.stringify(now);
      if (gone || next === kept) return;
      kept = next;
      api.set('clock', now);
    };
    for (const type of ['click', 'pointerup', 'keyup', 'wheel']) win.addEventListener(type, remember);
    // Every edge the transport reaches goes through the page's edge(). Note the ones the jacks must carry.
    const edge = win.edge, pick = win.pickOutput;
    win.edge = (s, elapsed, reset) => {
      edge(s, elapsed, reset);
      const mask = clock.audio && maskOf(page, s, reset);
      if (mask) view.heard.push({ tick: s.tick, ms: page.now + 1000 * elapsed, mask });
    };
    // Without a Nocturne there are six clocks to choose from.
    win.pickOutput = i => pick(view.pair ? i : (i % 6 + 6) % 6);
    view.page = Object.assign(page, { win, doc: win.document });
    frame.el.style.visibility = '';
    view.layout();
  });
  return view;
}

// ---------------------------------------------------------------- outputs

// The pulses are made in the audio thread, from a list of frames. Written on an AudioParam they are not safe: Chrome
// renders a block without the events of a parameter while the page is inside a call on that same parameter, so now and
// then an edge came a block late or a pulse was lost.
RACK.worklet(`
registerProcessor('tapage-jacks', class extends RackProcessor {
  constructor(options) {
    super();
    Object.assign(this, options.processorOptions);    // high: volts, width: frames, run: the output that is a level
    this.edges = [];                                  // [frame, jacks], in time order
    this.gates = [];                                  // [frame, volts] for RUN
    this.until = new Float64Array(16);                // the frame where the pulse of each jack ends
    this.level = 0;
  }
  message(data) {
    if (data.cut != null) {                           // take back the edges from this frame on
      let n = this.edges.length;
      while (n && this.edges[n - 1][0] >= data.cut) n--;
      this.edges.length = n;
    }
    for (let i = 0; i < data.edges.length; i += 2) this.edges.push([data.edges[i], data.edges[i + 1]]);
    this.gates.push(...data.gates);
  }
  process(inputs, outputs) {
    const from = currentFrame, n = outputs[0][0].length, { edges, gates, until, high } = this;
    // A pulse that began in an earlier block ends in this one. An output starts each block at zero.
    for (let i = 0; i < 16; i++) if (until[i] > from) outputs[i][0].fill(high, 0, Math.min(n, until[i] - from));
    while (edges.length && edges[0][0] < from + n) {
      const [frame, jacks] = edges.shift(), at = Math.max(frame, from) - from;   // late: at once, and whole
      for (let i = 0; i < 16; i++) {
        if (!(jacks >> i & 1)) continue;
        until[i] = from + at + this.width;
        outputs[i][0].fill(high, at, Math.min(n, at + this.width));
      }
    }
    const run = outputs[this.run][0];
    run.fill(this.level);
    while (gates.length && gates[0][0] < from + n) {
      const [frame, volts] = gates.shift();
      run.fill(this.level = volts, Math.max(frame, from) - from);
    }
    return this.alive;
  }
});`);

/** The sixteen output jacks of one clock: the page's ten, then G to L. They are made once and outlive the audio
    objects, which the rack rebuilds on every change: a clock must not drop the edges it has already written. */
function jackBank(view, ctx) {
  const rate = ctx.sampleRate;
  const maker = new AudioWorkletNode(ctx, 'tapage-jacks', { numberOfInputs: 0, numberOfOutputs: 16, outputChannelCount: Array(16).fill(1),
    processorOptions: { high: HIGH, width: Math.round(PULSE * rate), run: RUN } });
  const outs = Array.from({ length: 16 }, (_, i) => maker.connect(new GainNode(ctx), i));
  const awake = new GainNode(ctx, { gain: 0 });       // it must run with no cable in its jacks
  maker.connect(awake).connect(ctx.destination);
  let queue = [];               // edges written and not reached by the page yet: { tick, at, frame, mask }, in time order
  let gate = false;
  let news;                     // what the worklet is told next
  const send = () => {
    if (news && (news.cut != null || news.edges.length || news.gates.length)) maker.port.postMessage(news);
    news = { cut: null, edges: [], gates: [] };
  };
  send();

  /** Forget what is written. The audio clock starts again each time the power comes on. */
  function clear() {
    queue = [];
    gate = false;
    view.heard.length = 0;
    news.cut = 0;
    news.gates.push([0, 0]);
  }
  function write(e, soon) {
    const start = e.mask >> RESET & 1;
    e.frame = Math.round(e.at * rate);
    if (e.frame < soon - LATE * rate && !start) return;
    e.frame = Math.max(e.frame, soon);                // found late, like a start pressed in a slow frame: now, and whole
    news.edges.push(e.frame, e.mask);
    if (start) { news.gates.push([e.frame, HIGH]); gate = true; }
  }

  /** Once per frame, and after an input that acts at once: make the jacks carry what the page has reached and what
      it will reach next. */
  function pass() {
    const page = view.page, clock = view.clock;
    if (!page || ctx.state !== 'running') return;
    if (clock.follow(ctx)) clear();
    page.sync();
    // The audio thread may be one buffer past the time read here, and a message takes a moment to reach it.
    // Nothing before the frame `soon` is touched.
    const t = page.t, buffer = ctx.baseLatency || .005, soon = Math.ceil((ctx.currentTime + buffer + .002) * rate);
    const when = ms => clock.audioTime(ms) + LEAD + buffer;
    const due = view.heard.splice(0).map(e => ({ tick: e.tick, at: when(e.ms), mask: e.mask }));
    const reached = due.length, from = when(page.now);
    if (t.running) {
      t.preview().advance(AHEAD, (s, after) => {
        const mask = maskOf(page, s, false);
        if (mask) due.push({ tick: s.tick, at: from + after, mask });
      });
    }
    // Keep what is written and still right, or too close to change. Take back the rest and write the new edges.
    const stands = (was, now) => was.tick === now.tick && (was.frame < soon || (was.mask === now.mask && Math.abs(was.at - now.at) < 1e-6));
    let kept = 0;
    while (kept < queue.length && kept < due.length && stands(queue[kept], due[kept])) kept++;
    if (kept < queue.length) news.cut = Math.max(queue[kept].frame, soon);
    queue.length = kept;
    for (const e of due.slice(kept)) { write(e, soon); queue.push(e); }
    queue.splice(0, reached);
    // RUN rises with the reset of a start, in write(). It falls here, and rises here when the power comes on mid-run.
    if (gate !== t.running) { gate = t.running; news.gates.push([Math.max(Math.round(from * rate), soon), gate ? HIGH : 0]); }
    send();
  }

  return {
    ctx, outs, pass,
    /** The power goes off: nothing is left to sound when it comes back. */
    quiet() { clear(); send(); },
    /** The cables go. They come back with the next audio objects. */
    unplug() { for (const o of outs) o.disconnect(); },
    dispose() { signal.release(maker); },
  };
}

function clockAudio(api) {
  const view = api.view;
  if (view.bank?.ctx !== api.ctx) { view.bank?.dispose(); view.bank = jackBank(view, api.ctx); }
  const bank = view.bank;
  return { in: {}, out: Object.fromEntries(CLOCK.map((j, i) => [j.id, bank.outs[i]])), tick: bank.pass, dispose: bank.unplug };
}

// ---------------------------------------------------------------- inputs

/** Nocturne has no page of its own: the frame of the Tapage it touches covers it, and its jacks reach that clock. */
function nightAudio(api) {
  const host = api.parent();
  if (!host?.audio) return null;
  const ctx = api.ctx, view = host.view, born = ctx.currentTime, patched = {}, pulses = [];
  const slider = (p, id) => p.doc.getElementById(id);

  /** A trigger input. A probe is new after every change to the rack, and reports a gate that is already high as a
      rise at the start of its first block. That one is not an edge. */
  const trig = fn => {
    let first = true;
    return signal.probe(ctx, {
      rise(at) {
        const old = first && at - born < .1 && Math.round(at * ctx.sampleRate) % 128 === 0;
        first = false;
        if (!old && view.page) fn(view.page, at);
      },
    });
  };
  /** CLK. The page models a 24 PPQN source by its tempo alone, so the tempo is what is followed: the mean of the
      last beat of pulses. Their phase is not. */
  function clk(p, at) {
    if (pulses.length && at - pulses.at(-1) > GAP) pulses.length = 0;
    pulses.push(at);
    if (pulses.length > 25) pulses.shift();
    if (pulses.length < 2) return;
    const bpm = Math.min(240, Math.max(40, 2.5 * (pulses.length - 1) / (at - pulses[0])));
    Object.assign(slider(p, 'extBpm'), { step: 'any', value: bpm });
    if (!p.ext) p.trigger(0);
    // A sample more or less over the beat counts. The page shows the tempo on its next frame: act() would draw now.
    else if (Math.abs(bpm / p.t.base - 1) > 1e-6) { p.sync(); p.lockTempo(); }
  }
  /** RESET and RUN act at once: the page takes them at the time of their edge, and the jacks do not wait for a frame. */
  const exact = (p, at, i) => { view.clock.at(at, () => p.trigger(i)); view.bank.pass(); };
  const run = want => at => { const p = view.page; if (p && p.t.running !== want) exact(p, at, 2); };

  const ins = {
    clk: trig(clk),
    reset: trig((p, at) => exact(p, at, 1)),
    run: signal.probe(ctx, { rise: run(true), fall: run(false) }),      // a gate: the clock runs while it is high
    tap: trig((p, at) => view.clock.at(at, () => p.trigger(3))),
    minus: trig(p => p.trigger(4)),
    plus: trig(p => p.trigger(5)),
    tempo: signal.probe(ctx), bars: signal.probe(ctx), ramp: signal.probe(ctx),
  };
  /** Hand a voltage to the page as a move of its slider. */
  const slide = (p, i, volts) => { const s = slider(p, 'cv' + i); s.value = volts; s.oninput(); };

  return {
    in: Object.fromEntries(Object.entries(ins).map(([id, probe]) => [id, probe.node])),
    out: Object.fromEntries(NIGHT.slice(9).map((j, i) => [j.id, view.bank.outs[10 + i]])),
    plugged(jack, on) {
      patched[jack] = on;
      if (!on) delete view.sent[jack];                // an empty CV jack commands nothing: 0 V is not 40 BPM
    },
    tick() {
      const p = view.page, sent = view.sent;
      if (!p) return;
      if (p.ext && ctx.currentTime - (pulses.at(-1) ?? born) > GAP) p.trigger(0);
      if (ctx.currentTime - born < .06) return;       // a new probe has not read its jack yet
      const volts = id => Math.min(10, Math.max(0, ins[id].volts));
      // A CV is passed on when it changes. TEMPO is 20 BPM per volt from 40 BPM, in the page's steps of 0.01 V.
      if (patched.tempo && !(Math.abs(volts('tempo') - sent.tempo) < .01)) slide(p, 0, sent.tempo = volts('tempo'));
      // BARS and RAMP cut 0 to 10 V into six ranges. A range is left only 0.05 V beyond its edge.
      ['bars', 'ramp'].forEach((id, i) => {
        const at = volts(id) * .6;
        if (!patched[id] || Math.abs(at - sent[id] - .5) < .53) return;
        sent[id] = Math.min(5, Math.floor(at));
        slide(p, i + 1, (sent[id] + .5) / .6);
      });
    },
    dispose() { for (const probe of Object.values(ins)) probe.dispose(); },
  };
}

RACK.engine('tapage', {
  width: m => WIDTH[m.id],
  jacks: m => m.id === 'tapage' ? CLOCK : NIGHT,
  mount: api => api.mod.id === 'tapage' ? clockFront(api) : null,
  audio: api => api.mod.id === 'tapage' ? clockAudio(api) : nightAudio(api),
});
})();
