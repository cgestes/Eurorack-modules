/* Mini Rastouille D9X. One streaming instance per Duo, including the Mini X on its left.
   The fronts and the model come from the offline study via tools/render_mini.cjs. */
(() => {
'use strict';
const { sv, signal, clamp } = RACK;
const modes = ['LFO', 'AD', 'RND', 'PING', 'CV'];
const pots = ['rate', 'shape', 'level', 'mod'];
const rest = [[.7, .5, 1, .5], [.6, .75, .85, .5]];
const isEnv = mode => mode === 1 || mode === 3;
const number = (api, key, initial, min, max) => {
  const v = api?.get(key, initial);
  return Number.isFinite(v) ? clamp(v, min, max) : initial;
};
const pot = (api, i, j) => number(api, pots[j] + (i + 1), rest[i][j], 0, 1);
const expander = api => api.expander('mini-x')?.api;

// Define the editor and the worklet settings together. Model amounts, curve and
// phase survive mode switches. GATE assignments belong to the Duo's edit menu.
function channel(api, i) {
  const n = i + 1, fields = [];
  function field(key, label, min, max, step, initial, format) {
    key += n;
    const value = Math.round(number(api, key, initial, min, max));
    fields.push({ key, label, min, max, step, value, text: format(value) });
    return value;
  }
  const choice = (key, label, options) => field(key, label, 0, options.length - 1, 1, 0, v => options[v]);
  const mode = choice('mode', 'MODE', modes);
  let edit, model = 0, link = 0, source = -1, hold = 0, target = 0, gate = 0;
  if (mode === 4) {
    edit = field('offset', 'OFFSET', -50, 50, 1, 0, v => (v / 10).toFixed(1) + ' V');
    if (choice('source', 'INPUT', ['CV ' + n, 'OUT ' + (2 - i)])) source = 1 - i;
    hold = choice('hold', 'CAPTURE', ['LIVE', 'HOLD']);
  } else {
    if (mode === 2) {
      edit = field('loop', 'LOOP', 0, 16, 1, 0, v => v || 'FREE');
    } else {
      model = choice('model', 'SHAPE', mode === 0
        ? ['CLASSIC', 'FOLD', 'STEPS', 'FM', 'MORPH', 'DRIFT']
        : ['CLASSIC', 'BEND', 'DOUBLE', 'RATCHET', 'BOUNCE', 'VARY']);
      if (model) edit = field('amount', 'AMOUNT', 0, 100, 5, 75, v => v + '%');
      else if (mode === 0) edit = field('phase', 'PHASE', 0, 355, 5, 0, v => v + '°');
      else edit = field('curve', 'CURVE', -100, 100, 5, 0, v => v + '%');
      if (i && isEnv(mode) && isEnv(api.get('mode1', 0)))
        link = choice('link', 'START', [mode === 3 ? 'CYCLE' : 'TRIG', 'EOR 1', 'EOF 1']);
    }
    target = choice('target', 'CV TO', ['RATE', 'SHAPE', 'LEVEL']);
  }
  const x = expander(api);
  if (x) gate = choice('gate', 'GATE ' + n, ['EOF', 'EOR', 'CLK', '|V|>2.5']);
  return { fields, mode, args: [i, mode, pot(api, i, 0), pot(api, i, 1), pot(api, i, 2),
    target, link, model, edit, source, hold, x ? pot(x, i, 3) : 0, gate] };
}

const inputs = ['clk', 'tr1', 'tr2', 'cv1', 'cv2', 'cvx'];
const outputs = ['out1', 'out2', 'eor1', 'eor2', 'gate1', 'gate2'];
let model;
RACK.worklet(`
registerProcessor('mini-duo', class extends RackProcessor {
  constructor({ processorOptions: { model, channels } }) {
    super();
    this.engine = new WebAssembly.Instance(model, { env: { exp2f: x => 2 ** x } }).exports;
    this.engine.__wasm_call_ctors();
    this.volts = new Float32Array(this.engine.memory.buffer, this.engine.outputs(), 6);
    this.high = this.edges = this.phase = this.plugs = this.count = 0;
    this.message(channels);
  }
  message(data) {
    if (typeof data === 'number') this.plugs = data;
    else for (const args of data) this.engine.controls(...args);
  }
  process(ins, outs) {
    const n = outs[0][0].length;
    for (let t = 0; t < n; ++t) {
      // Catch even a pulse shorter than a voice sample. The Schmitt state
      // and the fractional 8 kHz clock both carry across audio blocks.
      for (let k = 0; k < 3; ++k) {
        const v = ins[k][0]?.[t] || 0, bit = 1 << k;
        if (v < .8) this.high &= ~bit;
        if (v >= 2 && !(this.high & bit)) {
          this.high |= bit;
          this.edges |= bit;
        }
      }
      this.phase += 8000;
      if (this.phase >= sampleRate) {
        this.phase -= sampleRate;
        this.engine.tick(this.edges, this.plugs, ins[3][0]?.[t] || 0, ins[4][0]?.[t] || 0, ins[5][0]?.[t] || 0);
        this.edges = 0;
      }
      for (let k = 0; k < 6; ++k) outs[k][0][t] = this.volts[k];
    }
    if ((this.count += n) >= sampleRate / 30) {
      this.count = 0;
      this.port.postMessage([this.volts[0], this.volts[1]]);
    }
    return this.alive;
  }
});
`);

function audio(api) {
  if (api.mod.id === 'mini-x') return api.parent().audio.x;
  model ??= new WebAssembly.Module(Uint8Array.from(atob(MINI_D9X.wasm), c => c.charCodeAt(0)));
  const ctx = api.ctx, channels = () => [0, 1].map(i => channel(api, i).args);
  const node = new AudioWorkletNode(ctx, 'mini-duo', {
    numberOfInputs: inputs.length, numberOfOutputs: outputs.length, outputChannelCount: outputs.map(() => 1),
    ...signal.mono, processorOptions: { model, channels: channels() },
  });
  node.port.onmessage = ({ data }) => api.view?.trace(data);
  let mask = 0;
  const set = () => node.port.postMessage(channels());
  function plugged(id, yes) {
    const bit = 1 << inputs.indexOf(id);
    mask = yes ? mask | bit : mask & ~bit;
    node.port.postMessage(mask);
  }
  const x = { in: {}, out: {}, set, plugged }, host = { in: {}, out: {}, set, plugged, x };
  // Allow feedback patches, including OUT 1 to CV X. A DelayNode adds a
  // block only to a feedback path. Keep the display running with no cables.
  inputs.forEach((id, i) => {
    const jack = new DelayNode(ctx, { delayTime: 0, maxDelayTime: .01, ...signal.mono });
    (id === 'cvx' ? x : host).in[id] = jack;
    jack.connect(node, 0, i);
  });
  outputs.forEach((id, i) => node.connect((i >= 4 ? x : host).out[id] = new GainNode(ctx, signal.mono), i));
  const silent = new GainNode(ctx, { gain: 0 });
  host.out.out1.connect(silent).connect(ctx.destination);
  host.dispose = () => {
    node.port.onmessage = null;
    signal.release(node);
    for (const jack of Object.values({ ...host.in, ...host.out, ...x.in, ...x.out, silent })) jack.disconnect();
  };
  return host;
}

// A pot turns continuously. The encoder has detents, and a short press moves
// to the next field. Keep the SVG under the pointer throughout a gesture.
function rotary(el, turn, press, reset) {
  el.style.cssText = 'cursor:ns-resize;touch-action:none';
  const step = (sign, fine) => turn(sign * (press ? 1 : fine ? .005 : .025));
  el.onwheel = e => { e.preventDefault(); step(-Math.sign(e.deltaY), e.shiftKey); };
  el.onkeydown = e => {
    if (e.key === 'Enter' || e.key === ' ') (press || reset)();
    else if (['ArrowUp', 'ArrowRight', 'ArrowDown', 'ArrowLeft'].includes(e.key))
      step(['ArrowUp', 'ArrowRight'].includes(e.key) ? 1 : -1, e.shiftKey);
    else return;
    e.preventDefault();
    e.stopPropagation();
  };
  if (reset) el.ondblclick = reset;
  el.onpointerdown = e => {
    if (e.button) return;
    e.preventDefault();
    el.setPointerCapture(e.pointerId);
    let last = e.clientY, moved = false;
    el.onpointermove = ev => {
      const dy = last - ev.clientY;
      if (press) {
        const size = ev.shiftKey ? 30 : 10, clicks = Math.trunc(dy / size);
        if (!clicks) return;
        last -= clicks * size;
        turn(clicks);
      } else {
        turn(dy / (ev.shiftKey ? 900 : 180));
        last = ev.clientY;
      }
      moved = true;
    };
    el.onpointerup = () => { if (!moved) press?.(); };
    el.onlostpointercapture = () => { el.onpointermove = el.onpointerup = null; };
  };
}

let serial = 0;
function mount(api) {
  const x = api.mod.id === 'mini-x', prefix = 'd9x' + (++serial) + '-';
  const holder = document.createElement('template');
  // The study draws both fronts with shared gradients. Scope them to this
  // instance so removing one module never changes another one's colours.
  holder.innerHTML = MINI_D9X[api.mod.id].svg.replaceAll('id="', 'id="' + prefix).replaceAll('url(#', 'url(#' + prefix);
  const el = holder.content.firstElementChild, byId = id => el.querySelector('#' + prefix + id);
  const paint = [];
  for (const knob of el.querySelectorAll('[data-pot]')) {
    const [, i, j] = knob.dataset.pot.split('-').map(Number);
    const pointer = knob.querySelector('.pointer');
    function show() {
      const v = pot(api, i, j);
      knob.setAttribute('aria-valuenow', Math.round(100 * v));
      pointer.setAttribute('transform', 'rotate(' + ((v - .5) * (j === 2 ? 280 : 300)) + ')');
    }
    function set(v) {
      api.set(pots[j] + (i + 1), clamp(v, 0, 1));
      show();
    }
    rotary(knob, delta => set(pot(api, i, j) + delta), null, () => set(rest[i][j]));
    paint.push(show);
  }
  if (x) return { el, layout() {
    el.style.display = api.parent() ? '' : 'none';
    paint.forEach(show => show());
  } };

  const lcd = byId('lcd9'), dimple = byId('dimple9');
  const label = (x, y, fill, size) => sv('text', { x, y, fill, 'font-size': size });
  const caption = label(0, 7.15, '#faf6e5', 2.85);
  const lanes = ['#84e7be', '#ffc35d'].map((color, i) => {
    const y = i * 6 - 5.5;
    const mode = label(-10.2, y + 1.3, color, 3.2);
    const path = sv('polyline', { fill: 'none', stroke: color, 'stroke-width': .42 });
    lcd.append(mode, sv('path', { d: 'M-3 ' + y + 'h18', stroke: '#374346', 'stroke-width': .23 }), path);
    return { y, mode, path, color, history: new Float32Array(60), led: byId('led9' + i), sel: byId('sel9' + i) };
  });
  lcd.append(sv('path', { d: 'M-15 3.6h30', stroke: '#465251', 'stroke-width': .25 }), caption);
  function trace(values) {
    lanes.forEach(({ history, path, y }, i) => {
      if (values) {
        history.copyWithin(0, 1);
        history[history.length - 1] = values[i];
      } else history.fill(0);
      let points = '';
      for (let k = 0; k < history.length; ++k)
        points += (-3 + k * .3).toFixed(1) + ',' + (y - history[k] * .48).toFixed(2) + ' ';
      path.setAttribute('points', points);
    });
  }
  let selected = 0, field = 0, angle = 0;
  function refresh() {
    lanes.forEach(({ mode, led, sel, color }, i) => {
      mode.textContent = (i + 1) + ' ' + modes[channel(api, i).mode];
      mode.setAttribute('opacity', i === selected ? 1 : .65);
      led.setAttribute('opacity', i === selected ? 1 : .6);
      sel.setAttribute('stroke', i === selected ? color : 'none');
    });
    const fields = channel(api, selected).fields;
    field %= fields.length;
    const current = fields[field];
    caption.textContent = current.label + ' ' + current.text;
    caption.setAttribute('fill', lanes[selected].color);
    dimple.setAttribute('transform', 'rotate(' + angle + ')');
  }
  el.querySelectorAll('[data-key]').forEach((key, i) => {
    key.style.cursor = 'pointer';
    key.onclick = () => {
      if (selected === i) api.set('mode' + (i + 1), (channel(api, i).mode + 1) % modes.length);
      selected = i;
      field = 0;
      refresh();
    };
    key.onkeydown = e => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      e.preventDefault();
      e.stopPropagation();
      key.onclick();
    };
  });
  rotary(el.querySelector('[data-edit]'), clicks => {
    const f = channel(api, selected).fields[field];
    api.set(f.key, clamp(f.value + clicks * f.step, f.min, f.max));
    angle += clicks * 12;
    refresh();
  }, () => { ++field; refresh(); });
  trace();
  return { el, trace, idle: () => trace(), layout() { paint.forEach(show => show()); refresh(); } };
}

const exampleName = 'Mini Rastouille · Two envelopes';
function example() {
  const modules = [['clock', 'tapage', 0], ['motion', 'hypster', 10], ['x', 'mini-x', 22],
    ['duo', 'mini-duo', 26], ['drum', 'bongo-fury', 34], ['mix', 'doseur', 42]];
  return {
    name: exampleName, rows: 1, hp: 52,
    items: modules.map(([u, id, x]) => ({ u, id, x, row: 0 })),
    ctl: {
      duo: { mode1: 1, mode2: 1, rate1: .5, rate2: .56, shape1: .35, target1: 1, link2: 1, gate1: 1 },
      x: { mod1: .6, mod2: .12 }, mix: { vol1: .75, vol2: .75, phones: .68 },
    },
    cables: [
      { a: ['clock', 'a'], b: ['duo', 'clk'], c: 0 },
      { a: ['motion', 'o0'], b: ['x', 'cvx'], c: 3 },
      { a: ['x', 'gate1'], b: ['drum', 't2'], c: 5 },
      { a: ['x', 'gate2'], b: ['drum', 't0'], c: 1 },
      { a: ['drum', 'o2'], b: ['mix', 'in1L'], c: 2 },
      { a: ['drum', 'o0'], b: ['mix', 'in2L'], c: 4 },
    ],
  };
}

RACK.engine('mini-duo', {
  width: m => m.mm, jacks: m => MINI_D9X[m.id].jacks,
  hint: 'Mini Rastouille · Press 1 or 2 to select, again to change mode. Press EDIT to choose a field and turn to change it. Fit Mini X directly on the left.',
  mount, audio, example, exampleName,
});
})();
