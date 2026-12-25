/* Stand-in voices: test sounds behind the real jacks of a module that is still a picture.
   They are not models of the modules. They give the mixer something to mix until the real engines exist.
   A voice plays its own pattern at 120 BPM until a cable is plugged into its trigger input. */
(() => {
'use strict';
const { hw, sv, signal } = RACK;

// Sixteen steps, a quarter of a beat each.
const PATTERN = {
  clonk: 'x...x...x...x.x.',
  'bongo-hi': '..x..x....x..x..',
  'bongo-mid': '....x.....x.x...',
  'bongo-low': '.x.....x.x.....x',
};
const NAME = { clonk: 'kick', 'bongo-hi': 'high bongo', 'bongo-mid': 'mid bongo', 'bongo-low': 'low bongo', drone: 'drone', chaos: 'chaos' };

RACK.worklet(`
const TAU = 2 * Math.PI;
// Percussion: [start Hz, end Hz, pitch fall s, decay s, volts]
const HIT = { clonk: [190, 47, .035, .24, 5], 'bongo-hi': [620, 410, .012, .09, 4], 'bongo-mid': [430, 290, .014, .12, 4], 'bongo-low': [300, 196, .016, .16, 4.2] };
registerProcessor('rack-voice', class extends RackProcessor {
  static get parameterDescriptors() { return [{ name: 'ext', defaultValue: 0, automationRate: 'k-rate' }]; }
  constructor(options) {
    super();
    const o = options.processorOptions;
    this.sound = o.sound;
    this.steps = o.steps;
    this.step = Math.round(sampleRate / 8);
    this.age = 1e9;
    this.phase = 0;
    this.high = false;
    this.p = [0, .37];                 // drone phases
    this.l = [.1, 0, 20];              // Lorenz state
  }
  process(inputs, outputs, params) {
    const out = outputs[0][0], trig = inputs[0][0], ext = params.ext[0] > .5, hit = HIT[this.sound];
    for (let i = 0; i < out.length; i++) {
      if (hit) {
        let go;
        if (ext) {
          const v = trig ? trig[i] : 0;
          go = !this.high && v > 1.5;
          this.high = this.high ? v > .7 : go;
        } else {
          const frame = currentFrame + i;
          go = frame % this.step === 0 && this.steps[frame / this.step % 16];
        }
        if (go) { this.age = 0; this.phase = 0; }
        const t = this.age++ / sampleRate;
        const hz = hit[1] + (hit[0] - hit[1]) * Math.exp(-t / hit[2]);
        this.phase += hz / sampleRate;
        out[i] = t > 2 ? 0 : hit[4] * Math.sin(TAU * this.phase) * Math.exp(-t / hit[3]) * Math.min(1, t * 800);
      } else if (this.sound === 'drone') {
        // Two detuned saws through a slow wavefolder.
        const t = (currentFrame + i) / sampleRate, p = this.p;
        p[0] = (p[0] + 55 / sampleRate) % 1;
        p[1] = (p[1] + 55.31 / sampleRate) % 1;
        const fold = 1.4 + 1.1 * Math.sin(TAU * .07 * t);
        out[i] = 3 * Math.sin(fold * (p[0] + p[1] - 1) * Math.PI);
      } else {
        // A Lorenz attractor, run fast enough to growl.
        const l = this.l, dt = 95 / sampleRate;
        const dx = 10 * (l[1] - l[0]), dy = l[0] * (28 - l[2]) - l[1], dz = l[0] * l[1] - 8 / 3 * l[2];
        l[0] += dx * dt; l[1] += dy * dt; l[2] += dz * dt;
        out[i] = l[0] * .16;
      }
    }
    return this.alive;
  }
});
`);

const voices = m => m.standin || [];

RACK.engine('standin', {
  hint: 'A green ring marks the live jacks of a picture that has a stand-in sound.',
  jacks: m => voices(m).flatMap((v, i) => [
    v.trig && { id: `t${i}`, x: v.trig[0], y: v.trig[1], dir: 'in', label: `${NAME[v.sound]} trigger` },
    { id: `o${i}`, x: v.out[0], y: v.out[1], dir: 'out', label: `${NAME[v.sound]} out` },
  ].filter(Boolean)),

  mount(api) {
    const m = api.mod, rings = [];
    const svg = hw.svg(api.width);
    svg.style.pointerEvents = 'none';
    for (const v of voices(m)) {
      if (v.trig) svg.append(sv('circle', { cx: v.trig[0], cy: v.trig[1], r: 4.9, fill: 'none', stroke: '#52a9ff', 'stroke-width': .5, 'stroke-dasharray': '1.2 .9' }));
      const ring = sv('circle', { cx: v.out[0], cy: v.out[1], r: 4.9, fill: 'none', stroke: '#3ecb7d', 'stroke-width': 1.3, 'stroke-opacity': .35 });
      rings.push(ring);
      svg.append(ring, sv('title', { text: `Stand-in sound: ${NAME[v.sound]}` }));
    }
    // Opacity only, in sixteen steps: a changing width would lay the picture out again on every frame.
    const show = (ring, level) => ring.setAttribute('stroke-opacity', .35 + Math.round(level * 16) / 16 * .65);
    return { el: svg, rings, show, idle() { for (const r of rings) show(r, 0); } };
  },

  audio(api) {
    const ctx = api.ctx, ins = {}, outs = {};
    const list = voices(api.mod).map((v, i) => {
      const node = new AudioWorkletNode(ctx, 'rack-voice', {
        numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], ...signal.mono,
        processorOptions: { sound: v.sound, steps: [...(PATTERN[v.sound] || '')].map(c => c === 'x') },
      });
      const meter = signal.meter(ctx, { size: 512, decay: .8 });
      node.connect(meter.node);
      if (v.trig) ins[`t${i}`] = node;
      outs[`o${i}`] = node;
      return { node, meter };
    });
    return {
      in: ins, out: outs,
      plugged(jack, yes) { ins[jack]?.parameters.get('ext').setValueAtTime(yes ? 1 : 0, ctx.currentTime); },
      tick() {
        const view = api.view;
        list.forEach(({ meter }, i) => {
          meter.read();
          if (view?.rings[i]) view.show(view.rings[i], Math.min(1, meter.level / 5));
        });
      },
      dispose() { for (const v of list) { signal.release(v.node); v.meter.dispose(); } },
    };
  },
});
})();
