#!/usr/bin/env node
/* Drive Tapage and Nocturne in rack/index.html from disk, in headless Chrome: compare the live fronts with their slots,
   play the panel with the mouse, patch the inputs with cables and time the pulses on the jacks to the sample.

   It needs playwright-core and an installed Chrome:

       NODE_PATH=/path/to/node_modules node rack/tools/check-tapage.cjs [folder for screenshots]

   The exit code is 1 when a check fails. It takes a minute and a half: a clock is checked by waiting for its bars. */
const { PAGE, ok, near, run } = require('./harness.cjs');
/** Milliseconds between successive times given in seconds. */
const gaps = times => times.slice(1).map((t, i) => (t - times[i]) * 1000);
const range = list => list.length ? `${Math.min(...list).toFixed(4)} to ${Math.max(...list).toFixed(4)} ms, ${list.length} gaps` : 'no gaps';
const every = (list, want, tol) => list.length > 0 && list.every(g => near(g, want, tol));

run(async ({ context, page, shot, sleep, rack, box, centre, drag, jack, selected }) => {
  // Helpers inside the page. They also land in the frames, where nothing calls them.
  await context.addInitScript(() => {
    window.CHECK = {
      log: {}, taps: {},
      /** Note every rise and fall on these output jacks, "m1.a", with its audio time. A change to the rack unplugs the taps:
          call this again. A tap keeps its probe, because a new one is deaf for some tens of milliseconds while it starts. */
      tap(names) {
        const s = RACK.state, ctx = s.audio.ctx;
        for (const [n, t] of Object.entries(this.taps)) {
          try { t.node?.disconnect(t.probe.node); } catch { /* the rack did it */ }
          t.node = null;
        }
        for (const n of names) {
          const [u, j] = n.split('.'), log = this.log[n] ||= { rise: [], fall: [] };
          const t = this.taps[n] ||= { probe: RACK.signal.probe(ctx, { rise: at => log.rise.push(at), fall: at => log.fall.push(at) }) };
          t.node = s.mods.get(u).audio.out[j];
          t.node.connect(t.probe.node);
        }
      },
      clear() { for (const l of Object.values(this.log)) l.rise.length = l.fall.length = 0; },
      clock(u) {
        const p = RACK.state.mods.get(u).view.page, t = p.t;
        return { running: t.running, bpm: t.bpm, base: t.base, goal: t.goal, phase: t.phase, bar: t.bar, beat: t.beat, pattern: t.pattern,
          length: t.length, next: t.nextLength, selected: p.selected, ext: p.ext, ratios: t.clocks.map(c => c.ratio.label), panel: p.state() };
      },
    };
  });
  const clock = u => page.evaluate(u => CHECK.clock(u), u);
  const ready = (...us) => page.waitForFunction(us => us.every(u => RACK.state.mods.get(u)?.view?.page), us, { timeout: 8000 });
  /** A control on the panel inside the frame of a Tapage. */
  const key = (u, sel) => page.frameLocator(`.mod[data-u=${u}] iframe`).locator(sel);
  const press = (u, sel) => key(u, sel).click();
  const spot = async (u, sel) => { const b = await key(u, sel).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const patch = async (from, to) => { await drag(await jack(...from), await jack(...to), 16); await sleep(120); };
  const unpatch = async (u, j) => { await page.mouse.click(...await jack(u, j), { button: 'right' }); await sleep(120); };
  /** A probe that starts or is plugged while a pulse is high reports it as a rise. Wait until that is behind. */
  const tap = async names => { await page.evaluate(names => CHECK.tap(names), names); await sleep(150); };
  /** Rises and falls on the tapped jacks over this many milliseconds. */
  async function record(ms, before) {
    await page.evaluate(() => CHECK.clear());
    if (before) await before();
    await sleep(ms);
    return page.evaluate(() => JSON.parse(JSON.stringify(CHECK.log)));
  }
  /** Lowest and highest voltage on output jacks over 0.68 s. */
  const levels = names => page.evaluate(async names => {
    const s = RACK.state, ctx = s.audio.ctx, buf = new Float32Array(32768), out = {};
    const scopes = names.map(n => { const [u, j] = n.split('.'), a = new AnalyserNode(ctx, { fftSize: 32768 }); s.mods.get(u).audio.out[j].connect(a); return [n, a, s.mods.get(u).audio.out[j]]; });
    await new Promise(r => setTimeout(r, 800));
    for (const [n, a, node] of scopes) { a.getFloatTimeDomainData(buf); out[n] = [Math.min(...buf), Math.max(...buf)]; node.disconnect(a); }
    return out;
  }, names);
  /** Frame, fronts and slots of a Tapage and the Nocturne on its right, in page pixels: [left, top, right, bottom]. */
  const geometry = (u, v) => page.evaluate(([u, v]) => {
    const s = RACK.state, r = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
    const host = s.mods.get(u), f = r(host.el.querySelector('iframe')), d = host.view.page.doc;
    const inside = id => r(d.getElementById(id)).map((x, i) => x + f[i % 2]);
    return { frame: f, slot: r(host.el), face: inside('face'), over: host.el.classList.contains('over'), unit: host.api.unit,
      next: v ? r(s.mods.get(v).el) : null, night: v ? inside('night') : null };
  }, [u, v]);
  const match = (a, b, tol = .6) => a.every((x, i) => near(x, b[i], tol));
  /** Wait for the first beat of a bar, so that the keys pressed next all land on the same bar line. */
  const downbeat = u => page.waitForFunction(u => { const t = RACK.state.mods.get(u).view.page.t; return t.running && t.beat === 1; }, u, { polling: 20 });
  /** A tap made while a pulse is high reports that pulse again, up to 2 ms late. Count each pulse once. */
  const once = times => times.filter((t, i) => i === 0 || t - times[i - 1] > .0021);
  /** Pulses against a steady grid of this period in seconds: how many, over how many periods, how many on the sample. */
  function onGrid(times, period, sample) {
    const steps = once(times).map(t => (t - times[0]) / period), miss = x => Math.abs(x - Math.round(x)) * period;
    const near = steps.every(x => miss(x) < .0021);
    return { n: steps.length, periods: Math.round(steps.at(-1)), exact: steps.filter(x => miss(x) * 1000 < sample).length,
      near, whole: near && steps.length === Math.round(steps.at(-1)) + 1 };
  }
  /** How far each jack button of the rack is from the jack the page draws, in pixels. */
  const offsets = (host, u, ports) => page.evaluate(([host, u, ports]) => {
    const s = RACK.state, h = s.mods.get(host), f = h.el.querySelector('iframe').getBoundingClientRect();
    const drawn = [...h.view.page.doc.querySelectorAll(ports)];
    return [...s.mods.get(u).el.querySelectorAll('.jk')].map((b, i) => {
      const a = b.getBoundingClientRect(), p = drawn[i].querySelector('.socket').getBoundingClientRect();
      return Math.hypot(a.x + a.width / 2 - f.x - p.x - p.width / 2, a.y + a.height / 2 - f.y - p.y - p.height / 2);
    });
  }, [host, u, ports]);

  // ------------------------------------------------------------ the fronts in the default rack
  await page.goto(PAGE);
  await ready('m1');
  let r = await rack();
  const first = r.items.slice(0, 2);
  ok('the default rack has Tapage with Nocturne on its right', first[0].id === 'tapage' && first[1].id === 'nocturne' && first[1].x === first[0].x + 10);
  ok('the engine is registered', await page.evaluate(() => !!RACK.state.engines.tapage));
  const jackList = await page.evaluate(() => ['tapage', 'nocturne'].map(id => RACK.state.engines.tapage.jacks({ id }).map(j => `${j.id}:${j.dir}`).join(' ')));
  ok('ten outputs on Tapage, nine inputs and six outputs on Nocturne', jackList[0].split(' ').length === 10 && !jackList[0].includes(':in')
    && jackList[1].split(' ').filter(j => j.endsWith(':in')).length === 9 && jackList[1].split(' ').filter(j => j.endsWith(':out')).length === 6, jackList);
  let g = await geometry('m1', 'm2');
  ok('one frame covers both slots', g.over && match(g.frame, [g.slot[0], g.slot[1], g.next[2], g.slot[3]]), g.frame.map(x => x.toFixed(1)).join(' '));
  ok('the Tapage panel fills its slot', match(g.face, g.slot), `panel ${g.face.map(x => x.toFixed(1)).join(' ')}, slot ${g.slot.map(x => x.toFixed(1)).join(' ')}`);
  ok('the Nocturne panel fills its slot', match(g.night, g.next), `panel ${g.night.map(x => x.toFixed(1)).join(' ')}, slot ${g.next.map(x => x.toFixed(1)).join(' ')}`);
  await shot('tapage-build');

  // Build view: the panel is a picture to the mouse.
  let c = await spot('m1', '#run');
  await page.mouse.click(...c);
  ok('in Build view a click selects the module and leaves the clock alone', await selected() === 'm1' && (await clock('m1')).running);
  await page.keyboard.press('Escape');

  // Play view: jack buttons on the drawn jacks, at three zooms.
  await page.click('#views [data-v=play]');
  const fits = [];
  for (const zoom of ['fit', 'in', 'in', 'in', 'out', 'out', 'out', 'out', 'out']) {
    if (zoom !== 'fit') await page.click(zoom === 'in' ? '#zoomin' : '#zoomout');
    await sleep(60);
    g = await geometry('m1', 'm2');
    const off = [...await offsets('m1', 'm1', '#ports .port'), ...await offsets('m1', 'm2', '#night .port')];
    fits.push({ unit: g.unit, off: Math.max(...off), n: off.length, panels: match(g.face, g.slot) && match(g.night, g.next) && match(g.frame, [g.slot[0], g.slot[1], g.next[2], g.slot[3]]) });
    if (fits.length === 4) {
      await shot('tapage-pair', { x: g.slot[0] - 6, y: g.slot[1] - 6, width: g.next[2] - g.slot[0] + 12, height: g.slot[3] - g.slot[1] + 12 });
      await page.addStyleTag({ content: '.jk.shown{outline:1px solid #3f3;outline-offset:-1px}.jk.shown[data-dir=in]{outline-color:#4bf}' });
      await page.evaluate(() => document.querySelectorAll('.jk').forEach(b => b.classList.add('shown')));
      await shot('tapage-pair-jacks', { x: g.slot[0] - 6, y: g.slot[1] - 6, width: g.next[2] - g.slot[0] + 12, height: g.slot[3] - g.slot[1] + 12 });
      await page.evaluate(() => document.querySelectorAll('.jk').forEach(b => b.classList.remove('shown')));
    }
  }
  ok('the 25 jack buttons sit on the drawn jacks at every zoom', fits.every(f => f.n === 25 && f.off < .5 && f.panels),
    fits.map(f => `${f.unit.toFixed(2)} px/mm: ${f.off.toFixed(2)} px`).join(', '));
  await page.click('#zoomfit');

  // The panel with the mouse, power off.
  const only = await page.evaluate(() => {
    const p = RACK.state.mods.get('m1').view.page, shown = id => getComputedStyle(p.doc.querySelector(id)).display !== 'none';
    return { aside: shown('aside'), face: shown('#face'), sound: /AudioContext|createOscillator/.test(p.doc.documentElement.outerHTML) };
  });
  ok('only the panels show, and the page has no sound of its own', only.face && !only.aside && !only.sound, only);
  const lcd = () => key('m1', '#lcd').getAttribute('aria-label');
  const screen1 = await lcd();
  await sleep(600);
  const screen2 = await lcd();
  ok('the screen counts the beats', screen1 !== screen2 && /beat \d/.test(screen2), screen2.slice(0, 60));
  await press('m1', '#run');
  let k = await clock('m1');
  ok('the Play key stops and rewinds', !k.running && k.bar === 1 && k.beat === 1 && k.phase === 0, k);
  // Hold PTN and turn: the pattern is one bar long, so PTN fires every bar below.
  await drag(await spot('m1', '[data-when=ptn]'), await spot('m1', '#encoder'), 4, async () => { for (let i = 0; i < 3; i++) await page.mouse.wheel(0, 100); });
  ok('PTN held with the encoder turned sets the pattern length', (await clock('m1')).length === 1, (await clock('m1')).length + ' bar');
  await page.mouse.move(...await spot('m1', '#encoder'));
  for (let i = 0; i < 2; i++) await page.mouse.wheel(0, -100);
  await press('m1', '#encoder');
  const set130 = (await clock('m1')).base;
  await page.mouse.move(...await spot('m1', '#encoder'));
  for (let i = 0; i < 2; i++) await page.mouse.wheel(0, 100);
  await press('m1', '#encoder');
  ok('the encoder turns and its push sets the tempo', set130 === 130 && (await clock('m1')).base === 128, `${set130} then ${(await clock('m1')).base} BPM`);
  await sleep(400);
  const off = await page.evaluate(() => ({ audio: RACK.state.mods.get('m1').audio, on: RACK.state.audio.on }));
  ok('with the power off there are no audio objects', !off.on && off.audio == null);

  // ------------------------------------------------------------ the jacks
  await page.click('#power');
  await sleep(500);
  const rate = await page.evaluate(() => RACK.state.audio.ctx.sampleRate);
  const sample = 1000 / rate * 1.01;                // one sample, in ms
  const beat = bpm => 60000 / bpm;
  const names = ['a', 'b', 'c', 'run', 'reset', 'd', 'e', 'f', 'bar', 'ptn'].map(j => 'm1.' + j).concat([...'ghijkl'].map(j => 'm2.' + j));
  await tap(names);
  let log = await record(8300, () => press('m1', '#run'));
  const t0 = log['m1.a'].rise[0];
  const together = names.map(n => (log[n].rise[0] - t0) * 1000);
  ok('start: twelve clocks, RUN, RESET, BAR and PTN rise on the same sample', together.every(d => Math.abs(d) < sample), together.map(d => d.toFixed(3)).join(' '));
  ok('RESET fires once at start', log['m1.reset'].rise.length === 1);
  const q = beat(128);
  const want = { 'm1.a': q, 'm1.b': q / 2, 'm1.c': q / 4, 'm1.d': q / 24, 'm1.e': q / 3, 'm1.f': q * 2, 'm1.bar': q * 4, 'm1.ptn': q * 4,
    'm2.g': q * 4, 'm2.h': q * 8, 'm2.i': q * 16, 'm2.j': q * 2 / 3, 'm2.k': q * 4 / 5, 'm2.l': q * 4 / 7 };
  const periods = Object.entries(want).map(([n, p]) => ({ n, p, gaps: gaps(log[n].rise) }));
  ok('128 BPM: every clock keeps its period to the sample, from the first pulse', periods.every(x => every(x.gaps, x.p, sample)),
    periods.map(x => `${x.n.slice(3)} ${x.p.toFixed(3)}: ${range(x.gaps)}`).join(' | '));
  const widths = names.filter(n => n !== 'm1.run').flatMap(n => log[n].fall.map((f, i) => (f - log[n].rise[i]) * 1000));
  ok('pulses are 2 ms wide', every(widths, 2, sample), range(widths));
  ok('RUN rises once and stays high', log['m1.run'].rise.length === 1 && log['m1.run'].fall.length === 0);
  let v = await levels(['m1.d', 'm1.run', 'm2.j']);
  ok('pulses are 0 to 5 V, RUN holds 5 V', v['m1.d'][0] === 0 && v['m1.d'][1] === 5 && v['m2.j'][1] === 5 && v['m1.run'][0] === 5 && v['m1.run'][1] === 5, v);

  log = await record(700, () => press('m1', '#run'));
  const fall = log['m1.run'].fall[0];
  const after = names.filter(n => n !== 'm1.run').flatMap(n => log[n].rise.filter(t => t > fall));
  ok('stop: RUN falls and no pulse follows it', fall > 0 && after.length === 0 && !(await clock('m1')).running, `${after.length} pulses after the fall`);
  await tap(['m1.a', 'm1.d', 'm1.reset', 'm1.run']);
  log = await record(1500, () => press('m1', '#run'));
  ok('a second start sends RESET again, with the clocks', log['m1.reset'].rise.length === 1 && Math.abs(log['m1.reset'].rise[0] - log['m1.a'].rise[0]) * 1000 < sample
    && every(gaps(log['m1.a'].rise), q, sample) && every(gaps(log['m1.d'].rise), q / 24, sample), `A ${range(gaps(log['m1.a'].rise))}, D ${range(gaps(log['m1.d'].rise))}`);

  // Tempo: a step on the next bar, a bend while a key is held, a ramp over one bar. D is 24 pulses per beat.
  const within = (list, lo, hi) => list.length > 0 && list.every(x => x >= lo - sample && x <= hi + sample);
  const count = (list, p) => list.filter(x => near(x, p, sample)).length;
  /** Every gap is `from`, then every gap is `to`. */
  const stepped = (list, from, to) => { const i = list.findIndex(x => !near(x, from, sample)); return i > 0 && every(list.slice(i), to, sample); };
  await downbeat('m1');
  log = await record(4300, async () => { await press('m1', '#plus'); await press('m1', '#plus'); });
  let d = gaps(log['m1.d'].rise), a = gaps(log['m1.a'].rise);
  ok('two taps on + step to 130 BPM on the next bar: no pulse lost or doubled', (await clock('m1')).base === 130 && stepped(d, q / 24, beat(130) / 24) && stepped(a, q, beat(130)),
    `D ${count(d, q / 24)} gaps of ${(q / 24).toFixed(3)} then ${count(d, beat(130) / 24)} of ${(beat(130) / 24).toFixed(3)} ms; A ${a.map(x => x.toFixed(2)).join(' ')}`);
  c = await spot('m1', '#minus');
  log = await record(1700, async () => { await page.mouse.move(...c); await page.mouse.down(); await sleep(900); await page.mouse.up(); });
  d = gaps(log['m1.d'].rise);
  const slow = beat(130) / 24 / .97;
  ok('− held bends the tempo down 3% and back: no pulse lost or doubled', within(d, beat(130) / 24, slow) && count(d, slow) > 20 && near(d.at(-1), beat(130) / 24, sample) && (await clock('m1')).base === 130,
    `D ${range(d)}, ${count(d, slow)} at ${slow.toFixed(3)} ms`);
  await downbeat('m1');
  log = await record(4400, async () => { await press('m1', '#ramp'); for (let i = 0; i < 8; i++) await press('m1', '#plus'); });
  d = gaps(log['m1.d'].rise);
  const falling = d.every((x, i) => i === 0 || x <= d[i - 1] + sample);
  ok('a ramp to 138 BPM over one bar shortens the period steadily', (await clock('m1')).base === 138 && falling && within(d, beat(138) / 24, beat(130) / 24)
    && near(d[0], beat(130) / 24, sample) && near(d.at(-1), beat(138) / 24, sample) && count(d, beat(138) / 24) > 10, `D ${range(d)}`);
  for (let i = 0; i < 5; i++) await press('m1', '#ramp');            // back to Step

  // A ratio set on the panel reaches the jack, and is saved with the rack.
  await tap(['m1.a', 'm2.l', 'm1.d']);
  await press('m1', '#out');
  await press('m1', '#ports .port[data-jack="0"] .pinlabel');
  ok('a click on a jack label selects that clock', (await clock('m1')).selected === 0);
  await press('m1', '#ramp');                                       // ×4 in OUT mode
  await press('m1', '#minus');
  ok('− in OUT mode steps back through all twelve clocks', (await clock('m1')).selected === 11);
  await press('m1', '[data-when=ptn]');                             // ×2 in OUT mode
  await sleep(2000);
  log = await record(1500);
  k = await clock('m1');
  r = await rack();
  ok('×4 set on the panel for A reaches the jack on the next bar', k.ratios[0] === '×4' && every(gaps(log['m1.a'].rise), beat(138) / 4, sample), `A ${range(gaps(log['m1.a'].rise))}`);
  ok('×2 set for L reaches the Nocturne jack', k.ratios[11] === '×2' && every(gaps(log['m2.l'].rise), beat(138) / 2, sample), `L ${range(gaps(log['m2.l'].rise))}`);
  ok('the ratios are saved with the rack, not in the storage of the browser', r.ctl.m1.ratios[0] === '×4' && r.ctl.m1.ratios[11] === '×2' && r.ctl.m1.ratios.length === 12
    && await page.evaluate(() => Object.keys(localStorage).every(key => !/tapage|mesure/.test(key))), r.ctl.m1.ratios.join(' '));
  await press('m1', '#ports .port[data-jack="0"] .pinlabel');
  await press('m1', '#encoder');                                    // enter ratio editing
  await page.mouse.move(...await spot('m1', '#encoder'));
  for (let i = 0; i < 6; i++) await page.mouse.wheel(0, 100);        // ×4 down to ×1
  await press('m1', '#encoder');
  await press('m1', '#out');
  await sleep(2000);
  ok('the ratio picker sets A back to ×1', (await clock('m1')).ratios[0] === '×1');

  // The rack rebuilds every audio object when a cable changes. The clock must stay on its grid.
  await patch(['m1', 'a'], ['m12', 't0']);
  r = await rack();
  ok('a cable dragged from a Tapage jack to the trigger of the Clonk stand-in', r.cables.some(x => x.a.join() === 'm1,a' && x.b.join() === 'm12,t0'));
  await tap(['m1.a', 'm12.o0']);
  log = await record(2400);
  // The kick rings for a while: a hit is the first rise after 150 ms of quiet. The record may begin inside a ring.
  const beats = log['m1.a'].rise;
  const hits = log['m12.o0'].rise.filter(t => t >= beats[0]).filter((t, i, all) => i === 0 || t - all[i - 1] > .15);
  const late = hits.map(t => (t - beats.filter(x => x <= t).at(-1)) * 1000);
  ok('clock A plays the kick on every beat', beats.length >= 5 && Math.abs(hits.length - beats.length) <= 1 && late.every(x => x >= 0 && x < 3), `${hits.length} hits for ${beats.length} pulses, ${Math.max(...late).toFixed(2)} ms after the edge at most`);
  await tap(['m1.d']);
  /** Undo and redo the cable eight times. The time each rebuild takes, in ms. */
  const rebuilds = () => page.evaluate(async () => {
    const took = [];
    CHECK.clear();
    for (let i = 0; i < 8; i++) {
      await new Promise(r => setTimeout(r, 150));
      const from = performance.now();
      document.querySelector(i % 2 ? '#redo' : '#undo').click();
      took.push(performance.now() - from);
      CHECK.tap(['m1.d']);
    }
    await new Promise(r => setTimeout(r, 300));
    return took;
  });
  // What a cable carries. Every cable of the rack is out while the rack rebuilds, which is the time the other engines
  // take to make their audio objects. The pulses of that time do not arrive. The others stay on the grid.
  let took = await rebuilds();
  log = await page.evaluate(() => JSON.parse(JSON.stringify(CHECK.log)));
  const tick = beat(138) / 24;
  let grid = onGrid(log['m1.d'].rise, tick / 1000, sample);
  const missing = grid.periods + 1 - grid.n, room = took.reduce((sum, ms) => sum + Math.ceil(ms / tick) + 1, 0);
  ok('eight rebuilds of the audio objects: a cable from D misses only the pulses of the rebuilds', grid.near && grid.n > 60 && missing <= room && grid.exact >= grid.n - 8,
    `${grid.n} pulses over ${grid.periods} periods, ${missing} missing, rebuilds of ${Math.min(...took).toFixed(0)} to ${Math.max(...took).toFixed(0)} ms`);
  // The clock itself, on a tap that the rebuilds do not unplug.
  await page.evaluate(() => { CHECK.tap(['m1.d']); RACK.state.mods.get('m1').audio.out.d.disconnect = () => {}; });
  await sleep(150);
  took = await rebuilds();
  log = await page.evaluate(() => { delete RACK.state.mods.get('m1').audio.out.d.disconnect; return JSON.parse(JSON.stringify(CHECK.log)); });
  grid = onGrid(log['m1.d'].rise, tick / 1000, sample);
  ok('and the clock loses, doubles or moves no pulse of D', grid.whole && grid.n > 60 && grid.exact === grid.n, `${grid.n} pulses over ${grid.periods} periods, ${grid.exact} on the sample`);

  // Cables into Nocturne. RUN is 5 V while the clock runs: as a CV it asks TEMPO for 140 BPM.
  await patch(['m1', 'run'], ['m2', 'tempo']);
  r = await rack();
  ok('a cable dragged onto a Nocturne input', r.cables.some(x => x.a.join() === 'm1,run' && x.b.join() === 'm2,tempo'));
  await sleep(2100);
  await tap(['m1.b']);
  log = await record(1200);
  ok('TEMPO CV: 5 V commands 140 BPM on the next bar', (await clock('m1')).base === 140 && every(gaps(log['m1.b'].rise), beat(140) / 2, sample), `B ${range(gaps(log['m1.b'].rise))}`);
  await unpatch('m2', 'tempo');
  await sleep(400);
  k = await clock('m1');
  ok('the tempo stays when the CV cable is pulled, and the empty BARS jack left the length alone', k.base === 140 && k.goal === 140 && k.length === 1 && k.next == null, k.base);
  await patch(['m1', 'bar'], ['m2', 'plus']);
  await sleep(4200);
  k = await clock('m1');
  ok('BAR patched into +1 adds one BPM per bar', k.base >= 141 && k.base <= 143 && k.goal === k.base + 1, `${k.base} BPM after two bars, ${k.goal} queued`);
  await unpatch('m2', 'plus');

  // Power off and on again.
  await page.click('#power');
  await sleep(500);
  const before = (await clock('m1')).phase;
  await sleep(500);
  k = await clock('m1');
  ok('power off: the panel keeps running, the audio objects are gone', k.running && k.phase > before + .8 && await page.evaluate(() => RACK.state.mods.get('m1').audio == null && RACK.state.mods.get('m2').audio == null), `${(k.phase - before).toFixed(2)} beats in 0.5 s`);
  await page.click('#power');
  await sleep(300);
  await tap(['m1.d', 'm1.reset']);
  log = await record(1200);
  v = await levels(['m1.run']);
  d = gaps(log['m1.d'].rise);
  ok('power on again: the clock is back on the jacks without a burst', d.length > 50 && d.every(x => near(x, beat(k.base) / 24, sample) || near(x, beat(k.goal) / 24, sample)), `D ${range(d)}`);
  ok('and RUN is high without a RESET', v['m1.run'][0] === 5 && log['m1.reset'].rise.length === 0);

  // What a hand sets on the panel is saved with the rack. What the jacks commanded is saved with it.
  r = await rack();
  ok('a tempo that only the jacks commanded is not saved', r.ctl.m1.clock.bpm === 138 && (await clock('m1')).goal > 140, `${r.ctl.m1.clock.bpm} BPM saved`);
  await press('m1', '[data-when=beat]');
  await press('m1', '#ramp');
  await press('m1', '#ramp');                                       // a ramp of 2 bars
  // PTN held and one click of the encoder: 2 bars
  await drag(await spot('m1', '[data-when=ptn]'), await spot('m1', '#encoder'), 4, () => page.mouse.wheel(0, -100));
  await sleep(700);
  k = await clock('m1');
  r = await rack();
  const set = { bpm: k.goal, length: 2, ramp: 2, when: 'beat', beats: 4, loops: 99 };
  ok('the tempo, the pattern length, WHEN and the ramp are saved with the rack', JSON.stringify(r.ctl.m1.clock) === JSON.stringify(set)
    && JSON.stringify(k.panel) === JSON.stringify(set), JSON.stringify(r.ctl.m1.clock));

  // Configure a non-preset three-beat, three-bar pattern and a one-pattern loop.
  await press('m1', '#run');
  await key('m1', '#encoder').click({ delay: 650 });
  await page.mouse.wheel(0, 100);
  await press('m1', '#encoder');
  await page.mouse.wheel(0, -100);
  await press('m1', '#encoder');
  await page.mouse.wheel(0, -100);
  await press('m1', '#encoder');
  Object.assign(set, { bpm: (await clock('m1')).goal, beats: 3, length: 3, loops: 1 });
  await sleep(350);
  r = await rack();
  ok('the encoder saves a custom meter and loop with the rack', JSON.stringify(r.ctl.m1.clock) === JSON.stringify(set), r.ctl.m1.clock);

  // All of it comes back after a reload.
  await page.click('#views [data-v=build]');
  await sleep(400);
  await page.reload();
  await ready('m1');
  k = await clock('m1');
  ok('a reload brings the saved ratios back', k.ratios[11] === '×2' && k.ratios[0] === '×1' && k.ratios[6] === '÷4', k.ratios.join(' '));
  ok('and the tempo, meter, loop, WHEN and ramp', JSON.stringify(k.panel) === JSON.stringify(set) && k.base === set.bpm && k.length === 3 && k.next == null,
    `${JSON.stringify(k.panel)}, ${k.base} BPM, ${k.length} bars`);

  // ------------------------------------------------------------ two pairs, a Tapage alone and a Nocturne alone
  const clocks = { name: 'Clocks', rows: 1, hp: 84, ideas: [], cables: [], ctl: {}, items: [
    { u: 'm1', id: 'tapage', row: 0, x: 0 }, { u: 'm2', id: 'nocturne', row: 0, x: 10 },
    { u: 'm3', id: 'tapage', row: 0, x: 20 }, { u: 'm4', id: 'nocturne', row: 0, x: 30 },
    { u: 'm5', id: 'tapage', row: 0, x: 40 }, { u: 'm6', id: 'nocturne', row: 0, x: 60 }] };
  await page.goto(PAGE + '#rack=' + Buffer.from(JSON.stringify(clocks)).toString('base64url'));
  await page.reload();                              // a link with only a new hash does not load the page again
  await ready('m1', 'm3', 'm5');
  r = await rack();
  ok('a rack with three Tapages opens from a link', r.name === 'Clocks' && r.items.length === 6);
  k = await clock('m1');
  ok('a Tapage in another rack starts from the default ratios', k.ratios.join(' ') === '×1 ×2 ×4 ×24 ×3 ÷2 ÷4 ÷8 ÷16 3:2 5:4 7:4', k.ratios.join(' '));
  g = await geometry('m5');
  const alone = await clock('m5');
  ok('a Tapage alone keeps its frame in its slot and shows A to F', !g.over && match(g.frame, g.slot) && match(g.face, g.slot) && alone.selected < 6
    && await page.evaluate(() => getComputedStyle(RACK.state.mods.get('m5').view.page.doc.getElementById('exp')).display === 'none'), `selected ${alone.selected}`);
  await page.click('#views [data-v=play]');
  await sleep(200);
  const stray = await page.evaluate(() => {
    const m = RACK.state.mods.get('m6'), live = RACK.state.mods.get('m4');
    return { still: m.el.classList.contains('still'), jacks: [...m.el.querySelectorAll('.jk')].filter(b => getComputedStyle(b).display !== 'none').length,
      liveStill: live.el.classList.contains('still'), liveJacks: [...live.el.querySelectorAll('.jk')].filter(b => getComputedStyle(b).display !== 'none').length };
  });
  ok('a Nocturne away from any Tapage stays a picture without jacks', stray.still && stray.jacks === 0 && !stray.liveStill && stray.liveJacks === 15, stray);
  await shot('tapage-clocks');
  await page.click('#power');
  await sleep(500);
  ok('and has no audio objects', await page.evaluate(() => RACK.state.mods.get('m6').audio == null && !!RACK.state.mods.get('m4').audio && !!RACK.state.mods.get('m5').audio));
  await press('m5', '#out');
  await press('m5', '#minus');
  ok('alone, − in OUT mode goes from A to F', (await clock('m5')).selected === 5);
  await press('m5', '#ramp');                                       // F to ×4
  await press('m5', '#out');
  await sleep(2100);
  await tap(['m5.f', 'm1.f', 'm3.f']);
  log = await record(2200);
  r = await rack();
  ok('each Tapage keeps its own ratios', r.ctl.m5.ratios[5] === '×4' && !r.ctl.m1 && !r.ctl.m3 && every(gaps(log['m5.f'].rise), q / 4, sample)
    && every(gaps(log['m1.f'].rise), q * 2, sample) && every(gaps(log['m3.f'].rise), q * 2, sample), `F of the three: ${['m5.f', 'm1.f', 'm3.f'].map(n => range(gaps(log[n].rise))).join(' | ')}`);

  // The first pair at 140 BPM drives the inputs of the second.
  await press('m1', '#run');
  await page.mouse.move(...await spot('m1', '#encoder'));
  for (let i = 0; i < 12; i++) await page.mouse.wheel(0, -100);
  await press('m1', '#encoder');
  await press('m1', '#run');
  ok('the first clock is set to 140 BPM', (await clock('m1')).base === 140);
  await patch(['m1', 'd'], ['m4', 'clk']);
  await sleep(1500);
  await tap(['m3.a', 'm1.a', 'm1.d']);
  log = await record(2700);
  k = await clock('m3');
  a = gaps(log['m3.a'].rise);
  ok('CLK: 24 PPQN from the first clock sets the tempo of the second', k.ext && near(k.base, 140, .02) && every(a, beat(140), .05),
    `EXT ${k.base.toFixed(4)} BPM, A ${range(a)}, the source: A ${range(gaps(log['m1.a'].rise))}, D ${range(gaps(log['m1.d'].rise))}`);
  const both = Math.min(log['m3.a'].rise.length, log['m1.a'].rise.length);
  const drift = gaps(log['m3.a'].rise.slice(0, both).map((t, i) => t - log['m1.a'].rise[i])).map(Math.abs);
  await unpatch('m4', 'clk');
  await sleep(700);
  k = await clock('m3');
  ok('CLK pulled: internal again at the last tempo', !k.ext && near(k.base, 140, .02), `${k.base.toFixed(4)} BPM, drift against the source while locked ${Math.max(...drift).toFixed(3)} ms per beat`);

  // The second clock runs 25 ms and one output buffer behind its page, and so behind its inputs.
  const behind = 25 + 1000 * await page.evaluate(() => RACK.state.audio.ctx.baseLatency);
  await patch(['m1', 'run'], ['m4', 'run']);
  await tap(['m1.run', 'm3.reset']);
  await press('m1', '#run');
  await sleep(400);
  const stopped = (await clock('m3')).running;
  log = await record(400, () => press('m1', '#run'));
  const started = (log['m3.reset'].rise[0] - log['m1.run'].rise[0]) * 1000;
  ok('RUN gate: the second clock stops with the first, and starts 30.333 ms after it', stopped === false && (await clock('m3')).running && near(started, behind, sample), `started ${started.toFixed(3)} ms after the gate`);
  await unpatch('m4', 'run');

  await patch(['m1', 'f'], ['m4', 'reset']);
  await tap(['m3.reset', 'm1.f']);
  log = await record(4000);
  const resets = gaps(log['m3.reset'].rise), lag = log['m3.reset'].rise.map(t => (t - log['m1.f'].rise.filter(x => x < t).at(-1)) * 1000);
  ok('RESET: a pulse every two beats restarts the second clock each time, always as long after it', resets.length >= 3 && every(resets, beat(140) * 2, sample) && every(lag, behind, sample)
    && (await clock('m3')).bar === 1, `RESET out ${range(resets)}, ${Math.min(...lag).toFixed(3)} to ${Math.max(...lag).toFixed(3)} ms after the pulse`);
  await unpatch('m4', 'reset');

  await patch(['m2', 'j'], ['m4', 'tap']);                          // 3:2 at 140 BPM: a pulse every 285.714 ms
  await sleep(1200);
  const tapped = (await clock('m3')).goal;
  await unpatch('m4', 'tap');
  await sleep(1900);
  ok('TAP: two pulses 285.714 ms apart command 210 BPM', tapped === 210 && (await clock('m3')).base === 210, `${tapped} BPM queued, ${(await clock('m3')).base} BPM after the bar`);

  await patch(['m1', 'run'], ['m4', 'ramp']);
  await sleep(500);
  const ramp = await page.evaluate(() => RACK.state.mods.get('m3').view.page.doc.getElementById('value2').textContent);
  ok('RAMP CV: 5 V selects a ramp of four bars', ramp === '4 bars', ramp);
  await unpatch('m4', 'ramp');
  // No module in this rack makes a steady voltage other than 5 V, so a test source stands in for one.
  await page.evaluate(() => {
    const night = RACK.state.mods.get('m4').audio, src = new ConstantSourceNode(RACK.state.audio.ctx, { offset: .5 });
    src.connect(night.in.bars);
    src.start();
    night.plugged('bars', true);
    window.testCv = src;
  });
  await sleep(500);
  k = await clock('m3');
  ok('BARS CV: 0.5 V selects one bar for the next pattern', k.next === 1 || k.length === 1, `length ${k.length}, next ${k.next}`);
  await page.evaluate(() => { window.testCv.disconnect(); RACK.state.mods.get('m4').audio.plugged('bars', false); });

  // Nocturne leaves and comes back. The clock must not restart.
  await page.click('#views [data-v=build]');
  await sleep(300);
  const u = await page.evaluate(() => RACK.state.mods.get('m1').api.unit), hp = 5.08 * u;
  const run0 = await clock('m3'), time0 = Date.now();
  c = await centre('.mod[data-u=m4]');
  await page.mouse.click(c[0], c[1]);
  ok('in Build view a click over the frame selects the Nocturne under it', await selected() === 'm4');
  await drag(c, [c[0] + 40 * hp, c[1]]);
  await sleep(300);
  r = await rack();
  g = await geometry('m3');
  k = await clock('m3');
  const away = await page.evaluate(() => RACK.state.mods.get('m4').el.classList.contains('still'));
  ok('Nocturne dragged away: the frame shrinks to Tapage, which shows A to F', r.items.find(i => i.u === 'm4').x === 70 && !g.over && match(g.frame, g.slot) && k.selected < 6 && away, `Nocturne at HP ${r.items.find(i => i.u === 'm4').x}, selected ${k.selected}`);
  c = await centre('.mod[data-u=m4]');
  await drag(c, [c[0] - 40 * hp, c[1]]);
  await sleep(300);
  g = await geometry('m3', 'm4');
  k = await clock('m3');
  ok('and back: one frame again', g.over && match(g.frame, [g.slot[0], g.slot[1], g.next[2], g.slot[3]]) && match(g.night, g.next));
  const ran = k.phase - run0.phase, due = (Date.now() - time0) / 1000 * k.bpm / 60;
  ok('the clock ran through both moves', k.running && near(ran, due, 1), `${ran.toFixed(1)} beats, ${due.toFixed(1)} expected`);
  // The same two moves with the power on, by undo and redo.
  await page.click('#views [data-v=play]');
  await page.click('#power');
  await sleep(400);
  await tap(['m3.d']);                              // a new probe: let it start before the pulses are counted
  await page.evaluate(() => CHECK.clear());
  const base = (await clock('m3')).base;
  await page.evaluate(async () => {
    const wait = ms => new Promise(r => setTimeout(r, ms));
    await wait(400);
    for (const id of ['#undo', '#undo', '#redo', '#redo']) { document.querySelector(id).click(); CHECK.tap(['m3.d']); await wait(400); }
  });
  log = await page.evaluate(() => JSON.parse(JSON.stringify(CHECK.log)));
  grid = onGrid(log['m3.d'].rise, beat(base) / 24 / 1000, sample);
  ok('with the power on, Nocturne leaving and coming back keeps D on its grid', grid.whole && grid.n > 100 && grid.exact === grid.n
    && await page.evaluate(() => RACK.state.mods.get('m3').el.classList.contains('over') && !!RACK.state.mods.get('m4').audio), `${grid.n} pulses over ${grid.periods} periods at ${base} BPM, ${grid.exact} on the sample`);
}, { deviceScaleFactor: 2 });
