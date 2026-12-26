/* Doseur, Doseur CV and Doseur Send.
   The hardware is drawn over the bare fronts from the control map. The sound is a Web Audio model of the
   circuits described in mixers/shared/circuits/README.md. Signals are in volts. */
(() => {
'use strict';
const { hw, clamp, signal } = RACK;
const { panels, law } = window.RACK_DOSEUR;
const CHANNELS = [1, 2, 3, 4, 5, 6], BUSES = ['A', 'B', 'C'];
const CLIP = law.clip;               // volts where a bus clips, about 1 dB above the red light
const PEAK = 9.8;                   // volts where an output light turns red
const REST = { vol: .75, phones: .5, bal: .5, aux: 0 };

const lin = dB => 10 ** (dB / 20);
/** Straight lines through [x, y] points sorted by x. Flat beyond both ends. */
function interp(points, x) {
  if (x <= points[0][0]) return points[0][1];
  for (let i = 1; i < points.length; i++) {
    const [x0, y0] = points[i - 1], [x1, y1] = points[i];
    if (x <= x1) return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
  }
  return points.at(-1)[1];
}

// ---------------------------------------------------------------- gain laws

/** Level knob, 0 to 1: a linear track with a shunt from the wiper, read as decibels by the VCA. */
function levelGain(rot) {
  const { track, shunt, sum, vcc, voltsPerDb } = law.level;
  const lower = track * (1 - rot) + 1e-6, low = lower * shunt / (lower + shunt);
  return lin(-vcc * low / (low + track * rot) * sum / voltsPerDb);
}
/** An audio pot: 15% of the track at half a turn. */
const audioTaper = rot => (Math.exp(3.47 * rot) - 1) / (Math.exp(3.47) - 1);
/** Send knob: an audio pot loaded by the resistor into its bus. */
function sendGain(rot) {
  const f = audioTaper(rot), { pot, load } = law.send;
  return f / (1 + pot * f * (1 - f) / load);
}
// The table has no point at the knee. Below about 0.7 V the diode legs take over, so the gentle slope runs down to there.
const cvPoints = (() => {
  const p = law.cv.map(q => [...q]), i = p.findIndex(q => q[0] >= 1);
  const slope = (p[i + 1][1] - p[i][1]) / (p[i + 1][0] - p[i][0]);
  p.splice(i, 0, [.7, p[i][1] - (p[i][0] - .7) * slope]);
  return p;
})();
/** Gain of a VCA side for a command of 0 to +5 V. */
const cvGain = volts => lin(interp(cvPoints, clamp(volts, 0, 5)));

// Doseur CV. GR = 2K + BAL commands the right side, where K is the balance knob at 0 to +5 V, and GL = 10 − GR the left.
const grOf = (knob, bal = 0) => 10 * knob + bal;
const sideGain = (gr, right) => cvGain(right ? gr : 10 - gr);

const curve = fn => Float32Array.from({ length: 8192 }, (_, i) => fn(-1 + 2 * i / 8191));
const HARD = new Float32Array([-1, 1]);
// Only Doseur CV reads these, so they are built when the first one powers on.
let cvCurves;
const curves = () => cvCurves ||= {
  vca: curve(x => cvGain(5 * x)),             // input is volts / 5
  right: curve(x => sideGain(5 + 10 * x, true)),      // input is (GR − 5) / 10, before limiting
  left: curve(x => sideGain(5 + 10 * x, false)),
};

// Mute ramp. Closing is an RC charge read as decibels. Opening is faster, through a diode: these are the simulated times.
const CLOSE_TAU = .0144, CLOSED = -100;
const OPENING = [[0, CLOSED], [.0013, -20], [.007, -3], [.0216, -1], [.06, 0]];
const openDb = t => interp(OPENING, t);
const closeDb = (t, from = 0) => from + (CLOSED - from) * (1 - Math.exp(-t / CLOSE_TAU));
const openTime = dB => interp(OPENING.map(([t, d]) => [d, t]), dB);

function muteRamp(ctx, gains, open) {
  let state = { open, t0: 0, from: open ? 0 : CLOSED };
  const at = t => {
    const dt = Math.max(0, t - state.t0);
    return state.open ? openDb(openTime(state.from) + dt) : closeDb(dt, state.from);
  };
  for (const g of gains) g.gain.value = open ? 1 : 0;
  return {
    get open() { return state.open; },
    set(next) {
      if (next === state.open) return;
      const t = ctx.currentTime;
      state = { open: next, t0: t, from: at(t) };
      const span = next ? Math.max(.002, .06 - openTime(state.from)) : .09;
      const points = Float32Array.from({ length: 96 }, (_, i) => lin(at(t + span * i / 95)));
      points[95] = next ? 1 : 0;
      for (const g of gains) {
        g.gain.cancelScheduledValues(t);
        try { g.gain.setValueCurveAtTime(points, t, span); } catch { g.gain.setTargetAtTime(next ? 1 : 0, t, .003); }
      }
    },
  };
}

// ---------------------------------------------------------------- audio parts

function kit(ctx) {
  const bag = [], keep = n => (bag.push(n), n);
  const k = {
    keep,
    gain: (gain = 1) => keep(new GainNode(ctx, { gain, ...signal.mono })),
    // The curve is set after construction. Chrome takes 1.7 ms per node when it comes with the options, and 0.01 ms this way.
    shaper(shape) { const n = keep(new WaveShaperNode(ctx, signal.mono)); n.curve = shape; return n; },
    source(volts) { const s = signal.source(ctx, volts); keep(s.node); return s; },
    /** The input capacitors: a first-order high-pass at about 0.5 Hz on each of n signals. Signal i goes into
        input i of .in and comes out of output i of .out. One node filters them all on separate channels:
        Chrome takes 2.5 ms to make each such filter, which would be 30 ms of silence for a Doseur. */
    dcBlocks(n) {
      const all = { channelCount: n, channelCountMode: 'explicit', channelInterpretation: 'discrete' };
      const input = keep(new ChannelMergerNode(ctx, { numberOfInputs: n })), out = keep(new ChannelSplitterNode(ctx, { numberOfOutputs: n }));
      input.connect(keep(new IIRFilterNode(ctx, { feedforward: [1, -1], feedback: [1, -Math.exp(-2 * Math.PI * law.inputHz / ctx.sampleRate)], ...all }))).connect(out);
      return { in: input, out };
    },
    meter() { const m = signal.meter(ctx); keep(m.node); return m; },
    /** A bus sums what is connected to .in and clips like its op-amp. */
    bus() {
      const input = k.gain(1 / CLIP), out = k.gain(CLIP);
      input.connect(k.shaper(HARD)).connect(out);
      return { in: input, out };
    },
    /** Move gains without a click. */
    glide(gains, value, tau = .008) { for (const g of gains) g.gain.setTargetAtTime(value, ctx.currentTime, tau); },
    dispose() { for (const n of bag) { n.stop?.(); n.disconnect(); } },
  };
  return k;
}

const glow = volts => clamp(Math.sqrt(volts / 5), .2, 1);
/** Light an output LED from the meters of its bus: green with the level, red for a moment after a peak near 10 V. */
function showBus(led, bus) {
  const now = performance.now();
  let volts = 0, level = 0;
  for (const m of bus.meters) { volts = Math.max(volts, m.read()); level = Math.max(level, m.level); }
  if (volts >= PEAK) bus.red = now + 300;
  led?.set(now < bus.red ? 'red' : level > .05 ? 'green' : null, now < bus.red ? 1 : glow(level));
}

function mixerAudio(api) {
  const ctx = api.ctx, k = kit(ctx), ins = {}, on = {}, norms = {};
  const left = k.bus(), right = k.bus(), caps = k.dcBlocks(2 * CHANNELS.length);

  const channels = CHANNELS.map((c, i) => {
    const inL = ins[`in${c}L`] = k.gain(), inR = ins[`in${c}R`] = k.gain();
    // The left jack feeds the right side until something is plugged into R.
    const norm = norms[`in${c}R`] = k.gain(), sourceR = k.gain(), half = k.gain(.5), tap = k.meter();
    inL.connect(norm).connect(sourceR);
    inR.connect(sourceR);
    const side = (source, bus, n) => {
      const lvl = k.gain(levelGain(api.get(`vol${c}`, REST.vol))), mute = k.gain(), vca = k.gain(), bal = k.gain();
      source.connect(caps.in, 0, n);
      caps.out.connect(lvl, n).connect(mute).connect(vca).connect(bal).connect(bus.in);
      caps.out.connect(half, n);
      return { lvl, mute, vca, bal };
    };
    const L = side(inL, left, 2 * i), R = side(sourceR, right, 2 * i + 1);
    half.connect(tap.node);
    const ramp = muteRamp(ctx, [L.mute, R.mute], api.get(`mode${c}`, 'on') === 'on');
    on[`vol${c}`] = v => k.glide([L.lvl, R.lvl], levelGain(v));
    on[`mode${c}`] = v => ramp.set(v !== 'off');
    return { tap, L, R, ramp };
  });

  const buses = [['meterL', left], ['meterR', right]].map(([id, bus]) => {
    const meter = k.meter();
    bus.out.connect(meter.node);
    return { id, meters: [meter], red: 0 };
  });

  // The headphone output is what the browser plays.
  const merge = k.keep(new ChannelMergerNode(ctx, { numberOfInputs: 2 }));
  const phones = [left, right].map((bus, i) => {
    const g = k.gain(audioTaper(api.get('phones', REST.phones)));
    bus.out.connect(g).connect(merge, 0, i);
    return g;
  });
  merge.connect(api.speaker);
  on.phones = v => k.glide(phones, audioTaper(v), .01);

  return {
    in: ins,
    out: { mainL: left.out, mainR: right.out },
    set(key, value) { on[key]?.(value); },
    plugged(jack, yes) { if (norms[jack]) norms[jack].gain.value = yes ? 0 : 1; },
    tick() {
      const leds = api.view?.leds || {};
      channels.forEach(({ tap, ramp }, i) => {
        // Before the knob and the mute: green when the channel is on, red when muted, dark without signal.
        tap.read();
        leds[`sig${i + 1}`]?.set(tap.level < .05 ? null : ramp.open ? 'green' : 'red', glow(tap.level));
      });
      for (const bus of buses) showBus(leds[bus.id], bus);
    },
    dispose: k.dispose,
    /** For Doseur Send: a channel after level, balance and mute. */
    post: c => ({ L: channels[c - 1].L.bal, R: channels[c - 1].R.bal }),
    /** For Doseur CV: the gains it commands. */
    cv: () => channels.map(ch => ({ vca: [ch.L.vca, ch.R.vca], left: ch.L.bal, right: ch.R.bal })),
  };
}

function cvAudio(api) {
  const ctx = api.ctx, k = kit(ctx), ins = {}, on = {}, rests = {}, shape = curves();
  const host = api.parent()?.audio?.cv();
  const five = k.source(5);
  CHANNELS.forEach((c, i) => {
    const bal = ins[`bcv${c}`] = k.gain(), vca = ins[`vca${c}`] = k.gain();
    // The knob as GR − 5. BAL adds to it, and rests at 0 V.
    const knob = k.source(grOf(api.get(`bal${c}`, REST.bal)) - 5);
    const balance = k.gain(.1), toLeft = k.shaper(shape.left), toRight = k.shaper(shape.right);
    on[`bal${c}`] = v => knob.glide(grOf(v) - 5, .024);
    knob.node.connect(balance);
    bal.connect(balance);
    balance.connect(toLeft);
    balance.connect(toRight);
    // VCA rests at +5 V until a cable is plugged in.
    const rest = rests[`vca${c}`] = k.gain(), level = k.gain(.2), toBoth = k.shaper(shape.vca);
    five.node.connect(rest).connect(level);
    vca.connect(level).connect(toBoth);
    const to = host?.[i];
    if (!to) return;
    for (const g of [...to.vca, to.left, to.right]) g.gain.value = 0;
    for (const g of to.vca) toBoth.connect(g.gain);
    toLeft.connect(to.left.gain);
    toRight.connect(to.right.gain);
  });
  return {
    in: ins, out: {},
    set(key, value) { on[key]?.(value); },
    plugged(jack, yes) { if (rests[jack]) rests[jack].gain.value = yes ? 0 : 1; },
    dispose: k.dispose,
  };
}

function sendAudio(api) {
  const ctx = api.ctx, k = kit(ctx), outs = {}, on = {};
  const host = api.parent()?.audio;
  const buses = BUSES.map(b => {
    const L = k.bus(), R = k.bus(), meters = [k.meter(), k.meter()];
    L.out.connect(meters[0].node);
    R.out.connect(meters[1].node);
    outs[`out${b}L`] = L.out;
    outs[`out${b}R`] = R.out;
    for (const c of CHANNELS) {
      const id = `aux${c}${b}`, g = sendGain(api.get(id, REST.aux)), pair = [k.gain(g), k.gain(g)];
      on[id] = v => k.glide(pair, sendGain(v));
      pair[0].connect(L.in);
      pair[1].connect(R.in);
      const post = host?.post(c);
      if (post) { post.L.connect(pair[0]); post.R.connect(pair[1]); }
    }
    return { id: `meter${b}`, meters, red: 0 };
  });
  return {
    in: {}, out: outs,
    set(key, value) { on[key]?.(value); },
    tick() {
      const leds = api.view?.leds || {};
      for (const bus of buses) showBus(leds[bus.id], bus);
    },
    dispose: k.dispose,
  };
}

// ---------------------------------------------------------------- front

const NAMES = [
  [/^in(\d)L$/, 'In $1 L / mono'], [/^in(\d)R$/, 'In $1 R'], [/^mode(\d)$/, 'Channel $1'], [/^vol(\d)$/, 'Level $1'],
  [/^main([LR])$/, 'Main $1'], [/^phones$/, 'Phones'], [/^bal(\d)$/, 'Balance $1'], [/^bcv(\d)$/, 'Balance CV $1'],
  [/^vca(\d)$/, 'VCA CV $1'], [/^aux(\d)([ABC])$/, 'Send $2 of channel $1'], [/^out([ABC])([LR])$/, 'Send $1 $2'],
];
function label(id) {
  for (const [re, text] of NAMES) if (re.test(id)) return id.replace(re, text);
  return id;
}

function mount(api) {
  const p = panels[api.mod.id], leds = {}, svg = hw.svg(api.width);
  for (const y of [3, 125.5]) for (const x of [7.45, p.width - 7.45]) svg.append(hw.screw(x, y));
  for (const [id, kind, x, y] of p.controls) {
    let part;
    if (kind === 'jack') part = hw.jack(x, y, id === 'hpjack');
    else if (kind === 'led') part = (leds[id] = hw.led(x, y)).el;
    else if (kind === 'pot') {
      const rest = REST[id.replace(/\d.*/, '')];
      part = hw.knob({ x, y, r: p.knob, value: api.get(id, rest), reset: rest, onchange: v => api.set(id, v),
        title: `${label(id)} · drag up or down, double-click to reset` }).el;
    } else {
      // TEMP is held by hand, so a saved switch is either up or centred.
      part = hw.toggle({ x, y, state: api.get(id, 'on') === 'on' ? 'on' : 'off', onchange: s => api.set(id, s),
        title: `${label(id)} · click for ON or OFF, hold the lower half for TEMP` }).el;
    }
    part.setAttribute('data-c', id);
    svg.append(part);
  }
  return {
    el: svg, leds,
    idle() { for (const led of Object.values(leds)) led.set(null); },
  };
}

RACK.engine('doseur', {
  width: m => panels[m.id].width,
  jacks: m => panels[m.id].controls.filter(([id, kind]) => kind === 'jack' && id !== 'hpjack')
    .map(([id, , x, y]) => ({ id, x, y, dir: /^(main|out)/.test(id) ? 'out' : 'in', label: label(id) })),
  mount,
  audio: api => ({ doseur: mixerAudio, 'doseur-cv': cvAudio, 'doseur-send': sendAudio })[api.mod.id](api),
  hint: 'What you hear is the headphone output of Doseur.',
  /** The laws, for checks and for the curves of the modules page. Gains are ratios, the mute ramp is in dB against seconds.
      balanceGain(knob, right, bal) is the gain of one side for a balance knob at 0 to 1 and the volts at BAL. */
  law: { levelGain, cvGain, sendGain, balanceGain: (knob, right, bal) => sideGain(grOf(knob, bal), right), openDb, closeDb, clip: CLIP, peak: PEAK },
});
})();
