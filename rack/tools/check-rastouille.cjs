#!/usr/bin/env node
/* Drive Rastouille and Rastouille X in rack/index.html from disk in headless Chrome: use the panel with the mouse,
   patch real cables, and measure the jacks in volts.

   It needs playwright-core and an installed Chrome:

       NODE_PATH=/path/to/node_modules node rack/tools/check-rastouille.cjs [folder for screenshots]

   The exit code is 1 when a check fails. */
const { PAGE, ok, near, run } = require('./harness.cjs');
const ms = x => (1000 * x).toFixed(2);
const spread = list => Math.max(...list) - Math.min(...list);
const mean = list => list.reduce((a, b) => a + b, 0) / list.length;

/** Runs in the page once the sound is on: test sources, a recorder and the measurements on what it recorded. */
function library() {
  const state = () => RACK.state, ctx = () => RACK.state.audio.ctx;
  const T = window.T = { test: {}, last: null };
  T.setup = () => ctx().audioWorklet.addModule('data:text/javascript;charset=utf-8,' + encodeURIComponent(`
    registerProcessor('check-rec', class extends AudioWorkletProcessor {
      constructor(o) {
        super();
        this.frames = o.processorOptions.frames;
        this.buf = Array.from({ length: o.processorOptions.inputs }, () => new Float32Array(this.frames));
        this.at = 0;
      }
      process(inputs) {
        if (!this.at) this.t0 = currentTime;
        for (let k = 0; k < this.buf.length; k++) if (inputs[k][0]) this.buf[k].set(inputs[k][0], this.at);
        this.at += 128;
        if (this.at < this.frames) return true;
        this.port.postMessage({ t0: this.t0, buf: this.buf });
        return false;
      }
    });`));
  /** 'm5.out.out1' is a jack node, 'test.clk' a source made here. */
  T.node = name => { const [u, dir, jack] = name.split('.'); return u === 'test' ? T.test[dir] : state().mods.get(u).audio[dir][jack]; };
  T.record = async (names, seconds) => {
    const frames = Math.ceil(seconds * ctx().sampleRate / 128) * 128;
    const node = new AudioWorkletNode(ctx(), 'check-rec', { numberOfInputs: names.length, numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit', processorOptions: { frames, inputs: names.length } });
    const from = names.map(T.node);
    from.forEach((n, i) => n.connect(node, 0, i));
    const { t0, buf } = await new Promise(done => { node.port.onmessage = e => done(e.data); });
    from.forEach((n, i) => { try { n.disconnect(node, 0, i); } catch { /* the rack rebuilt that jack meanwhile */ } });
    T.last = { t0, rate: ctx().sampleRate };
    names.forEach((n, i) => { T.last[n] = buf[i]; });
  };
  /** A steady voltage. */
  T.dc = (name, volts) => { T.test[name]?.disconnect(); const s = T.test[name] = new ConstantSourceNode(ctx(), { offset: volts }); s.start(); };
  /** 5 V pulses of 10 ms, `period` seconds apart, for `seconds`. */
  T.clock = (name, period, seconds) => {
    T.dc(name, 0);
    const start = ctx().currentTime + .1;
    for (let t = start; t < start + seconds; t += period) { T.test[name].offset.setValueAtTime(5, t); T.test[name].offset.setValueAtTime(0, t + .01); }
  };
  /** Plug a test source into a jack without a cable, as the rack does for one. It lasts until the rack rebuilds its sound. */
  T.inject = (name, u, jack) => { const a = state().mods.get(u).audio; T.test[name].connect(a.in[jack]); a.plugged(jack, true); };
  T.range = name => { let lo = Infinity, hi = -Infinity; for (const v of T.last[name]) { if (v < lo) lo = v; if (v > hi) hi = v; } return { lo, hi }; };
  /** Times at which a signal rises through `level` after it was below `arm`. */
  T.cross = (name, level, arm) => {
    const { t0, rate } = T.last, x = T.last[name], out = [];
    let armed = false;
    for (let i = 1; i < x.length; i++) {
      if (x[i] < arm) armed = true;
      else if (armed && x[i] >= level) { armed = false; out.push(t0 + (i - 1 + (level - x[i - 1]) / (x[i] - x[i - 1])) / rate); }
    }
    return out;
  };
  /** Mean and spread of the time between rises through zero. */
  T.period = (name, arm = -.5) => {
    const c = T.cross(name, 0, arm), d = c.slice(1).map((t, i) => t - c[i]);
    return { n: d.length, mean: d.reduce((a, b) => a + b, 0) / d.length, spread: Math.max(...d) - Math.min(...d) };
  };
  /** Gate pulses: start in samples, width in samples and top in volts. */
  T.pulses = name => {
    const x = T.last[name], out = [];
    for (let i = 1, from = -1; i < x.length; i++) {
      if (from < 0 && x[i] > 2.5 && x[i - 1] <= 2.5) from = i;
      else if (from >= 0 && x[i] <= 2.5) { out.push({ at: from, width: i - from, top: x[from + 1] }); from = -1; }
    }
    return out;
  };
  /** Where an envelope left zero: the line through its crossings of a and 2a, traced back. For a straight attack. */
  T.onsets = (name, a = .5) => {
    const one = T.cross(name, a, a / 5), two = T.cross(name, 2 * a, a / 5);
    return one.map((t, i) => 2 * t - two[i]).filter(t => !Number.isNaN(t));
  };
  /** Peak of |signal| in a window of seconds around each given time. */
  T.peaks = (name, times, from, to) => times.map(t => {
    const { t0, rate } = T.last, x = T.last[name];
    let top = 0;
    for (let i = Math.max(0, Math.round((t + from - t0) * rate)); i < Math.min(x.length, (t + to - t0) * rate); i++) top = Math.max(top, Math.abs(x[i]));
    return top;
  });
  /** How often the slope of a curved signal changes: the share of the energy of the bends that falls on one sample in every `every`. */
  T.bends = (name, every) => {
    const x = T.last[name], sum = new Float64Array(every);
    for (let i = 2; i < x.length; i++) sum[i % every] += (x[i] - 2 * x[i - 1] + x[i - 2]) ** 2;
    const all = sum.reduce((a, b) => a + b, 0), top = Math.max(...sum);
    // A bend between two samples shows on both of them.
    const two = Math.max(...sum.map((v, i) => v + sum[(i + 1) % every]));
    return { one: top / all, two: two / all };
  };
}

run(async ({ page, shot, sleep, rack, box, centre, drag, jack: jk, selected }) => {
  const cable = async (a, b) => { await drag(await jk(...a), await jk(...b), 20); await sleep(250); };
  /** The player page inside a Rastouille: its panel, and an expression evaluated among its own names. */
  const panel = u => page.frameLocator(`.mod[data-u=${u}] iframe`);
  const inside = (u, code) => page.evaluate(([u, code]) => RACK.state.mods.get(u).view.el.contentWindow.eval(code), [u, code]);
  const knob = (u, channel, j) => panel(u).locator(`[data-i="${channel}"][data-j="${j}"]`);
  /** Drag a knob or the encoder up by this many px. */
  async function turn(locator, up) {
    const b = await locator.boundingBox(), c = [b.x + b.width / 2, b.y + b.height / 2];
    await drag(c, [c[0], c[1] - up], 10);
  }
  const view = (u, call) => page.evaluate(([u, call]) => new Function('v', `return v.${call}`)(RACK.state.mods.get(u).view), [u, call]);
  const stats = u => page.evaluate(u => ({ ...RACK.state.mods.get(u).audio.stats }), u);
  const record = (names, seconds) => page.evaluate(([n, s]) => T.record(n, s), [names, seconds]);
  const T = (fn, ...args) => page.evaluate(([fn, args]) => window.T[fn](...args), [fn, args]);
  const OUT = [1, 2, 3, 4].map(n => `m5.out.out${n}`), EOR = [1, 2, 3, 4].map(n => `m5.out.eor${n}`);
  /** The screen of the panel as a number that changes when the picture does. */
  const lcd = u => inside(u, `(() => { const d = document.querySelector('#panelLCD').getContext('2d').getImageData(0, 0, 320, 172).data; let h = 0, lit = 0; for (let i = 0; i < d.length; i += 4) { h = (h * 31 + d[i] + d[i + 1] * 3 + d[i + 2] * 7) >>> 0; if (d[i] + d[i + 1] + d[i + 2] > 60) lit++; } return { h, lit }; })()`);

  // ------------------------------------------------------------ the front
  await page.goto(PAGE);
  await sleep(900);
  const first = await page.evaluate(() => {
    const s = RACK.state, r = s.mods.get('m5'), x = s.mods.get('m6');
    return { engine: !!s.engines.rastouille, jacks: [...r.jacks.values()].map(j => `${j.id}:${j.dir}`), xjacks: [...x.jacks.keys()], frames: document.querySelectorAll('.mod iframe.embed[title=rastouille]').length,
      stored: Object.keys(localStorage) };
  });
  ok('the engine is registered, with 18 jacks on Rastouille and 2 on X', first.engine && first.jacks.length === 18 && first.xjacks.join() === 'cv5,cv6',
    `${first.jacks.filter(j => j.endsWith(':in')).length} inputs, ${first.jacks.filter(j => j.endsWith(':out')).length} outputs`);
  ok('one frame for the pair, none inside X', first.frames === 1 && await page.locator('.mod[data-u=m6] iframe').count() === 0);

  /** Compare the frame with its slot, the drawn panel with the frame, and every jack button with the nut drawn under it. */
  const geometry = () => page.evaluate(() => {
    const s = RACK.state, u = s.mods.get('m5').api.unit, rect = e => e.getBoundingClientRect();
    const m5 = rect(s.mods.get('m5').el), m6 = rect(s.mods.get('m6').el), frame = s.mods.get('m5').view.el, f = rect(frame);
    const doc = frame.contentDocument, p = rect(doc.querySelector('#panel'));
    const wide = s.mods.get('m5').el.classList.contains('over');
    const slot = wide ? m6.right - m5.left : m5.width;
    const nuts = [...doc.querySelectorAll('#panel polygon[points^="4.58,0"]')].map(n => {
      const b = rect(n);
      return { x: f.left + b.left + b.width / 2, y: f.top + b.top + b.height / 2, text: n.parentNode.querySelector('text')?.textContent || n.parentNode.parentNode.querySelector('text')?.textContent };
    });
    const buttons = [...document.querySelectorAll('.mod[data-u=m5] .jk, .mod[data-u=m6] .jk')].map(b => {
      const r = rect(b), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const hit = nuts.map(n => ({ n, d: Math.hypot(n.x - x, n.y - y) })).sort((a, b) => a.d - b.d)[0];
      return { id: b.dataset.j, title: b.title, mm: hit.d / u, text: hit.n.text };
    });
    const shown = [...doc.querySelectorAll('header, footer, #display, .rackhead, #status, #xpatch, #grip')].filter(e => e.getClientRects().length).length;
    return { u, wide, nuts: nuts.length, buttons, shown,
      frame: [f.left - m5.left, f.top - m5.top, f.width - slot, f.height - m5.height],
      panel: [p.left, p.top, p.width / u, p.height / u], scroll: [doc.documentElement.scrollWidth - Math.ceil(f.width), doc.documentElement.scrollHeight - Math.ceil(f.height)] };
  });
  const fits = (g, mm) => g.frame.every(v => near(v, 0, .05)) && near(g.panel[0], 0, .01) && near(g.panel[1], 0, .01) && near(g.panel[2], mm, .01) && near(g.panel[3], 128.5, .01) && g.shown === 0 && g.scroll.every(v => v <= 0);
  const onJacks = g => g.buttons.length === g.nuts && g.buttons.every(b => b.mm < .05 && b.title.toUpperCase().startsWith(b.text));
  let g = await geometry();
  ok('Build: the frame fills the slots of Rastouille and X, and only the panel shows', g.wide && fits(g, 101.3), `${g.u.toFixed(3)} px/mm, panel ${g.panel[2].toFixed(2)} × ${g.panel[3].toFixed(2)} mm, off by ${g.frame.map(v => v.toFixed(3)).join(' ')} px`);
  const before = await lcd('m5');
  await sleep(500);
  const after = await lcd('m5');
  ok('the panel runs with the power off', before.lit > 500 && before.h !== after.h, `${before.lit} lit pixels on the screen`);
  await shot('rastouille-build');

  await page.click('#views [data-v=play]');
  for (let i = 0; i < 4; i++) await page.click('#zoomin');
  await page.locator('.mod[data-u=m5]').scrollIntoViewIfNeeded();
  await sleep(300);
  g = await geometry();
  ok('zoomed in: the frame still fits', fits(g, 101.3), `${g.u.toFixed(3)} px/mm, off by ${g.frame.map(v => v.toFixed(3)).join(' ')} px`);
  ok('zoomed in: the 20 jack buttons sit on the 20 drawn jacks, each with its own legend', g.nuts === 20 && onJacks(g), `worst ${Math.max(...g.buttons.map(b => b.mm)).toFixed(3)} mm`);
  await shot('rastouille-zoom');
  await page.click('#zoomfit');
  await sleep(300);
  g = await geometry();
  ok('at Fit: frame and jacks', fits(g, 101.3) && onJacks(g), `${g.u.toFixed(3)} px/mm, worst ${Math.max(...g.buttons.map(b => b.mm)).toFixed(3)} mm`);

  // ------------------------------------------------------------ outputs
  await page.click('#power');
  await sleep(900);
  const live = await page.evaluate(() => {
    const s = RACK.state, a = s.mods.get('m5').audio, x = s.mods.get('m6').audio;
    return { on: s.audio.on, ins: Object.keys(a.in), outs: Object.keys(a.out), x: Object.keys(x.in), rate: s.audio.ctx.sampleRate, base: s.audio.ctx.baseLatency };
  });
  ok('power gives Rastouille 10 input and 8 output nodes, and X its 2 inputs', live.on && live.ins.length === 10 && live.outs.length === 8 && live.x.join() === 'cv5,cv6', `${live.rate} Hz`);
  await page.evaluate(library);
  await T('setup');

  // Free run: LFO, LFO, random, LFO, with nothing plugged in.
  const pots = await inside('m5', 'channels.map(c => c.p.slice(0, 3))');
  const modes = await inside('m5', 'ids.map(i => read(i, 3))');
  await record([...OUT, ...EOR], 8);
  let r = await Promise.all(OUT.map(n => T('range', n)));
  // README: an LFO or random swings ±5 V at full LEVEL. LEVEL is bipolar around its centre.
  // A ramp mixed with a triangle reaches that on one side only, so the larger side is compared.
  const swing = pots.map(p => 5 * Math.abs(2 * p[2] - 1));
  ok('Free run: modes LFO, LFO, RND, LFO', modes.join() === '0,0,2,0');
  ok('the four outputs move, inside ±5 V, and peak where LEVEL puts them', r.every((x, i) => x.hi <= 5 && x.lo >= -5 && x.hi - x.lo > 2 && (i === 2 ? Math.max(-x.lo, x.hi) <= swing[i] : near(Math.max(-x.lo, x.hi), swing[i], .005))),
    r.map((x, i) => `${x.lo.toFixed(2)}…${x.hi.toFixed(2)} V (LEVEL ±${swing[i].toFixed(2)})`).join(', '));
  // README: RATE runs from 64 s a cycle to 16 Hz, so the frequency is 2^(10·RATE − 6) Hz.
  const hz = pots.map(p => 2 ** (10 * p[0] - 6));
  let per = await Promise.all([0, 1, 3].map(i => T('period', OUT[i])));
  ok('the LFOs cycle at the rate their RATE knob sets', per.every((p, k) => p.n >= 3 && near(p.mean * hz[[0, 1, 3][k]], 1, .002)),
    per.map((p, k) => `${p.mean.toFixed(4)} s for ${(1 / hz[[0, 1, 3][k]]).toFixed(4)} s`).join(', '));
  r = await Promise.all(EOR.map(n => T('range', n)));
  ok('the EOR gates rest at 0 V while no channel is quantized', r.every(x => x.hi === 0 && x.lo === 0));
  let st = await stats('m5');
  ok('the engine answers a jack 32 ms later', st.delay === .032, st);
  await shot('rastouille-play');

  // How often an output is updated: a random glide at 16 Hz bends at every engine frame.
  await knob('m5', 2, 0).press('End');
  await sleep(300);
  await record([OUT[2]], 2);
  const bends = await T('bends', OUT[2], live.rate / 8000);
  ok('an output takes a new value 8000 times a second', bends.two > .97, `${(100 * bends.two).toFixed(1)} % of the bends on one frame in ${live.rate / 8000} samples`);
  await knob('m5', 2, 0).press('Home');

  // ------------------------------------------------------------ the panel with the mouse
  await turn(knob('m5', 0, 2), 100);                    // LEVEL 1 to the end
  await sleep(250);
  await record([OUT[0]], 2.2);
  r = await T('range', OUT[0]);
  ok('LEVEL 1 dragged fully right: OUT 1 reaches −5 V and stops there', await inside('m5', 'channels[0].p[2]') === 1 && near(r.lo, -5, .0005) && r.hi > 4.9 && r.hi <= 5, `${r.lo.toFixed(3)}…${r.hi.toFixed(3)} V`);
  await turn(knob('m5', 0, 2), -82);                    // back to the centre: 165 px is the whole travel
  await sleep(250);
  await record([OUT[0]], 1);
  r = await T('range', OUT[0]);
  ok('LEVEL 1 dragged to the centre: OUT 1 rests at 0 V', await inside('m5', 'channels[0].p[2]') === .5 && r.hi === 0 && r.lo === 0, `${r.lo}…${r.hi} V`);
  await turn(knob('m5', 0, 2), 100);
  await turn(knob('m5', 0, 0), 33);                     // RATE 1 up by a fifth of its travel
  await sleep(250);
  const rate1 = await inside('m5', 'channels[0].p[0]');
  await record([OUT[0]], 4);
  per = await T('period', OUT[0]);
  ok('RATE 1 dragged up: OUT 1 speeds up by that much', near(rate1, pots[0][0] + .2, .001) && near(per.mean * 2 ** (10 * rate1 - 6), 1, .002), `${per.mean.toFixed(4)} s, was ${(1 / hz[0]).toFixed(4)} s`);

  await panel('m5').locator('[data-mode="1"]').click();
  ok('a click on key 2 selects channel 2', await inside('m5', 'selected()') === 1);
  await turn(panel('m5').locator('#encoder'), 14);
  ok('EDIT dragged up two clicks: the phase of channel 2 moves 10°', await inside('m5', 'read(1, 8)') === 10);
  await panel('m5').locator('#encoder').hover();
  await page.mouse.wheel(0, 100);
  ok('the wheel turns EDIT back one click', await inside('m5', 'read(1, 8)') === 5);
  await panel('m5').locator('#encoder').click();
  const channelMenu = await inside('m5', 'read(1,37) === 1 && read(1,38) === 0 && menuLabel(1) === "QUANTIZER"');
  await panel('m5').locator('#encoder').hover();
  await page.mouse.wheel(0, -100);
  await panel('m5').locator('#encoder').click();
  ok('Quantizer opens one detent from Mode + Shape without changing phase', channelMenu && await inside('m5', 'read(1,37) === 2 && read(1,38) === 0 && read(1,8) === 5'));
  await panel('m5').locator('#encoder').click({ delay: 700 });
  ok('a long push returns from Quantizer to the overview', await inside('m5', 'read(1,37) === 0 && field() === -1 && read(1,2) === -1'));
  ok('a press on the panel selects the module in the rack', await selected() === 'm5' && (await page.textContent('#insp h3')) === 'Rastouille');
  await page.keyboard.press('m');
  const stepped = await inside('m5', 'read(1, 3)');
  await view('m5', 'mode(1, 0)');
  ok('M steps the selected channel to the next mode', stepped === 1);
  await sleep(200);

  // ------------------------------------------------------------ clock and triggers
  // Shared clock: LFO one cycle in two beats, AD, random, LFO one cycle in four beats.
  await view('m5', 'load(0)');
  ok('a patch of the page loads with every jack empty, and is saved with the rack', (await inside('m5', 'ids.map(i => read(i, 3))')).join() === '0,1,2,0' && (await inside('m5', 'channels.every(c => c.tr === 0 && c.cv === 0) && xMask === 0')) && (await rack()).ctl.m5.patch === 0);
  await sleep(200);                                     // what the last patch had computed ahead plays out
  await record([OUT[1]], 1.2);
  r = await T('range', OUT[1]);
  ok('an AD with nothing plugged into TR or CLK stays at 0 V', r.hi === 0 && r.lo === 0);
  await T('clock', 'clk', .5, 30);
  await T('inject', 'clk', 'm5', 'clk');
  await sleep(2600);
  await record([OUT[0], OUT[1], OUT[3], 'test.clk'], 6.2);
  st = await stats('m5');
  const delay = st.delay;
  const beats = await T('cross', 'test.clk', 2, .8);
  per = [await T('period', OUT[0]), await T('period', OUT[3])];
  ok('a 120 BPM clock on CLK reaches every channel: LFO 1 takes two beats, LFO 4 four', near(per[0].mean, 1, .001) && near(per[1].mean, 2, .001) && per[0].spread < .001, `${per[0].mean.toFixed(5)} s and ${per[1].mean.toFixed(5)} s`);
  let on = await T('onsets', OUT[1]);
  let lag = on.map(t => t - beats.filter(b => b < t).pop()).filter(x => x < .2);
  ok('the AD starts on every beat, one fixed delay after the edge', lag.length >= 11 && lag.every(x => x > delay && x < delay + .0004) && spread(lag) < .0002,
    `${lag.length} envelopes, ${ms(Math.min(...lag))} to ${ms(Math.max(...lag))} ms after the edge`);
  r = await T('range', OUT[1]);
  ok('an AD goes from 0 V to +5 V times LEVEL', near(r.lo, 0, .001) && near(r.hi, 5 * (2 * .98 - 1), .03), `${r.lo.toFixed(3)}…${r.hi.toFixed(3)} V`);

  // A second clock on TR 3 takes channels 3 and 4. Channels 1 and 2 stay on CLK.
  await view('m5', 'mode(2, 1)');
  await view('m5', 'mode(3, 1)');
  await knob('m5', 3, 0).dblclick();                    // RATE 4 to the centre: an envelope of 250 ms
  await knob('m5', 3, 2).press('End');
  await T('clock', 'fast', .3, 20);
  await T('inject', 'fast', 'm5', 'tr3');
  await sleep(700);
  await record([OUT[1], OUT[2], OUT[3], 'test.clk', 'test.fast'], 6.1);
  const fast = await T('cross', 'test.fast', 2, .8), slow = await T('cross', 'test.clk', 2, .8);
  const follows = async (name, clock) => { const o = (await T('onsets', name)).filter(t => t > clock[0] + delay); return { n: o.length, all: o.every(t => clock.some(b => near(t - b, delay + .0002, .0003))) }; };
  let f = [await follows(OUT[1], slow), await follows(OUT[2], fast), await follows(OUT[3], fast)];
  ok('a cable in TR 3 clocks channels 3 and 4, channel 2 stays on CLK', f.every(x => x.all) && near(f[0].n, 12, 1) && near(f[1].n, 20, 1) && near(f[2].n, 20, 1), f.map(x => x.n).join(' / ') + ' envelopes in 6.1 s');
  await T('dc', 'zero', 0);
  await T('inject', 'zero', 'm5', 'tr1');
  await sleep(600);
  await record([OUT[1], OUT[2]], 2);
  r = await T('range', OUT[1]);
  on = await T('onsets', OUT[2]);
  ok('a silent cable in TR 1 cuts channels 1 and 2 off CLK', r.hi === 0 && on.length >= 5, `OUT 2 at ${r.hi} V, ${on.length} envelopes on OUT 3`);

  // ------------------------------------------------------------ EOR and the quantizer
  // Harmony: a random melody in C minor on 1, and 2 to 4 follow OUT 1 a third, a fifth and an octave higher.
  await page.evaluate(() => { const s = RACK.state; s.mods.get('m5').audio.plugged('tr1', false); s.mods.get('m5').audio.plugged('tr3', false); });
  await view('m5', 'load(7)');
  await T('clock', 'clk', .5, 20);
  await T('inject', 'clk', 'm5', 'clk');
  await sleep(1600);
  await record([...OUT, ...EOR, 'test.clk'], 6.2);
  const gates = await Promise.all(EOR.map(n => T('pulses', n)));
  const frame = live.rate / 8000;
  ok('each EOR gives a 5 V pulse of 5 ms when its channel changes note', gates.every(gt => gt.length >= 3 && gt.every(p => p.top === 5 && near(p.width, 40 * frame, 1))),
    gates.map(gt => `${gt.length} pulses`).join(', ') + `, ${gates[0][0].width} samples wide`);
  ok('the EOR edges sit on the 8 kHz frames of the engine', gates[0].every(p => (p.at - gates[0][0].at) % frame === 0), gates[0].map(p => (p.at - gates[0][0].at) / frame).join(' '));
  const notes = await page.evaluate(([names, gates]) => names.map((n, c) => {
    // The level 2 ms after each note change, in semitones from 0 V.
    const x = T.last[n];
    return gates[c].map(p => x[p.at + 96] * 12);
  }), [OUT, gates]);
  const cMinor = [0, 2, 3, 5, 7, 8, 10];
  const inScale = notes.every(list => list.every(s => near(s, Math.round(s), .001) && cMinor.includes(((Math.round(s) % 12) + 12) % 12)));
  ok('the quantized outputs sit on notes of C minor, 1 V per octave', inScale, notes.map(list => list.map(s => Math.round(s)).join(' ')).join(' | '));
  const rises = await T('cross', EOR[0], 2.5, 1), clk = await T('cross', 'test.clk', 2, .8);
  lag = rises.filter(t => t > clk[0] + delay).map(t => t - clk.filter(b => b < t).pop());
  ok('the melody steps on the clock, so EOR 1 follows the clock edges', lag.length >= 3 && lag.every(x => near(x, delay + .0002, .0003)), `${ms(Math.min(...lag))} to ${ms(Math.max(...lag))} ms after the edge`);

  // A real cable: EOR 1 fires the kick of Clonk in place of its own pattern.
  await cable(['m5', 'eor1'], ['m12', 't0']);
  let cables = (await rack()).cables;
  ok('a cable dragged from EOR 1 across the panel to the trigger of Clonk', cables.length === 7 && JSON.stringify(cables[6].a) === '["m5","eor1"]' && JSON.stringify(cables[6].b) === '["m12","t0"]', cables[6]);
  await T('clock', 'clk', .5, 20);
  await T('inject', 'clk', 'm5', 'clk');
  await sleep(1600);
  await record([EOR[0], 'm12.out.o0'], 5);
  const hits = await T('cross', EOR[0], 2.5, 1);
  const kick = { after: await T('peaks', 'm12.out.o0', hits, .001, .008), before: await T('peaks', 'm12.out.o0', hits, -.006, 0) };
  ok('the kick starts on each EOR pulse', hits.length >= 3 && kick.after.every(v => v > 3) && kick.before.every(v => v < 2), `${hits.length} pulses, kick at ${kick.after.map(v => v.toFixed(1)).join(' ')} V`);
  await page.click('#undo');
  await sleep(300);

  // ------------------------------------------------------------ real cables into Rastouille
  // Channel 1 stays the LFO of Free run. TR 4 has its own cable, so the kick on TR 3 stops at channel 3.
  await view('m5', 'load(2)');
  await view('m5', 'mode(1, 4)');                        // 2 CV: follows its CV jack
  await view('m5', 'mode(2, 1)');                        // 3 AD
  await view('m5', 'mode(3, 1)');                        // 4 AD
  await knob('m5', 1, 0).press('Home');                  // no slew up
  await knob('m5', 1, 1).press('Home');                  // no slew down
  await knob('m5', 1, 2).press('End');                   // gain +1
  await cable(['m5', 'out1'], ['m5', 'cv2']);
  await cable(['m5', 'out1'], ['m5', 'tr4']);
  await cable(['m12', 'o0'], ['m5', 'tr3']);
  cables = (await rack()).cables.slice(6).map(c => `${c.a.join('.')}>${c.b.join('.')}`);
  ok('three cables with the mouse: OUT 1 to CV 2, OUT 1 to TR 4, Clonk to TR 3', cables.join() === 'm5.out1>m5.cv2,m5.out1>m5.tr4,m12.o0>m5.tr3', cables.join(' '));
  await sleep(600);
  await record([...OUT, 'm12.out.o0'], 8);
  const r1 = await T('range', OUT[0]), r2 = await T('range', OUT[1]);
  const up1 = await T('cross', OUT[0], 0, -1), up2 = await T('cross', OUT[1], 0, -1);
  lag = up2.filter(t => t > up1[0]).map(t => t - up1.filter(b => b < t).pop());
  // The jack is read 1000 times a second, so the copy of a moving voltage is up to 1 ms older than the delay.
  ok('CV 2 through a cable: OUT 2 copies the LFO on OUT 1, one delay later', lag.length >= 3 && near(r2.hi, r1.hi, .012) && near(r2.lo, r1.lo, .012) && lag.every(x => x > delay - .0001 && x < delay + .0015),
    `OUT 1 ${r1.lo.toFixed(3)}…${r1.hi.toFixed(3)} V, OUT 2 ${r2.lo.toFixed(3)}…${r2.hi.toFixed(3)} V, ${ms(Math.min(...lag))} to ${ms(Math.max(...lag))} ms later`);
  const trig = await T('cross', OUT[0], 2, .8);
  on = (await T('onsets', OUT[3])).filter(t => t > trig[0]);
  lag = on.map(t => t - trig.filter(b => b < t).pop());
  ok('TR 4 through a cable: each rise of OUT 1 through 2 V starts the AD of channel 4', on.length >= 3 && near(on.length, trig.length, 1) && lag.every(x => x > delay - .0001 && x < delay + .0005), `${on.length} envelopes for ${trig.length} rises, ${ms(Math.min(...lag))} to ${ms(Math.max(...lag))} ms later`);
  const kicks = await T('cross', 'm12.out.o0', 2, .8);
  on = (await T('cross', OUT[2], .3, .02)).filter(t => t > kicks[0] + .1);
  ok('TR 3 through a cable: the kick of Clonk starts the AD of channel 3', on.length >= 8 && on.every(t => kicks.some(k => t - k > delay && t - k < delay + .012)), `${on.length} envelopes after ${kicks.length} rises of the kick through 2 V`);
  // Dropping a cable on the panel, away from any jack, patches nothing and leaves the panel usable.
  const mid = await centre('.mod[data-u=m5]');
  await drag(await jk('m5', 'out2'), mid, 12);
  await panel('m5').locator('[data-mode="3"]').click();
  ok('a cable dropped on the panel is discarded and the panel still takes the mouse', (await rack()).cables.length === 9 && await inside('m5', 'selected()') === 3);
  for (let i = 0; i < 3; i++) await page.click('#undo');
  await sleep(300);
  ok('undo removes the cables and keeps the engine as it was', (await rack()).cables.length === 6 && (await inside('m5', 'ids.map(i => read(i, 3))')).join() === '0,4,1,1');

  // ------------------------------------------------------------ Rastouille X
  // Channel 1 becomes a voltage source: CV mode with nothing plugged in, and EDIT sets its offset.
  await view('m5', 'mode(0, 4)');
  await panel('m5').locator('[data-mode="0"]').click();
  await turn(panel('m5').locator('#encoder'), 140);       // twenty clicks of 0.1 V
  await sleep(200);
  await record([OUT[0], OUT[1]], .5);
  r = [await T('range', OUT[0]), await T('range', OUT[1])];
  ok('with X beside it the engine knows X is there', await inside('m5', 'xShown') && await page.evaluate(() => RACK.state.mods.get('m5').el.classList.contains('over') && !RACK.state.mods.get('m6').el.classList.contains('still')));
  ok('EDIT gives channel 1 an offset of +2 V. OUT 2 rests at 0 V', near(r[0].hi, 2, .0005) && near(r[0].lo, 2, .0005) && r[1].hi === 0 && r[1].lo === 0, `OUT 1 ${r[0].hi.toFixed(4)} V, OUT 2 ${r[1].lo}…${r[1].hi} V`);
  await cable(['m5', 'out1'], ['m6', 'cv5']);
  cables = (await rack()).cables;
  ok('a cable from OUT 1 to CV 5 of X', cables.length === 7 && JSON.stringify(cables[6].b) === '["m6","cv5"]');
  await sleep(300);
  ok('CV 5 alone feeds the four MOD knobs', (await inside('m5', 'ids.map(i => read(i, 28))')).join() === '1,1,1,1' && await inside('m5', 'xMask') === 1 && near(await inside('m5', 'xVolts[0]'), 2, .001));
  await turn(knob('m5', 1, 3), 100);                      // MOD 2, drawn over the slot of X, fully right
  await sleep(250);
  await record([OUT[1]], .4);
  r = await T('range', OUT[1]);
  ok('MOD 2 dragged fully right adds CV 5 to channel 2: OUT 2 at +2 V', await inside('m5', 'channels[1].p[3]') === 1 && near(r.hi, 2, .002) && near(r.lo, 2, .002), `${r.lo.toFixed(4)} V`);
  await turn(knob('m5', 1, 3), -180);
  await sleep(250);
  await record([OUT[1]], .4);
  r = await T('range', OUT[1]);
  ok('MOD 2 dragged fully left subtracts it: OUT 2 at −2 V', await inside('m5', 'channels[1].p[3]') === 0 && near(r.hi, -2, .002) && near(r.lo, -2, .002), `${r.lo.toFixed(4)} V`);
  ok('a press on the X part of the panel selects X in the rack', await selected() === 'm6');
  // CV 6 takes over MOD 3 and 4 once it is patched.
  await view('m5', 'mode(2, 4)');
  await knob('m5', 2, 0).press('Home');
  await knob('m5', 2, 1).press('Home');
  await knob('m5', 2, 2).press('End');
  await knob('m5', 2, 3).press('End');
  await T('dc', 'six', -1.5);
  await T('inject', 'six', 'm6', 'cv6');
  await sleep(300);
  await record([OUT[1], OUT[2]], .4);
  r = [await T('range', OUT[1]), await T('range', OUT[2])];
  ok('−1.5 V on CV 6 goes to MOD 3 and 4 only: OUT 3 at −1.5 V, OUT 2 unchanged', (await inside('m5', 'ids.map(i => read(i, 28))')).join() === '1,1,2,2' && near(r[1].hi, -1.5, .002) && near(r[1].lo, -1.5, .002) && near(r[0].lo, -2, .002),
    `OUT 3 ${r[1].lo.toFixed(4)} V, OUT 2 ${r[0].lo.toFixed(4)} V`);
  await shot('rastouille-x');

  // Move X away, in Build.
  await page.click('#views [data-v=build]');
  const m18 = await box('.mod[data-u=m18]'), hp = 5.08 * g.u;
  await drag(await centre('.mod[data-u=m6]'), [m18.x + m18.width + 8 * hp, m18.y + m18.height / 2], 20);
  let x = (await rack()).items.find(i => i.u === 'm6');
  g = await geometry();
  ok('X dragged to another row: the frame shrinks to Rastouille alone', x.row === 1 && !g.wide && near(g.frame[2], 0, .05) && near(g.panel[2], 80.98, .02) && g.nuts === 18, `X at row ${x.row + 1}, HP ${x.x + 1}; panel ${g.panel[2].toFixed(2)} mm`);
  await shot('rastouille-apart');
  await page.click('#views [data-v=play]');
  await page.click('#power');
  await sleep(700);
  await record([OUT[0], OUT[1], OUT[2]], .4);
  r = await Promise.all([0, 1, 2].map(i => T('range', OUT[i])));
  const apart = await page.evaluate(() => {
    const s = RACK.state, x = s.mods.get('m6');
    return { audio: x.audio, still: x.el.classList.contains('still'), frames: x.el.querySelectorAll('iframe').length, cable: s.rack.cables.some(c => c.b[0] === 'm6') };
  });
  ok('away from Rastouille X is a picture: no sound object, dimmed, and its cable carries nothing', apart.audio === null && apart.still && apart.frames === 0 && apart.cable && !(await inside('m5', 'xShown')) && r[1].hi === 0 && r[1].lo === 0 && r[2].hi === 0,
    `OUT 2 ${r[1].lo} V, OUT 3 ${r[2].lo} V`);
  ok('the engine kept its state: modes, the offset of channel 1 and the MOD knobs', (await inside('m5', 'ids.map(i => read(i, 3))')).join() === '4,4,4,1' && await inside('m5', 'read(0, 8)') === 20 && near(r[0].lo, 2, .0005)
    && (await inside('m5', 'channels.map(c => c.p[3])')).join() === '0.5,0,1,0.5');
  // Back beside it, with the power on: undo.
  await page.click('#undo');
  await sleep(500);
  x = (await rack()).items.find(i => i.u === 'm6');
  g = await geometry();
  await record([OUT[1]], .4);
  r = await T('range', OUT[1]);
  ok('X put back with the power on is live again, with its knobs where they were', x.row === 0 && x.x === 50 && g.wide && fits(g, 101.3) && await inside('m5', 'xShown') && near(r.lo, -2, .002) && near(r.hi, -2, .002), `OUT 2 ${r.lo.toFixed(4)} V`);

  // ------------------------------------------------------------ two Rastouilles
  await page.click('#views [data-v=build]');
  await page.click('.tile[data-id=rastouille] .tb');
  await sleep(700);
  const second = (await rack()).items.filter(i => i.id === 'rastouille').pop();
  ok('a second Rastouille fits in row 2', second.u !== 'm5' && second.row === 1, second);
  await page.click('#views [data-v=play]');
  await page.click('#power');
  await sleep(600);
  await view(second.u, 'load(7)');
  await sleep(300);
  const two = [await inside('m5', 'ids.map(i => read(i, 3))'), await inside(second.u, 'ids.map(i => read(i, 3))')];
  const ctl = (await rack()).ctl;
  ok('each Rastouille has its own engine and its own saved patch', two[0].join() === '4,4,4,1' && two[1].join() === '2,4,4,4' && ctl.m5.patch === 2 && ctl[second.u].patch === 7
    && await page.evaluate(u => RACK.state.mods.get(u).view.el.contentWindow.eval('wasm') !== RACK.state.mods.get('m5').view.el.contentWindow.eval('wasm'), second.u));
  await knob(second.u, 0, 2).press('End');
  await sleep(300);
  await record([OUT[0], OUT[1], `${second.u}.out.out1`], 6.5);
  r = await Promise.all([OUT[0], OUT[1], `${second.u}.out.out1`].map(n => T('range', n)));
  ok('both play at once: the first holds its +2 V and −2 V, the second moves at full LEVEL', near(r[0].lo, 2, .0005) && near(r[0].hi, 2, .0005) && near(r[1].lo, -2, .002) && near(r[1].hi, -2, .002) && r[2].hi - r[2].lo > .2
    && await inside(second.u, 'channels[0].p[2]') === 1 && await inside('m5', 'channels[0].p[2]') !== 1,
    `first OUT 1 ${r[0].lo.toFixed(3)} V, OUT 2 ${r[1].lo.toFixed(3)} V; second OUT 1 ${r[2].lo.toFixed(2)}…${r[2].hi.toFixed(2)} V`);
  g = await page.evaluate(u => { const s = RACK.state, m = s.mods.get(u).el.getBoundingClientRect(), f = s.mods.get(u).view.el.getBoundingClientRect(); return [f.left - m.left, f.top - m.top, f.width - m.width, f.height - m.height]; }, second.u);
  ok('the second frame fills its own slot', g.every(v => near(v, 0, .05)));
  ok('the player pages store nothing in the browser', JSON.stringify(await page.evaluate(() => Object.keys(localStorage))) === JSON.stringify(first.stored), first.stored.join(' '));

  // ------------------------------------------------------------ power
  const end = [await stats('m5'), await stats(second.u)];
  await page.click('#power');
  await sleep(300);
  const off = await page.evaluate(() => ({ on: RACK.state.audio.on, audio: [...RACK.state.mods.values()].filter(m => m.audio).length }));
  const dark = await lcd('m5');
  await sleep(500);
  ok('power off: the sound objects are gone and the panel keeps running', !off.on && off.audio === 0 && (await lcd('m5')).h !== dark.h);
  await panel('m5').locator('[data-mode="0"]').click();
  ok('and the panel still takes the mouse', await inside('m5', 'selected()') === 0);
  await view('m5', 'load(2)');
  await page.click('#power');
  await sleep(700);
  await record([OUT[3]], 2.5);
  r = await T('range', OUT[3]);
  ok('power on again: OUT 4 moves', r.hi - r.lo > 5, `${r.lo.toFixed(2)}…${r.hi.toFixed(2)} V`);
  ok('the player pages made no sound of their own', await inside('m5', 'audio') === null && await inside(second.u, 'audio') === null);
  // A change of cables holds the page up for longer than the delay. The outputs wait: that is counted, and allowed.
  ok('over the whole run the delay stayed at 32 ms', end.every(e => e.delay === .032), end);
  await shot('rastouille-two');

  // A page that is held up all the time: 40 ms out of every 50, for three seconds.
  await page.evaluate(() => new Promise(done => {
    let n = 0;
    const id = setInterval(() => { for (const t = performance.now(); performance.now() - t < 40;); if (++n === 60) { clearInterval(id); done(); } }, 50);
  }));
  const held = await stats('m5');
  await sleep(1500);
  await record([OUT[3]], 2.5);
  per = await T('period', OUT[3]);
  st = await stats('m5');
  ok('a page that keeps falling behind gets a longer delay, and then the outputs run dry no more', held.delay > .04 && held.delay <= .1 && st.dry === held.dry && near(per.mean, 1.1487, .002), `${ms(held.delay)} ms after ${held.dry - end[0].dry} dry spells; LFO 4 ${per.mean.toFixed(4)} s`);

  // ------------------------------------------------------------ the panel is saved with the rack
  // Read here from the engine itself, in the order the rack saves it: RATE, SHAPE, LEVEL, MOD, MOD source, mode, link,
  // CV source, target, depth, setting, reset or hold, shape, its amount, scale, root, octave, degree, hysteresis, delay, notes.
  const PANEL = '({ sel: selected(), ch: ids.map(i => [...channels[i].p.map(v => +v.toFixed(4)), xSource[i], ...[3, 4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 18, 19, 20, 21].map(k => read(i, k))]) })';
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const opened = async u => {
    await page.waitForFunction(u => RACK.state.mods.get(u)?.view?.ready, u, { timeout: 8000 });
    await page.evaluate(u => RACK.state.mods.get(u).view.ready.then(() => 1), u);
  };
  const keys = async (...list) => { for (const k of list) await page.keyboard.press(k); };
  await view('m5', 'load(2)');
  const fresh = await inside('m5', PANEL);
  ok('a patch just loaded leaves no panel in the rack', (await rack()).ctl.m5.panel == null);
  await turn(knob('m5', 0, 0), 33);                                 // RATE 1 up a fifth of its travel
  await panel('m5').locator('[data-mode="1"]').click();             // channel 2 ...
  await keys('m');                                                  // ... from LFO to AD
  const edit = panel('m5').locator('#encoder');
  await edit.click();
  await keys('ArrowUp', 'ArrowUp', 'ArrowUp', 'Enter');            // Channel menu → CV IN
  await keys('ArrowUp');                                            // CV 3
  await keys('Enter', 'ArrowUp', 'Enter');                          // return, then open TARGET
  await keys('ArrowUp');                                            // onto SHAPE
  await keys('Enter', 'ArrowUp', 'Enter');                          // return, then open DEPTH
  await keys('ArrowDown', 'ArrowDown', 'ArrowDown', 'Escape');      // at 85%
  await keys('q', 'ArrowUp', 'ArrowUp', 'ArrowUp', 'Enter', 'ArrowUp', 'ArrowUp', 'Escape');   // the pitch page: Minor, in D
  await sleep(500);
  const set = await inside('m5', PANEL);
  r = await rack();
  ok('what a hand sets on the panel is saved with the rack', same(r.ctl.m5.panel, set) && !same(set, fresh) && set.sel === 1 && near(set.ch[0][0], fresh.ch[0][0] + .2, .03)
    && same(set.ch[1].slice(5, 10), [1, 0, 2, 1, 85]) && same(set.ch[1].slice(14, 16), [3, 2]), `channel 2: ${set.ch[1].join(' ')}`);
  await page.reload();
  await opened('m5');
  const back = await inside('m5', PANEL), at = (await rack()).at;
  await sleep(700);
  ok('a reload brings the panel back as it was', same(back, set), `channel 2: ${back.ch[1].join(' ')}`);
  ok('and a panel nobody touches writes nothing', (await rack()).at === at);
  // The panel hands a change to the rack 120 ms after it, and the rack saves it 300 ms later. Leaving waits for neither.
  await Promise.all([page.waitForEvent('load'), inside('m5', `for (const type of ['pointerdown', 'pointerup'])
    document.querySelector('[data-mode="0"]').dispatchEvent(new PointerEvent(type, { bubbles: true, pointerId: 1 }));
    parent.location.reload()`)]);
  await opened('m5');
  ok('a panel changed just before the page is left is saved', set.sel === 1 && await inside('m5', 'selected()') === 0);

  // Every setting at once, from a link: a PING with a scale of its own, a linked AD, a looping RND and a CV channel.
  const hard = { sel: 2, ch: [
    [.1234, .5, .9, .75, 2, 3, 0, 2, 1, -45, 35, 0, 4, 55, 12, 3, -2, 4, 10, 1, 10],
    [.3, .25, 1, .5, 0, 1, 2, 1, 2, 100, -60, 0, 3, 50, 0, 0, 0, 0, 4, 1, 0],
    [0, .0001, .5, .25, 3, 2, 0, 0, 0, 5, 7, 1, 0, 0, 5, 11, 4, -12, 0, 0, 1451],
    [1, .6667, .02, .5, 1, 4, 0, 6, 0, 100, -23, 1, 0, 0, 1, 0, 0, 0, 25, 5, 4095]] };
  const pair = { name: 'Panel', rows: 1, hp: 84, ideas: [], cables: [], ctl: { m1: { patch: 0, panel: hard } },
    items: [{ u: 'm1', id: 'rastouille', row: 0, x: 0 }, { u: 'm2', id: 'rastouille-x', row: 0, x: 16 }] };
  await page.goto(PAGE + '#rack=' + Buffer.from(JSON.stringify(pair)).toString('base64url'));
  await page.reload();                                // a link with only a new hash does not load the page again
  await opened('m1');
  const got = await inside('m1', PANEL);
  ok('a saved panel opens from a link, setting for setting', same(got, hard), got.ch.map((c, i) => c.map((v, k) => v === hard.ch[i][k] ? '' : `ch${i + 1}[${k}] ${v} for ${hard.ch[i][k]}`).filter(Boolean)).flat().join(', '));
  await sleep(1200);
  ok('and stays so while the engine runs', same(await inside('m1', PANEL), hard) && same((await rack()).ctl.m1.panel, hard));
});
